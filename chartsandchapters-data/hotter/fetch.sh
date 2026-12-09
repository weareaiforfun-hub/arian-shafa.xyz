#!/bin/sh
# Downloads the raw files for "Hotter Than the Year You Were Born" (Charts & Chapters story 15).
# Usage: sh fetch.sh /path/to/raw/folder      (nothing here is committed; the raw folder is scratch space)
set -eu
RAW=${1:?usage: sh fetch.sh RAW_DIR}
mkdir -p "$RAW/owid" "$RAW/knmi" "$RAW/ne" "$RAW/wb"

# 1. Our World in Data: ERA5 temperature anomalies by country (annual and monthly), with metadata
for g in annual-temperature-anomalies monthly-temperature-anomalies; do
  curl -fsS -o "$RAW/owid/$g.csv" "https://ourworldindata.org/grapher/$g.csv?v=1&csvType=full&useColumnShortNames=true"
  curl -fsS -o "$RAW/owid/$g.metadata.json" "https://ourworldindata.org/grapher/$g.metadata.json?v=1&csvType=full&useColumnShortNames=true"
done
# the grapher page embeds the origin metadata (producer, citation, licence name)
curl -fsS -o "$RAW/owid/grapher_annual.html" "https://ourworldindata.org/grapher/annual-temperature-anomalies"

# 2. KNMI daily station data, De Bilt (station 260): daily max, mean and min temperature, 1901 to the latest day
curl -fsS -X POST -d "stns=260" -d "vars=TX:TG:TN" -d "start=19010101" -d "end=20261208" \
  -o "$RAW/knmi/debilt_daily.txt" https://www.daggegevens.knmi.nl/klimatologie/daggegevens

# 3. Natural Earth 1:110m countries (public domain), for the map in chapter 3
curl -fsS -o "$RAW/ne/ne_110m_admin_0_countries.geojson" \
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson
curl -fsS -o "$RAW/ne/LICENSE.md" https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/LICENSE.md

# 4. World Bank WDI land area (latest value per country), only used to flag very small countries
curl -fsS -o "$RAW/wb/land_area.json" \
  "https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?format=json&per_page=20000&mrnev=1"
echo "done: $RAW"
