"""Step 3 (v2): validation of the physical model against real settlement history.

1. AUC of the physical baseline for 66 historical cities (pre-1700, one per 20 km cell)
   and for modern cities >= 100k (GeoNames), split by period.
2. Ablation: how much each v2 mechanism (humid-tropics soil limit, irrigation) adds.
3. Empirical weights: L2 logistic regression of historical-city presence on the six
   criteria, scored with spatial block cross-validation (1000 km blocks) and compared
   with the expert AHP weights.
4. Weight uncertainty: AUC across 500 Dirichlet draws around the AHP weights.
"""
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from config import *
import physical as ph
from model import rc_of

OUTV = OUT / "validation"
OUTV.mkdir(parents=True, exist_ok=True)


def auc(score, cells, land):
    """AUC = P(score at a city cell > score at a random land cell) (Mann-Whitney)."""
    s = np.nan_to_num(score, nan=0.0)
    pos = s[cells]
    bg = s[land]
    return float(roc_auc_score(np.r_[np.ones(len(pos)), np.zeros(len(bg))], np.r_[pos, bg]))


def city_cells(df, land):
    r, c = rc_of(df.lon.values, df.lat.values)
    df = df.assign(r=r, c=c)
    df = df[(df.r >= 0) & (df.r < land.shape[0]) & (df.c >= 0) & (df.c < land.shape[1])]
    df = df[land[df.r, df.c]].drop_duplicates(["r", "c"])
    return df


def baseline_with(**over):
    saved = {k: getattr(ph, k) for k in over}
    for k, v in over.items():
        setattr(ph, k, v)
    try:
        return ph.baseline()
    finally:
        for k, v in saved.items():
            setattr(ph, k, v)


