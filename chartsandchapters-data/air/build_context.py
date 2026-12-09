"""Europe/world context and the NL outline for "The Air You Breathe".

Writes into chartsandchapters/air/:
  world_pm25.csv  population-weighted PM2.5 by country, 1998-2024 (SatPM v5-gl-06 via Our World in Data),
                  with the OWID continent of each country
  deaths.csv      premature deaths attributable to PM2.5 by European country, 2005-2023
                  (EEA estimates published by Eurostat, table sdg_11_52): number and rate per 100,000
  nl.json         simplified outline of the European Netherlands (Natural Earth 1:10m admin-0, public domain)

Run with the scratch venv that has pyshp (only needed for nl.json):
  /tmp/claude-0/s/835100779611/scratchpad/venv/bin/python -I build_context.py
"""
import csv, json, math
import pandas as pd

RAW = '/tmp/claude-0/s/835100779611/scratchpad/raw/air'
OUT = '/home/user/arian-shafa.xyz/chartsandchapters/air'

EU_NAMES = {'AL': 'Albania', 'AT': 'Austria', 'BA': 'Bosnia and Herzegovina', 'BE': 'Belgium', 'BG': 'Bulgaria', 'CH': 'Switzerland',
            'CY': 'Cyprus', 'CZ': 'Czechia', 'DE': 'Germany', 'DK': 'Denmark', 'EE': 'Estonia', 'EL': 'Greece', 'ES': 'Spain',
            'EU27_2020': 'EU (27 countries)', 'FI': 'Finland', 'FR': 'France', 'HR': 'Croatia', 'HU': 'Hungary', 'IE': 'Ireland',
            'IS': 'Iceland', 'IT': 'Italy', 'LI': 'Liechtenstein', 'LT': 'Lithuania', 'LU': 'Luxembourg', 'LV': 'Latvia',
            'ME': 'Montenegro', 'MK': 'North Macedonia', 'MT': 'Malta', 'NL': 'Netherlands', 'NO': 'Norway', 'PL': 'Poland',
            'PT': 'Portugal', 'RO': 'Romania', 'RS': 'Serbia', 'SE': 'Sweden', 'SI': 'Slovenia', 'SK': 'Slovakia', 'XK': 'Kosovo'}


def world():
    d = pd.read_csv(RAW + '/owid/outdoor-air-pollution-exposure.csv')
    c = pd.read_csv(RAW + '/owid/continents.csv')[['code', 'owid_region']].dropna().drop_duplicates('code')
    d = d[d.code.notna() & ~d.code.astype(str).str.startswith('OWID')]
    d = d.merge(c, on='code', how='left')
    y0, y1 = int(d.year.min()), int(d.year.max())
    rows = []
    for (ent, code, reg), g in d.groupby(['entity', 'code', 'owid_region']):
        s = g.set_index('year').population_weighted_pm25.reindex(range(y0, y1 + 1))
        rows.append(dict(country=ent, iso3=code, region=reg, y0=y0, pm25=' '.join('' if pd.isna(v) else f'{v:.1f}'.rstrip('0').rstrip('.') for v in s)))
    out = pd.DataFrame(rows).sort_values('country')
    out.to_csv(OUT + '/world_pm25.csv', index=False)
    print('world rows', len(out), 'years', y0, y1, 'regions', out.region.value_counts().to_dict())


def deaths():
    d = pd.read_csv(RAW + '/eurostat/sdg_11_52.csv')
    d = d[(d.airpol == 'PM2_5') & (d.effect == 'PMD')]
    yrs = list(range(int(d.TIME_PERIOD.min()), int(d.TIME_PERIOD.max()) + 1))  # 2006 is not published: stays blank
    rows = []
    for geo, g in d.groupby('geo'):
        nr = g[g.unit == 'NR'].set_index('TIME_PERIOD').OBS_VALUE.reindex(yrs)
        rt = g[g.unit == 'RT'].set_index('TIME_PERIOD').OBS_VALUE.reindex(yrs)
        f = lambda s: ' '.join('' if pd.isna(v) else str(int(round(v))) for v in s)
        rows.append(dict(geo=geo, name=EU_NAMES[geo], y0=yrs[0], deaths=f(nr), rate=f(rt)))
    pd.DataFrame(rows).to_csv(OUT + '/deaths.csv', index=False)
    print('deaths rows', len(rows), 'years', yrs[0], yrs[-1], 'blank years', sorted(set(yrs) - set(d.TIME_PERIOD.unique())))


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    best, idx = -1, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-12
        dist = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0]) / L
        if dist > best:
            best, idx = dist, i
    if best <= tol:
        return [a, b]
    return dp(pts[:idx + 1], tol)[:-1] + dp(pts[idx:], tol)


def outline():
    import shapefile
    r = shapefile.Reader(RAW + '/ne/ne_10m_admin_0_countries.shp', encoding='utf-8')
    f = [i for i, rec in enumerate(r.records()) if rec['ADM0_A3'] == 'NLD'][0]
    shp = r.shape(f)
    parts = list(shp.parts) + [len(shp.points)]
    rings = []
    for a, b in zip(parts[:-1], parts[1:]):
        ring = shp.points[a:b]
        if min(p[1] for p in ring) < 50:  # drop the Caribbean Netherlands
            continue
        # closed ring: split at the point farthest from the start so Douglas-Peucker has a real chord
        far = max(range(len(ring)), key=lambda i: (ring[i][0] - ring[0][0]) ** 2 + (ring[i][1] - ring[0][1]) ** 2)
        s = dp(ring[:far + 1], 0.004)[:-1] + dp(ring[far:], 0.004)
        if len(s) >= 4:
            rings.append([[round(x, 3), round(y, 3)] for x, y in s])
    gj = {'type': 'Feature', 'properties': {'name': 'Netherlands', 'source': 'Natural Earth 1:10m admin-0 countries (public domain), simplified'},
          'geometry': {'type': 'MultiPolygon', 'coordinates': [[r_] for r_ in rings]}}
    json.dump(gj, open(OUT + '/nl.json', 'w'), separators=(',', ':'))
    print('outline rings', len(rings), 'points', sum(len(r_) for r_ in rings))


if __name__ == '__main__':
    world(); deaths()
    try:
        outline()
    except ImportError:
        print('pyshp not installed: nl.json not rebuilt')
