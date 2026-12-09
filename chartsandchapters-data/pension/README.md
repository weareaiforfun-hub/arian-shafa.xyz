# Story 7 · Same Pension Age, Different Retirements: data prep

This folder rebuilds the six CSV files that `chartsandchapters/pension/` loads. All raw data were downloaded on **2026-12-09**.

## Rebuild

```sh
python3 -I fetch.py RAW_DIR                                     # downloads everything into RAW_DIR
python3 -I build.py RAW_DIR ../../chartsandchapters/pension     # writes the six CSVs
```

Use an empty scratch folder for `RAW_DIR` (about 16 MB, most of it the PDF). `build.py` prints its checks:

- women at 65 in 2021–2024: low education 20.4 years, 11.5 in good health; high education 22.7 years, 15.6 in good health (the published CBS figures)
- the interpolation test below
- row counts and file sizes

## Sources

| # | Source | Exact URL used | Licence | Licence checked on the source's own page? |
|---|---|---|---|---|
| 1 | CBS StatLine **84842NED**, *Gezonde levensverwachting; geslacht, leeftijd en onderwijsniveau* (life expectancy and healthy life expectancy by sex, age and education, 2007/2010–2021/2024; modified 2026-09-16, "Correctie") | `https://opendata.cbs.nl/ODataApi/odata/84842NED/TypedDataSet` (and `/TableInfos`, `/DataProperties`, and one file per dimension) | CC BY 4.0 | **No.** www.cbs.nl is blocked from this environment, and the OData metadata has no licence field. The licence comes from the project's feasibility check, which saw the CBS copyright page in a search extract ("Tenzij anders vermeld … CC BY 4.0"). |
| 2 | CBS StatLine **85445NED**, *Gezonde levensverwachting; inkomen en welvaart* (the same measures by income fifth and by income + wealth fifth) | `https://opendata.cbs.nl/ODataApi/odata/85445NED/TypedDataSet` (and metadata as above) | CC BY 4.0 | No (as row 1) |
| 3 | CBS StatLine **37360ned**, *Levensverwachting; geslacht, leeftijd* (national life expectancy at 65, 67 and 70, 2000–2025) | `https://opendata.cbs.nl/ODataApi/odata/37360ned/TypedDataSet?$filter=(LeeftijdOp31December eq '16500' or LeeftijdOp31December eq '16700' or LeeftijdOp31December eq '17000')&$select=Geslacht,LeeftijdOp31December,Perioden,Levensverwachting_4` | CC BY 4.0 | No (as row 1) |
| 4 | CBS StatLine **71950ned**, *Gezonde levensverwachting* (national healthy life expectancy at 65) | `https://opendata.cbs.nl/ODataApi/odata/71950ned/TypedDataSet?$filter=LeeftijdOp31December eq '16500'` | CC BY 4.0 | No (as row 1) |
| 5 | CBS StatLine **85694NED**: only the definition of the AOW age in its `Leeftijd` dimension, which lists the state-pension age for each year from 2013 to 2031 | `https://opendata.cbs.nl/ODataApi/odata/85694NED/Leeftijd` and `/TableInfos` | CC BY 4.0 | No (as row 1) |
| 6 | Eurostat **demo_mlexpecedu**, life expectancy by age, sex and educational attainment (ISCED 2011) | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_mlexpecedu?format=TSV&compressed=true` | CC BY 4.0 | **Yes**: Eurostat copyright notice, `https://ec.europa.eu/eurostat/web/main/help/copyright-notice` |
| 7 | Eurostat **hlth_hlye**, healthy life years and life expectancy at 65, by sex | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/hlth_hlye?format=TSV&compressed=true` | CC BY 4.0 | Yes (as row 6) |
| 8 | European Commission and Economic Policy Committee, ***The 2015 Ageing Report***, European Economy 3/2015, **Table II.1.4** (statutory retirement ages), 2013 columns | `https://ec.europa.eu/economy_finance/publications/european_economy/2015/pdf/ee3_en.pdf` (table on printed page 65, PDF page 85) | © European Union; reuse is authorised provided the source is acknowledged (Commission reuse policy, Decision 2011/833/EU) | Yes: the notice is printed in the PDF. The 28 rows were typed in by hand (`eu_pension_2013.csv`), and every row carries this source. They were checked again against the PDF text on 2026-12-09. |

