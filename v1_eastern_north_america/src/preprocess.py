"""Step 1 - bring every input onto one equal-area grid.

Outputs (outputs/cache/):
  fine.npz   1 km rasters: dem, slope_deg, land, lake, water_dist_km
  grid.npz   10 km rasters: land, lake, slope_med, water_km, tmean, gdd5, prec,
             legacy_tsum (the buggy 'sum of monthly means' kept for comparison)
"""
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt
from shapely.geometry import box

from config import *

CACHE.mkdir(parents=True, exist_ok=True)


def target_grid(res):
    x0, y0, x1, y1 = transform_bounds("EPSG:4326", CRS, LON_MIN, LAT_MIN, LON_MAX, LAT_MAX, densify_pts=200)
    x0, y0 = np.floor(x0 / CELL) * CELL, np.floor(y0 / CELL) * CELL
    x1, y1 = np.ceil(x1 / CELL) * CELL, np.ceil(y1 / CELL) * CELL
    w, h = int((x1 - x0) / res), int((y1 - y0) / res)
    return from_origin(x0, y1, res, res), (h, w)


def lonlat_of(transform, shape):
    from pyproj import Transformer
    h, w = shape
    xs = transform.c + (np.arange(w) + 0.5) * transform.a
    ys = transform.f + (np.arange(h) + 0.5) * transform.e
    X, Y = np.meshgrid(xs, ys)
    t = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
    lon, lat = t.transform(X, Y)
    return lon, lat


def warp(src_arr, src_transform, src_crs, dst_transform, dst_shape, method, nodata=np.nan):
    dst = np.full(dst_shape, np.nan, dtype="float32")
    reproject(src_arr.astype("float32"), dst, src_transform=src_transform, src_crs=src_crs,
              dst_transform=dst_transform, dst_crs=CRS, resampling=method,
              src_nodata=nodata, dst_nodata=np.nan)
    return dst


