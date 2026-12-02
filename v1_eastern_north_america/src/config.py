"""Shared configuration for the Zamorie suitability model.

Everything that is a modelling *decision* (thresholds, weights, culture
centres) lives here so that the report can cite one place for it.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT.parent / "data"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
CACHE = OUT / "cache"

# ---------------------------------------------------------------------------
# Spatial reference
# ---------------------------------------------------------------------------
# Lambert Azimuthal Equal-Area centred on the study area. Equal-area means
# every grid cell has the same true area, and distances in metres are close
# to true (< ~2 % scale error inside the study area), so scale bars and
# kilometre thresholds are meaningful. The previous version computed in
# EPSG:4326 degrees and converted with "1 degree = 111 km", which is wrong
# east-west by a factor of cos(latitude) (0.5 at 60 N).
CRS = "+proj=laea +lat_0=45 +lon_0=-75 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"

# Study area: the DEM tile, 30-60 N, 90-60 W
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -90.0, -60.0, 30.0, 60.0

CELL = 10_000      # analysis grid cell size, metres (10 km)
FINE = 1_000       # fine grid for slope / water distance, metres (1 km)

# ---------------------------------------------------------------------------
# Criterion standardisation (fuzzy linear membership, Jiang & Eastman 2000)
# value <= full  -> 1 ; value >= zero -> 0 ; linear in between
# ---------------------------------------------------------------------------
MAJOR_WATER_ZERO_KM = 30.0     # sea / large lake / large river: ~ one day's walk with goods
MINOR_WATER_ZERO_KM = 15.0     # any other natural river or lake
MINOR_WATER_WEIGHT = 0.6       # a small stream is worth at most 60 % of navigable water
SLOPE_FULL_DEG, SLOPE_ZERO_DEG = 0.0, 4.0    # median slope of the 10 km cell, from a 1 km DEM
GDD_ZERO, GDD_FULL = 800.0, 1800.0           # growing degree-days, base 5 C
HINTERLAND_RADIUS_KM = 30.0                  # agricultural catchment of a pre-industrial town
PREC_ZERO, PREC_FULL = 300.0, 600.0          # annual precipitation, mm
GDD_CONSTRAINT = 600.0                       # below this: no grain farming -> excluded

# ---------------------------------------------------------------------------
# AHP pairwise comparison (Saaty 1-9 scale).
# Order: water, climate, hinterland, terrain. Read row vs column:
#   water is "equal-to-moderately" (2) more important than climate and than
#   hinterland, and "moderately" (3) more important than local terrain;
#   climate = hinterland (1); both are 2x terrain.
# ---------------------------------------------------------------------------
CRITERIA = ["water", "climate", "hinterland", "terrain"]
AHP_MATRIX = [
    [1.0, 2.0, 2.0, 3.0],
    [1 / 2, 1.0, 1.0, 2.0],
    [1 / 2, 1.0, 1.0, 2.0],
    [1 / 3, 1 / 2, 1 / 2, 1.0],
]

# ---------------------------------------------------------------------------
# Synthetic cultural centres (lon, lat, sigma_km). Calibrated by hand to the
# author's canon map of Zamorie ("Cultures Map", 2026) - see report Table 3.
# A culture with several centres takes the maximum of its kernels.
# ---------------------------------------------------------------------------
CULTURES = {
    "Russian (Zamorian)": [(-63.5, 45.2, 230), (-68.5, 47.0, 230), (-71.5, 42.6, 230),
                           (-74.8, 41.0, 230), (-77.2, 38.0, 230), (-79.2, 35.0, 230),
                           (-81.6, 31.8, 200)],
    "Nordic (Vinlandic)": [(-68.0, 51.5, 420)],
    "Baltic (Pagonian)":  [(-86.5, 44.5, 260)],
    "Cree":               [(-84.0, 50.5, 380)],
    "Iroquois":           [(-79.5, 43.3, 190)],
    "Cherokee":           [(-84.0, 35.8, 190)],
    "Choctaw":            [(-88.5, 32.5, 210)],
    "Greek (Hellen)":     [(-81.3, 29.3, 150)],
}
CULTURE_COLORS = {
    "Russian (Zamorian)": "#c8323c",
    "Nordic (Vinlandic)": "#8c8c8c",
    "Baltic (Pagonian)":  "#c9a227",
    "Cree":               "#9b6fc6",
    "Iroquois":           "#4fb3d9",
    "Cherokee":           "#5aa05a",
    "Choctaw":            "#a5865f",
    "Greek (Hellen)":     "#3a3fb0",
}
MIXED_TOP_SHARE = 0.60   # cell is "mixed" if its dominant culture holds < 60 %

# ---------------------------------------------------------------------------
# Site selection
# ---------------------------------------------------------------------------
N_SITES = 100
MIN_SPACING_KM = 100
MODERN_CITY_MIN_POP = 100_000      # reference towns for "nearest modern city"
VALIDATION_MIN_POP = 50_000        # towns used for the AUC check
