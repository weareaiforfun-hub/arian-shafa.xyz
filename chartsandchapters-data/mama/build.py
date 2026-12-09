#!/usr/bin/env python3
"""Build the data files for Charts & Chapters story 13, "Hotel Mama".

Reads the seven Eurostat JSON-stat tables downloaded by fetch.sh and writes compact
"wide" CSVs (one row per series, one column per year) into the story folder.

Each cell holds the value followed by any Eurostat flag letters, e.g. "23.4", "26.6b",
"62.7u". Flags: b break in series, e estimated, p provisional, u low reliability,
d definition differs, n not significant. Empty cell = no data.

Usage:  python3 -I build.py RAW_DIR OUT_DIR
"""
import csv
import json
import os
import sys
from datetime import date

RAW = sys.argv[1] if len(sys.argv) > 1 else './raw'
OUT = sys.argv[2] if len(sys.argv) > 2 else '../../chartsandchapters/mama'

# Countries shipped. Eurostat allows commercial and non-commercial reuse of data for EU, EFTA and
# official candidate countries; data for other countries (here the UK and Kosovo) is non-commercial
# only, so it is left out to keep every shipped file under CC BY 4.0 terms.
EU = ['BE', 'BG', 'CZ', 'DK', 'DE', 'EE', 'IE', 'EL', 'ES', 'FR', 'HR', 'IT', 'CY', 'LV', 'LT', 'LU',
      'HU', 'MT', 'NL', 'AT', 'PL', 'PT', 'RO', 'SI', 'SK', 'FI', 'SE']
EFTA = ['IS', 'NO', 'CH']
CAND = ['AL', 'BA', 'ME', 'MK', 'RS', 'TR']
GEOS = ['EU27_2020'] + EU + EFTA + CAND
OUTCODE = {'EU27_2020': 'EU'}

NAMES = {  # name, short name for charts, extra search words (English, native, old names)
    'EU': ('EU-27', 'EU-27', 'european union eu27'),
    'BE': ('Belgium', 'Belgium', 'belgie belgique belgien'), 'BG': ('Bulgaria', 'Bulgaria', 'balgariya'),
    'CZ': ('Czechia', 'Czechia', 'czech republic cesko'), 'DK': ('Denmark', 'Denmark', 'danmark'),
    'DE': ('Germany', 'Germany', 'deutschland'), 'EE': ('Estonia', 'Estonia', 'eesti'),
    'IE': ('Ireland', 'Ireland', 'eire'), 'EL': ('Greece', 'Greece', 'hellas ellada gr'),
    'ES': ('Spain', 'Spain', 'espana españa'), 'FR': ('France', 'France', ''),
    'HR': ('Croatia', 'Croatia', 'hrvatska'), 'IT': ('Italy', 'Italy', 'italia'),
    'CY': ('Cyprus', 'Cyprus', 'kypros kibris'), 'LV': ('Latvia', 'Latvia', 'latvija'),
    'LT': ('Lithuania', 'Lithuania', 'lietuva'), 'LU': ('Luxembourg', 'Luxembourg', 'letzebuerg luxemburg'),
    'HU': ('Hungary', 'Hungary', 'magyarorszag'), 'MT': ('Malta', 'Malta', ''),
    'NL': ('Netherlands', 'Netherlands', 'nederland holland the netherlands'), 'AT': ('Austria', 'Austria', 'osterreich österreich'),
    'PL': ('Poland', 'Poland', 'polska'), 'PT': ('Portugal', 'Portugal', ''), 'RO': ('Romania', 'Romania', 'romania'),
    'SI': ('Slovenia', 'Slovenia', 'slovenija'), 'SK': ('Slovakia', 'Slovakia', 'slovensko'),
    'FI': ('Finland', 'Finland', 'suomi'), 'SE': ('Sweden', 'Sweden', 'sverige'),
    'IS': ('Iceland', 'Iceland', 'island'), 'NO': ('Norway', 'Norway', 'norge noreg'), 'CH': ('Switzerland', 'Switzerland', 'schweiz suisse svizzera'),
    'AL': ('Albania', 'Albania', 'shqiperia'), 'BA': ('Bosnia and Herzegovina', 'Bosnia & Herz.', 'bosnia bih'),
    'ME': ('Montenegro', 'Montenegro', 'crna gora'), 'MK': ('North Macedonia', 'N. Macedonia', 'macedonia'),
    'RS': ('Serbia', 'Serbia', 'srbija'), 'TR': ('Türkiye', 'Türkiye', 'turkey turkiye'),
}
GROUP = {g: 'EU' for g in EU}
GROUP.update({g: 'EFTA' for g in EFTA})
GROUP.update({g: 'Candidate' for g in CAND})
GROUP['EU'] = 'Aggregate'


def load(code):
    d = json.load(open(os.path.join(RAW, code + '.json'), encoding='utf-8'))
    ids, size = d['id'], d['size']
    cats = []
    for k in ids:
        idx = d['dimension'][k]['category']['index']
        cats.append(sorted(idx, key=lambda x: idx[x]))
    strides = [1] * len(size)
    for i in range(len(size) - 2, -1, -1):
        strides[i] = strides[i + 1] * size[i + 1]
    vals, st = d['value'], d.get('status', {})
    out = {}
    for n in set(vals) | set(st):
        m = int(n)
        key = {}
        for i, k in enumerate(ids):
            key[k] = cats[i][m // strides[i]]
            m %= strides[i]
        v = vals.get(n)
        if v is None:
            continue  # flag-only cells (e.g. "m" missing, "|N" not for publication) carry no number
        f = st.get(n, '').replace('|', '')
        out[tuple(sorted(key.items()))] = (v, f)
    return d, out


def get(table, **kw):
    return table.get(tuple(sorted(kw.items())))


def cell(x, nd=1):
    if x is None:
        return ''
    v, f = x
    s = ('%.' + str(nd) + 'f') % v
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return s + f


def years_of(table):
    return sorted({int(dict(k)['time']) for k in table})


def write(name, header, rows):
    path = os.path.join(OUT, name)
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), 'rows', os.path.getsize(path), 'bytes')


