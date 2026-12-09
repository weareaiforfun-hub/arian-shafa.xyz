"""Turn the intermediate aggregates into the small files the story ships.

Usage: python3 -I build.py <work-dir> <natural-earth-dir> <fishing-vessels-v3.csv> <out-dir>
Needs: zones.py output (zonegrid.npy, landmask.npy, zones.csv), aggregate.py output for 2012-2024,
       trawlers.py output (trawl-2024.csv.gz, trawl-years.csv).
"""
import sys, os, json, math
import numpy as np
import pandas as pd
import shapefile
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

WORK, NE, VES, OUT = sys.argv[1:5]
YEARS = list(range(2012, 2025))
GEARS = ['trawl', 'longline', 'seine', 'squid', 'fixed', 'other']
EU = {'AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA', 'LVA', 'LTU', 'LUX', 'MLT',
      'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE'}
SOV_MAIN = {'GB1': 'GBR', 'CH1': 'CHN', 'FR1': 'FRA', 'NL1': 'NLD', 'DN1': 'DNK', 'US1': 'USA', 'AU1': 'AUS',
            'NZ1': 'NZL', 'FI1': 'FIN', 'IS1': 'ISR', 'KA1': 'KAZ', 'CU1': 'CUB'}
NAME_FIX = {'KOR': 'South Korea', 'PRK': 'North Korea', 'RUS': 'Russia', 'TWN': 'Taiwan', 'VNM': 'Vietnam', 'FSM': 'Micronesia',
            'CPV': 'Cabo Verde', 'LAO': 'Laos', 'IRN': 'Iran', 'SYR': 'Syria', 'TZA': 'Tanzania', 'COD': 'DR Congo', 'COG': 'Congo',
            'FLK': 'Falkland Islands', 'FRO': 'Faroe Islands', 'GBR': 'United Kingdom', 'USA': 'United States', 'VCT': 'St Vincent and the Grenadines',
            'KNA': 'St Kitts and Nevis', 'STP': 'São Tomé and Príncipe', 'ATF': 'French Southern Lands', 'TCA': 'Turks and Caicos Islands',
            'BES': 'Caribbean Netherlands', 'REU': 'Réunion', 'GLP': 'Guadeloupe', 'GUF': 'French Guiana', 'MTQ': 'Martinique',
            'CCK': 'Cocos (Keeling) Islands', 'CXR': 'Christmas Island', 'MYT': 'Mayotte', 'SJM': 'Svalbard', 'BRN': 'Brunei', 'LCA': 'St Lucia',
            'SGS': 'South Georgia and the South Sandwich Islands', 'HMD': 'Heard and McDonald Islands', 'IOT': 'British Indian Ocean Territory',
            'UMI': 'US Minor Outlying Islands', 'VGB': 'British Virgin Islands', 'VIR': 'US Virgin Islands', 'MNP': 'Northern Mariana Islands',
            'SHN': 'St Helena, Ascension and Tristan da Cunha', 'SPM': 'St Pierre and Miquelon', 'WLF': 'Wallis and Futuna', 'PYF': 'French Polynesia',
            'NCL': 'New Caledonia', 'BLM': 'St Barthélemy', 'MAF': 'St Martin (French part)', 'SXM': 'Sint Maarten', 'CUW': 'Curaçao',
            'IOA': 'Christmas and Cocos Islands (Australia)', 'CSI': 'Coral Sea Islands (Australia)', 'ATC': 'Ashmore and Cartier Islands (Australia)',
            'CLP': 'Clipperton Island (France)', 'CYP': 'Cyprus', 'MKD': 'North Macedonia', 'CZE': 'Czechia', 'SWZ': 'Eswatini', 'GMB': 'Gambia',
            'BHS': 'Bahamas', 'MDA': 'Moldova', 'TLS': 'Timor-Leste', 'PSE': 'Palestine', 'PSX': 'Palestine', 'CIV': "Côte d'Ivoire",
            'XCN': 'Unknown flag (mostly in Chinese waters)', 'UNK': 'Other unknown flags', 'ESH': 'Western Sahara', 'SAH': 'Western Sahara',
            'ASM': 'American Samoa', 'GUM': 'Guam', 'PRI': 'Puerto Rico', 'HKG': 'Hong Kong', 'MAC': 'Macao', 'NIU': 'Niue', 'COK': 'Cook Islands'}
LO, HI = -1.0, 6.5
STEP = (HI - LO) / 90
A = [chr(c) for c in range(35, 127) if c != 92]   # 91 JSON-safe characters
assert len(A) == 91
os.makedirs(OUT, exist_ok=True)


