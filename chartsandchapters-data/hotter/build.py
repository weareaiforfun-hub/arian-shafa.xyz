"""Builds the shipped data files for "Hotter Than the Year You Were Born" (Charts & Chapters story 15).

Usage:  python3 -I build.py RAW_DIR OUT_DIR
  RAW_DIR  folder filled by fetch.sh
  OUT_DIR  chartsandchapters/hotter

Writes annual.csv, monthly.csv, debilt.csv, map.json and meta.json. Nothing is estimated or filled in:
every value is a rounded copy of a source value, or a count/max taken straight from the KNMI daily file.
"""
import csv
import json
import os
import sys
from collections import defaultdict

RAW, OUT = sys.argv[1], sys.argv[2]
SMALL_KM2 = 2000  # land area under this many km2 = fewer than about three ERA5 grid cells (0.25 deg ~ 770 km2 at the equator)


def owid(name):
    rows = list(csv.DictReader(open(os.path.join(RAW, 'owid', name), encoding='utf-8')))
    return rows


# ---------------------------------------------------------------- annual (ERA5 via OWID)
ann = owid('annual-temperature-anomalies.csv')
codes, vals = {}, defaultdict(dict)
for r in ann:
    codes[r['entity']] = r['code']
    vals[r['entity']][int(r['year'])] = float(r['temperature_anomaly'])
years = sorted({y for e in vals for y in vals[e]})
Y0, Y1 = years[0], years[-1]
assert all(len(vals[e]) == len(years) for e in vals), 'gaps in the annual series'

# land area (World Bank WDI, from FAO) only to flag tiny countries
wb = json.load(open(os.path.join(RAW, 'wb', 'land_area.json')))[1]
area = {r['countryiso3code']: r['value'] for r in wb if r['value'] is not None and r['countryiso3code']}


def f2(v):
    t = '%.2f' % v
    return '0.00' if t == '-0.00' else t


def kind(e):
    if e == 'World':
        return 'w'
    if 'NIAID' in e:
        return 'o' if any(w in e for w in ('Ocean ', 'Ocean(', ' Sea', ' Seas')) else 'r'
    return 'c'


def short(e):
    # OWID region names carry a "(NIAID)" tag (one is missing its closing bracket); keep the plain name
    return e.replace(' (NIAID)', '').replace(' (NIAID', '').strip()


