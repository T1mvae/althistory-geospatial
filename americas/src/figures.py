"""Step 4 (v2): report figures with full cartographic furniture.

Every map: LAEA projection (10N, 85W), graticule every 20 deg, scale bar (true at the
projection centre; the note gives the error elsewhere), north arrow, legend, sources.
"""
import importlib
import json
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import ListedColormap, LinearSegmentedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from pyproj import Transformer
from shapely.geometry import box

from config import *
import physical as ph

FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 9.5,
                     "axes.titleweight": "bold", "savefig.dpi": 200})

G = ph.grid()
gt = G["transform"]
H, W = G["land"].shape
EXT = [gt[2], gt[2] + W * gt[0], gt[5] + H * gt[4], gt[5]]
_rr, _cc = np.where(G["land"])
_m = 8
VIEW = [gt[2] + (_cc.min() - _m) * gt[0], gt[2] + (_cc.max() + _m) * gt[0],
        gt[5] + (_rr.max() + _m) * gt[4], gt[5] + (_rr.min() - _m) * gt[4]]
TO = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
INV = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
LAND = G["land"]

_clip = box(LON_MIN - 10, LAT_MIN - 5, LON_MAX + 10, LAT_MAX + 5)
COUNTRIES = gpd.read_file(DATA / "ne_10m_admin_0_countries/ne_10m_admin_0_countries.shp")
COUNTRIES = gpd.clip(COUNTRIES[COUNTRIES.intersects(_clip)], _clip).to_crs(CRS)
LAKES = gpd.read_file(DATA / "ne_10m_lakes/ne_10m_lakes.shp")
LAKES = LAKES[LAKES.intersects(_clip) & (LAKES.featurecla != "Reservoir") & (LAKES.scalerank <= 4)].to_crs(CRS)
HLAKES = gpd.read_file(ROOT / "reference/historical_lakes.geojson").to_crs(CRS)
RIVERS = gpd.read_file(DATA / "ne_10m_rivers_lake_centerlines/ne_10m_rivers_lake_centerlines.shp")
RIVERS = RIVERS[RIVERS.intersects(_clip) & (RIVERS.featurecla != "Lake Centerline") & (RIVERS.scalerank <= 6)].to_crs(CRS)
HIST = pd.read_csv(ROOT / "reference/historical_cities.csv")

OCEAN, LANDC = "#dfeaf2", "#f4f1ea"
SRC = ("Data: WorldClim 2.1 (climate 5′, elevation 30″); Natural Earth 1:10m; GeoNames. "
       "Projection: Lambert Azimuthal Equal-Area, centre 10°N 85°W.")
SCALE_NOTE = "Scale bar true at 10°N 85°W; directional error <8 % within 45° of the centre, up to ~20 % in Alaska/Patagonia."
SUIT = LinearSegmentedColormap.from_list("suit", ["#f7f4e9", "#f1d48a", "#e48a3c", "#b8322a", "#5e0f1f"])


def xy(lon, lat):
    return TO.transform(np.asarray(lon, float), np.asarray(lat, float))


def base(ax, land=True):
    ax.set_facecolor(OCEAN)
    if land:
        COUNTRIES.plot(ax=ax, color=LANDC, edgecolor="none", zorder=0)
    ax.set_xlim(VIEW[0], VIEW[1])
    ax.set_ylim(VIEW[2], VIEW[3])
    ax.set_aspect("equal")
    ax.set_xticks([]), ax.set_yticks([])


def overlay(ax, rivers=True, borders=True, label=True, lw=1.0):
    LAKES.plot(ax=ax, color=OCEAN, edgecolor="#6f9fc4", linewidth=0.25 * lw, zorder=5)
    HLAKES.plot(ax=ax, color="#bcd6ea", edgecolor="#3d7cc9", linewidth=0.3 * lw, linestyle="--", zorder=5)
    if rivers:
        RIVERS.plot(ax=ax, color="#3d7cc9", linewidth=0.35 * lw, zorder=6)
    if borders:
        COUNTRIES.boundary.plot(ax=ax, color="#666", linewidth=0.3 * lw, zorder=7)
    graticule(ax, label)


