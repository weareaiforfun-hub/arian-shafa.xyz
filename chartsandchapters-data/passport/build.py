#!/usr/bin/env python3
"""Build the processed data files for "The Passport Premium" from the raw downloads.

Run with:  python3 -I build.py [RAW_DIR] [OUT_DIR]
  RAW_DIR  default /tmp/claude-0/s/835100779611/scratchpad/raw/passport   (made by fetch.py)
  OUT_DIR  default ../../chartsandchapters/passport  (relative to this script)

Outputs (all money in 2021 PPP dollars per person per day, the unit PIP uses):
  countries.csv  one row per economy with a household survey in PIP: latest survey's
                 99 percentile thresholds (q) and 100 percentile-group means (a),
                 welfare type, survey year, Gini, population, and the WDI factors that
                 turn local currency into 2021 PPP $ (PPP 2021, CPI ratio, currency name).
  world.csv      one row per year 1990-2025: world quantiles at every 0.5% (199 values),
                 world mean/median/Gini, and our own Theil T / Theil L / log-variance
                 between-within decompositions, computed from the lined-up PIP percentiles.
  mountain.csv   one row per year x region: people (millions) in 88 log-spaced income bins.
  cdec.csv       one row per survey economy: lined-up P1,P10..P90,P99 and population (millions)
                 for each year 1990-2025 (draws "your country" inside the world mountain).

How percentiles are rebuilt from the PIP API
  The PIP API's `popshare=p` returns the poverty line z at which a share p of people is poor,
  together with the headcount H (= p up to solver tolerance), the poverty gap PG and the mean.
  z is the p-th quantile. The welfare held by people below z is z*(H-PG) per head, so the
  Lorenz curve is L(H) = z*(H-PG)/mean. Asking for p = 1%..99% gives 99 thresholds and 99
  Lorenz points; the mean welfare of percentile group k is
      a_k = mean * 100 * (L(k/100) - L((k-1)/100)),  with L(0)=0, L(1)=1,
  which is what the World Bank's "PIP percentiles" dataset calls avg_welfare.
"""
import csv, json, math, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/835100779611/scratchpad/raw/passport'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.normpath(os.path.join(HERE, '..', '..', 'chartsandchapters', 'passport'))
YEARS = list(range(1990, 2026))
# Local-currency conversion exceptions (see README, "Reader income conversion"):
PPP_FROM_PIP = {
    'LBR': 'WDI PA.NUS.PRVT.PP for Liberia (0.457) is not in Liberian dollars (PIP: 75.9 LRD per $)',
    'PSE': 'WDI PA.NUS.PRVT.PP for West Bank and Gaza (0.621) is not in shekels (PIP: 2.007 ILS per $)',
}
NO_CONVERSION = {'ZWE': 'WDI PPP is in Zimbabwe Gold (from 2024) but its CPI stops in 2022; no consistent pair'}
REGIONS = ['SAS', 'SSF', 'MEA', 'EAS', 'LCN', 'ECS', 'NAC']  # World Bank regions used by PIP
LOG_LO, LOG_HI, NBIN = math.log(0.25), math.log(512.0), 88  # mountain bins: $0.25 .. $512 a day, 8 per doubling


def sig(v, n=3):
    """Round to n significant figures and print compactly."""
    if v is None or v != v:
        return ''
    if v == 0:
        return '0'
    d = n - 1 - int(math.floor(math.log10(abs(v))))
    r = round(v, d)
    s = ('%.' + str(max(d, 0)) + 'f') % r
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    if s.startswith('0.'):
        s = s[1:]
    return s


