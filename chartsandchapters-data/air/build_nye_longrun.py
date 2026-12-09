"""New Year's Eve strips and long-run annual means for "The Air You Breathe".

Needs stations.csv from build_hourly.py. Writes into chartsandchapters/air/:
  nye.csv      hourly NO2 and PM2.5 from 31 Dec 18:00 to 1 Jan 06:00 (local winter time = UTC+1, 13 hours)
               for each turn of the year 2019->20 .. 2025->26, for the stations in stations.csv.
               st = V (validated, both nights from "Vastgesteld-jaar") or P (1 Jan 2026 hours are RIVM's
               provisional "Actueel-jaar" data).
  nyewind.csv  KNMI daily mean wind speed (FG, 0.1 m/s) on 31 Dec and 1 Jan for each KNMI station used.
  longrun.csv  annual mean NO2 and PM2.5 (validated RIVM statistics, hourly-based mean where it exists,
               otherwise the daily-based mean; only years RIVM flags as having enough valid data) for each
               station in stations.csv, plus the national median per station group and year
               (key NL:traffic / NL:urban / NL:rural; n = number of stations in the median).

Run with:  python3 -I build_nye_longrun.py
"""
import io, sys, zipfile
import numpy as np, pandas as pd

RAW = '/tmp/claude-0/s/835100779611/scratchpad/raw/air'
OUT = '/home/user/arian-shafa.xyz/chartsandchapters/air'
TURNS = list(range(2019, 2026))  # 2019 means the night 31 Dec 2019 -> 1 Jan 2020
HOURS_31 = [18, 19, 20, 21, 22, 23]
HOURS_01 = [0, 1, 2, 3, 4, 5, 6]


def lines_from(year, comp):
    """Yield data lines of a validated year file (inside the year's zip), or the provisional Jan 2026 file."""
    if year == 2026:
        with open(f'{RAW}/rivm/act/2026_01_{comp}.csv', encoding='utf-8') as f:
            for line in f:
                yield line
        return
    if year == 2025:
        with open(f'{RAW}/rivm/2025/2025_{comp}.csv', encoding='utf-8') as f:
            for line in f:
                yield line
        return
    z = zipfile.ZipFile(f'{RAW}/rivm/{year}/{year}.zip')
    with z.open(f'{year}_{comp}.csv') as raw:
        for line in io.TextIOWrapper(raw, encoding='utf-8'):
            yield line


def nye(stations):
    keep = set(stations.id)
    want = {}  # (year, comp) -> set of timestamp prefixes
    for y in TURNS:
        for comp in ('PM25', 'NO2'):
            want.setdefault((y, comp), set()).update(f'{y}-12-31T{h:02d}:00:00+01:00' for h in HOURS_31)
            want.setdefault((y + 1, comp), set()).update(f'{y + 1}-01-01T{h:02d}:00:00+01:00' for h in HOURS_01)
    vals = {}
    for (year, comp), stamps in sorted(want.items()):
        header = None
        n = 0
        for line in lines_from(year, comp):
            if line.startswith('#') or not line.strip():
                continue
            p = line.rstrip('\n').split(';')
            if header is None:
                header = {k: i for i, k in enumerate(p)}
                continue
            if p[header['meetduur']] != 'uur':
                continue
            t = p[header['begindatumtijd']]
            if t in stamps and p[header['meetlocatie_id']] in keep:
                w = p[header['waarde']]
                if w != '':
                    vals[(p[header['meetlocatie_id']], comp, t)] = float(w)
                    n += 1
        print('read', year, comp, n, file=sys.stderr)
    rows = []
    for y in TURNS:
        stamps = [f'{y}-12-31T{h:02d}:00:00+01:00' for h in HOURS_31] + [f'{y + 1}-01-01T{h:02d}:00:00+01:00' for h in HOURS_01]
        for sid in sorted(keep):
            for comp in ('PM25', 'NO2'):
                v = [vals.get((sid, comp, t)) for t in stamps]
                if sum(x is not None for x in v) < 10:
                    continue
                rows.append(dict(y=y, id=sid, pol=comp, st='P' if y == 2025 else 'V',
                                 v=' '.join('' if x is None else str(int(round(x))) for x in v)))
    df = pd.DataFrame(rows)
    df.to_csv(OUT + '/nye.csv', index=False)
    print(df.groupby(['y', 'pol']).size().unstack(), file=sys.stderr)