def graticule(ax, label=True):
    for lon in range(-160, -29, 20):
        lats = np.linspace(-60, 75, 200)
        x, y = xy(np.full_like(lats, lon), lats)
        ax.plot(x, y, color="#888", lw=0.3, ls=(0, (3, 3)), zorder=8)
        if label:
            k = np.argmin(np.abs(np.array(y) - VIEW[2]))
            if VIEW[0] < x[k] < VIEW[1] and abs(y[k] - VIEW[2]) < 2e5:
                ax.text(x[k], VIEW[2], f"{abs(lon)}°W", ha="center", va="bottom", fontsize=5.5, color="#444", zorder=9)
    for lat in range(-40, 71, 20):
        lons = np.linspace(-175, -25, 300)
        x, y = xy(lons, np.full_like(lons, lat))
        ax.plot(x, y, color="#888", lw=0.3, ls=(0, (3, 3)), zorder=8)
        if label:
            k = np.argmin(np.abs(np.array(x) - VIEW[0]))
            if VIEW[2] < y[k] < VIEW[3] and abs(x[k] - VIEW[0]) < 2e5:
                ax.text(VIEW[0], y[k], (f"{abs(lat)}°{'N' if lat > 0 else 'S'}" if lat else "0°"), ha="left", va="center",
                        fontsize=5.5, color="#444", zorder=9)


