"""Stream every city's ways.geojson + relations.geojson from raw.githubusercontent.com, keep a compact
intermediate per city (people details + lightly simplified geometry for every street name), delete the raw geojson.

Usage: python3 -I 03_extract.py RAW_DIR [repo ...]
  RAW_DIR must contain cities.json (from 01_list_cities.py). Output: RAW_DIR/inter/<repo>.json
"""
import json, os, sys, urllib.request, collections, time
from shapely.geometry import LineString, MultiLineString
from shapely.ops import linemerge

RAW = sys.argv[1]
ONLY = set(sys.argv[2:])
os.makedirs(os.path.join(RAW, 'inter'), exist_ok=True)
os.makedirs(os.path.join(RAW, 'tmp'), exist_ok=True)
cities = json.load(open(os.path.join(RAW, 'cities.json'), encoding='utf-8'))
BASE = 'https://raw.githubusercontent.com/EqualStreetNames/{repo}/{br}/data/{f}'


def fetch(url, dest):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=300) as r, open(dest, 'wb') as out:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    out.write(b)
            return True
        except Exception as e:  # network hiccup: retry
            if getattr(e, 'code', None) == 404:
                return False
            time.sleep(3 + attempt * 5)
    raise RuntimeError('failed ' + url)


def pick(d, pref=('en',)):
    """Pick a label/description: English first, else the first language present."""
    if not d:
        return None
    for k in pref:
        if k in d and d[k].get('value'):
            return d[k]['value']
    for v in d.values():
        if v.get('value'):
            return v['value']
    return None


def person(d):
    return {
        'q': d.get('wikidata'), 'g': d.get('gender'), 'p': d.get('person'),
        'l': pick(d.get('labels')), 'ld': {k: v.get('value') for k, v in (d.get('labels') or {}).items()},
        'de': pick(d.get('descriptions')), 'den': ((d.get('descriptions') or {}).get('en') or {}).get('value'),
        'b': d.get('birth'), 'x': d.get('death'),
        'wp': sorted((d.get('sitelinks') or {}).keys()),
    }


def lines_of(geom):
    if not geom:
        return []
    t, c = geom['type'], geom['coordinates']
    if t == 'LineString':
        return [c]
    if t == 'MultiLineString':
        return c
    if t == 'Polygon':
        return [c[0]]
    if t == 'MultiPolygon':
        return [p[0] for p in c]
    return []


for city in cities:
    repo = city['repo']
    if ONLY and repo not in ONLY:
        continue
    out = os.path.join(RAW, 'inter', repo + '.json')
    if os.path.exists(out):
        print(repo, 'exists'); continue
    br = open(os.path.join(RAW, 'city', repo, 'branch')).read().strip()
    streets = collections.OrderedDict()
    for f in ('ways.geojson', 'relations.geojson'):
        tmp = os.path.join(RAW, 'tmp', repo + '_' + f)
        if not fetch(BASE.format(repo=repo, br=br, f=f), tmp):
            print(repo, f, '404'); continue
        g = json.load(open(tmp, encoding='utf-8'))
        os.remove(tmp)
        for ft in g.get('features', []):
            p = ft['properties']
            nm = p.get('name')
            if not nm:
                continue
            s = streets.setdefault(nm, {'name': nm, 'gender': p.get('gender'), 'src': p.get('source'), 'people': {}, 'lines': [], 'nf': 0})
            s['nf'] += 1
            if s['gender'] is None and p.get('gender') is not None:
                s['gender'] = p.get('gender')
            d = p.get('details')
            for x in (d if isinstance(d, list) else [d] if isinstance(d, dict) else []):
                if x.get('wikidata'):
                    s['people'][x['wikidata']] = person(x)
            s['lines'].extend(lines_of(ft.get('geometry')))
        del g
    # merge + simplify geometry (tolerance ~2 m in degrees; final shipping does its own coarser pass)
    for s in streets.values():
        s['people'] = list(s['people'].values())
        ls = [LineString(l) for l in s['lines'] if len(l) >= 2]
        if not ls:
            s['lines'] = []; continue
        m = linemerge(MultiLineString(ls)) if len(ls) > 1 else ls[0]
        m = m.simplify(0.00002, preserve_topology=False)
        geoms = list(m.geoms) if hasattr(m, 'geoms') else [m]
        s['lines'] = [[[round(x, 6), round(y, 6)] for x, y in gg.coords] for gg in geoms if not gg.is_empty]
    json.dump({'repo': repo, 'streets': list(streets.values())}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(repo, len(streets), 'names', round(os.path.getsize(out) / 1e6, 2), 'MB', flush=True)
