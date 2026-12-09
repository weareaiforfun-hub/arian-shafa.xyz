#!/usr/bin/env python3
"""Build the data files for Charts & Chapters story 18, "The Birthday Calendar".

Usage (run with -I, from anywhere):
  python3 -I prep.py RAW_DIR OUT_DIR

RAW_DIR must hold (see README.md for the exact URLs):
  demo_fmonth.json                              Eurostat live births by month (JSON-stat 2.0)
  births_US_births_1994-2003_CDC_NCHS.csv       FiveThirtyEight / CDC NCHS daily US births
  births_US_births_2000-2014_SSA.csv            FiveThirtyEight / SSA daily US births
  ne/ne_10m_populated_places_simple.zip         Natural Earth populated places (capital latitudes)

OUT_DIR receives eu_months.csv, countries.csv, us_days.csv, us_13.csv and meta.json.
Prints every headline figure the page states, so they can be checked against the page.
"""
import calendar
import csv
import datetime as dt
import io
import json
import math
import os
import statistics as st
import struct
import sys
import zipfile
from collections import Counter, defaultdict

RAW, OUT = sys.argv[1], sys.argv[2]
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

# ---------------------------------------------------------------- Eurostat
d = json.load(open(os.path.join(RAW, 'demo_fmonth.json'), encoding='utf-8'))
ids, size = d['id'], d['size']
cats = {k: sorted(d['dimension'][k]['category']['index'], key=lambda x: d['dimension'][k]['category']['index'][x]) for k in ids}
labels = d['dimension']['geo']['category']['label']
V, S = d['value'], d.get('status', {})
pos = {k: {c: i for i, c in enumerate(cats[k])} for k in ids}
assert ids == ['freq', 'unit', 'month', 'geo', 'time'], ids


def cell(m, g, t):
    k = str((pos['month'][m] * size[3] + pos['geo'][g]) * size[4] + pos['time'][str(t)])
    return V.get(k), S.get(k)


# Germany: DE_TOT (including the former GDR before 1991). France: metropolitan France (FX) until 1993,
# France including the overseas departments (FR) from 1994, when FR starts. Small states with
# fewer than 1,000 births a year (Andorra, Liechtenstein, Monaco, San Marino) are left out: their
# monthly counts are too small for a seasonal pattern. Aggregates other than the EU-27 are left out.
SKIP = {'EU28', 'EU27_2007', 'EA21', 'EA20', 'EEA31', 'EEA30_2007', 'EFTA', 'DE', 'FX', 'FR', 'DE_TOT', 'AD', 'LI', 'MC', 'SM'}
NAME = {'DE': 'Germany', 'FR': 'France', 'EU27_2020': 'European Union (27 countries)', 'XK': 'Kosovo*'}


def series(g):
    """Yield (year, [12 counts], flag) for every complete, non-forecast year."""
    if g == 'DE':
        srcs = [('DE_TOT', range(1960, 2026))]
    elif g == 'FR':
        srcs = [('FX', range(1960, 1994)), ('FR', range(1994, 2026))]
    else:
        srcs = [(g, range(1960, 2026))]
    for src, yrs in srcs:
        for y in yrs:
            vals, flags = [], set()
            for m in range(1, 13):
                v, f = cell('M%02d' % m, src, y)
                vals.append(v)
                if f:
                    flags.add(f)
            if any(v is None for v in vals) or sum(vals) == 0:
                continue
            if any('f' in f.replace('|', '') for f in flags):  # forecasts are not data: drop the year
                continue
            yield y, vals, ('p' if any('p' in f for f in flags) else ''), src


# capital latitudes (Natural Earth 10m populated places, public domain)
z = zipfile.ZipFile(os.path.join(RAW, 'ne', 'ne_10m_populated_places_simple.zip'))
b = z.read('ne_10m_populated_places_simple.dbf')
n, hl, rl = struct.unpack('<xxxxIHH', b[:12])
fields, p = [], 32
while b[p] != 0x0D:
    fields.append((b[p:p + 11].split(b'\0')[0].decode(), b[p + 16]))
    p += 32
places = []
for i in range(n):
    r, q, rec = b[hl + i * rl:hl + (i + 1) * rl], 1, {}
    for name, ln in fields:
        rec[name] = r[q:q + ln].decode('utf-8', 'replace').strip()
        q += ln
    places.append(rec)