def trim(rows, first_data_col):
    """Drop series with no data at all."""
    return [r for r in rows if any(c != '' for c in r[first_data_col:])]


os.makedirs(OUT, exist_ok=True)
meta = {'downloaded': date.today().isoformat(), 'tables': {}}

# 1. Leaving age (EU-LFS): yth_demo_030
d, t = load('yth_demo_030')
meta['tables']['yth_demo_030'] = {'label': d['label'], 'updated': d['updated']}
yrs = years_of(t)
rows = []
for g in GEOS:
    for s in 'TFM':
        rows.append([OUTCODE.get(g, g), s] + [cell(get(t, freq='A', unit='AVG', sex=s, geo=g, time=str(y))) for y in yrs])
write('leave.csv', ['g', 's'] + [str(y) for y in yrs], trim(rows, 2))

# 2. Share of young adults living with their parents (EU-SILC): ilc_lvps08
d, t = load('ilc_lvps08')
meta['tables']['ilc_lvps08'] = {'label': d['label'], 'updated': d['updated']}
yrs = years_of(t)
AGES = {'1824': 'Y18-24', '2534': 'Y25-34', '1834': 'Y18-34'}
rows = []
for g in GEOS:
    for s in 'TFM':
        for a, code in AGES.items():
            rows.append([OUTCODE.get(g, g), s, a] + [cell(get(t, freq='A', unit='PC', sex=s, age=code, geo=g, time=str(y))) for y in yrs])
write('home.csv', ['g', 's', 'a'] + [str(y) for y in yrs], trim(rows, 3))

# 3. Young adults living with their parents, by self-defined economic status (EU-SILC): ilc_lvps09.
# NB: this table is a breakdown (the statuses of those living at home add up to 100%), not a rate.
d, t = load('ilc_lvps09')
meta['tables']['ilc_lvps09'] = {'label': d['label'], 'updated': d['updated']}
yrs = years_of(t)
ST = {'ft': 'EMP_FT', 'pt': 'EMP_PT', 'ed': 'EDUC', 'un': 'UNE', 'ot': 'INAC_OTH'}
rows = []
for g in GEOS:
    for a, code in AGES.items():
        for k, w in ST.items():
            rows.append([OUTCODE.get(g, g), a, k] + [cell(get(t, freq='A', unit='PC', wstatus=w, age=code, geo=g, time=str(y))) for y in yrs])
write('status.csv', ['g', 'a', 'k'] + [str(y) for y in yrs], trim(rows, 3))

# 4. Housing: overburden (ilc_lvho07a), overcrowding (ilc_lvho05a), median housing-cost burden (ilc_lvho08a)
d7, t7 = load('ilc_lvho07a')
d5, t5 = load('ilc_lvho05a')
d8, t8 = load('ilc_lvho08a')
for code, dd in (('ilc_lvho07a', d7), ('ilc_lvho05a', d5), ('ilc_lvho08a', d8)):
    meta['tables'][code] = {'label': dd['label'], 'updated': dd['updated']}
yrs = sorted(set(years_of(t7)) | set(years_of(t5)) | set(years_of(t8)))
MEAS = [  # key, table, age code
    ('ob1824', t7, 'Y18-24'), ('ob2529', t7, 'Y25-29'), ('ob1629', t7, 'Y16-29'), ('obT', t7, 'TOTAL'),
    ('oc2024', t5, 'Y20-24'), ('oc2529', t5, 'Y25-29'), ('oc1629', t5, 'Y16-29'), ('ocT', t5, 'TOTAL'),
    ('mb1864', t8, 'Y18-64'),
]
rows = []
for g in GEOS:
    for s in 'TFM':
        for k, tab, age in MEAS:
            rows.append([OUTCODE.get(g, g), s, k] + [cell(get(tab, freq='A', unit='PC', rskpovth='TOTAL', age=age, sex=s, geo=g, time=str(y))) for y in yrs])
write('housing.csv', ['g', 's', 'k'] + [str(y) for y in yrs], trim(rows, 3))

# 5. House price index, all dwellings, annual average, 2015 = 100 (nominal): prc_hpi_a
d, t = load('prc_hpi_a')
meta['tables']['prc_hpi_a'] = {'label': d['label'], 'updated': d['updated']}
yrs = years_of(t)
rows = []
for g in GEOS:
    rows.append([OUTCODE.get(g, g)] + [cell(get(t, freq='A', purchase='TOTAL', unit='I15_A_AVG', geo=g, time=str(y))) for y in yrs])
write('prices.csv', ['g'] + [str(y) for y in yrs], trim(rows, 1))

# 6. Country list
rows = [[OUTCODE.get(g, g), NAMES[OUTCODE.get(g, g)][0], NAMES[OUTCODE.get(g, g)][1], GROUP[OUTCODE.get(g, g)], NAMES[OUTCODE.get(g, g)][2]] for g in GEOS]
write('countries.csv', ['g', 'name', 'short', 'group', 'alias'], rows)

with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as fh:
    json.dump(meta, fh, ensure_ascii=False, indent=1)
print('meta.json written')
