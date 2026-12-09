# Hotter Than the Year You Were Born: data preparation

Builds the data files in `chartsandchapters/hotter/` (story 15). All downloads were made on **2026-12-09**.

## Sources

| Source | Exact URL(s) | Licence | Licence verified? | Used for |
|---|---|---|---|---|
| Our World in Data, “Annual temperature anomalies” (indicator 1357401, last updated 2026-11-11), from Copernicus C3S **ERA5** monthly averaged data on single levels (Hersbach et al. 2023, doi:10.24381/cds.f17050d7; method Hersbach et al. 2020, *QJRMS* 146:1999–2049) | https://ourworldindata.org/grapher/annual-temperature-anomalies.csv?v=1&csvType=full&useColumnShortNames=true (570,765 bytes, sha256 `16911f33…f0b5`) and `.metadata.json` with the same query | ERA5: CC BY 4.0; OWID processing: CC BY 4.0 | **Partly.** OWID's own pages (the grapher page footer) state CC BY for OWID's work. The origin record in OWID's metadata names the licence “Copernicus License” (link to the CDS dataset page). That ERA5 is now CC BY 4.0 comes from a web search showing ECMWF's licence page (apps.ecmwf.int/datasets/licences/era5); cds.climate.copernicus.eu, apps.ecmwf.int, forum.ecmwf.int and api.ourworldindata.org are blocked from the build machine, so this was not checked on Copernicus's own pages. Either licence allows redistribution with the attribution “Contains modified Copernicus Climate Change Service information (2026)”, which the page footer carries. | Every chapter except 4: annual values 1940–2025 |
| Our World in Data, “Monthly temperature anomalies” (indicator 1357412, same origin) | https://ourworldindata.org/grapher/monthly-temperature-anomalies.csv?v=1&csvType=full&useColumnShortNames=true (7,540,843 bytes, sha256 `0b335ec2…6577`) and `.metadata.json` | As above | As above | Chapter 5: monthly values January 1940 – October 2026 |
| KNMI daily weather data, station 260 De Bilt, daily maximum temperature (TX; TG and TN were also downloaded but are not used) | POST https://www.daggegevens.knmi.nl/klimatologie/daggegevens with `stns=260&vars=TX:TG:TN&start=19010101&end=20261208` (1,519,385 bytes, sha256 `34c9ade1…6817`; data run to 2026-12-07) | CC BY 4.0 per KNMI dataset listings on data.overheid.nl (from the research brief) | **Not verified.** The download service (daggegevens.knmi.nl, including its /klimatologie/info page) states no licence; knmi.nl, dataplatform.knmi.nl and data.overheid.nl are blocked from the build machine. The file header says “SOURCE: ROYAL NETHERLANDS METEOROLOGICAL INSTITUTE (KNMI)”, which the page credits. | Chapter 4 |
| Natural Earth 1:110m admin-0 countries | https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson (838,726 bytes, sha256 `6866c877…977f`) | Public domain | **Yes**, on source: `LICENSE.md` in the same repository (“Everything here is public domain”) | Chapter 3 map |
| World Bank WDI, AG.LND.TOTL.K2 land area (from FAO), latest value per country (mostly 2023) | https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?format=json&per_page=20000&mrnev=1 (51,306 bytes) | CC BY 4.0 (World Bank terms for WDI) | **Not verified** on a source page (the API carries no licence field; datacatalogapi.worldbank.org answered 429). Only a derived flag is shipped, not the areas. | `small` flag in `annual.csv` |

### The baseline

OWID's metadata says each anomaly is the difference from the **1991–2020** mean of the same country (and, for monthly data, the same calendar month), “the standard reference period used by our data source, the Copernicus Climate Change Service”. Country values are latitude-weighted averages of ERA5 2 m temperature over the country's land, cut with World Bank boundaries; the World value covers land and ocean. OWID warns that the method “might not be as effective for countries with very small landmasses”.

### The KNMI caveat

Every KNMI daily file starts with: “These time series are inhomogeneous because of station relocations and changes in observation techniques. As a result these series are not suitable for trend analysis. For climate change studies we refer to the homogenized series of daily data … or the Central Netherlands Temperature.” The homogenised series could not be downloaded (knmi.nl blocked), so the page shows raw counts, shades 1901–1950 (the older thermometer screen) and fits no trends.

## Rebuild

```sh
RAW=/tmp/claude-0/s/835100779611/scratchpad/raw/hotter   # any scratch folder
sh fetch.sh $RAW                                          # ~10 MB of downloads
python3 -I build.py $RAW ../chartsandchapters/hotter      # standard library only, a few seconds
```

`build.py` prints the entity counts, the small-country list and the map shapes that have no temperature series (W. Sahara, Fr. S. Antarctic Lands, Taiwan, N. Cyprus, Somaliland).

## Shipped files (in `chartsandchapters/hotter/`)

| File | Size | What it holds |
|---|---|---|
| `annual.csv` | 110 KB | One row per entity, 213 rows: `code` (ISO3; `OWID_WRL` for the world; `XKX` for Kosovo, OWID's `OWID_KOS`; `R_…` for OWID's NIAID regions, which have no code), `name` (OWID's name with the “(NIAID)” tag removed; the NIAID “Australia” region becomes “Australia (continent)” so it can't be confused with the country), `kind` (`w` world, `c` country/territory, `r` continent region, `o` ocean/sea region), `small` (1 = less than 2,000 km² of land per the World Bank, 2 = no World Bank land area listed), then annual anomalies 1940…2025 in °C, rounded to 0.01. |
| `monthly.csv` | 768 KB | Countries and the world only (195 entities): `code`, `year`, `m1`…`m12` = monthly anomaly in **tenths of a degree** as whole numbers (−12 = −1.2 °C), empty where not yet published (Nov–Dec 2026). |
| `debilt.csv` | 9 KB | One row per year 1901–2026: `days` with a TX value, `c20`…`c36` = number of days with TX ≥ that many °C, `txmax` and `txmax_date` (hottest day, earliest date on ties), `jja_tx` (mean June–August TX, not used on the page). 2026 has 341 days (to 7 December). |
| `map.json` | 131 KB | Natural Earth 110m outlines, coordinates rounded to 0.1°, Antarctica dropped; `c` = code matching `annual.csv` (empty if there is no series), `n` = Natural Earth name, `p` = MultiPolygon rings. |
| `meta.json` | <1 KB | First/last ERA5 year and month, baseline, OWID update date, KNMI first/last day, small-country threshold, download date. |

Total data shipped: **1,018,439 bytes**.

## Checks against the brief (computed from the raw downloads)

- Netherlands 2016–2025 vs 1961–1970: **+1.91 °C**; World **+1.06 °C**; Spain **+1.85 °C**; India **+0.78 °C** (the brief's hook figures are confirmed). The page uses calendar decades, so its dek says 2016–2025 vs the 1960s (1960–1969): Netherlands +1.86 °C, World +1.06 °C (ratio 1.74, phrased “75% more than”, not “almost double”).
- 143 of 194 countries and territories warmed more than the world from the 1960s to 2016–2025 (149 from the 1950s, 136 from the 1990s).
- De Bilt: hottest day 37.5 °C on 25 July 2019; the 2020s (2020–2026) average 33.6 days ≥ 25 °C and 7.4 days ≥ 30 °C a year, above every earlier decade in the raw record (best earlier: 29.5 in the 2000s; 4.9 in the 2010s).
