"""Step 3 - publication figures with full cartographic furniture
(projection, graticule, scale bar, north arrow, legend, context layers, sources)."""
import json
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, LightSource
from matplotlib.patches import Patch, FancyArrow
from matplotlib.lines import Line2D
from pyproj import Transformer
from shapely.geometry import box, LineString

from config import *
from model import fuzzy_dec, fuzzy_inc, load_geonames, dedupe_towns

FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 10,
                     "axes.titleweight": "bold", "savefig.dpi": 200})

G = dict(np.load(CACHE / "grid.npz"))
M = dict(np.load(CACHE / "model.npz"))
FN = dict(np.load(CACHE / "fine.npz"))
SITES = pd.read_csv(OUT / "candidate_sites.csv")
SUMMARY = json.load(open(OUT / "model_summary.json"))
gt = G["transform"]
H, W = G["shape"]
EXT = [gt[2], gt[2] + W * gt[0], gt[5] + H * gt[4], gt[5]]
TO = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
LAND = G["land"]
NAMES = list(CULTURES)

# ---------------- context layers ----------------
_clip = box(LON_MIN - 6, LAT_MIN - 4, LON_MAX + 6, LAT_MAX + 4)
COUNTRIES = gpd.read_file(DATA / "ne_10m_admin_0_countries/ne_10m_admin_0_countries.shp")
COUNTRIES = gpd.clip(COUNTRIES[COUNTRIES.intersects(_clip)], _clip).to_crs(CRS)
LAKES = gpd.read_file(DATA / "ne_10m_lakes/ne_10m_lakes.shp")
LAKES = LAKES[LAKES.intersects(_clip) & (LAKES.featurecla != "Reservoir") & (LAKES.scalerank <= 6)].to_crs(CRS)
RIVERS = gpd.read_file(DATA / "ne_10m_rivers_lake_centerlines/ne_10m_rivers_lake_centerlines.shp")
RIVERS = RIVERS[RIVERS.intersects(_clip) & (RIVERS.featurecla != "Lake Centerline")].to_crs(CRS)
BIG_RIVERS = RIVERS[RIVERS.scalerank <= 6]

TOWNS = load_geonames()
BIG_TOWNS = dedupe_towns(TOWNS[TOWNS["pop"] >= 250_000], km=40)

OCEAN = "#dfeaf2"
LANDC = "#f4f1ea"
SRC = "Data: SRTM-derived DEM; WorldClim 2.1; Natural Earth 1:10m; GeoNames. Projection: Lambert Azimuthal Equal-Area (45°N, 75°W)."


def xy(lon, lat):
    return TO.transform(lon, lat)


def base(ax, rivers=True, borders=True, land=True, lakes=True, label_grat=True):
    ax.set_facecolor(OCEAN)
    if land:
        COUNTRIES.plot(ax=ax, color=LANDC, edgecolor="none", zorder=0)
    ax.set_xlim(EXT[0], EXT[1])
    ax.set_ylim(EXT[2], EXT[3])
    ax.set_aspect("equal")
    ax.set_xticks([]), ax.set_yticks([])


def overlay(ax, rivers=True, borders=True, lakes=True, label_grat=True, river_color="#3d7cc9"):
    if lakes:
        LAKES.plot(ax=ax, color=OCEAN, edgecolor="#6f9fc4", linewidth=0.3, zorder=5)
    if rivers:
        BIG_RIVERS.plot(ax=ax, color=river_color, linewidth=0.45, zorder=6)
    if borders:
        COUNTRIES.boundary.plot(ax=ax, color="#555555", linewidth=0.45, zorder=7)
    graticule(ax, label=label_grat)


