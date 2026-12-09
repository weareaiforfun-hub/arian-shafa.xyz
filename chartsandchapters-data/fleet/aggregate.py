"""Aggregate one year of GFW fleet-monthly 0.1-degree files into small intermediate tables.

Usage: python3 -I aggregate.py <fleet-monthly-zip> <work-dir>
Reads the zip one monthly CSV at a time (never unpacks it to disk) and writes <work-dir>/agg-<year>.npz
and <work-dir>/agg-<year>-*.csv.gz. Needs zonegrid.npy from zones.py in <work-dir>.
"""
import sys, os, re, zipfile
import numpy as np
import pandas as pd

ZIP, WORK = sys.argv[1], sys.argv[2]
year = int(re.search(r'(\d{4})\.zip$', ZIP).group(1))
G = np.load(os.path.join(WORK, 'zonegrid.npy'))
GEAR = {'trawlers': 'trawl', 'drifting_longlines': 'longline',
        'seiners': 'seine', 'purse_seines': 'seine', 'tuna_purse_seines': 'seine', 'other_purse_seines': 'seine', 'other_seines': 'seine',
        'squid_jigger': 'squid',
        'fixed_gear': 'fixed', 'set_gillnets': 'fixed', 'set_longlines': 'fixed', 'pots_and_traps': 'fixed',
        'fishing': 'other', 'pole_and_line': 'other', 'trollers': 'other', 'dredge_fishing': 'other'}
GROUPS = ['trawl', 'longline', 'seine', 'squid', 'fixed', 'other']
GI = {g: i for i, g in enumerate(GROUPS)}

grid05 = np.zeros((len(GROUPS), 360, 720), dtype=np.float64)   # fishing hours per 0.5-degree cell per gear group
seen01 = np.zeros((1800, 3600), dtype=bool)                     # 0.1-degree cells with any apparent fishing
zfg, fc1, fmg = [], [], []
unknown_gear = set()
with zipfile.ZipFile(ZIP) as z:
    names = sorted(n for n in z.namelist() if n.endswith('.csv'))
    for n in names:
        with z.open(n) as fh:
            df = pd.read_csv(fh, usecols=['month', 'cell_ll_lat', 'cell_ll_lon', 'flag', 'geartype', 'fishing_hours'],
                             dtype={'month': np.int16, 'cell_ll_lat': np.float64, 'cell_ll_lon': np.float64, 'flag': 'string',
                                    'geartype': 'string', 'fishing_hours': np.float64})
        df = df[df.fishing_hours > 0]
        df['flag'] = df['flag'].fillna('UNKNOWN')
        il = np.rint((df.cell_ll_lat.values + 90) * 10).astype(np.int32).clip(0, 1799)
        jl = np.rint((df.cell_ll_lon.values + 180) * 10).astype(np.int32).clip(0, 3599)
        g = df.geartype.map(GEAR)
        unknown_gear |= set(df.geartype[g.isna()].dropna().unique())
        g = g.fillna('other')
        gi = g.map(GI).values.astype(np.int32)
        fh = df.fishing_hours.values
        np.add.at(grid05, (gi, il // 5, jl // 5), fh)
        seen01[il, jl] = True
        zone = G[il, jl]
        cell1 = (il // 10) * 360 + (jl // 10)
        t = pd.DataFrame({'zone': zone, 'flag': df.flag.values, 'gear': g.values, 'cell1': cell1, 'fh': fh, 'month': df.month.values})
        zfg.append(t.groupby(['zone', 'flag', 'gear'], observed=True).fh.sum().reset_index())
        fc1.append(t.groupby(['flag', 'gear', 'cell1'], observed=True).fh.sum().reset_index())
        fmg.append(t.groupby(['flag', 'gear', 'month'], observed=True).fh.sum().reset_index())
        print(year, n, len(df), flush=True)

zfg = pd.concat(zfg).groupby(['zone', 'flag', 'gear']).fh.sum().reset_index()
fc1 = pd.concat(fc1).groupby(['flag', 'gear', 'cell1']).fh.sum().reset_index()
fmg = pd.concat(fmg).groupby(['flag', 'gear', 'month']).fh.sum().reset_index()
np.savez_compressed(os.path.join(WORK, f'agg-{year}.npz'), grid05=grid05.astype(np.float32), seen01=seen01)
zfg.to_csv(os.path.join(WORK, f'agg-{year}-zfg.csv.gz'), index=False)
fc1.to_csv(os.path.join(WORK, f'agg-{year}-fc1.csv.gz'), index=False)
fmg.to_csv(os.path.join(WORK, f'agg-{year}-fmg.csv.gz'), index=False)
print('DONE', year, 'total fishing hours', round(zfg.fh.sum()), 'unknown gear labels', sorted(unknown_gear), flush=True)
