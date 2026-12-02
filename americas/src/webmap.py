"""Step 5 (v2): one interactive Leaflet map per world (outputs/<world>/webmap.html)."""
import importlib
import json
import sys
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
import physical as ph

G = ph.grid()
LAT_TOP = min(LAT_MAX, 72.0)


def to_lonlat(a):
    res = 0.1
    dst_t = from_origin(LON_MIN, LAT_TOP, res, res)
    shape = (int((LAT_TOP - LAT_MIN) / res), int((LON_MAX - LON_MIN) / res))
    dst = np.full(shape, np.nan, dtype="float32")
    reproject(a.astype("float32"), dst, src_transform=Affine(*G["transform"]), src_crs=CRS, dst_transform=dst_t,
              dst_crs="EPSG:4326", resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    return dst


def rgba(a, cmap, vmin, vmax, alpha=0.6):
    c = plt.get_cmap(cmap) if isinstance(cmap, str) else cmap
    img = c(np.clip(np.nan_to_num((a - vmin) / (vmax - vmin)), 0, 1))
    img[..., 3] = np.where(np.isfinite(a), alpha, 0)
    return img


def main(name):
    scn = importlib.import_module(f"scenarios.{name}")
    names = list(scn.CULTURES)
    colors = {n: scn.CULTURES[n]["color"] for n in names}
    z = dict(np.load(CACHE / f"{name}.npz"))
    sites = pd.read_csv(OUT / name / "sites.csv")
    caps = pd.read_csv(OUT / name / "capitals_model.csv")
    land = G["land"]
    bounds = [[LAT_MIN, LON_MIN], [LAT_TOP, LON_MAX]]

    m = folium.Map(location=[15, -80], zoom_start=3, tiles="OpenStreetMap", control_scale=True)
    S = np.where(land, z["S"], np.nan)
    ImageOverlay(rgba(to_lonlat(S), "YlOrRd", 0, float(np.nanpercentile(S, 99.5))), bounds=bounds, mercator_project=True,
                 name="Scenario suitability", show=False).add_to(m)
    dom = np.where(land & (z["dom"] >= 0), z["dom"].astype(float), np.nan)
    ImageOverlay(rgba(to_lonlat(dom), ListedColormap([colors[n] for n in names]), -0.5, len(names) - 0.5, 0.55),
                 bounds=bounds, mercator_project=True, name="Dominant culture", show=True).add_to(m)
    mixed = np.where(land & z["mixed"], 1.0, np.nan)
    ImageOverlay(rgba(to_lonlat(mixed), ListedColormap(["#000000"]), 0, 1, 0.35), bounds=bounds, mercator_project=True,
                 name="Frontier (mixed) zones", show=False).add_to(m)

    for tier, label in ((1, "Tier 1 - great cities"), (2, "Tier 2 - regional centres")):
        fg = folium.FeatureGroup(name=label, show=True)
        for _, r in sites[sites.tier == tier].iterrows():
            col = colors.get(r.culture, "#999999")
            html = (f"<b>#{r['rank']} (tier {tier})</b> &nbsp; suitability <b>{r.score:.3f}</b><br>"
                    f"water {r.water:.2f} · nodality {r.nodality:.2f} · agro {r.agro:.2f}<br>"
                    f"hinterland {r.hinterland:.2f} · market {r.market:.2f} · terrain {r.terrain:.2f}<br>"
                    f"Culture: <b>{r.culture}</b> ({r.share:.0%}){' - <i>frontier</i>' if r.mixed else ''}<br>"
                    f"Runner-up: {r.second} ({r.second_share:.0%})<br>"
                    f"Real city nearby: {r.nearest_modern} ({r.modern_km} km)<br>"
                    f"Robustness: {r.robustness:.0%} of 60 weight draws")
            folium.CircleMarker([r.lat, r.lon], radius=8 if tier == 1 else 4.5, color="black",
                                weight=2.2 if r.mixed else 1, dash_array="3" if r.mixed else None, fill=True,
                                fill_color=col, fill_opacity=0.95, popup=folium.Popup(html, max_width=360),
                                tooltip=f"#{r['rank']} · {r.culture}").add_to(fg)
        fg.add_to(m)
    fg = folium.FeatureGroup(name="Canon capitals (stars) and model capitals (squares)", show=True)
    for cname, lo, la, cult in scn.CANON_CAPITALS:
        folium.Marker([la, lo], tooltip=f"canon: {cname} ({cult})",
                      icon=folium.DivIcon(html="<div style='font-size:18px;color:gold;text-shadow:0 0 2px #000'>★</div>")).add_to(fg)
    for _, r in caps.iterrows():
        folium.RegularPolygonMarker([r.lat, r.lon], number_of_sides=4, radius=6, color="black", weight=1, fill=True,
                                    fill_color="white", fill_opacity=1, tooltip=f"model capital: {r.culture}").add_to(fg)
    fg.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    present = [n for i, n in enumerate(names) if (z["dom"][land] == i).sum() > 30]
    legend = "".join(f"<div><span style='display:inline-block;width:10px;height:10px;border:1px solid #333;"
                     f"background:{colors[n]};margin-right:5px'></span>{n}</div>" for n in present)
    m.get_root().html.add_child(folium.Element(f"""
    <div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:white;padding:8px 10px;border:1px solid #999;
                border-radius:4px;font:11px sans-serif;max-width:290px;max-height:60vh;overflow:auto">
      <b>{scn.TITLE}</b><br>
      <span style="font-size:10.5px">Modelled city hierarchy: 30 great cities (≥450 km apart) and 170 regional centres
      (≥150 km). Colour = dominant modelled culture; dashed outline = frontier site. Click a marker.</span>
      <div style="margin-top:5px">{legend}</div>
      <div style="font-size:9.5px;color:#555;margin-top:4px">Data: WorldClim 2.1, Natural Earth, GeoNames; canon maps by the author.</div>
    </div>"""))
    m.get_root().header.add_child(folium.Element(f"<title>{scn.TITLE} - modelled cities</title>"))
    m.save(OUT / name / "webmap.html")
    print("saved", name)


if __name__ == "__main__":
    for n in sys.argv[1:] or ["zamorie", "slovene"]:
        main(n)