def graticule(ax, label=True):
    for lon in range(-95, -54, 5):
        lats = np.linspace(25, 65, 100)
        x, y = xy(np.full_like(lats, lon), lats)
        ax.plot(x, y, color="#7a7a7a", lw=0.3, ls=(0, (3, 3)), zorder=8)
        if label:
            yb = EXT[2]
            k = np.argmin(np.abs(np.array(y) - yb))
            if EXT[0] < x[k] < EXT[1]:
                ax.text(x[k], yb, f"{abs(lon)}°W", ha="center", va="bottom", fontsize=6, color="#444", zorder=9)
    for lat in range(30, 61, 5):
        lons = np.linspace(-100, -50, 200)
        x, y = xy(lons, np.full_like(lons, lat))
        ax.plot(x, y, color="#7a7a7a", lw=0.3, ls=(0, (3, 3)), zorder=8)
        if label:
            xl = EXT[0]
            k = np.argmin(np.abs(np.array(x) - xl))
            if EXT[2] < y[k] < EXT[3]:
                ax.text(xl, y[k], f"{lat}°N", ha="left", va="center", fontsize=6, color="#444", zorder=9)


def furniture(ax, scale_km=500, loc="lr", arrow=True):
    """Scale bar (true at the projection centre, <2 % error in the study area) + north arrow."""
    x0, x1, y0, y1 = EXT
    w, h = x1 - x0, y1 - y0
    L = scale_km * 1000
    if loc == "lr":
        sx, sy = x1 - 0.06 * w - L, y0 + 0.04 * h
    else:
        sx, sy = x0 + 0.06 * w, y0 + 0.04 * h
    seg = L / 4
    for i in range(4):
        ax.add_patch(plt.Rectangle((sx + i * seg, sy), seg, 0.008 * h, facecolor="k" if i % 2 == 0 else "w",
                                   edgecolor="k", lw=0.5, zorder=20))
    for i, v in [(0, 0), (2, scale_km // 2), (4, scale_km)]:
        ax.text(sx + i * seg, sy + 0.013 * h, f"{v}", ha="center", va="bottom", fontsize=6, zorder=20)
    ax.text(sx + L + 0.01 * w, sy + 0.004 * h, "km", fontsize=6, va="center", zorder=20)
    if arrow:
        # local north at the arrow position (meridians converge in LAEA)
        from pyproj import Transformer as T
        inv = T.from_crs(CRS, "EPSG:4326", always_xy=True)
        ax_x, ax_y = x1 - 0.08 * w, y1 - 0.11 * h
        lon, lat = inv.transform(ax_x, ax_y)
        nx, ny = xy(lon, lat + 1.0)
        v = np.array([nx - ax_x, ny - ax_y])
        v = v / np.linalg.norm(v) * 0.06 * h
        ax.annotate("", xy=(ax_x + v[0], ax_y + v[1]), xytext=(ax_x, ax_y),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.7", lw=1.6, color="k"), zorder=21)
        ax.text(ax_x + v[0] * 1.25, ax_y + v[1] * 1.25, "N", ha="center", va="center", fontsize=9,
                fontweight="bold", zorder=21)


def raster(ax, a, cmap, vmin=0, vmax=1, alpha=1.0, mask=None):
    a = np.array(a, dtype=float)
    if mask is not None:
        a = np.where(mask, a, np.nan)
    return ax.imshow(a, extent=EXT, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax, alpha=alpha,
                     interpolation="nearest", zorder=2)


def source(fig, text=SRC, y=0.005, ax=None):
    if ax is not None:
        ax.text(0, -0.012, text, transform=ax.transAxes, ha="left", va="top", fontsize=6, color="#555")
    else:
        fig.text(0.5, y, text, ha="center", va="bottom", fontsize=6, color="#555")


def save(fig, name):
    fig.savefig(FIG / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ======================================================================
def fig_study_area():
    fig, ax = plt.subplots(figsize=(6.4, 8.2))
    base(ax)
    dem = FN["dem"]
    ls = LightSource(azdeg=315, altdeg=45)
    d = np.where(np.isfinite(dem), dem, 0)
    hs = ls.hillshade(d, vert_exag=25, dx=FINE, dy=FINE)
    fext = EXT
    im = ax.imshow(np.where(np.isfinite(dem), dem, np.nan), extent=fext, cmap="gist_earth", vmin=-150, vmax=1400,
                   zorder=1, interpolation="bilinear")
    ax.imshow(np.where(np.isfinite(dem), hs, np.nan), extent=fext, cmap="gray", alpha=0.35, zorder=2,
              interpolation="bilinear")
    overlay(ax)
    x, y = xy(BIG_TOWNS.lon.values, BIG_TOWNS.lat.values)
    ax.scatter(x, y, s=7, c="white", edgecolor="k", lw=0.5, zorder=12, label="Modern city ≥ 250k (reference)")
    for _, r in BIG_TOWNS.nlargest(14, "pop").iterrows():
        tx, ty = xy(r.lon, r.lat)
        ax.text(tx + 15000, ty + 10000, r["name"], fontsize=5.5, zorder=13, color="#222",
                path_effects=[matplotlib.patheffects.withStroke(linewidth=1.5, foreground="white")])
    # study area outline
    lons = np.r_[np.linspace(LON_MIN, LON_MAX, 50), np.full(50, LON_MAX), np.linspace(LON_MAX, LON_MIN, 50), np.full(50, LON_MIN)]
    lats = np.r_[np.full(50, LAT_MIN), np.linspace(LAT_MIN, LAT_MAX, 50), np.full(50, LAT_MAX), np.linspace(LAT_MAX, LAT_MIN, 50)]
    sx, sy = xy(lons, lats)
    ax.plot(sx, sy, color="#b2182b", lw=1.0, zorder=11)
    cax = ax.inset_axes([1.03, 0.5, 0.035, 0.45])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Elevation (m a.s.l.)")
    ax.legend(handles=[Line2D([], [], color="#b2182b", lw=1, label="Study area (30–60°N, 60–90°W)"),
                       Line2D([], [], color="#3d7cc9", lw=1, label="Major river (NE scalerank ≤ 6)"),
                       Line2D([], [], color="#555", lw=0.6, label="International border (modern, for reference)"),
                       Line2D([], [], marker="o", ls="", mfc="white", mec="k", ms=4, label="Modern city ≥ 250k (reference)")],
              loc="upper left", bbox_to_anchor=(1.01, 0.42), fontsize=6.3, framealpha=0.9)
    furniture(ax, loc="lr")
    ax.set_title("Study area: eastern North America (the land of Zamorie)")
    source(fig, ax=ax)
    save(fig, "fig01_study_area.png")


def fig_functions():
    fig, axs = plt.subplots(1, 4, figsize=(11, 2.5))
    d = np.linspace(0, 45, 200)
    axs[0].plot(d, fuzzy_dec(d, 0, MAJOR_WATER_ZERO_KM), label="sea / large lake / large river")
    axs[0].plot(d, MINOR_WATER_WEIGHT * fuzzy_dec(d, 0, MINOR_WATER_ZERO_KM), label="other river or lake", ls="--")
    axs[0].set(xlabel="Distance to water (km)", ylabel="Standardised score", title="Water access")
    axs[0].legend(fontsize=6)
    g = np.linspace(0, 3000, 200)
    axs[1].plot(g, fuzzy_inc(g, GDD_ZERO, GDD_FULL))
    axs[1].axvline(GDD_CONSTRAINT, color="r", ls=":", lw=1)
    axs[1].text(GDD_CONSTRAINT - 30, 0.55, "constraint\n(excluded)", color="r", fontsize=6, ha="right")
    axs[1].set(xlabel="Growing degree-days (>5 °C)", title="Climate: warmth")
    p = np.linspace(0, 1200, 200)
    axs[2].plot(p, fuzzy_inc(p, PREC_ZERO, PREC_FULL))
    axs[2].set(xlabel="Annual precipitation (mm)", title="Climate: moisture")
    s = np.linspace(0, 6, 200)
    axs[3].plot(s, fuzzy_dec(s, SLOPE_FULL_DEG, SLOPE_ZERO_DEG))
    axs[3].set(xlabel="Median slope of cell (°, 1-km DEM)", title="Terrain")
    for a in axs:
        a.set_ylim(-0.03, 1.05)
        a.grid(alpha=0.3)
    fig.tight_layout()
    save(fig, "fig03_standardisation_functions.png")


def fig_criteria():
    fig, axs = plt.subplots(2, 2, figsize=(9, 9.6))
    items = [("water", M["s_water"], "Blues", "a) Water access"),
             ("climate", M["s_climate"], "YlGn", "b) Climate (warmth × moisture, limiting factor)"),
             ("hinterland", M["s_hinter"], "Oranges", "c) Agricultural hinterland (30 km)"),
             ("terrain", M["s_terrain"], "Greens", "d) Terrain (flatness)")]
    for ax, (k, a, cm, t) in zip(axs.ravel(), items):
        base(ax)
        im = raster(ax, a, cm, mask=LAND)
        overlay(ax, rivers=(k != "water"), label_grat=True)
        if k == "water":
            BIG_RIVERS.plot(ax=ax, color="#08306b", linewidth=0.35, zorder=6)
        if k == "climate":
            cs = ax.contour(np.where(LAND, G["gdd5"], np.nan), levels=[GDD_CONSTRAINT], extent=EXT, origin="upper",
                            colors="r", linewidths=0.8, zorder=9)
        furniture(ax, scale_km=500, arrow=(k == "water"))
        cb = fig.colorbar(im, ax=ax, shrink=0.55, pad=0.01)
        cb.set_label(f"{k} score (0–1), weight {SUMMARY['weights'][k]:.2f}")
        ax.set_title(t, loc="left")
    axs[0, 1].legend(handles=[Line2D([], [], color="r", lw=0.8, label=f"GDD5 = {GDD_CONSTRAINT:.0f} (cultivation limit)")],
                     loc="lower left", fontsize=6)
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    source(fig)
    save(fig, "fig04_criteria.png")


def fig_legacy_climate():
    fig, axs = plt.subplots(1, 2, figsize=(9, 5.9))
    base(axs[0])
    im = raster(axs[0], M["legacy_clim"], "YlGnBu", mask=LAND)
    overlay(axs[0], rivers=False)
    furniture(axs[0], scale_km=500)
    fig.colorbar(im, ax=axs[0], shrink=0.6, pad=0.01).set_label("score")
    axs[0].set_title("a) 2025 version: bell(Σ monthly T, 18) — bug", loc="left")
    base(axs[1])
    im = raster(axs[1], M["s_climate"], "YlGn", mask=LAND)
    overlay(axs[1], rivers=False)
    furniture(axs[1], scale_km=500, arrow=False)
    fig.colorbar(im, ax=axs[1], shrink=0.6, pad=0.01).set_label("score")
    axs[1].set_title("b) Corrected: growing degree-days & precipitation", loc="left")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    source(fig)
    save(fig, "fig05_legacy_vs_corrected_climate.png")


def fig_culture_shares():
    fig, axs = plt.subplots(2, 4, figsize=(12, 8.2))
    for k, ax in enumerate(axs.ravel()):
        base(ax)
        col = CULTURE_COLORS[NAMES[k]]
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list("c", ["#ffffff", col])
        im = raster(ax, M["shares"][k], cmap, mask=LAND)
        overlay(ax, rivers=False, label_grat=False)
        for (lo, la, s) in CULTURES[NAMES[k]]:
            cx, cy = xy(lo, la)
            ax.plot(cx, cy, marker="*", color="k", ms=6, zorder=15)
            ax.add_patch(plt.Circle((cx, cy), s * 1000, fill=False, ls="--", lw=0.6, color="k", zorder=14))
        furniture(ax, scale_km=500, arrow=(k == 3))
        ax.set_title(NAMES[k], fontsize=8.5)
    cax = fig.add_axes([0.25, 0.045, 0.5, 0.012])
    fig.colorbar(plt.cm.ScalarMappable(cmap="Greys", norm=plt.Normalize(0, 1)), cax=cax, orientation="horizontal",
                 label="Modelled cultural share (0–1); ★ = centre, dashed circle = 1σ")
    source(fig)
    fig.subplots_adjust(wspace=0.03, hspace=0.08, bottom=0.08)
    save(fig, "fig02_culture_shares.png")


def fig_culture_dominant():
    fig, ax = plt.subplots(figsize=(7, 8.6))
    base(ax)
    cmap = ListedColormap([CULTURE_COLORS[n] for n in NAMES])
    dom = np.where(LAND, M["dominant"], np.nan)
    ax.imshow(dom, extent=EXT, cmap=cmap, vmin=-0.5, vmax=len(NAMES) - 0.5, interpolation="nearest", zorder=2, alpha=0.85)
    mixed = np.where(M["mixed"], 1.0, np.nan)
    ax.contourf(mixed, levels=[0.5, 1.5], extent=EXT, origin="upper", colors="none", hatches=["/////"], zorder=3)
    ax.contour(np.where(LAND, M["mixed"].astype(float), 0), levels=[0.5], extent=EXT, origin="upper",
               colors="k", linewidths=0.5, zorder=4)
    overlay(ax, rivers=True, river_color="#1f4e79")
    furniture(ax)
    handles = [Patch(facecolor=CULTURE_COLORS[n], label=n) for n in NAMES]
    handles.append(Patch(facecolor="white", edgecolor="k", hatch="/////",
                         label=f"Mixed zone (dominant share < {int(MIXED_TOP_SHARE*100)} %)"))
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(1.01, 0.0), fontsize=6.8, framealpha=0.92,
              title="Dominant culture", title_fontsize=7.5)
    # label overlap zones
    labels = [(-80.6, 41.2, "Erie–Ohio\nfrontier"), (-83.2, 30.6, "N. Florida\n(Russian–Greek–Choctaw)"),
              (-86.2, 33.7, "Upper Alabama\n(Choctaw–Cherokee)"), (-75.6, 46.6, "Ottawa–St Lawrence\n(Russian–Nordic–Iroquois)"),
              (-87.2, 48.8, "Lake Superior\n(Baltic–Cree)"), (-81.2, 37.3, "Appalachians\n(Cherokee–Russian)")]
    for lo, la, t in labels:
        tx, ty = xy(lo, la)
        ax.text(tx, ty, t, fontsize=6, ha="center", va="center", zorder=16, fontstyle="italic",
                path_effects=[matplotlib.patheffects.withStroke(linewidth=2, foreground="white")])
    ax.set_title("Dominant culture and zones of cultural overlap")
    source(fig, ax=ax)
    save(fig, "fig06_culture_dominant_overlap.png")


def fig_suitability_sites():
    fig, ax = plt.subplots(figsize=(7.4, 9))
    base(ax)
    im = raster(ax, M["suit"], "magma_r", vmin=0.2, vmax=1.0, mask=LAND)
    excl = np.where(LAND & ~M["constraint"], 1.0, np.nan)
    ax.imshow(excl, extent=EXT, cmap=ListedColormap(["#cfd8dc"]), zorder=3, interpolation="nearest")
    overlay(ax, river_color="#4f86c6")
    x, y = xy(SITES.lon.values, SITES.lat.values)
    cols = [CULTURE_COLORS[d] for d in SITES.dominant]
    ax.scatter(x, y, s=34, c=cols, edgecolor="k", lw=0.6, zorder=14, marker="o")
    mixed = SITES.mixed.values
    ax.scatter(x[mixed], y[mixed], s=80, facecolor="none", edgecolor="k", lw=0.6, zorder=13, ls="--")
    for (_, r), xx, yy in zip(SITES.iterrows(), x, y):
        if r["rank"] <= 20:
            ax.text(xx + 18000, yy + 12000, str(r["rank"]), fontsize=6, fontweight="bold", zorder=15,
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")])
    cax = ax.inset_axes([1.03, 0.58, 0.035, 0.4])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Composite suitability (AHP-weighted)")
    used = [n for n in NAMES if n in set(SITES.dominant)]
    handles = [Line2D([], [], marker="o", ls="", mfc=CULTURE_COLORS[n], mec="k", ms=6, label=n) for n in used]
    handles += [Line2D([], [], marker="o", ls="", mfc="none", mec="k", ms=9, label="Mixed-culture site"),
                Patch(facecolor="#cfd8dc", label=f"Excluded: GDD5 < {GDD_CONSTRAINT:.0f}"),]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(1.01, 0.0), fontsize=6.6, framealpha=0.92,
              title=f"{len(SITES)} candidate city sites (≥{MIN_SPACING_KM} km apart);\nnumbers = top-20 rank",
              title_fontsize=6.5)
    furniture(ax)
    ax.set_title("Composite suitability and candidate city sites of Zamorie")
    source(fig, ax=ax)
    save(fig, "fig07_suitability_sites.png")


def fig_validation():
    fig = plt.figure(figsize=(10, 5.6))
    ax = fig.add_axes([0.0, 0.05, 0.52, 0.9])
    base(ax)
    im = raster(ax, M["wlc"], "magma_r", vmin=0.2, vmax=1.0, mask=LAND)
    overlay(ax, rivers=False)
    vx = G["lon"][M["val_r"], M["val_c"]]
    vy = G["lat"][M["val_r"], M["val_c"]]
    px, py = xy(vx, vy)
    ax.scatter(px, py, s=6, c="#00e5ff", edgecolor="k", lw=0.3, zorder=12)
    furniture(ax, scale_km=500)
    ax.set_title("a) Unconstrained suitability vs. modern cities ≥ 50k", loc="left")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", mfc="#00e5ff", mec="k", ms=4,
                              label=f"Modern city ≥ 50k (n = {SUMMARY['validation']['n_cities']})")],
              loc="lower left", fontsize=6.5)
    fig.colorbar(im, ax=ax, shrink=0.5, pad=0.01).set_label("suitability")
    ax2 = fig.add_axes([0.62, 0.15, 0.36, 0.7])
    allv = M["wlc"][LAND]
    cityv = M["wlc"][M["val_r"], M["val_c"]]
    bins = np.linspace(0, 1, 31)
    ax2.hist(allv, bins=bins, density=True, alpha=0.6, color="#999", label="all land cells")
    ax2.hist(cityv, bins=bins, density=True, alpha=0.7, color="#d95f02", label="cells with a modern city")
    ax2.set(xlabel="Composite suitability", ylabel="Density",
            title=f"b) AUC = {SUMMARY['validation']['suitability (WLC)']:.2f}")
    ax2.legend(fontsize=7)
    source(fig)
    save(fig, "fig08_validation.png")


