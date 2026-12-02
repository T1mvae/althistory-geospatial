"""Step 2 - standardise criteria, weight them (AHP), model cultures, pick sites,
validate against real cities and test weight sensitivity.

Writes outputs/cache/model.npz and CSV tables in outputs/.
"""
import json
import numpy as np
import pandas as pd

from config import *

R_EARTH = 6371.0088


def fuzzy_dec(x, full, zero):
    """1 at x<=full, 0 at x>=zero, linear between (monotonically decreasing)."""
    return np.clip((zero - x) / (zero - full), 0, 1)


def fuzzy_inc(x, zero, full):
    """0 at x<=zero, 1 at x>=full, linear between (monotonically increasing)."""
    return np.clip((x - zero) / (full - zero), 0, 1)


def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(a))


def ahp(matrix):
    A = np.array(matrix, dtype=float)
    vals, vecs = np.linalg.eig(A)
    i = np.argmax(vals.real)
    w = np.abs(vecs[:, i].real)
    w = w / w.sum()
    n = len(A)
    ci = (vals[i].real - n) / (n - 1)
    ri = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12}[n]
    return w, vals[i].real, ci, (ci / ri if ri else 0.0)


def select_sites(score, lon, lat, n, spacing_km):
    order = np.argsort(np.where(np.isfinite(score), score, -np.inf), axis=None)[::-1]
    chosen = []
    flat_s, flat_lon, flat_lat = score.ravel(), lon.ravel(), lat.ravel()
    for idx in order:
        if not np.isfinite(flat_s[idx]) or flat_s[idx] <= 0:
            break
        if chosen:
            d = haversine(flat_lon[idx], flat_lat[idx], flat_lon[chosen], flat_lat[chosen])
            if d.min() < spacing_km:
                continue
        chosen.append(idx)
        if len(chosen) == n:
            break
    return np.array(chosen, dtype=int)


GEONAMES_ERRORS = {"Ironville"}   # population 288,649 in cities500 is a data error (small KY village)


def load_geonames(buffer=0.0):
    cols = ["id", "name", "ascii", "alt", "lat", "lon", "fclass", "fcode", "cc", "cc2", "a1", "a2", "a3", "a4",
            "pop", "elev", "dem", "tz", "mod"]
    df = pd.read_csv(DATA / "cities500.txt", sep="\t", header=None, names=cols, usecols=range(19),
                     dtype={"cc": str}, quoting=3, low_memory=False)
    df = df[df.cc.isin(["US", "CA"]) & (df.fclass == "P")]
    df = df[~df["name"].isin(GEONAMES_ERRORS)]
    df["name"] = df["name"].replace({"New South Memphis": "Memphis"})
    df = df[(df.lon >= LON_MIN - buffer) & (df.lon <= LON_MAX + buffer) &
            (df.lat >= LAT_MIN - buffer) & (df.lat <= LAT_MAX + buffer)]
    return df


def dedupe_towns(df, km=25):
    """Keep the largest place in each ~25 km neighbourhood (drops suburbs)."""
    df = df.sort_values("pop", ascending=False)
    keep = []
    for i, r in df.iterrows():
        if keep:
            d = haversine(r.lon, r.lat, df.loc[keep, "lon"].values, df.loc[keep, "lat"].values)
            if d.min() < km:
                continue
        keep.append(i)
    return df.loc[keep]


def auc(pos, neg):
    """Probability that a random real-city cell scores higher than a random land cell."""
    from scipy.stats import mannwhitneyu
    u = mannwhitneyu(pos, neg, alternative="two-sided").statistic
    return u / (len(pos) * len(neg))


