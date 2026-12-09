#!/usr/bin/env python3
"""Download the raw data for "The Passport Premium" (Charts & Chapters, story 5).

Run with:  python3 -I fetch.py [RAW_DIR]
RAW_DIR defaults to /tmp/claude-0/s/835100779611/scratchpad/raw/passport (never committed).

Every response is cached on disk: re-running only fetches what is missing.
Requests are made one at a time with a pause between them (the PIP API asks
clients to respect its caching; we never hit it in parallel).

Sources
  * World Bank Poverty and Inequality Platform (PIP) API, https://api.worldbank.org/pip/v1/
    (licence CC BY 4.0, stated in the API's own OpenAPI spec: /pip/v1/openapi.json -> info.license)
  * World Bank World Development Indicators API, https://api.worldbank.org/v2/
    PA.NUS.PRVT.PP (PPP conversion factor, private consumption, LCU per international $)
    FP.CPI.TOTL (consumer price index, 2010 = 100), and the WDI "CurrencyUnit" country metadata.
    (licence CC BY 4.0, World Bank summary terms of use)
"""
import json, os, sys, time, urllib.request, urllib.error

RAW = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/835100779611/scratchpad/raw/passport'
PIP = 'https://api.worldbank.org/pip/v1/'
WDI = 'https://api.worldbank.org/v2/'
PAUSE = 0.6  # seconds between requests
YEARS = list(range(1990, 2026))  # lined-up years (2025 is a nowcast in this PIP release)
POPSHARES = [k / 100 for k in range(1, 100)]  # 1%..99%: PIP returns the line at which this share is poor


def get(url, path, tries=5, timeout=300):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, 'rb').read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'charts-and-chapters-dataprep/1.0'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            if not body:
                raise IOError('empty body')
            with open(path + '.part', 'wb') as f:
                f.write(body)
            os.replace(path + '.part', path)
            time.sleep(PAUSE)
            return body
        except (urllib.error.URLError, IOError, TimeoutError) as e:
            wait = 5 * (i + 1)
            print('  retry', i + 1, url[:120], e, '- waiting', wait, 's', file=sys.stderr)
            time.sleep(wait)
    raise SystemExit('failed: ' + url)


def popshare_q():
    return '&'.join('popshare=%.2f' % p for p in POPSHARES)


def main():
    os.makedirs(RAW, exist_ok=True)
    # 1. PIP metadata: versions, citation, licence (OpenAPI), country table
    get(PIP + 'versions', os.path.join(RAW, 'pip_versions.json'))
    get(PIP + 'citation', os.path.join(RAW, 'pip_citation.json'))
    get(PIP + 'openapi.json', os.path.join(RAW, 'openapi.json'))
    get(PIP + 'aux?table=countries&format=csv', os.path.join(RAW, 'pip_countries.csv'))
    get(PIP + 'aux?table=ppp&format=csv', os.path.join(RAW, 'pip_ppp.csv'))
    get(PIP + 'aux?table=cpi&format=csv', os.path.join(RAW, 'pip_cpi.csv'))
    get(PIP + 'poverty-lines?format=json', os.path.join(RAW, 'pip_povlines.json'))  # $3.00 is the default line
    # 2. Every survey (country x survey year x welfare type x reporting level), with mean, median, Gini
    get(PIP + 'pip?country=all&year=all&povline=3&format=csv', os.path.join(RAW, 'pip_surveys.csv'))
    # 3. Regional/world aggregates at the $3.00 line, every year (used to check our rebuilt world distribution)
    get(PIP + 'pip-grp?country=all&year=all&povline=3&group_by=wb&format=csv', os.path.join(RAW, 'pip_grp_3.csv'))

    # 4. Survey-year percentiles: latest survey of every country, 99 quantiles via popshare
    import csv
    rows = list(csv.DictReader(open(os.path.join(RAW, 'pip_surveys.csv'), encoding='utf-8')))
    latest = {}
    for r in rows:
        y = float(r['reporting_year'])
        c = r['country_code']
        if c not in latest or y > latest[c]:
            latest[c] = y
    for c in sorted(latest):
        y = int(latest[c])
        get(PIP + 'pip?country=%s&year=%d&%s&format=csv' % (c, y, popshare_q()),
            os.path.join(RAW, 'svy', '%s_%d.csv' % (c, y)))
    print('survey percentiles:', len(latest), 'countries')

    # 5. Lined-up ("fill gaps") percentiles for every economy and every year 1990-2025
    for y in YEARS:
        get(PIP + 'pip?country=all&year=%d&fill_gaps=true&%s&format=csv' % (y, popshare_q()),
            os.path.join(RAW, 'lineup', '%d.csv' % y))
        print('lineup', y)

    # 6. WDI: PPP (private consumption) 2021, CPI 2015-2025, currency names
    get(WDI + 'country/all/indicator/PA.NUS.PRVT.PP?date=2021&format=json&per_page=20000',
        os.path.join(RAW, 'wdi_ppp_prvt_2021.json'))
    get(WDI + 'country/all/indicator/FP.CPI.TOTL?date=2015:2025&format=json&per_page=20000',
        os.path.join(RAW, 'wdi_cpi.json'))
    get(WDI + 'sources/2/country/all/metatypes/CurrencyUnit?format=json&per_page=20000',
        os.path.join(RAW, 'wdi_currency.json'))
    get(WDI + 'country?format=json&per_page=400', os.path.join(RAW, 'wdi_countries.json'))
    print('done')


if __name__ == '__main__':
    main()