def read_csv(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def interp(x, xs, ys):
    """Linear interpolation, xs ascending."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    t = (x - xs[lo]) / (xs[hi] - xs[lo]) if xs[hi] > xs[lo] else 0
    return ys[lo] + t * (ys[hi] - ys[lo])


def distribution(rows):
    """From one economy's popshare rows -> (thresholds q[1..99], group means a[1..100], mean)."""
    mean = float(rows[0]['mean'])
    pts = []
    for r in rows:
        try:
            z, H, PG = float(r['poverty_line']), float(r['headcount']), float(r['poverty_gap'])
        except ValueError:
            continue
        if not (0 < H < 1) or z <= 0:
            continue
        pts.append((H, z, z * (H - PG) / mean))
    pts.sort()
    # keep strictly increasing H and z
    clean = []
    for p in pts:
        if clean and (p[0] <= clean[-1][0] + 1e-9 or p[1] <= clean[-1][1]):
            continue
        clean.append(p)
    if len(clean) < 60:
        return None
    Hs = [p[0] for p in clean]
    lz = [math.log(p[1]) for p in clean]
    Ls = [p[2] for p in clean]
    q = [math.exp(interp(k / 100, Hs, lz)) for k in range(1, 100)]
    LH = [0.0] + Hs + [1.0]
    LL = [0.0] + Ls + [1.0]
    Lk = [interp(k / 100, LH, LL) for k in range(0, 101)]
    a = [mean * 100 * (Lk[k] - Lk[k - 1]) for k in range(1, 101)]
    # sanity: a_k must sit inside its own percentile band (small solver noise allowed)
    for k in range(1, 99):
        if a[k] < q[k - 1] * 0.97 or a[k] > q[k] * 1.03:
            a[k] = math.sqrt(q[k - 1] * q[k])  # fall back to the band's geometric middle
    if a[0] <= 0 or a[0] > q[0] * 1.03:
        a[0] = q[0] * 0.75
    if a[99] < q[98]:
        a[99] = q[98] * 1.3
    return q, a, mean


def pick_rows(rows, prefer_welfare=None):
    """Group popshare rows by (country, level, welfare) and pick the national series."""
    by = defaultdict(list)
    for r in rows:
        by[(r['country_code'], r['reporting_level'], r['welfare_type'])].append(r)
    out = {}
    for (c, lev, wel), rs in by.items():
        out.setdefault(c, []).append((lev, wel, rs))
    chosen = {}
    for c, opts in out.items():
        nat = [o for o in opts if o[0] == 'national'] or opts  # ARG: urban only
        if len(nat) > 1 and prefer_welfare and c in prefer_welfare:
            pw = [o for o in nat if o[1] == prefer_welfare[c]]
            nat = pw or nat
        chosen[c] = nat[0]
    return chosen


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {r['country_code']: r for r in read_csv(os.path.join(RAW, 'pip_countries.csv'))}
    surveys = read_csv(os.path.join(RAW, 'pip_surveys.csv'))
    version = json.load(open(os.path.join(RAW, 'pip_versions.json')))[0]['version']

    # ---------- lined-up distributions, every year ----------
    lineup = {}
    lineup_welfare = {}
    report = []
    for y in YEARS:
        rows = read_csv(os.path.join(RAW, 'lineup', '%d.csv' % y))
        ch = pick_rows(rows)
        d = {}
        for c, (lev, wel, rs) in ch.items():
            res = distribution(rs)
            if not res:
                print('lineup: no distribution', c, y)
                continue
            q, a, mean = res
            pop = float(rs[0]['reporting_pop'])
            d[c] = dict(q=q, a=a, mean=mean, pop=pop, region=rs[0]['region_code'], name=rs[0]['country_name'], welfare=wel, level=lev, est=rs[0]['estimate_type'], dist=rs[0]['distribution_type'])
            if y == YEARS[-1] or y == 2024:
                lineup_welfare[c] = wel
        lineup[y] = d

    # population of Argentina: PIP's ARG series is urban-only. PIP's own aggregates scale it
    # to the national population; we do the same using the regional total from pip-grp.
    grp = read_csv(os.path.join(RAW, 'pip_grp_3.csv'))
    grp_pop = {(r['region_code'], int(r['reporting_year'])): float(r['reporting_pop']) for r in grp}
    grp_h3 = {(r['region_code'], int(r['reporting_year'])): float(r['headcount']) for r in grp}
    grp_est = {int(r['reporting_year']): r['estimate_type'] for r in grp if r['region_code'] == 'WLD'}
    for y in YEARS:
        d = lineup[y]
        if 'ARG' in d and d['ARG']['level'] != 'national':
            lcn = sum(v['pop'] for c, v in d.items() if v['region'] == 'LCN' and c != 'ARG')
            d['ARG']['pop'] = grp_pop[('LCN', y)] - lcn

    # ---------- world distribution per year ----------
    NG = 2400
    glo, ghi = math.log(0.02), math.log(20000.0)
    gstep = (ghi - glo) / (NG - 1)
    grid = [glo + gstep * i for i in range(NG)]
    bin_w = (LOG_HI - LOG_LO) / NBIN
    world_rows, mountain_rows = [], []
    for y in YEARS:
        d = lineup[y]
        cdf = [0.0] * NG
        step = [0.0] * NG
        mount = {r: [0.0] * NBIN for r in REGIONS}
        tot = 0.0
        groups = []  # (pop weight, income, country)
        for c, v in d.items():
            reg = v['region']
            w = v['pop'] / 100.0
            q, a = v['q'], v['a']
            edges = [math.log(a[0] * a[0] / q[0]) if a[0] < q[0] else math.log(q[0] * 0.7)] + [math.log(x) for x in q] + \
                    [math.log(a[99] * a[99] / q[98]) if a[99] > q[98] else math.log(q[98] * 1.5)]
            for k in range(100):
                lo, hi = edges[k], edges[k + 1]
                if hi <= lo:
                    hi = lo + 1e-6
                groups.append((w, a[k], c))
                # CDF on the fine grid: mass spread evenly in log income across the band.
                # step[] collects "whole group is below this grid point" (cumulated later);
                # cdf[] gets the partial mass for grid points inside the band.
                i0 = max(0, int((lo - glo) / gstep))
                i = i0
                while i < NG and grid[i] < hi:
                    if grid[i] > lo:
                        cdf[i] += w * (grid[i] - lo) / (hi - lo)
                    i += 1
                if i < NG:
                    step[i] += w
                # mountain bins
                b0 = int(math.floor((lo - LOG_LO) / bin_w))
                b1 = int(math.floor((hi - LOG_LO) / bin_w))
                for b in range(b0, b1 + 1):
                    bl = LOG_LO + b * bin_w
                    ov = min(hi, bl + bin_w) - max(lo, bl)
                    if ov <= 0:
                        continue
                    bb = min(max(b, 0), NBIN - 1)
                    mount[reg][bb] += w * ov / (hi - lo)
            tot += v['pop']
        run = 0.0
        for i in range(NG):
            run += step[i]
            cdf[i] += run
        F = [x / tot for x in cdf]
        # world quantiles every 0.5%
        qs = []
        for i in range(1, 200):
            p = i / 200
            qs.append(math.exp(interp(p, F, grid)))
        h3 = interp(math.log(3.0), grid, F)
        # Theil T, Theil L, variance of logs: total and between countries (population weighted)
        W = sum(g[0] for g in groups)
        mu = sum(g[0] * g[1] for g in groups) / W
        T = sum(g[0] * (g[1] / mu) * math.log(g[1] / mu) for g in groups) / W
        L = sum(g[0] * math.log(mu / g[1]) for g in groups) / W
        mlog = sum(g[0] * math.log(g[1]) for g in groups) / W
        V = sum(g[0] * (math.log(g[1]) - mlog) ** 2 for g in groups) / W
        Tb = Lb = Vb = 0.0
        for c, v in d.items():
            wc = v['pop']
            mc = sum(v['a']) / 100.0
            lc = sum(math.log(x) for x in v['a']) / 100.0
            Tb += wc * (mc / mu) * math.log(mc / mu)
            Lb += wc * math.log(mu / mc)
            Vb += wc * (lc - mlog) ** 2
        Tb /= W; Lb /= W; Vb /= W
        # world Gini from the pooled groups
        gs = sorted(groups, key=lambda g: g[1])
        cumw = cumy = area = 0.0
        ytot = sum(g[0] * g[1] for g in gs)
        for g in gs:
            nw, ny = cumw + g[0] / W, cumy + g[0] * g[1] / ytot
            area += (nw - cumw) * (ny + cumy) / 2
            cumw, cumy = nw, ny
        gini = 1 - 2 * area
        pip_h3 = grp_h3.get(('WLD', y))
        report.append((y, tot, grp_pop.get(('WLD', y)), h3, pip_h3, T, Tb / T, L, Lb / L, Vb / V, gini))
        world_rows.append({
            'year': y, 'est': 'nowcast' if grp_est.get(y) == 'nowcast' else 'estimate',
            'pop_m': round(tot / 1e6), 'mean': sig(mu, 4), 'median': sig(qs[99], 4), 'gini': round(gini, 4),
            'theil_t': round(T, 4), 'theil_t_btw': round(Tb, 4), 'theil_l': round(L, 4), 'theil_l_btw': round(Lb, 4),
            'varlog': round(V, 4), 'varlog_btw': round(Vb, 4), 'h3': round(h3, 4), 'pip_h3': round(pip_h3, 4) if pip_h3 else '',
            'q': ' '.join(sig(x, 3) for x in qs),
        })
        for r in REGIONS:
            mountain_rows.append({'year': y, 'region': r, 'pop_m': ' '.join(sig(x / 1e6, 3) if x >= 5e3 else '0' for x in mount[r])})

    # ---------- survey-year percentiles, latest survey per economy ----------
    latest = {}
    for r in surveys:
        c, y = r['country_code'], float(r['reporting_year'])
        if c not in latest or y > latest[c]:
            latest[c] = y
    # WDI conversion factors
    def wdi_series(path):
        js = json.load(open(path))
        out = defaultdict(dict)
        for e in js[1] or []:
            if e['value'] is not None:
                out[e['countryiso3code']][int(e['date'])] = float(e['value'])
        return out
    ppp = wdi_series(os.path.join(RAW, 'wdi_ppp_prvt_2021.json'))
    cpi = wdi_series(os.path.join(RAW, 'wdi_cpi.json'))
    cur = {}
    js = json.load(open(os.path.join(RAW, 'wdi_currency.json')))
    for v in js['source'][0]['concept'][0]['variable']:
        cur[v['id']] = v['metatype'][0]['value']
    pip_ppp = {r['country_code']: float(r['value']) for r in read_csv(os.path.join(RAW, 'pip_ppp.csv'))
               if r['year'] == '2021' and r['value'] and r['data_level'] == 'national'}

    ref_year = 2024
    crow = []
    for c in sorted(latest):
        y = int(latest[c])
        rows = read_csv(os.path.join(RAW, 'svy', '%s_%d.csv' % (c, y)))
        ch = pick_rows(rows, lineup_welfare)
        lev, wel, rs = ch[c]
        res = distribution(rs)
        if not res:
            print('survey: no distribution', c, y)
            continue
        q, a, mean = res
        r0 = rs[0]
        m = meta.get(c, {'country_name': r0['country_name'], 'region_code': r0['region_code'], 'incgroup_code': ''})
        # conversion: LCU (latest CPI year) -> 2021 prices -> 2021 PPP $
        p21 = ppp.get(c, {}).get(2021)
        ppp_src = 'W'
        # WDI's PPP must be in the same currency the reader types (WDI's currency name).
        # Checked by hand against PIP's own 2021 PPP (see README): BGR/HRV (euro adoption),
        # BLR, MRT, SLE (redenominations) are fine in WDI. Two series are not in the named currency:
        if c in PPP_FROM_PIP and pip_ppp.get(c):
            p21, ppp_src = pip_ppp[c], 'P'
        if c in NO_CONVERSION:
            p21 = None
        cy = max(cpi.get(c, {}).keys(), default=None)
        c21 = cpi.get(c, {}).get(2021)
        conv_ok = bool(p21 and cy and c21 and cy >= 2022)
        lu = lineup[ref_year].get(c)
        crow.append({
            'code': c, 'name': m['country_name'], 'region': m['region_code'], 'inc': m['incgroup_code'],
            'svy': r0['survey_year'], 'welfare': 'I' if wel == 'income' else 'C', 'level': lev[0].upper(),
            'dist': r0['distribution_type'][0], 'mean': sig(mean, 4), 'median': sig(float(r0['median']), 4),
            'gini': round(float(r0['gini']), 3) if r0['gini'] else '',
            'pop_m': sig((lu['pop'] if lu else float(r0['reporting_pop'])) / 1e6, 4),
            'cur': cur.get(c, ''), 'ppp21': sig(p21, 5) if p21 else '', 'ppp_src': ppp_src if p21 else '', 'pip_ppp21': sig(pip_ppp.get(c), 5) if pip_ppp.get(c) else '',
            'cpi_y': cy if conv_ok else '', 'cpi_ratio': sig(cpi[c][cy] / c21, 5) if conv_ok else '',
            'q': ' '.join(sig(x, 3) for x in q), 'a': ' '.join(sig(x, 3) for x in a),
        })

    # ---------- lined-up deciles for survey economies (your country inside the mountain) ----------
    cdec = []
    for r in crow:
        c = r['code']
        parts = []
        for y in YEARS:
            v = lineup[y].get(c)
            if not v:
                parts.append('')
                continue
            q = v['q']
            parts.append(' '.join([sig(q[k - 1], 3) for k in (1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99)] + [sig(v['pop'] / 1e6, 3)]))
        cdec.append({'code': c, **{str(y): parts[i] for i, y in enumerate(YEARS)}})

    def write(name, rows, fields):
        with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
        print(name, os.path.getsize(os.path.join(OUT, name)), 'bytes')

    write('countries.csv', crow, list(crow[0].keys()))
    write('world.csv', world_rows, list(world_rows[0].keys()))
    write('mountain.csv', mountain_rows, ['year', 'region', 'pop_m'])
    write('cdec.csv', cdec, ['code'] + [str(y) for y in YEARS])
    with open(os.path.join(OUT, 'meta.json'), 'w') as f:
        json.dump({'pip_version': version, 'bins': {'log_lo': LOG_LO, 'log_hi': LOG_HI, 'n': NBIN},
                   'years': [YEARS[0], YEARS[-1]], 'ref_year_pop': ref_year}, f)

    print('\nyear  our_pop  pip_pop  our_H$3  pip_H$3  theilT  btwT  theilL  btwL  btwVarlog  gini')
    for t in report:
        print('%d %8.0f %8.0f  %.4f  %.4f  %.3f  %.3f  %.3f  %.3f  %.3f  %.3f' % (t[0], t[1] / 1e6, (t[2] or 0) / 1e6, *t[3:]))
    nconv = sum(1 for r in crow if r['cpi_ratio'])
    print('\nsurvey economies:', len(crow), ' with local-currency conversion:', nconv)
    print('no conversion:', [r['code'] for r in crow if not r['cpi_ratio']])
    bad = [(r['code'], r['ppp21'], r['pip_ppp21']) for r in crow if r['ppp21'] and r['pip_ppp21'] and abs(float(r['ppp21']) / float(r['pip_ppp21']) - 1) > 0.02]
    print('WDI vs PIP PPP differ >2%:', bad)


if __name__ == '__main__':
    main()