ents = sorted(vals, key=lambda e: (kind(e) != 'w', kind(e), short(e)))
country_names = {e for e in vals if kind(e) == 'c'}
small_list = []
with open(os.path.join(OUT, 'annual.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['code', 'name', 'kind', 'small'] + [str(y) for y in years])
    for e in ents:
        k = kind(e)
        code = codes[e] or ('R_' + short(e).upper().replace(' ', '_')[:18])
        if code == 'OWID_KOS':
            code = 'XKX'
        a = area.get(code)
        # 1 = land area under SMALL_KM2; 2 = no World Bank land-area figure (all remote island territories here)
        sm = 0 if k != 'c' else (2 if a is None else 1 if a < SMALL_KM2 else 0)
        if sm:
            small_list.append(short(e) + ('' if sm == 1 else ' (no area)'))
        nm = short(e)
        if k == 'r' and nm in country_names:
            nm += ' (continent)'  # NIAID "Australia" region would otherwise share the country's name
        w.writerow([code, nm, k, sm] + [f2(vals[e][y]) for y in years])
no_area = [e for e in ents if kind(e) == 'c' and ('XKX' if codes[e] == 'OWID_KOS' else codes[e]) not in area]

# ---------------------------------------------------------------- monthly (ERA5 via OWID), countries + World only
mon = owid('monthly-temperature-anomalies.csv')
mv = defaultdict(lambda: defaultdict(dict))
for r in mon:
    e = r['entity']
    if kind(e) in ('r', 'o'):
        continue
    y, m = int(r['month'][:4]), int(r['month'][5:7])
    mv[e][y][m] = float(r['temperature_anomaly'])
last_month = max(r['month'] for r in mon)
with open(os.path.join(OUT, 'monthly.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['code', 'year'] + ['m%d' % m for m in range(1, 13)])
    for e in ents:
        if e not in mv:
            continue
        code = 'XKX' if codes[e] == 'OWID_KOS' else codes[e]
        for y in sorted(mv[e]):
            # tenths of a degree as whole numbers (e.g. -12 = -1.2 C); empty = month not yet published
            w.writerow([code, y] + [str(round(mv[e][y][m] * 10)) if m in mv[e][y] else '' for m in range(1, 13)])

# ---------------------------------------------------------------- De Bilt daily maximum temperature (KNMI, raw station record)
tx = {}
header = []
for line in open(os.path.join(RAW, 'knmi', 'debilt_daily.txt'), encoding='latin-1'):
    if line.startswith('#'):
        header.append(line.rstrip())
        continue
    p = [x.strip() for x in line.split(',')]
    if len(p) < 3 or p[2] == '':
        continue
    tx[p[1]] = int(p[2]) / 10
by_year = defaultdict(list)
for d, v in tx.items():
    by_year[int(d[:4])].append((d, v))
TH = list(range(20, 37))
last_day = max(tx)
with open(os.path.join(OUT, 'debilt.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['year', 'days'] + ['c%d' % t for t in TH] + ['txmax', 'txmax_date', 'jja_tx'])
    for y in sorted(by_year):
        v = by_year[y]
        mx = max(v, key=lambda x: (x[1], -int(x[0])))  # hottest day; earliest date on ties
        jja = [t for d, t in v if d[4:6] in ('06', '07', '08')]
        w.writerow([y, len(v)] + [sum(1 for _, t in v if t >= th) for th in TH] + ['%.1f' % mx[1], mx[0], '%.1f' % (sum(jja) / len(jja))])

# ---------------------------------------------------------------- map (Natural Earth 1:110m, public domain)
ne = json.load(open(os.path.join(RAW, 'ne', 'ne_110m_admin_0_countries.geojson'), encoding='utf-8'))
have = {('XKX' if c == 'OWID_KOS' else c) for c in codes.values() if c}
feats, unmatched = [], []


def q(pt):
    return [round(pt[0], 1), round(pt[1], 1)]


def ring(r):
    out = []
    for p in r:
        p = q(p)
        if not out or out[-1] != p:
            out.append(p)
    return out if len(out) >= 4 else None


for ft in ne['features']:
    pr = ft['properties']
    if pr.get('ADM0_A3') == 'ATA':
        continue  # Antarctica is not a country in the temperature data; dropped to save space
    c = pr.get('ISO_A3_EH')
    if not c or c == '-99':
        c = pr.get('ADM0_A3')
    if c == 'KOS':
        c = 'XKX'
    g = ft['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings = []
    for poly in polys:
        rr = [ring(r) for r in poly]
        rr = [r for r in rr if r]
        if rr:
            rings.append(rr)
    if c not in have:
        unmatched.append((pr.get('NAME'), c))
    feats.append({'c': c if c in have else '', 'n': pr.get('NAME'), 'p': rings})
json.dump({'note': 'Natural Earth 1:110m admin-0 countries (public domain), coordinates rounded to 0.1 degree; Antarctica dropped. c = ISO3 code used in annual.csv ("" = no temperature series).', 'f': feats},
          open(os.path.join(OUT, 'map.json'), 'w', encoding='utf-8'), separators=(',', ':'))

# ---------------------------------------------------------------- meta
meta = {
    'era5_first_year': Y0, 'era5_last_year': Y1, 'era5_last_month': last_month,
    'baseline': '1991-2020', 'owid_last_updated': json.load(open(os.path.join(RAW, 'owid', 'annual-temperature-anomalies.metadata.json')))['columns']['temperature_anomaly']['lastUpdated'],
    'knmi_first_day': min(tx), 'knmi_last_day': last_day, 'knmi_station': 'De Bilt (260)',
    'small_km2': SMALL_KM2, 'downloaded': '2026-12-09',
}
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8'), indent=1)

print('annual: %d entities, %d-%d' % (len(ents), Y0, Y1))
print('monthly: %d entities, last month %s' % (len(mv), last_month))
print('De Bilt: %s to %s, %d days' % (min(tx), last_day, len(tx)))
print('small countries (<%d km2): %d: %s' % (SMALL_KM2, len(small_list), ', '.join(small_list)))
print('countries with no World Bank land area:', ', '.join(no_area))
print('map: %d shapes; without a temperature series: %s' % (len(feats), unmatched))
