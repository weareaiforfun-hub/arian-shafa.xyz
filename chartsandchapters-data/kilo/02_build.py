"""Build the small data files shipped with the "Life by the Kilo" story.

Usage: python -I 02_build.py RAW_DIR OUT_DIR
  RAW_DIR = the raw download folder (see README.md):
      RAW_DIR/milo/bo_results.xlsx                 Bar-On et al. 2018 results.xlsx
      RAW_DIR/milo/mb/...                          Greenspoon et al. 2023 repo files
      RAW_DIR/milo/mb1850/...                      Greenspoon et al. 2025 repo files
      RAW_DIR/fao_kilo_extract.csv                 output of 01_extract_fao.py
  OUT_DIR = chartsandchapters/kilo

Needs openpyxl (to read results.xlsx) and pycountry (M49 -> ISO alpha-2, used only so the page
can pre-select the reader's country from the browser language). No numbers are invented here:
every value is read from the source files and only rounded.
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

import openpyxl
import pycountry

RAW, OUT = sys.argv[1], sys.argv[2]
MILO = os.path.join(RAW, 'milo')
os.makedirs(OUT, exist_ok=True)


def sig(v, n=3):
    """Round to n significant figures."""
    if v is None:
        return None
    if v == 0:
        return 0
    return round(v, -int(math.floor(math.log10(abs(v)))) + (n - 1))


class Raw(str):
    """A number already formatted as compact JSON text."""


def dumps(o):
    if isinstance(o, Raw):
        return str(o)
    if isinstance(o, dict):
        return '{' + ','.join(json.dumps(str(k)) + ':' + dumps(v) for k, v in o.items()) + '}'
    if isinstance(o, list):
        return '[' + ','.join(dumps(v) for v in o) + ']'
    return json.dumps(o, separators=(',', ':'))


def num(v, n=3):
    """Compact text for a number rounded to n significant figures."""
    if v is None:
        return ''
    r = sig(v, n)
    if r == int(r) and abs(r) < 1e7:
        return str(int(r))
    s = ('%.' + str(n) + 'g') % r
    if 'e' in s:
        m, e = s.split('e')
        s = m + 'e' + str(int(e))
    return s


# ---------------------------------------------------------------- Bar-On et al. 2018
wb = openpyxl.load_workbook(os.path.join(MILO, 'bo_results.xlsx'), data_only=True)


def rows(sheet):
    return [r for r in wb[sheet].iter_rows(values_only=True)]


t1 = rows('Table1 & Fig1')
# Table 1: kingdom in col A (only on the first row of each block), environment/taxon in col B,
# biomass col C, uncertainty col E, total col F, total uncertainty col H.
tree = []
kingdom = None
kings = {}
for r in t1[1:]:
    if r[0] == 'Total biomass':
        total = r[5]
        continue
    if r[0]:
        kingdom = r[0]
        kings[kingdom] = {'v': r[5] if r[5] is not None else r[2], 'unc': r[7]}
    tree.append({'k': kingdom, 'name': r[1], 'v': r[2], 'unc': r[4]})

# Fig 2A gives the environment of every taxon, and splits nematodes and wild mammals by land/sea.
f2 = rows('Fig2A')
env_of = {}
env = None
for r in f2:
    if r[0] == 'Environment':
        continue
    if r[0]:
        env = r[0]
    if r[1] and r[1] != 'Sum':
        env_of[(env, r[1])] = (r[2], r[3])

ENV = {'Terrestrial deep subsurface': 'deep', 'Marine deep subsurface': 'deep', 'Marine': 'sea', 'Soil': 'land',
       'Terrestrial': 'land'}
ANIMAL_ENV = {'Annelids': 'land', 'Terrestrial arthropods': 'land', 'Marine arthropods': 'sea', 'Cnidarians': 'sea',
              'Molluscs': 'sea', 'Fish': 'sea', 'Livestock': 'land', 'Humans': 'land', 'Wild birds': 'land'}
LABEL = {('Bacteria', 'Terrestrial deep subsurface'): 'Deep under land', ('Bacteria', 'Marine deep subsurface'): 'Deep under the seafloor',
         ('Bacteria', 'Soil'): 'Soil', ('Bacteria', 'Marine'): 'Ocean water',
         ('Archaea', 'Terrestrial deep subsurface'): 'Deep under land', ('Archaea', 'Marine deep subsurface'): 'Deep under the seafloor',
         ('Archaea', 'Soil'): 'Soil', ('Archaea', 'Marine'): 'Ocean water',
         ('Fungi', 'Terrestrial'): 'On land', ('Fungi', 'Marine'): 'In the ocean',
         ('Protists', 'Marine'): 'In the ocean', ('Protists', 'Terrestrial'): 'On land'}
leaves = []
for t in tree:
    k, n = t['k'], t['name']
    if k in ('Plants', 'Viruses'):
        leaves.append({'k': k, 'id': k.lower(), 'label': k, 'env': 'land' if k == 'Plants' else 'mixed', 'v': t['v'], 'unc': t['unc']})
    elif k == 'Animals':
        if n == 'Nematodes':
            for e, key in (('Terrestrial', 'land'), ('Marine', 'sea')):
                v, u = env_of[(e, 'Nematodes')]
                leaves.append({'k': k, 'id': 'nematodes_' + key, 'label': 'Nematodes (' + ('land' if key == 'land' else 'sea') + ')', 'env': key, 'v': v, 'unc': u})
        elif n == 'Wild mammals':
            v, u = env_of[('Terrestrial', 'Wild land mammals')]
            leaves.append({'k': k, 'id': 'wild_land_mammals', 'label': 'Wild land mammals', 'env': 'land', 'v': v, 'unc': u})
            v, u = env_of[('Marine', 'Wild marine mammals')]
            leaves.append({'k': k, 'id': 'wild_marine_mammals', 'label': 'Wild marine mammals', 'env': 'sea', 'v': v, 'unc': u})
        else:
            leaves.append({'k': k, 'id': n.lower().replace(' ', '_'), 'label': n, 'env': ANIMAL_ENV[n], 'v': t['v'], 'unc': t['unc']})
    else:
        leaves.append({'k': k, 'id': (k + '_' + n).lower().replace(' ', '_'), 'label': LABEL[(k, n)], 'env': ENV[n], 'v': t['v'], 'unc': t['unc']})

ms = {r[0]: r[1] for r in rows('Data mentioned in MS')[1:] if r[0]}
facts = {
    'total': ms['Total biomass of Earth'],
    'plants': ms['Total biomass of plants'],
    'animals': kings['Animals']['v'],
    'humans': ms['Biomass of humans'],
    'livestock': ms['Biomass of livestock'],
    'wild_mammals': ms['Biomass of wild mammals'],
    'wild_land_mammals': ms['Pesent day wild land mammal biomass'],
    'wild_marine_mammals': ms['Pesent day wild marine mammal biomass'],
    'prehuman_land_mammals': ms['Prehuman biomass of wild land mammals'],
    'prehuman_marine_mammals': ms['Prehuman biomass of marine mammals'],
    'poultry': ms['Biomass of poultry'],
    'wild_birds': ms['Biomass of wild birds'],
    'poultry_over_wild_birds': ms['Amount by which poultry is more than wild birds'],
}
# Exactly as published; rounded to 6 significant figures to keep the file small.
baron = {
    'unit': 'Gt C',
    'kingdoms': {k: {'v': sig(v['v'], 6), 'unc': sig(v['unc'], 4) if v['unc'] else None} for k, v in kings.items()},
    'leaves': [{**l, 'v': sig(l['v'], 6), 'unc': sig(l['unc'], 4) if l['unc'] else None} for l in leaves],
    'facts': {k: sig(v, 6) for k, v in facts.items()},
}
with open(os.path.join(OUT, 'baron.json'), 'w') as f:
    json.dump(baron, f, separators=(',', ':'))
print('Bar-On leaves', len(leaves), 'total', total, 'poultry share', facts['poultry'] / (facts['poultry'] + facts['wild_birds']))

# ---------------------------------------------------------------- Greenspoon et al. 2023
MB = os.path.join(MILO, 'mb')
dom = list(csv.DictReader(open(os.path.join(MB, 'results/human_and_domesticated.csv'))))
orders = list(csv.DictReader(open(os.path.join(MB, 'results/results_grouped_by_order.csv'))))
marine = list(csv.DictReader(open(os.path.join(MB, 'results/wild_marine_biomass.csv'))))
species = list(csv.DictReader(open(os.path.join(MB, 'results/wild_land_mammal_biomass.csv'))))
splist = {r['binomial']: r['Order'] for r in csv.DictReader(open(os.path.join(MB, 'data/all_species_list.csv')))}
common = {r['binomial']: r['common_name'] for r in csv.DictReader(open(os.path.join(MB, 'data/common_names.csv')))}

DOM_KEY = {'Cattle': 'cattle', 'Human': 'humans', 'Buffaloes': 'buffalo', 'Sheep': 'sheep', 'Swine': 'swine', 'Goats': 'goats',
           'Dog': 'dogs', 'Horses': 'horses', 'Camels': 'camels', 'Asses': 'asses', 'Cat': 'cats', 'Camelids, other': 'camelids',
           'Mules': 'mules', 'Rabbits and hares': 'rabbits', 'Rats': 'rats', 'Mouse': 'mice', 'Rodents, other': 'rodents_dom'}
DOM_LABEL = {'Human': 'Humans', 'Buffaloes': 'Buffalo', 'Swine': 'Pigs', 'Dog': 'Dogs', 'Cat': 'Cats', 'Camelids, other': 'Other camelids',
             'Mouse': 'Mice', 'Rodents, other': 'Other rodents'}
# Order code (as in all_species_list.csv) -> key used in the order table and on the page.
ORDER_KEY = {'CETARTIODACTYLA': 'artiodactyla', 'RODENTIA': 'rodentia', 'PROBOSCIDEA': 'proboscidea', 'CHIROPTERA': 'chiroptera',
             'DIPROTODONTIA': 'diprotodontia', 'PRIMATES': 'primates', 'CARNIVORA': 'carnivora', 'PERISSODACTYLA': 'perissodactyla',
             'LAGOMORPHA': 'lagomorpha'}
ORDER_LABEL = {'artiodactyla': 'Even-hoofed', 'rodentia': 'Rodents', 'proboscidea': 'Elephants', 'chiroptera': 'Bats',
               'diprotodontia': 'Kangaroos & kin', 'primates': 'Primates', 'carnivora': 'Carnivores', 'perissodactyla': 'Odd-hoofed',
               'lagomorpha': 'Rabbits & hares', 'other': 'Other orders'}
FAMILY_LABEL = {'BALAENOPTERIDAE': 'Rorquals', 'PHYSETERIDAE': 'Sperm whales', 'PHOCIDAE': 'True seals', 'DELPHINIDAE': 'Dolphins',
                'BALAENIDAE': 'Right & bowhead whales', 'ZIPHIIDAE': 'Beaked whales'}

out = []
for r in dom:
    v = float(r['biomass_Mt'])
    grp = 'humans' if r['Item'] == 'Human' else 'dom'
    out.append(['g', grp, DOM_KEY[r['Item']], DOM_LABEL.get(r['Item'], r['Item']), num(v, 4), ''])
order_sum = defaultdict(float)
order_n = defaultdict(int)
for s in species:
    k = ORDER_KEY.get(splist[s['binomial']], 'other')
    order_sum[k] += float(s['biomass_g']) / 1e12
    order_n[k] += 1
for r in orders:
    k = r['Order_common'].split(' ')[0].lower()
    v = float(r['biomass_Mt'])
    assert abs(order_sum[k] - v) < 1e-6, (k, order_sum[k], v)  # the order table equals the species sum
    assert order_n[k] == int(r['n_species']), k
    out.append(['g', 'wland', k, ORDER_LABEL[k], num(v, 4), r['n_species']])
fam = defaultdict(float)
for r in marine:
    if r['biomass_Mt']:
        fam[r['Family']] += float(r['biomass_Mt'])
other = 0.0
for f_, v in sorted(fam.items(), key=lambda t: -t[1]):
    if f_ in FAMILY_LABEL:
        out.append(['g', 'wmar', f_.lower(), FAMILY_LABEL[f_], num(v, 4), ''])
    else:
        other += v
out.append(['g', 'wmar', 'marine_other', 'Other sea mammals', num(other, 4), ''])
# Bar-On: the four mammal groups, in Gt C.
out += [['b', 'humans', 'humans', 'Humans', num(facts['humans'], 6), ''],
        ['b', 'dom', 'livestock', 'Livestock', num(facts['livestock'], 6), ''],
        ['b', 'wland', 'wild_land', 'Wild land mammals', num(facts['wild_land_mammals'], 6), ''],
        ['b', 'wmar', 'wild_marine', 'Wild marine mammals', num(facts['wild_marine_mammals'], 6), '']]
with open(os.path.join(OUT, 'mammals.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['paper', 'grp', 'key', 'label', 'v', 'n_species'])
    w.writerows(out)
print('mammals rows', len(out), 'marine total', sum(fam.values()))

# Species: tonnes, 3 significant figures, sorted largest first. Order stored as a short key.
okeys = sorted(set(splist.values()))
sp = []
for s in species:
    b = s['binomial']
    cn = (common.get(b) or '').split(',')[0].strip()
    sp.append((float(s['biomass_g']) / 1e6, b, cn, splist[b], float(s['lower']) / 1e6, float(s['upper']) / 1e6))
sp.sort(key=lambda t: -t[0])
with open(os.path.join(OUT, 'species.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['b', 'n', 'o', 't', 'lo', 'hi'])
    for t, b, cn, o, lo, hi in sp:
        w.writerow([b, cn, o.title(), num(t), num(lo), num(hi)])
print('species', len(sp))

# ---------------------------------------------------------------- Greenspoon et al. 2025 (since 1850)
M5 = os.path.join(MILO, 'mb1850', 'results')


def series(path, cols):
    d = {}
    for r in csv.DictReader(open(os.path.join(M5, path))):
        d[int(float(r['Year']))] = [float(r[c]) if r.get(c) not in (None, '') else None for c in cols]
    return d


S = {
    'wl': series('wild_terrestrial_biomass.csv', ['biomass baseline [Mt]']),
    'wm': series('total_marine_biomass.csv', ['biomass baseline [Mt]', 'biomass lower [Mt]', 'biomass upper [Mt]']),
    'dom': series('human_and_domesticated/total_domesticated_mammal_biomass.csv', ['biomass baseline [Mt]']),
    'hum': series('human_and_domesticated/human_biomass.csv', ['biomass baseline [Mt]', 'biomass lower [Mt]', 'biomass upper [Mt]']),
    'pop': series('human_and_domesticated/human_population.csv', ['population baseline']),
}
Y0, Y1 = 1850, 2021  # the common span of all four series (humans and domesticated end in 2021)


def interp(d, y, i):
    """Linear interpolation between the published years, as the paper's own plotting notebook does."""
    if y in d and d[y][i] is not None:
        return d[y][i], True
    ks = sorted(k for k in d if d[k][i] is not None)
    lo = max(k for k in ks if k < y)
    hi = min(k for k in ks if k > y)
    a, b = d[lo][i], d[hi][i]
    return a + (b - a) * (y - lo) / (hi - lo), False


