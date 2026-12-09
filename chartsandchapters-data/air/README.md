# Story 6 · The Air You Breathe: data prep

All raw files were downloaded on **2026-12-09** into
`/tmp/claude-0/s/835100779611/scratchpad/raw/air/` (not committed; re-download with the URLs below).
The scripts write the processed files straight into `chartsandchapters/air/`.
Everything the page uses ships with the page; nothing is fetched at runtime.

## Sources

| # | Source | Exact URL(s) | Licence | Licence checked on the source's own page? |
|---|--------|--------------|---------|------------------------------------------|
| 1 | RIVM / Luchtmeetnet, validated ("vastgesteld") hourly data, 2025 | `https://data.rivm.nl/data/luchtmeetnet/Vastgesteld-jaar/2025/2025.zip` (members `2025_NO2.csv`, `2025_PM25.csv`) | CC BY 4.0 (as listed on data.overheid.nl) | **No.** data.overheid.nl is blocked here. RIVM's own `readme.pdf` / `readme.txt` (Metadata folder) only call the data a free public service. |
| 2 | RIVM validated hourly data, 2019–2024 (New Year nights only) | `https://data.rivm.nl/data/luchtmeetnet/Vastgesteld-jaar/{2019..2024}/{year}.zip` (members `{year}_NO2.csv`, `{year}_PM25.csv`) | same as 1 | same as 1 |
| 3 | RIVM provisional data, January 2026 (hours after midnight of 2025→26) | `https://data.rivm.nl/data/luchtmeetnet/Actueel-jaar/2026_01_NO2.csv`, `.../2026_01_PM25.csv` | same as 1 | same as 1 |
| 4 | RIVM official annual statistics, 1990–2025 | `https://data.rivm.nl/data/luchtmeetnet/Vastgesteld-jaar/Statistieken/statistieken_vastgesteld_{year}.csv` | same as 1 | same as 1 |
| 5 | RIVM station metadata | `https://data.rivm.nl/data/luchtmeetnet/Metadata/luchtmeetnet_meetlocaties.csv`, `luchtmeetnet_meetreeksen.csv` (same folder: `readme.pdf`, `readme.txt`) | same as 1 | same as 1 |
| 6 | KNMI daily weather station data (daggegevens) | POST `https://www.daggegevens.knmi.nl/klimatologie/daggegevens` with `stns=ALL&vars=DDVEC:FHVEC:FG:FHX:FHN:FHNH:FHXH:TG&start=20220101&end=20260131` (→ `knmi/knmi_daily_2022_2026.txt`) and the same with `start=20180101&end=20211231` (→ `knmi/knmi_daily_2018_2021.txt`) | CC BY 4.0 (as listed on data.overheid.nl) | **No.** The file header gives no licence; data.overheid.nl and knmi.nl data pages are blocked here. |
| 7 | Our World in Data, "Exposure to outdoor air pollution" (population-weighted PM2.5, from SatPM v5-gl-06, Washington University in St. Louis) | `https://ourworldindata.org/grapher/outdoor-air-pollution-exposure.csv?v=1&csvType=full&useColumnShortNames=true` (+ `.metadata.json`) | CC BY 4.0 | **Yes**, the saved grapher page names the SatPM licence as CC BY 4.0 and the OWID data as CC BY. |
| 8 | Our World in Data, continents | `https://ourworldindata.org/grapher/continents-according-to-our-world-in-data.csv?v=1&csvType=full&useColumnShortNames=true` | CC BY 4.0 | Yes (OWID page). |
| 9 | Eurostat `sdg_11_52`, premature deaths due to exposure to fine particulate matter (EEA estimates) | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/sdg_11_52?format=SDMX-CSV` (table view: `https://ec.europa.eu/eurostat/databrowser/view/sdg_11_52/default/table`) | Eurostat reuse policy (CC BY 4.0) | **No**, taken from Eurostat's general copyright notice, not checked on a page here. |
| 10 | Natural Earth, Admin 0 countries 1:10m (Netherlands outline for the station map) | `https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip` | Public domain (Natural Earth terms of use) | **No**: the README in the zip only says "free vector and raster map data"; naturalearthdata.com was not fetched. |

Hand-entered values (in `page.html`, cited on the page):
- WHO 2021 air quality guidelines: annual PM2.5 5, NO2 10; 24-hour PM2.5 15, NO2 25 µg/m³. EU 2030 limit values, Directive (EU) 2024/2881: annual PM2.5 10, NO2 20; daily PM2.5 25, NO2 50 µg/m³. Cited to WHO and EUR-Lex. These were not re-checked on the source pages here (who.int and eur-lex were not fetched).
- EEA: 239,000 deaths attributable to PM2.5 in the EU in 2022, −45% vs 2005. Shown only as a quote in the "deaths" drawer and cited to the EEA 2024 publication "Harm to human health from air pollution in Europe" (not fetched).
- The fireworks bans for 2020→21 and 2021→22, cited to Rijksoverheid (not fetched).
- RIVM's reported provisional PM2.5 peak of 530 µg/m³ in Veldhoven at New Year 2026. The provisional file (source 3) shows the same value. Cited to RIVM news (www.rivm.nl not reachable here).

