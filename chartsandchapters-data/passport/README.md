# The Passport Premium: data preparation

Story 5 of Charts & Chapters (`chartsandchapters/passport/`). These two scripts download real
World Bank data and turn it into the five small files the page loads. The page makes no network
calls of its own.

## Sources

| Source | Exact URLs used | Licence | Downloaded |
|---|---|---|---|
| World Bank, Poverty and Inequality Platform (PIP), data version `20260922_2021_01_02_PROD` (API 1.5.15) | `https://api.worldbank.org/pip/v1/versions`, `/citation`, `/openapi.json`, `/aux?table=countries&format=csv`, `/aux?table=ppp&format=csv`, `/aux?table=cpi&format=csv`, `/poverty-lines?format=json`, `/pip?country=all&year=all&povline=3&format=csv`, `/pip-grp?country=all&year=all&povline=3&group_by=wb&format=csv`, `/pip?country={ISO3}&year={latest survey year}&popshare=0.01&…&popshare=0.99&format=csv` (172 calls), `/pip?country=all&year={1990…2025}&fill_gaps=true&popshare=0.01&…&popshare=0.99&format=csv` (36 calls) | CC BY 4.0. **Verified**: `openapi.json` → `info.license` = "Creative Commons Attribution 4.0 International". | 2026-12-09 |
| World Bank, World Development Indicators (WDI), source 2, last updated 2026-11-11 | `https://api.worldbank.org/v2/country/all/indicator/PA.NUS.PRVT.PP?date=2021&format=json&per_page=20000` (PPP conversion factor, household final consumption, LCU per international $), `https://api.worldbank.org/v2/country/all/indicator/FP.CPI.TOTL?date=2015:2025&format=json&per_page=20000` (consumer price index), `https://api.worldbank.org/v2/sources/2/country/all/metatypes/CurrencyUnit?format=json&per_page=20000` (currency names), `https://api.worldbank.org/v2/country?format=json&per_page=400` | CC BY 4.0 under the World Bank's terms of use for its datasets. **Not verified** on a source page in this build: the API responses carry no licence field. | 2026-12-09 |
| Milanovic, B. (2015), "Global inequality of opportunity: how much of our income is determined by where we live?", *Review of Economics and Statistics* 97(2) | Cited only (text, no numbers taken): https://ideas.repec.org/a/tpr/restat/v97y2015i2p452-460.html | — | — |

Citation string returned by PIP: "World Bank (2026), Poverty and Inequality Platform (version
20260922_2021_01_02_PROD) [data set]. pip.worldbank.org. Accessed on 2026-12-09".

### Why the API and not the catalogue files

The brief pointed to two Data Catalogue entries: 0063646 (100 percentiles per country) and 0064304
(1000 bins, about 950 MB). Every request to
`https://datacatalogapi.worldbank.org/ddhxext/DatasetView?dataset_unique_id=0063646` and
`…=0064304` returned HTTP 429 (too many requests). We tried 15 times per entry, 65 s apart, about
30 minutes in all. So we rebuilt the same percentiles from the PIP API, as the brief allows. Every
number still comes from PIP.

## Method

1. **Percentiles from `popshare`.** For a population share *p*, PIP returns the poverty line *z*
   at which that share is poor, plus the headcount *H* and poverty gap *PG* at that line. The
   Lorenz curve at *H* is L(H) = z·(H − PG)/mean. The average of percentile group *k* is then
   a_k = mean · 100 · (L(k/100) − L((k−1)/100)). We keep the 99 cut points (q1…q99) and the 100
   group means.
2. **One row per country (`countries.csv`).** We use the latest survey year. National coverage is
   preferred; Argentina only has an urban survey, and the page labels it. Where a country has both
   an income and a consumption survey in that year, we keep the welfare type PIP uses for its
   lined-up series. Each row carries a badge: I = income, C = consumption.
3. **The world (`world.csv`, `mountain.csv`, `cdec.csv`).** We use PIP's lined-up estimates
   (`fill_gaps=true`) for 218 economies in every year from 1990 to 2025. 2025 is PIP's nowcast,
   and the page marks it. For each year we pool 218 × 100 percentile groups, each weighted by
   population/100 and spread evenly in log income between its cut points. From that pool:
   - a world CDF on a 2,400-point log grid, inverted to 199 world quantiles (every 0.5%);
   - mountain bins from $0.25 to $512 a day (8 bins per doubling, by region);
   - world mean, median and Gini;
   - three inequality indices, each split between countries and within countries (population
     weighted): Theil T, Theil L (mean log deviation), and the variance of log income. The last
     is our analogue of Milanovic's location share.

   Argentina's lined-up row is urban. We scale its population to the Latin America regional total
   minus the other countries in the region.
