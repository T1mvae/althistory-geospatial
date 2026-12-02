# Alternative-history geospatial models: where would the cities be?

GIS multi-criteria suitability and cultural-diffusion models of urban location in
alternative-historical Americas. The physical environment is real (WorldClim, Natural
Earth); the peoples come from two authored worlds:

- **Zamorie** (*Заморье*), c. 1600: Rus', Norse, Baltic and Greek settlers alongside Indigenous nations.
- **Slovene Tsardom** (*Словенское царство*), 1470: a Slavic Great-Lakes state among the Mississippian, Mesoamerican and Andean states.

| folder | what |
|---|---|
| `americas/` | **v2**: whole Americas, six criteria, crop complexes, culture-specific least-cost diffusion, two worlds, validation against real pre-1700 cities. Report: `americas/report/Althistory_Americas_Geospatial_Report_v2.pdf` |
| `v1_eastern_north_america/` | v1: the revised course study (Zamorie only, eastern North America, four criteria) |
| `legacy/` | the original 2025 notebook, helper code and submitted web map |
| `scripts/get_data.sh` | downloads the open raw data into `data/` (not committed) |

## v2 (`americas/`)

```
americas/src/config.py         every modelling decision: grid, thresholds, crop complexes, AHP matrices, friction
americas/src/preprocess.py     1. 2 km and 20 km LAEA grids: slope, water, shelter, river nodes, climate
americas/src/physical.py       criteria, crop complexes, soil limit, irrigation, AHP, WLC, baseline
americas/src/scenarios/        zamorie.py, slovene.py: peoples (centres, strength, reach, crops, urbanism, waterborne)
americas/src/model.py          2. per-world diffusion, calibration to canon, city hierarchy, capitals, robustness
americas/src/validate.py       3. AUC vs real cities, ablation, logistic weights with spatial-block CV, weight uncertainty
americas/src/figures.py        4. maps with projection, graticule, scale bar, north arrow, legend, sources
americas/src/webmap.py         5. interactive Leaflet map per world: americas/outputs/<world>/webmap.html
americas/src/build_report.py   6. report HTML + PDF; every number is read from outputs/
americas/src/canon_slovene.py  converts the author's AtlasForge map into americas/canon/slovene_1470_states.geojson
americas/reference/            historical_cities.csv (validation), historical_lakes.geojson (Texcoco, Tulare)
```

Headline results (see the report for details and limitations):

- Physical baseline: AUC 0.72 for 60 real cities founded before 1700 and 0.75 for 880 modern cities ≥ 100k.
- Slovene world: 64 % of canon state cells reproduced (κ 0.61). Canon capitals lie a median 80 km from modelled sites, against 122 km for random points in the same realm.
- Each world gets 30 great cities and 170 regional centres, with robustness to weight changes.

### Reproduce

```bash
scripts/get_data.sh
cd americas/src
python3 preprocess.py && python3 model.py && python3 validate.py && python3 figures.py && python3 webmap.py && python3 build_report.py
```

The whole run takes about 5 minutes and needs about 6 GB of RAM. Requirements: numpy, pandas, scipy, geopandas, shapely, rasterio, pyproj, scikit-image, scikit-learn, matplotlib, folium. The PDF step uses headless Google Chrome.

## v1 (`v1_eastern_north_america/`)

```bash
cd v1_eastern_north_america/src
python3 preprocess.py && python3 model.py && python3 figures.py && python3 webmap.py && python3 build_report.py
```

Needs `data/cut_n30w090.tif` (3″ SRTM-derived DEM tile, 30–90°N 90–60°W) in addition to the data from `get_data.sh`.

## Credits

Canon worlds, maps and texts © Tymofii Kuzmenko. Data: WorldClim 2.1, Natural Earth (public domain) and GeoNames (CC BY 4.0).
