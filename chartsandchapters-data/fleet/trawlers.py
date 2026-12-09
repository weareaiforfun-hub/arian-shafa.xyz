"""Chapter 4: monthly fishing-hour maps for three FLEET AGGREGATES of large trawlers in 2024.

Groups (vessel_class_gfw == 'trawlers', length_m_gfw from fishing-vessels-v3.csv, year 2024 rows):
  eu80  : flagged to an EU member state, 80 m or longer
  nld80 : flagged to the Netherlands, 80 m or longer
  all100: any flag, 100 m or longer
Only sums over each whole group are written (1-degree cells per month); no vessel identifiers leave this script.

Usage: python3 -I trawlers.py <fishing-vessels-v3.csv> <mmsi-daily-csvs-10-v3-2024.zip> <work-dir>
Writes <work-dir>/trawl-2024.csv.gz (group, month, cell1, zone, fishing_hours) and trawl-years.csv (from the vessel file).
"""
import sys, os, zipfile
import numpy as np
import pandas as pd

VES, ZIP, WORK = sys.argv[1:4]
EU = ['AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA', 'LVA', 'LTU', 'LUX', 'MLT',
      'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE']
v = pd.read_csv(VES, low_memory=False, usecols=['mmsi', 'year', 'flag_gfw', 'vessel_class_gfw', 'length_m_gfw', 'fishing_hours'])
tr = v[v.vessel_class_gfw == 'trawlers']
GROUPS = {
    'eu80': lambda d: d.flag_gfw.isin(EU) & (d.length_m_gfw >= 80),
    'nld80': lambda d: (d.flag_gfw == 'NLD') & (d.length_m_gfw >= 80),
    'all100': lambda d: d.length_m_gfw >= 100,
}
# yearly fleet totals (vessel counts and fishing hours) for every year, straight from the vessel file
rows = []
for g, f in GROUPS.items():
    s = tr[f(tr)]
    for y, d in s.groupby('year'):
        rows.append((g, int(y), int(d.mmsi.nunique()), round(float(d.fishing_hours.sum()))))
pd.DataFrame(rows, columns=['group', 'year', 'vessels', 'fishing_hours']).to_csv(os.path.join(WORK, 'trawl-years.csv'), index=False)

t24 = tr[tr.year == 2024]
members = {g: set(t24[f(t24)].mmsi.astype(np.int64)) for g, f in GROUPS.items()}
allm = set().union(*members.values())
print({g: len(m) for g, m in members.items()})
G = np.load(os.path.join(WORK, 'zonegrid.npy'))
out = []
with zipfile.ZipFile(ZIP) as z:
    for n in sorted(x for x in z.namelist() if x.endswith('.csv')):
        with z.open(n) as fh:
            df = pd.read_csv(fh, usecols=['date', 'cell_ll_lat', 'cell_ll_lon', 'mmsi', 'fishing_hours'])
        df = df[(df.fishing_hours > 0) & df.mmsi.isin(allm)]
        if not len(df):
            continue
        il = np.rint((df.cell_ll_lat.values + 90) * 10).astype(np.int32).clip(0, 1799)
        jl = np.rint((df.cell_ll_lon.values + 180) * 10).astype(np.int32).clip(0, 3599)
        df = df.assign(month=df.date.str.slice(5, 7).astype(int), cell1=(il // 10) * 360 + (jl // 10), zone=G[il, jl])
        for g, m in members.items():
            s = df[df.mmsi.isin(m)]
            if len(s):
                out.append(s.groupby(['month', 'cell1', 'zone']).fishing_hours.sum().reset_index().assign(group=g))
o = pd.concat(out).groupby(['group', 'month', 'cell1', 'zone']).fishing_hours.sum().reset_index()
o.to_csv(os.path.join(WORK, 'trawl-2024.csv.gz'), index=False)
print(o.groupby('group').fishing_hours.sum())