The page also **quotes** two figures from Chetty R. et al., "The association between income and life expectancy in the United States, 2001–2014", *JAMA* 2016;315(16):1750–1766 (`https://pubmed.ncbi.nlm.nih.gov/27063997/`). The study's data tables have no clear licence for redistribution, and their host was blocked here, so **no US data are downloaded or shipped**.

## Output files (in `chartsandchapters/pension/`)

| File | Contents | Built from |
|---|---|---|
| `nl.csv` (209 KB) | `lens` (edu = education, inc = income fifth, wlt = income + wealth fifth), `g` (group, 1 = lowest), `sex` (M/F), `age` (0, 1, 5 … 80), `per` (first year of the four-year period: 2007, 2011, 2015, 2017, 2019, 2021), `le` = life expectancy, and four healthy-life-expectancy measures: `gh` good perceived health, `np` no physical limitations (OECD questions), `mh` no psychological complaints (MHI-5; published up to 2019/2022), `ga` no GALI limitation (published from 2015/2018). Each measure has `_lo` and `_hi` (95% interval, CBS "Marges"). 2,808 rows. | 1, 2 |
| `nl_nat.csv` (2 KB) | `year`, `sex` (T/M/F), `e65`, `e67`, `e70`, `gh65` (national healthy LE at 65) | 3, 4 |
| `aow.csv` (1 KB) | `year`, `aow` (state-pension age in decimal years), `years`, `months`, 2000–2031. 65 up to 2012, 67 for 2024–2027, 67 y 3 m for 2028–2031. | 5 |
| `eu_edu.csv` (18 KB) | `geo`, `sex`, `ed` (lo = ISCED 0–2, mid = 3–4, hi = 5–8, tot), `age` (30 or 65), one column per year 2007–2017. A trailing `b` is Eurostat's break-in-series flag. 19 countries, not including NL. | 6 |
| `eu_hly.csv` (13 KB) | `geo`, `sex`, `m` (hly = healthy life years at 65, le = life expectancy at 65), one column per year 2004–2024, `b` flag as above. The EU-27 average and 30 countries; the EU-28 aggregate and the UK are left out. | 7 |
| `eu_pension.csv` (5 KB) | `geo`, `men`, `women` (statutory retirement age in 2013), `note`, `source` | 8 (`eu_pension_2013.csv` here, which also keeps the early-retirement ages) |

Total shipped data: about 248 KB.

## Method notes

- **Ages between CBS's published ages.** The group tables give every fifth age (60, 65, 70 …). The page interpolates in a straight line, for example for a pension age of 67, and marks those values with ≈. The test: on the national table (source 3), which publishes age 67, the line between 65 and 70 (0.6·e65 + 0.4·e70) missed the published e67 by **0.033 years on average and 0.072 at most** (n = 78: 2000–2025 × men, women, total).
- **AOW schedule.** `build.py` reads the year-by-year AOW ages from the text of the `Leeftijd` definition in 85694NED (for example "2019-2021: 66 jaar en 4 maanden"). Ages are fixed five years ahead; for later years the page says "not fixed yet" and uses the latest fixed age (67 y 3 m) unless the reader moves the slider.
- **Eurostat education data.** From 2014 several series jump, and some show higher-educated women living shorter than low-educated women (the move to ISCED 2011 in the surveys). The page opens on 2013, shows Eurostat's `b` flags, and explains this in a drawer.
- **Dutch row in the Europe chart.** NL is not in demo_mlexpecedu, so the page draws the CBS low/high education figures for the four-year period around the chosen year. CBS's groups (up to mbo 1; hbo/wo) are close to, but not the same as, ISCED 0–2 and 5–8. The page says so.