def main():
    g = ph.grid()
    land = g["land"]
    base = ph.baseline()
    S, C, W = base["S"], base["C"], base["W"]

    hist = city_cells(pd.read_csv(ROOT / "reference" / "historical_cities.csv"), land)
    towns = pd.read_csv(DATA / "cities500.txt", sep="\t", header=None, usecols=[1, 4, 5, 14],
                        names=["name", "lat", "lon", "pop"], quoting=3, low_memory=False)
    towns = towns[(towns["pop"] >= VALIDATION_MIN_POP) & (towns.lon < -25) & (towns.lon > -175)
                  & ~towns.name.isin(["Ironville"])]
    modern = city_cells(towns, land)
    sets = {"historical (all, pre-1700)": hist,
            "pre-Columbian": hist[hist.period == "pre-Columbian"],
            "colonial (1500-1700)": hist[hist.period == "colonial"],
            "modern >= 100k": modern}
    res = dict(n={k: int(len(v)) for k, v in sets.items()})

    # 1. AUC of the baseline, and of each criterion alone
    rows = []
    for k, df in sets.items():
        cells = (df.r.values, df.c.values)
        row = dict(set=k, n=len(df), baseline=auc(S, cells, land))
        for c in CRITERIA:
            row[c] = auc(C[c], cells, land)
        rows.append(row)
    tab = pd.DataFrame(rows).round(3)
    tab.to_csv(OUTV / "auc_by_set.csv", index=False)
    res["auc"] = tab.set_index("set")["baseline"].to_dict()

    # by region (historical)
    reg = {}
    for rg, df in hist.groupby("region"):
        if len(df) >= 5:
            reg[rg] = dict(n=int(len(df)), auc=round(auc(S, (df.r.values, df.c.values), land), 3))
    res["auc_historical_by_region"] = reg

    # 2. ablation
    abl = []
    variants = {
        "v2 full": {},
        "no humid-tropics soil limit": dict(HUMID_TROPICS={**HUMID_TROPICS, "floor": 1.0, "varzea_floor": 1.0}),
        "no irrigation": dict(IRRIGATION={**IRRIGATION, "mi_eff": 0.0}),
        "neither (v1-like agro)": dict(HUMID_TROPICS={**HUMID_TROPICS, "floor": 1.0, "varzea_floor": 1.0},
                                       IRRIGATION={**IRRIGATION, "mi_eff": 0.0}),
    }
    for name, over in variants.items():
        b = baseline_with(**over) if over else base
        abl.append(dict(variant=name, **{k: round(auc(b["S"], (df.r.values, df.c.values), land), 3) for k, df in sets.items()}))
    W20 = ph.ahp(AHP_MATRIX_V20)[0]
    S_20 = np.where(ph.constraint(base["agro"]), ph.wlc(C, W20), np.nan)
    abl.append(dict(variant="v2.0 a-priori AHP (agro < water)", **{k: round(auc(S_20, (df.r.values, df.c.values), land), 3) for k, df in sets.items()}))
    WT = ph.ahp(AHP_MATRIX_TERRESTRIAL)[0]
    S_t = np.where(ph.constraint(base["agro"]), ph.wlc(C, WT), np.nan)
    abl.append(dict(variant="terrestrial weight set", **{k: round(auc(S_t, (df.r.values, df.c.values), land), 3) for k, df in sets.items()}))
    eq = {c: 1 / len(CRITERIA) for c in CRITERIA}
    S_eq = np.where(ph.constraint(base["agro"]), ph.wlc(C, eq), np.nan)
    abl.append(dict(variant="equal weights", **{k: round(auc(S_eq, (df.r.values, df.c.values), land), 3) for k, df in sets.items()}))
    abl = pd.DataFrame(abl)
    abl.to_csv(OUTV / "ablation.csv", index=False)
    res["ablation"] = abl.set_index("variant").to_dict(orient="index")

    # 3. empirical weights - logistic regression with spatial block CV
    rng = np.random.default_rng(7)
    lr_, lc_ = np.where(land & np.isfinite(S))
    pick = rng.choice(len(lr_), 6000, replace=False)
    bg = pd.DataFrame(dict(r=lr_[pick], c=lc_[pick], y=0))
    pres = pd.DataFrame(dict(r=hist.r.values, c=hist.c.values, y=1))
    d = pd.concat([pres, bg], ignore_index=True)
    X = np.column_stack([np.nan_to_num(C[c][d.r, d.c]) for c in CRITERIA])
    y = d.y.values
    block = int(1_000_000 / CELL)
    groups = (d.r // block).astype(str) + "_" + (d.c // block).astype(str)
    ahp_score = X @ np.array([W[c] for c in CRITERIA])
    gkf = GroupKFold(n_splits=5)
    cv = []
    for tr, te in gkf.split(X, y, groups):
        if y[te].sum() == 0:
            continue
        m = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(X[tr], y[tr])
        cv.append(dict(logit=roc_auc_score(y[te], m.predict_proba(X[te])[:, 1]), ahp=roc_auc_score(y[te], ahp_score[te]),
                       n_pos=int(y[te].sum())))
    cv = pd.DataFrame(cv)
    m = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(X, y)
    coef = np.clip(m.coef_[0], 0, None)
    emp = coef / coef.sum() if coef.sum() > 0 else coef
    res["empirical_weights"] = dict(
        coef_raw={c: round(float(v), 3) for c, v in zip(CRITERIA, m.coef_[0])},
        weights_nonneg_normalised={c: round(float(v), 3) for c, v in zip(CRITERIA, emp)},
        ahp={c: round(float(W[c]), 3) for c in CRITERIA},
        spatial_cv_auc_logit=round(float(cv.logit.mean()), 3), spatial_cv_auc_ahp=round(float(cv.ahp.mean()), 3),
        folds=cv.round(3).to_dict(orient="records"),
    )

    # 4. AUC under weight uncertainty
    rng = np.random.default_rng(42)
    wv = np.array([W[c] for c in CRITERIA])
    hc = (hist.r.values, hist.c.values)
    mc = (modern.r.values, modern.c.values)
    cons = ph.constraint(base["agro"])
    a_h, a_m = [], []
    for _ in range(500):
        w = dict(zip(CRITERIA, rng.dirichlet(wv * 40)))
        s2 = np.where(cons, ph.wlc(C, w), np.nan)
        a_h.append(auc(s2, hc, land))
        a_m.append(auc(s2, mc, land))
    res["auc_weight_uncertainty"] = dict(
        historical=dict(p5=round(float(np.percentile(a_h, 5)), 3), median=round(float(np.median(a_h)), 3),
                        p95=round(float(np.percentile(a_h, 95)), 3)),
        modern=dict(p5=round(float(np.percentile(a_m, 5)), 3), median=round(float(np.median(a_m)), 3),
                    p95=round(float(np.percentile(a_m, 95)), 3)))
    np.save(OUTV / "auc_draws.npy", np.array([a_h, a_m]))

    # per-city percentile of the baseline (for the report table)
    s = np.nan_to_num(S)
    landv = np.sort(s[land])
    hist = hist.assign(score=np.round(s[hist.r, hist.c], 3),
                       percentile=np.round(np.searchsorted(landv, s[hist.r, hist.c]) / len(landv) * 100, 1))
    hist.drop(columns=["r", "c"]).to_csv(OUTV / "historical_cities_scored.csv", index=False)
    res["historical_below_median"] = hist[hist.percentile < 50][["name", "percentile"]].to_dict(orient="records")

    json.dump(res, open(OUTV / "summary.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False)[:5000])
    print(tab.to_string())


if __name__ == "__main__":
    main()
