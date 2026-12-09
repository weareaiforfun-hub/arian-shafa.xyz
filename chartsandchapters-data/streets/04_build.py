"""Build the shipped data files for chartsandchapters/streets/ from the EqualStreetNames downloads.

Usage: python3 -I 04_build.py RAW_DIR OUT_DIR
  RAW_DIR: cities.json, city/<repo>/{metadata.json,gender.csv,other.csv,boundary.geojson}, inter/<repo>.json
  OUT_DIR: the story folder (writes cities.csv, born.csv, roles.csv, top.csv, c/<id>.json)

Counting rules (also stated on the page):
  * One count per unique street name per city, exactly as EqualStreetNames' metadata.json / gender.csv count them.
  * Women = F (cis) + FX (trans women); men = M (cis) + MX (trans men). Non-binary (NB), intersex (X),
    several people (+) and unclear (?) are kept separate and are not in the women's-share denominator.
  * Era and role use the street's (first matching) honouree: birth year and English Wikidata description.
"""
import csv, json, math, os, re, sys, collections, statistics
from shapely.geometry import MultiLineString, Polygon, MultiPolygon, shape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roles import role_of  # noqa: E402

RAW, OUT = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(OUT, 'c'), exist_ok=True)
PERS = ['F', 'FX', 'M', 'MX', 'NB', 'X', '+', '?']
COUNTRY = {'AT': 'Austria', 'AU': 'Australia', 'BE': 'Belgium', 'BY': 'Belarus', 'CH': 'Switzerland', 'DE': 'Germany', 'DK': 'Denmark',
           'EE': 'Estonia', 'ES': 'Spain', 'FR': 'France', 'GB': 'United Kingdom', 'GR': 'Greece', 'HU': 'Hungary', 'IT': 'Italy',
           'LU': 'Luxembourg', 'ME': 'Montenegro', 'NL': 'Netherlands', 'PH': 'Philippines', 'PL': 'Poland', 'PT': 'Portugal',
           'RO': 'Romania', 'RS': 'Serbia', 'SK': 'Slovakia', 'TH': 'Thailand', 'US': 'United States', 'ZA': 'South Africa'}
NAME = {'Antwerpen': 'Antwerp', 'Gent': 'Ghent', 'Brugge': 'Bruges', 'Halle': 'Halle (Belgium)'}
TOL_P, TOL_B, GRID = 0.00015, 0.0006, 5000   # simplification (degrees) for streets / boundary; grid = 1/5000 degree (~15-22 m)
RC = {'royal': 'k', 'religion': 'r', 'politics': 'p', 'activism': 'a', 'arts': 'w', 'science': 's', 'business': 'b', 'sport': 't', 'other': 'o'}
# Common street-name words replaced by one rare character each (decoded by page.html; none of these characters occurs in the data).
TOKENS = [('-Straße', '¤'), ('straße', '¦'), ('Straße', '¬'), ('straat', '±'), ('Rue ', '¹'), ('Avenue ', '²'), ('Place ', '³'),
          ('Calle de ', '¼'), ('strasse', '½'), ('laan', '¾'), ('-Platz', '×'), ('Boulevard ', '÷'), ('Allée ', 'µ'), ('-Weg', '¶'),
          ('platz', '·'), ('gasse', '¸'), ('Rua ', '«'), ('Square ', '»'), ('Avenida ', '¿')]
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def b36(n):
    out = ''
    while n:
        n, r = divmod(n, 36); out = B36[r] + out
    return out or '0'


def tok(name):
    for a, t in TOKENS:
        name = name.replace(a, t)
    return name


def enc(v):
    v = ~(v << 1) if v < 0 else v << 1
    out = []
    while v >= 0x20:
        out.append(chr((0x20 | (v & 0x1f)) + 63)); v >>= 5
    out.append(chr(v + 63))
    return ''.join(out)


def poly(coords, ox, oy):
    """Google-polyline-style encoding (lat, lon order) on a 1/GRID degree grid; the first point is relative to the
    origin (ox, oy) in grid units, later points to the previous point. Repeated points after rounding are dropped."""
    px, py, s = ox, oy, []
    for x, y in coords:
        ix, iy = round(x * GRID), round(y * GRID)
        if s and ix == px and iy == py:
            continue
        s.append(enc(iy - py) + enc(ix - px)); px, py = ix, iy
    return ''.join(s)


DATES = re.compile(r'\s*[\(\[][^()\[\]]*\d{3,4}[^()\[\]]*[\)\]]\s*')


