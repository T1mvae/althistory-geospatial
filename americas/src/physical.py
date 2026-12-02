"""Criteria of the physical model and the agricultural packages."""
import numpy as np
from scipy.ndimage import convolve
from scipy.signal import fftconvolve

from config import *

_G = None


def grid():
    global _G
    if _G is None:
        _G = dict(np.load(CACHE / "grid.npz"))
    return _G


def lin_inc(x, zero, full):
    return np.clip((x - zero) / (full - zero), 0, 1)


def lin_dec(x, full, zero):
    return np.clip((zero - x) / (zero - full), 0, 1)


def trapezoid(x, a, b, c, d):
    return np.minimum(lin_inc(x, a, b), lin_dec(x, c, d))


def package_scores(g=None):
    """0-1 suitability of each crop complex (Table 2 of the v2 report)."""
    g = g or grid()
    mi_raw = np.clip(g["mi"], 0, 5)
    ir = IRRIGATION
    oasis = (mi_raw < ir["mi_below"]) & (np.nan_to_num(g["water"]) >= ir["water_min"])
    mi = np.where(oasis, np.maximum(mi_raw, ir["mi_eff"]), mi_raw)
    P = PACKAGES
    out = {}
    c = P["cereals"]
    cer = np.minimum(lin_inc(g["gdd5"], *c["gdd5"]), lin_inc(mi, *c["mi"]))
    hot_humid = (g["tmin_month"] >= 20) & (mi > 1.2)          # wet tropics: grains fail
    out["cereals"] = np.where(hot_humid, cer * c["hot_humid_penalty"], cer)
    m = P["maize"]
    out["maize"] = np.minimum.reduce([lin_inc(g["gdd10"], *m["gdd10"]), lin_inc(g["warm_months"], *m["warm_months"]),
                                      lin_inc(mi, *m["mi"])])
    a = P["andean"]
    trop = np.abs(g["lat"]) <= a["lat_abs_max"]
    out["andean"] = np.where(trop, np.minimum.reduce([trapezoid(g["elev_med"], *a["elev"]), trapezoid(g["tmean"], *a["tmean"]),
                                                       lin_inc(mi, *a["mi"])]), 0)
    t = P["tropical"]
    out["tropical"] = np.minimum(lin_inc(g["tmin_month"], *t["tmin_month"]), lin_inc(mi, *t["mi"]))
    p = P["potato"]
    out["potato"] = np.minimum(lin_inc(g["gdd5"], *p["gdd5"]), lin_inc(mi, *p["mi"]))
    out["irrigated"] = (oasis & (g["gdd10"] >= ir["gdd10_min"])).astype("float32")
    soil = humid_tropics_factor(g)
    for k in out:
        out[k] = np.where(g["land"], out[k] * soil, np.nan).astype("float32")
    return out


def humid_tropics_factor(g=None):
    """Soil limit of the ever-wet lowland tropics (1 = no limit)."""
    g = g or grid()
    h = HUMID_TROPICS
    wet_lowland = (g["tmin_month"] >= h["tmin_month"]) & (np.nan_to_num(g["elev_med"]) <= h["elev_max"])
    seasonal = lin_inc(g["dry_months"], *h["dry_months"])
    f = h["floor"] + (1 - h["floor"]) * seasonal
    varzea = np.nan_to_num(g["d_nav"], nan=1e9) <= h["varzea_km"]
    f = np.where(varzea, np.maximum(f, h["varzea_floor"]), f)
    return np.where(wet_lowland, f, 1.0).astype("float32")


def disk(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return ((xx ** 2 + yy ** 2) <= r ** 2).astype("float32")


def focal_mean(a, land, radius_km):
    r = max(1, int(round(radius_km * 1000 / CELL)))
    k = disk(r)
    num = convolve(np.where(land, np.nan_to_num(a), 0).astype("float32"), k, mode="constant")
    den = convolve(land.astype("float32"), k, mode="constant")
    return np.where(land, num / np.maximum(den, 1e-6), np.nan)


def market_potential(mass, land):
    """Harris (1954): MP_i = sum_j M_j / max(d_ij, d0), j within 300 km. Scaled to 0-1 by the 99th percentile."""
    r = int(MARKET_RADIUS_KM * 1000 / CELL)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    d = np.hypot(xx, yy) * CELL / 1000
    k = np.where(d <= MARKET_RADIUS_KM, 1 / np.maximum(d, MARKET_D0_KM), 0).astype("float32")
    mp = fftconvolve(np.where(land, np.nan_to_num(mass), 0), k, mode="same")
    mp = np.where(land, mp, np.nan)
    return np.clip(mp / np.nanpercentile(mp[land], 99), 0, 1)


def criteria(agro):
    """All six criteria for a given agro surface (baseline or scenario-specific)."""
    g = grid()
    land = g["land"]
    terrain = lin_dec(g["slope_med"], SLOPE_FULL_DEG, SLOPE_ZERO_DEG)
    farm = agro * lin_dec(g["slope_med"], SLOPE_FULL_DEG, FARM_SLOPE_ZERO_DEG)
    hinter = focal_mean(farm, land, HINTERLAND_RADIUS_KM)
    market = market_potential(farm, land)
    C = dict(water=g["water"], nodality=g["nodality"], agro=agro, hinterland=hinter, market=market, terrain=terrain)
    return {k: np.where(land, v, np.nan).astype("float32") for k, v in C.items()}


def constraint(agro):
    g = grid()
    return g["land"] & (g["elev_max"] < ELEV_MAX_M + 700) & (g["elev_med"] < ELEV_MAX_M) & (agro > 0.05)


def ahp(matrix=AHP_MATRIX):
    A = np.array(matrix, float)
    vals, vecs = np.linalg.eig(A)
    i = np.argmax(vals.real)
    w = np.abs(vecs[:, i].real)
    w /= w.sum()
    n = len(A)
    ci = (vals[i].real - n) / (n - 1)
    ri = {3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}[n]
    return dict(zip(CRITERIA, w)), vals[i].real, ci, ci / ri


def wlc(C, weights):
    return sum(weights[k] * C[k] for k in CRITERIA)


def baseline():
    """Physical suitability with every crop package available (the 'real-world' test)."""
    pk = package_scores()
    agro = np.nanmax(np.stack([pk[k] for k in ["cereals", "maize", "andean", "tropical"]]), axis=0)
    C = criteria(agro)
    W, lam, ci, cr = ahp()
    S = np.where(constraint(agro), wlc(C, W), np.nan)
    return dict(C=C, S=S, W=W, lam=lam, CI=ci, CR=cr, packages=pk, agro=agro)
