"""Build an approximate 200-nautical-mile zone grid (0.1 degree) from Natural Earth 1:10m countries.

Marine Regions EEZ polygons could not be downloaded from the build machine, so this is a geometric
stand-in: every 0.1-degree cell whose centre lies within 200 nautical miles (370.4 km) of a coast is
assigned to the country (or territory) with the NEAREST coastline vertex. Nearest-coast assignment
approximates the median lines most maritime boundaries follow. Antarctica is excluded (no EEZs under
the Antarctic Treaty). Everything else is "beyond 200 nm" (a proxy for the high seas).

Outputs (in OUT dir):
  zonegrid.npy   int16 array (1800 rows = lat -90..90, 3600 cols = lon -180..180), -1 = beyond 200 nm
  landmask.npy   uint8 array, same shape, 1 = cell centre on land (Natural Earth 1:10m land)
  zones.csv      zone index, code, name, sovereign group, own-code, disputed flag

Usage: python3 -I zones.py <natural-earth-dir> <out-dir>
"""
import sys, os, csv
import numpy as np
import shapefile
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

NE, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
R = 6371.0088
LIMIT_KM = 370.4  # 200 nautical miles

# main unit of each multi-unit sovereign group in Natural Earth
SOV_MAIN = {'GB1': 'GBR', 'CH1': 'CHN', 'FR1': 'FRA', 'NL1': 'NLD', 'DN1': 'DNK', 'US1': 'USA', 'AU1': 'AUS',
            'NZ1': 'NZL', 'FI1': 'FIN', 'IS1': 'ISR', 'KA1': 'KAZ', 'CU1': 'CUB'}
# units folded into another unit's zone
FOLD = {'ALD': 'FIN', 'ESB': 'CYP', 'WSB': 'CYP', 'CYN': 'CYP', 'CNM': 'CYP', 'USG': 'CUB', 'KAB': 'KAZ', 'BRI': 'BRA',
        'SPI': 'CHL', 'KAS': 'IND', 'BRT': 'EGY', 'SOL': 'SOM'}
DISPUTED = {'PGA', 'SCR', 'BJN', 'SER'}  # indeterminate sovereignty in Natural Earth
NAMES = {'PGA': 'Spratly Islands (disputed)', 'SCR': 'Scarborough Reef (disputed)', 'BJN': 'Bajo Nuevo Bank (disputed)',
         'SER': 'Serranilla Bank (disputed)', 'SAH': 'Western Sahara'}


def split(code, lon, lat):
    """Split far-away parts of a few countries into their own zones (sub-code, name)."""
    if code == 'FRA':
        if -55 < lon < -51 and 1 < lat < 7: return 'GUF', 'French Guiana (France)'
        if -62 < lon < -60.9 and 15.8 < lat < 16.6: return 'GLP', 'Guadeloupe (France)'
        if -61.3 < lon < -60.7 and 14.3 < lat < 15: return 'MTQ', 'Martinique (France)'
        if 55 < lon < 56 and -21.5 < lat < -20.7: return 'REU', 'Réunion (France)'
        if 44.8 < lon < 45.5 and -13.2 < lat < -12.5: return 'MYT', 'Mayotte (France)'
    if code == 'NLD' and lon < -50: return 'BES', 'Caribbean Netherlands'
    if code == 'NOR':
        if lat > 73.5 and lon > 0: return 'SJM', 'Svalbard (Norway)'
        if lon < -5 and 70 < lat < 72: return 'JMN', 'Jan Mayen (Norway)'
    if code == 'USA':
        if lon < -150 and lat < 30: return 'HAW', 'Hawaii (US)'
        if (lon < -129 and lat > 50) or lon > 170: return 'ALS', 'Alaska (US)'
    if code == 'PRT':
        if lon < -24 and lat > 36: return 'AZR', 'Azores (Portugal)'
        if -18 < lon < -15.5 and 29.5 < lat < 33.5: return 'MDR', 'Madeira (Portugal)'
    if code == 'ECU' and lon < -85: return 'GAL', 'Galápagos (Ecuador)'
    if code == 'ESP' and lon < -13 and lat < 30: return 'CNR', 'Canary Islands (Spain)'
    return None


r = shapefile.Reader(os.path.join(NE, 'ne_10m_admin_0_countries', 'ne_10m_admin_0_countries.shp'))
fields = [f[0] for f in r.fields[1:]]
zones = {}   # code -> dict
LONG, SOV_OF = {}, {}
for rec0 in r.iterRecords(fields=['ADM0_A3', 'NAME_LONG', 'SOV_A3']):
    LONG[rec0['ADM0_A3']] = rec0['NAME_LONG']; SOV_OF[rec0['ADM0_A3']] = rec0['SOV_A3']
