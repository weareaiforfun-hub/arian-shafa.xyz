#!/usr/bin/env bash
# Fetch only the AR6 files this story needs, by HTTP range reads of the Zenodo zips.
# Usage: bash fetch.sh RAW_DIR
set -euo pipefail
RAW=${1:?raw dir}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$RAW/nc" "$RAW/global"
Z=https://zenodo.org/api/records/6382554/files
get() { # zip-url member outfile cache
  if [ -s "$3" ]; then echo "have $3"; return; fi
  ZIPREMOTE_CACHE="$4" python3 -I "$HERE/zipremote.py" get "$1" "$2" "$3"
}
# location list (PSMSL ids, names, lat/lon)
[ -s "$RAW/location_list.lst" ] || curl -sSfL "$Z/location_list.lst/content" -o "$RAW/location_list.lst"
for s in ssp126 ssp245 ssp585; do
  get "$Z/ar6.zip/content" "ar6/global/confidence_output_files/medium_confidence/$s/total_${s}_medium_confidence_values.nc" "$RAW/global/total_${s}.nc" "$RAW/ar6_cd.json"
  get "$Z/ar6-regional-confidence.zip/content" "ar6-regional-confidence/regional/confidence_output_files/medium_confidence/$s/total_${s}_medium_confidence_values.nc" "$RAW/nc/total_${s}.nc" "$RAW/reg_cd.json"
  get "$Z/ar6-regional_novlm-confidence.zip/content" "ar6-regional_novlm-confidence/regional_novlm/confidence_output_files/medium_confidence/$s/total_${s}_medium_confidence_values.nc" "$RAW/nc/novlm_${s}.nc" "$RAW/novlm_cd.json"
done
get "$Z/ar6-regional-confidence.zip/content" "ar6-regional-confidence/regional/confidence_output_files/medium_confidence/ssp245/verticallandmotion_ssp245_medium_confidence_values.nc" "$RAW/nc/vlm_ssp245.nc" "$RAW/reg_cd.json"
# sea-level milestones (one gzip tarball; listed then the regional p-boxes extracted)
[ -s "$RAW/ar6-milestones.tgz" ] || curl -sSfL https://zenodo.org/api/records/7098142/files/ar6-milestones.tgz/content -o "$RAW/ar6-milestones.tgz"
mkdir -p "$RAW/ms"
tar --warning=no-unknown-keyword -xzf "$RAW/ar6-milestones.tgz" -C "$RAW/ms" \
  milestones/regional/pb_1f_ssp126_milestone_figuredata.nc milestones/regional/pb_1f_ssp245_milestone_figuredata.nc milestones/regional/pb_1f_ssp585_milestone_figuredata.nc \
  milestones/global/pb_1f_ssp126_milestone_figuredata.nc milestones/global/pb_1f_ssp245_milestone_figuredata.nc milestones/global/pb_1f_ssp585_milestone_figuredata.nc
# observed global mean sea level: Our World in Data grapher "sea-level" (NOAA Climate.gov)
[ -s "$RAW/owid_sea_level.csv" ] || curl -sSfL "https://ourworldindata.org/grapher/sea-level.csv?v=1&csvType=full&useColumnShortNames=true" -o "$RAW/owid_sea_level.csv"
[ -s "$RAW/owid_sea_level.meta.json" ] || curl -sSfL "https://ourworldindata.org/grapher/sea-level.metadata.json?v=1&csvType=full&useColumnShortNames=true" -o "$RAW/owid_sea_level.meta.json"
# Natural Earth (public domain): land for the map, countries to name each gauge's country
mkdir -p "$RAW/ne"
for f in 110m_physical/ne_110m_land 10m_cultural/ne_10m_admin_0_countries; do
  [ -s "$RAW/ne/$(basename $f).zip" ] || curl -sSfL "https://naturalearth.s3.amazonaws.com/$f.zip" -o "$RAW/ne/$(basename $f).zip"
done
echo done
