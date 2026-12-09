#!/usr/bin/env python3
"""Build the processed data files for story 7 (pension) from the raw downloads.

Usage: python3 -I build.py RAW_DIR OUT_DIR
  RAW_DIR  folder filled by fetch.py
  OUT_DIR  chartsandchapters/pension
Also copies the hand-entered eu_pension_2013.csv (next to this script) into OUT_DIR.
"""
import csv
import glob
import gzip
import json
import os
import re
import shutil
import sys

RAW, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)


def jload(name):
    with open(os.path.join(RAW, name), encoding='utf-8') as f:
        return json.load(f)['value']


def rows_of(t):
    out = []
    for f in sorted(glob.glob(os.path.join(RAW, t + '_data_*.json')), key=lambda p: int(re.findall(r'_(\d+)\.json$', p)[0])):
        with open(f, encoding='utf-8') as fh:
            out += json.load(fh)['value']
    return out


def fmt(v):
    return '' if v is None else ('%.1f' % v).rstrip('0').rstrip('.') if abs(v - round(v, 1)) < 1e-9 else '%.2f' % v


SEX = {'3000': 'M', '4000': 'F', 'T001038': 'T'}
MEAS = [('le', 'Levensverwachting_1'), ('gh', 'LVInAlsGoedErvarenGezondheid_2'), ('np', 'LVZonderLichamelijkeBeperkingen_3'),
        ('mh', 'LVZonderPsychischeKlachtenMHI5_4'), ('ga', 'LVZonderGALIBeperkingen_5')]
MARG = {'MW00000': '', 'MOG0095': '_lo', 'MBG0095': '_hi'}


def ages(t):
    return {x['Key'].strip(): int(x['Title'].split()[0]) for x in jload(t + '_LeeftijdOp31December.json')}


def periods(t):
    return {x['Key'].strip(): int(x['Title'][:4]) for x in jload(t + '_Perioden.json')}


# ---------- 1. NL groups: education (84842NED) + income and wealth fifths (85445NED) ----------
cols = ['lens', 'g', 'sex', 'age', 'per'] + [m + s for m, _ in MEAS for s in ('', '_lo', '_hi')]
acc = {}
EDU = {'2018700': 1, '2018740': 2, '2018790': 3}
for t, dim, mapping in (('84842NED', 'Onderwijsniveau', lambda k: ('edu', EDU[k])),
                        ('85445NED', 'InkomenEnWelvaart', None)):
    A, P = ages(t), periods(t)
    if mapping is None:
        groups = {}
        for x in jload(t + '_InkomenEnWelvaart.json'):
            k, title = x['Key'].strip(), x['Title']
            lens = 'inc' if title.startswith('Gestandaardiseerd inkomen') else 'wlt'
            groups[k] = (lens, int(re.findall(r'(\d)e 20%-groep', title)[0]))
        mapping = lambda k, groups=groups: groups[k]
    for r in rows_of(t):
        sx = SEX[r['Geslacht'].strip()]
        if sx == 'T':
            continue
        lens, g = mapping(r[dim].strip())
        key = (lens, g, sx, A[r['LeeftijdOp31December'].strip()], P[r['Perioden'].strip()])
        d = acc.setdefault(key, {})
        suf = MARG[r['Marges'].strip()]
        for m, src in MEAS:
            d[m + suf] = r[src]