Blocked or unusable hosts found while building: data.overheid.nl, api.ourworldindata.org, cdn.knmi.nl, dataverkenner.knmi.nl, www.rivm.nl, luchtmeetnet.nl/api-docs.
KNMI's hourly endpoint (`/klimatologie/uurgegevens`) answered with headers but **no data rows** for every request method tried, so wind is daily (source 6).
OWID's IHME death counts are marked non-redistributable (403), so deaths come from Eurostat/EEA (source 9) instead.

## Processing

### Time zone
RIVM timestamps are fixed **UTC+1** (`+01:00`), all year. Index 0 of every hourly series is `2025-01-01 00:00 +01:00`.
Dutch summer time (2025-03-30 01:00 UTC to 2025-10-26 01:00 UTC) is the half-open index range `dst = [2114, 7154)`, computed with `zoneinfo("Europe/Amsterdam")`. Inside that range the page adds 1 h to get local clock time.
The New Year nights (31 Dec 18:00 to 1 Jan 06:00) are in winter, when UTC+1 *is* local time.
KNMI days run 00–24 **UT**. Daily air means for the wind chapter use the same UT day: hours i = 24d+1 … 24d+24 of the UTC+1 series, kept only when ≥ 18 hours are present.

### Files written to `chartsandchapters/air/`
- `stations.csv`: the 89 stations with ≥ 75 % hourly coverage in 2025 for NO2 and/or PM2.5. Each row has name, place, lat/lon, type (traffic/background/industrial) and area (urban/suburban/rural) from RIVM metadata, network, the nearest KNMI station with a full 2025 daily wind record (haversine distance), and the official 2025 annual mean from the RIVM statistics file plus the EU-validity flag and coverage.
- `hourly2025.json`: 8,760 hourly values per station and pollutant, rounded to whole µg/m³. They are packed one character per hour: `alph[v+5]`, with `~` plus two characters for values ≥ 85, and `!` for missing. The decoder is in `build_hourly.py` (`dec`), and a round-trip is asserted on every build.
- `wind2025.json`: per KNMI station used, 365 daily `DDVEC` (degrees, 0 = calm/variable) and `FG` (0.1 m/s) values; −1 = missing.
- `nye.csv`: for each turn of the year 2019→20 … 2025→26 and every station/pollutant with ≥ 10 of the 13 hours, the hourly values 31 Dec 18:00 to 1 Jan 06:00. `st` = V (validated) or P (2025→26: hours after midnight are provisional).
- `nyewind.csv`: KNMI `FG` on 31 Dec and 1 Jan for each year and KNMI station.
- `longrun.csv`: annual means 1990–2025 per station from the official statistics (hourly-based mean, else daily-based; EU-valid only), plus national medians by kind (`NL:traffic`, `NL:urban` = urban/suburban background, `NL:rural`), each kept only when ≥ 3 stations report, with the station count `n`.
- `world_pm25.csv`: population-weighted PM2.5 per country 1998–2024 (OWID/SatPM) with OWID continent.
- `deaths.csv`: Eurostat `sdg_11_52` deaths and rate per 100,000 for EU27 and 37 European countries, 2005–2023 (2006 is blank in the source).
- `nl.json`: European Netherlands outline from Natural Earth (Caribbean parts dropped, Douglas–Peucker 0.004°, 9 rings / 461 points).

Total data ≈ 1.43 MB (hourly2025.json ≈ 1.24 MB).

## Rebuild
1. Download the files above into the raw folder with the same layout (`rivm/{year}/{year}.zip`, `rivm/2025/2025_NO2.csv` + `2025_PM25.csv` extracted from the 2025 zip, `rivm/act/`, `rivm/stats/`, `rivm/meta/`, `knmi/`, `owid/`, `eurostat/sdg_11_52.csv`, `ne/` unzipped).
2. `python3 -I build_hourly.py` writes `stations.csv`, `hourly2025.json` and `wind2025.json` (needs pandas).
3. `python3 -I build_nye_longrun.py` writes `nye.csv`, `nyewind.csv` and `longrun.csv` (needs `stations.csv` from step 2).
4. `python3 -I build_context.py` writes `world_pm25.csv`, `deaths.csv` and `nl.json` (needs pandas and `pyshp`; a venv made with `--system-site-packages` plus `pip install pyshp` works).

Raw paths are set in each script's `RAW` constant.
