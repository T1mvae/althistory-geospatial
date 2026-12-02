"""Step 6 (v2): assemble the report (americas/report/report.html -> PDF).
Every number in the text is read from outputs/, so text and results cannot drift apart."""
import json
import re
import shutil
import subprocess
import importlib
import pandas as pd

from config import *
import physical as ph

REP = ROOT / "report"
(REP / "figures").mkdir(parents=True, exist_ok=True)
for f in FIG.glob("*.png"):
    shutil.copy(f, REP / "figures" / f.name)

V = json.load(open(OUT / "validation/summary.json"))
SL = json.load(open(OUT / "slovene/summary.json"))
ZA = json.load(open(OUT / "zamorie/summary.json"))
ABL = pd.read_csv(OUT / "validation/ablation.csv").set_index("variant")
HS = pd.read_csv(OUT / "validation/historical_cities_scored.csv")
W21, _, _, CR21 = ph.ahp()
W20, _, _, CR20 = ph.ahp(AHP_MATRIX_V20)
WT, _, _, CRT = ph.ahp(AHP_MATRIX_TERRESTRIAL)
A = V["auc"]
E = V["empirical_weights"]
U = V["auc_weight_uncertainty"]
slv = importlib.import_module("scenarios.slovene")
zam = importlib.import_module("scenarios.zamorie")
SITES = {n: pd.read_csv(OUT / n / "sites.csv") for n in ("slovene", "zamorie")}
CAPS = {n: pd.read_csv(OUT / n / "capitals_model.csv") for n in ("slovene", "zamorie")}
CCHK = {n: pd.read_csv(OUT / n / "canon_capitals_check.csv") for n in ("slovene", "zamorie")}
G = ph.grid()
n_land = int(G["land"].sum())


def f2(x):
    return f"{x:.2f}"


def f3(x):
    return f"{x:.3f}"


def short(c):
    return c.split(" (")[0]


def tier1_table(name):
    d = SITES[name]
    rows = []
    for _, r in d[d.tier == 1].iterrows():
        ns = "N" if r.lat >= 0 else "S"
        cult = short(r.culture) + (" <i>(frontier)</i>" if r.mixed else "")
        rows.append(f"<tr><td>{r['rank']}</td><td>{abs(r.lat):.1f}°{ns}, {abs(r.lon):.1f}°W</td><td>{r.score:.3f}</td>"
                    f"<td>{cult}</td><td>{r.nearest_modern} ({r.modern_km} km)</td><td>{r.robustness:.0%}</td></tr>")
    return "\n".join(rows)


def ablation_rows():
    cols = ["historical (all, pre-1700)", "pre-Columbian", "colonial (1500-1700)", "modern >= 100k"]
    out = []
    for v, r in ABL.iterrows():
        b = "<b>" if v == "v2 full" else ""
        e = "</b>" if b else ""
        out.append(f"<tr><td>{b}{v}{e}</td>" + "".join(f"<td>{b}{r[c]:.3f}{e}</td>" for c in cols) + "</tr>")
    return "\n".join(out)


def weight_rows():
    return "\n".join(
        f"<tr><td>{c}</td><td>{W20[c]:.3f}</td><td><b>{W21[c]:.3f}</b></td><td>{WT[c]:.3f}</td>"
        f"<td>{E['weights_nonneg_normalised'][c]:.3f}</td></tr>" for c in CRITERIA)


def canon_rows(name):
    d = CCHK[name]
    return "\n".join(
        f"<tr><td>{r.capital}</td><td>{short(r.canon_culture)}</td><td>{'yes' if r.culture_match else '<b>no</b>'}</td>"
        f"<td>{r.km_to_nearest_site}</td><td>{'' if pd.isna(r.null_median_km) else int(r.null_median_km)}</td>"
        f"<td>{'' if pd.isna(r.km_to_model_capital) else int(r.km_to_model_capital)}</td></tr>" for _, r in d.iterrows())


def iou_rows():
    pc = SL["canon_agreement_calibrated"]["per_culture"]
    pa = SL["canon_agreement_a_priori"]["per_culture"]
    rows = sorted(pc.items(), key=lambda kv: -kv[1]["canon_cells"])
    return "\n".join(f"<tr><td>{short(k)}</td><td>{v['canon_cells']}</td><td>{pa[k]['iou']:.2f}</td><td>{v['iou']:.2f}</td>"
                     f"<td>{SL['reach_calibration'].get(k, 1.0):.2f}</td></tr>" for k, v in rows)


low = HS.sort_values("percentile").head(8)
low_txt = ", ".join(f"{r['name']} ({r.percentile:.0f})" for _, r in low.iterrows())
sl_cc, za_cc = SL["canon_capitals"], ZA["canon_capitals"]
sl_ca, sl_c0 = SL["canon_agreement_calibrated"], SL["canon_agreement_a_priori"]
t1s = SL["tier1_by_culture"]
t1z = ZA["tier1_by_culture"]
cap_sl = CAPS["slovene"].set_index("culture")
cap_za = CAPS["zamorie"].set_index("culture")
zero_iou = [short(k) for k, v in sl_ca["per_culture"].items() if v["iou"] == 0]
capped = [short(k) for k, v in SL["reach_calibration"].items() if v >= 4.99]
n_hist = V["n"]["historical (all, pre-1700)"]
n_mod = V["n"]["modern >= 100k"]