pts, owner = [], []

def zone(code, name, sov, own, disputed=False):
    if code not in zones:
        zones[code] = dict(code=code, name=name, sov=sov, own=own, disputed=int(disputed))
    return code

for sr in r.iterShapeRecords():
    rec = dict(zip(fields, sr.record))
    a3 = rec['ADM0_A3']
    if a3 == 'ATA':
        continue
    a3 = FOLD.get(a3, a3)
    iso = rec['ISO_A3_EH'] if rec['ISO_A3_EH'] not in ('-99', None) else a3
    if rec['ADM0_A3'] in FOLD:
        iso = a3
    sov = rec['SOV_A3']
    name = NAMES.get(a3, LONG.get(a3, a3))
    shp = sr.shape
    parts = list(shp.parts) + [len(shp.points)]
    for i in range(len(parts) - 1):
        ring = shp.points[parts[i]:parts[i + 1]]
        if not ring:
            continue
        lon0 = sum(p[0] for p in ring) / len(ring); lat0 = sum(p[1] for p in ring) / len(ring)
        sp = split(a3, lon0, lat0)
        if sp:
            code = zone(sp[0], sp[1], sov, a3)
        else:
            code = a3
            zone(code, name, sov if rec['ADM0_A3'] not in FOLD else SOV_OF.get(a3, sov), iso, a3 in DISPUTED)
        for (x, y) in ring:
            pts.append((x, y)); owner.append(code)


codes = sorted(zones)
idx = {c: i for i, c in enumerate(codes)}
P = np.array(pts, dtype=np.float64)
O = np.array([idx[c] for c in owner], dtype=np.int16)
print('coast/boundary vertices', len(P), 'zones', len(codes))

def xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=-1)

tree = cKDTree(xyz(P[:, 0], P[:, 1]))
lat_c = -90 + 0.05 + 0.1 * np.arange(1800)
lon_c = -180 + 0.05 + 0.1 * np.arange(3600)
grid = np.full((1800, 3600), -1, dtype=np.int16)
dist = np.zeros((1800, 3600), dtype=np.float32)
chord_lim = 2 * np.sin(LIMIT_KM / R / 2)
for i0 in range(0, 1800, 100):
    la, lo = np.meshgrid(lat_c[i0:i0 + 100], lon_c, indexing='ij')
    q = xyz(lo.ravel(), la.ravel())
    d, j = tree.query(q, k=1, distance_upper_bound=chord_lim * 1.0000001, workers=4)
    ok = np.isfinite(d)
    g = np.full(len(q), -1, dtype=np.int16); g[ok] = O[j[ok]]
    grid[i0:i0 + 100] = g.reshape(la.shape)
    dd = np.full(len(q), np.inf, dtype=np.float32); dd[ok] = (2 * np.arcsin(np.minimum(d[ok] / 2, 1)) * R)
    dist[i0:i0 + 100] = dd.reshape(la.shape)
np.save(os.path.join(OUT, 'zonegrid.npy'), grid)

# land mask by rasterising Natural Earth 1:10m land at 0.1 degree
img = Image.new('L', (3600, 1800), 0)
dr = ImageDraw.Draw(img)
lr = shapefile.Reader(os.path.join(NE, 'ne_10m_land', 'ne_10m_land.shp'))
for shp in lr.iterShapes():
    parts = list(shp.parts) + [len(shp.points)]
    for i in range(len(parts) - 1):
        ring = shp.points[parts[i]:parts[i + 1]]
        if len(ring) < 3:
            continue
        # holes (lakes) are ignored: a lake cell counts as land for the ocean-area share
        dr.polygon([((x + 180) * 10, (90 - y) * 10) for x, y in ring], fill=1)
land = np.array(img, dtype=np.uint8)[::-1]  # flip so row 0 = -90
np.save(os.path.join(OUT, 'landmask.npy'), land)

with open(os.path.join(OUT, 'zones.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['i', 'code', 'name', 'sov', 'own', 'disputed'])
    for c in codes:
        z = zones[c]
        w.writerow([idx[c], c, z['name'], z['sov'], z['own'], z['disputed']])
print('cells in a zone', int((grid >= 0).sum()), 'land cells', int(land.sum()))