def furniture(ax, scale_km=2000, arrow=True, small=False):
    x0, x1, y0, y1 = VIEW
    w, h = x1 - x0, y1 - y0
    L = scale_km * 1000
    sx, sy = x0 + 0.05 * w, y0 + 0.045 * h
    seg = L / 4
    for i in range(4):
        ax.add_patch(plt.Rectangle((sx + i * seg, sy), seg, 0.006 * h, facecolor="k" if i % 2 == 0 else "w",
                                   edgecolor="k", lw=0.4, zorder=20))
    fs = 5 if small else 6
    for i, v in [(0, 0), (2, scale_km // 2), (4, scale_km)]:
        ax.text(sx + i * seg, sy + 0.01 * h, f"{v}", ha="center", va="bottom", fontsize=fs, zorder=20)
    ax.text(sx + L + 0.01 * w, sy + 0.003 * h, "km", fontsize=fs, va="center", zorder=20)
    if arrow:
        ax_x, ax_y = xy(-118.0, -8.0)          # open Pacific, close to the central meridian
        lon, lat = INV.transform(ax_x, ax_y)
        nx, ny = xy(lon, lat + 1.0)
        v = np.array([nx - ax_x, ny - ax_y])
        v = v / np.linalg.norm(v) * 0.04 * h
        ax.annotate("", xy=(ax_x + v[0], ax_y + v[1]), xytext=(ax_x, ax_y),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.6", lw=1.3, color="k"), zorder=21)
        ax.text(ax_x + v[0] * 1.3, ax_y + v[1] * 1.3, "N", ha="center", va="center", fontsize=fs + 2,
                fontweight="bold", zorder=21)


def raster(ax, a, cmap, vmin=0, vmax=1, alpha=1.0, mask=None, z=2):
    a = np.array(a, dtype=float)
    if mask is not None:
        a = np.where(mask, a, np.nan)
    return ax.imshow(a, extent=EXT, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax, alpha=alpha,
                     interpolation="nearest", zorder=z)


def notes(fig, extra=""):
    fig.text(0.01, 0.003, SRC + " " + SCALE_NOTE + (" " + extra if extra else ""), ha="left", va="bottom",
             fontsize=5.5, color="#555", wrap=True)


def save(fig, name):
    fig.savefig(FIG / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


def halo(t, w=2):
    t.set_path_effects([pe.withStroke(linewidth=w, foreground="white")])


# ---------------------------------------------------------------------------
def fig_study_area():
    fig, ax = plt.subplots(figsize=(6.6, 8.6))
    base(ax)
    el = np.where(LAND, G["elev_med"], np.nan)
    terr = LinearSegmentedColormap.from_list("t", ["#e9efd8", "#cfd8a6", "#d8c38a", "#b98f5e", "#8a6a4f", "#ffffff"])
    im = raster(ax, el, terr, 0, 4500)
    overlay(ax)
    for per, mk, col in [("pre-Columbian", "^", "#7b1f1f"), ("colonial", "o", "#1f3f7b")]:
        d = HIST[HIST.period == per]
        x, y = xy(d.lon, d.lat)
        ax.scatter(x, y, marker=mk, s=14, c=col, edgecolor="white", linewidth=0.4, zorder=12,
                   label=f"{per} city (validation, n={len(d)})")
    ax.legend(handles=ax.get_legend_handles_labels()[0] + [
        Line2D([], [], color="#3d7cc9", lw=1, label="navigable river (NE scalerank ≤ 6)"),
        Patch(facecolor="#bcd6ea", edgecolor="#3d7cc9", linestyle="--", label="lake drained after 1600 (Texcoco, Tulare)")],
        loc="lower left", bbox_to_anchor=(0.0, 0.08), fontsize=6, frameon=True)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01)
    cb.set_label("median elevation of 20 km cell (m)", fontsize=7)
    furniture(ax)
    ax.set_title("Fig. 1  Study area: the Americas on a 20 km equal-area grid")
    notes(fig)
    save(fig, "fig01_study_area.png")


def fig_criteria():
    base_ = ph.baseline()
    C = base_["C"]
    titles = dict(water="Water access (navigable, sheltered)", nodality="Nodality (confluences, mouths)",
                  agro="Agro-climate (best package)", hinterland="Farm hinterland (40 km)",
                  market="Market potential (300 km)", terrain="Town-site flatness")
    fig, axs = plt.subplots(2, 3, figsize=(9.5, 8.6))
    for ax, c in zip(axs.ravel(), CRITERIA):
        base(ax)
        a = C[c]
        if c == "nodality":                       # point features: dilate for display only
            from scipy.ndimage import maximum_filter
            a = maximum_filter(np.nan_to_num(a), size=3)
        im = raster(ax, a, "viridis", mask=LAND)
        overlay(ax, rivers=False, label=False, lw=0.6)
        furniture(ax, arrow=c == "water", small=True)
        ax.set_title(f"{titles[c]}\nw = {base_['W'][c]:.3f}", fontsize=8)
    fig.colorbar(im, ax=axs, fraction=0.02, pad=0.01, label="standardised score (0-1, fuzzy linear)")
    fig.suptitle("Fig. 2  The six standardised criteria (AHP weights v2.1, CR = %.3f)" % base_["CR"], fontweight="bold")
    notes(fig)
    save(fig, "fig02_criteria.png")


def fig_packages():
    pk = ph.package_scores()
    ht = ph.humid_tropics_factor()
    panels = [("cereals", "Old-World small grains"), ("maize", "Maize-beans-squash"), ("andean", "Andean highland complex"),
              ("tropical", "Tropical roots (manioc)"), ("potato", "Temperate potato"), ("soil", "Humid-tropics soil factor")]
    fig, axs = plt.subplots(2, 3, figsize=(9.5, 8.6))
    for ax, (k, t) in zip(axs.ravel(), panels):
        base(ax)
        a = ht if k == "soil" else pk[k]
        im = raster(ax, a, "YlGn" if k != "soil" else "RdYlGn", mask=LAND)
        overlay(ax, rivers=k == "soil", label=False, lw=0.6)
        furniture(ax, arrow=k == "cereals", small=True)
        ax.set_title(t, fontsize=8)
    fig.colorbar(im, ax=axs, fraction=0.02, pad=0.01, label="suitability / multiplier (0-1)")
    fig.suptitle("Fig. 3  Crop packages (after soil limit and irrigation) and the humid-tropics soil factor",
                 fontweight="bold")
    notes(fig, "Packages: thresholds in Table 2. Irrigation lifts the moisture limit next to rivers in dry land.")
    save(fig, "fig03_packages.png")


def fig_baseline():
    b = ph.baseline()
    v = json.load(open(OUT / "validation/summary.json"))
    fig, ax = plt.subplots(figsize=(6.6, 8.6))
    base(ax)
    im = raster(ax, b["S"], SUIT, 0, np.nanpercentile(b["S"], 99.5))
    overlay(ax)
    for per, mk in [("pre-Columbian", "^"), ("colonial", "o")]:
        d = HIST[HIST.period == per]
        x, y = xy(d.lon, d.lat)
        ax.scatter(x, y, marker=mk, s=13, facecolor="none", edgecolor="k", linewidth=0.6, zorder=12, label=f"{per} city")
    a = v["auc"]
    ax.text(0.02, 0.24, "AUC (city cell vs random land cell)\n"
            f"pre-1700, all: {a['historical (all, pre-1700)']:.3f}\npre-Columbian: {a['pre-Columbian']:.3f}\n"
            f"colonial: {a['colonial (1500-1700)']:.3f}\nmodern ≥100k: {a['modern >= 100k']:.3f}",
            transform=ax.transAxes, fontsize=6.5, va="top", bbox=dict(facecolor="white", alpha=0.85, lw=0.3), zorder=22)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 0.08), fontsize=6)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01, label="baseline suitability (all packages, no culture)")
    furniture(ax)
    ax.set_title("Fig. 4  Physical baseline suitability and real pre-1700 cities")
    notes(fig)
    save(fig, "fig04_baseline.png")


