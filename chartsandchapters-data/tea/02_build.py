"""Build the processed data files for the 'Tea or Cha' story.

Usage: python3 -I 02_build.py RAW_DIR OUT_DIR
  RAW_DIR: the raw downloads (see README.md): wals/, wold/, das/, fao/fao_tea_extract.csv, ne/
  OUT_DIR: chartsandchapters/tea/

Writes: langs.csv, routes.json, voyages.csv, wold.json, fao.csv, fresh.csv, countries.csv, world.json
"""
import csv
import json
import math
import os
import re
import shutil
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
sys.path.insert(0, HERE)
import shp  # noqa: E402
from routes import ROUTES  # noqa: E402

RAW, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
R_EARTH = 6371.0088


def rd(path, **kw):
    with open(path, encoding='utf-8', errors='replace', newline='') as f:
        return list(csv.DictReader(f, **kw))


def hav(lon1, lat1, lon2, lat2):
    """Great-circle distance in km; lon2/lat2 may be numpy arrays (degrees)."""
    l1, p1, l2, p2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(np.minimum(1, a)))


def densify(pts, step_km=15.0):
    """Interpolate along great circles so no gap exceeds step_km. Returns arrays lon, lat, cumdist."""
    lo, la, cd = [pts[0][0]], [pts[0][1]], [0.0]
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        d = float(hav(x1, y1, x2, y2))
        n = max(1, int(math.ceil(d / step_km)))
        # slerp between the two points
        v1 = np.array([math.cos(math.radians(y1)) * math.cos(math.radians(x1)), math.cos(math.radians(y1)) * math.sin(math.radians(x1)), math.sin(math.radians(y1))])
        v2 = np.array([math.cos(math.radians(y2)) * math.cos(math.radians(x2)), math.cos(math.radians(y2)) * math.sin(math.radians(x2)), math.sin(math.radians(y2))])
        om = math.acos(max(-1.0, min(1.0, float(v1 @ v2))))
        for k in range(1, n + 1):
            t = k / n
            if om < 1e-9:
                v = v2
            else:
                v = (math.sin((1 - t) * om) * v1 + math.sin(t * om) * v2) / math.sin(om)
            lo.append(math.degrees(math.atan2(v[1], v[0])))
            la.append(math.degrees(math.asin(max(-1.0, min(1.0, v[2])))))
            cd.append(cd[-1] + d / n)
    return np.array(lo), np.array(la), np.array(cd)


def clean_word(html):
    w = re.sub(r'<[^>]+>', '', html or '').strip()
    return re.sub(r'\s+', ' ', w)


# ---------------------------------------------------------------- Natural Earth: ISO codes, coastline
adm = shp.read_dbf(os.path.join(RAW, 'ne/adm/ne_110m_admin_0_countries.dbf'))
ISO2_M49, M49_NAME, M49_ISO3 = {}, {}, {}
for r in adm:
    a2, n3 = r['ISO_A2_EH'], r['ISO_N3_EH']
    if n3 in ('-99', ''):
        continue
    ISO2_M49[a2] = int(n3)
    M49_NAME[int(n3)] = r['NAME']
    M49_ISO3[int(n3)] = r['ISO_A3_EH']
# small places missing from the 110 m file
for a2, n3 in {'MV': 462, 'MT': 470, 'KM': 174, 'YT': 175, 'GP': 312, 'MQ': 474, 'GU': 316, 'FM': 583, 'MH': 584,
               'PF': 258, 'DM': 212, 'LC': 662, 'GD': 308, 'MU': 480, 'SG': 702, 'HK': 344, 'BH': 48}.items():
    ISO2_M49.setdefault(a2, n3)

