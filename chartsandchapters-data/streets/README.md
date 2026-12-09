# Story 14 data: The Streets Named After Men

Scripts that rebuild every data file in `chartsandchapters/streets/` from the EqualStreetNames city repositories.
Downloaded 9 December 2026. Nothing on the page is fetched at run time: the page reads only the files written here.

## Sources

| What | Where | Licence | Status |
|---|---|---|---|
| List of cities and their data repositories | `https://raw.githubusercontent.com/EqualStreetNames/equalstreetnames/master/README.md` (city table), process notes in `.../master/docs/README.md` | Repository code: MIT (LICENSE file, "Copyright (c) 2020 Open Knowledge Belgium") | Verified. 71 cities are listed; Bratislava and Málaga have no `data/metadata.json` yet, so 69 have data |
| Per-city counts | `https://raw.githubusercontent.com/EqualStreetNames/<repo>/master/data/metadata.json`, `gender.csv`, `other.csv` | Derived from OpenStreetMap (ODbL 1.0) and Wikidata (CC0). Brussels repo: CC BY-SA 4.0 (LICENSE file). No other city repo has a LICENSE file | Verified: `gender.csv` + `other.csv` counts match `metadata.json` for every city (asserted in `04_build.py`) |
| People (name, gender, birth/death, English description) and street geometry | `https://raw.githubusercontent.com/EqualStreetNames/<repo>/master/data/ways.geojson` and `relations.geojson` (the `details` property holds the project's Wikidata extract) | OSM geometry and names: ODbL 1.0, © OpenStreetMap contributors. Wikidata facts: CC0 | Verified by reading the files; descriptions are Wikidata's English descriptions as the project copied them |
| City boundary | `https://raw.githubusercontent.com/EqualStreetNames/<repo>/master/data/boundary.geojson` | ODbL 1.0, © OpenStreetMap contributors | Decoration on the map only |

Wikidata (`query.wikidata.org`, `www.wikidata.org`) and Geofabrik were not reachable from the build machine and are not needed:
the project's own geojson already carries the Wikidata details it used.

**Licence of the shipped files.** `cities.csv`, `born.csv`, `roles.csv`, `top.csv` and `c/*.json` are derived databases of
OpenStreetMap data and are shared under the **Open Database License 1.0**. Attribution: **"© OpenStreetMap contributors, EqualStreetNames"**.
The Brussels rows are also covered by CC BY-SA 4.0 (EqualStreetNames Brussels). Wikidata facts are CC0.

## Rebuild

```sh
RAW=/path/to/raw/streets            # scratch folder, about 100 MB at the end (the big geojson files are deleted as they are read)
curl -s -o $RAW/README_master.md https://raw.githubusercontent.com/EqualStreetNames/equalstreetnames/master/README.md
python3 -I 01_list_cities.py $RAW/README_master.md $RAW/cities.json      # 71 cities
bash 02_fetch_small.sh $RAW                                              # metadata.json, gender.csv, other.csv, LICENSE, boundary
python3 -I 03_extract.py $RAW                                            # streams ways/relations geojson -> $RAW/inter/<repo>.json
python3 -I 04_build.py $RAW ../../chartsandchapters/streets              # writes the shipped files
```

Needs Python 3 with `shapely` (2.x).

## Counting rules

* **One count per street name per city**, exactly as EqualStreetNames counts (`gender.csv` has one row per unique name;
  all segments with that name count once).
* **Person-named street**: a name whose `name:etymology:wikidata` link points to a Wikidata item that is a human,
  a mononymous person or a human biblical figure (the project's definition). Codes F, FX, M, MX, NB, X, `+`, `?`.
* **Women** = F (cis) + FX (trans women). **Men** = M (cis) + MX (trans men), as Wikidata's P21 records them.
* **Kept apart and left out of women's share**: NB (non-binary), X (intersex), `+` (several people) and `?` ("unclear":
  in practice a name whose segments are linked to items that disagree, for example a person and a place).
* **Women's share** = women ÷ (women + men).
* **Well checked** (our rule): at least 20% of all the city's names are linked (gender.csv rows ÷ (gender.csv rows + other.csv rows))
  **and** women + men ≥ 100. 39 of 69 cities pass. Leiden fails (298 of 1,960 names linked, 15%); its `other.csv` contains
  plainly person-named streets of both sexes (Hugo de Grootstraat, Jacob Catslaan, Lise Meitnerweg, Anna Blamanpad), so its 33.6% is not comparable.
* **Role**: keyword match on the honouree's English Wikidata description (`roles.py`); the keyword that appears first wins.
  Eight roles plus "other or no description" (about a fifth of streets). A rough guide, not Wikidata occupations (P106 was not available).
* **Birth period**: the honouree's birth year from the project's Wikidata extract. Era and role use the street's first listed
  honouree of the street's gender.
* **Distance from the middle** (`dw`, `dm` in cities.csv): the middle is the median longitude and median latitude of the midpoints
  (mean of vertices) of all streets named after one woman or one man; distances are straight lines (equirectangular, km),
  and `dw`/`dm` are the medians for women's and men's streets. Blank when a city has fewer than 100 such streets with geometry
  or fewer than 10 women's streets.

## Files written

| File | Columns / content |
|---|---|
| `cities.csv` | `i,id,city,cc,country,upd,names,linked,f,fx,m,mx,nb,x,multi,unk,notp,dw,dm,site` — `names` = all street names, `linked` = gender.csv rows, `notp` = linked to something that is not a person, `upd` = metadata.json update date |
| `born.csv` | `i,dec,w,m` — streets for one woman / one man by honouree's birth decade |
| `roles.csv` | `i,role,era,w,m` — streets by role and birth period (era 0 <1500, 1 1500–1699, 2 1700s, 3 1800–49, 4 1850–99, 5 1900–49, 6 1950+, 9 unknown) |
| `top.csv` | `q,label,g,b,x,desc,role,ncity,nstreet,cities` — the 40 women and 40 men honoured in the most cities |
| `c/<id>.json` | One file per city, loaded on demand: people, person-named streets and simplified geometry in a compact encoding documented in `04_build.py` and decoded in `page.html` |

Street lines are merged per name, simplified with a 0.00015° tolerance (about 17 m) and rounded to a 1/5000° grid;
boundaries use 0.0006°. Free-text descriptions are kept only in `top.csv`, to stay inside the data budget.
