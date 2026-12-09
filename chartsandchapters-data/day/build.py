#!/usr/bin/env python3
"""Build the data files for Charts & Chapters story 16, "24 Hours in Europe".

Reads Eurostat HETUS JSON-stat downloads (see README.md for the exact URLs) from RAW
and writes compact CSV/JSON files into OUT (the story folder).

    python3 -I build.py <raw_dir> <out_dir>

Nothing is estimated or filled in: every number is copied from a Eurostat table,
converted from "h:mm" to minutes, or (clock.csv) rounded to one decimal.
Flags: a value Eurostat marks "u" (low reliability, fewer than 50 diaries; 175 for NL)
keeps the "u" as a suffix, e.g. "35u". Cells Eurostat suppresses (fewer than 20 diaries;
70 for NL) are left empty.
"""
import json
import os
import sys

RAW, OUT = sys.argv[1], sys.argv[2]

GEOS = ['AT', 'BG', 'HR', 'EE', 'FI', 'DE', 'HU', 'NL', 'NO', 'PL', 'RS']
AGES = ['TOTAL', 'Y10-14', 'Y15-24', 'Y25-34', 'Y35-44', 'Y45-54', 'Y55-64', 'Y65-74', 'Y_GE75']
SEXES = ['T', 'F', 'M']


def load(name):
    """JSON-stat 2.0 -> dict keyed by a tuple of category codes (in the table's id order)."""
    with open(os.path.join(RAW, name + '.json'), encoding='utf-8') as fh:
        d = json.load(fh)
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
    keys = set(vals) | set(st)
    for flat_s in keys:
        flat, rem, key = int(flat_s), int(flat_s), []
        for i in range(len(ids)):
            q, rem = divmod(rem, strides[i])
            key.append(cats[i][q])
        out[tuple(key)] = (vals.get(flat_s), st.get(flat_s, ''))
    return ids, out, d


def get(tab, **kw):
    ids, data, _ = tab
    key = tuple(kw.get(k, {'freq': 'A'}.get(k)) for k in ids)
    return data.get(key, (None, ''))