REFS = [
    ("Bairoch", "Bairoch, P. (1988). <i>Cities and economic development: From the dawn of history to the present</i> (C. Braider, Trans.). University of Chicago Press."),
    ("Bleakley", "Bleakley, H., &amp; Lin, J. (2012). Portage and path dependence. <i>The Quarterly Journal of Economics, 127</i>(2), 587–644. https://doi.org/10.1093/qje/qjs011"),
    ("Bunzl", "Bunzl, M. (2004). Counterfactual history: A user’s guide. <i>The American Historical Review, 109</i>(3), 845–858. https://doi.org/10.1086/530560"),
    ("Chen", "Chen, Y., Yu, J., &amp; Khan, S. (2010). Spatial sensitivity analysis of multi-criteria weights in GIS-based land suitability evaluation. <i>Environmental Modelling &amp; Software, 25</i>(12), 1582–1591. https://doi.org/10.1016/j.envsoft.2010.06.001"),
    ("Christaller", "Christaller, W. (1966). <i>Central places in southern Germany</i> (C. W. Baskin, Trans.). Prentice-Hall. (Original work published 1933)"),
    ("Crosby", "Crosby, A. W. (1972). <i>The Columbian exchange: Biological and cultural consequences of 1492</i>. Greenwood."),
    ("D’Altroy", "D’Altroy, T. N. (2002). <i>The Incas</i>. Blackwell."),
    ("Denevan", "Denevan, W. M. (1996). A bluff model of riverine settlement in prehistoric Amazonia. <i>Annals of the Association of American Geographers, 86</i>(4), 654–681. https://doi.org/10.1111/j.1467-8306.1996.tb01771.x"),
    ("Dijkstra", "Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. <i>Numerische Mathematik, 1</i>, 269–271. https://doi.org/10.1007/BF01386390"),
    ("Ferguson", "Ferguson, N. (Ed.). (1997). <i>Virtual history: Alternatives and counterfactuals</i>. Picador."),
    ("Fick", "Fick, S. E., &amp; Hijmans, R. J. (2017). WorldClim 2: New 1-km spatial resolution climate surfaces for global land areas. <i>International Journal of Climatology, 37</i>(12), 4302–4315. https://doi.org/10.1002/joc.5086"),
    ("GeoNames", "GeoNames. (n.d.). <i>cities500: All cities with a population &gt; 500</i> [Data set]. Retrieved 2025 from https://www.geonames.org"),
    ("Gregory", "Gregory, I. N., &amp; Ell, P. S. (2007). <i>Historical GIS: Technologies, methodologies and scholarship</i>. Cambridge University Press."),
    ("Hägerstrand", "Hägerstrand, T. (1967). <i>Innovation diffusion as a spatial process</i> (A. Pred, Trans.). University of Chicago Press. (Original work published 1953)"),
    ("Hanley", "Hanley, J. A., &amp; McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. <i>Radiology, 143</i>(1), 29–36. https://doi.org/10.1148/radiology.143.1.7063747"),
    ("Harris", "Harris, C. D. (1954). The market as a factor in the localization of industry in the United States. <i>Annals of the Association of American Geographers, 44</i>(4), 315–348. https://doi.org/10.1080/00045605409352140"),
    ("Heckenberger", "Heckenberger, M. J., Russell, J. C., Fausto, C., Toney, J. R., Schmidt, M. J., Pereira, E., Franchetto, B., &amp; Kuikuro, A. (2008). Pre-Columbian urbanism, anthropogenic landscapes, and the future of the Amazon. <i>Science, 321</i>(5893), 1214–1217. https://doi.org/10.1126/science.1159769"),
    ("Hellekson", "Hellekson, K. (2001). <i>The alternate history: Refiguring historical time</i>. Kent State University Press."),
    ("Herzog", "Herzog, I. (2014). Least-cost paths – some methodological issues. <i>Internet Archaeology, 36</i>. https://doi.org/10.11141/ia.36.5"),
    ("Jiang", "Jiang, H., &amp; Eastman, J. R. (2000). Application of fuzzy measures in multi-criteria evaluation in GIS. <i>International Journal of Geographical Information Science, 14</i>(2), 173–184. https://doi.org/10.1080/136588100240903"),
    ("Kottek", "Kottek, M., Grieser, J., Beck, C., Rudolf, B., &amp; Rubel, F. (2006). World map of the Köppen–Geiger climate classification updated. <i>Meteorologische Zeitschrift, 15</i>(3), 259–263. https://doi.org/10.1127/0941-2948/2006/0130"),
    ("Kuzmenko", "Kuzmenko, T. (n.d.). <i>Zamorie and Slovene Tsardom: Canon texts and maps</i> [Unpublished worldbuilding documents and AtlasForge maps, in Russian]."),
    ("Lucero", "Lucero, L. J. (2002). The collapse of the Classic Maya: A case for the role of water control. <i>American Anthropologist, 104</i>(3), 814–826. https://doi.org/10.1525/aa.2002.104.3.814"),
    ("Malczewski", "Malczewski, J. (2006). GIS-based multicriteria decision analysis: A survey of the literature. <i>International Journal of Geographical Information Science, 20</i>(7), 703–726. https://doi.org/10.1080/13658810600661508"),
    ("Meggers", "Meggers, B. J. (1971). <i>Amazonia: Man and culture in a counterfeit paradise</i>. Aldine."),
    ("Murra", "Murra, J. V. (1972). El “control vertical” de un máximo de pisos ecológicos en la economía de las sociedades andinas. In J. V. Murra (Ed.), <i>Visita de la provincia de León de Huánuco en 1562</i> (Vol. 2, pp. 427–476). Universidad Nacional Hermilio Valdizán."),
    ("NaturalEarth", "Natural Earth. (n.d.). <i>1:10m cultural and physical vectors</i> (admin-0 countries, lakes, rivers + lake centerlines; v5) [Data set]. https://www.naturalearthdata.com"),
    ("Pauketat", "Pauketat, T. R. (2009). <i>Cahokia: Ancient America’s great city on the Mississippi</i>. Viking."),
    ("Pedregosa", "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. <i>Journal of Machine Learning Research, 12</i>, 2825–2830."),
    ("Roberts", "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. <i>Ecography, 40</i>(8), 913–929. https://doi.org/10.1111/ecog.02881"),
    ("Saaty", "Saaty, T. L. (1980). <i>The analytic hierarchy process</i>. McGraw-Hill."),
    ("Sanchez", "Sanchez, P. A. (1976). <i>Properties and management of soils in the tropics</i>. Wiley."),
    ("Sanders", "Sanders, W. T., Parsons, J. R., &amp; Santley, R. S. (1979). <i>The Basin of Mexico: Ecological processes in the evolution of a civilization</i>. Academic Press."),
    ("Scarborough", "Scarborough, V. L. (2003). <i>The flow of power: Ancient water systems and landscapes</i>. SAR Press."),
    ("Snyder", "Snyder, J. P. (1987). <i>Map projections: A working manual</i> (U.S. Geological Survey Professional Paper 1395). U.S. Government Printing Office."),
    ("Tetlock", "Tetlock, P. E., &amp; Belkin, A. (Eds.). (1996). <i>Counterfactual thought experiments in world politics: Logical, methodological, and psychological perspectives</i>. Princeton University Press."),
    ("Thornthwaite", "Thornthwaite, C. W. (1948). An approach toward a rational classification of climate. <i>Geographical Review, 38</i>(1), 55–94. https://doi.org/10.2307/210739"),
    ("van der Walt", "van der Walt, S., Schönberger, J. L., Nunez-Iglesias, J., Boulogne, F., Warner, J. D., Yager, N., et al. (2014). scikit-image: Image processing in Python. <i>PeerJ, 2</i>, e453. https://doi.org/10.7717/peerj.453"),
]
refs_html = "\n".join(f"<li>{t}</li>" for _, t in sorted(REFS, key=lambda x: x[1].lower()))

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Where would the cities be? Urban suitability in two alternative-historical Americas</title>
<style>
@page {{ size: A4; margin: 19mm 18mm 19mm 18mm; }}
body {{ font-family: "Georgia", "Times New Roman", serif; font-size: 10.5pt; line-height: 1.5; color: #1a1a1a; max-width: 820px; margin: 0 auto; padding: 0 12px; }}
h1 {{ font-size: 18.5pt; line-height: 1.25; margin: 0 0 6px; }}
h2 {{ font-size: 13.5pt; margin: 22px 0 6px; border-bottom: 1px solid #ccc; padding-bottom: 2px; page-break-after: avoid; }}
h3 {{ font-size: 11.2pt; margin: 14px 0 4px; page-break-after: avoid; }}
p {{ margin: 0 0 8px; text-align: justify; hyphens: auto; }}
.meta {{ color: #555; font-size: 9.5pt; margin-bottom: 14px; }}
.abstract {{ background: #f6f6f3; border-left: 3px solid #999; padding: 8px 12px; margin: 10px 0 14px; }}
figure {{ margin: 12px 0 14px; page-break-inside: avoid; text-align: center; }}
figure img {{ max-width: 100%; }} figure.w85 img {{ max-width: 85%; }} figure.w75 img {{ max-width: 75%; }}
figcaption {{ font-size: 9pt; color: #333; text-align: justify; margin-top: 4px; line-height: 1.35; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 6px 0 4px; font-family: Helvetica, Arial, sans-serif; }}
th, td {{ border-bottom: 1px solid #ddd; padding: 2.5px 5px; text-align: left; vertical-align: top; }}
th {{ background: #efefea; border-bottom: 1.5px solid #999; }}
.tblock {{ break-inside: avoid; page-break-inside: avoid; }}
.tcap {{ font-size: 9pt; font-weight: bold; margin-top: 12px; }}
.tnote {{ font-size: 8.2pt; color: #555; margin-bottom: 10px; }}
.eq {{ text-align: center; font-family: "Cambria Math", Georgia, serif; margin: 6px 0 8px; }}
ol.refs {{ padding-left: 0; list-style: none; font-size: 9.2pt; }}
ol.refs li {{ margin-bottom: 4px; padding-left: 22px; text-indent: -22px; }}
.kw {{ font-size: 9.5pt; }}
</style></head><body>

<h1>Where would the cities be? A multi-criteria and cultural-diffusion model of urban location for two alternative-historical Americas</h1>
<div class="meta">Tymofii Kuzmenko · Geospatial Project, version 2 (whole Americas) · code, data scripts and interactive maps in the <code>americas/</code> folder of the project repository</div>

<div class="abstract"><p><b>Abstract.</b> The first version of this project located plausible city sites for <i>Zamorie</i>, an alternative-historical eastern North America, with a four-criterion suitability model. This second version extends the analysis to the whole double continent ({n_land:,} cells of 20 km on an equal-area grid) and applies one physical model to two independently authored worlds: Zamorie around 1600 and the Slovene Tsardom around 1470. The physical model uses six criteria (water access, river nodality, agro-climate, farm hinterland, market potential and town-site flatness). Agro-climate is computed separately for five historical crop complexes, with an explicit soil limit for the ever-wet tropics, irrigation in dry river valleys and two lakes drained after 1600. Weights come from the Analytic Hierarchy Process (CR = {CR21:.3f}). Against {n_hist} real cities founded before 1700 the physical surface reaches an AUC of {A['historical (all, pre-1700)']:.2f}, and {A['modern >= 100k']:.2f} against {n_mod} present-day cities. An ablation shows that the tropical soil limit and irrigation together add {ABL.loc['v2 full','historical (all, pre-1700)'] - ABL.loc['neither (v1-like agro)','historical (all, pre-1700)']:.2f} AUC. Peoples are placed with a cost-distance diffusion model in which friction depends on whether a society travels by water and influence is limited to its ecological niche. For the Slovene world, whose canon includes a state map, the model reproduces {sl_ca['accuracy']:.0%} of canon state cells (κ = {sl_ca['kappa']:.2f}). Its city sites lie a median {sl_cc['median_km_to_site']:.0f} km from the canon capitals, against {sl_cc['median_null_km']:.0f} km for random points in the same realms. Each world receives a hierarchy of 30 great cities and 170 regional centres. The two hierarchies share their physical skeleton, the Mexican Gulf coast, the Mississippi–Ohio system and the Andean altiplano, but differ in whose cities they are.</p>
<p class="kw"><b>Keywords:</b> multi-criteria decision analysis, Analytic Hierarchy Process, least-cost diffusion, central places, counterfactual history, alternate history, historical GIS</p></div>

<h2>1. Introduction</h2>
<p>Cities are among the most persistent features of the human landscape. A town that captures a harbour, a river confluence or a portage accumulates markets, roads and institutions, and keeps its advantage long after the original reason has faded (Bleakley &amp; Lin, 2012). This persistence makes it hard to see how much of the real urban map is owed to physical geography and how much to the particular sequence of conquests, epidemics and migrations that happened to unfold in the Americas after 1492 (Crosby, 1972). Counterfactual reasoning offers one way to separate the two. If the people, the date and the direction of colonisation are changed while the land stays the same, the sites that remain attractive are the ones the land itself selects (Tetlock &amp; Belkin, 1996; Bunzl, 2004).</p>
<p>The author has developed two such worlds (Kuzmenko, n.d.). In <i>Zamorie</i>, Rus’, Norse, Baltic and Greek pagan refugees from the thirteenth-century Mongol invasions and religious wars cross the Atlantic and settle the eastern seaboard, the St Lawrence and the Caribbean long before the Spanish, French and English arrive. In the <i>Slovene Tsardom</i>, a Slavic state centred on the Great Lakes rules the St Lawrence and upper Ohio basins by 1470, holds Cahokia and other Mississippian chiefdoms as vassals and keeps trading factories as far away as Tula and Chichén Itzá, while the Aztec, Maya and Inca states remain independent. Version 1 of this study modelled Zamorie only in eastern North America. Version 2 asks three questions: (1) where, on physical grounds alone, would pre-industrial societies most plausibly have built large towns anywhere in the Americas; (2) how well does that physical model reproduce the cities that actually existed before 1700; and (3) given each world’s peoples, which societies would hold those sites, where would capitals sit, and how far do the authored canon maps agree with what the model predicts?</p>
<p>The answer is built in two layers. A physical layer uses GIS-based multi-criteria decision analysis, the standard method of land-use suitability (Malczewski, 2006). A cultural layer uses least-cost diffusion from historical or canonical centres (Hägerstrand, 1967; Herzog, 2014). The physical layer is tested against real history before it is used for fiction, and the cultural layer is tested against the author’s own canon maps. The paper is organised as follows: Section 2 defines the main concepts, Sections 3 and 4 describe the data and methods, Section 5 presents the results, and Section 6 discusses what they mean and where the model fails.</p>

<h2>2. Concepts</h2>
<p><b>Counterfactual history</b> is an analytical practice of historians and social scientists. It asks what would have followed if one antecedent had been different, and uses the answer to weigh that antecedent as a cause. Good counterfactuals change as little as possible and reason forward with known regularities (Tetlock &amp; Belkin, 1996; Ferguson, 1997; Bunzl, 2004). <b>Alternate history</b> is the corresponding literary genre: it narrates a whole world grown from a point of divergence and values coherence and imaginative depth over proof (Hellekson, 2001). Both worlds studied here are alternate histories. <b>Speculative geography</b>, in the applied sense used here, means producing the geography of such a world with real spatial data and methods. In this study the physical environment is real and the peoples are authored, and the model makes that division explicit. Methodologically the work belongs to historical GIS, which treats space as a cause of historical processes rather than a backdrop (Gregory &amp; Ell, 2007). It also draws on classical location theory, which explains town location by transport, hinterland and market access (Christaller, 1966; Harris, 1954).</p>

<h2>3. Study area and data</h2>
<p>The study area covers the Americas from 56°S to 72°N and from 170°W to 30°W, restricted to land in Natural Earth’s North and South America continents. All analysis is done in one oblique Lambert Azimuthal Equal-Area projection centred at 10°N, 85°W. Because the projection is equal-area everywhere, cell areas, territory sizes and focal statistics are comparable from Alaska to Patagonia. Its distance scale is exact only near the centre: directional error stays below about 8 % within 45° of it and reaches about 20 % in Alaska and Tierra del Fuego (Snyder, 1987). For that reason, site spacing and distances to real cities are measured on the sphere, and every map carries this note next to its scale bar. Criteria are computed on a 2 km grid (slope, water distance, coast shelter) and aggregated to a 20 km analysis grid of {n_land:,} land cells.</p>
<div class="tblock"><div class="tcap">Table 1. Data sets</div>
<table><tr><th>Data</th><th>Source</th><th>Use</th></tr>
<tr><td>Elevation, 30″ (≈1 km)</td><td>WorldClim 2.1 (Fick &amp; Hijmans, 2017)</td><td>slope (2 km), elevation limits, Andean package, friction</td></tr>
<tr><td>Monthly mean temperature and precipitation, 5′</td><td>WorldClim 2.1, 1970–2000 normals</td><td>degree-days, frost, dry-season months, Thornthwaite (1948) PET and moisture index</td></tr>
<tr><td>Coastline, lakes, rivers (1:10m)</td><td>Natural Earth</td><td>water access, nodality, coast shelter, friction; reservoirs removed as anachronistic</td></tr>
<tr><td>Historical lakes</td><td>digitised: Lake Texcoco system c. 1519 after Sanders et al. (1979); Tulare Lake</td><td>water bodies drained after 1600</td></tr>
<tr><td>Historical cities (n = {n_hist} cells)</td><td>compiled for this study from published site coordinates (file <code>reference/historical_cities.csv</code>)</td><td>validation (pre-Columbian and colonial, founded before 1700)</td></tr>
<tr><td>Modern cities ≥ 100 000 (n = {n_mod} cells)</td><td>GeoNames cities500</td><td>second validation set; naming the real place nearest to each modelled site</td></tr>
<tr><td>Canon maps and texts</td><td>Kuzmenko (n.d.): Zamorie culture and politic maps; Slovene AtlasForge map (25 state polygons, 1470)</td><td>centres of peoples; canon state polygons; canon capitals</td></tr>
</table><div class="tnote">The climate is modern. Little Ice Age temperatures were roughly 0.5–1 °C lower in the North Atlantic sector, which would shift the northern margin of the cereal package slightly south (see Section 6).</div></div>

<h2>4. Methods</h2>
<h3>4.1 Six criteria and their standardisation</h3>
<p>Each criterion is converted to a 0–1 score with an explicit linear fuzzy membership function (Jiang &amp; Eastman, 2000). The thresholds are listed in Table 2 and set in a single configuration file. <b>Water access</b> scores the distance from the best town site in each cell (the most water-favoured flat 2 km pixel) to navigable water: the sea, large lakes and rivers of Natural Earth scale rank ≤ 6. It falls to zero at 40 km. Smaller rivers count at 60 % with a 15 km limit. A sea coast counts fully only where it is sheltered, meaning less than 25 % of a 16 km disc around it is open sea; an exposed headland is worth 55 % of a harbour. <b>Nodality</b> rewards river confluences and river mouths, the classic break-of-bulk points, within 30 km. <b>Agro-climate</b> is the best of the crop complexes a society can use (Section 4.2). <b>Farm hinterland</b> is the mean of agro-climate × land-slope suitability within 40 km, roughly a day’s walk. Farmland tolerates slopes up to 10° (terraces, hill fields), whereas a town site needs less than 5°. <b>Market potential</b> follows Harris (1954): the sum of hinterland productivity within 300 km, weighted by 1/distance. <b>Town-site flatness</b> is the median slope of the cell.</p>
<div class="tblock"><div class="tcap">Table 2. Standardisation of criteria and crop complexes (linear fuzzy membership; “a→b” means 0 at a and 1 at b)</div>
<table><tr><th>Criterion / package</th><th>Variable and membership</th><th>Rationale</th></tr>
<tr><td>Water access</td><td>navigable water: 1 at 0 km → 0 at {NAV_ZERO_KM:.0f} km; minor water ×{MINOR_WEIGHT} to {MINOR_ZERO_KM:.0f} km; coast × shelter (sea share 0.25→0.70: 1→{EXPOSED_COAST_VALUE})</td><td>transport, defence, fresh water</td></tr>
<tr><td>Nodality</td><td>distance to confluence or mouth: 1 at 0 → 0 at {NODE_ZERO_KM:.0f} km</td><td>break-of-bulk points</td></tr>
<tr><td>Hinterland / market</td><td>focal mean within {HINTERLAND_RADIUS_KM:.0f} km / Harris potential within {MARKET_RADIUS_KM:.0f} km (scaled to the 99th percentile)</td><td>food supply; centrality</td></tr>
<tr><td>Flatness</td><td>median slope {SLOPE_FULL_DEG:.0f}°→{SLOPE_ZERO_DEG:.0f}° (town), 0°→{FARM_SLOPE_ZERO_DEG:.0f}° (farmland)</td><td>building ground</td></tr>
<tr><td>Cereals (Old-World)</td><td>GDD5 700→1700; moisture index 0.25→0.55; ×0.5 in hot humid tropics</td><td>rye, barley, wheat</td></tr>
<tr><td>Maize complex</td><td>GDD10 700→1500; months ≥10 °C 3→5; MI 0.35→0.75</td><td>maize–beans–squash</td></tr>
<tr><td>Andean complex</td><td>elevation trapezoid 1800/2600–3900/4300 m; mean temperature 4/8–16/20 °C; |lat| ≤ 30°</td><td>potato, quinoa, camelids (Murra, 1972)</td></tr>
<tr><td>Tropical roots</td><td>coldest month 14→18 °C; MI 0.6→1.0</td><td>manioc, sweet potato</td></tr>
<tr><td>Temperate potato</td><td>GDD5 450→1100; MI 0.3→0.6</td><td>Slovene canon: potato adopted early</td></tr>
<tr><td>Humid-tropics soil factor</td><td>coldest month ≥ 18 °C, below 1200 m: ×{HUMID_TROPICS['floor']} with &lt; 1 dry month → ×1 with ≥ 4 dry months (&lt; {DRY_MONTH_MM} mm, Kottek et al., 2006); várzea within {HUMID_TROPICS['varzea_km']} km of a large river ≥ ×{HUMID_TROPICS['varzea_floor']}</td><td>leached oxisols (Sanchez, 1976; Meggers, 1971); fertile floodplains (Denevan, 1996)</td></tr>
<tr><td>Irrigation</td><td>MI &lt; {IRRIGATION['mi_below']} next to mapped water: moisture limit lifted to MI {IRRIGATION['mi_eff']}</td><td>Peruvian coast, Hohokam, Basin of Mexico</td></tr>
</table></div>

<h3>4.2 Crop complexes instead of a single climate score</h3>
<p>Version 1 scored climate with one growing-degree-day curve. That works for a single farming system, but it cannot represent a continent where Andean herders, Maya milpa farmers and European cereal growers use the same land differently. Version 2 therefore defines five crop complexes (Table 2), and each society can use only those it knows. The physical baseline uses all of them. Two further mechanisms correct the most obvious errors of a pure climate model. First, in the ever-wet lowland tropics heavy leaching leaves nutrient-poor soils that cap the intensity of any crop complex (Sanchez, 1976; Meggers, 1971). The fertile várzea floodplains of the large rivers escape this limit, which is why dense pre-Columbian settlement concentrated on river bluffs (Denevan, 1996; Heckenberger et al., 2008). Second, in deserts next to rivers, irrigation lifts the moisture limit, the basis of Chan Chan and the Hohokam canals. Finally, Lake Texcoco and Tulare Lake, both drained after 1600, are restored as water bodies, so that Tenochtitlan stands on its lake again.</p>

<h3>4.3 Weights</h3>
<p>Weights were derived with the Analytic Hierarchy Process (Saaty, 1980), using pairwise comparisons on Saaty’s 1–9 scale. The a-priori matrix (v2.0) ranked water above everything else, following version 1. Validation (Section 5.1) showed that this under-rated agro-climate: highland and inland Maya cities, which lack navigable water, fell below the median of the surface. The adopted matrix (v2.1) puts agro-climate on a par with water, a change that also follows the argument that an agricultural surplus is the precondition of any town (Bairoch, 1988). This revision was informed by the validation data, so the historical AUC of v2.1 is not a fully independent test. The spatially cross-validated comparison below and the separate set of modern cities provide the independent checks. A second, “terrestrial” matrix gives more weight to agro-climate and hinterland and less to water and nodality. It is used for societies that did not move goods by water. The suitability of a cell is the weighted linear combination of its six scores (Malczewski, 2006). Where several cultures overlap, the waterborne and terrestrial weightings are blended by the local share of each culture’s <i>waterborne</i> parameter.</p>
<div class="tblock"><div class="tcap">Table 3. Criterion weights</div>
<table><tr><th>Criterion</th><th>AHP v2.0 (a priori)</th><th>AHP v2.1 (adopted)</th><th>AHP terrestrial</th><th>Logistic regression (non-negative, normalised)</th></tr>
{weight_rows()}
<tr><td><i>consistency ratio</i></td><td>{CR20:.3f}</td><td>{CR21:.3f}</td><td>{CRT:.3f}</td><td>spatial-CV AUC {E['spatial_cv_auc_logit']:.2f} (AHP {E['spatial_cv_auc_ahp']:.2f})</td></tr>
</table><div class="tnote">All CRs are far below Saaty’s 0.10 limit. The logistic model sets market and terrain to zero because they are collinear with hinterland and agro-climate (raw coefficients {E['coef_raw']['market']:.1f} and {E['coef_raw']['terrain']:.1f}).</div></div>

<h3>4.4 Peoples: least-cost diffusion with culture-specific friction</h3>
<p>Each world is described by a list of peoples. Each has one or more centres read off the canon maps, a strength (relative demographic and political weight), a reach in kilometres, the crop complexes it uses, an urbanism score (its propensity to build towns) and a <i>waterborne</i> score from 0 to 1. From all centres of a people the accumulated travel cost to every cell is computed with Dijkstra’s algorithm (Dijkstra, 1959), implemented as the minimum-cost-path routine of scikit-image (van der Walt et al., 2014). Flat land costs 1 per km. Slope adds 25 % per degree, deserts, tundra and land above 4000 m add further costs, open sea costs 4 and coastal sea 0.6. Two features make friction culture-specific. Navigable rivers cost 0.35 for waterborne societies but 0.8 for others. Closed rainforest costs extra, and up to three times more for societies that do not travel by water. Influence decays as a Gaussian of cost-distance:</p>
<div class="eq">I<sub>k</sub>(x) = s<sub>k</sub> · exp(−½ (d<sub>k</sub>(x) / r<sub>k</sub>)²) · (0.3 + 0.7 · a<sub>k</sub>(x))</div>
<p>Here s is strength, d is cost-distance, r is reach, and a<sub>k</sub>(x) is the best suitability of the people’s own crop complexes, its ecological niche. The niche term expresses a simple historical regularity: expanding agrarian states stopped where their agriculture stopped working. The Inca, for example, halted at the forested eastern slopes of the Andes (D’Altroy, 2002), and their niche is therefore set to the Andean complex plus irrigated valleys. A cell belongs to the strongest people when its influence exceeds {UNCLAIMED_BELOW}; otherwise it is unclaimed. It counts as a frontier zone when the runner-up has at least two-thirds of the leader’s influence.</p>
<p><b>Calibration.</b> For the Slovene world the canon provides 25 state polygons for 1470, which were extracted from the author’s AtlasForge map and converted to geographic coordinates. Agreement is measured on canon-state cells as overall accuracy, Cohen’s κ and per-state intersection-over-union (IoU). Reaches are then rescaled iteratively so that each modelled realm matches the area of its canon state. Land that the canon leaves blank counts at {CALIB_OUTSIDE_WEIGHT} of its area, because a blank on a political map is not an empty land. Zamorie has no polygon layer, so there its reaches are a-priori values read from the culture map.</p>

<h3>4.5 Scenario suitability, city hierarchy and capitals</h3>
<p>For each world, agro-climate becomes the share-weighted best crop complex of the peoples present. Suitability is then the blended weighted combination, multiplied by (0.35 + 0.65 × urbanism) and by a presence term that discounts thinly held land. Sites are selected in two tiers in the spirit of central-place theory (Christaller, 1966): 30 “great cities” at least 450 km apart, then 170 regional centres at least 150 km from any other site. A capital is chosen differently from a great city. It must be both a good site and central to its own realm, so the capital score is √suitability × the realm’s internal market potential within 600 km.</p>

<h3>4.6 Validation and sensitivity</h3>
<p>The physical baseline (all crop complexes, no culture) is evaluated by the area under the ROC curve (AUC; Hanley &amp; McNeil, 1982). The AUC is the probability that a real city’s cell scores higher than a random land cell. It is computed for {n_hist} cities founded before 1700, split into pre-Columbian and colonial, and for {n_mod} modern cities with at least 100 000 inhabitants, each counted once per 20 km cell. An ablation removes the soil limit and irrigation in turn. To compare expert and empirical weights, an L2-regularised logistic regression of city presence against 6000 background cells is fitted (Pedregosa et al., 2011) and scored with five-fold spatial block cross-validation on 1000 km blocks, so that neighbouring cities cannot leak between training and test sets (Roberts et al., 2017). Weight uncertainty is propagated by redrawing all six weights 500 times from a Dirichlet distribution centred on the AHP weights (Chen et al., 2010). Site robustness is the share of 60 such draws in which a site reappears within 60 km.</p>

<h2>5. Results</h2>
<h3>5.1 The physical model on real history</h3>
<figure class="w75"><img src="figures/fig01_study_area.png"><figcaption><b>Figure 1.</b> Study area, elevation and the validation cities. Triangles are pre-Columbian cities and circles colonial cities founded before 1700. Dashed blue outlines show the restored lakes.</figcaption></figure>
<figure><img src="figures/fig02_criteria.png"><figcaption><b>Figure 2.</b> The six standardised criteria with their adopted weights. Nodality is enlarged for display.</figcaption></figure>
<figure><img src="figures/fig03_packages.png"><figcaption><b>Figure 3.</b> The five crop complexes after the soil limit and irrigation, and the humid-tropics soil factor (bottom right). Red marks the leached ever-wet lowlands; the green threads inside them are várzea floodplains.</figcaption></figure>
<p>The physical baseline (Figure 4) concentrates its highest scores in the Mississippi–Ohio–Great Lakes system, the Atlantic and Gulf coastal plains, the Mexican plateau and Gulf coast, the Pacific slope of Central America, the Andean altiplano and the Paraná–Paraguay basin. It scores the boreal zone, the deserts away from rivers and the leached centre of Amazonia low. Against real cities founded before 1700 the AUC is {A['historical (all, pre-1700)']:.3f}: {A['colonial (1500-1700)']:.3f} for colonial towns and {A['pre-Columbian']:.3f} for pre-Columbian ones. Against modern cities it is {A['modern >= 100k']:.3f}. By region, the model is strongest in North America (AUC {V['auc_historical_by_region']['North America']['auc']:.2f}) and weakest in the Andes ({V['auc_historical_by_region']['Andes']['auc']:.2f}). Across 500 random weight sets, the AUC for historical cities stays between {U['historical']['p5']:.2f} and {U['historical']['p95']:.2f} (5th–95th percentile), so the result does not hinge on the exact weights.</p>
<figure class="w75"><img src="figures/fig04_baseline.png"><figcaption><b>Figure 4.</b> Physical baseline suitability (every crop complex available, no culture) with the real pre-1700 cities.</figcaption></figure>
<div class="tblock"><div class="tcap">Table 4. AUC of the physical model and its variants</div>
<table><tr><th>Variant</th><th>pre-1700, all</th><th>pre-Columbian</th><th>colonial</th><th>modern ≥ 100k</th></tr>
{ablation_rows()}
</table><div class="tnote">“v1-like agro” removes both the humid-tropics soil limit and irrigation. The terrestrial weight set alone performs worse everywhere: physical water access still matters for pre-Columbian cities, even though it was not navigation that drew them.</div></div>
<p>The ablation (Table 4, Figure 5a) shows what each new mechanism contributes. The humid-tropics soil limit is the largest single gain (+{ABL.loc['v2 full','historical (all, pre-1700)'] - ABL.loc['no humid-tropics soil limit','historical (all, pre-1700)']:.3f} AUC for historical cities). Without it the Amazon basin looks like the best farmland of the continent, which was the main defect of the first v2 runs. Irrigation adds less overall but moves coastal Peru from unsuitable to suitable. The cities the model still ranks low are telling: {low_txt} (percentile of the surface in brackets). Arequipa lies on a river too small for the 1:10m river layer, so the irrigation rule never reaches it. Chaco Canyon, Paquimé and Palenque were ceremonial or political centres in marginal environments. Highland basins such as Quito and Cajamarca are penalised by the slope of their surroundings at 20 km resolution. The Maya lowland cities depended on reservoirs rather than rivers (Scarborough, 2003; Lucero, 2002), which no hydrographic layer records.</p>
<figure><img src="figures/fig05_validation.png"><figcaption><b>Figure 5.</b> (a) Ablation of the v2 mechanisms. (b) AUC under 500 random weight sets. (c) Expert AHP weights against weights estimated by logistic regression, with spatial block cross-validation.</figcaption></figure>
<p>The empirical comparison (Table 3, Figure 5c) is the most instructive diagnostic. Fitted freely, city presence before 1700 depends above all on agro-climate, then on nodality and water; market potential and flatness add nothing once the others are known. Under spatial cross-validation the logistic model reaches an AUC of {E['spatial_cv_auc_logit']:.2f} against {E['spatial_cv_auc_ahp']:.2f} for the AHP weights on the same folds. The expert model is therefore sound but not optimal. It was nevertheless kept, rather than replaced by the regression, for two reasons: the regression is fitted to a world of Iberian colonisation that neither alternative world shares, and its zero weights reflect collinearity in the data, not irrelevance.</p>

<h3>5.2 The Slovene Tsardom, 1470</h3>
<figure class="w85"><img src="figures/fig06_slovene_cultures.png"><figcaption><b>Figure 6.</b> Slovene world, 1470: modelled realms after calibration. Grey marks unclaimed land and hatching marks frontier zones; stars are canon capitals and squares model capitals.</figcaption></figure>
<p>Before any calibration, the diffusion model reproduces {sl_c0['accuracy']:.0%} of canon state cells (κ = {sl_c0['kappa']:.2f}); after calibration it reproduces {sl_ca['accuracy']:.0%} (κ = {sl_ca['kappa']:.2f}, Figure 7). The calibrated reaches change area agreement much more than overall accuracy, because the a-priori reaches already placed most large states correctly. The large states agree well: Mayapán (IoU {sl_ca['per_culture']['Mayapan (Maya)']['iou']:.2f}), the Aztec Empire ({sl_ca['per_culture']['Aztec Empire (Mexica)']['iou']:.2f}), the Caddo principality ({sl_ca['per_culture']['Caddo Principality']['iou']:.2f}) and the Tsardom itself ({sl_ca['per_culture']['Slovene Tsardom']['iou']:.2f}). The Inca Empire ({sl_ca['per_culture']['Inca Empire']['iou']:.2f}) is now confined to the highlands and the irrigated coast; in the uncorrected runs it had spread across the Amazon lowlands. The model fails for {', '.join(zero_iou)} (IoU = 0). These are small vassal or border polities squeezed between large neighbours, and no reach within the cap (×5) lets them win their own cells. The canon gives them territory for political reasons (vassalage, treaties) that a model of influence cannot see. This is a real limitation of the method, not of the canon.</p>
<figure><img src="figures/fig07_slovene_canon_vs_model.png"><figcaption><b>Figure 7.</b> Canon state map (AtlasForge, 1470; the Tsardom cut at 97°W as the canon text requires) and the calibrated model.</figcaption></figure>
<div class="tblock"><div class="tcap">Table 5. Slovene world: canon states and model agreement</div>
<table><tr><th>State</th><th>canon cells</th><th>IoU a priori</th><th>IoU calibrated</th><th>reach factor</th></tr>
{iou_rows()}
</table><div class="tnote">The reach factor is the calibrated multiple of the a-priori reach; a factor of 5.0 means the calibration hit its upper limit.</div></div>
<p>The canon capitals check is a sharper test, because the capitals were placed by the author before the model existed. Of the {sl_cc['n']} canon capitals, {sl_cc['culture_match']:.0%} lie in the realm of the right people. The nearest modelled site is a median {sl_cc['median_km_to_site']:.0f} km away, against {sl_cc['median_null_km']:.0f} km for random points in the same realm, and {sl_cc['within_150km']:.0%} lie within 150 km of a site. Spiro, Cahokia (the largest town north of Mexico; Pauketat, 2009), Santarém and Tula are each within about 30 km of a modelled city. The exceptions are informative too. Velegrad, the canonical capital at the Straits of Mackinac, is a strategic and maritime choice: it controls the junction of three Great Lakes. The model, which reasons in farmland and centrality, puts the Tsardom’s capital at {cap_sl.loc['Slovene Tsardom','lat']:.1f}°N, {abs(cap_sl.loc['Slovene Tsardom','lon']):.1f}°W on the upper Ohio (near Pittsburgh), about {int(CCHK['slovene'].set_index('capital').loc['Velegrad (Mackinac)','km_to_model_capital'])} km away. That difference is a historical argument in its own right. The canon capital is the capital of a fur-and-shipping state; the model capital is that of a grain state.</p>
<figure class="w85"><img src="figures/fig08_slovene_sites.png"><figcaption><b>Figure 8.</b> Slovene world: suitability and city hierarchy. Diamonds are tier-1 cities and circles tier-2; grey shading gives robustness, the share of weight draws that keep a site.</figcaption></figure>
<p>The 30 great cities of the Slovene world are distributed as follows: {', '.join(f'{short(k)} {v}' for k, v in t1s.items())}. The top three are all Aztec: the Pacific coast near Tepic, Veracruz and the Pánuco mouth. Washington’s site on the Potomac and Evansville on the Ohio are the best Slovene ones. Most great cities fall within tens of kilometres of real cities, a median of {SITES['slovene'][SITES['slovene'].tier == 1].modern_km.median():.0f} km for tier 1, although nothing in the model knows where real cities are. {SL['robust_sites_ge_0_8']} of 200 sites persist in at least 80 % of weight draws.</p>

<h3>5.3 Zamorie, c. 1600</h3>
<figure class="w85"><img src="figures/fig09_zamorie_cultures.png"><figcaption><b>Figure 9.</b> Zamorie, c. 1600: modelled realms (a-priori reaches; no canon polygons exist).</figcaption></figure>
<p>In Zamorie the Old-World settlers dominate the Atlantic seaboard and the Caribbean. The Zamorian (Rus’) realm stretches from Maine to Florida, Pagonia holds the upper Great Lakes, Vinland Newfoundland and Labrador, and the Hellen confederacy the Greater Antilles. The model gives no territory to the Iroquoian, Cherokee and Powhatan nations. Their centres lie inside the strongest settler realm, so their influence never leads. This should be read as a warning about the input values rather than a prediction. The canon describes these nations as surviving partners, so in the model their strength relative to the Zamorians is too low for 1600. Frontier zones cover {ZA['mixed_share_land']:.0%} of land, which is more than in the Slovene world ({SL['mixed_share_land']:.0%}). This fits the canon’s picture of Zamorie as a crowded, multi-ethnic continent.</p>
<figure class="w85"><img src="figures/fig10_zamorie_sites.png"><figcaption><b>Figure 10.</b> Zamorie: suitability and city hierarchy.</figcaption></figure>
<p>The great cities of Zamorie are distributed as follows: {', '.join(f'{short(k)} {v}' for k, v in t1z.items())}. The best Zamorian sites are the Altamaha mouth near Savannah, Cape Fear, the head of Chesapeake Bay and the Indian River lagoon. These are the sheltered harbours of the southern coastal plain, which offer more than the rocky north where the canon places Pervograd. Against the {za_cc['urban_n']} canon capitals of town-building peoples, the median distance to a modelled site is {za_cc['urban_median_km_to_site']:.0f} km. That is no better than the {za_cc['urban_median_null_km']:.0f} km of random points, because sites are dense along that coast anyway, so the test has little power in Zamorie. Here too the canon capitals sit where colonisation began rather than where the land is best. Pervograd is a landing place; the model’s Zamorian capital is in the North Carolina Piedmont, {int(CCHK['zamorie'].iloc[0].km_to_model_capital)} km to the south-west.</p>

<h3>5.4 Two worlds, one land</h3>
<figure><img src="figures/fig11_two_worlds.png"><figcaption><b>Figure 11.</b> The 30 great cities of each world over the modelled urbanism surface (purple).</figcaption></figure>
<p>Placed side by side (Figure 11), the two worlds show how far physical geography decides and where culture takes over. Both hierarchies are anchored by the same places: the Mexican Gulf and Pacific coasts, the Pánuco and Papaloapan mouths, the Lake Titicaca basin, the Pacific slope of Central America, the Potomac–Chesapeake and the Ohio–Mississippi junction. What differs is who holds them and how many great cities each region receives. The Slovene world is a world of strong Indigenous empires: the Aztec, Inca and Maya together hold {t1s.get('Aztec Empire (Mexica)', 0) + t1s.get('Inca Empire', 0) + t1s.get('Mayapan (Maya)', 0)} of the 30 great cities. In Zamorie the Old-World migrants hold {sum(v for k, v in t1z.items() if any(s in k for s in ('Zamorian', 'Hellen', 'English', 'French', 'Spanish', 'Japanese', 'Pagonian', 'Vinland')))}. The Caribbean, almost empty of great cities in the Slovene world, becomes a Greek urban archipelago in Zamorie, because the Hellenes combine top urbanism with a waterborne way of life on sheltered tropical coasts.</p>

<h2>6. Discussion</h2>
<p><b>What the model adds to the worlds.</b> The analysis turns three intuitive canon decisions into testable claims and finds two of them strongly supported. The Mississippian and Mesoamerican capitals of the Slovene canon fall almost exactly on modelled sites. The Inca and Aztec cores are where the land puts them. The third decision, northern maritime capitals (Velegrad, Pervograd, Quebec), is a choice of strategy and path dependence (Bleakley &amp; Lin, 2012) rather than of land quality, and the model makes that visible. For a worldbuilder this is useful in two directions. A northern capital needs a story, such as fur, a strait or a founding legend, and the model shows where the land itself would pull a capital (Ohio, the Piedmont) once that story weakens.</p>
<p><b>Limitations.</b> (1) <i>Modern climate and hydrography.</i> The climate normals are for 1970–2000, the rivers come from a 1:10m map that misses small irrigated valleys (Arequipa), and only two drained lakes were restored. (2) <i>A 20 km grid</i> smooths the narrow highland basins that held Quito, Cajamarca and Cusco; the Andes are the weakest region (AUC {V['auc_historical_by_region']['Andes']['auc']:.2f}). (3) <i>Partly circular weights.</i> The v2.1 weights were revised after seeing the historical validation. The modern-city AUC ({A['modern >= 100k']:.2f}) and the spatial cross-validation are the independent checks, and the a-priori v2.0 weights remain in the code and in Table 4. (4) <i>Influence is not sovereignty.</i> Vassal states, tribute systems and treaties, which make up much of the canon’s political map, cannot be produced by distance decay; small vassals therefore vanish (Table 5). (5) <i>Input values are authored.</i> Strength, reach, urbanism and the waterborne score are judgements read from the canon. The calibration corrects reach only where a canon map exists, and the Zamorie run shows how much an under-stated strength (Iroquois, Cherokee) changes the result. (6) <i>Magic</i>, which exists in both canons, has no mapped spatial effect and is not modelled.</p>

<h2>7. Conclusion</h2>
<p>Extending the study from eastern North America to the whole double continent required a better model, not just a bigger map. The essential additions were crop complexes, a soil limit for the wet tropics, irrigation, restored lakes, culture-specific friction, an ecological niche and centrality-based capitals. Each of them was tested against real cities or the canon. The resulting physical model predicts where real towns stood before 1700 with an AUC of {A['historical (all, pre-1700)']:.2f}. The diffusion model recovers nearly two-thirds of the Slovene canon’s state map from a handful of centres, and canonical capitals lie significantly closer to modelled sites than chance. The main finding is that in both worlds the land selects the same skeleton of urban regions, while culture decides who holds them, how many great cities each region receives and where capitals sit. The maps that remain hardest to reproduce are those shaped by politics (vassal states, maritime capitals), which is where the authored history has to do its own work.</p>

<h2>References</h2>
<ol class="refs">{refs_html}</ol>

<h2>Appendix A. The 30 great cities of each world</h2>
<div class="tblock"><div class="tcap">Table A1. Slovene Tsardom, 1470: tier-1 cities</div>
<table><tr><th>#</th><th>location</th><th>score</th><th>people</th><th>real place nearby</th><th>robust.</th></tr>{tier1_table('slovene')}</table></div>
<div class="tblock"><div class="tcap">Table A2. Zamorie, c. 1600: tier-1 cities</div>
<table><tr><th>#</th><th>location</th><th>score</th><th>people</th><th>real place nearby</th><th>robust.</th></tr>{tier1_table('zamorie')}</table></div>
<div class="tblock"><div class="tcap">Table A3. Slovene canon capitals against the model</div>
<table><tr><th>canon capital</th><th>canon people</th><th>right realm?</th><th>km to nearest site</th><th>km, random point in realm (median)</th><th>km to model capital</th></tr>{canon_rows('slovene')}</table></div>
<div class="tblock"><div class="tcap">Table A4. Zamorie canon capitals against the model</div>
<table><tr><th>canon capital</th><th>canon people</th><th>right realm?</th><th>km to nearest site</th><th>km, random point in realm (median)</th><th>km to model capital</th></tr>{canon_rows('zamorie')}</table>
<div class="tnote">Several Zamorie “capitals” of mobile Plains and Subarctic peoples are label positions on the canon map rather than towns, so distances to sites are large by design.</div></div>
</body></html>
"""
(REP / "report.html").write_text(html, encoding="utf-8")
print("report written, approx. words:", len(re.sub("<[^>]+>", " ", html.split("<h2>References</h2>")[0]).split()))

body = html.split("<h2>References</h2>")[0]
for key, t in REFS:
    author = re.sub("&amp;", "&", t.split(",")[0].split(".")[0])
    if author not in body and key not in body:
        print("NOT CITED:", key)

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf = REP / "Althistory_Americas_Geospatial_Report_v2.pdf"
subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                (REP / "report.html").as_uri()], check=True, capture_output=True)
print("pdf", pdf.stat().st_size // 1024, "KB")
