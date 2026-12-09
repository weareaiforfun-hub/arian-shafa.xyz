#!/usr/bin/env python3
"""Build the compact data files for Charts & Chapters story 11, "The Sea at Your Door".

Run with the venv that has netCDF4, numpy, pyshp and shapely:
  python -I build.py RAW_DIR OUT_DIR

Inputs (RAW_DIR, fetched by fetch.sh):
  location_list.lst                 AR6 location list (name, PSMSL id, lat, lon)
  nc/total_ssp{126,245,585}.nc      AR6 regional total, medium confidence (with vertical land motion)
  nc/novlm_ssp{126,245,585}.nc      AR6 regional total, medium confidence, no vertical land motion
  nc/vlm_ssp245.nc                  AR6 regional vertical land motion component (scenario-independent)
  global/total_ssp{...}.nc          AR6 global mean, medium confidence
  owid_sea_level.csv                OWID grapher "sea-level" (NOAA Climate.gov: Church & White 2011 + UHSLC)
  ne/ne_10m_admin_0_countries.zip   Natural Earth countries (to name the country of each gauge)
  ne/ne_110m_land.zip               Natural Earth land (background map)
Outputs (OUT_DIR):
  gauges.csv  proj.csv  global.csv  observed.csv  land.json
"""
import csv
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
import netCDF4 as nc
import shapefile
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

RAW, OUT = sys.argv[1], sys.argv[2]
SSPS = ['ssp126', 'ssp245', 'ssp585']
SCODE = {'ssp126': '1', 'ssp245': '2', 'ssp585': '5'}
QS = (0.167, 0.5, 0.833)          # AR6 "likely" range: 17th-83rd percentile
SMALL = {'van', 'de', 'den', 'der', 'la', 'le', 'les', 'du', 'des', 'del', 'di', 'da', 'do', 'dos', 'das', 'el', 'en', 'of', 'and', 'am', 'im', 'on', 'sur', 'aan', 'y', 'e', 'st'}


def nice_name(raw):
    """HOEK_VAN_HOLLAND -> Hoek van Holland ; CUXHAVEN_2 -> Cuxhaven 2 ; ST._JOHN'S -> St. John's"""
    s = raw.replace('_', ' ').strip()
    words = s.split(' ')
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if i > 0 and lw in SMALL - {'st'}:
            out.append(lw)
            continue
        # capitalise each part of hyphenated / apostrophe words
        parts = []
        for part in lw.split('-'):
            sub = part.split("'")
            sub = [x[:1].upper() + x[1:] if (j == 0 or len(x) > 1) else x for j, x in enumerate(sub)]
            parts.append("'".join(sub))
        w2 = '-'.join(parts)
        # roman numerals and short codes stay upper case
        if lw in {'ii', 'iii', 'iv', 'vi', 'vii', 'viii', 'ix', 'xi', 'usa', 'uk', 'nsw', 'b', 'c', 'a'}:
            w2 = w.upper()
        out.append(w2)
    name = ' '.join(out)
    # Dutch IJ digraph (IJmuiden, IJsselmeer)
    return ' '.join('IJ' + w[2:] if w.startswith('Ij') else w for w in name.split(' '))


def qidx(qarr):
    return [int(np.argmin(np.abs(qarr - q))) for q in QS]


# ---------------- locations ----------------
names = {}
for line in open(os.path.join(RAW, 'location_list.lst'), encoding='utf-8', errors='replace'):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 4 and p[1].lstrip('-').isdigit() and int(p[1]) < 1000000:
        names[int(p[1])] = p[0]

ref = nc.Dataset(os.path.join(RAW, 'nc', 'total_ssp245.nc'))
ids = ref['locations'][:].astype(int)
TG = np.where(ids < 1000000)[0]
lat = ref['lat'][:]
lon = ref['lon'][:]
years = [int(y) for y in ref['years'][:]]
assert years == list(range(2020, 2160, 10)), years