def minutes(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    h, m = str(v).split(':')
    return int(h) * 60 + int(m)


def cell(v, flag, kind='min'):
    """Format one value for CSV: minutes as int, rates with one decimal, 'u' kept, suppressed -> ''."""
    if v is None:
        return ''
    if kind == 'min':
        s = str(minutes(v))
    else:
        s = ('%.1f' % float(v)).rstrip('0').rstrip('.')
    return s + ('u' if flag == 'u' else '')


def write(name, text):
    path = os.path.join(OUT, name)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('%-12s %8d bytes' % (name, len(text.encode('utf-8'))))


# ---------------------------------------------------------------------------
# 1. clock.csv: share of people doing each activity group, 144 ten-minute slots from 04:00
# ---------------------------------------------------------------------------
st20 = load('tus_20startime')
st00 = load('tus_00startime')
slots = [k for k in sorted(st20[2]['dimension']['startime']['category']['index'],
                           key=lambda x: st20[2]['dimension']['startime']['category']['index'][x]) if k != 'TOTAL']
assert len(slots) == 144 and slots[0] == 'H0400-0409' and slots[-1] == 'H0350-0359'
slots00 = [k for k in sorted(st00[2]['dimension']['startime']['category']['index'],
                             key=lambda x: st00[2]['dimension']['startime']['category']['index'][x]) if k != 'TOTAL']
assert slots00 == slots

ACT20 = [('sleep', 'AC0_X_021'), ('eat', 'AC021'), ('work', 'AC1_2'), ('commute', 'AC910_920'),
         ('home', 'AC3_713_936-980'), ('tv', 'AC821'), ('free', 'AC4-8_998_X_713_821'), ('unsp', 'AC995-999')]
lines = ['wave,geo,sex,act,v']
for g in GEOS:
    for s in SEXES:
        for key, code in ACT20:
            vs = []
            for sl in slots:
                v, f = get(st20, sex=s, startime=sl, acl18=code, unit='PTP_RT', geo=g, time='2020')
                assert v is not None, (g, s, code, sl)
                vs.append(cell(v, f, 'rate'))
            lines.append('2020,%s,%s,%s,%s' % (g, s, key, ' '.join(vs)))
# Earlier waves: only the TV group (AC82 "Television and video"), for countries also in the 2020 wave.
for wave in ['2000', '2010']:
    for g in GEOS:
        for s in SEXES:
            vs = [get(st00, unit='PTP_RT', sex=s, startime=sl, acl00='AC82', geo=g, time=wave)[0] for sl in slots]
            if any(v is None for v in vs):
                continue
            lines.append('%s,%s,%s,tv,%s' % (wave, g, s, ' '.join(cell(v, '', 'rate') for v in vs)))
write('clock.csv', '\n'.join(lines) + '\n')

# ---------------------------------------------------------------------------
# 2. act.csv: time spent / participation rate / participation time, 47 activity groups (tus_20age)
#    week.csv: the same for weekdays and weekend days, all ages (tus_20week)
# ---------------------------------------------------------------------------
ag = load('tus_20age')
acl = ag[2]['dimension']['acl18']['category']
ACTS = sorted(acl['index'], key=lambda x: acl['index'][x])
UNITS = [('TIME_SP', 't', 'min'), ('PTP_RT', 'p', 'rate'), ('PTP_TIME', 'q', 'min')]
lines = ['geo,sex,age,u,' + ','.join(ACTS)]
for g in GEOS:
    for s in SEXES:
        for a in AGES:
            for unit, u, kind in UNITS:
                row = [cell(*get(ag, sex=s, age=a, acl18=c, unit=unit, geo=g, time='2020'), kind=kind) for c in ACTS]
                if not any(row):
                    continue  # age group not surveyed in this country (10-14 in HR and RS)
                lines.append('%s,%s,%s,%s,%s' % (g, s, a, u, ','.join(row)))
write('act.csv', '\n'.join(lines) + '\n')

wk = load('tus_20week')
assert wk[2]['dimension']['acl18']['category']['index'] == acl['index']
lines = ['geo,sex,day,u,' + ','.join(ACTS)]
for g in GEOS:
    for s in SEXES:
        for day in ['D1-5', 'D6-7']:
            for unit, u, kind in UNITS:
                row = [cell(*get(wk, sex=s, daysweek=day, acl18=c, unit=unit, geo=g, time='2020'), kind=kind) for c in ACTS]
                lines.append('%s,%s,%s,%s,%s' % (g, s, day, u, ','.join(row)))
write('week.csv', '\n'.join(lines) + '\n')

# ---------------------------------------------------------------------------
# 3. alone.csv: time awake spent alone or with others (tus_20wwhom)
# ---------------------------------------------------------------------------
ww = load('tus_20wwhom')
PERS = ['TOTAL', 'ALN', 'PTN', 'CH', 'PAR', 'HH_OTH', 'KNW_OTH']
lines = ['geo,sex,age,' + ','.join(PERS)]
for g in GEOS:
    for s in SEXES:
        for a in AGES:
            row = [cell(*get(ww, sex=s, age=a, pers_cat=p, unit='TIME_SP', geo=g, time='2020')) for p in PERS]
            if not any(row):
                continue
            lines.append('%s,%s,%s,%s' % (g, s, a, ','.join(row)))
write('alone.csv', '\n'.join(lines) + '\n')

# ---------------------------------------------------------------------------
# 4. agg.csv: Eurostat's aggregate indicators by sex and age
#    unp = unpaid work incl. volunteering (tus_20npaywork), dom = unpaid domestic work (tus_20npaydomw),
#    care = unpaid care work (tus_20npaycarew; only 5 broad age groups), pu = paid and unpaid work (tus_20work),
#    scr = screen time (tus_20screen)
# ---------------------------------------------------------------------------
lines = ['tab,geo,sex,age,t,p']
for tab, name in [('unp', 'tus_20npaywork'), ('dom', 'tus_20npaydomw'), ('care', 'tus_20npaycarew'),
                  ('pu', 'tus_20work'), ('scr', 'tus_20screen')]:
    T = load(name)
    ages = AGES if tab != 'care' else ['TOTAL', 'Y15-29', 'Y30-44', 'Y45-64', 'Y_GE65']
    for g in GEOS:
        for s in SEXES:
            for a in ages:
                t = get(T, sex=s, age=a, unit='TIME_SP', geo=g, time='2020')
                p = get(T, sex=s, age=a, unit='PTP_RT', geo=g, time='2020')
                if t[0] is None and p[0] is None:
                    continue
                lines.append('%s,%s,%s,%s,%s,%s' % (tab, g, s, a, cell(*t), cell(*p, kind='rate')))
write('agg.csv', '\n'.join(lines) + '\n')

# ---------------------------------------------------------------------------
# 5. waves.csv: the few 2000/2010 figures that can be set beside 2020
#    scr  = screen time, all ages, both sexes (tus_00screen vs tus_20screen)
#    tvm  = TV and video as main activity, minutes per day (tus_00age AC82 vs tus_20age AC821),
#           only for the age groups both waves share
# ---------------------------------------------------------------------------
s00, s20, a00 = load('tus_00screen'), load('tus_20screen'), load('tus_00age')
lines = ['ind,wave,geo,sex,age,t']
for g in GEOS:
    for wave in ['2000', '2010']:
        v, f = get(s00, unit='TIME_SP', geo=g, time=wave)
        if v is not None:
            lines.append('scr,%s,%s,T,TOTAL,%s' % (wave, g, cell(v, f)))
    v, f = get(s20, sex='T', age='TOTAL', unit='TIME_SP', geo=g, time='2020')
    lines.append('scr,2020,%s,T,TOTAL,%s' % (g, cell(v, f)))
    for s in SEXES:
        for wave, ages in [('2000', ['Y45-64', 'Y65-74']), ('2010', ['Y45-64', 'Y_GE65'])]:
            for a in ages:
                v, f = get(a00, unit='TIME_SP', sex=s, age=a, acl00='AC82', geo=g, time=wave)
                if v is not None:
                    lines.append('tvm,%s,%s,%s,%s,%s' % (wave, g, s, a, cell(v, f)))
        for a in ['Y45-64', 'Y65-74', 'Y_GE65']:
            v, f = get(ag, sex=s, age=a, acl18='AC821', unit='TIME_SP', geo=g, time='2020')
            if v is not None:
                lines.append('tvm,2020,%s,%s,%s,%s' % (g, s, a, cell(v, f)))
write('waves.csv', '\n'.join(lines) + '\n')

# ---------------------------------------------------------------------------
# 6. meta.json: labels, survey periods (Eurostat metadata tus_20_esms, section 3.8), table dates
# ---------------------------------------------------------------------------
meta = {
    'acts': {c: acl['label'][c] for c in ACTS},
    'geo': {'AT': 'Austria', 'BG': 'Bulgaria', 'HR': 'Croatia', 'EE': 'Estonia', 'FI': 'Finland', 'DE': 'Germany',
            'HU': 'Hungary', 'NL': 'Netherlands', 'NO': 'Norway', 'PL': 'Poland', 'RS': 'Serbia'},
    'fieldwork': {'EE': '2019–2021', 'FI': '2020–2021', 'AT': '2021–2022', 'RS': '2021–2022', 'NL': '2021–2023',
                  'DE': '2022', 'BG': '2022–2023', 'HR': '2022–2023', 'NO': '2022–2023', 'PL': '2023', 'HU': '2024–2025'},
    'updated': {},
}
for name in ['tus_20startime', 'tus_20age', 'tus_20week', 'tus_20wwhom', 'tus_20npaywork', 'tus_20npaydomw',
             'tus_20npaycarew', 'tus_20work', 'tus_20screen', 'tus_00startime', 'tus_00age', 'tus_00screen']:
    with open(os.path.join(RAW, name + '.json'), encoding='utf-8') as fh:
        meta['updated'][name] = json.load(fh).get('updated', '')[:10]
write('meta.json', json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