def fig_validation():
    v = json.load(open(OUT / "validation/summary.json"))
    abl = pd.read_csv(OUT / "validation/ablation.csv").set_index("variant")
    draws = np.load(OUT / "validation/auc_draws.npy")
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.6), gridspec_kw=dict(width_ratios=[1.5, 1, 1.1]))
    ax = axs[0]
    cols = ["historical (all, pre-1700)", "pre-Columbian", "colonial (1500-1700)", "modern >= 100k"]
    x = np.arange(len(abl))
    for i, c in enumerate(cols):
        ax.barh(x + i * 0.2 - 0.3, abl[c], height=0.2, label=c, color=["#5e0f1f", "#b8322a", "#e48a3c", "#7a8ea6"][i])
    ax.set_yticks(x)
    ax.set_yticklabels(abl.index, fontsize=6.5)
    ax.invert_yaxis()
    ax.axvline(0.5, color="k", lw=0.5, ls=":")
    ax.set_xlim(0.45, 0.85)
    ax.set_xlabel("AUC")
    ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    ax.set_title("a) Ablation: what each v2 mechanism adds", fontsize=8)
    ax = axs[1]
    ax.hist(draws[0], bins=30, color="#b8322a", alpha=0.7, label="pre-1700 cities")
    ax.hist(draws[1], bins=30, color="#7a8ea6", alpha=0.7, label="modern ≥100k")
    ax.set_xlabel("AUC")
    ax.set_ylabel("Dirichlet weight draws (n = 500)")
    ax.legend(fontsize=6)
    ax.set_title("b) AUC under weight uncertainty", fontsize=8)
    ax = axs[2]
    e = v["empirical_weights"]
    W21 = ph.ahp()[0]
    W20 = ph.ahp(AHP_MATRIX_V20)[0]
    x = np.arange(len(CRITERIA))
    ax.bar(x - 0.27, [W20[c] for c in CRITERIA], 0.27, label="AHP v2.0 (a priori)", color="#cccccc")
    ax.bar(x, [W21[c] for c in CRITERIA], 0.27, label="AHP v2.1 (adopted)", color="#b8322a")
    ax.bar(x + 0.27, [e["weights_nonneg_normalised"][c] for c in CRITERIA], 0.27, label="logistic (non-neg., normalised)",
           color="#7a8ea6")
    ax.set_xticks(x)
    ax.set_xticklabels(CRITERIA, rotation=35, fontsize=6.5)
    ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=1)
    ax.set_title(f"c) Expert vs empirical weights\nspatial-CV AUC: logistic {e['spatial_cv_auc_logit']:.2f}, "
                 f"AHP {e['spatial_cv_auc_ahp']:.2f}", fontsize=8)
    fig.suptitle("Fig. 5  Validation of the physical model", fontweight="bold", y=1.03)
    save(fig, "fig05_validation.png")


# ---------------------------------------------------------------------------
def scenario_data(name):
    scn = importlib.import_module(f"scenarios.{name}")
    z = dict(np.load(CACHE / f"{name}.npz"))
    sites = pd.read_csv(OUT / name / "sites.csv")
    caps = pd.read_csv(OUT / name / "capitals_model.csv")
    summ = json.load(open(OUT / name / "summary.json"))
    return scn, z, sites, caps, summ


