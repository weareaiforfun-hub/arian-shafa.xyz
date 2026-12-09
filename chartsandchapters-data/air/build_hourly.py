"""Build the 2025 snapshot for "The Air You Breathe".

Reads RIVM validated ("Vastgesteld") hourly NO2 and PM2.5 for 2025, the RIVM station metadata and
KNMI daily wind, and writes into chartsandchapters/air/:
  stations.csv     one row per air-quality station kept (coverage >= 75% for NO2 and/or PM2.5)
  hourly2025.json  every hourly value of 2025 for those stations, 1 character per hour (see ENCODING)
  wind2025.json    KNMI daily vector-mean wind direction and mean speed for the KNMI stations used

Run with:  python3 -I build_hourly.py  (raw files expected under RAW, see README.md)

ENCODING of hourly values (keeps 141 station-years of hourly data near 1.2 MB):
  value v (µg/m³) is rounded to a whole number, d = round(v) + 5 (so -5 .. 84 fit in one char);
  values below -5 are stored as -5. ALPH[d] for d < 90, otherwise '~' + ALPH[d // 90] + ALPH[d % 90].
  '!' = no valid measurement that hour. Index 0 = 2025-01-01 00:00-01:00 in UTC+1 (RIVM's fixed
  time zone, i.e. Dutch winter time); index i = i hours later. 8760 hours.
"""
import json, math, sys, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

RAW = '/tmp/claude-0/s/835100779611/scratchpad/raw/air'
OUT = '/home/user/arian-shafa.xyz/chartsandchapters/air'
YEAR = 2025
MIN_COV = 0.75

ALPH = ''.join(chr(c) for c in range(35, 126) if c != 92)  # 90 chars: '#'..'}' without backslash
assert len(ALPH) == 90
ESC, MISS = '~', '!'


