# Story 9 · Risk, Counted in People: data prep

Downloaded on **2026-12-09**. Raw files live outside the repository (`/tmp/claude-0/s/835100779611/scratchpad/raw/risk/` on the build machine) and are never committed.

## Rebuild

```bash
bash fetch.sh /path/to/raw/risk                       # ec.europa.eu + opendata.cbs.nl only
python3 -I build.py /path/to/raw/risk ../../chartsandchapters/risk
```

`build.py` (with its helper `jsonstat.py`, a small JSON-stat 2.0 reader) writes four files into the story folder and prints checks: suppressed bands, missing cells (must be 0) and the travel micromorts. Re-running it on the 2026-12-09 downloads gives byte-identical files.

| File | Size | What it holds |
|---|---|---|
| `lt.csv` | 29.8 KB | `g,s,yrs,q`: life-table probability of dying within a year (qx × 1,000,000, integers) for ages 0–94 plus 95+, per country and sex |
| `causes.csv` | 63.9 KB | `g,s,b,pop,tot,circ,cancer,resp,brain,acc,suic,birth,tra,fal,asl,mat`: deaths per 5-year age band (21 bands) and mid-year population, latest year per country |
| `nltime.csv` | 135.9 KB | `y,s,b,pop,tot,circ,…`: the Netherlands, every year 1950–2024, same bands and groups |
| `curated.json` | 7.3 KB | country list and years; the cited headline, activity and screening figures, each with its source and URL |

Total shipped data: **237 KB**.

## Sources

### Eurostat (open data, CC BY 4.0)
Licence verified on Eurostat's own page: <https://ec.europa.eu/eurostat/web/main/help/copyright-notice> (re-use allowed, commercial or not, with attribution; CC BY 4.0). API base: `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`.

- **hlth_cd_aro**: causes of death by country of residence and occurrence. Residents (`resid=TOT_RESID`), sexes F and M, 21 age bands, 2021, 2022 and 2023, ICD-10 codes `TOTAL I C00-D48 J F G_H K A_B U071 U072 U_COV19_OTH ACC X60-X84_Y870 P Q V_Y85 W00-W19 X85-Y09_Y871 O` (the exact query is in `fetch.sh`). Dataset updated 12 Nov 2026. <https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_aro/default/table>
- **demo_mlifetable**: life tables, `PROBDEATH` (qx) since 2019; `DEATHRATE` at `Y_GE95` since 2022 (gives q95 = 1 − e^(−m95)). Updated 26 Nov 2026. <https://ec.europa.eu/eurostat/databrowser/view/demo_mlifetable/default/table>
- **demo_pjan**: population on 1 January by single year of age, since 2019. Population for year Y = mean of 1 Jan Y and 1 Jan Y+1, summed over each band. <https://ec.europa.eu/eurostat/databrowser/view/demo_pjan/default/table>
- **demo_gind**: live births (`LBIRTH`) 2023–2024, EU-27 and NL. Used once: EU-27 maternal deaths 2023 (201, ICD-10 O) ÷ live births 2023 (3,669,659) = 54.8 micromorts per birth. <https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table>

Countries: the 27 EU members, Iceland, Norway and Switzerland, plus the EU-27 aggregate (`EU27_2020`). The Netherlands comes from CBS for deaths and from Eurostat for its life table.