def fig_cultures(name, num):
    scn, z, sites, caps, summ = scenario_data(name)
    names = list(scn.CULTURES)
    cols = [scn.CULTURES[n]["color"] for n in names]
    dom = z["dom"].astype(float)
    dom[~LAND] = np.nan
    fig, ax = plt.subplots(figsize=(7.2, 8.8))
    base(ax)
    raster(ax, np.where(dom >= 0, dom, np.nan), ListedColormap(cols), -0.5, len(names) - 0.5)
    raster(ax, np.where((dom < 0) & LAND, 1, np.nan), ListedColormap(["#d9d9d9"]), 0, 1)
    mixed = np.where(LAND, z["mixed"], False).astype(float)
    ax.contourf(mixed, levels=[0.5, 1.5], hatches=["/////"], colors="none", extent=EXT, origin="upper", zorder=3)
    overlay(ax)
    for cname, lo, la, cult in scn.CANON_CAPITALS:
        x, y = xy(lo, la)
        ax.scatter(x, y, marker="*", s=40, c="gold", edgecolor="k", linewidth=0.5, zorder=14)
    x, y = xy(caps.lon, caps.lat)
    ax.scatter(x, y, marker="s", s=12, c="white", edgecolor="k", linewidth=0.6, zorder=13)
    present = [i for i in range(len(names)) if (z["dom"][LAND] == i).sum() > 30]
    handles = [Patch(facecolor=cols[i], label=names[i]) for i in present]
    handles += [Patch(facecolor="#d9d9d9", label="unclaimed (influence < %.2f)" % UNCLAIMED_BELOW),
                Patch(facecolor="none", hatch="/////", label="frontier: runner-up ≥ 2/3 of leader"),
                Line2D([], [], marker="*", ls="", mfc="gold", mec="k", ms=8, label="canon capital"),
                Line2D([], [], marker="s", ls="", mfc="white", mec="k", ms=5, label="model capital (centrality)")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=5.8, frameon=False)
    furniture(ax)
    ca = summ.get("canon_agreement_calibrated")
    sub = f"  (canon agreement {ca['accuracy']:.2f}, κ = {ca['kappa']:.2f})" if ca else ""
    ax.set_title(f"Fig. {num}  {scn.TITLE}: modelled cultural realms{sub}", fontsize=9)
    notes(fig, "Influence = strength × exp(-½(cost-distance / reach)²) × ecological niche; culture-specific friction.")
    save(fig, f"fig{num:02d}_{name}_cultures.png")


def fig_canon_vs_model(name, num):
    scn, z, sites, caps, summ = scenario_data(name)
    if not scn.CANON_POLYGONS:
        return
    names = list(scn.CULTURES)
    cols = [scn.CULTURES[n]["color"] for n in names]
    canon = z["canon"].astype(float)
    dom = z["dom"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 6.4))
    sub = [("Canon map (AtlasForge, 1470), rasterised", canon), ("Model (calibrated reach)", dom.astype(float))]
    win = xy([-125, -32], [-25, 55])
    for ax, (t, a) in zip(axs, sub):
        base(ax)
        a = np.where(LAND, a, np.nan)
        raster(ax, np.where(a >= 0, a, np.nan), ListedColormap(cols), -0.5, len(names) - 0.5)
        overlay(ax, label=False)
        ax.set_xlim(win[0][0], win[0][1])
        ax.set_ylim(win[1][0], win[1][1])
        ax.set_title(t, fontsize=8)
    agree = (canon >= 0) & LAND
    ca = summ["canon_agreement_calibrated"]
    axs[1].text(0.02, 0.02, f"accuracy {ca['accuracy']:.2f}, κ {ca['kappa']:.2f}\n(on {int(agree.sum())} canon-state cells)",
                transform=axs[1].transAxes, fontsize=6.5, bbox=dict(facecolor="white", alpha=0.85, lw=0.3), zorder=22)
    for ax in axs:
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        L = 1000e3
        ax.plot([x0 + 0.05 * (x1 - x0), x0 + 0.05 * (x1 - x0) + L], [y0 + 0.08 * (y1 - y0)] * 2, color="k", lw=2, zorder=20)
        ax.text(x0 + 0.05 * (x1 - x0) + L / 2, y0 + 0.095 * (y1 - y0), "1000 km", ha="center", fontsize=6, zorder=20)
    fig.suptitle(f"Fig. {num}  Slovene world: canon state map vs model", fontweight="bold")
    notes(fig, "Slovene Tsardom cut at 97°W per canon text; the north arrow is omitted (north is up within ±10° here).")
    save(fig, f"fig{num:02d}_{name}_canon_vs_model.png")


