"""Step 1 (v2): every input on one equal-area grid covering the Americas.

fine (2 km):  dem, slope, land, water distances, coast shelter, river nodes
grid (20 km): aggregated terrain/water + monthly climate -> GDD, PET, moisture index
"""
import warnings
import numpy as np
import geopandas as gpd
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, convolve
from shapely.geometry import box, Point, MultiLineString, LineString
from pyproj import Transformer

from config import *

CACHE.mkdir(parents=True, exist_ok=True)
warnings.simplefilter("ignore", RuntimeWarning)


def target_grid(res):
    x0, y0, x1, y1 = transform_bounds("EPSG:4326", CRS, LON_MIN, LAT_MIN, LON_MAX, LAT_MAX, densify_pts=400)
    x0, y0 = np.floor(x0 / CELL) * CELL, np.floor(y0 / CELL) * CELL
    x1, y1 = np.ceil(x1 / CELL) * CELL, np.ceil(y1 / CELL) * CELL
    return from_origin(x0, y1, res, res), (int((y1 - y0) / res), int((x1 - x0) / res))


def lonlat_of(transform, shape):
    h, w = shape
    xs = transform.c + (np.arange(w) + 0.5) * transform.a
    ys = transform.f + (np.arange(h) + 0.5) * transform.e
    X, Y = np.meshgrid(xs, ys)
    lon, lat = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True).transform(X, Y)
    return lon.astype("float32"), lat.astype("float32")


def warp(a, tr, src_crs, dst_t, dst_shape, method):
    dst = np.full(dst_shape, np.nan, dtype="float32")
    reproject(a.astype("float32"), dst, src_transform=tr, src_crs=src_crs, dst_transform=dst_t, dst_crs=CRS,
              resampling=method, src_nodata=np.nan, dst_nodata=np.nan)
    return dst


def blocks(a, H, W, k):
    return a[: H * k, : W * k].reshape(H, k, W, k).swapaxes(1, 2).reshape(H, W, k * k)


