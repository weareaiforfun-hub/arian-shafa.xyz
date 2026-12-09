# Data prep: The Fleet Beyond the Horizon (Charts & Chapters, story 12)

These scripts turn Global Fishing Watch's apparent-fishing data and Natural Earth coastlines into the small
files the story loads from `chartsandchapters/fleet/`. Nothing is fetched at runtime.

## Sources

### 1. Global Fishing Watch, Global AIS-based Apparent Fishing Effort Dataset, version 3.0.0

- Record: https://zenodo.org/records/14982712 (DOI 10.5281/zenodo.14982712), published 2025-03-11.
- **Licence: CC BY-NC 4.0, non-commercial use only.** We checked this against the record's own metadata
  (Zenodo API `metadata.license.id = cc-by-nc-4.0`, https://zenodo.org/api/records/14982712) and against
  the dataset README (`README-fleet-v3.txt`: "Non-Commercial Use Only ... in accordance with the CC BY-NC 4.0
  license"). This is the one Charts & Chapters story allowed to use non-open data. The licence is flagged in
  the story's footer, its About cards, its CSV download and here. **The derived files in
  `chartsandchapters/fleet/` carry the same non-commercial licence.**
- Downloaded 2026-12-09. Files used, all from `https://zenodo.org/api/records/14982712/files/<name>/content`:
  - `fleet-monthly-csvs-10-v3-2012.zip` … `fleet-monthly-csvs-10-v3-2024.zip` (13 files, 19–139 MB each):
    monthly apparent fishing hours on a 0.1° grid, by flag and gear type. Columns are date, year, month,
    cell_ll_lat, cell_ll_lon, flag, geartype, hours, fishing_hours and mmsi_present. They have **no EEZ or
    high-seas field**.
  - `mmsi-daily-csvs-10-v3-2024.zip` (746 MB): daily fishing hours per vessel on a 0.1° grid, 2024. Used only
    to sum three large-trawler groups. No vessel identifier leaves `trawlers.py`.
  - `fishing-vessels-v3.csv` (115 MB): flag, gear class, length and yearly fishing hours for each vessel.
    Used for the vessel counts and the trawler groups.
  - `README-fleet-v3.txt`, `README-fishing-vessels-v3.txt`, `README-known-issues-v3.txt` (documentation,
    not shipped).

### 2. Natural Earth (public domain)

- https://www.naturalearthdata.com/. **Licence: public domain.** We verified this on the source on
  2026-12-09, in `LICENSE.md` of Natural Earth's own repository
  (https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/LICENSE.md: "Everything here is
  public domain"). naturalearthdata.com itself did not respond from the build machine, and the READMEs
  inside the zips do not state a licence. Downloaded 2026-12-09 from the Natural Earth S3 bucket:
  - https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip (version 5.1.1).
    Gives the coastline vertices and country codes for the approximate 200-nm zones.
  - https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip (version 5.1.1). Gives the 0.1°
    land mask for the ocean-area share.
  - https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_land.zip (version 4.1.0). Gives the land
    drawn on the story's maps (simplified and shipped as `land.json`).
  - We also downloaded `ne_50m_admin_0_countries.zip` and `ne_110m_land.zip` but did not use them.

### Not used

- **Marine Regions EEZ polygons** (marineregions.org): blocked from the build machine. We replaced them with
  the approximation described below.
- **Sea Around Us**: not used, because its licence could not be verified as open.

## Swap: approximate 200-nautical-mile zones

The GFW files carry no EEZ field, and the official EEZ polygons could not be downloaded, so `zones.py` builds
a geometric stand-in. Every 0.1° cell whose centre lies within 370.4 km (200 nautical miles) of a Natural
Earth 1:10m coastline vertex goes to the country or territory with the **nearest** coastline vertex. The
nearest vertex is found with a KD-tree on 3D unit vectors. Nearest-coast assignment roughly follows the
median lines that most maritime boundaries use. The rules are:

- Antarctica is excluded.
- Cells not assigned count as "beyond 200 nm", a proxy for the high seas.
- Far-off parts of some countries are zones of their own: French overseas departments, Caribbean
  Netherlands, Svalbard, Jan Mayen, Hawaii, Alaska, the Azores, Madeira, the Canaries and Galápagos.
- A few tiny Natural Earth units are folded into their neighbours, such as Åland into Finland and the UK
  bases into Cyprus.

The story's About cards, notes, drawer and "How this was made" all say that the zones are approximate. They
also explain what this misses: negotiated boundaries, joint fishing zones in the Yellow Sea and East China
Sea, unclaimed Mediterranean waters, and disputed areas.

## Rebuild

You need Python 3.13 with numpy 2.5, pandas 3.0, scipy 1.18, pyshp 3.1, shapely 2.2 and Pillow 13. Run
everything with `-I`. `RAW` is any scratch folder (keep it outside the repository) and `WORK` is a folder
for intermediate files.

```sh
RAW=/path/to/raw; WORK=$RAW/work
# 1. download (see URLs above) into $RAW/monthly, $RAW/mmsi, $RAW/ne (unzipped shapefile folders), $RAW/fishing-vessels-v3.csv
# 2. approximate zones (writes zonegrid.npy, landmask.npy, zones.csv to $WORK)
python3 -I zones.py $RAW/ne $WORK
# 3. one year at a time; delete each zip after it is aggregated to keep disk use low
for y in $(seq 2012 2024); do
  python3 -I aggregate.py $RAW/monthly/fleet-monthly-csvs-10-v3-$y.zip $WORK && rm $RAW/monthly/fleet-monthly-csvs-10-v3-$y.zip
done
# 4. large-trawler fleet groups (2024 monthly maps + 2012-2024 yearly totals)
python3 -I trawlers.py $RAW/fishing-vessels-v3.csv $RAW/mmsi/mmsi-daily-csvs-10-v3-2024.zip $WORK
# 5. shipped files
python3 -I build.py $WORK $RAW/ne $RAW/fishing-vessels-v3.csv ../../chartsandchapters/fleet
```

`aggregate.py` streams each monthly CSV out of its zip and never unpacks to disk. The work folder ends up at
about 35 MB.

## What `build.py` writes (in `chartsandchapters/fleet/`)

| File | Contents |
|---|---|
| `meta.json` | World totals per year, high-seas hours (total and by gear), ocean-area shares, number of flags, names |
| `flags.csv` | Per flag and year: total hours, hours in own / other countries' / beyond-200-nm waters, vessels, hours by gear group. Flags whose best year is under 2,000 h are summed into `OTH`. `XCN` = GFW's `UNKNOWN-CHN`, `UNK` = other invalid flags |
| `zones.csv` | Per approximate zone: code, owner, sovereign main unit, disputed flag, sea area (thousand km²), total hours per year (row `-1` = beyond 200 nm) |
| `pairs.csv` | Zone × flag hours per year (top 10 flags per zone and top 10 zones per flag) |
| `map.json` | 1° grid of hours per year and gear group, packed: varint-coded cell indices, one character per log-scaled value (step 7.5/90 decades, rounding error within about 10%), plus a run-length-coded 1° zone raster |
| `flagmap.json` | 2024 1° hours for every named flag kept in `flags.csv` (same packing) |
| `trawl.json` | Three trawler groups (EU flags 80 m+, Dutch 80 m+, any flag 100 m+): vessel count, flags, median length, 12 monthly 1° maps of group totals, zones fished, yearly hours |
| `land.json` | Natural Earth 1:50m land, simplified (0.08°), rounded to 0.1°, small islands under 0.03 sq° dropped |

All data files together come to about 1.35 MB.

## Privacy

No vessel name, MMSI or other identifier is written to any shipped file. The smallest group shown is the
Dutch trawlers of 80 m or more, with six vessels, and only its group total is shown.