with open(os.path.join(OUT, 'since1850.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['year', 'wl', 'wm', 'wm_lo', 'wm_hi', 'dom', 'hum', 'hum_lo', 'hum_hi', 'pop_m', 'obs'])
    for y in range(Y0, Y1 + 1):
        vals, obs = [], ''
        for key, idxs, flag in (('wl', [0], 'l'), ('wm', [0, 1, 2], 'm'), ('dom', [0], 'd'), ('hum', [0, 1, 2], 'h')):
            for j, i in enumerate(idxs):
                v, o = interp(S[key], y, i)
                vals.append(num(v, 4))
                if j == 0 and o:
                    obs += flag
        vals.append(num(interp(S['pop'], y, 0)[0] / 1e6, 4))  # human population, millions
        w.writerow([y] + vals + [obs])

# Population records for three species with long histories (data inputs of the 2025 paper).
TR = os.path.join(MILO, 'mb1850', 'data', 'wild_terr', 'species_with_estimates')
tracks = {}
for key, fn in (('bison', 'Bison_bison.csv'), ('elephant', 'Loxodonta_africana.csv'), ('deer', 'Odocoileus_virginianus.csv')):
    for r in csv.DictReader(open(os.path.join(TR, fn))):
        tracks.setdefault(int(r['Year']), {})[key] = int(float(r['Population']))
with open(os.path.join(OUT, 'tracks.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['year', 'bison', 'elephant', 'deer'])
    for y in sorted(tracks):
        w.writerow([y, tracks[y]['bison'], tracks[y]['elephant'], tracks[y]['deer']])

# ---------------------------------------------------------------- FAOSTAT
fao = list(csv.DictReader(open(os.path.join(RAW, 'fao_kilo_extract.csv'))))
HERD = {'866': 'cattle', '946': 'buffalo', '976': 'sheep', '1016': 'goats', '1034': 'swine', '1096': 'horses', '1126': 'camels',
        '1107': 'other', '1110': 'other', '1157': 'other',
        '1057': 'chickens', '1068': 'ducks', '1079': 'turkeys', '1072': 'geese'}
QY0, QY1 = 1961, max(int(r['year']) for r in fao if r['dataset'] == 'QCL')
names, m49 = {}, {}
herd = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
seen = defaultdict(lambda: defaultdict(set))
for r in fao:
    if r['dataset'] != 'QCL' or r['item_code'] not in HERD or r['value'] == '':
        continue
    a = int(r['area_code'])
    names[a], m49[a] = r['area'], r['m49']
    v = float(r['value']) * (1000 if r['element_code'] == '5112' else 1)  # everything in heads
    k = HERD[r['item_code']]
    herd[a][k][int(r['year'])] += v
    seen[a][k].add(int(r['year']))


def keep_area(a):
    return a == 5000 or (a < 5000 and a != 351)  # 351 "China" double-counts mainland, Hong Kong, Macao and Taiwan


def pack(a):
    """{item: [first_year_offset, v, v, ...]} in thousand heads, 3 significant figures; gaps as null."""
    o = {}
    for k, ys in herd[a].items():
        yrs = sorted(y for y in seen[a][k] if QY0 <= y <= QY1)
        if not yrs or max(herd[a][k].get(y, 0) for y in yrs) <= 0:
            continue
        vals = [herd[a][k][y] if y in seen[a][k] else None for y in range(yrs[0], yrs[-1] + 1)]
        o[k] = [yrs[0] - QY0] + [Raw(num(v / 1000)) if v is not None else None for v in vals]
    return o


iso2 = {}
for a, code in m49.items():
    try:
        c = pycountry.countries.get(numeric=code.zfill(3))
        if c:
            iso2[a] = c.alpha_2
    except (KeyError, LookupError):
        pass

areas = [a for a in herd if keep_area(a) and any(QY1 in seen[a][k] for k in seen[a])]

# Food supply (kg/capita/yr) and population, latest year per area.
FBS = {'2731': 'beef', '2732': 'lamb', '2733': 'pork', '2734': 'poultry', '2848': 'milk', '2949': 'eggs', '2911': 'pulses', '2905': 'cereals'}
fbs = defaultdict(lambda: defaultdict(dict))
for r in fao:
    if r['dataset'] != 'FBS' or r['value'] == '':
        continue
    a = int(r['area_code'])
    names.setdefault(a, r['area'])
    k = 'pop' if r['item_code'] == '2501' else FBS[r['item_code']]
    fbs[a][int(r['year'])][k] = float(r['value'])
LU = {'6601': 'land', '6610': 'agri', '6620': 'crop', '6655': 'past'}
lu = defaultdict(lambda: defaultdict(dict))
for r in fao:
    if r['dataset'] != 'LU' or r['value'] == '':
        continue
    lu[int(r['area_code'])][int(r['year'])][LU[r['item_code']]] = float(r['value'])

diet_rows = []
for a in sorted(set(areas) | {x for x in fbs if keep_area(x)}):
    row = {'code': a}
    full = [y for y in fbs.get(a, {}) if all(k in fbs[a][y] for k in list(FBS.values()) + ['pop'])]
    if full:
        y = max(full)
        row.update({'fy': y, **{k: fbs[a][y][k] for k in list(FBS.values()) + ['pop']}})
    lfull = [y for y in lu.get(a, {}) if all(k in lu[a][y] for k in ('land', 'agri'))]
    if lfull:
        y = max(lfull)
        row.update({'ly': y, 'land': lu[a][y]['land'], 'agri': lu[a][y]['agri'], 'crop': lu[a][y].get('crop'), 'past': lu[a][y].get('past')})
        # population for the land year, from the food balances when that year exists there
        if y in fbs.get(a, {}) and 'pop' in fbs[a][y]:
            row['lpop'] = fbs[a][y]['pop']
    if len(row) > 1:
        diet_rows.append(row)
cols = ['code', 'fy'] + list(FBS.values()) + ['pop', 'ly', 'land', 'agri', 'crop', 'past', 'lpop']
with open(os.path.join(OUT, 'diet.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(cols)
    for r in diet_rows:
        w.writerow([r.get(c, '') if c in ('code', 'fy', 'ly') else num(r.get(c), 4) for c in cols])

# Areas listed in the country picker: those with live-animal data in the latest year.
pick = sorted(set(areas) - {5000}, key=lambda a: names[a])
NICE = {'Netherlands (Kingdom of the)': 'Netherlands', 'United Kingdom of Great Britain and Northern Ireland': 'United Kingdom',
        'United States of America': 'United States', 'Russian Federation': 'Russia', 'Iran (Islamic Republic of)': 'Iran',
        'Türkiye': 'Türkiye', 'Republic of Korea': 'South Korea', "Democratic People's Republic of Korea": 'North Korea',
        'Viet Nam': 'Vietnam', 'Bolivia (Plurinational State of)': 'Bolivia', 'Venezuela (Bolivarian Republic of)': 'Venezuela',
        'United Republic of Tanzania': 'Tanzania', 'Syrian Arab Republic': 'Syria', "Lao People's Democratic Republic": 'Laos',
        'Republic of Moldova': 'Moldova', 'China, mainland': 'China (mainland)', 'China, Hong Kong SAR': 'Hong Kong (China)',
        'China, Taiwan Province of': 'Taiwan (China)', 'China, Macao SAR': 'Macao (China)', 'Micronesia (Federated States of)': 'Micronesia',
        'Belgium': 'Belgium', 'Czechia': 'Czechia', 'Democratic Republic of the Congo': 'DR Congo'}
herds = {
    'y0': QY0, 'y1': QY1, 'unit': '1000 heads',
    'world': pack(5000),
    'areas': [{'c': a, 'n': NICE.get(names[a], names[a]), 'i': iso2.get(a, ''), 'h': pack(a)} for a in pick],
}
with open(os.path.join(OUT, 'herds.json'), 'w') as f:
    f.write(dumps(herds))
print('areas', len(pick), 'QCL years', QY0, QY1, 'diet rows', len(diet_rows))

# World land use, 1961 onwards (1000 ha): for the farmland share line in chapter 6.
with open(os.path.join(OUT, 'landuse.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['year', 'land', 'agri', 'crop', 'past'])
    for y in sorted(lu[5000]):
        d = lu[5000][y]
        if all(k in d for k in ('land', 'agri', 'crop', 'past')):
            w.writerow([y] + [num(d[k], 5) for k in ('land', 'agri', 'crop', 'past')])

for fn in sorted(os.listdir(OUT)):
    if fn.endswith(('.csv', '.json')):
        print('%-16s %8d bytes' % (fn, os.path.getsize(os.path.join(OUT, fn))))