# ---------------- projections ----------------
proj = {}   # (id, s, v) -> 3 x 14 ints
for s in SSPS:
    for v, fn in (('t', 'total_%s.nc' % s), ('n', 'novlm_%s.nc' % s)):
        d = nc.Dataset(os.path.join(RAW, 'nc', fn))
        assert list(d['locations'][:].astype(int)) == list(ids)
        qi = qidx(d['quantiles'][:])
        arr = d['sea_level_change'][qi, :, :][:, :, TG]   # 3 x 14 x nTG (masked)
        for j, li in enumerate(TG):
            a = arr[:, :, j]
            if np.ma.is_masked(a) and a.mask.any():
                continue
            proj[(int(ids[li]), SCODE[s], v)] = np.asarray(a).astype(int).tolist()
        d.close()

ok_ids = sorted({k[0] for k in proj if all((k[0], SCODE[s], v) in proj for s in SSPS for v in 'tn')})
print('gauges with complete projections:', len(ok_ids), 'of', len(TG))

# vertical land motion component (same for every scenario)
vlm = {}
vf = os.path.join(RAW, 'nc', 'vlm_ssp245.nc')
if os.path.exists(vf):
    d = nc.Dataset(vf)
    vids = d['locations'][:].astype(int)
    vpos = {int(x): i for i, x in enumerate(vids)}
    qi = qidx(d['quantiles'][:])
    vy = [int(y) for y in d['years'][:]]
    yi = vy.index(2100)
    sel = [vpos[i] for i in ok_ids]
    a = d['sea_level_change'][qi, yi, :][:, sel]
    for j, i in enumerate(ok_ids):
        col = a[:, j]
        if not (np.ma.is_masked(col) and col.mask.any()):
            vlm[i] = [int(x) for x in col]
    d.close()

# ---------------- countries ----------------
with zipfile.ZipFile(os.path.join(RAW, 'ne', 'ne_10m_admin_0_countries.zip')) as z:
    shp = [n for n in z.namelist() if n.endswith('.shp')][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(shp + '.shp')), dbf=io.BytesIO(z.read(shp + '.dbf')), shx=io.BytesIO(z.read(shp + '.shx')), encoding='utf-8')
    fields = [f[0] for f in r.fields[1:]]
    polys, cnames = [], []
    for sr in r.iterShapeRecords():
        rec = dict(zip(fields, sr.record))
        g = shape(sr.shape.__geo_interface__)
        if g.is_empty:
            continue
        polys.append(g)
        cnames.append(rec.get('NAME_EN') or rec.get('NAME'))
tree = STRtree(polys)


def country_of(la, lo):
    p = Point(lo, la)
    hits = tree.query(p, predicate='intersects')
    if len(hits):
        return cnames[int(hits[0])], 0.0
    k = int(tree.nearest(p))
    return cnames[k], polys[k].distance(p)


FIX = {'United States of America': 'United States', "People's Republic of China": 'China', 'Republic of China': 'Taiwan',
       'The Bahamas': 'Bahamas', 'Federated States of Micronesia': 'Micronesia', 'Kingdom of the Netherlands': 'Netherlands'}

rows = []
far = []
for li in TG:
    i = int(ids[li])
    if i not in ok_ids:
        continue
    la, lo = float(lat[li]), float(lon[li])
    lo = ((lo + 180) % 360) - 180
    c, dist = country_of(la, lo)
    c = FIX.get(c, c)
    if dist > 1.0:
        far.append((i, names[i], c, round(dist, 2)))
    v = vlm.get(i)
    rows.append([i, nice_name(names[i]), c, round(la, 2), round(lo, 2)] + (v if v else ['', '', '']))
print('gauges more than 1 degree from the nearest country polygon (country still assigned):', far)

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'gauges.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 'name', 'country', 'lat', 'lon', 'vlm17', 'vlm50', 'vlm83'])
    w.writerows(sorted(rows, key=lambda r: r[0]))

