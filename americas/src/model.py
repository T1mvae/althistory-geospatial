"""Step 2 (v2): cultural cost-distance diffusion, scenario suitability, city hierarchy,
canon checks and weight sensitivity - for one scenario (world)."""
import importlib
import json
import sys
import warnings
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.ndimage import distance_transform_edt
from skimage.graph import MCP_Geometric
from rasterio.features import rasterize
from rasterio.transform import Affine
from pyproj import Transformer

from config import *
import physical as ph

warnings.simplefilter("ignore", RuntimeWarning)
R_EARTH = 6371.0088
TO_XY = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)


def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(a))


def rc_of(lon, lat):
    g = ph.grid()
    t = g["transform"]
    x, y = TO_XY.transform(np.asarray(lon, float), np.asarray(lat, float))
    return ((y - t[5]) / t[4]).astype(int), ((x - t[2]) / t[0]).astype(int)


# ---------------------------------------------------------------------------
def cost_surface(waterborne=1.0):
    """Friction surface. Societies that do not travel by water pay more for rainforest
    and gain less from rivers (culture-specific friction)."""
    g = ph.grid()
    land_any = g["land_frac"] > 0.05
    rainforest = (np.nan_to_num(g["tmin_month"]) >= 18) & (np.nan_to_num(g["dry_months"], nan=6) < 3) \
        & (np.nan_to_num(g["elev_med"]) < 1200)
    rf = COST_RAINFOREST * (1 + (RAINFOREST_TERRESTRIAL_X - 1) * (1 - waterborne))
    cost = (COST_LAND + COST_SLOPE_PER_DEG * np.nan_to_num(g["slope_med"])
            + COST_HIGH_ELEV * (np.nan_to_num(g["elev_med"]) > 4000)
            + rf * rainforest
            + COST_ARID * (np.nan_to_num(g["mi"], nan=1) < 0.1)
            + COST_COLD * (np.nan_to_num(g["gdd5"]) < 300)).astype("float64")
    river_cost = COST_RIVER + (COST_RIVER_TERRESTRIAL - COST_RIVER) * (1 - waterborne)
    cost = np.where(g["river_cell"] & land_any, np.minimum(cost, river_cost), cost)
    d_land = distance_transform_edt(~land_any) * CELL / 1000
    sea = np.where(d_land <= 100, COST_SEA_COASTAL, COST_SEA_OPEN)
    return np.where(land_any, cost, sea)


def cost_distances(cultures):
    surfaces = {}
    out = {}
    for name, c in cultures.items():
        wb = round(float(c.get("waterborne", DEFAULT_WATERBORNE)), 1)
        if wb not in surfaces:
            surfaces[wb] = cost_surface(wb)
        r, cc = rc_of([p[0] for p in c["centres"]], [p[1] for p in c["centres"]])
        m = MCP_Geometric(surfaces[wb], fully_connected=True)
        cum, _ = m.find_costs(list(zip(r, cc)))
        out[name] = (cum * CELL / 1000).astype("float32")      # flat-land-equivalent km
    return out


_NICHE = {}


def niche(cultures):
    """Per-culture ecological niche: NICHE_FLOOR..1 by the culture's own best crop package."""
    key = tuple(cultures)
    if key not in _NICHE:
        pk = ph.package_scores()
        out = []
        for n, c in cultures.items():
            nk = c.get("niche", c["packages"])
            if nk:
                best = np.nan_to_num(np.nanmax(np.stack([pk[p] for p in nk]), axis=0))
                out.append(NICHE_FLOOR + (1 - NICHE_FLOOR) * best)
            else:
                out.append(np.ones(pk["maize"].shape, "float32"))
        _NICHE[key] = np.stack(out).astype("float32")
    return _NICHE[key]


def influence(cd, cultures, reach_scale=None):
    names = list(cultures)
    reach_scale = reach_scale or {}
    I = np.stack([cultures[n]["strength"] * np.exp(-0.5 * (cd[n] / (cultures[n]["reach"] * reach_scale.get(n, 1.0))) ** 2)
                  for n in names]).astype("float32")
    return names, I * niche(cultures)


def classify(I):
    Ic = np.where(I >= NEGLIGIBLE_INFLUENCE, I, 0)
    tot = Ic.sum(axis=0)
    shares = Ic / np.maximum(tot, 1e-12)
    imax = I.max(axis=0)
    dom = np.where(imax >= UNCLAIMED_BELOW, I.argmax(axis=0), -1)
    srt = np.sort(I, axis=0)
    mixed = (dom >= 0) & (srt[-2] >= MIXED_RUNNER_UP * srt[-1])
    return shares, dom, imax, mixed