4. **Reader conversion (`countries.csv` columns `ppp21`, `cpi_y`, `cpi_ratio`).** The page computes
   per day = income × (12 or 1) / household size / (CPI latest / CPI 2021) / PPP 2021 / 365.
   A country gets a local-currency option only when it has a 2021 PPP, a 2021 CPI and a CPI for
   2022 or later. That is 158 of 172 countries. The others (ARG, BRB, COD, MHL, MMR, NRU, SWZ,
   SYR, TKM, TUV, TWN, VEN, YEM, ZWE) take the income in 2021 PPP dollars.

### Checks

For every year, our rebuilt world share below $3.00 a day was compared with PIP's own `pip-grp`
world headcount. The largest difference over all 36 years is 0.0002 (0.02 percentage points).

| Year | Ours, below $3 | PIP, below $3 | World Gini (ours) | Between-country share: Theil T / Theil L / var. of logs |
|---|---|---|---|---|
| 1990 | 43.41% | 43.41% | 0.689 | 73.7% / 75.8% / 73.7% |
| 2000 | 36.21% | 36.20% | 0.688 | 72.2% / 72.9% / 68.8% |
| 2010 | 20.99% | 20.98% | 0.642 | 67.9% / 68.0% / 64.4% |
| 2019 | 10.76% | 10.76% | 0.612 | 65.6% / 67.6% / 64.9% |
| 2024 | 10.13% | 10.12% | 0.607 | 66.2% / 69.8% / 68.4% |
| 2025 (nowcast) | 9.96% | 9.95% | 0.605 | 66.1% / 69.7% / 68.4% |

### PPP exceptions (checked by hand against PIP's own 2021 PPP)

The WDI PPP series is in today's currency; PIP's is in the 2021 currency. They differ by a known
factor for these countries, and WDI is the right one for a reader typing today's money:

- BGR: euro, 0.385 vs PIP 0.745 lev
- HRV: euro, 0.481 vs PIP 3.636 kuna
- BLR: 2016 redenomination, 0.740 vs 7,395.9
- MRT: 2018 redenomination, 12.12 vs 121.16
- SLE: 2022 redenomination, 3.171 vs 3,170.7

Two WDI values are not in the named currency, so for these we use PIP's PPP
(`ppp_src = P` in `countries.csv`):

- LBR: WDI 0.457 vs PIP 75.9 Liberian dollars per $
- PSE: WDI 0.621 vs PIP 2.007 shekels per $

ZWE has no conversion. WDI gives its PPP in Zimbabwe Gold (from 2024), but its CPI stops in 2022.

Other differences above 2% between WDI's 2021 PPP and the one in PIP are not currency problems.
For most of them the gap is 2-8% (ALB, BEL, COL, CYP, CZE, EST, FRA, GBR, HUN, IRL, LVA, MEX,
MLT, POL, STP). It is larger for EGY (4.11 vs 5.04), SDN (101.4 vs 119.2), TLS (0.446 vs 0.560),
GIN (3,221 vs 3,472) and NRU (1.14 vs 1.34). As the brief specifies, the reader's income uses
WDI; `build.py` prints the full list on every run. For these countries a reader's $/day can be
off by that gap from the ruler PIP used for the distributions, which is inside the page's
-20%/+25% range for all of them but Timor-Leste (26%). PIP's value is kept in the `pip_ppp21` column if
you prefer it.

## Outputs (written to `chartsandchapters/passport/`)

| File | Size | Contents |
|---|---|---|
| `countries.csv` | 182 KB | 172 countries: name, region, income group, survey year, welfare type (I/C), coverage (N/U), mean, median, Gini, 2024 population, currency, PPP, CPI ratio, q1…q99, 100 group means |
| `cdec.csv` | 359 KB | 218 economies × 36 years: lined-up P1, P10…P90, P99 and population |
| `mountain.csv` | 107 KB | year × region: people (millions) in 88 log-income bins |
| `world.csv` | 38 KB | year: population, mean, median, Gini, Theil T/L and variance of logs (total and between), our and PIP's $3 headcount, 199 world quantiles |
| `meta.json` | <1 KB | PIP version, bin edges, year range |

Total: about 686 KB.

## Rebuild

```sh
cd chartsandchapters-data/passport
python3 -I fetch.py      # about 210 PIP calls, one at a time, cached in RAW_DIR; 15-30 minutes
python3 -I build.py      # writes the five files above and prints the checks
```

`fetch.py` takes an optional RAW_DIR argument; `build.py` takes RAW_DIR and OUT_DIR. The default is the session scratchpad
(`/tmp/claude-0/s/835100779611/scratchpad/raw/passport`), which is never committed; `build.py`
reads the same folder. Re-running `fetch.py` only downloads what is missing. A new PIP release
changes the version string and may move numbers slightly; the checks above should still hold to
within about 0.0002.