### CBS StatLine (open data, CC BY 4.0)
API base: `https://opendata.cbs.nl/ODataApi/odata/`. Licence: CBS publishes its open data under CC BY 4.0 (<https://www.cbs.nl/nl-nl/over-ons/website/copyright>). **Verified only through a search extract**: www.cbs.nl is blocked from the build machine, and the OData `TableInfos` record carries no licence field.

- **7052_95**: Overledenen; belangrijke doodsoorzaken (korte lijst), leeftijd, geslacht. `TypedDataSet`, 1950–2024 (2025 is provisional and left out). Columns used: `TotaalOnderliggendeDoodsoorzaken_1`, `TotaalZiektenVanHartEnVaatstelsel_43`, `TotaalNieuwvormingen_8`, `TotaalZiektenVanDeAdemhalingsorganen_50`, `TotaalPsychischeStoornissen_35` + `TotaalZiektenZenuwstelselEnZintuigen_39`, `TotaalOngevallen_81`, `k_172Zelfdoding_89`, `k_14AandoeningenVDPerinatalePeriode_71` + `TotaalAangeborenAfwijkingen_72`, `TotaalVervoersongevallen_82`, `k_1712AccidenteleVal_85`, `k_173MoordEnDoodslag_90`, `k_13ZwangerschapBevallingEnKraambed_70`, `GemiddeldeBevolking_96`. <https://opendata.cbs.nl/statline/#/CBS/nl/dataset/7052_95/table>
- **71936ned**: Verkeersdoden; wijze van deelname, all ages, both sexes. Pedestrians `A048748`, cyclists `A048749`, car occupants `A048753`, summed over 2022–2025. <https://opendata.cbs.nl/statline/#/CBS/nl/dataset/71936ned/table>
- **84687NED**: Mobiliteit; per persoon, vervoerwijzen, the Netherlands (`substringof('NL01',RegioS)`), population aged 6+ (`A048710`), totals (`MW00000`). Kilometres walked `A018985`, cycled `A018984`, by car as driver `A048583` + passenger `A048584`, summed over 2022–2025 (2024–2025 provisional). <https://opendata.cbs.nl/statline/#/CBS/nl/dataset/84687NED/table>

Result: walking 0.0087, cycling 0.0147 and car travel 0.0016 micromorts per km (shown as 5 km walk 0.044, 20 km cycle 0.295, 100 km by car 0.16).

### Cited figures (quote-only, not datasets)
Each sits in `curated.json` with its source and is quoted on the page. All were checked through search extracts, because the publishers' sites cannot be opened from the build machine.

- Cancer Research UK (26 Oct 2015), "Processed meat and cancer: what you need to know": about 56 vs 66 in 1,000 lifetime bowel cancer, "around a 17 per cent higher risk". <https://news.cancerresearchuk.org/2015/10/26/processed-meat-and-cancer-what-you-need-to-know/>
- IARC press release No. 240 (26 Oct 2015): each 50 g of processed meat a day, +18% colorectal cancer risk. Relative only, no baseline. Kept apart from the CRUK figure on the page. <https://www.iarc.who.int/wp-content/uploads/2018/07/pr240_E.pdf>
- RIVM, Landelijke monitor bevolkingsonderzoek borstkanker 2023 (published 7 Nov 2024): breast cancer found in **0.75%** of women screened. <https://www.rivm.nl/documenten/landelijke-monitor-bevolkingsonderzoek-borstkanker-2023>
- RIVM programme pages: breast screening for women aged 50–75 every 2 years, bowel screening for people aged 55–75 every 2 years. <https://www.rivm.nl/bevolkingsonderzoek-borstkanker>, <https://www.rivm.nl/bevolkingsonderzoek-darmkanker>
- Gigerenzer et al. (2007), Psychological Science in the Public Interest 8(2):53–96: the 1% / 90% / 9% question put to 160 gynaecologists. <https://pubmed.ncbi.nlm.nih.gov/26161749/>
- Kim JH et al. (2012), NEJM 366:130–140: 42 cardiac-arrest deaths among 10.9 million US race entrants, 0.39 per 100,000. <https://pubmed.ncbi.nlm.nih.gov/22236223/>
- United States Parachute Association: 10 deaths in about 3.65 million jumps in 2023, 0.27 per 100,000. <https://uspa.org/Find/FAQs/Safety>

**Not used, left for the lead to verify.** Search extracts of the same RIVM 2023 monitor give referral rates of 2.40% overall, 5.88% in first rounds and 2.04% in later rounds. They could not be confirmed on the source, so they are not on the page. The Sieve's defaults are the cited classic question, and its sliders are labelled as a what-if.

## Processing notes

- **Cause groups** (8, matching the categorical palette): circulatory (I), cancers (C00–D48), respiratory (J), dementia and nervous system (F + G_H; CBS: mental disorders + nervous system), accidents (ACC; CBS Ongevallen), suicide (X60–X84, Y87.0), birth and congenital (P + Q), other = total − the seven. Extra columns for the micromort ladder: transport accidents (V01–Y85), falls (W00–W19), assault (X85–Y09, Y87.1), maternal (O).
- **Small countries** (Cyprus, Iceland, Luxembourg, Malta): deaths are pooled over 2021–2023 and averaged per year, and life tables are averaged over 2022–2024, because single years hold zeros.
- **Confidential bands**: when Eurostat omits a band's TOTAL in any year used (78 band-sex cells in CY, EE, IS, LU, LV, MT and SI), every death column for that band is left blank. The page then borrows the EU-27 cause mix for that band and says so.
- **Left out**: Liechtenstein (life table full of zeros) and the United Kingdom (no recent Eurostat data). WHO Global Health Estimates were not used (non-commercial licence).
- No data.rivm.nl or CBS dataset holds Dutch screening-programme results (data.rivm.nl's catalogue search for bevolkingsonderzoek/borstkanker/darmkanker/screening returns nothing relevant). Hence the Sieve is a what-if explorer.
