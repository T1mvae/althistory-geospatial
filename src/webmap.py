"""Step 4 - interactive Leaflet map (outputs/zamorie_city_locations.html)."""
import numpy as np
import pandas as pd
import folium
from folium.raster_layers import ImageOverlay
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin, Affine

from config import *

G = dict(np.load(CACHE / "grid.npz"))
M = dict(np.load(CACHE / "model.npz"))
S = pd.read_csv(OUT / "candidate_sites.csv")
NAMES = list(CULTURES)


def to_lonlat(a, method):
    gt = Affine(*G["transform"])
    res = 0.1
    dst_t = from_origin(LON_MIN, LAT_MAX, res, res)
    shape = (int((LAT_MAX - LAT_MIN) / res), int((LON_MAX - LON_MIN) / res))
    dst = np.full(shape, np.nan, dtype="float32")
    reproject(a.astype("float32"), dst, src_transform=gt, src_crs=CRS, dst_transform=dst_t, dst_crs="EPSG:4326",
              resampling=method, src_nodata=np.nan, dst_nodata=np.nan)
    return dst


def rgba(a, cmap, vmin, vmax):
    c = plt.get_cmap(cmap) if isinstance(cmap, str) else cmap
    n = (a - vmin) / (vmax - vmin)
    img = c(np.clip(np.nan_to_num(n), 0, 1))
    img[..., 3] = np.where(np.isfinite(a), 0.5, 0)
    return img


def main():
    m = folium.Map(location=[43, -76], zoom_start=5, tiles="OpenStreetMap", control_scale=True)
    bounds = [[LAT_MIN, LON_MIN], [LAT_MAX, LON_MAX]]
    suit = to_lonlat(np.where(G["land"], M["suit"], np.nan), Resampling.nearest)
    ImageOverlay(rgba(suit, "magma_r", 0.2, 1.0), bounds=bounds, mercator_project=True,
                 name="Composite suitability", show=True).add_to(m)
    dom = to_lonlat(np.where(G["land"], M["dominant"].astype(float), np.nan), Resampling.nearest)
    cmap = ListedColormap([CULTURE_COLORS[n] for n in NAMES])
    ImageOverlay(rgba(dom, cmap, -0.5 + 0.5, len(NAMES) - 1), bounds=bounds, mercator_project=True,
                 name="Dominant culture", show=False).add_to(m)
    mixed = to_lonlat(np.where(G["land"] & M["mixed"], 1.0, np.nan), Resampling.nearest)
    ImageOverlay(rgba(mixed, ListedColormap(["#000000"]), 0, 1), bounds=bounds, mercator_project=True,
                 name="Mixed-culture zones", show=False, opacity=0.5).add_to(m)

    fg = folium.FeatureGroup(name="Candidate city sites", show=True)
    for _, r in S.iterrows():
        col = CULTURE_COLORS[r.dominant]
        html = (f"<b>Site {r['rank']}</b> &nbsp; suitability <b>{r.suitability:.3f}</b><br>"
                f"water {r.water:.2f} · climate {r.climate:.2f} · hinterland {r.hinterland:.2f} · terrain {r.terrain:.2f}<br>"
                f"distance to navigable water: {r.major_km:.0f} km · GDD5: {r.gdd5} · slope: {r.slope_deg:.2f}°<br>"
                f"Dominant culture: <b>{r.dominant}</b> ({r.dominant_share:.0%})"
                f"{' — <i>mixed</i>' if r.mixed else ''}<br>"
                f"Second: {r.second} ({r.second_share:.0%})<br>"
                f"Nearest modern city ≥100k: {r.nearest_city} ({r.dist_km:.0f} km)<br>"
                f"Robustness to weights: {r.robustness:.0%} of 300 runs")
        folium.CircleMarker([r.lat, r.lon], radius=7 if r['rank'] <= 20 else 5, color="black", weight=1.2 if not r.mixed else 2.5,
                            dash_array="3" if r.mixed else None, fill=True, fill_color=col, fill_opacity=0.95,
                            popup=folium.Popup(html, max_width=360), tooltip=f"#{r['rank']} · {r.dominant}").add_to(fg)
    fg.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    legend = "".join(f"<div><span style='display:inline-block;width:11px;height:11px;border:1px solid #333;"
                     f"background:{CULTURE_COLORS[n]};margin-right:5px'></span>{n}</div>" for n in NAMES)
    m.get_root().html.add_child(folium.Element(f"""
    <div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:white;padding:8px 10px;
                border:1px solid #999;border-radius:4px;font:12px sans-serif;max-width:300px">
      <b>Zamorie: candidate city sites</b><br>
      <span style="font-size:11px">Top {len(S)} cells of an AHP-weighted suitability model (water 0.42, climate 0.23,
      hinterland 0.23, terrain 0.12), ≥{MIN_SPACING_KM} km apart. Marker colour = dominant modelled culture;
      dashed outline = mixed-culture site. Click a marker for details.</span>
      <div style="margin-top:5px">{legend}</div>
      <div style="font-size:10px;color:#555;margin-top:4px">Data: SRTM-derived DEM, WorldClim 2.1, Natural Earth, GeoNames.</div>
    </div>"""))
    m.get_root().header.add_child(folium.Element("<title>Zamorie — candidate city locations</title>"))
    m.save(OUT / "zamorie_city_locations.html")
    print("saved map")


if __name__ == "__main__":
    main()