# ---------------------------------------------------------------------------
def canon_raster(scn, names):
    """Rasterise canon state polygons to the grid, coded by culture index (-1 = no canon state)."""
    if not scn.CANON_POLYGONS:
        return None
    g = ph.grid()
    gdf = gpd.read_file(ROOT / scn.CANON_POLYGONS)
    if hasattr(scn, "SLOVENE_WEST_LIMIT"):
        from shapely.geometry import box
        mask = gdf.state == "Словенское Царство"
        gdf.loc[mask, "geometry"] = gdf.loc[mask, "geometry"].intersection(box(scn.SLOVENE_WEST_LIMIT, -90, 0, 90))
    canon_to_idx = {}
    for i, n in enumerate(names):
        cn = scn.CULTURES[n].get("canon")
        if cn:
            canon_to_idx[cn] = i
    canon_to_idx["Словенское Царство"] = names.index("Slovene Tsardom")
    gdf = gdf[gdf.state.isin(canon_to_idx)].to_crs(CRS)
    shapes = [(geom, canon_to_idx[s]) for geom, s in zip(gdf.geometry, gdf.state) if not geom.is_empty]
    return rasterize(shapes, out_shape=g["land"].shape, transform=Affine(*g["transform"]), fill=-1, dtype="int16")


def canon_agreement(dom, canon, land, names):
    m = land & (canon >= 0)
    acc = float((dom[m] == canon[m]).mean())
    per = {}
    for i, n in enumerate(names):
        a, b = (dom == i) & land, (canon == i) & land
        if b.sum() == 0:
            continue
        per[n] = dict(iou=round(float((a & b).sum() / max((a | b).sum(), 1)), 2),
                      canon_cells=int(b.sum()), model_cells=int((a & m).sum()))
    # Cohen's kappa on canon-state cells
    labs = np.unique(np.r_[dom[m], canon[m]])
    po = acc
    pe = sum(((dom[m] == l).mean()) * ((canon[m] == l).mean()) for l in labs)
    return dict(accuracy=round(acc, 3), kappa=round(float((po - pe) / (1 - pe)), 3), per_culture=per)


def calibrate(cd, cultures, canon, land, iters=25):
    """Scale each culture's reach until its modelled territory matches the canon area."""
    names = list(cultures)
    scale = {n: 1.0 for n in names}
    for _ in range(iters):
        _, I = influence(cd, cultures, scale)
        _, dom, _, _ = classify(I)
        for i, n in enumerate(names):
            cc = ((canon == i) & land).sum()
            if cc == 0:
                continue
            inside = ((dom == i) & land & (canon >= 0)).sum()
            outside = ((dom == i) & land & (canon < 0)).sum()
            mc = inside + CALIB_OUTSIDE_WEIGHT * outside   # land the canon leaves blank counts partly
            ratio = np.clip(np.sqrt(cc / max(mc, 1)), 0.7, 1.4)
            scale[n] = float(np.clip(scale[n] * ratio, 0.3, 5.0))
    return scale


# ---------------------------------------------------------------------------
def select(score, lon, lat, n, spacing, taken=()):
    flat = score.ravel()
    order = np.argsort(np.where(np.isfinite(flat), flat, -np.inf))[::-1]
    lo, la = lon.ravel(), lat.ravel()
    chosen = list(taken)
    new = []
    for idx in order:
        if not np.isfinite(flat[idx]) or flat[idx] <= 0:
            break
        if chosen and haversine(lo[idx], la[idx], lo[chosen], la[chosen]).min() < spacing:
            continue
        chosen.append(idx)
        new.append(idx)
        if len(new) == n:
            break
    return np.array(new, dtype=int)


def hierarchy(score, lon, lat):
    t1 = select(score, lon, lat, TIER1_N, TIER1_SPACING_KM)
    t2 = select(score, lon, lat, TIER2_N, TIER2_SPACING_KM, taken=t1)
    return t1, t2


def scenario_surface(scn, shares, imax, base_pk, weights, weights_terr=None):
    names = list(scn.CULTURES)
    g = ph.grid()
    land = g["land"]
    best = []
    for n in names:
        pks = scn.CULTURES[n]["packages"]
        best.append(np.nanmax(np.stack([base_pk[p] for p in pks]), axis=0) if pks else np.full(land.shape, 0.1, "float32"))
    best = np.nan_to_num(np.stack(best))
    agro = np.where(land, (shares * best).sum(axis=0), np.nan)
    urb = (shares * np.array([scn.CULTURES[n]["urbanism"] for n in names])[:, None, None]).sum(axis=0)
    presence = np.clip(imax / 0.3, 0, 1) ** 0.5
    wb = (shares * np.array([scn.CULTURES[n].get("waterborne", DEFAULT_WATERBORNE) for n in names])[:, None, None]).sum(axis=0)
    C = ph.criteria(agro)
    weights_terr = weights_terr or ph.ahp(AHP_MATRIX_TERRESTRIAL)[0]
    base_score = wb * ph.wlc(C, weights) + (1 - wb) * ph.wlc(C, weights_terr)
    S = base_score * (0.35 + 0.65 * urb) * (0.5 + 0.5 * presence)
    S = np.where(ph.constraint(agro), S, np.nan)
    return S, C, agro, urb