def fig_legacy_artifacts():
    """Re-uses the three error images from the 2025 report and labels them."""
    import matplotlib.image as mpimg
    L = ROOT.parent / "legacy"
    imgs = [mpimg.imread(L / "pdf_img_p7_0.png"), mpimg.imread(L / "pdf_img_p7_1.png"), mpimg.imread(L / "pdf_img_p7_2.png")]
    fig, axs = plt.subplots(1, 3, figsize=(11, 4), gridspec_kw=dict(width_ratios=[1.4, 1, 1.4]))
    titles = ["a) Slope from the 3″ DEM in image space\n(no georeference, ocean = 0 → steep coast)",
              "b) terrain_score with a DEM that only\ncovered 39–52°N, 52–74°W (\"holes\")",
              "c) Slope after Gaussian smoothing;\nx-spacing not scaled by cos(latitude)"]
    for ax, im, t in zip(axs, imgs, titles):
        ax.imshow(im)
        ax.set_axis_off()
        ax.set_title(t, fontsize=8, fontweight="normal")
    fig.tight_layout()
    save(fig, "fig09_legacy_artifacts.png")


if __name__ == "__main__":
    import matplotlib.patheffects  # noqa
    fig_study_area()
    fig_culture_shares()
    fig_functions()
    fig_criteria()
    fig_legacy_climate()
    fig_culture_dominant()
    fig_suitability_sites()
    fig_validation()
    fig_legacy_artifacts()
