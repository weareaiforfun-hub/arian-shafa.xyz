# Story 18: The Birthday Calendar (data prep)

`prep.py` builds the five data files in `chartsandchapters/birthday/` from three open sources.
Everything is computed again in the browser from these files. The page never fetches anything from outside the site.

## Sources

| # | Source | Exact URL | Licence | Verified | Downloaded |
|---|--------|-----------|---------|----------|------------|
| 1 | Eurostat, *Live births (total) by month* (`demo_fmonth`), JSON-stat 2.0. Dataset label "Live births (total) by month", updated 2026-11-26 | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_fmonth?format=JSON&lang=EN | CC BY 4.0 (Eurostat copyright notice: "licensed under the Creative Commons Attribution 4.0 International licence"; birth counts are not among the listed exceptions) | Yes: https://ec.europa.eu/eurostat/help/copyright-notice, read 2026-12-09. The old URL `/about-us/policies/copyright` now returns 404 | 2026-12-09 |
| 2a | FiveThirtyEight `births`: US daily births 1994–2003 from CDC/NCHS | https://raw.githubusercontent.com/fivethirtyeight/data/master/births/US_births_1994-2003_CDC_NCHS.csv | CC BY 4.0 | Yes: the repo README says "Unless otherwise noted, our data sets are available under the Creative Commons Attribution 4.0 International License". The repo LICENSE (https://raw.githubusercontent.com/fivethirtyeight/data/master/LICENSE) is the CC BY 4.0 legal text. The folder README (https://raw.githubusercontent.com/fivethirtyeight/data/master/births/README.md) has no other licence note | 2026-12-09 |
| 2b | FiveThirtyEight `births`: US daily births 2000–2014 from the Social Security Administration | https://raw.githubusercontent.com/fivethirtyeight/data/master/births/US_births_2000-2014_SSA.csv | CC BY 4.0 | Yes (as 2a) | 2026-12-09 |
| 3 | Natural Earth 1:10m *Populated places (simple)*, v5.1.2, used only for capital-city latitudes | https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places_simple.zip | Public domain | Yes: https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/LICENSE.md ("Everything here is public domain"), read 2026-12-09. naturalearthdata.com itself was not reachable from the build machine | 2026-12-09 |

The page also quotes three outside facts. They are not data files and were **not** checked against their originals here:
- Jukic et al. 2013, *Human Reproduction* 28(10): median time from ovulation to birth of about 268 days, varying by more than five weeks between women.
- Martinez-Bakker et al. 2014, *Proc. R. Soc. B* 281: the timing of birth seasonality across the US changes with latitude.
- US federal holiday rules, 5 U.S.C. § 6103: the Memorial Day, Labor Day and Thanksgiving dates.

## Choices made in `prep.py`

- **Countries.** Every Eurostat geo code with births by month, plus `EU27_2020`. The page skips the other aggregates (EU28, EA…, EEA…) and four microstates with under 1,000 births a year (AD, LI, MC, SM).
  - `DE` is built from `DE_TOT` (Germany including the former GDR) wherever that series exists.
  - France is `FX` (metropolitan France) for 1960–1993 and `FR` (with overseas departments) from 1994. Eurostat has only `FX` up to 1993.
- **Complete years only.** A country-year is kept only if all twelve months are reported and no month carries the `f` (forecast) flag.
  - `p` (provisional) is kept and shown as provisional.
  - Births with an unknown month (`UNK`) are left out of the monthly shares. The largest unknown share is TR 2004 at 15.3%.
  - A country needs at least 8 complete years to appear. 45 countries plus the EU27 pass, giving 1,822 country-years.
- **Births per day.** `index = (births in month / days in month) / (births in year / days in year) × 100`, using real month lengths, so 28/29-day Februaries and leap years are handled. The page also offers raw monthly totals (`births / (year total / 12) × 100`) for comparison.
- **US daily data: one source per year.**
  - CDC/NCHS covers 1994–2003 and SSA covers 2004–2014. The 2000–2003 overlap is taken from CDC/NCHS.
  - SSA counts run 1.8–2.2% higher than CDC/NCHS in the overlap years (ratios 1.0224, 1.0211, 1.0193, 1.0179 for 2000–2003). This cancels out because each date is compared only with other days of the same year.
  - The script checks that every year is complete and that `day_of_week` matches the calendar.
- **US date index.** For each year, births on a date divided by the mean births for that weekday in that year, times 100. Then averaged over the 21 years, with a standard error (`i`, `se`, both ×10 in the CSV).
  - 29 February has only five years (1996, 2000, 2004, 2008, 2012).
  - Ranks are computed in the browser from `i`.
- **Friday the 13th.** `us_13.csv` holds every 13th from 1994–2014, with births on the 6th, 13th and 20th of that month (the same weekday a week before and after).
- **Conception estimate** (computed in the browser, not here): birth date minus 266 days (38 weeks), counted on a 365-day calendar. This is an estimate and is labelled as one on every surface.
- **Capital latitudes** come from the Natural Earth DBF, read directly with no GIS library.
  - Each country takes the one record with `featurecla` "Admin-0 capital" and its `adm0_a3` code. The script asserts that there is exactly one.
  - København is renamed Copenhagen.
  - The EU27 row has no latitude.

## Output files (in `chartsandchapters/birthday/`)

| File | Rows | Columns |
|------|------|---------|
| `eu_months.csv` | 1,822 country-years | `g` geo code, `y` year, `m1..m12` births, `f` 1 if any month is provisional |
| `countries.csv` | 46 | `g`, `name`, `cap` capital, `lat`, `y0`/`y1` first/last complete year, `n` complete years, `avg` births per year, `note` |
| `us_days.csv` | 366 | `m`, `d`, `i` index×10, `se` standard error×10, `b` mean births, `n` years |
| `us_13.csv` | 252 | `y`, `m`, `w` weekday of the 13th (1 = Monday), `b6`, `b13`, `b20` |
| `meta.json` | – | years, source split, overlap rule, weekday index, Eurostat update stamp, build date, gestation days |

Total about 150 KB.

## Rebuild

```sh
RAW=/some/empty/dir
mkdir -p "$RAW/ne"
curl -sSL -o "$RAW/demo_fmonth.json" 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_fmonth?format=JSON&lang=EN'
curl -sSL -o "$RAW/births_US_births_1994-2003_CDC_NCHS.csv" https://raw.githubusercontent.com/fivethirtyeight/data/master/births/US_births_1994-2003_CDC_NCHS.csv
curl -sSL -o "$RAW/births_US_births_2000-2014_SSA.csv" https://raw.githubusercontent.com/fivethirtyeight/data/master/births/US_births_2000-2014_SSA.csv
curl -sSL -o "$RAW/ne/ne_10m_populated_places_simple.zip" https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places_simple.zip
python3 -I chartsandchapters-data/birthday/prep.py "$RAW" chartsandchapters/birthday
```

The script prints the figures the page states, so you can compare them with the page after a rebuild. On 2026-12-09 it printed:

- NL 1965: busiest month April per day (+6.8%), March in raw totals.
- NL 2024: August (106.0) just ahead of September (105.6). The page shows the unrounded gap, 0.3 points.
- 13 long-run countries: 1960s spring 78% / late summer 8%; 2015–2024 spring 5% / late summer 81%.
- US Friday the 13th −6.3% (35 cases); other 13ths −1.9%.
- Weekday index, Monday to Sunday: 103.8, 114.8, 112.8, 112.3, 110.5, 77.3, 68.5.

Eurostat revises recent months, so a later download can move the last year or two slightly.