def short_desc(d, n=96):
    if not d:
        return ''
    d = DATES.sub(' ', d).strip(' ,;')
    d = re.sub(r'\s+', ' ', d)
    if len(d) > n:
        d = d[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return d


def era_of(b):
    if b is None:
        return 9
    return 0 if b < 1500 else 1 if b < 1700 else 2 if b < 1800 else 3 if b < 1850 else 4 if b < 1900 else 5 if b < 1950 else 6


cities = json.load(open(os.path.join(RAW, 'cities.json'), encoding='utf-8'))
crow, born, roles = [], collections.Counter(), collections.Counter()
glob_people = {}                                  # q -> person info
glob_hits = collections.defaultdict(lambda: [set(), 0])   # q -> [city idx set, n streets]
sizes = {}
i = 0
for c in cities:
    repo = c['repo']; cid = repo.replace('equalstreetnames-', '')
    m = json.load(open(os.path.join(RAW, 'city', repo, 'metadata.json'), encoding='utf-8'))
    g = {r['name']: r for r in csv.DictReader(open(os.path.join(RAW, 'city', repo, 'gender.csv'), encoding='utf-8'))}
    o = list(csv.DictReader(open(os.path.join(RAW, 'city', repo, 'other.csv'), encoding='utf-8')))
    names = len(g) + len(o)
    if names == 0:
        print('skip (no data):', c['city']); continue
    cnt = collections.Counter(r['gender'] for r in g.values())
    assert all(cnt.get(k, 0) == m['genders'].get(k, 0) for k in PERS), (c['city'], cnt, m['genders'])
    assert cnt.get('-', 0) + len(o) == m['genders'].get('-', 0), (c['city'], 'not-a-person count')
    inter = {s['name']: s for s in json.load(open(os.path.join(RAW, 'inter', repo + '.json'), encoding='utf-8'))['streets']}

    # ---- per-city file: people + person-named streets with geometry ----
    pidx, plist, srows = {}, [], []
    xs, ys = [], []
    for nm, r in g.items():
        gd = r['gender']
        if gd not in PERS:
            continue
        s = inter.get(nm) or {'people': [], 'lines': []}
        ppl = s['people'].values() if isinstance(s['people'], dict) else s['people']
        ppl = [p for p in ppl if p.get('p') and p.get('q')]
        refs = []
        for p in ppl:
            q = p['q']
            if q not in pidx:
                pidx[q] = len(plist)
                lab = p.get('l') or q
                plist.append([q, lab, p.get('g') or '', p.get('b'), p.get('x'), short_desc(p.get('den') or p.get('de')), role_of(p.get('den'))])
                glob_people.setdefault(q, plist[-1])
            refs.append(pidx[q])
            hit = glob_hits[q]; hit[0].add(i); hit[1] += 1
        geoms = []
        ls = [l for l in s['lines'] if len(l) >= 2]
        if ls:
            mm = MultiLineString(ls).simplify(TOL_P)
            for gg in (mm.geoms if hasattr(mm, 'geoms') else [mm]):
                if gg.is_empty:
                    continue
                cc = list(gg.coords)
                geoms.append(cc)
                xs += [x for x, _ in cc]; ys += [y for _, y in cc]
        srows.append([nm, gd, refs, geoms])
        # ---- aggregates: single-gender streets only ----
        if gd in ('F', 'FX', 'M', 'MX'):
            w = gd in ('F', 'FX')
            hp = next((p for p in ppl if (p.get('g') in ('F', 'FX')) == w and p.get('g')), ppl[0] if ppl else None)
            b = hp.get('b') if hp else None
            ro = role_of(hp.get('den')) if hp else 'other'
            if b is not None:
                born[(i, (b // 10) * 10, 'w' if w else 'm')] += 1
            roles[(i, ro, era_of(b), 'w' if w else 'm')] += 1
    srows.sort(key=lambda r: r[0].lower())
    # median distance (km) of women's vs men's streets from the city's "middle" = median lon/lat of the midpoints
    # of all single-gender person-named streets (each street's midpoint = mean of its vertices). Needs >= 10 women's
    # streets and >= 100 streets with geometry, else blank.
    mids = []
    for nm, r in g.items():
        if r['gender'] in ('F', 'FX', 'M', 'MX'):
            ls = (inter.get(nm) or {}).get('lines') or []
            vx = [x for l in ls for x, y in l]; vy = [y for l in ls for x, y in l]
            if vx:
                mids.append((r['gender'] in ('F', 'FX'), sum(vx) / len(vx), sum(vy) / len(vy)))
    dw = dm = ''
    if len(mids) >= 100 and sum(1 for t in mids if t[0]) >= 10:
        cx = statistics.median(t[1] for t in mids); cy = statistics.median(t[2] for t in mids)
        kx = math.cos(math.radians(cy))
        dist = lambda t: math.hypot((t[1] - cx) * kx, t[2] - cy) * 111.32
        dw = round(statistics.median(dist(t) for t in mids if t[0]), 2)
        dm = round(statistics.median(dist(t) for t in mids if not t[0]), 2)
    # boundary
    bd = []
    try:
        bg = json.load(open(os.path.join(RAW, 'city', repo, 'boundary.geojson'), encoding='utf-8'))
        feats = bg['features'] if bg.get('type') == 'FeatureCollection' else [bg]
        for f in feats:
            geo = shape(f['geometry'] if 'geometry' in f else f).simplify(TOL_B)
            polys = list(geo.geoms) if hasattr(geo, 'geoms') else [geo]
            for pg in polys:
                if isinstance(pg, Polygon) and pg.area > 1e-7:
                    cc = list(pg.exterior.coords)
                    bd.append(cc); xs += [x for x, _ in cc]; ys += [y for _, y in cc]
    except Exception as e:  # boundary is decoration only
        print('boundary failed', cid, e)
    ox, oy = (math.floor(min(xs) * GRID), math.floor(min(ys) * GRID)) if xs else (0, 0)
    bb = [ox, oy, math.ceil(max(xs) * GRID), math.ceil(max(ys) * GRID)] if xs else None   # grid units (1/GRID degree)
    bd = [poly(cc, ox, oy) for cc in bd]
    # Compact encoding (data budget), decoded in page.html:
    #   p rows: q(base36, no "Q") | label ("@k,n" = substring k..k+n of the first street that names this person) |
    #           gender ("" = same as that first street) | birth | death (age at death if birth known, else "D"+year) | role code
    #   s rows: street name (with TOKENS) | street gender | person refs (base36, comma-separated)
    #   g rows: geometry aligned with s rows, lines separated by spaces.
    first = {}
    for r in srows:
        for x in r[2]:
            first.setdefault(x, r)
    nz = lambda v: '' if v is None else str(v)
    prow = []
    for k, p in enumerate(plist):
        fr = first.get(k)
        lab = p[1].replace('|', '/').replace('\n', ' ')
        assert not lab.startswith('@')
        if fr is not None:
            j = fr[0].find(lab)
            if j >= 0 and len(lab) > 4:
                lab = '@%s,%s' % (j, len(lab))
        gcode = '' if fr is not None and p[2] == fr[1] else p[2]
        b, x = p[3], p[4]
        death = '' if x is None else (str(x - b) if b is not None else 'D' + str(x))
        prow.append('|'.join([b36(int(p[0][1:])), lab, gcode, nz(b), death, RC[p[6]]]))
    P = '\n'.join(prow)
    for a, t in TOKENS:
        assert not any(t in r[0] for r in srows), (cid, t)
    S = '\n'.join('|'.join([tok(r[0].replace('|', '/')), r[1], ','.join(b36(x) for x in r[2])]) for r in srows)
    G = '\n'.join(' '.join(poly(cc, ox, oy) for cc in r[3]) for r in srows)
    city_json = {'id': cid, 'bb': bb, 'bd': bd, 'p': P, 's': S, 'g': G}
    fn = os.path.join(OUT, 'c', cid + '.json')
    json.dump(city_json, open(fn, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    sizes[cid] = os.path.getsize(fn)
    crow.append({'i': i, 'id': cid, 'city': NAME.get(c['city'], c['city']), 'cc': c['flag_iso'], 'country': COUNTRY[c['flag_iso']],
                 'upd': m['update'][:10], 'names': names, 'linked': len(g),
                 'f': cnt['F'], 'fx': cnt['FX'], 'm': cnt['M'], 'mx': cnt['MX'], 'nb': cnt['NB'], 'x': cnt['X'],
                 'multi': cnt['+'], 'unk': cnt['?'], 'notp': cnt['-'], 'dw': dw, 'dm': dm, 'site': c['site']})
    i += 1

with open(os.path.join(OUT, 'cities.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(crow[0].keys())); w.writeheader(); w.writerows(crow)
with open(os.path.join(OUT, 'born.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['i', 'dec', 'w', 'm'])
    keys = sorted({(k[0], k[1]) for k in born})
    for a, d in keys:
        w.writerow([a, d, born[(a, d, 'w')], born[(a, d, 'm')]])
with open(os.path.join(OUT, 'roles.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['i', 'role', 'era', 'w', 'm'])
    keys = sorted({(k[0], k[1], k[2]) for k in roles})
    for a, ro, e in keys:
        w.writerow([a, ro, e, roles[(a, ro, e, 'w')], roles[(a, ro, e, 'm')]])
# most-honoured people across all cities (count of cities, then streets)
top = sorted(glob_hits.items(), key=lambda kv: (-len(kv[1][0]), -kv[1][1]))
with open(os.path.join(OUT, 'top.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['q', 'label', 'g', 'b', 'x', 'desc', 'role', 'ncity', 'nstreet', 'cities'])
    for want in (('F', 'FX'), ('M', 'MX')):
        k = 0
        for q, (cs, ns) in top:
            p = glob_people[q]
            if p[2] in want:
                w.writerow([q, p[1], p[2], p[3] if p[3] is not None else '', p[4] if p[4] is not None else '', p[5], p[6], len(cs), ns, ' '.join(str(x) for x in sorted(cs))])
                k += 1
                if k >= 40:
                    break
print('cities', len(crow), 'people', len(glob_people))
print('per-city files total MB', round(sum(sizes.values()) / 1e6, 3), 'largest', sorted(sizes.items(), key=lambda kv: -kv[1])[:5])
