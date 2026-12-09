# Life by the Kilo: data preparation

Builds the data files in `chartsandchapters/kilo/` (story 8). All downloads were made on **2026-12-09**.

## Sources

| Source | Exact URL(s) | Licence | Licence verified? | Used for |
|---|---|---|---|---|
| Bar-On, Phillips & Milo (2018), *The biomass distribution on Earth*, PNAS, repository `milo-lab/biomass_distribution` | https://raw.githubusercontent.com/milo-lab/biomass_distribution/master/results.xlsx (36,416 bytes, sha256 `fc4c6e94…8667a`) | MIT | Yes, on source: `LICENSE` in the repository ("Copyright (c) 2017 yinonbaron"), fetched from raw.githubusercontent.com | Ch1 (Bar-On view), Ch2 tree of life, Ch3 poultry vs wild birds, Ch4 pre-human panel |
| Greenspoon et al. (2023), *The global biomass of wild mammals*, PNAS, repository `milo-lab-public/mammal_biomass` (commit `7dc16868e596`, 2023-10-25) | https://gitlab.com/milo-lab-public/mammal_biomass/-/raw/master/results/human_and_domesticated.csv · `results/results_grouped_by_order.csv` · `results/wild_land_mammal_biomass.csv` · `results/wild_marine_biomass.csv` · `data/all_species_list.csv` · `data/common_names.csv` (same base URL) | MIT | Yes, on source: GitLab API licence field (`mit`) and `LICENSE.txt` ("Copyright © 2023 Milo Lab, Weizmann Institute of Science") | Ch1 (Greenspoon view and magnifier), Ch5 species lookup |
| Greenspoon et al. (2025), *The global biomass of mammals since 1850*, Nature Communications, repository `milo-lab-public/mammal_biomass_since_1850` (commit `737cbbbeee8f`, 2025-08-17) | https://gitlab.com/milo-lab-public/mammal_biomass_since_1850/-/raw/main/results/wild_terrestrial_biomass.csv · `results/total_marine_biomass.csv` · `results/human_and_domesticated/human_biomass.csv` · `results/human_and_domesticated/total_domesticated_mammal_biomass.csv` · `results/human_and_domesticated/human_population.csv` · `data/wild_terr/species_with_estimates/{Bison_bison,Loxodonta_africana,Odocoileus_virginianus}.csv` | MIT | Yes, on source: GitLab API licence field (`mit`), `LICENSE.txt` and the README's "License: MIT" | Ch4 1850→2021 chart, head-count humans line, three species population tracks |
| FAOSTAT Crops and livestock products (QCL), element "Stocks" | https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip (33,921,825 bytes, Last-Modified 2025-12-31) | CC BY 4.0 | Via search extract of the FAO Statistical Database Terms of Use (www.fao.org is blocked from the build machine) | Ch3 poultry flocks and ranking, Ch4 world and country herds |
| FAOSTAT Food Balances (2010–) | https://bulks-faostat.fao.org/production/FoodBalanceSheets_E_All_Data_(Normalized).zip (64,823,154 bytes, Last-Modified 2026-11-23) | CC BY 4.0 | As above | Ch6 diet preset (food supply, kg/capita/yr), population |
| FAOSTAT Land Use | https://bulks-faostat.fao.org/production/Inputs_LandUse_E_All_Data_(Normalized).zip (2,970,716 bytes, Last-Modified 2026-10-02) | CC BY 4.0 | As above | Ch6 farmland per person, KPI pasture share |
| Poore & Nemecek (2018), land use per kg of food, via Our World in Data | https://ourworldindata.org/grapher/land-use-per-kg-poore.csv?v=1&csvType=full&useColumnShortNames=false | **No licence stated** for the underlying data (OWID's metadata lists none for this origin) | Checked OWID metadata: no licence | Ch6, **as cited figures only**: the 38 values are typed into `page.html` as a small cited table, not shipped as a data file |

FAO's requested citation form is used in the page footer, e.g. "FAO. 2025. FAOSTAT: Crops and livestock products. Licence: CC BY 4.0."