def nye_wind(stations):
    kn = pd.concat([pd.read_csv(f, comment='#', header=None, skipinitialspace=True,
                                names=['STN', 'D', 'DDVEC', 'FHVEC', 'FG', 'FHX', 'FHN', 'FHNH', 'FHXH', 'TG'])
                    for f in (f'{RAW}/knmi/knmi_daily_2018_2021.txt', f'{RAW}/knmi/knmi_daily_2022_2026.txt')])
    kn = kn.drop_duplicates(['STN', 'D']).set_index(['STN', 'D'])
    rows = []
    for y in TURNS:
        for stn in sorted(stations.knmi.unique()):
            a = kn.FG.get((stn, int(f'{y}1231')))
            b = kn.FG.get((stn, int(f'{y + 1}0101')))
            rows.append(dict(y=y, knmi=stn, fg31='' if a is None or pd.isna(a) else int(a), fg01='' if b is None or pd.isna(b) else int(b)))
    pd.DataFrame(rows).to_csv(OUT + '/nyewind.csv', index=False)


def longrun(stations):
    ser = pd.read_csv(f'{RAW}/rivm/meta/luchtmeetnet_meetreeksen.csv', sep=';', comment='#').drop_duplicates('meetreeks_id').set_index('meetreeks_id')
    recs = []
    for y in range(1990, 2026):
        st = pd.read_csv(f'{RAW}/rivm/stats/statistieken_vastgesteld_{y}.csv', sep=';', comment='#', low_memory=False)
        st = st[(st['periode(kental)'] == 'jaar') & (st['kental_type'] == 'mean') & st.component.isin(['NO2', 'PM2.5'])]
        st = st[st['voldoende_valide_waarden(EU)'].astype(str).str.upper() == 'TRUE']
        for (sid, comp), g in st.groupby(['meetlocatie_id', 'component']):
            g2 = g[g['meetduur(bron)'] == 'uur']
            if not len(g2):
                g2 = g[g['meetduur(bron)'] == 'dag']
            if not len(g2):
                continue
            r = g2.iloc[0]
            recs.append(dict(year=y, id=sid, pol=comp.replace('.', ''), mean=float(r.waarde), rid=r.meetreeks_id))
    d = pd.DataFrame(recs)
    d['stype'] = d.rid.map(ser.stationstype)
    d['area'] = d.rid.map(ser.gebiedstype)
    d['grp'] = np.where(d.stype == 'verkeer', 'traffic', np.where(d.stype == 'achtergrond', np.where(d.area == 'regionaal', 'rural', 'urban'), 'industrial'))
    rows = []
    keep = set(stations.id)
    for (sid, pol), g in d[d.id.isin(keep)].groupby(['id', 'pol']):
        s = g.set_index('year')['mean']
        y0, y1 = int(s.index.min()), int(s.index.max())
        s = s.reindex(range(y0, y1 + 1))
        rows.append(dict(key=sid, pol=pol, y0=y0, v=' '.join('' if pd.isna(x) else f'{x:.1f}' for x in s), n=''))
    for (grp, pol), g in d[d.grp.isin(['traffic', 'urban', 'rural'])].groupby(['grp', 'pol']):
        m = g.groupby('year')['mean'].agg(['median', 'count'])
        m = m[m['count'] >= 3]
        if not len(m):
            continue
        y0, y1 = int(m.index.min()), int(m.index.max())
        m = m.reindex(range(y0, y1 + 1))
        rows.append(dict(key='NL:' + grp, pol=pol, y0=y0, v=' '.join('' if pd.isna(x) else f'{x:.1f}' for x in m['median']),
                         n=' '.join('' if pd.isna(x) else str(int(x)) for x in m['count'])))
    out = pd.DataFrame(rows)
    out.to_csv(OUT + '/longrun.csv', index=False)
    print(out[out.key.str.startswith('NL:')][['key', 'pol', 'y0']], file=sys.stderr)


if __name__ == '__main__':
    stations = pd.read_csv(OUT + '/stations.csv')
    what = sys.argv[1:] or ['nye', 'wind', 'longrun']
    if 'longrun' in what:
        longrun(stations)
    if 'wind' in what:
        nye_wind(stations)
    if 'nye' in what:
        nye(stations)