# 1:10m coastline: the coarser files miss small islands (Tahiti, Guam, Malta, the Maldives)
coast = shp.read_shp_parts(os.path.join(RAW, 'ne/coast10/ne_10m_coastline.shp'))
cx, cy = [], []
dropped = 0
for rec in coast:
    if rec and all(46 < x < 56 and 36 < y < 48 for part in rec for x, y in part):
        dropped += 1  # the Caspian Sea shoreline: a lake with no route to the ocean
        continue
    for part in rec:
        a = np.array(part)
        cx.append(a[:, 0])
        cy.append(a[:, 1])
CX, CY = np.concatenate(cx), np.concatenate(cy)
print('coastline points', len(CX), 'Caspian records dropped', dropped)

# ---------------------------------------------------------------- WALS 138A
wvals = [r for r in rd(os.path.join(RAW, 'wals/values.csv')) if r['Parameter_ID'] == '138A']
wl = {r['ID']: r for r in rd(os.path.join(RAW, 'wals/languages.csv'))}
TYPE = {'138A-1': 'cha', '138A-2': 'te', '138A-3': 'other'}
assert len(wvals) == 230, len(wvals)
cnt = Counter(TYPE[r['Code_ID']] for r in wvals)
assert cnt == {'cha': 110, 'te': 84, 'other': 36}, cnt
print('WALS 138A', cnt)

# routes, densified once
RD = {}
for rt in ROUTES:
    lo, la, cd = densify(rt['pts'], 15.0)
    RD[rt['id']] = (lo, la, cd / cd[-1], cd[-1])

# WOLD languages, joined by Glottocode (plus one curated name match)
wold_langs = rd(os.path.join(RAW, 'wold/languages.csv'))
G2WOLD = {r['Glottocode']: r['ID'] for r in wold_langs}
EXTRA_WOLD = {'ind': 'Indonesian'}  # WALS 'Indonesian' (stin1234, Standard Indonesian) = WOLD 'Indonesian' (indo1316)

WINDOW = float(os.environ.get('TEA_WINDOW', '150'))  # km beyond the nearest route
MAIN_OVERRIDE = {'eng': 'GB', 'fre': 'FR', 'ger': 'DE', 'ita': 'IT', 'swe': 'SE', 'alb': 'AL', 'bsq': 'ES', 'but': 'RU',
                 'cic': 'MW', 'dga': 'GH', 'dio': 'SN', 'hau': 'NG', 'hok': 'CN', 'juh': 'NA', 'kmk': 'RU', 'knr': 'NG',
                 'kor': 'KR', 'lcr': 'LC', 'luo': 'KE', 'moe': 'RU', 'psh': 'AF', 'snn': 'ML', 'tsw': 'BW', 'krm': 'UA'}

langs = []
for v in wvals:
    L = wl[v['Language_ID']]
    lat, lon = float(L['Latitude']), float(L['Longitude'])
    t = TYPE[v['Code_ID']]
    coast_km = float(hav(lon, lat, CX, CY).min())
    route, rfrac, rdist = '', '', ''
    if t != 'other':
        best = None
        for rt in ROUTES:
            if rt['word'] != t:
                continue
            lo, la, fr, _ = RD[rt['id']]
            d = hav(lon, lat, lo, la)
            i = int(d.argmin())
            if best is None or d[i] < best[0]:
                best = (float(d[i]), rt['id'], float(fr[i]))
        # a word arrives with the FIRST route that reaches it: among the routes of its type that pass
        # within 300 km of its nearest route, take the one that gets there earliest in the animation order
        cands = []
        for rt in ROUTES:
            if rt['word'] != t:
                continue
            lo, la, fr, _ = RD[rt['id']]
            d = hav(lon, lat, lo, la)
            i = int(d.argmin())
            if d[i] <= best[0] + WINDOW:
                cands.append((rt['t0'] + (rt['t1'] - rt['t0']) * float(fr[i]), float(d[i]), rt['id'], float(fr[i])))
        arr, dist, rid, fr_ = min(cands)
        rdist, route, rfrac = round(dist), rid, round(fr_, 3)
        if best[0] > 1200:  # no drawn route comes near: lights up with the stragglers at the end
            route, rfrac, rdist = '', '', round(best[0])
    codes = L['Country_ID'].split()
    main = MAIN_OVERRIDE.get(v['Language_ID']) or (codes[0] if codes else '')
    wold = G2WOLD.get(L['Glottocode'], '') or EXTRA_WOLD.get(v['Language_ID'], '')
    langs.append(dict(id=v['Language_ID'], name=L['Name'], word=clean_word(v['Comment']), type=t,
                      lat=round(lat, 2), lon=round(lon, 2), family=L['Family'], genus=L['Genus'], area=L['Macroarea'],
                      countries=' '.join(codes), main=ISO2_M49.get(main, ''), coast=round(coast_km),
                      route=route, rt=rfrac, rdist=rdist, wold=wold, glotto=L['Glottocode']))
