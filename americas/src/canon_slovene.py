"""Convert the author's atlas of the Slovene Tsardom (AtlasForge json, Mercator pixel
coordinates) into lon/lat polygons of states for a snapshot year.

Pixel -> lon/lat fit against known cities (error ~0.3-0.5 deg):
    lon = (x - 1187.79) / 6.9854 ;  lat = deg(2 atan(exp((y - 806.26) / -380.36)) - pi/2)
"""
import json, math, os, sys
import geopandas as gpd
from shapely.geometry import shape
from shapely.ops import transform as stransform

# The source atlas and its base geometry are private working files of the author; the
# result (americas/canon/slovene_1470_states.geojson) is committed, so this step is
# only needed to regenerate it. Point the two variables at the files to rerun it.
ATLAS = os.environ.get("SLOVENE_ATLAS", "data/canon/slovene.atlasforge.json")
BASE = os.environ.get("SLOVENE_BASE", "data/canon/ksrer_merged.geojson")
BX, AX, BY, AY = 6.985442, 1187.7925, -380.3631, 806.2581


def to_ll(x, y, z=None):
    import numpy as np
    x, y = np.asarray(x), np.asarray(y)
    lon = (x - AX) / BX
    lat = np.degrees(2 * np.arctan(np.exp((y - AY) / BY)) - np.pi / 2)
    return lon, lat


def main(year="1470", out="canon/slovene_1470_states.geojson"):
    d = json.load(open(ATLAS))
    g = json.load(open(BASE))
    feat = {f["properties"]["id"]: f for f in g["features"]}
    for k, v in d["regionGeomEdits"]["features"].items():
        feat[k] = v
    s = d["snapshots"][year]
    st = s["states"]
    rows = []
    for rid, r in s["regions"].items():
        if rid not in feat or r.get("owner") not in st:
            continue
        geom = stransform(to_ll, shape(feat[rid]["geometry"]))
        if geom.centroid.x > -30:          # Americas only
            continue
        o = st[r["owner"]]
        lord = st.get(o.get("vassalOf") or "", {}).get("name", "")
        rows.append(dict(region=rid, state=o["name"], state_id=o["id"], overlord=lord, color=o.get("color"),
                         status=r.get("status"), geometry=geom.buffer(0)))
    gdf = gpd.GeoDataFrame(rows, crs=4326)
    states = gdf.dissolve(by=["state", "state_id", "overlord", "color"], as_index=False)
    states.to_file(out, driver="GeoJSON")
    print(states[["state", "overlord"]].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:])