with open(os.path.join(OUT, 'proj.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 's', 'v', 'q17', 'q50', 'q83'])
    for i in ok_ids:
        for s in SSPS:
            for v in 'tn':
                a = proj[(i, SCODE[s], v)]
                w.writerow([i, SCODE[s], v] + [' '.join(str(x) for x in a[k]) for k in range(3)])

# ---------------- AR6 global mean ----------------
with open(os.path.join(OUT, 'global.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['s', 'year', 'q17', 'q50', 'q83'])
    for s in SSPS:
        d = nc.Dataset(os.path.join(RAW, 'global', 'total_%s.nc' % s))
        qi = qidx(d['quantiles'][:].astype(float))
        a = d['sea_level_change'][qi, :, 0]
        for k, y in enumerate(d['years'][:]):
            w.writerow([SCODE[s], int(y)] + [int(a[j, k]) for j in range(3)])

# ---------------- AR6 sea-level milestones (p-box 1f, the one AR6 uses for milestone timing) ----------------
# exceedance_years(site, quantile, height): the year a height (mm, relative to 1995-2014) is exceeded,
# at the 17th / 50th / 83rd percentile of the timing distribution. 2300 means "2300 or later".
HEIGHTS = (250, 500, 1000)
msrows = []
for s in SSPS:
    for scope, fn in (('regional', 'pb_1f_%s_milestone_figuredata.nc' % s), ('global', 'pb_1f_%s_milestone_figuredata.nc' % s)):
        path = os.path.join(RAW, 'ms', 'milestones', scope, fn)
        d = nc.Dataset(path)
        hs = [int(h) for h in d['heights'][:]]
        qq = d['quantiles'][:].astype(float)
        qi = [int(np.argmin(np.abs(qq - q))) for q in (0.17, 0.5, 0.83)]
        hi = [hs.index(h) for h in HEIGHTS]
        e = d['exceedance_years']
        if scope == 'global':
            a = e[0, :, :]
            msrows.append([0, SCODE[s]] + [int(a[q, h]) for h in hi for q in qi])
        else:
            sites = d['sites'][:].astype(int)
            pos = {int(x): i for i, x in enumerate(sites)}
            sel = [pos[i] for i in ok_ids]
            a = e[sel, :, :]
            for j, i in enumerate(ok_ids):
                msrows.append([i, SCODE[s]] + [int(a[j, q, h]) for h in hi for q in qi])
        d.close()
with open(os.path.join(OUT, 'ms.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['id', 's'] + ['h%d_%s' % (h, q) for h in HEIGHTS for q in ('q17', 'q50', 'q83')])
    w.writerows(sorted(msrows, key=lambda r: (r[0], r[1])))

# ---------------- observed global mean sea level (OWID / NOAA Climate.gov) ----------------
with open(os.path.join(RAW, 'owid_sea_level.csv'), encoding='utf-8') as f, open(os.path.join(OUT, 'observed.csv'), 'w', newline='', encoding='utf-8') as g:
    w = csv.writer(g, lineterminator='\n')
    w.writerow(['t', 'cw', 'uh', 'avg'])
    for r in csv.DictReader(f):
        if r['entity'] != 'World':
            continue
        y, q = r['quarter'].split('-Q')
        t = int(y) + (int(q) - 0.5) / 4   # middle of the quarter
        fmt = lambda x: '' if x == '' else str(int(round(float(x))))
        w.writerow([t, fmt(r['sea_level_church_and_white_2011']), fmt(r['sea_level_uhslc']), fmt(r['sea_level_average'])])

# ---------------- background land (Natural Earth 1:110m) ----------------
with zipfile.ZipFile(os.path.join(RAW, 'ne', 'ne_110m_land.zip')) as z:
    shp = [n for n in z.namelist() if n.endswith('.shp')][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(shp + '.shp')), dbf=io.BytesIO(z.read(shp + '.dbf')), shx=io.BytesIO(z.read(shp + '.shx')))
    polys = []
    for sh in r.shapes():
        gi = sh.__geo_interface__
        cs = gi['coordinates'] if gi['type'] == 'MultiPolygon' else [gi['coordinates']]
        for poly in cs:
            rings = []
            for ring in poly:
                pts = [[round(x, 1), round(y, 1)] for x, y in ring]
                ded = [pts[0]] + [p for a, p in zip(pts, pts[1:]) if p != a]
                if len(ded) >= 4:
                    rings.append(ded)
            if rings:
                polys.append(rings)
geo = {'type': 'Feature', 'properties': {'source': 'Natural Earth 1:110m land, public domain'}, 'geometry': {'type': 'MultiPolygon', 'coordinates': polys}}
with open(os.path.join(OUT, 'land.json'), 'w', encoding='utf-8') as f:
    json.dump(geo, f, separators=(',', ':'))

for fn in ('gauges.csv', 'proj.csv', 'global.csv', 'ms.csv', 'observed.csv', 'land.json'):
    print(fn, os.path.getsize(os.path.join(OUT, fn)))
