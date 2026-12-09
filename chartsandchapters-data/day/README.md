# Story 16 · 24 Hours in Europe: data prep

`build.py` turns Eurostat's Harmonised European Time Use Survey (HETUS) tables into the small
CSV/JSON files the story loads from `chartsandchapters/day/`. Everything is real published data;
nothing is modelled or imputed. Downloaded 9 December 2026.

## Licence

Eurostat data and metadata: **Creative Commons Attribution 4.0 International (CC BY 4.0)**.
**Verified** on 9 Dec 2026 at <https://ec.europa.eu/eurostat/help/copyright-notice>. The page says
the site's content "is licensed under the Creative Commons Attribution 4.0 International licence"
and that re-use of statistical data and metadata "is authorised provided the source is
acknowledged". The tables below hold no third-party material.

Attribution used on the page: "Source: Eurostat, HETUS (tables tus_20… / tus_00…), CC BY 4.0".

## Sources

Every table was downloaded whole, with no filters, from

    https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<code>?format=JSON&lang=EN

(JSON-stat 2.0). "Updated" is the table's own `updated` field.

| Code | Eurostat title | Updated | Used for | Output |
|---|---|---|---|---|
| tus_20startime | Participation rate in the main activity (wide groups) by sex and time of the day | 2026-07-29 | Chapter 1 day-clock, Chapter 4 TV curve (2020) | clock.csv |
| tus_20age | Time spent in the main activity by sex and age group (time spent, participation rate, participation time) | 2026-07-29 | Chapters 5 and 6, KPIs, TV minutes for 2020 | act.csv, waves.csv |
| tus_20week | Time spent in the main activity by sex and day of the week | 2026-07-29 | Chapter 6 weekday/weekend view | week.csv |
| tus_20wwhom | Time spent alone or with others by sex, age group and person category | 2026-08-11 | Chapter 2 | alone.csv |
| tus_20npaywork | Time spent in unpaid work by sex and age group | 2026-07-29 | Chapter 3 "Unpaid work" | agg.csv (tab=unp) |
| tus_20npaydomw | Time spent providing unpaid domestic work by sex and age group | 2026-07-29 | Chapter 3 "Housework" | agg.csv (tab=dom) |
| tus_20npaycarew | Time spent providing unpaid care work by sex and age group | 2026-07-29 | Chapter 3 "Care for others" (5 broad age groups only) | agg.csv (tab=care) |
| tus_20work | Time spent in paid and unpaid work by sex and age group | 2026-07-29 | Chapter 3 "Paid + unpaid" | agg.csv (tab=pu) |
| tus_20screen | Time spent watching TV or other media, playing computer games and any similar screen activities by sex and age group | 2026-07-29 | Chapter 4 screen time by age, 2020 screen total | agg.csv (tab=scr), waves.csv |
| tus_00startime | Participation rate in the main activity (wide groups) by sex and time of the day (2000 and 2010) | 2024-01-03 | Chapter 4 TV curve for 2000/2010 (group AC82) | clock.csv |
| tus_00age | Time spent, participation time and participation rate in the main activity by sex and age group (2000 and 2010) | 2024-03-22 | Chapter 4 then-and-now TV minutes (AC82) | waves.csv |
| tus_00screen | Time spent watching TV or other media, playing computer games and any similar screen activities (as main or secondary activity) (2000 and 2010) | 2024-01-03 | Chapter 4 then-and-now screen total | waves.csv |

Downloaded to check, not shipped:

| Code | Why it is not used |
|---|---|
| tus_20age2 (secondary activity) | Used only to check that the main-activity figures do not include secondary activities. |
| tus_00alone | Not comparable with tus_20wwhom: it gives Hungary 17 h 32 min alone in 2010, which cannot be waking time. Named in the "Comparing the waves" note. |
| tus_00npaywork, tus_00work | Use the older activity list and count main **or** secondary activity, so they do not line up with the 2020 tables. |

Metadata and documentation, cited on the page:

