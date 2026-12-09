#!/usr/bin/env bash
# Download metadata.json, gender.csv, other.csv, boundary.geojson and LICENSE for every city repo listed in cities.json.
# Usage: 02_fetch_small.sh RAW_DIR   (RAW_DIR must contain cities.json)
set -u
RAW="$1"; cd "$RAW"; mkdir -p city
python3 -I -c "import json;[print(r['repo']) for r in json.load(open('cities.json'))]" | while read repo; do
  d="city/$repo"; mkdir -p "$d"
  br=""
  for b in master main; do
    code=$(curl -s -o "$d/metadata.json" -w "%{http_code}" "https://raw.githubusercontent.com/EqualStreetNames/$repo/$b/data/metadata.json")
    if [ "$code" = "200" ]; then br=$b; break; fi
  done
  if [ -z "$br" ]; then echo "$repo NO-METADATA"; rm -f "$d/metadata.json"; continue; fi
  echo "$br" > "$d/branch"
  for f in gender.csv other.csv boundary.geojson; do curl -s -o "$d/$f" -w "" "https://raw.githubusercontent.com/EqualStreetNames/$repo/$br/data/$f"; done
  for L in LICENSE LICENSE.md LICENSE.txt; do
    c=$(curl -s -o "$d/$L" -w "%{http_code}" "https://raw.githubusercontent.com/EqualStreetNames/$repo/$br/$L"); [ "$c" = "200" ] || rm -f "$d/$L"
  done
  echo "$repo $br $(ls $d | tr '\n' ' ')"
done