def run(name):
    scn = importlib.import_module(f"scenarios.{name}")
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    g = ph.grid()
    land, lon, lat = g["land"], g["lon"], g["lat"]
    names = list(scn.CULTURES)
    base = ph.baseline()
    W = base["W"]

    cd = cost_distances(scn.CULTURES)
    canon = canon_raster(scn, names)
    summary = dict(scenario=scn.TITLE)
    scale = None
    if canon is not None:
        _, I0 = influence(cd, scn.CULTURES)
        summary["canon_agreement_a_priori"] = canon_agreement(classify(I0)[1], canon, land, names)
        scale = calibrate(cd, scn.CULTURES, canon, land)
        summary["reach_calibration"] = {k: round(v, 2) for k, v in scale.items() if abs(v - 1) > 1e-6}
    _, I = influence(cd, scn.CULTURES, scale)
    shares, dom, imax, mixed = classify(I)
    if canon is not None:
        summary["canon_agreement_calibrated"] = canon_agreement(dom, canon, land, names)

    S, C, agro, urb = scenario_surface(scn, shares, imax, base["packages"], W)
    t1, t2 = hierarchy(S, lon, lat)

    # ---- site table
    towns = pd.read_csv(DATA / "cities500.txt", sep="\t", header=None, usecols=[1, 4, 5, 8, 14],
                        names=["name", "lat", "lon", "cc", "pop"], quoting=3, low_memory=False)
    towns = towns[(towns["pop"] >= MODERN_CITY_MIN_POP) & (towns.lon < -25) & (towns.lon > -175)]
    towns = towns[~towns.name.isin(["Ironville"])]          # GeoNames population error (see v1)
    towns = towns.sort_values("pop", ascending=False).drop_duplicates("name")
    rows = []
    for tier, ids in ((1, t1), (2, t2)):
        for idx in ids:
            i, j = np.unravel_index(idx, land.shape)
            sh = shares[:, i, j]
            o = np.argsort(sh)[::-1]
            d = haversine(lon[i, j], lat[i, j], towns.lon.values, towns.lat.values)
            k = d.argmin()
            rows.append(dict(tier=tier, lon=round(float(lon[i, j]), 3), lat=round(float(lat[i, j]), 3),
                             score=round(float(S[i, j]), 3), **{c: round(float(C[c][i, j]), 2) for c in CRITERIA},
                             culture=names[dom[i, j]] if dom[i, j] >= 0 else "unclaimed",
                             share=round(float(sh[o[0]]), 2), second=names[o[1]], second_share=round(float(sh[o[1]]), 2),
                             mixed=bool(mixed[i, j]), nearest_modern=towns.iloc[k]["name"], modern_km=int(d[k]),
                             row=int(i), col=int(j)))
    sites = pd.DataFrame(rows).sort_values(["tier", "score"], ascending=[True, False]).reset_index(drop=True)
    sites.insert(0, "rank", np.arange(1, len(sites) + 1))

    # ---- capitals: a capital is not just the best town site, it must also be central
    # to its own realm. Capital score = sqrt(S) x own-territory market potential (Harris
    # 1954 with a 600 km kernel, computed only over the culture's own suitability mass).
    caps = []
    from scipy.signal import fftconvolve
    r_ = int(CAPITAL_RADIUS_KM * 1000 / CELL)
    yy, xx = np.mgrid[-r_:r_ + 1, -r_:r_ + 1]
    dk = np.hypot(xx, yy) * CELL / 1000
    kern = np.where(dk <= CAPITAL_RADIUS_KM, 1 / np.maximum(dk, MARKET_D0_KM), 0).astype("float32")
    S0 = np.nan_to_num(S)
    for ci, n in enumerate(names):
        zone = (dom == ci) & np.isfinite(S)
        if zone.sum() == 0:
            continue
        cent = fftconvolve(np.where(zone, S0, 0), kern, mode="same")
        cent = cent / max(cent[zone].max(), 1e-9)
        cs = np.where(zone, np.sqrt(S0) * cent, -1)
        k = int(np.argmax(cs))
        i, j = np.unravel_index(k, land.shape)
        caps.append(dict(culture=n, lon=round(float(lon[i, j]), 3), lat=round(float(lat[i, j]), 3), score=round(float(S[i, j]), 3),
                         centrality=round(float(cent[i, j]), 2), zone_cells=int(zone.sum())))
    caps = pd.DataFrame(caps)

    # ---- canon capitals check
    cc_rows = []
    rng = np.random.default_rng(0)
    for cname, clon, clat, cult in scn.CANON_CAPITALS:
        i, j = rc_of([clon], [clat])
        i, j = int(i[0]), int(j[0])
        model_cult = names[dom[i, j]] if dom[i, j] >= 0 else "unclaimed"
        d_site = float(haversine(clon, clat, sites.lon.values, sites.lat.values).min())
        cap = caps[caps.culture == cult]
        d_cap = float(haversine(clon, clat, cap.lon.values, cap.lat.values).min()) if len(cap) else np.nan
        # null model: a random point of the same culture's modelled territory
        ci = names.index(cult)
        zr, zc = np.where((dom == ci) & land)
        if len(zr):
            pick = rng.integers(0, len(zr), 200)
            dn = [haversine(lon[zr[p], zc[p]], lat[zr[p], zc[p]], sites.lon.values, sites.lat.values).min() for p in pick]
            d_null = float(np.median(dn))
        else:
            d_null = np.nan
        cc_rows.append(dict(capital=cname, canon_culture=cult, urban=scn.CULTURES[cult]["urbanism"] >= 0.5, model_culture=model_cult, culture_match=model_cult == cult,
                            km_to_nearest_site=round(d_site), km_to_model_capital=round(d_cap) if np.isfinite(d_cap) else None,
                            null_median_km=round(d_null) if np.isfinite(d_null) else None))
    canon_check = pd.DataFrame(cc_rows)

    # ---- weight sensitivity (Dirichlet around AHP)
    rng = np.random.default_rng(42)
    hits = np.zeros(len(sites))
    wv = np.array([W[c] for c in CRITERIA])
    WT, _, _, CRT = ph.ahp(AHP_MATRIX_TERRESTRIAL)
    shares_, imax_ = shares, imax
    for _ in range(60):
        wr = dict(zip(CRITERIA, rng.dirichlet(wv * 40)))
        wt = dict(zip(CRITERIA, rng.dirichlet(np.array([WT[c] for c in CRITERIA]) * 40)))
        S2, *_ = scenario_surface(scn, shares_, imax_, base["packages"], wr, wt)
        a1, a2 = hierarchy(S2, lon, lat)
        allx = np.r_[a1, a2]
        sl, sa = lon.ravel()[allx], lat.ravel()[allx]
        for k, r in sites.iterrows():
            if haversine(r.lon, r.lat, sl, sa).min() <= 60:
                hits[k] += 1
    sites["robustness"] = np.round(hits / 60, 2)

    summary.update(
        weights={k: round(float(v), 3) for k, v in W.items()}, CR=round(float(base["CR"]), 4),
        weights_terrestrial={k: round(float(v), 3) for k, v in WT.items()}, CR_terrestrial=round(float(CRT), 4),
        n_tier1=int((sites.tier == 1).sum()), n_tier2=int((sites.tier == 2).sum()),
        sites_by_culture=sites.culture.value_counts().to_dict(),
        tier1_by_culture=sites[sites.tier == 1].culture.value_counts().to_dict(),
        mixed_share_land=round(float(mixed[land].mean()), 3), unclaimed_share_land=round(float((dom[land] < 0).mean()), 3),
        canon_capitals=dict(n=len(canon_check), culture_match=round(float(canon_check.culture_match.mean()), 2),
                            median_km_to_site=float(canon_check.km_to_nearest_site.median()),
                            median_null_km=float(canon_check.null_median_km.median()),
                            within_150km=round(float((canon_check.km_to_nearest_site <= 150).mean()), 2),
                            urban_n=int(canon_check.urban.sum()),
                            urban_median_km_to_site=float(canon_check[canon_check.urban].km_to_nearest_site.median()),
                            urban_median_null_km=float(canon_check[canon_check.urban].null_median_km.median()),
                            median_km_to_model_capital=float(canon_check.km_to_model_capital.median())),
        robust_sites_ge_0_8=int((sites.robustness >= 0.8).sum()),
    )
    sites.to_csv(out / "sites.csv", index=False)
    caps.to_csv(out / "capitals_model.csv", index=False)
    canon_check.to_csv(out / "canon_capitals_check.csv", index=False)
    json.dump(summary, open(out / "summary.json", "w"), indent=2, ensure_ascii=False, default=float)
    np.savez_compressed(CACHE / f"{name}.npz", S=S, dom=dom, imax=imax, mixed=mixed, shares=shares.astype("float16"),
                        agro=agro, urb=urb, canon=canon if canon is not None else np.zeros(1))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("canon_agreement_a_priori",)}, indent=1,
                     ensure_ascii=False, default=float)[:3500])
    print(canon_check.to_string())
    return summary


if __name__ == "__main__":
    for n in sys.argv[1:] or ["zamorie", "slovene"]:
        run(n)