- Reference metadata, HETUS 2020 wave: <https://ec.europa.eu/eurostat/cache/metadata/en/tus_20_esms.htm>. It gives the fieldwork periods (section 3.8), the "about 18 countries" taking part, the two-diary-day design (seven diary days in NL), the reliability thresholds and the flags.
- Country footnotes: <https://ec.europa.eu/eurostat/cache/metadata/Annexes/tus_20_esms_an_Footnote.xlsx>. Source of the Estonia note: in EE, "Person alone" includes time at work and school.
- Reference metadata, 2000/2010 waves: <https://ec.europa.eu/eurostat/cache/metadata/en/tus_00_esms.htm>
- HETUS 2018 Guidelines (ACL 2018 activity list, ten-minute diary): <https://ec.europa.eu/eurostat/web/products-manuals-and-guidelines/-/ks-gq-20-011>
- Dataset list: <https://ec.europa.eu/eurostat/api/dissemination/catalogue/toc/txt?lang=en>

## Output files (in `chartsandchapters/day/`)

| File | Content |
|---|---|
| clock.csv | `wave,geo,sex,act,v`: 144 space-separated participation rates (%) per row. Slot 0 is 04:00–04:09. 2020: 8 groups (sleep, eat, work, commute, home, tv, free, unsp) for 11 countries × 3 sexes. 2000/2010: TV only (AC82), for countries also in the 2020 table. |
| act.csv | `geo,sex,age,u,<47 ACL 2018 codes>`, where u = t (time spent, minutes, averaged over everyone), p (participation rate %) or q (participation time, minutes among those who did it). |
| week.csv | The same for D1-5 (Mon–Fri) and D6-7 (Sat–Sun), all ages. |
| alone.csv | Minutes a day alone and with each kind of person (`ALN, PTN, CH, PAR, HH_OTH, KNW_OTH`). |
| agg.csv | `tab,geo,sex,age,t,p` for unp / dom / care / pu / scr. |
| waves.csv | `ind,wave,geo,sex,age,t`: screen total (scr) and TV minutes (tvm) for 2000, 2010 and 2020, only where the tables match. |
| meta.json | Activity and country labels, fieldwork periods and table update dates. |

Cell conventions: a trailing `u` marks Eurostat's low-reliability flag; an empty cell means the
value is suppressed or not published. Times are whole minutes; rates have one decimal. Age groups
that a country did not survey (10–14 in Croatia and Serbia) are left out.

Total shipped data: about 423 KB (clock.csv 184 KB, act.csv 152 KB, week.csv 36 KB,
agg.csv 32 KB, alone.csv 11 KB, waves.csv 5 KB, meta.json 3 KB).

## Rebuild

```sh
RAW=/path/to/raw/day            # any empty folder
mkdir -p "$RAW"
for t in tus_20startime tus_20age tus_20week tus_20wwhom tus_20npaywork tus_20npaydomw \
         tus_20npaycarew tus_20work tus_20screen tus_00startime tus_00age tus_00screen; do
  curl -sS -L -o "$RAW/$t.json" \
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/$t?format=JSON&lang=EN"
done
python3 -I build.py "$RAW" ../../chartsandchapters/day
```

Run it from this folder (`chartsandchapters-data/day/`). It needs only the Python 3 standard
library. Eurostat revises these tables, so a later download can change numbers; the
`updated` dates in `meta.json` record which release was used. A rebuild from the 9 Dec 2026
download was checked to reproduce the shipped files byte for byte. The raw downloads (5.5 MB of JSON,
17 MB with the metadata pages and guidelines PDF) were deleted afterwards.

## Comparability notes kept on the page

- The 2020 wave uses ACL 2018 and new age groups. It is compared with 2000/2010 only for:
  - the TV curve by time of day (AC82 vs AC821, same table design);
  - TV minutes for the age groups both waves share (45–64 and 65–74 for 2000; 45–64 and 65+ for 2010);
  - the screen-time total, which is shown as broadly comparable only. The older table says it counts main or secondary activity; the 2020 table does not say.
- Countries ran their fieldwork in different years (2019–2025), some of it during COVID-19.
- Estonia's "alone" figure includes time at work and school (Eurostat footnote), so it is
  hatched and not ranked.
