#!/usr/bin/env python3
"""Download the raw data for story 7 (pension) into a scratch folder.

Usage: python3 -I fetch.py RAW_DIR
Sources (all open, see README.md):
  CBS StatLine OData v3 (opendata.cbs.nl): 84842NED, 85445NED, 37360ned, 71950ned, 85694NED
  Eurostat dissemination API (ec.europa.eu): demo_mlexpecedu, hlth_hlye
  European Commission, The 2015 Ageing Report (European Economy 3/2015), PDF on ec.europa.eu
"""
import json
import os
import sys
import urllib.request

RAW = sys.argv[1] if len(sys.argv) > 1 else 'raw'
os.makedirs(RAW, exist_ok=True)
CBS = 'https://opendata.cbs.nl/ODataApi/odata/'


def get(url, path):
    req = urllib.request.Request(url, headers={'User-Agent': 'charts-and-chapters-data-prep'})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    with open(os.path.join(RAW, path), 'wb') as f:
        f.write(data)
    return data


def cbs_table(t, flt=None, select=None):
    """Whole TypedDataSet (follows odata.nextLink) plus metadata and dimension lists."""
    for part in ('TableInfos', 'DataProperties'):
        get(CBS + t + '/' + part, f'{t}_{part}.json')
    props = json.loads(open(os.path.join(RAW, f'{t}_DataProperties.json'), encoding='utf-8').read())['value']
    for p in props:
        if p['Type'] in ('Dimension', 'TimeDimension', 'GeoDimension'):
            get(CBS + t + '/' + p['Key'], f"{t}_{p['Key']}.json")
    url = CBS + t + '/TypedDataSet'
    q = []
    if flt:
        q.append('$filter=' + flt)
    if select:
        q.append('$select=' + select)
    if q:
        url += '?' + '&'.join(q)
    rows, i = [], 0
    while url:
        d = json.loads(get(url, f'{t}_data_{i}.json'))
        rows += d['value']
        url = d.get('odata.nextLink')
        i += 1
    print(t, len(rows), 'rows')


cbs_table('84842NED')   # healthy life expectancy by sex, age, education (CC BY 4.0)
cbs_table('85445NED')   # healthy life expectancy by income and wealth fifth (CC BY 4.0)
# National period life expectancy at 65, 67 and 70 by year (used for the national line and to test interpolation)
cbs_table('37360ned', flt="(LeeftijdOp31December+eq+'16500'+or+LeeftijdOp31December+eq+'16700'+or+LeeftijdOp31December+eq+'17000')",
          select='Geslacht,LeeftijdOp31December,Perioden,Levensverwachting_4')
# National healthy life expectancy since 1981 (age 65 only)
cbs_table('71950ned', flt="LeeftijdOp31December+eq+'16500'")
# AOW (state pension) age schedule lives in the definition of the 'Leeftijd' dimension of 85694NED
for part in ('TableInfos', 'Leeftijd'):
    get(CBS + '85694NED/' + part, f'85694NED_{part}.json')

ES = 'https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/'
for ds in ('demo_mlexpecedu', 'hlth_hlye'):
    get(ES + ds + '?format=TSV&compressed=true', ds + '.tsv.gz')
    print(ds, 'ok')

# The 2015 Ageing Report: Table II.1.4 (PDF page 85, printed page 65) holds statutory retirement ages in 2013.
# Read by hand into eu_pension_2013.csv.
get('https://ec.europa.eu/economy_finance/publications/european_economy/2015/pdf/ee3_en.pdf', 'ageing_report_2015.pdf')
print('Ageing Report 2015 ok')
