# Geospatial Project: urban suitability in the alternative-historical Zamorie

Revised version (December 2026) of the geospatial suitability study. The 2025 version, its notebook and the lecturer's feedback are in `legacy/`.

## Structure

```
data/                     raw inputs: DEM (cut_n30w090.tif), WorldClim 2.1, Natural Earth, GeoNames
src/config.py             every modelling decision: thresholds, AHP matrix, culture centres
src/preprocess.py         1: reprojects to LAEA; 1 km slope and water distance; 10 km grid
src/model.py              2: criteria, AHP, cultures, site selection, validation, sensitivity
src/figures.py            3: maps with full cartographic elements
src/webmap.py             4: interactive Leaflet map
src/build_report.py       5: report/report.html (numbers are read from outputs/)
Zamorie_Geospatial.ipynb  runs steps 1–5 in order, with outputs
outputs/                  candidate_sites.csv, model_summary.json, figures/, zamorie_city_locations.html
report/                   report.html + Zamorie_Geospatial_Report_revised.pdf
REVISION_NOTES.md         how each feedback comment was addressed
legacy/                   2025 notebook, utils.py, submitted map, feedback PDF, images from the old report
```

## Reproduce

```bash
cd src && python3 preprocess.py && python3 model.py && python3 figures.py && python3 webmap.py && python3 build_report.py
```

To make the PDF:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --print-to-pdf=report/Zamorie_Geospatial_Report_revised.pdf "file://$PWD/report/report.html"
```

Requirements: geopandas, rasterio, shapely, pyproj, scipy, matplotlib, folium, pandas, numpy.
`data/output_hh.tif` and `data/srtm_23_03/` were used only by the 2025 version and can be deleted.