def main():
    ft, fshape = target_grid(FINE)
    gt, gshape = target_grid(CELL)
    print("fine grid", fshape, "analysis grid", gshape)

    # ---------------- vector layers ----------------
    countries = gpd.read_file(DATA / "ne_10m_admin_0_countries/ne_10m_admin_0_countries.shp")
    lakes = gpd.read_file(DATA / "ne_10m_lakes/ne_10m_lakes.shp")
    rivers = gpd.read_file(DATA / "ne_10m_rivers_lake_centerlines/ne_10m_rivers_lake_centerlines.shp")
    clip = box(LON_MIN - 3, LAT_MIN - 3, LON_MAX + 3, LAT_MAX + 3)
    land_v = countries[countries.intersects(clip)].to_crs(CRS)
    # Reservoirs are modern dams -> anachronistic in a pre-industrial counterfactual: dropped.
    lakes_v = lakes[lakes.intersects(clip) & (lakes.featurecla != "Reservoir")].to_crs(CRS)
    rivers_v = rivers[rivers.intersects(clip) & (rivers.featurecla != "Lake Centerline")].to_crs(CRS)
    # "major" = navigable-scale water: sea, large lakes (NE scalerank <= 3), large rivers (scalerank <= 6)
    big_lakes_v = lakes_v[lakes_v.scalerank <= 3]
    big_rivers_v = rivers_v[rivers_v.scalerank <= 6]

    def rast(gdf, transform, shape, all_touched=False):
        return rasterize(((g, 1) for g in gdf.geometry if g is not None), out_shape=shape,
                         transform=transform, fill=0, all_touched=all_touched, dtype="uint8").astype(bool)

    land_f = rast(land_v, ft, fshape)
    lake_f = rast(lakes_v, ft, fshape)
    river_f = rast(rivers_v, ft, fshape, all_touched=True)
    big_lake_f = rast(big_lakes_v, ft, fshape)
    big_river_f = rast(big_rivers_v, ft, fshape, all_touched=True)
    lon_f, lat_f = lonlat_of(ft, fshape)
    inside_f = (lon_f >= LON_MIN) & (lon_f <= LON_MAX) & (lat_f >= LAT_MIN) & (lat_f <= LAT_MAX)

    # ---------------- DEM -> 1 km, slope ----------------
    dem_path = DATA / "cut_n30w090.tif"
    with rasterio.open(dem_path) as src:
        f = 10  # 3" -> 30" (~0.9 km) block average before warping
        out_shape = (src.height // f, src.width // f)
        dem_ll = src.read(1, out_shape=out_shape, resampling=Resampling.average, masked=True)
        dem_ll = dem_ll.astype("float32").filled(np.nan)
        tr = src.transform * src.transform.scale(src.width / out_shape[1], src.height / out_shape[0])
    dem = warp(dem_ll, tr, "EPSG:4326", ft, fshape, Resampling.bilinear)
    # ocean in this DEM is 0 / nodata; treat sea as 0 m for gradients but mask later
    dem_g = np.where(np.isnan(dem), 0, dem)
    gy, gx = np.gradient(dem_g, FINE, FINE)          # metres per metre on an equal-area grid
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")
    land_ok = land_f & ~lake_f & inside_f
    slope[~land_ok | np.isnan(dem)] = np.nan
    dem[~land_ok] = np.nan

    # ---------------- water distance (1 km) ----------------
    ocean_f = ~land_f
    water_f = ocean_f | lake_f | river_f
    dist_km = distance_transform_edt(~water_f) * FINE / 1000.0
    dist_km = dist_km.astype("float32")
    # distance to each water class separately (for the report)
    d_sea = distance_transform_edt(~ocean_f) * FINE / 1000.0
    d_lake = distance_transform_edt(~lake_f) * FINE / 1000.0
    d_river = distance_transform_edt(~river_f) * FINE / 1000.0
    d_major = distance_transform_edt(~(ocean_f | big_lake_f | big_river_f)) * FINE / 1000.0

    np.savez_compressed(CACHE / "fine.npz", dem=dem, slope=slope, land=land_ok, water_km=dist_km,
                        transform=np.array(ft)[:6], shape=np.array(fshape))

    # ---------------- aggregate 1 km -> 10 km ----------------
    k = CELL // FINE
    H, W = gshape

    def blocks(a):
        return a[: H * k, : W * k].reshape(H, k, W, k).swapaxes(1, 2).reshape(H, W, k * k)

    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        slope_med = np.nanmedian(blocks(slope), axis=2)
        elev_med = np.nanmedian(blocks(dem), axis=2)
        land_frac = blocks(land_ok).mean(axis=2)
        # best water access anywhere on land inside the cell (a town picks its spot)
        wk = np.where(land_ok, dist_km, np.nan)
        water_km = np.nanmin(blocks(wk), axis=2)
        major_km = np.nanmin(blocks(np.where(land_ok, d_major, np.nan)), axis=2)
        nearest_class = np.argmin(np.stack([np.nanmin(blocks(np.where(land_ok, d, np.nan)), axis=2)
                                            for d in (d_sea, d_lake, d_river)]), axis=0)

    # ---------------- climate (WorldClim 2.1, 5') ----------------
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    tav, pre = [], []
    for m in range(1, 13):
        for var, store in (("tavg", tav), ("prec", pre)):
            with rasterio.open(DATA / f"wc2.1_5m_{var}/wc2.1_5m_{var}_{m:02d}.tif") as src:
                win = rasterio.windows.from_bounds(LON_MIN - 3, LAT_MIN - 3, LON_MAX + 3, LAT_MAX + 3, src.transform)
                a = src.read(1, window=win, masked=True).astype("float32").filled(np.nan)
                wtr = src.window_transform(win)
            store.append(warp(a, wtr, "EPSG:4326", gt, gshape, Resampling.bilinear))
    tav, pre = np.stack(tav), np.stack(pre)
    tmean = tav.mean(axis=0)
    gdd5 = (np.clip(tav - 5.0, 0, None) * days[:, None, None]).sum(axis=0)
    prec = pre.sum(axis=0)
    legacy_tsum = tav.sum(axis=0)       # what the 2025 notebook called "tavg" (bug)

    lon_g, lat_g = lonlat_of(gt, gshape)
    inside_g = (lon_g >= LON_MIN) & (lon_g <= LON_MAX) & (lat_g >= LAT_MIN) & (lat_g <= LAT_MAX)
    land_g = (land_frac >= 0.5) & inside_g & np.isfinite(slope_med) & np.isfinite(tmean)

    np.savez_compressed(CACHE / "grid.npz", land=land_g, land_frac=land_frac, slope_med=slope_med, major_km=major_km,
                        elev_med=elev_med, water_km=water_km, nearest_class=nearest_class,
                        tmean=tmean, gdd5=gdd5, prec=prec, legacy_tsum=legacy_tsum,
                        lon=lon_g, lat=lat_g, transform=np.array(gt)[:6], shape=np.array(gshape))
    v = land_g
    for name, a in [("slope_med", slope_med), ("water_km", water_km), ("tmean", tmean),
                    ("gdd5", gdd5), ("prec", prec), ("elev", elev_med)]:
        q = np.nanpercentile(a[v], [1, 10, 50, 90, 99])
        print(f"{name:10s}", np.round(q, 1))
    print("land cells:", v.sum())


if __name__ == "__main__":
    main()