order = {'edu': 0, 'inc': 1, 'wlt': 2}
with open(os.path.join(OUT, 'nl.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(cols)
    for key in sorted(acc, key=lambda k: (order[k[0]], k[1], k[2], k[3], k[4])):
        d = acc[key]
        w.writerow(list(key) + [fmt(d.get(c)) for c in cols[5:]])
print('nl.csv', len(acc), 'rows')

# headline checks (blueprint figures)
chk = acc[('edu', 1, 'F', 65, 2021)], acc[('edu', 3, 'F', 65, 2021)]
print('check women 65 2021/2024 low:', chk[0]['le'], chk[0]['gh'], ' high:', chk[1]['le'], chk[1]['gh'])

# ---------- 2. National life expectancy at 65/67/70 (37360ned) and healthy LE at 65 (71950ned) ----------
nat = {}
A37 = {x['Key'].strip(): x['Title'] for x in jload('37360ned_LeeftijdOp31December.json')}
for r in rows_of('37360ned'):
    p = r['Perioden']
    if not p.endswith('JJ00'):
        continue
    y = int(p[:4])
    if y < 2000:
        continue
    age = int(A37[r['LeeftijdOp31December'].strip()].split()[0])
    nat.setdefault((y, SEX[r['Geslacht'].strip()]), {})['e%d' % age] = r['Levensverwachting_4']
for r in rows_of('71950ned'):
    p = r['Perioden']
    if r['Marges'].strip() != 'MW00000' or not p.endswith('JJ00'):
        continue
    y = int(p[:4])
    if (y, SEX[r['Geslacht'].strip()]) in nat:
        nat[(y, SEX[r['Geslacht'].strip()])]['gh65'] = r['LVInAlsGoedErvarenGezondheid_2']
with open(os.path.join(OUT, 'nl_nat.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['year', 'sex', 'e65', 'e67', 'e70', 'gh65'])
    for (y, s) in sorted(nat):
        d = nat[(y, s)]
        w.writerow([y, s] + ['' if d.get(c) is None else '%.2f' % d[c] if c != 'gh65' else fmt(d[c]) for c in ('e65', 'e67', 'e70', 'gh65')])
# How good is straight-line interpolation between the published ages 65 and 70? (CBS publishes 67 for the whole population)
errs = [abs(d['e67'] - (0.6 * d['e65'] + 0.4 * d['e70'])) for d in nat.values() if all(d.get(k) is not None for k in ('e65', 'e67', 'e70'))]
print('interpolation test e67 vs 0.6*e65+0.4*e70: n=%d, max abs error %.3f years, mean %.3f' % (len(errs), max(errs), sum(errs) / len(errs)))

# ---------- 3. AOW (state pension) age schedule, from the 'Leeftijd' definition in 85694NED ----------
desc = ''
for x in jload('85694NED_Leeftijd.json'):
    if 'AOW leeftijd is tot en met' in (x.get('Description') or ''):
        desc = x['Description']
        break
assert desc, 'AOW schedule not found'
sched = {}
for line in desc.splitlines():
    m = re.match(r'\s*(\d{4})(?:-(\d{4}))?:\s*(\d+) jaar(?: en (\d+) maand(?:en)?)?', line)
    if m:
        y0, y1 = int(m.group(1)), int(m.group(2) or m.group(1))
        yrs, mos = int(m.group(3)), int(m.group(4) or 0)
        for y in range(y0, y1 + 1):
            sched[y] = (yrs, mos)
first = min(sched)
for y in range(2000, first):        # 'Tot 2013 was dit 65 jaar' (same definition text)
    sched[y] = (65, 0)
with open(os.path.join(OUT, 'aow.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['year', 'aow', 'years', 'months'])
    for y in sorted(sched):
        yrs, mos = sched[y]
        w.writerow([y, '%.4f' % (yrs + mos / 12), yrs, mos])
print('aow.csv', min(sched), '-', max(sched), sched[2024], sched[2031])


# ---------- 4. Eurostat: life expectancy by education (demo_mlexpecedu) ----------
def tsv(name):
    with gzip.open(os.path.join(RAW, name + '.tsv.gz'), 'rt', encoding='utf-8') as f:
        lines = f.read().splitlines()
    head = lines[0].split('\t')
    keys = head[0].split('\\')[0].split(',')
    years = [h.strip() for h in head[1:]]
    out = []
    for ln in lines[1:]:
        parts = ln.split('\t')
        k = dict(zip(keys, parts[0].split(',')))
        vals = {}
        for y, v in zip(years, parts[1:]):
            v = v.strip()
            num = v.split(' ')[0]
            flag = v[len(num):].strip()
            vals[y] = None if num in (':', '') else (num, flag)
        out.append((k, vals))
    return years, out


ISC = {'ED0-2': 'lo', 'ED3_4': 'mid', 'ED5-8': 'hi', 'TOTAL': 'tot'}
years, edu = tsv('demo_mlexpecedu')
with open(os.path.join(OUT, 'eu_edu.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['geo', 'sex', 'ed', 'age'] + years)
    n = 0
    for k, vals in sorted(edu, key=lambda kv: (kv[0]['geo'], kv[0]['sex'], kv[0]['isced11'], kv[0]['age'])):
        if k['unit'] != 'YR' or k['sex'] not in ('M', 'F') or k['age'] not in ('Y30', 'Y65'):
            continue
        w.writerow([k['geo'], k['sex'], ISC[k['isced11']], int(k['age'][1:])] +
                   ['' if vals[y] is None else vals[y][0] + ('b' if 'b' in vals[y][1] else '') for y in years])
        n += 1
print('eu_edu.csv', n, 'rows; countries:', ' '.join(sorted({k['geo'] for k, _ in edu})))

# ---------- 5. Eurostat: healthy life years and life expectancy at 65 (hlth_hlye) ----------
years2, hly = tsv('hlth_hlye')
with open(os.path.join(OUT, 'eu_hly.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['geo', 'sex', 'm'] + years2)
    n = 0
    for k, vals in sorted(hly, key=lambda kv: (kv[0]['geo'], kv[0]['sex'], kv[0]['hlth_hle'])):
        if k['unit'] != 'YR' or k['sex'] not in ('M', 'F') or k['hlth_hle'] not in ('HLY_Y65', 'LE_Y65') or k['geo'] in ('EU28', 'UK'):
            continue
        w.writerow([k['geo'], k['sex'], 'hly' if k['hlth_hle'] == 'HLY_Y65' else 'le'] +
                   ['' if vals[y] is None else vals[y][0] + ('b' if 'b' in vals[y][1] else '') for y in years2])
        n += 1
print('eu_hly.csv', n, 'rows')

# ---------- 6. Hand-entered statutory retirement ages in 2013 (2015 Ageing Report, Table II.1.4) ----------
# The page uses only the statutory ages, so the early-retirement columns stay in the data-prep file.
with open(os.path.join(HERE, 'eu_pension_2013.csv'), encoding='utf-8') as f_in, \
        open(os.path.join(OUT, 'eu_pension.csv'), 'w', newline='', encoding='utf-8') as f_out:
    w = csv.writer(f_out, lineterminator='\n')
    w.writerow(['geo', 'men', 'women', 'note', 'source'])
    for r in csv.DictReader(f_in):
        w.writerow([r['geo'], r['men'], r['women'], r['note'], r['source']])
print('eu_pension.csv written (statutory ages 2013, hand-entered with source per row)')
for fn in sorted(os.listdir(OUT)):
    if fn.endswith('.csv'):
        print('  %-16s %7d bytes' % (fn, os.path.getsize(os.path.join(OUT, fn))))
