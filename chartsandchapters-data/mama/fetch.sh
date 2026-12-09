#!/usr/bin/env bash
# Download the seven Eurostat tables used by "Hotel Mama" (JSON-stat 2.0, full tables, English labels).
# Usage: bash fetch.sh [RAW_DIR]   (default: ./raw, never committed)
set -euo pipefail
RAW="${1:-./raw}"
mkdir -p "$RAW"
BASE="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
for c in yth_demo_030 ilc_lvps08 ilc_lvps09 ilc_lvho05a ilc_lvho07a ilc_lvho08a prc_hpi_a; do
  curl -sS --fail -o "$RAW/$c.json" "$BASE/$c?format=JSON&lang=EN"
  echo "$c $(wc -c < "$RAW/$c.json") bytes"
done