ISO3 = {'BE': 'BEL', 'BG': 'BGR', 'CZ': 'CZE', 'DK': 'DNK', 'DE': 'DEU', 'EE': 'EST', 'IE': 'IRL', 'EL': 'GRC', 'ES': 'ESP', 'FR': 'FRA', 'HR': 'HRV',
        'IT': 'ITA', 'CY': 'CYP', 'LV': 'LVA', 'LT': 'LTU', 'LU': 'LUX', 'HU': 'HUN', 'MT': 'MLT', 'NL': 'NLD', 'AT': 'AUT', 'PL': 'POL', 'PT': 'PRT',
        'RO': 'ROU', 'SI': 'SVN', 'SK': 'SVK', 'FI': 'FIN', 'SE': 'SWE', 'IS': 'ISL', 'NO': 'NOR', 'CH': 'CHE', 'UK': 'GBR', 'BA': 'BIH', 'ME': 'MNE',
        'MD': 'MDA', 'MK': 'MKD', 'GE': 'GEO', 'AL': 'ALB', 'RS': 'SRB', 'TR': 'TUR', 'UA': 'UKR', 'XK': 'KOS', 'AM': 'ARM', 'AZ': 'AZE', 'BY': 'BLR', 'RU': 'RUS'}
CAP = {}
for g, iso in ISO3.items():
    c = [r for r in places if r['adm0_a3'] == iso and r['featurecla'] == 'Admin-0 capital']
    assert len(c) == 1, (g, [x['name'] for x in c])
    CAP[g] = ({'København': 'Copenhagen'}.get(c[0]['name'], c[0]['name']), round(float(c[0]['latitude']), 2))

geos = [g for g in cats['geo'] if g not in SKIP] + ['DE', 'FR']
rows, countries = [], []
unk_share = []
for g in geos:
    ser = list(series(g))
    if len(ser) < 8:
        print('skip (fewer than 8 complete years):', g, len(ser))
        continue
    for y, vals, fl, src in ser:
        rows.append([g, y] + vals + [fl])
        u, _ = cell('UNK', src, y)
        if u:
            unk_share.append((u / (sum(vals) + u), g, y, u))
    yrs = [s[0] for s in ser]
    last10 = [sum(s[1]) for s in ser[-10:]]
    nm = NAME.get(g, labels.get(g, g))
    cap, lat = CAP.get(g, ('', ''))
    note = {'DE': 'Germany including the former GDR (East Germany) before 1991.',
            'FR': 'Metropolitan France until 1993; including the overseas departments from 1994.',
            'EU27_2020': 'The 27 countries of the EU since 2020, added up by Eurostat. Not a country, so it has no latitude.',
            'UK': 'Eurostat stopped receiving UK figures after 2018/2019.',
            'XK': 'This designation is without prejudice to positions on status, and is in line with UNSCR 1244/1999 and the ICJ Opinion on the Kosovo declaration of independence.'}.get(g, '')
    countries.append({'g': g, 'name': nm, 'cap': cap, 'lat': lat, 'y0': min(yrs), 'y1': max(yrs), 'n': len(yrs),
                      'avg': round(st.mean(last10)), 'note': note})

rows.sort(key=lambda r: (r[0], r[1]))
countries.sort(key=lambda c: (c['g'] == 'EU27_2020', c['name']))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'eu_months.csv'), 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['g', 'y'] + ['m%d' % m for m in range(1, 13)] + ['f'])
    w.writerows(rows)
