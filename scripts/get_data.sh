#!/usr/bin/env bash
# Download the open raw data used by americas/ (v2) into data/. About 1 GB download.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data && cd data

get() {  # url, then unzip into a folder named after the archive
  local url="$1" zip; zip="$(basename "$url")"
  [ -e "${zip%.zip}" ] && { echo "have ${zip%.zip}"; return; }
  curl -L --fail -o "$zip" "$url"
  unzip -q -o "$zip" -d "${zip%.zip}" && rm "$zip"
}

# WorldClim 2.1 (Fick & Hijmans 2017): monthly mean temperature and precipitation (5'), elevation (30")
get https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_5m_tavg.zip
get https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_5m_prec.zip
get https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_30s_elev.zip

# Natural Earth 1:10m
get https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip
get https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes.zip
get https://naciscdn.org/naturalearth/10m/physical/ne_10m_rivers_lake_centerlines.zip

# GeoNames cities with population > 500
if [ ! -e cities500.txt ]; then
  curl -L --fail -o cities500.zip https://download.geonames.org/export/dump/cities500.zip
  unzip -q -o cities500.zip && rm cities500.zip
fi

echo "done. Note: v1_eastern_north_america/ also needs data/cut_n30w090.tif, a 3\" SRTM-derived DEM tile (30-90 N, 90-60 W) that is not fetched here."
