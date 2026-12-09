# Hotel Mama: data preparation

Data for Charts & Chapters story 13, "Hotel Mama: when Europe leaves home"
(`chartsandchapters/mama/`). Every figure comes from Eurostat.

## Sources

Downloaded on 9 December 2026 from the Eurostat dissemination API as JSON-stat 2.0,
full tables with English labels:
`https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<code>?format=JSON&lang=EN`

| Code | Eurostat title | Survey | Last updated by Eurostat | Used for |
|---|---|---|---|---|
| `yth_demo_030` | Estimated average age of young persons leaving the parental household | EU-LFS | 16 Apr 2026 | `leave.csv` |
| `ilc_lvps08` | Persons living with their parents … (population aged 18 to 34 years) | EU-SILC | 20 Oct 2026 | `home.csv` |
| `ilc_lvps09` | Share of young adults aged 18-34 living with their parents by self-defined current economic status | EU-SILC | 20 Oct 2026 | `status.csv` |
| `ilc_lvho07a` | Housing cost overburden rate by age, sex and poverty status | EU-SILC | 8 Dec 2026 | `housing.csv` (ob*) |
| `ilc_lvho05a` | Overcrowding rate by age, sex and poverty status - total population | EU-SILC | 8 Dec 2026 | `housing.csv` (oc*) |
| `ilc_lvho08a` | Median of the housing cost burden distribution by age, sex and poverty status | EU-SILC | 8 Dec 2026 | `housing.csv` (mb1864) |
| `prc_hpi_a` | House price index - annual data | HPI | 1 Oct 2026 | `prices.csv` |

Exact download URLs (one per table):

- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/yth_demo_030?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvps08?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvps09?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvho07a?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvho05a?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvho08a?format=JSON&lang=EN
- https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hpi_a?format=JSON&lang=EN

Human-readable versions: `https://ec.europa.eu/eurostat/databrowser/view/<code>/default/table?lang=en`.

## Licence

© European Union, 1995–2026. Eurostat data is reused under the
[Creative Commons Attribution 4.0 International licence (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
Verified on 9 December 2026 against the
[Eurostat copyright notice](https://ec.europa.eu/eurostat/web/main/help/copyright-notice), which:

- allows commercial and non-commercial reuse if the source is acknowledged and any changes are stated;
- asks for a disclaimer that Eurostat is not responsible for the reuse;
- excludes data for countries other than EU members, EFTA members and official
  acceding/candidate countries from commercial reuse.

For that last point, the United Kingdom and Kosovo are dropped. Every file shipped is
therefore under plain CC BY 4.0. The page footer gives the attribution, the list of
changes and the disclaimer.

Changes made to the data:

- tables filtered to the series listed below and reshaped to one row per series;
- values kept as published (one decimal), except the house price index, which is rounded from two decimals to one;
- flags carried over;
- five-year house-price rises, correlations and rankings calculated on the page;
- country names added.

## What is kept

Countries: EU-27 aggregate (`EU27_2020`, written as `EU`), the 27 member states,
Iceland, Norway, Switzerland, Albania, Bosnia and Herzegovina, Montenegro,
North Macedonia, Serbia and Türkiye. Not every country is in every table.

| Output | Rows | Filter | Columns |
|---|---|---|---|
| `leave.csv` | 102 | `unit=AVG`, sex T/F/M | `g, s, 2000…2025` |
| `home.csv` | 324 | `unit=PC`, sex T/F/M, age `Y18-24`/`Y25-34`/`Y18-34` (written as `1824`/`2534`/`1834`) | `g, s, a, 2003…2025` |
| `status.csv` | 540 | `unit=PC`, same ages, `wstatus` EMP_FT/EMP_PT/EDUC/UNE/INAC_OTH (written as ft/pt/ed/un/ot); both sexes only (the table has no sex split) | `g, a, k, years` |
| `housing.csv` | 972 | `unit=PC`, `rskpovth=TOTAL`, sex T/F/M; overburden ages 18–24, 25–29, 16–29 and all (`ob1824 ob2529 ob1629 obT`); overcrowding ages 20–24, 25–29, 16–29 and all (`oc2024 oc2529 oc1629 ocT`); median burden ages 18–64 (`mb1864`) | `g, s, k, years` |
| `prices.csv` | 30 | `purchase=TOTAL`, `unit=I15_A_AVG` (2015 = 100, nominal) | `g, 2005…2025` |
| `countries.csv` | 37 | name, short chart label, group, search aliases | `g, name, short, group, alias` |
| `meta.json` | – | download date, table titles and Eurostat update times | – |

Each cell is a value followed by its Eurostat flag letters, e.g. `23.4`, `26.6b`, `62.7u`:

| Flag | Meaning |
|---|---|
| `b` | break in series |
| `e` | estimated |
| `p` | provisional |
| `u` | low reliability |
| `d` | definition differs |
| `n` | not significant |

Cells that carry only a flag and no number (`m` missing, `|N` not for publication) are
left empty. Series with no data at all are dropped.

Breaks are not adjusted. The page shows them:

- a dashed connector across the break year, with an open circle;
- the flag named in tooltips, the lookup and the tables;
- a note in the text wherever a change since 2010 includes a jump at the 2021 break.

## Rebuild

```bash
cd chartsandchapters-data/mama
bash fetch.sh /path/to/raw                                        # 7 JSON files, about 4.7 MB
python3 -I build.py /path/to/raw ../../chartsandchapters/mama     # writes the CSVs and meta.json
```

`build.py` uses only the Python standard library. `meta.json` records the build date as
the download date, so run both steps on the same day.
