#!/usr/bin/env bash
# Download the raw files for story 9, "Risk, Counted in People".
# Usage: bash fetch.sh RAW_DIR      (then: python3 -I build.py RAW_DIR ../../chartsandchapters/risk)
# Hosts: ec.europa.eu (Eurostat API) and opendata.cbs.nl (CBS OData v3). Nothing else.
set -euo pipefail
RAW="${1:?give a folder for the raw downloads}"
mkdir -p "$RAW"; cd "$RAW"
ES="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

GEOS="BE BG CZ DK DE EE IE EL ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE IS NO CH EU27_2020"
G=""; for g in $GEOS; do G="$G&geo=$g"; done
AGES="Y_LT1 Y1-4 Y5-9 Y10-14 Y15-19 Y20-24 Y25-29 Y30-34 Y35-39 Y40-44 Y45-49 Y50-54 Y55-59 Y60-64 Y65-69 Y70-74 Y75-79 Y80-84 Y85-89 Y90-94 Y_GE95"
A=""; for a in $AGES; do A="$A&age=$a"; done
CODES="TOTAL I C00-D48 J F G_H K A_B U071 U072 U_COV19_OTH ACC X60-X84_Y870 P Q V_Y85 W00-W19 X85-Y09_Y871 O"
C=""; for c in $CODES; do C="$C&icd10=$c"; done

# Eurostat: deaths of residents by cause, age and sex (hlth_cd_aro), 2021-2023
for Y in 2021 2022 2023; do
  curl -sf -o "aro_$Y.json" "$ES/hlth_cd_aro?format=JSON&lang=EN&resid=TOT_RESID&time=$Y&sex=F&sex=M$G$A$C"
done
# Eurostat: life tables (probability of dying, qx) since 2019; death rate at 95+ since 2022
curl -sf -o lt.json "$ES/demo_mlifetable?format=JSON&lang=EN&indic_de=PROBDEATH&sex=F&sex=M&sinceTimePeriod=2019$G"
curl -sf -o lt_m95.json "$ES/demo_mlifetable?format=JSON&lang=EN&indic_de=DEATHRATE&indic_de=LIFEXP&age=Y_GE95&sex=F&sex=M&sinceTimePeriod=2022$G"
# Eurostat: population on 1 January by single year of age, since 2019
curl -sf -o pjan.json "$ES/demo_pjan?format=JSON&lang=EN&sex=F&sex=M&sinceTimePeriod=2019$G"
# Eurostat: live births (for the maternal-death rung)
curl -sf -o births.json "$ES/demo_gind?format=JSON&lang=EN&indic_de=LBIRTH&time=2023&time=2024&geo=EU27_2020&geo=NL"

CBS="https://opendata.cbs.nl/ODataApi/odata"
# CBS 7052_95: deaths by underlying cause (short list), age and sex, 1950-2024 (~18 MB, one page)
curl -sf -o cbs_7052_95.json "$CBS/7052_95/TypedDataSet"
# CBS 71936ned: road deaths by mode of transport (all ages, both sexes)
curl -sf -o cbs_71936.json "$CBS/71936ned/TypedDataSet?\$filter=Geslacht%20eq%20'T001038'%20and%20Leeftijd%20eq%20'10000'"
# CBS 84687NED: passenger-kilometres by mode, the Netherlands, population aged 6+
curl -sf -o cbs_84687.json "$CBS/84687NED/TypedDataSet?\$filter=substringof('NL01',RegioS)%20and%20Marges%20eq%20'MW00000'%20and%20Populatie%20eq%20'A048710'"

date -u +%F > downloaded_on.txt
ls -la