def enc(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return MISS
    d = max(0, int(round(v)) + 5)
    if d < 90:
        return ALPH[d]
    if d >= 90 * 90:
        d = 90 * 90 - 1
    return ESC + ALPH[d // 90] + ALPH[d % 90]


def dec(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == MISS:
            out.append(float('nan')); i += 1
        elif c == ESC:
            out.append(ALPH.index(s[i + 1]) * 90 + ALPH.index(s[i + 2]) - 5); i += 3
        else:
            out.append(ALPH.index(c) - 5); i += 1
    return out


def read_meta():
    loc = pd.read_csv(RAW + '/rivm/meta/luchtmeetnet_meetlocaties.csv', sep=';', comment='#')
    ser = pd.read_csv(RAW + '/rivm/meta/luchtmeetnet_meetreeksen.csv', sep=';', comment='#')
    return loc.set_index('meetlocatie_id'), ser.set_index('meetreeks_id')


def read_hourly(path, t0):
    d = pd.read_csv(path, sep=';', comment='#', usecols=['meetreeks_id', 'meetlocatie_id', 'meetduur', 'begindatumtijd', 'waarde'])
    d = d[d.meetduur == 'uur']
    tz = d.begindatumtijd.str[19:]
    assert (tz == '+01:00').all(), tz.value_counts()
    t = pd.to_datetime(d.begindatumtijd.str[:19])
    d = d.assign(i=((t - t0) / pd.Timedelta(hours=1)).astype(int))
    return d


def main():
    loc, ser = read_meta()
    t0 = pd.Timestamp(f'{YEAR}-01-01 00:00')
    n = 8760
    comps = {'NO2': f'{RAW}/rivm/{YEAR}/{YEAR}_NO2.csv', 'PM25': f'{RAW}/rivm/{YEAR}/{YEAR}_PM25.csv'}
    series, info = {}, {}
    for comp, path in comps.items():
        d = read_hourly(path, t0)
        d = d[(d.i >= 0) & (d.i < n)]
        for sid, g in d.groupby('meetlocatie_id'):
            arr = np.full(n, np.nan)
            arr[g.i.values] = g.waarde.values
            cov = np.isfinite(arr).mean()
            if cov < MIN_COV:
                print('skip', comp, sid, round(cov, 3), file=sys.stderr)
                continue
            rid = g.meetreeks_id.iloc[0]
            series.setdefault(sid, {})[comp] = arr
            info.setdefault(sid, {})[comp] = dict(cov=cov, rid=rid, mean=float(np.nanmean(arr)))

    # official annual means (validated statistics file, hourly mean)
    st = pd.read_csv(f'{RAW}/rivm/stats/statistieken_vastgesteld_{YEAR}.csv', sep=';', comment='#')
    st = st[(st['periode(kental)'] == 'jaar') & (st['kental_type'] == 'mean') & (st['meetduur(bron)'] == 'uur')]
    off = {(a, c.replace('.', '')): (w, ok) for a, c, w, ok in zip(st.meetlocatie_id, st.component, st.waarde, st['voldoende_valide_waarden(EU)'])}

    # KNMI daily wind
    kn = pd.read_csv(f'{RAW}/knmi/knmi_daily_2022_2026.txt', comment='#', header=None, skipinitialspace=True,
                     names=['STN', 'D', 'DDVEC', 'FHVEC', 'FG', 'FHX', 'FHN', 'FHNH', 'FHXH', 'TG'])
    kn['D'] = pd.to_datetime(kn.D.astype(str))
    k25 = kn[kn.D.dt.year == YEAR]
    knmi_st = parse_knmi_stations(f'{RAW}/knmi/knmi_daily_2022_2026.txt')
    # a KNMI station qualifies when it reports wind and temperature on >= 95% of 2025 days (full weather station)
    good = []
    for stn, g in k25.groupby('STN'):
        okw = (g.DDVEC.notna() & g.FG.notna()).mean()
        okt = g.TG.notna().mean()
        if okw >= 0.95 and okt >= 0.95 and stn in knmi_st:
            good.append(stn)
    print('KNMI stations with full 2025 wind+temp:', len(good), file=sys.stderr)

    type_map = {'verkeer': 'traffic', 'achtergrond': 'background', 'industrie': 'industrial'}
    area_map = {'stad': 'urban', 'voorstad': 'suburban', 'regionaal': 'rural'}
    rows, used_knmi = [], set()
    for sid in sorted(series):
        L = loc.loc[sid]
        rid = info[sid].get('NO2', info[sid].get('PM25'))['rid']
        S = ser.loc[rid]
        lat, lon = float(L.breedtegraad), float(L.lengtegraad)
        best = min(good, key=lambda s: hav(lat, lon, knmi_st[s][0], knmi_st[s][1]))
        km = hav(lat, lon, knmi_st[best][0], knmi_st[best][1])
        used_knmi.add(best)
        r = dict(id=sid, name=L.meetlocatie_naam.strip(), place=str(L.meetlocatie_plaatsnaam).strip(), lat=round(lat, 4), lon=round(lon, 4),
                 type=type_map[S.stationstype], area=area_map[S.gebiedstype], net=L.bron_id, knmi=int(best), knmi_km=round(km, 1))
        for comp in ('NO2', 'PM25'):
            if comp in info[sid]:
                o = off.get((sid, comp))
                r[comp.lower() + '_mean'] = round(float(o[0]), 1) if o is not None else ''
                r[comp.lower() + '_ok'] = (1 if o is not None and bool(o[1]) else 0) if o is not None else ''
                r[comp.lower() + '_cov'] = round(info[sid][comp]['cov'] * 100, 1)
                if o is None:
                    print('no official mean', sid, comp, file=sys.stderr)
            else:
                r[comp.lower() + '_mean'] = r[comp.lower() + '_ok'] = r[comp.lower() + '_cov'] = ''
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(OUT + '/stations.csv', index=False)
    print(df.groupby(['type', 'area']).size(), file=sys.stderr)

    # DST window in index units (local Europe/Amsterdam = UTC+1 + 1 h inside [dst0, dst1))
    ams = ZoneInfo('Europe/Amsterdam')
    base = dt.datetime(YEAR - 1, 12, 31, 23, tzinfo=dt.timezone.utc)
    offs = [(base + dt.timedelta(hours=i)).astimezone(ams).utcoffset().total_seconds() / 3600 for i in range(n)]
    dst = [i for i in range(n) if offs[i] == 2]
    dst0, dst1 = dst[0], dst[-1] + 1
    assert all(offs[i] == (2 if dst0 <= i < dst1 else 1) for i in range(n))

    enc_s, check = {}, []
    for sid, comps_ in series.items():
        enc_s[sid] = {}
        for comp, arr in comps_.items():
            s = ''.join(enc(v) for v in arr)
            enc_s[sid][comp] = s
            back = np.array(dec(s), dtype=float)
            ok = np.isfinite(arr)
            assert np.array_equal(ok, np.isfinite(back))
            check.append(float(np.max(np.abs(np.maximum(np.round(arr[ok]), -5) - back[ok]))))
    assert max(check) == 0, max(check)
    hourly = dict(
        year=YEAR, n=n, t0=f'{YEAR}-01-01T00:00+01:00', tz='UTC+1 (RIVM fixed time; local summer time = +1 h inside dst)',
        dst=[dst0, dst1], units='µg/m³, rounded to whole numbers', alph=ALPH, esc=ESC, miss=MISS, offset=5,
        source='RIVM Luchtmeetnet, validated (Vastgesteld-jaar) hourly data ' + str(YEAR), s=enc_s)
    with open(OUT + f'/hourly{YEAR}.json', 'w') as f:
        json.dump(hourly, f, separators=(',', ':'), ensure_ascii=False)

    # wind: one entry per KNMI station used, day index 0 = 1 Jan (KNMI day = 00-24 UT)
    days = pd.date_range(f'{YEAR}-01-01', f'{YEAR}-12-31')
    wind = {}
    for stn in sorted(used_knmi):
        g = k25[k25.STN == stn].set_index('D').reindex(days)
        dd = [(-1 if pd.isna(v) else int(v)) for v in g.DDVEC]
        fg = [(-1 if pd.isna(v) else int(v)) for v in g.FG]
        wind[str(stn)] = dict(name=knmi_st[stn][2], lat=knmi_st[stn][0], lon=knmi_st[stn][1], dd=dd, fg=fg)
    with open(OUT + f'/wind{YEAR}.json', 'w') as f:
        json.dump(dict(year=YEAR, day0=f'{YEAR}-01-01', note='KNMI daily: dd = DDVEC vector-mean wind direction (degrees, 0 = calm/variable), fg = FG daily mean wind speed (0.1 m/s); day = 00-24 UT; -1 = missing',
                       source='KNMI daily weather station data (daggegevens)', st=wind), f, separators=(',', ':'))
    print('series', sum(len(v) for v in enc_s.values()), 'stations', len(enc_s), 'knmi', len(used_knmi), file=sys.stderr)


def parse_knmi_stations(path):
    out = {}
    for line in open(path, encoding='latin-1'):
        if not line.startswith('# '):
            if not line.startswith('#'):
                break
            continue
        p = line[2:].split()
        if len(p) >= 5 and p[0].isdigit():
            out[int(p[0])] = (float(p[2]), float(p[1]), ' '.join(p[4:]).strip())
    return out


def hav(a1, o1, a2, o2):
    R = 6371.0
    p1, p2 = math.radians(a1), math.radians(a2)
    dp, dl = p2 - p1, math.radians(o2 - o1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


if __name__ == '__main__':
    main()
