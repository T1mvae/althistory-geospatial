"""v2 - urban suitability for the whole Americas under alternative-historical scenarios.

Physical model decisions live here; scenario (world) definitions live in scenarios/*.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # americas/
REPO = ROOT.parent
DATA = REPO / "data"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
CACHE = OUT / "cache"

# ---------------------------------------------------------------------------
# Spatial framework
# ---------------------------------------------------------------------------
# One oblique Lambert Azimuthal Equal-Area projection for the whole double
# continent. It is equal-area everywhere, so the geometric mean of the radial
# and tangential scale factors is exactly 1; directional distance error is
# < 8 % within 45 deg of the centre (most settled land) and reaches ~20 % only in
# Alaska and Tierra del Fuego. Site spacing and "nearest city" distances are
# computed on the sphere, so they are not affected.
CRS = "+proj=laea +lat_0=10 +lon_0=-85 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -170.0, -30.0, -56.0, 72.0
CELL = 20_000          # analysis grid (20 km)
FINE = 2_000           # fine grid for slope, water distance, coast shelter (2 km)

# ---------------------------------------------------------------------------
# Criterion standardisation (linear fuzzy membership, Jiang & Eastman 2000)
# ---------------------------------------------------------------------------
NAV_ZERO_KM = 40.0          # navigable water (sea, large lake, large river): 0 at 40 km
MINOR_ZERO_KM = 15.0        # any other natural river / lake
MINOR_WEIGHT = 0.6
SHELTER_RADIUS_KM = 16.0    # coast shelter: share of sea within this radius
SHELTER_FULL, SHELTER_ZERO = 0.25, 0.70   # sea share: <=0.25 sheltered bay (1) ... >=0.70 headland (0)
EXPOSED_COAST_VALUE = 0.55  # an exposed coast is worth 55 % of a sheltered harbour
NODE_ZERO_KM = 30.0         # river confluences / river mouths: 1 at 0 km -> 0 at 30 km
SLOPE_FULL_DEG, SLOPE_ZERO_DEG = 0.0, 5.0   # town site: median slope, 2 km DEM
FARM_SLOPE_ZERO_DEG = 10.0  # farmland tolerates steeper ground (terraces, hill fields) than a town site
ELEV_MAX_M = 4300.0         # hard limit of permanent settlement (Potosi ~4000 m)
HINTERLAND_RADIUS_KM = 40.0
MARKET_RADIUS_KM = 300.0    # Harris (1954) market potential, 1/d kernel
MARKET_D0_KM = 20.0

# ---------------------------------------------------------------------------
# Agricultural packages (crop complexes). Each returns a 0-1 suitability from
# monthly climate + elevation; a society can only use the packages it knows.
# ---------------------------------------------------------------------------
PACKAGES = {
    # Old-World small grains: rye, barley, oats, wheat (+ livestock)
    "cereals": dict(gdd5=(700, 1700), mi=(0.25, 0.55), hot_humid_penalty=0.5),
    # Maize - beans - squash ("three sisters")
    "maize": dict(gdd10=(700, 1500), warm_months=(3, 5), mi=(0.35, 0.75)),
    # Andean highland: potato, quinoa, maize in valleys, camelids
    "andean": dict(elev=(1800, 2600, 3900, 4300), tmean=(4, 8, 16, 20), lat_abs_max=30, mi=(0.25, 0.55)),
    # Tropical root crops: manioc, sweet potato (+ fishing)
    "tropical": dict(tmin_month=(14, 18), mi=(0.6, 1.0)),
    # Potato as a temperate staple (Slovene canon: potato from the 12th c.) - tolerates short seasons
    "potato": dict(gdd5=(450, 1100), mi=(0.3, 0.6)),
}
# Irrigation (Chimu, Hohokam, Nile analogues): in dry land next to a mapped river the
# moisture limit is lifted to IRRIGATION_MI for every package. "irrigated" is also a
# pseudo-package used for the ecological niche of irrigation states (Inca, Chimu, Pueblo).
IRRIGATION = dict(mi_below=0.4, water_min=0.4, mi_eff=0.7, gdd10_min=800)
MI_PET = "thornthwaite"      # moisture index = annual P / annual PET
DRY_MONTH_MM = 60            # Koppen: a month with < 60 mm is a dry-season month
# Humid-tropical soil limit (Meggers 1971; Denevan 1996; Sanchez 1976): in the ever-wet
# lowland tropics leached oxisols cap the intensity of every crop complex. Seasonal
# tropics (>= 4 dry months) and the fertile varzea floodplains escape most of it.
HUMID_TROPICS = dict(tmin_month=18, elev_max=1200, dry_months=(1, 4), floor=0.45, varzea_km=10, varzea_floor=0.8)

# ---------------------------------------------------------------------------
# AHP (Saaty 1-9). Order matches CRITERIA.
# water: access to navigable water incl. harbour shelter
# nodality: river confluences and mouths (break-of-bulk points)
# agro: best agricultural package available
# hinterland: agro x terrain within 40 km
# market: market potential within 300 km (centrality in a productive region)
# terrain: flatness of the town site
# ---------------------------------------------------------------------------
CRITERIA = ["water", "nodality", "agro", "hinterland", "market", "terrain"]
# v2.1 revision: agro raised to parity with water. The a-priori v2.0 matrix (agro < water)
# under-predicted highland and Maya cities in validation (validate.py); the argument
# that a surplus-producing hinterland is the precondition of any town (Bairoch 1988)
# supports parity. The v2.0 matrix is kept as AHP_MATRIX_V20 for comparison.
AHP_MATRIX_V20 = [
    [1,     2,     2,    2,    3,     4],
    [1/2,   1,     1,    1,    2,     3],
    [1/2,   1,     1,    1,    2,     3],
    [1/2,   1,     1,    1,    2,     3],
    [1/3,   1/2,   1/2,  1/2,  1,     2],
    [1/4,   1/3,   1/3,  1/3,  1/2,   1],
]
AHP_MATRIX = [
    #  water nodal  agro  hint  market terrain
    [1,     2,     1,    2,    3,     4],     # water
    [1/2,   1,     1/2,  1,    2,     3],     # nodality
    [1,     2,     1,    2,    3,     4],     # agro
    [1/2,   1,     1/2,  1,    2,     3],     # hinterland
    [1/3,   1/2,   1/3,  1/2,  1,     2],     # market
    [1/4,   1/3,   1/4,  1/3,  1/2,   1],     # terrain
]

# Terrestrial weight set: for societies without navigation or draught animals on
# water (Andean, highland Mexican, Plains). Same AHP logic, but water access is a
# freshwater need rather than a transport advantage: agro and hinterland dominate.
AHP_MATRIX_TERRESTRIAL = [
    #  water nodal  agro  hint  market terrain
    [1,     2,     1/2,  1/2,  1,     2],     # water
    [1/2,   1,     1/3,  1/3,  1/2,   1],     # nodality
    [2,     3,     1,    1,    2,     3],     # agro
    [2,     3,     1,    1,    2,     3],     # hinterland
    [1,     2,     1/2,  1/2,  1,     2],     # market
    [1/2,   1,     1/3,  1/3,  1/2,   1],     # terrain
]
DEFAULT_WATERBORNE = 0.8

# ---------------------------------------------------------------------------
# Cultural diffusion (cost-distance)
# ---------------------------------------------------------------------------
COST_LAND = 1.0
COST_SLOPE_PER_DEG = 0.25     # +25 % per degree of median slope
COST_HIGH_ELEV = 0.5          # +0.5 above 4000 m (puna, glaciers)
COST_RAINFOREST = 1.0         # +1 in closed tropical rainforest (coldest month >= 18 C, < 3 dry months) ...
RAINFOREST_TERRESTRIAL_X = 3.0  # ... x up to 3 for societies that do not move by water (Andean, Mesoamerican)
COST_RIVER_TERRESTRIAL = 0.8  # rivers are a smaller shortcut for non-boating societies
# Ecological niche: a farming society's influence decays where its own crop
# complexes fail (the Inca stopped at the montana; Mexica tribute stopped at the
# desert). influence x (NICHE_FLOOR + (1 - NICHE_FLOOR) * own best package)
NICHE_FLOOR = 0.3
NEGLIGIBLE_INFLUENCE = 0.02   # tails below this do not enter culture shares
COST_ARID = 1.5               # +1.5 in true desert (MI < 0.1)
COST_COLD = 1.0               # +1 in tundra (GDD5 < 300)
COST_RIVER = 0.35             # along navigable rivers / lake shores
COST_SEA_COASTAL = 0.6        # coastal sea within 100 km of land (canoes, ships)
COST_SEA_OPEN = 4.0           # open sea
UNCLAIMED_BELOW = 0.08        # influence below this -> no culture dominates ("blank" on canon maps)
MIXED_RUNNER_UP = 0.67        # frontier: runner-up has >= 2/3 of the leader's influence
CAPITAL_RADIUS_KM = 600       # capitals: centrality within the culture's own territory

# ---------------------------------------------------------------------------
# Site hierarchy (central-place style)
# ---------------------------------------------------------------------------
TIER1_N, TIER1_SPACING_KM = 30, 450     # great cities
TIER2_N, TIER2_SPACING_KM = 170, 150    # regional centres
MODERN_CITY_MIN_POP = 100_000
VALIDATION_MIN_POP = 100_000
CALIB_OUTSIDE_WEIGHT = 0.35   # calibration: modelled land outside every canon state counts half (canon blanks are not empty)