## Rebuild

```sh
RAW=/tmp/claude-0/s/835100779611/scratchpad/raw/kilo        # any scratch folder
mkdir -p $RAW/fao $RAW/milo/mb $RAW/milo/mb1850
# 1. download the files listed above into $RAW/fao (zips, unchanged), $RAW/milo/bo_results.xlsx,
#    $RAW/milo/mb/<repo path> and $RAW/milo/mb1850/<repo path> (keep the repository paths).
#    GitLab sometimes answers 429: wait a minute and retry.
# 2. stream the FAOSTAT zips (nothing is unzipped to disk; ~40 s)
python3 -I 01_extract_fao.py $RAW
# 3. build the shipped files (needs openpyxl and pycountry)
python -I 02_build.py $RAW ../chartsandchapters/kilo
```

## Shipped files (in `chartsandchapters/kilo/`)

| File | What it holds |
|---|---|
| `mammals.csv` | Ch1 tiles. Greenspoon 2023 (wet mass, Mt): 17 human/domesticated items, 10 wild land order groups (checked to equal the sum of the species file), wild marine mammals by family (the six largest families, the rest summed). Bar-On 2018 (Gt C): humans, livestock, wild land and wild marine mammals. |
| `baron.json` | Bar-On 2018 Table 1 split by kingdom and environment, with uncertainty factors; nematodes and wild mammals split by land/sea from Fig. 2A; facts from the "Data mentioned in MS" sheet (poultry, wild birds, pre-human mammals). Rounded to 6 significant figures. |
| `species.csv` | All 4,795 wild land mammal species: binomial, first English common name, order, biomass and the paper's lower/upper bounds in tonnes (3 significant figures), sorted largest first. |
| `since1850.csv` | 1850–2021, one row per year: wild land, wild marine (with bounds), domesticated mammals (livestock + pets), humans (with bounds), in Mt; human population in millions. Years between the published points are joined by straight lines, as the paper's own plotting notebook does (no smoothing is applied here). `obs` flags the series with a published value that year (l, m, d, h). |
| `tracks.csv` | Decadal population records 1840–2020 for American bison, African savanna elephant and white-tailed deer (input data of the 2025 paper). |
| `herds.json` | FAOSTAT live animals, 1961–2024, in thousand heads (3 significant figures) for the world and 194 areas with 2024 data: cattle, buffalo, sheep, goats, pigs, horses, camels, other (asses, mules, other camelids), chickens, ducks, turkeys, geese. Area 351 "China" is left out because it double-counts mainland China, Hong Kong, Macao and Taiwan, which are listed separately. ISO alpha-2 codes are added only to pre-select the reader's country. |
| `diet.csv` | Per area, latest year with all items: FAOSTAT food supply (kg/capita/yr) for bovine meat, mutton & goat meat, pigmeat, poultry meat, milk (excl. butter), eggs, pulses, cereals (excl. beer), plus population; latest land use (land area, agricultural land, cropland, permanent meadows & pastures, 1000 ha). |
| `landuse.csv` | World land use 1961–2024 (1000 ha). |

## Checks against the brief (all confirmed in the files)

- Poultry 0.0046082 Gt C vs wild birds 0.0016580 Gt C (`results.xlsx`, "Data mentioned in MS") → poultry = 73.5% of bird carbon; ratio 2.78.
- Pre-human wild land mammals 0.02193 Gt C vs 0.00289 today (7.59×; "Based on Fig.3 from Barnosky").
- Greenspoon 2023 `human_and_domesticated.csv`: cattle 416.0, human 393.7, dog 21.6, cat 2.2 Mt.
- `wild_land_mammal_biomass.csv`: 4,795 species, all with lower and upper bounds. One quirk: for *Sus scrofa* (wild boar) the published interval (0.39–0.82 Mt) does not contain the central estimate (1.95 Mt); the page shows both as published and says so.
- The OWID Poore & Nemecek file has **38** products (the blueprint said 43).