def disk(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return ((xx ** 2 + yy ** 2) <= r ** 2).astype("float32")


def river_nodes(rivers, sea_union):
    """Confluences (endpoint touching a different river) and mouths (endpoint at the sea)."""
    ends = []
    for rn, geom in zip(rivers.rivernum, rivers.geometry):
        lines = geom.geoms if isinstance(geom, MultiLineString) else [geom]
        for ln in lines:
            for pt in (ln.coords[0], ln.coords[-1]):
                ends.append((rn, Point(pt)))
    sidx = rivers.sindex
    nodes = []
    for rn, p in ends:
        near = sidx.query(p.buffer(1500))
        if any(rivers.rivernum.iloc[j] != rn and rivers.geometry.iloc[j].distance(p) < 1500 for j in near):
            nodes.append(p)
    mouths = [p for _, p in ends if sea_union.distance(p) < 3000]
    return nodes, mouths


def thornthwaite(tav, lat):
    """Monthly PET (mm) by Thornthwaite (1948) from monthly mean T and latitude."""
    T = np.clip(tav, 0, None)
    I = ((T / 5.0) ** 1.514).sum(axis=0)
    I = np.where(I <= 0, 1e-6, I)
    a = 6.75e-7 * I ** 3 - 7.71e-5 * I ** 2 + 1.792e-2 * I + 0.49239
    mid = np.array([15, 46, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344])
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    phi = np.radians(lat)
    pet = np.zeros_like(tav)
    for m in range(12):
        dec = 0.409 * np.sin(2 * np.pi * mid[m] / 365 - 1.39)
        ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
        L = 24 / np.pi * ws
        base = 16 * (10 * T[m] / I) ** a
        hot = -415.85 + 32.24 * tav[m] - 0.43 * tav[m] ** 2
        base = np.where(tav[m] >= 26.5, hot, base)
        pet[m] = np.where(tav[m] > 0, base * (L / 12) * (days[m] / 30), 0)
    return pet


def main():
    ft, fshape = target_grid(FINE)
    gt, gshape = target_grid(CELL)
    H, W = gshape
    k = CELL // FINE
    print("fine", fshape, "grid", gshape)

    clip = box(LON_MIN - 5, LAT_MIN - 5, LON_MAX + 5, LAT_MAX + 5)
    countries = gpd.read_file(DATA / "ne_10m_admin_0_countries/ne_10m_admin_0_countries.shp")
    amer = countries[countries.CONTINENT.isin(["North America", "South America"]) & countries.intersects(clip)]
    land_v = gpd.GeoDataFrame(geometry=[amer.clip(clip).union_all()], crs=4326).to_crs(CRS)
    lakes = gpd.read_file(DATA / "ne_10m_lakes/ne_10m_lakes.shp")
    lakes = lakes[lakes.intersects(clip) & (lakes.featurecla != "Reservoir")]
    # add lakes drained after 1600 (Texcoco, Tulare); they count as large (navigable) lakes
    hl = gpd.read_file(ROOT / "reference" / "historical_lakes.geojson").assign(scalerank=0, featurecla="Historical lake")
    lakes = pd.concat([lakes, hl], ignore_index=True).set_crs("EPSG:4326", allow_override=True).to_crs(CRS)
    rivers = gpd.read_file(DATA / "ne_10m_rivers_lake_centerlines/ne_10m_rivers_lake_centerlines.shp")
    rivers = rivers[rivers.intersects(clip) & (rivers.featurecla != "Lake Centerline")].to_crs(CRS)
    big_lakes, big_rivers = lakes[lakes.scalerank <= 3], rivers[rivers.scalerank <= 6]

    def rast(gdf, all_touched=False, t=ft, s=fshape):
        return rasterize(((g, 1) for g in gdf.geometry if g is not None and not g.is_empty), out_shape=s,
                         transform=t, fill=0, all_touched=all_touched, dtype="uint8").astype(bool)

    land = rast(land_v)
    lake = rast(lakes)
    river = rast(rivers, True)
    big_lake, big_river = rast(big_lakes), rast(big_rivers, True)
    ocean = ~land
    print("rasterised")

    # ---- DEM: WorldClim 2.1 30" (SRTM-based) -> 1' average -> 2 km
    with rasterio.open(DATA / "wc2.1_30s_elev/wc2.1_30s_elev.tif") as src:
        win = rasterio.windows.from_bounds(LON_MIN - 2, LAT_MIN - 2, LON_MAX + 2, LAT_MAX + 2, src.transform)
        win = win.round_offsets().round_lengths()
        f = 2
        shp = (int(win.height // f), int(win.width // f))
        dem_ll = src.read(1, window=win, out_shape=shp, resampling=Resampling.average, masked=True)
        dem_ll = dem_ll.astype("float32").filled(np.nan)
        tr = src.window_transform(win) * rasterio.Affine.scale(win.width / shp[1], win.height / shp[0])
    dem = warp(dem_ll, tr, "EPSG:4326", ft, fshape, Resampling.bilinear)
    del dem_ll
    dg = np.where(np.isfinite(dem), dem, 0)
    gy, gx = np.gradient(dg, FINE, FINE)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")
    del gx, gy, dg
    land_ok = land & ~lake
    slope[~land_ok | np.isnan(dem)] = np.nan
    dem[~land_ok] = np.nan
    print("dem/slope")

    # ---- water distances (km)
    edt = lambda m: (distance_transform_edt(~m) * FINE / 1000.0).astype("float32")
    d_any = edt(ocean | lake | river)
    d_sea = edt(ocean)
    d_nav_inland = edt(big_lake | big_river)
    print("distances")

    # ---- coast shelter: share of sea within 16 km, on a 4 km grid
    oc4 = ocean[: (fshape[0] // 2) * 2, : (fshape[1] // 2) * 2].reshape(fshape[0] // 2, 2, fshape[1] // 2, 2).mean(axis=(1, 3))
    r = int(SHELTER_RADIUS_KM / (2 * FINE / 1000))
    kd = disk(r)
    sea_share4 = convolve(oc4.astype("float32"), kd / kd.sum(), mode="nearest")
    sea_share = np.repeat(np.repeat(sea_share4, 2, axis=0), 2, axis=1)
    sea_share = np.pad(sea_share, ((0, fshape[0] - sea_share.shape[0]), (0, fshape[1] - sea_share.shape[1])), mode="edge")
    print("shelter")

    # ---- river nodes (confluences, mouths) of major rivers
    major = rivers[rivers.scalerank <= 7].reset_index(drop=True)
    coast_line = land_v.boundary.union_all()
    nodes, mouths = river_nodes(major, coast_line)
    node_pts = gpd.GeoDataFrame(geometry=nodes + mouths, crs=CRS)
    node_r = rasterize(((g, 1) for g in node_pts.geometry), out_shape=fshape, transform=ft, fill=0, dtype="uint8").astype(bool)
    d_node = edt(node_r)
    node_pts.to_crs(4326).assign(kind=["confluence"] * len(nodes) + ["mouth"] * len(mouths)).to_file(CACHE / "river_nodes.gpkg")
    print("nodes", len(nodes), "mouths", len(mouths))

    # ---- per-cell aggregation 2 km -> 20 km: best town spot inside the cell
    # coastal access value of each 2 km land pixel near the sea, given local shelter
    shelter = np.clip((SHELTER_ZERO - sea_share) / (SHELTER_ZERO - SHELTER_FULL), 0, 1)
    coast_val = np.where(d_sea <= 4, EXPOSED_COAST_VALUE + (1 - EXPOSED_COAST_VALUE) * shelter, EXPOSED_COAST_VALUE)
    nav_sea = np.clip(1 - d_sea / NAV_ZERO_KM, 0, 1) * coast_val
    nav_in = np.clip(1 - d_nav_inland / NAV_ZERO_KM, 0, 1)
    minor = MINOR_WEIGHT * np.clip(1 - d_any / MINOR_ZERO_KM, 0, 1)
    water_px = np.maximum(np.maximum(nav_sea, nav_in), minor)
    node_px = np.clip(1 - d_node / NODE_ZERO_KM, 0, 1)
    flat_px = np.clip((SLOPE_ZERO_DEG - slope) / (SLOPE_ZERO_DEG - SLOPE_FULL_DEG), 0, 1)
    # a town needs a buildable spot: best (water + node) among pixels that are not steep
    site_px = np.where(land_ok & (flat_px > 0.3), 0.7 * water_px + 0.3 * node_px, np.nan)
    best = np.nanargmax(np.where(np.isnan(blocks(site_px, H, W, k)), -1, blocks(site_px, H, W, k)), axis=2)

    def at_best(a):
        b = blocks(a, H, W, k)
        return np.take_along_axis(b, best[..., None], axis=2)[..., 0]

    g = dict(
        land_frac=blocks(land_ok, H, W, k).mean(axis=2).astype("float32"),
        slope_med=np.nanmedian(blocks(slope, H, W, k), axis=2).astype("float32"),
        elev_med=np.nanmedian(blocks(dem, H, W, k), axis=2).astype("float32"),
        elev_max=np.nanmax(blocks(dem, H, W, k), axis=2).astype("float32"),
        water=at_best(np.where(land_ok, water_px, 0)).astype("float32"),
        nodality=at_best(np.where(land_ok, node_px, 0)).astype("float32"),
        d_sea=np.nanmin(blocks(np.where(land_ok, d_sea, np.nan), H, W, k), axis=2).astype("float32"),
        d_nav=np.nanmin(blocks(np.where(land_ok, np.minimum(d_sea, d_nav_inland), np.nan), H, W, k), axis=2).astype("float32"),
        sea_share_cell=blocks(ocean, H, W, k).mean(axis=2).astype("float32"),
        river_cell=blocks(big_river | big_lake, H, W, k).any(axis=2),
    )
    del site_px, water_px, node_px, nav_sea, nav_in, minor, coast_val, shelter, sea_share
    np.savez_compressed(CACHE / "fine.npz", dem=dem[::2, ::2], slope=slope[::2, ::2], land=land_ok[::2, ::2])

    # ---- climate (WorldClim 2.1, 5')
    tav, pre = [], []
    for m in range(1, 13):
        for var, store in (("tavg", tav), ("prec", pre)):
            with rasterio.open(DATA / f"wc2.1_5m_{var}/wc2.1_5m_{var}_{m:02d}.tif") as src:
                win = rasterio.windows.from_bounds(LON_MIN - 3, LAT_MIN - 3, LON_MAX + 3, LAT_MAX + 3, src.transform)
                a = src.read(1, window=win, masked=True).astype("float32").filled(np.nan)
                store.append(warp(a, src.window_transform(win), "EPSG:4326", gt, gshape, Resampling.bilinear))
    tav, pre = np.stack(tav), np.stack(pre)
    lon, lat = lonlat_of(gt, gshape)
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])[:, None, None]
    pet = thornthwaite(tav, lat)
    g.update(
        tmean=tav.mean(axis=0), tmin_month=tav.min(axis=0), tmax_month=tav.max(axis=0),
        gdd5=(np.clip(tav - 5, 0, None) * days).sum(axis=0), gdd10=(np.clip(tav - 10, 0, None) * days).sum(axis=0),
        warm_months=(tav >= 10).sum(axis=0).astype("float32"),
        prec=pre.sum(axis=0), pet=pet.sum(axis=0),
        dry_months=(pre < DRY_MONTH_MM).sum(axis=0).astype("float32"),
    )
    g["mi"] = g["prec"] / np.maximum(g["pet"], 1.0)
    inside = (lon >= LON_MIN) & (lon <= LON_MAX) & (lat >= LAT_MIN) & (lat <= LAT_MAX)
    g["land"] = (g["land_frac"] >= 0.4) & inside & np.isfinite(g["slope_med"]) & np.isfinite(g["tmean"])
    g.update(lon=lon, lat=lat, transform=np.array(gt)[:6], shape=np.array(gshape),
             fine_transform=np.array(ft)[:6], fine_shape=np.array(fshape))
    np.savez_compressed(CACHE / "grid.npz", **g)
    L = g["land"]
    for kk in ["slope_med", "water", "nodality", "elev_med", "tmean", "gdd5", "gdd10", "mi", "d_nav", "dry_months"]:
        print(f"{kk:10s}", np.round(np.nanpercentile(g[kk][L], [1, 10, 50, 90, 99]), 2))
    print("land cells", int(L.sum()))


if __name__ == "__main__":
    main()