def canon(f):
    f = str(f)
    if f == 'UNKNOWN-CHN': return 'XCN'
    if f.startswith('UNKNOWN') or f in ('UNK', '', 'nan', 'None'): return 'UNK'
    return f


def varint(n, out):
    while True:
        d = n % 45; n //= 45
        if n: out.append(A[45 + d])
        else:
            out.append(A[d]); return


def enc_idx(idx, N=None):
    """Indices (sorted, unique) -> ('d', deltas) or ('b', bitmap over N), whichever is shorter."""
    out, prev = [], -1
    for i in idx:
        varint(int(i) - prev - 1, out); prev = int(i)
    d = ''.join(out)
    if N:
        bits = np.zeros(((N + 5) // 6) * 6, dtype=np.uint8); bits[np.asarray(idx, dtype=np.int64)] = 1
        b = ''.join(A[int(v)] for v in (bits.reshape(-1, 6) * (1 << np.arange(6))).sum(1))
        if len(b) < len(d): return 'b', b
    return 'd', d


def enc_val(v):
    lv = np.clip(np.rint((np.log10(np.maximum(v, 1e-9)) - LO) / STEP), 0, 90).astype(int)
    return ''.join(A[x] for x in lv)


# ---------- names ----------
r = shapefile.Reader(os.path.join(NE, 'ne_10m_admin_0_countries', 'ne_10m_admin_0_countries.shp'))
NAMES = {}
for rec in r.iterRecords(fields=['ADM0_A3', 'ISO_A3_EH', 'NAME_LONG']):
    for k in (rec['ISO_A3_EH'], rec['ADM0_A3']):
        if k and k != '-99' and k not in NAMES: NAMES[k] = rec['NAME_LONG']
NAMES.update(NAME_FIX)

# ---------- zones ----------
Z = pd.read_csv(os.path.join(WORK, 'zones.csv'), keep_default_na=False)
G = np.load(os.path.join(WORK, 'zonegrid.npy')); land = np.load(os.path.join(WORK, 'landmask.npy'))
lat01 = -90 + 0.05 + 0.1 * np.arange(1800)
cellkm2 = (111.195 * 0.1) ** 2 * np.cos(np.radians(lat01))[:, None] * np.ones((1, 3600))
ocean = land == 0
area = np.bincount((G[ocean] + 1).ravel(), weights=cellkm2[ocean].ravel(), minlength=len(Z) + 1)
Z['area'] = np.rint(area[1:] / 1000).astype(int)    # thousand km2 of sea within the zone
Z['ownmain'] = [SOV_MAIN.get(s, '') for s in Z.sov]
for c in Z.code:
    if c not in NAMES: NAMES[c] = Z.loc[Z.code == c, 'name'].iloc[0]
for _, z in Z.iterrows():
    if z.code in ('GUF', 'GLP', 'MTQ', 'REU', 'MYT', 'BES', 'SJM', 'JMN', 'HAW', 'ALS', 'AZR', 'MDR', 'GAL', 'CNR', 'PGA', 'SCR', 'BJN', 'SER'):
        NAMES['Z_' + z.code] = z['name']
OWN = {int(z.i): (z.own, z.ownmain) for _, z in Z.iterrows()}


def is_own(flag, zone):
    if zone < 0 or flag in ('XCN', 'UNK'): return False
    o, m = OWN[zone]
    return flag == o or flag == m


def is_eu(zone):
    return zone >= 0 and OWN[zone][0] in EU

# ---------- per-year tables ----------
zfg = []
for y in YEARS:
    d = pd.read_csv(os.path.join(WORK, f'agg-{y}-zfg.csv.gz'), keep_default_na=False)
    d['flag'] = d.flag.map(canon); d['year'] = y
    zfg.append(d.groupby(['year', 'zone', 'flag', 'gear']).fh.sum().reset_index())
zfg = pd.concat(zfg, ignore_index=True)
zfg['zone'] = zfg.zone.astype(int)
zf = zfg.groupby(['year', 'zone', 'flag']).fh.sum().reset_index()
zf['cat'] = ['hs' if z < 0 else ('own' if is_own(f, z) else 'for') for f, z in zip(zf.flag, zf.zone)]

# vessel counts per flag and year (MMSI with any apparent fishing that year)
v = pd.read_csv(VES, low_memory=False, usecols=['mmsi', 'year', 'flag_gfw', 'fishing_hours'])
v = v[v.fishing_hours > 0]
v['flag'] = v.flag_gfw.map(canon)
ves = v.groupby(['flag', 'year']).mmsi.nunique()

# flags.csv
tot = zf.groupby(['flag', 'year']).fh.sum()
cat = zf.groupby(['flag', 'year', 'cat']).fh.sum().unstack(fill_value=0)
gear = zfg.groupby(['flag', 'year', 'gear']).fh.sum().unstack(fill_value=0)
keep = tot.groupby('flag').max()
keep = sorted(keep[keep >= 2000].index)
rows = []
for f in keep:
    for y in YEARS:
        if (f, y) not in tot.index: continue
        c = cat.loc[(f, y)] if (f, y) in cat.index else {}
        g = gear.loc[(f, y)]
        rows.append([f, y, round(tot[(f, y)]), round(c.get('own', 0)), round(c.get('for', 0)), round(c.get('hs', 0)),
                     int(ves.get((f, y), 0))] + [round(g.get(k, 0)) for k in GEARS])
F = pd.DataFrame(rows, columns=['f', 'y', 'tot', 'own', 'for', 'hs', 'ves'] + ['g_' + k for k in GEARS])
# flags below the threshold are summed into one row per year so totals still add up
small = tot[~tot.index.get_level_values(0).isin(keep)].groupby('year').sum()
ves_small = ves[~ves.index.get_level_values(0).isin(keep)].groupby('year').sum()
cs = cat[~cat.index.get_level_values(0).isin(keep)].groupby('year').sum()
gs = gear[~gear.index.get_level_values(0).isin(keep)].groupby('year').sum()
for y in YEARS:
    rows.append(['OTH', y, round(small.get(y, 0)), round(cs.loc[y].get('own', 0)), round(cs.loc[y].get('for', 0)), round(cs.loc[y].get('hs', 0)),
                 int(ves_small.get(y, 0))] + [round(gs.loc[y].get(k, 0)) for k in GEARS])
NAMES['OTH'] = 'Other small flags'
F = pd.DataFrame(rows, columns=F.columns)
F.to_csv(os.path.join(OUT, 'flags.csv'), index=False)

# zones.csv with yearly totals
zt = zf[zf.zone >= 0].groupby(['zone', 'year']).fh.sum().unstack(fill_value=0).reindex(columns=YEARS, fill_value=0)
hs = zf[zf.zone < 0].groupby('year').fh.sum().reindex(YEARS, fill_value=0)
zrows = []
for _, z in Z.iterrows():
    t = zt.loc[z.i] if z.i in zt.index else pd.Series(0, index=YEARS)
    if t.sum() == 0 and z.area < 1: continue
    zrows.append([int(z.i), z.code, z.own, z.ownmain, int(z.disputed), int(z.area)] + [round(x) for x in t.values])
hs_area = round(float(cellkm2[ocean & (G < 0)].sum()) / 1000)
zrows.append([-1, 'HS', '', '', 0, hs_area] + [round(x) for x in hs.values])
NAMES['HS'] = 'Beyond 200 nautical miles (high seas)'
ZO = pd.DataFrame(zrows, columns=['i', 'code', 'own', 'main', 'disp', 'area'] + ['t' + str(y)[2:] for y in YEARS])
ZO.to_csv(os.path.join(OUT, 'zones.csv'), index=False)

# pairs.csv: each zone's 10 biggest flags, and each kept flag's 10 biggest zones (incl. beyond 200 nm), every year
pt = zf.groupby(['zone', 'flag', 'year']).fh.sum().unstack(fill_value=0).reindex(columns=YEARS, fill_value=0)
pt['sum'] = pt.sum(axis=1)
sel = set()
for z, d in pt.groupby(level=0):
    for idx in d['sum'].sort_values(ascending=False).head(10).index: sel.add(idx)
for f, d in pt.groupby(level=1):
    if f not in keep and f not in ('XCN', 'UNK'): continue
    for idx in d['sum'].sort_values(ascending=False).head(10).index: sel.add(idx)
P = pt.loc[sorted(sel)].drop(columns='sum')
P = P[P.sum(axis=1) >= 50]
with open(os.path.join(OUT, 'pairs.csv'), 'w') as fh:
    fh.write('z,f,' + ','.join('h' + str(y)[2:] for y in YEARS) + '\n')
    for (z, f), row in P.iterrows():
        fh.write(f'{z},{f},' + ','.join(str(int(round(x))) if x >= 0.5 else '' for x in row.values) + '\n')

# ---------- map.json ----------
grids = {}
for y in YEARS:
    g05 = np.load(os.path.join(WORK, f'agg-{y}.npz'))['grid05']
    grids[y] = g05.reshape(6, 180, 2, 360, 2).sum(axis=(2, 4))   # 1-degree
anyc = np.zeros((180, 360), dtype=bool)
for y in YEARS: anyc |= grids[y].sum(0) > 0
C = np.flatnonzero(anyc.ravel())
N = len(C)
pos = -np.ones(180 * 360, dtype=np.int64); pos[C] = np.arange(N)
layers = {}
for y in YEARS:
    layers[y] = {}
    for gi, g in enumerate(GEARS):
        flat = grids[y][gi].ravel()[C]
        nz = np.flatnonzero(flat > 0)
        mode, s = enc_idx(nz, N)
        layers[y][g] = [mode, s, enc_val(flat[nz])]
# 1-degree zone raster: most common zone among the cell's sea sub-cells; land-only cells get code len(Z)+1
Gm = (G + 1).astype(np.int64); Gm[~ocean] = len(Z) + 1
cells = np.arange(1800 * 3600).reshape(1800, 3600)
cid = ((np.arange(1800) // 10)[:, None] * 360 + (np.arange(3600) // 10)[None, :])
K = len(Z) + 2
cnt = np.bincount((cid * K + Gm).ravel(), minlength=64800 * K).reshape(64800, K)
sea = cnt[:, :K - 1]
zr = np.where(sea.sum(1) > 0, sea.argmax(1), K - 1)   # 0 = beyond 200 nm, i+1 = zone i, K-1 = land
runs, prev, n = [], None, 0
for vv in zr:
    if vv == prev: n += 1
    else:
        if prev is not None: runs.append((prev, n))
        prev, n = vv, 1
runs.append((prev, n))
out = []
for vv, n in runs:
    varint(int(vv), out); varint(n - 1, out)
mp = {'lo': LO, 'step': STEP, 'years': YEARS, 'gears': GEARS, 'n': int(N), 'cells': enc_idx(C)[1], 'land': int(K - 1),
      'zr': ''.join(out), 'layers': {str(y): layers[y] for y in YEARS}}
with open(os.path.join(OUT, 'map.json'), 'w') as fh: json.dump(mp, fh, separators=(',', ':'))

# ---------- flagmap.json (latest year, 1 degree, every named flag kept in flags.csv) ----------
d = pd.read_csv(os.path.join(WORK, 'agg-2024-fc1.csv.gz'), keep_default_na=False)
d['flag'] = d.flag.map(canon)
d = d.groupby(['flag', 'cell1']).fh.sum().reset_index()
top = d.groupby('flag').fh.sum().sort_values(ascending=False)
top = [f for f in top.index if f in keep and f not in ('UNK', 'XCN', 'OTH')]
fm = {'year': 2024, 'flags': {}}
for f in top:
    s = d[d.flag == f].sort_values('cell1')
    fm['flags'][f] = [enc_idx(s.cell1.values)[1], enc_val(s.fh.values)]
with open(os.path.join(OUT, 'flagmap.json'), 'w') as fh: json.dump(fm, fh, separators=(',', ':'))

# ---------- trawl.json ----------
t = pd.read_csv(os.path.join(WORK, 'trawl-2024.csv.gz'))
ty = pd.read_csv(os.path.join(WORK, 'trawl-years.csv'))
tj = {'year': 2024, 'groups': {}}
vt = pd.read_csv(VES, low_memory=False, usecols=['mmsi', 'year', 'flag_gfw', 'vessel_class_gfw', 'length_m_gfw'])
vt = vt[(vt.year == 2024) & (vt.vessel_class_gfw == 'trawlers')]
GSEL = {'eu80': vt.flag_gfw.isin(EU) & (vt.length_m_gfw >= 80), 'nld80': (vt.flag_gfw == 'NLD') & (vt.length_m_gfw >= 80),
        'all100': vt.length_m_gfw >= 100}
NLDT = vt[vt.flag_gfw == 'NLD']
tj['nld'] = {'trawlers': int(NLDT.mmsi.nunique()), 'n100': int((NLDT.length_m_gfw >= 100).sum()), 'maxlen': round(float(NLDT.length_m_gfw.max()))}
for g, d in t.groupby('group'):
    months = []
    for m in range(1, 13):
        s = d[d.month == m].groupby('cell1').fishing_hours.sum().sort_index()
        months.append([enc_idx(s.index.values)[1], enc_val(s.values), round(float(s.sum()))])
    zz = d.groupby('zone').fishing_hours.sum().sort_values(ascending=False)
    eu = float(sum(h for z, h in zz.items() if is_eu(int(z))))
    yy = ty[ty.group == g].sort_values('year')
    gv = vt[GSEL[g]]
    fl = gv.flag_gfw.value_counts()
    tj['groups'][g] = {'n': int(gv.mmsi.nunique()), 'flags': [[k, int(c)] for k, c in fl.items()], 'medlen': round(float(gv.length_m_gfw.median())),
                       'months': months, 'zones': [[int(z), round(float(h))] for z, h in zz.items()],
                       'eu': round(eu), 'tot': round(float(zz.sum())),
                       'years': [[int(a), int(b), int(c)] for a, b, c in zip(yy.year, yy.vessels, yy.fishing_hours)]}
with open(os.path.join(OUT, 'trawl.json'), 'w') as fh: json.dump(tj, fh, separators=(',', ':'))

# ---------- land.json (Natural Earth 1:50m land, simplified) ----------
lr = shapefile.Reader(os.path.join(NE, 'ne_50m_land', 'ne_50m_land.shp'))
rings = []
for shp in lr.iterShapes():
    parts = list(shp.parts) + [len(shp.points)]
    for i in range(len(parts) - 1):
        ring = shp.points[parts[i]:parts[i + 1]]
        if len(ring) < 4: continue
        p = Polygon(ring)
        if not p.is_valid: p = p.buffer(0)
        p = orient(p, sign=-1.0) if p.geom_type == 'Polygon' else p
        if p.area < 0.03: continue
        q = p.simplify(0.08, preserve_topology=True)
        geoms = getattr(q, 'geoms', [q])
        for gg in geoms:
            if gg.is_empty: continue
            xy = list(gg.exterior.coords)
            if len(xy) < 4: continue
            flat = []
            for x, yv in xy:
                x, yv = round(x, 1), round(yv, 1)
                if len(flat) >= 2 and flat[-2] == x and flat[-1] == yv: continue
                flat += [int(x) if x == int(x) else x, int(yv) if yv == int(yv) else yv]
            rings.append(flat)
with open(os.path.join(OUT, 'land.json'), 'w') as fh: json.dump(rings, fh, separators=(',', ':'))

# ---------- meta.json ----------
oc05 = ocean.reshape(360, 5, 720, 5).mean(axis=(1, 3)) > 0.5
lat05 = -90 + 0.25 + 0.5 * np.arange(360)
w05 = np.cos(np.radians(lat05))[:, None] * np.ones((1, 720))
w01 = np.cos(np.radians(lat01))[:, None] * np.ones((1, 3600))
meta = {'ocean05': {}, 'ocean01': {}, 'total': {}, 'hs': {}, 'flags': {}, 'built': '2026-12-09'}
for y in YEARS:
    a = np.load(os.path.join(WORK, f'agg-{y}.npz'))
    g = a['grid05'].sum(0)
    meta['ocean05'][y] = round(100 * float((w05 * ((g > 0) & oc05)).sum() / (w05 * oc05).sum()), 1)
    meta['ocean01'][y] = round(100 * float((w01 * (a['seen01'] & ocean)).sum() / (w01 * ocean).sum()), 1)
    yz = zf[zf.year == y]
    meta['total'][y] = round(float(yz.fh.sum()))
    meta['hs'][y] = round(float(yz[yz.zone < 0].fh.sum()))
    meta['flags'][y] = int(yz[~yz.flag.isin(['XCN', 'UNK'])].flag.nunique())
    gz = zfg[zfg.year == y]
    meta.setdefault('gear', {})[y] = {g: round(float(gz[gz.gear == g].fh.sum())) for g in GEARS}
    meta.setdefault('hsg', {})[y] = {g: round(float(gz[(gz.gear == g) & (gz.zone < 0)].fh.sum())) for g in GEARS}
names = {k: NAMES[k] for k in sorted(set(F.f) | set(ZO.code) | set(P.index.get_level_values(1)) | {'HS', 'OTH'}) if k in NAMES}
for k in list(NAMES):
    if k.startswith('Z_'): names[k] = NAMES[k]
missing = sorted((set(F.f) | set(ZO.code) | set(P.index.get_level_values(1))) - set(names))
meta['names'] = names
with open(os.path.join(OUT, 'meta.json'), 'w') as fh: json.dump(meta, fh, separators=(',', ':'), ensure_ascii=False)
print('missing names', missing)
for fn in sorted(os.listdir(OUT)):
    print(fn, os.path.getsize(os.path.join(OUT, fn)))