def main():
    g = dict(np.load(CACHE / "grid.npz"))
    land, lon, lat = g["land"], g["lon"], g["lat"]

    # ---------------- criteria ----------------
    s_water = np.maximum(fuzzy_dec(g["major_km"], 0, MAJOR_WATER_ZERO_KM),
                         MINOR_WATER_WEIGHT * fuzzy_dec(g["water_km"], 0, MINOR_WATER_ZERO_KM))
    s_terrain = fuzzy_dec(g["slope_med"], SLOPE_FULL_DEG, SLOPE_ZERO_DEG)
    s_gdd = fuzzy_inc(g["gdd5"], GDD_ZERO, GDD_FULL)
    s_prec = fuzzy_inc(g["prec"], PREC_ZERO, PREC_FULL)
    s_climate = np.minimum(s_gdd, s_prec)            # limiting factor
    # hinterland: mean farming potential (terrain x climate) of land within 30 km
    from scipy.ndimage import convolve
    rad = int(HINTERLAND_RADIUS_KM * 1000 // CELL)
    yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    disk = ((xx ** 2 + yy ** 2) <= rad ** 2).astype(float)
    farm = np.where(land, np.nan_to_num(s_terrain * s_climate), 0.0)
    s_hinter = convolve(farm, disk, mode="constant") / np.maximum(convolve(land.astype(float), disk, mode="constant"), 1e-9)
    s_hinter = np.where(land, s_hinter, np.nan)
    constraint = land & (g["gdd5"] >= GDD_CONSTRAINT)

    w, lam, ci, cr = ahp(AHP_MATRIX)
    W = dict(zip(CRITERIA, w))
    S = {"water": s_water, "climate": s_climate, "hinterland": s_hinter, "terrain": s_terrain}
    wlc = sum(W[c] * S[c] for c in CRITERIA)
    suit = np.where(constraint, wlc, np.nan)

    # legacy formula from the 2025 notebook, for the comparison figure
    def bell(v, c, s):
        return np.exp(-((v - c) ** 2) / (2 * s ** 2))
    legacy_clim = (bell(g["legacy_tsum"], 18, 5) + bell(g["prec"], 1000, 300)) / 2
    legacy_clim = np.where(land, legacy_clim, np.nan)

    # ---------------- cultures ----------------
    names = list(CULTURES)
    K = len(names)
    kern = np.zeros((K,) + lon.shape, dtype="float32")
    for k, c in enumerate(names):
        for (clon, clat, sig) in CULTURES[c]:
            d = haversine(lon, lat, clon, clat)
            kern[k] = np.maximum(kern[k], np.exp(-0.5 * (d / sig) ** 2))
    kern = np.maximum(kern, 1e-12)
    shares = kern / kern.sum(axis=0)
    dominant = shares.argmax(axis=0)
    top = shares.max(axis=0)
    ent = -(shares * np.log(shares)).sum(axis=0) / np.log(K)
    mixed = land & (top < MIXED_TOP_SHARE)

    # ---------------- sites ----------------
    idx = select_sites(np.where(land, suit, np.nan), lon, lat, N_SITES, MIN_SPACING_KM)
    r, c_ = np.unravel_index(idx, lon.shape)
    towns = load_geonames()
    ref = load_geonames(buffer=3.0)   # nearest-city lookup may cross the study-area edge (e.g. Memphis)
    big = dedupe_towns(ref[ref["pop"] >= MODERN_CITY_MIN_POP])
    rows = []
    for rank, (i, j) in enumerate(zip(r, c_), 1):
        d = haversine(lon[i, j], lat[i, j], big.lon.values, big.lat.values)
        n = d.argmin()
        sh = shares[:, i, j]
        o = np.argsort(sh)[::-1]
        rows.append(dict(rank=rank, lon=round(float(lon[i, j]), 3), lat=round(float(lat[i, j]), 3),
                         suitability=round(float(suit[i, j]), 3),
                         water=round(float(s_water[i, j]), 2), climate=round(float(s_climate[i, j]), 2),
                         terrain=round(float(s_terrain[i, j]), 2), hinterland=round(float(s_hinter[i, j]), 2),
                         major_km=round(float(g["major_km"][i, j]), 1),
                         water_km=round(float(g["water_km"][i, j]), 1), gdd5=int(g["gdd5"][i, j]),
                         slope_deg=round(float(g["slope_med"][i, j]), 2),
                         nearest_city=big.iloc[n]["name"], nearest_cc=big.iloc[n]["cc"],
                         dist_km=round(float(d[n]), 0),
                         dominant=names[o[0]], dominant_share=round(float(sh[o[0]]), 2),
                         second=names[o[1]], second_share=round(float(sh[o[1]]), 2),
                         mixed=bool(sh[o[0]] < MIXED_TOP_SHARE), row=int(i), col=int(j)))
    sites = pd.DataFrame(rows)
    sites.to_csv(OUT / "candidate_sites.csv", index=False)

    # ---------------- validation vs. real cities ----------------
    val = dedupe_towns(towns[towns["pop"] >= VALIDATION_MIN_POP])
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    gt = g["transform"]
    x, y = t.transform(val.lon.values, val.lat.values)
    vc = ((x - gt[2]) / gt[0]).astype(int)
    vr = ((y - gt[5]) / gt[4]).astype(int)
    ok = (vr >= 0) & (vr < lon.shape[0]) & (vc >= 0) & (vc < lon.shape[1])
    vr, vc = vr[ok], vc[ok]
    ok2 = land[vr, vc]
    vr, vc = vr[ok2], vc[ok2]
    pos_mask = np.zeros_like(land)
    pos_mask[vr, vc] = True
    neg_mask = land & ~pos_mask
    validation = {}
    layers = {"suitability (WLC)": np.where(land, wlc, np.nan), "water": s_water, "climate": s_climate,
              "terrain": s_terrain, "hinterland": s_hinter, "legacy climate score (2025)": legacy_clim}
    for name, a in layers.items():
        validation[name] = round(float(auc(a[pos_mask], a[neg_mask])), 3)
    validation["n_cities"] = int(pos_mask.sum())
    # share of real cities inside the top 20 % of suitable land
    thr = np.nanpercentile(wlc[land], 80)
    validation["share_cities_in_top20pct"] = round(float((wlc[pos_mask] >= thr).mean()), 3)

    # ---------------- sensitivity of weights ----------------
    rng = np.random.default_rng(42)
    n_runs = 300
    hits = np.zeros(len(sites))
    spearman = []
    from scipy.stats import spearmanr
    base_flat = wlc[land]
    sample = rng.choice(base_flat.size, 5000, replace=False)
    for _ in range(n_runs):
        wr = rng.dirichlet(np.array(w) * 30)
        alt = sum(wr[k] * S[c] for k, c in enumerate(CRITERIA))
        alt_s = np.where(constraint, alt, np.nan)
        spearman.append(spearmanr(base_flat[sample], alt[land][sample]).statistic)
        sel = select_sites(np.where(land, alt_s, np.nan), lon, lat, N_SITES, MIN_SPACING_KM)
        sr, sc = np.unravel_index(sel, lon.shape)
        for k, rr in sites.iterrows():
            d = haversine(rr.lon, rr.lat, lon[sr, sc], lat[sr, sc])
            if d.min() <= 50:
                hits[k] += 1
    sites["robustness"] = np.round(hits / n_runs, 2)
    sites.to_csv(OUT / "candidate_sites.csv", index=False)

    # equal-weights and legacy-weights alternatives, for the report
    alts = {}
    for label, ww in {"equal (1/4 each)": [0.25] * 4, "no hinterland, 0.4/0.3/0/0.3": [0.4, 0.3, 0.0, 0.3]}.items():
        alt = sum(ww[k] * S[c] for k, c in enumerate(CRITERIA))
        alt_s = np.where(constraint, alt, np.nan)
        sel = select_sites(np.where(land, alt_s, np.nan), lon, lat, N_SITES, MIN_SPACING_KM)
        sr, sc = np.unravel_index(sel, lon.shape)
        same = sum(haversine(rr.lon, rr.lat, lon[sr, sc], lat[sr, sc]).min() <= 50 for _, rr in sites.iterrows())
        alts[label] = int(same)

    summary = dict(
        weights={k: round(float(v), 3) for k, v in W.items()}, lambda_max=round(float(lam), 4),
        CI=round(float(ci), 4), CR=round(float(cr), 4),
        validation=validation,
        sensitivity=dict(runs=n_runs, spearman_median=round(float(np.median(spearman)), 3),
                         spearman_min=round(float(np.min(spearman)), 3),
                         sites_robust_ge_0_8=int((sites.robustness >= 0.8).sum()),
                         sites_robust_lt_0_5=int((sites.robustness < 0.5).sum()),
                         overlap_with_alternatives=alts),
        land_cells=int(land.sum()), constrained_out=int((land & ~constraint).sum()),
        mixed_cells=int(mixed.sum()), mixed_share=round(float(mixed.sum() / land.sum()), 3),
        sites_lat_max=float(sites.lat.max()), sites_north_of_50=int((sites.lat > 50).sum()),
        culture_counts=sites.dominant.value_counts().to_dict(),
        mixed_sites=int(sites.mixed.sum()),
    )
    json.dump(summary, open(OUT / "model_summary.json", "w"), indent=2)
    print(json.dumps(summary, indent=2))

    np.savez_compressed(CACHE / "model.npz", s_water=s_water, s_terrain=s_terrain, s_climate=s_climate, s_hinter=s_hinter,
                        s_gdd=s_gdd, s_prec=s_prec, constraint=constraint, wlc=wlc, suit=suit,
                        legacy_clim=legacy_clim, shares=shares, dominant=dominant, top=top, ent=ent,
                        mixed=mixed, val_r=vr, val_c=vc)
    pd.DataFrame(dict(culture=names,
                      centres=[", ".join(f"({a:.1f}, {b:.1f})" for a, b, _ in CULTURES[n]) for n in names],
                      sigma_km=[", ".join(str(s) for *_, s in CULTURES[n]) for n in names],
                      land_cells_dominant=[int(((dominant == k) & land).sum()) for k in range(K)])
                 ).to_csv(OUT / "culture_parameters.csv", index=False)
    print(sites.head(25).to_string())


if __name__ == "__main__":
    main()
