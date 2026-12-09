# Tea or Cha: data preparation

Builds the data files for Charts & Chapters, Story 4 (`chartsandchapters/tea/`).
All sources were downloaded on **2026-12-09**. Raw downloads are not committed; keep them outside the repo.

## Sources

| Source | Exact URL(s) | Licence | Verified on the source's own page? | Used for |
|---|---|---|---|---|
| WALS Online, feature 138A "Tea" (Dahl), CLDF | `https://raw.githubusercontent.com/cldf-datasets/wals/master/cldf/` : `values.csv`, `languages.csv`, `codes.csv`, `parameters.csv`, `StructureDataset-metadata.json` | CC BY 4.0 | Yes: `dc:license` in the CLDF metadata, and on wals.info. Chapter text read at https://wals.info/chapter/138 | 230 languages, word, type (cha 110 / te 84 / other 36), location, family, macroarea, countries |
| World Loanword Database (Haspelmath & Tadmor 2009), CLDF | `https://raw.githubusercontent.com/lexibank/wold/master/cldf/` : `forms.csv`, `borrowings.csv`, `languages.csv`, `parameters.csv`, `cldf-metadata.json` | CC BY 4.0 | Yes: `dc:license` in the CLDF metadata | Chapter 4: forms for tea, coffee, sugar, pepper, potato, maize, tobacco, banana; borrowed score; immediate source language |
| Dutch-Asiatic Shipping (Bruijn, Gaastra & Schöffer), Huygens Institute | `https://resources.huygens.knaw.nl/das/voyages_with_details.csv` (site: https://resources.huygens.knaw.nl/das) | **None stated** | No: the DAS pages (home, intro, colofon, search) state no licence or reuse terms. Used with attribution; reuse terms requested from the Huygens Institute | Chapter 3: voyages counted per year, direction and port group. Only these counts are published, in their own file `voyages.csv` |
| FAOSTAT Crops and livestock products (QCL), bulk | `https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip` | CC BY 4.0 (FAO's statistical database terms) | No: www.fao.org returned 403 from this environment | Item 667 "Tea leaves", element 5510 production: only the latest-year (2024) country shares |
| FAOSTAT Food Balances, old methodology (FBSH), bulk | `https://bulks-faostat.fao.org/production/FoodBalanceSheetsHistoric_E_All_Data_(Normalized).zip` | CC BY 4.0 | No (as above) | Chapter 5: item 2635 "Tea (including mate)", production (5511), food (5142), food supply kg/capita/yr (645); population (item 2501, element 511) |
| FAOSTAT Food Balances, new methodology (FBS), bulk | `https://bulks-faostat.fao.org/production/FoodBalanceSheets_E_All_Data_(Normalized).zip` | CC BY 4.0 | No (as above) | Checked, then **not used** (see the unit note below) |
| Natural Earth 1:110m admin 0 countries | `https://naturalearth.s3.amazonaws.com/110m_cultural/ne_110m_admin_0_countries.zip` (v5.1.1) | Public domain | Yes: stated in the README bundled with the download | ISO alpha-2 to M49 codes, country names |
| Natural Earth 1:10m coastline | `https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_coastline.zip` (v5.0.0-pre9) | Public domain | Yes (as above) | Distance from each WALS point to the sea |
| world-atlas 2.0.2 (Natural Earth 110m as TopoJSON) | `https://registry.npmjs.org/world-atlas/-/world-atlas-2.0.2.tgz`, file `countries-110m.json` | ISC (package); data public domain | Yes: `package.json` and README | Base maps (`world.json`) |
| Natural Earth 1:110m coastline | `https://naturalearth.s3.amazonaws.com/110m_physical/ne_110m_coastline.zip` | Public domain | Yes | Downloaded, superseded by the 10m coastline (it misses small islands such as Tahiti and Malta) |

## Rebuild

Needs Python 3 with numpy. Run every script with `-I -B` (isolated mode, no bytecode), passing the paths as arguments, and keep the raw files in their own directory away from these scripts.

```sh
RAW=/path/to/raw/tea          # holds wals/ wold/ das/ fao/ ne/ (layout below)
OUT=/path/to/chartsandchapters/tea

python3 -I -B 01_extract_fao.py "$RAW/fao"    # streams qcl.zip, fbs.zip, fbsh.zip -> fao/fao_tea_extract.csv
python3 -I -B 02_build.py "$RAW" "$OUT"         # writes all eight files below
```

Raw layout: `wals/*.csv+json`, `wold/*.csv+json`, `das/voyages_with_details.csv` (semicolon-delimited), `fao/{qcl,fbs,fbsh}.zip`, `ne/adm/ne_110m_admin_0_countries.*`, `ne/coast10/ne_10m_coastline.*`, `ne/package/countries-110m.json` (the unpacked npm tarball).

`02_build.py` asserts the WALS totals (230 languages; 110 / 84 / 36) and prints the checks it relies on: coastline medians, DAS totals, WOLD counts per concept, FAO year range.

## Files written (in `chartsandchapters/tea/`)

| File | Contents |
|---|---|
| `langs.csv` | 230 WALS languages: id, name, word, type, lat, lon, family, genus, macroarea, WALS countries, main country (M49), km to coast, schematic route id, position along it (0–1), km from the route, WOLD id |
| `routes.json` | 48 hand-drawn schematic routes (from `routes.py`): word, land/sea, animation order (t0–t1, not dates), name, description, points, length |
| `voyages.csv` | DAS voyages aggregated to year × direction (o = outward, h = homeward) × port group. Self-contained: deleting it and its chapter removes DAS entirely |
| `wold.json` | WOLD languages, and forms for 8 concepts with borrowed score (1–5), immediate source language and source word |
| `fao.csv` | FBSH 1961–2013 per country: production and food supply (thousand tonnes, made tea), kg per person, population |
| `fresh.csv` | QCL 2024 fresh-leaf production per country (m49 0 = world) |
| `countries.csv` | Country names, main WALS language (from `crosswalk.csv`, 113 countries), basis, mate flag, multilingual note |
| `world.json` | world-atlas countries-110m, `land` object and all properties except `name` removed |

## Curation and judgement calls

- **Main language per country** (`crosswalk.csv`, hand-made, 113 countries, 30 flagged multilingual): a WALS language whose `Country_ID` includes the country (`wals`), or an official language in the sample (`official`). Countries with a large second language that disagrees are flagged `Multilingual: …` (India: Telugu says te; Nigeria: Yoruba says te; China: Min Nan says te). Arabic-speaking countries other than Egypt are left unmapped, because WALS only has Egyptian Arabic.
- **A language's own main country** (`langs.csv` `main`): the first WALS country code, with `MAIN_OVERRIDE` in `02_build.py` where that code is not the language's centre (English → GB, Swahili → TZ, Hausa → NG and others).
- **Schematic routes** (`routes.py`): drawn through real trading places to illustrate the WALS chapter's account (cha overland and via Portuguese Macao, te by sea from Amoy with the Dutch). They are not documented paths and are labelled "schematic" on the page. Each cha or te language is attached to the route of its own type that reaches it first in the animation, among the routes passing within 150 km of its nearest route (`TEA_WINDOW`). Languages more than 1,200 km from any route are left unattached and appear at the end.
- **Distance to coast**: haversine from the WALS point to the nearest vertex of the 1:10m coastline. The 12 Caspian shoreline records are dropped (it is a lake). Medians: te 74 km, cha 377 km, other 235 km (the page computes these itself).
- **DAS port groups**: Batavia (+Jacatra); Bantam; Ceylon (+Colombo, Gale, Negombo, Bathicaloa, "Ceylon?"); Canton (the table's "China"); Bengal; Coromandel (+Pulicat, Masulipatnam, Negapatnam, Tegenapatnam, Pondicherry, Tuticorin); Malabar & Surat (+Goa, Malabar, Cochin); The Cape; other named places → Other; blank → Unknown. Direction comes from the voyage number (< 5000 outward). Two typo numbers (≥ 10000) take their direction from the departure place. Year = year of departure. 9 voyages without any year are skipped. Totals: 4,786 outward, 3,399 homeward.
- **WOLD to WALS**: matched by Glottocode (13 languages), plus Indonesian by name. 14 overlap.
- **Yerba mate**: FAO item 2635 is "Tea (including mate)". Argentina, Uruguay, Paraguay and **Brazil** are flagged `mate=2` and excluded from rankings, counts and medians on the page. Brazil's 517 kt of "tea" grown in 2013 is overwhelmingly mate. Chile, Lebanon and Syria are `mate=1` (marked †).

### FAO unit break (why Chapter 5 ends in 2013)

QCL "Tea leaves" is made (dry) tea up to 1990 and **fresh leaf from 1991** (the series jumps about 4.35×, Turkey about 5×). The new FBS (2010 onward) inherits this for tea growers and gives impossible food supplies (Kenya 47.5 kg per person in 2020; Sri Lanka 54–69 kg). FBSH (old methodology) is consistent made-tea weight from 1961 to 2013, so Chapter 5 uses FBSH only, and QCL 2024 is used only for within-year shares.

## Notes against the original blueprint

- WALS and WOLD overlap in 14 languages, not 41 (41 is WOLD's own total).
- Malay is not in WALS 138A; the guess card uses Indonesian.
- WALS codings kept as published although they look odd: Lesser Antillean French Creole's word is given as "te" but coded cha; Basque "dute" is coded cha.
- With immediate sources, the top donor for coffee in WOLD is Spanish (7), not Arabic (2) or Turkish (2).