with open(os.path.join(OUT, 'countries.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['g', 'name', 'cap', 'lat', 'y0', 'y1', 'n', 'avg', 'note'], lineterminator='\n')
    w.writeheader()
    w.writerows(countries)
print('countries', len(countries), 'country-years', len(rows))
unk_share.sort(reverse=True)
print('largest unknown-month shares:', [(round(s * 100, 2), g, y, u) for s, g, y, u in unk_share[:6]])

# ---------- Eurostat checks of the figures the page states
idx = {}
for r in rows:
    g, y, vals = r[0], r[1], r[2:14]
    days = [calendar.monthrange(y, m)[1] for m in range(1, 13)]
    mean = sum(vals) / sum(days)
    idx[(g, y)] = [v / dd / mean * 100 for v, dd in zip(vals, days)]
    idx[(g, y, 'raw')] = vals


def pk(v):
    return v.index(max(v))


print('\nNetherlands busiest month, raw counts vs births per day:')
for y in (1965, 2024):
    v, raw = idx[('NL', y)], idx[('NL', y, 'raw')]
    o = sorted(range(12), key=lambda i: -v[i])
    print('  %d raw: %s   per day: %s (%s)' % (y, MON[pk(raw)], MON[o[0]], ', '.join('%s %.1f' % (MON[i], v[i]) for i in o[:3])))
for a, b2 in ((1960, 1969), (2015, 2024)):
    av = [st.mean(idx[('NL', y)][i] for y in range(a, b2 + 1)) for i in range(12)]
    print('  NL %d-%d average per-day index: busiest %s %.1f' % (a, b2, MON[pk(av)], max(av)))

LONG = [c['g'] for c in countries if c['y0'] == 1960 and c['y1'] >= 2023 and c['avg'] >= 10000]
print('\nLong-run set (data from 1960, >=10,000 births a year):', LONG)
for a, b2 in ((1960, 1969), (1970, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2015, 2024), (2020, 2025)):
    cy = [(g, y) for g in LONG for y in range(a, b2 + 1) if (g, y) in idx]
    spring = sum(1 for k in cy if pk(idx[k]) in (2, 3, 4))
    late = sum(1 for k in cy if pk(idx[k]) in (6, 7, 8))
    print('  %d-%d: %d country-years, busiest month in Mar-May %.0f%%, Jul-Sep %.0f%%' % (a, b2, len(cy), spring / len(cy) * 100, late / len(cy) * 100))

# ---------------------------------------------------------------- US daily births
def load(fn):
    out = {}
    for r in csv.DictReader(open(os.path.join(RAW, fn))):
        k = (int(r['year']), int(r['month']), int(r['date_of_month']))
        assert dt.date(*k).isoweekday() == int(r['day_of_week'])
        out[k] = int(r['births'])
    return out


cdc = load('births_US_births_1994-2003_CDC_NCHS.csv')
ssa = load('births_US_births_2000-2014_SSA.csv')
print('\nUS overlap 2000-2003 (SSA / CDC yearly totals):')
overlap = []
for y in range(2000, 2004):
    a = sum(v for k, v in cdc.items() if k[0] == y)
    s2 = sum(v for k, v in ssa.items() if k[0] == y)
    overlap.append({'y': y, 'cdc': a, 'ssa': s2})
    print('  %d CDC %d SSA %d ratio %.4f' % (y, a, s2, s2 / a))
# one source per year: CDC/NCHS (birth certificates) for 1994-2003, SSA for 2004-2014
D = {k: v for k, v in cdc.items() if k[0] <= 2003}
D.update({k: v for k, v in ssa.items() if k[0] >= 2004})
for y in range(1994, 2015):
    assert sum(1 for k in D if k[0] == y) == (366 if calendar.isleap(y) else 365), y
wd = defaultdict(list)
for k, v in D.items():
    wd[(k[0], dt.date(*k).isoweekday())].append(v)
wdm = {k: st.mean(v) for k, v in wd.items()}
per = defaultdict(list)
births = defaultdict(list)
for k, v in D.items():
    per[(k[1], k[2])].append(v / wdm[(k[0], dt.date(*k).isoweekday())])
    births[(k[1], k[2])].append(v)
days = []
for (m, dd), v in per.items():
    se = st.stdev(v) / math.sqrt(len(v))
    days.append({'m': m, 'd': dd, 'i': round(st.mean(v) * 1000, 1), 'se': round(se * 1000, 1), 'b': round(st.mean(births[(m, dd)])), 'n': len(v)})
days.sort(key=lambda r: (r['m'], r['d']))
with open(os.path.join(OUT, 'us_days.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['m', 'd', 'i', 'se', 'b', 'n'], lineterminator='\n')
    w.writeheader()
    w.writerows(days)
rk = sorted(days, key=lambda r: -r['i'])
print('\nUS busiest dates:', [(MON[r['m'] - 1], r['d'], r['i']) for r in rk[:5]])
print('US quietest dates:', [(MON[r['m'] - 1], r['d'], r['i']) for r in rk[-5:]])

# 13ths with the same weekday one week before (6th) and after (20th)
t13 = []
for (y, m, dd), v in sorted(D.items()):
    if dd == 13:
        t13.append({'y': y, 'm': m, 'w': dt.date(y, m, 13).isoweekday(), 'b6': D[(y, m, 6)], 'b13': v, 'b20': D[(y, m, 20)]})
with open(os.path.join(OUT, 'us_13.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['y', 'm', 'w', 'b6', 'b13', 'b20'], lineterminator='\n')
    w.writeheader()
    w.writerows(t13)
rat = lambda r: r['b13'] / ((r['b6'] + r['b20']) / 2)
fri = [rat(r) for r in t13 if r['w'] == 5]
oth = [rat(r) for r in t13 if r['w'] != 5]
print('\nFriday 13ths: %d, births %.1f%% vs the Fridays a week either side; other 13ths %.1f%%' % (len(fri), (st.mean(fri) - 1) * 100, (st.mean(oth) - 1) * 100))

# weekday pattern (share of the year's average day), for the explain drawer
ym = defaultdict(list)
for k, v in D.items():
    ym[k[0]].append(v)
ymm = {y: st.mean(v) for y, v in ym.items()}
dow = []
for w_ in range(1, 8):
    dow.append(round(st.mean(v / ymm[k[0]] for k, v in D.items() if dt.date(*k).isoweekday() == w_) * 100, 1))
print('weekday index Mon..Sun:', dow)

meta = {
    'us_years': [1994, 2014],
    'us_sources': {'cdc': [1994, 2003], 'ssa': [2004, 2014]},
    'us_overlap': overlap,
    'us_dow': dow,
    'eurostat_updated': d.get('updated'),
    'built': dt.date.today().isoformat(),
    'gestation_days': 266,
}
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), separators=(',', ':'))
for fn in ('eu_months.csv', 'countries.csv', 'us_days.csv', 'us_13.csv', 'meta.json'):
    print('%-15s %7d bytes' % (fn, os.path.getsize(os.path.join(OUT, fn))))