def fig_sites(name, num):
    scn, z, sites, caps, summ = scenario_data(name)
    fig, ax = plt.subplots(figsize=(7.2, 8.8))
    base(ax)
    im = raster(ax, z["S"], SUIT, 0, np.nanpercentile(z["S"], 99.5))
    overlay(ax)
    t2 = sites[sites.tier == 2]
    t1 = sites[sites.tier == 1]
    x, y = xy(t2.lon, t2.lat)
    ax.scatter(x, y, s=10, c=t2.robustness, cmap="Greys", vmin=0, vmax=1, edgecolor="k", linewidth=0.3, zorder=12)
    x, y = xy(t1.lon, t1.lat)
    sc = ax.scatter(x, y, s=42, c=t1.robustness, cmap="Greys", vmin=0, vmax=1, marker="D", edgecolor="k", linewidth=0.6, zorder=13)
    for k, r in t1.head(12).iterrows():
        tx = ax.text(*xy(r.lon, r.lat), f" {r['rank']}", fontsize=6, zorder=14, va="center")
        halo(tx)
    ax.legend(handles=[Line2D([], [], marker="D", ls="", mfc="#888", mec="k", ms=6, label="tier 1: great city (≥ 450 km apart)"),
                       Line2D([], [], marker="o", ls="", mfc="#888", mec="k", ms=4, label="tier 2: regional centre (≥ 150 km)")],
              loc="lower left", bbox_to_anchor=(0, 0.08), fontsize=6)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.01, label="scenario suitability")
    cb = fig.colorbar(sc, ax=ax, fraction=0.03, pad=0.07, orientation="horizontal")
    cb.set_label("robustness: share of 60 weight draws that keep a site within 60 km", fontsize=6.5)
    furniture(ax)
    ax.set_title(f"Fig. {num}  {scn.TITLE}: city hierarchy (numbers = rank)", fontsize=9)
    notes(fig)
    save(fig, f"fig{num:02d}_{name}_sites.png")


def fig_two_worlds(num):
    fig, axs = plt.subplots(1, 2, figsize=(10, 7.4))
    for ax, name in zip(axs, ["zamorie", "slovene"]):
        scn, z, sites, caps, summ = scenario_data(name)
        names = list(scn.CULTURES)
        base(ax)
        raster(ax, z["urb"], "Purples", 0, 1.2, mask=LAND, alpha=0.8)
        overlay(ax, rivers=False, label=False, lw=0.7)
        t1 = sites[sites.tier == 1]
        cols = [scn.CULTURES[c]["color"] if c in scn.CULTURES else "#999" for c in t1.culture]
        x, y = xy(t1.lon, t1.lat)
        ax.scatter(x, y, s=34, c=cols, marker="D", edgecolor="k", linewidth=0.6, zorder=13)
        top = t1.culture.value_counts().head(5)
        ax.text(0.02, 0.3, "tier-1 cities by culture:\n" + "\n".join(f"{v}  {k}" for k, v in top.items()),
                transform=ax.transAxes, fontsize=6, va="top", bbox=dict(facecolor="white", alpha=0.85, lw=0.3), zorder=22)
        furniture(ax, small=True)
        ax.set_title(scn.TITLE, fontsize=8)
    fig.suptitle(f"Fig. {num}  Same physical model, two worlds: urbanism (purple) and the 30 great cities",
                 fontweight="bold")
    notes(fig)
    save(fig, f"fig{num:02d}_two_worlds.png")


if __name__ == "__main__":
    fig_study_area()
    fig_criteria()
    fig_packages()
    fig_baseline()
    fig_validation()
    fig_cultures("slovene", 6)
    fig_canon_vs_model("slovene", 7)
    fig_sites("slovene", 8)
    fig_cultures("zamorie", 9)
    fig_sites("zamorie", 10)
    fig_two_worlds(11)