langs.sort(key=lambda r: r['name'])
with open(os.path.join(OUT, 'langs.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['id', 'name', 'word', 'type', 'lat', 'lon', 'family', 'genus', 'area', 'countries',
                                      'main', 'coast', 'route', 'rt', 'rdist', 'wold'])
    w.writeheader()
    for r in langs:
        w.writerow({k: r[k] for k in w.fieldnames})
print('langs', len(langs), 'WOLD matches', sum(1 for r in langs if r['wold']))
for t in ('cha', 'te', 'other'):
    c = sorted(r['coast'] for r in langs if r['type'] == t)
    print(t, 'median coast km', c[len(c) // 2], 'n', len(c))

with open(os.path.join(OUT, 'routes.json'), 'w', encoding='utf-8') as f:
    json.dump([{k: (rt[k] if k != 'pts' else [[round(x, 2), round(y, 2)] for x, y in rt['pts']]) for k in
                ('id', 'word', 'mode', 't0', 't1', 'name', 'desc', 'pts')} | {'km': round(RD[rt['id']][3])} for rt in ROUTES],
              f, ensure_ascii=False, separators=(',', ':'))

# ---------------------------------------------------------------- DAS voyages
PORT = {}
for g, names in {
    'Batavia': ['Batavia', 'Jacatra'], 'Bantam': ['Bantam'],
    'Ceylon': ['Ceylon', 'Ceylon?', 'Colombo', 'Gale', 'Negombo', 'Bathicaloa'],
    'Canton': ['China'], 'Bengal': ['Bengal'],
    'Coromandel': ['Coromandel', 'Pulicat', 'Masulipatnam', 'Negapatnam', 'Tegenapatnam', 'Pondicherry', 'Tuticorin'],
    'Malabar & Surat': ['Surat', 'Goa', 'Malabar', 'Cochin'], 'Cape': ['The Cape'],
}.items():
    for n in names:
        PORT[n] = g
NL = {'Texel', 'Goeree', 'Rammekens', 'Wielingen', 'Vlie', 'Maas', 'Zeeland', 'Vlissingen', 'Veere', 'Hellevoetsluis', 'Eems',
      'Amelander Gat', 'Terschelling', 'Middelburg', 'Rotterdam', 'Enkhuizen', 'Amsterdam', 'Grevelingen', 'Patria'}
das = rd(os.path.join(RAW, 'das/voyages_with_details.csv'), delimiter=';')
agg = Counter()
dirn = Counter()
skipped = 0
for r in das:
    m = re.match(r'\s*(\d+)', r['Number'])
    num = int(m.group(1)) if m else 0
    if num >= 10000:  # two typos in the source numbering; decide direction from the places instead
        outward = r['Place of departure'] in NL or r['Place of departure'] == ''
    else:
        outward = num < 5000
    date = r['Date of departure'] if outward or r['Date of departure'] else r['Date of arrival at destination']
    ym = re.search(r'(1[5-8]\d\d)', r['Date of departure'] or '') or re.search(r'(1[5-8]\d\d)', r['Date of arrival at destination'] or '')
    if not ym:
        skipped += 1
        continue
    year = int(ym.group(1))
    asia = r['Place of arrival'] if outward else r['Place of departure']
    port = PORT.get(asia, 'Other' if asia else 'Unknown')
    d = 'o' if outward else 'h'
    agg[(year, d, port)] += 1
    dirn[d] += 1
print('DAS voyages', dirn, 'skipped (no year)', skipped)
with open(os.path.join(OUT, 'voyages.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['year', 'dir', 'port', 'n'])
    for (y, d, p), n in sorted(agg.items()):
        w.writerow([y, d, p, n])

# ---------------------------------------------------------------- WOLD
CONCEPTS = {'23-9': 'tea', '23-91': 'coffee', '5-85': 'sugar', '5-82': 'pepper', '5-7': 'potato', '8-47': 'maize',
            '8-68': 'tobacco', '8-84': 'banana'}
forms = [r for r in rd(os.path.join(RAW, 'wold/forms.csv')) if r['Parameter_ID'] in CONCEPTS]
bor = defaultdict(list)
for r in rd(os.path.join(RAW, 'wold/borrowings.csv')):
    bor[r['Target_Form_ID']].append(r)
wold_out = []
for f in forms:
    imm = [b for b in bor.get(f['ID'], []) if b['Source_relation'] == 'immediate']
    src = imm[0] if imm else None
    wold_out.append([f['Language_ID'], CONCEPTS[f['Parameter_ID']], f['Form'] or f['Value'], int(f['Borrowed'][:1]) if f['Borrowed'] else 0,
                     src['Source_languoid'] if src else '', src['Source_word'] if src else '', src['Source_certain'] if src else ''])
per = Counter((r[1]) for r in {(x[0], x[1]) for x in wold_out})
print('WOLD languages per concept', dict(per))
wl_out = [[r['ID'], r['Name'], r['Macroarea'], round(float(r['Latitude']), 2), round(float(r['Longitude']), 2)] for r in wold_langs]
with open(os.path.join(OUT, 'wold.json'), 'w', encoding='utf-8') as f:
    json.dump({'langs': wl_out, 'cols': ['lang', 'concept', 'form', 'borrowed', 'src', 'src_word', 'certain'], 'forms': wold_out},
              f, ensure_ascii=False, separators=(',', ':'))

# ---------------------------------------------------------------- FAOSTAT
fao = rd(os.path.join(RAW, 'fao/fao_tea_extract.csv'))
NAMES_FIX = {810: 'USSR', 200: 'Czechoslovakia', 890: 'Yugoslavia', 230: 'Ethiopia (to 1992)', 58: 'Belgium-Luxembourg',
             891: 'Serbia and Montenegro', 736: 'Sudan (to 2011)', 530: 'Netherlands Antilles', 344: 'Hong Kong',
             446: 'Macao', 158: 'Taiwan', 156: 'China', 826: 'United Kingdom', 840: 'United States', 410: 'South Korea',
             408: 'North Korea', 643: 'Russia', 792: 'Turkey', 704: 'Vietnam', 418: 'Laos', 364: 'Iran', 834: 'Tanzania',
             862: 'Venezuela', 68: 'Bolivia', 498: 'Moldova', 528: 'Netherlands', 180: 'DR Congo', 760: 'Syria',
             384: "Côte d'Ivoire", 748: 'Eswatini', 96: 'Brunei', 729: 'Sudan'}
fb = defaultdict(dict)  # (m49, year) -> fields  (FBS Historic only: one method, made-tea weight)
names = {}
for r in fao:
    if r['dataset'] != 'FBSH' or int(r['area_code']) >= 5000 or r['area_code'] == '351' or not r['value']:
        continue
    m49, y = int(r['m49']), int(r['year'])
    names[m49] = NAMES_FIX.get(m49) or M49_NAME.get(m49) or r['area']
    key = {('2635', '5511'): 'p', ('2635', '5142'): 'f', ('2635', '645'): 'k', ('2501', '511'): 'pop'}.get((r['item_code'], r['element_code']))
    if key:
        fb[(m49, y)][key] = float(r['value'])
rows = []
for (m49, y), d in sorted(fb.items()):
    if 'k' not in d and 'p' not in d:
        continue
    rows.append([m49, y, d.get('p', ''), d.get('f', ''), d.get('k', ''), round(d['pop']) if 'pop' in d else ''])


def num(v, nd):
    if v == '':
        return ''
    s = f'{v:.{nd}f}'.rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


with open(os.path.join(OUT, 'fao.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['m49', 'year', 'prod_kt', 'food_kt', 'kg', 'pop_k'])
    for m49, y, p, fo, k, pop in rows:
        w.writerow([m49, y, num(p, 1) if p != '' else '', num(fo, 2) if fo != '' else '', num(k, 2) if k != '' else '', pop])
print('fao rows', len(rows), 'years', min(r[1] for r in rows), max(r[1] for r in rows))

# Latest production snapshot from QCL (fresh 'tea leaves', tonnes; one consistent unit within the year)
q = [r for r in fao if r['dataset'] == 'QCL' and r['value']]
qy = max(int(r['year']) for r in q)
world = [float(r['value']) for r in q if r['area'] == 'World' and int(r['year']) == qy]
snap = sorted([(int(r['m49']), float(r['value'])) for r in q if int(r['year']) == qy and int(r['area_code']) < 5000 and r['area_code'] != '351'],
              key=lambda x: -x[1])
with open(os.path.join(OUT, 'fresh.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['m49', 'year', 'tonnes'])
    w.writerow([0, qy, round(world[0])])  # m49 0 = world total
    for m49, t in snap:
        if t > 0:
            w.writerow([m49, qy, round(t)])
            names.setdefault(m49, NAMES_FIX.get(m49) or M49_NAME.get(m49) or str(m49))
print('QCL latest year', qy, 'world', world, 'top', snap[:5])

# ---------------------------------------------------------------- countries: crosswalk + names
cw = {int(r['m49']): r for r in rd(os.path.join(HERE, 'crosswalk.csv'))}
lang_ids = {r['id'] for r in langs}
for m, r in cw.items():
    assert r['wals'] in lang_ids, r
    names.setdefault(m, r['country'])
# FAO item 'Tea (including mate)': where yerba mate dominates, the figures are mostly mate, not tea.
# Brazil: 517 kt 'tea' grown in 2013 is overwhelmingly yerba mate (its real tea crop is tiny), so it is excluded too.
MATE = {32, 858, 600, 76}
OTHER_MATE = {152, 422, 760}  # Chile, Lebanon, Syria: some mate drinking, flagged only
all_m = sorted(set(names) | set(cw) | {r['main'] for r in langs if r['main'] != ''})
with open(os.path.join(OUT, 'countries.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['m49', 'name', 'wals', 'basis', 'mate', 'note'])
    for m in all_m:
        c = cw.get(m, {})
        nm = c.get('country') or NAMES_FIX.get(m) or names.get(m) or M49_NAME.get(m) or str(m)
        w.writerow([m, nm, c.get('wals', ''), c.get('basis', ''), 2 if m in MATE else 1 if m in OTHER_MATE else '', c.get('note', '')])

# ---------------------------------------------------------------- base map (Natural Earth via world-atlas, unchanged TopoJSON)
topo = json.load(open(os.path.join(RAW, 'ne/package/countries-110m.json')))
del topo['objects']['land']
for g in topo['objects']['countries']['geometries']:
    g['properties'] = {'name': g['properties']['name']}
with open(os.path.join(OUT, 'world.json'), 'w', encoding='utf-8') as f:
    json.dump(topo, f, ensure_ascii=False, separators=(',', ':'))
print('done')
