# Data prep: "The Sea at Your Door" (Charts & Chapters, story 11)

This folder rebuilds the six data files in `chartsandchapters/sea/`. They total 1,367,559 bytes (about 1.37 MB). Nothing is fetched at runtime.

| File | Bytes | Contents |
|---|---|---|
| `gauges.csv` | 49,076 | `id` (PSMSL station no.), `name`, `country`, `lat`, `lon`, `vlm17`, `vlm50`, `vlm83` (vertical land motion's contribution by 2100, mm; positive means the land sinks) |
| `proj.csv` | 1,082,635 | `id`, `s` (1 = SSP1-2.6, 2 = SSP2-4.5, 5 = SSP5-8.5), `v` (`t` = total relative sea level, `n` = without vertical land motion), then `q17`, `q50` and `q83`. Each of the three is 14 space-separated whole-mm values for 2020, 2030 … 2150, relative to 1995–2014 |
| `global.csv` | 816 | `s`, `year`, `q17`, `q50`, `q83`: global mean sea level in mm, relative to 1995–2014 |
| `ms.csv` | 156,788 | `id` (0 = global mean), `s`, then `h250_q17` … `h1000_q83`: the 17th, 50th and 83rd percentile of the year each gauge first passes +250, +500 and +1000 mm. A value of 2300 means not reached by 2300 |
| `observed.csv` | 10,848 | `t` (decimal year, mid-quarter), `cw` (Church & White 2011), `uh` (UHSLC), `avg`: global mean sea level in mm as published by OWID (relative to 1993–2008) |
| `land.json` | 67,396 | Natural Earth 1:110m land as one GeoJSON MultiPolygon, coordinates rounded to 0.1° |

## Sources

All downloaded on 2026-12-09.

| Source | URL | Licence | Licence checked? | Used for |
|---|---|---|---|---|
| IPCC AR6 Sea Level Projections, version 20210809 (Garner, Kopp, Hermans et al.), doi:10.5281/zenodo.6382554 | `https://zenodo.org/api/records/6382554/files/ar6-regional-confidence.zip/content`, `…/ar6-regional_novlm-confidence.zip/content`, `…/ar6.zip/content`, `…/location_list.lst/content` | CC BY 4.0 | Yes: `metadata.license.id = cc-by-4.0` in the Zenodo record API (`https://zenodo.org/api/records/6382554`) | Regional projections, land motion, global mean, gauge names and coordinates |
| IPCC AR6 Sea Level Milestones, version 20210809 (Garner et al.), doi:10.5281/zenodo.7098142 | `https://zenodo.org/api/records/7098142/files/ar6-milestones.tgz/content` | CC BY 4.0 | Yes: `cc-by-4.0` in the Zenodo record API (`https://zenodo.org/api/records/7098142`) | Year each level is first passed (Chapter 4, KPI 3, cards) |
| Our World in Data, "Sea level rise" grapher (NOAA Climate.gov 2022: Church & White 2011 and UHSLC) | `https://ourworldindata.org/grapher/sea-level.csv?v=1&csvType=full&useColumnShortNames=true` (plus `.metadata.json` with the same query) | CC BY 4.0 (OWID); the NOAA material is US public domain | Yes, on the OWID page. The OWID metadata API (`api.ourworldindata.org`) returned 403 from this sandbox | Observed world record, 1880–2020 (Chapters 1 and 3, KPI 1) |
| Natural Earth 1:110m land and 1:10m admin-0 countries | `https://naturalearth.s3.amazonaws.com/110m_physical/ne_110m_land.zip`, `https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip` | Public domain | Not re-checked here; Natural Earth states it is public domain on naturalearthdata.com | Background map; country name for each gauge |

**Not used: PSMSL.** psmsl.org (each gauge's own measured record) could not be reached from the build sandbox. No official mirror of the data owner was found that could be verified, so Chapter 3 shows the world record next to the local projection instead. The page explains this swap.

## Checks against official figures

- **Global mean in 2100** (median, likely range, relative to 1995–2014) from `global.csv`:

  | Path | Here (m) | AR6 WG1 SPM B.5.3 / Table 9.9 (m) |
  |---|---|---|
  | SSP1-2.6 | 0.44 (0.32–0.62) | 0.44 (0.32–0.62) |
  | SSP2-4.5 | 0.56 (0.43–0.76) | 0.56 (0.44–0.76) |
  | SSP5-8.5 | 0.77 (0.62–1.02) | 0.77 (0.63–1.01) |

  All values match to within 1 cm, which is rounding.
- **Global mean in 2050, SSP2-4.5:** 0.20 (0.17–0.26) m here and in AR6 Table 9.9.
- **Caveat on these two checks:** www.ipcc.ch is blocked from the build sandbox (proxy 403), so the AR6 figures above were compared from the published report as known, not re-read from the live page.
- **Milestones against the quantile paths:** the median milestone year is close to the year the median path (interpolated between decades) crosses the same level. Across 6,754 gauge, path and level combinations that pass before 2150, the median difference is 0.25 years and 90% lie between −1.4 and +3.5 years.
- **OWID series:** 1880 Q2 is −183.3 mm and the 2020 quarters are 61.7–68.8 mm (1993–2008 baseline), as in the OWID download. From the 1880 mean to the 2020 mean the rise is +25 cm; the story's headline number is computed from this file, not typed in.

## Choices made in `build.py`

- **Gauges.** All 1,030 tide-gauge locations in the AR6 location list have PSMSL ids. Regional locations with ids ≥ 1,000,000 are grid points and are left out. 14 St Lawrence estuary gauges (Québec, Trois-Rivières and others) have masked projections in at least one file, so 1,016 gauges ship.
- **Quantiles.** The files hold the 0.167, 0.5 and 0.833 quantiles exactly; these are the IPCC's "likely" range and median. Medium confidence only.
- **Decades.** 2020–2150, as in the files. Beyond 2100 the AR6 medium-confidence p-box uses fewer workflows, so some ranges kink at 2100.
- **Land motion.** The vertical-land-motion component file (`verticallandmotion_ssp245_…`) is the same for every scenario. Its value at 2100 is used.
- **Milestones.** From p-box 1f, the only p-box the archive offers for regional milestones. These are the years AR6 uses in its milestone figures.
- **Observed record.** Values are kept as published (mm, 1993–2008 baseline). The page rebases them: to the 1880 mean in Chapter 1, and to the 1995–2014 mean in Chapter 3 so they line up with the projections.
- **Country.** Each gauge gets the Natural Earth country polygon it falls in, or the nearest one. A few long names are shortened (for example "United States of America" becomes "United States").
- **Names.** Location-list names (for example `HOEK_VAN_HOLLAND`) are title-cased; small words such as van, de and den stay lower case, and IJ is kept as one letter.
- **Search aliases.** English names for a few ports (Venice, Naples, Rotterdam to Hoek van Holland, Amsterdam to IJmuiden and so on) live in `page.html`, not in the data.
- **Rounding.** Everything is rounded to whole millimetres.

## Rebuild

Downloads are untrusted, so keep them in their own directory, keep these scripts elsewhere, and run Python with `-I`.

```bash
# 1. a Python with netCDF4, numpy, pyshp and shapely
python3 -m venv /path/to/venv-sea && /path/to/venv-sea/bin/pip install netCDF4 numpy pyshp shapely

# 2. fetch (about 680 MB). HTTP range reads take only the needed members
#    out of the multi-GB Zenodo zips (zipremote.py), then fetch the milestone
#    tarball and extract its six p-box 1f files, then OWID and Natural Earth
bash fetch.sh /path/to/raw/sea

# 3. build straight into the story folder
/path/to/venv-sea/bin/python -I build.py /path/to/raw/sea ../../chartsandchapters/sea

# 4. delete the raw folder
rm -rf /path/to/raw/sea
```

`zipremote.py` lists or extracts single members of a remote ZIP or ZIP64 archive using curl range requests (`list URL [FILTER]`, `get URL MEMBER OUTFILE`). Set `ZIPREMOTE_CACHE` to cache the central directory. It checks each member's CRC-32.

The build was checked to be reproducible: running it again on 2026-12-09 gave byte-identical output for all six files.
