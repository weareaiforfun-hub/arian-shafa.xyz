"""Build the data files for "The Compute Mountain" (chartsandchapters/compute/).

Usage:  python3 -I build.py <raw folder> <output folder>
  raw folder:    where fetch.sh saved the downloads
  output folder: chartsandchapters/compute

Writes models.csv, hw.csv, bench.csv, elec.csv and meta.json. Only open data is written:
Epoch AI (CC BY 4.0) and Ember via Our World in Data (CC BY 4.0). Epoch's inference-price
CSVs (which include Artificial Analysis data, non-commercial terms) are NOT used, and
Epoch's *_external.csv benchmark files (third-party licences) are NOT used.
"""
import csv, io, json, math, sys, zipfile, datetime, collections

RAW, OUT = sys.argv[1], sys.argv[2]


def sig(v, n=3):
    """Round to n significant figures and print compactly ('' for missing)."""
    if v is None or v == '':
        return ''
    v = float(v)
    if v == 0:
        return '0'
    s = f'{v:.{n}g}'
    if 'e' in s:
        m, e = s.split('e')
        s = f'{m}e{int(e)}'
    return s


def num(s):
    s = (s or '').strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_csv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- models
allm = read_csv(f'{RAW}/all_ai_models.csv')
notable = {r['Model'] for r in read_csv(f'{RAW}/notable_ai_models.csv')}
frontier_csv = {r['Model'] for r in read_csv(f'{RAW}/frontier_ai_models.csv')}

DOM = {  # Epoch domain -> story group. L language & multimodal, V vision/images/video, S science, O other
    'Language': 'L', 'Multimodal': 'L', 'Search': 'L',
    'Vision': 'V', 'Image generation': 'V', 'Video': 'V', '3D modeling': 'V',
    'Biology': 'S', 'Earth science': 'S', 'Materials science': 'S', 'Mathematics': 'S', 'Medicine': 'S',
    'Chemistry': 'S', 'Physics': 'S',
}


def dom_group(domain):
    ds = [d.strip() for d in domain.split(',') if d.strip()]
    if not ds:
        return 'O'
    if 'Language' in ds or 'Multimodal' in ds:
        return 'L'
    return DOM.get(ds[0], 'O')


CTY = {'United States of America': 'US', 'China': 'CN', 'United Kingdom': 'GB', 'France': 'FR', 'Canada': 'CA',
       'South Korea': 'KR', 'Germany': 'DE', 'Switzerland': 'CH', 'Singapore': 'SG', 'Hong Kong': 'HK', 'Japan': 'JP',
       'Israel': 'IL', 'Netherlands': 'NL', 'India': 'IN', 'United Arab Emirates': 'AE', 'Russia': 'RU', 'Spain': 'ES',
       'Australia': 'AU', 'Multinational': 'XX', 'Italy': 'IT', 'Saudi Arabia': 'SA', 'Sweden': 'SE', 'Poland': 'PL',
       'Taiwan': 'TW', 'Austria': 'AT', 'Finland': 'FI', 'Lebanon': 'LB', 'Czechia': 'CZ', 'Denmark': 'DK',
       'Belgium': 'BE', 'Greece': 'GR', 'Iceland': 'IS', 'Thailand': 'TH', 'Vietnam': 'VN', 'Ireland': 'IE',
       'Ukraine': 'UA', 'Bulgaria': 'BG', 'Macao': 'MO', 'Croatia': 'HR', 'Hungary': 'HU', 'Portugal': 'PT',
       'Lithuania': 'LT', 'Argentina': 'AR', 'Norway': 'NO', 'Brazil': 'BR', 'Turkey': 'TR', 'Estonia': 'EE',
       'Iran': 'IR', 'Indonesia': 'ID', 'Malaysia': 'MY', 'Mexico': 'MX', 'Chile': 'CL', 'Egypt': 'EG',
       'Qatar': 'QA', 'Pakistan': 'PK', 'Slovenia': 'SI', 'Romania': 'RO', 'Luxembourg': 'LU', 'Kazakhstan': 'KZ'}

# Organisation groups used by the "Highlight" control (an organisation can belong to one group).
ORG_RULES = [
    ('openai', ['OpenAI']),
    ('google', ['Google', 'DeepMind', 'Google DeepMind', 'Google Brain', 'Google Research']),
    ('meta', ['Meta AI', 'Facebook AI Research', 'Facebook', 'Meta']),
    ('microsoft', ['Microsoft', 'Microsoft Research', 'Microsoft Research Asia']),
    ('anthropic', ['Anthropic']), ('xai', ['xAI']), ('nvidia', ['Nvidia', 'NVIDIA']),
    ('alibaba', ['Alibaba', 'Alibaba Cloud', 'Alibaba Group', 'Alibaba DAMO Academy', 'Qwen']),
    ('deepseek', ['DeepSeek']), ('baidu', ['Baidu']), ('huawei', ['Huawei', "Huawei Noah's Ark Lab"]),
    ('bytedance', ['ByteDance']), ('tencent', ['Tencent']), ('mistral', ['Mistral AI']),
    ('moonshot', ['Moonshot']), ('zhipu', ['Z.ai (Zhipu AI)']), ('amazon', ['Amazon']), ('apple', ['Apple']),
    ('ibm', ['IBM', 'IBM Research']), ('tsinghua', ['Tsinghua University']), ('stanford', ['Stanford University']),
    ('cmu', ['Carnegie Mellon University (CMU)']), ('mit', ['Massachusetts Institute of Technology (MIT)']),
    ('berkeley', ['University of California (UC) Berkeley']), ('toronto', ['University of Toronto']),
]
ORG_MAP = {name: key for key, names in ORG_RULES for name in names}


def frac_year(d):
    y, m, dd = map(int, d.split('-'))
    return y + (datetime.date(y, m, dd).timetuple().tm_yday - 0.5) / 365.25


models, unknown_cty = [], collections.Counter()
for r in allm:
    c = num(r['Training compute (FLOP)'])
    if c is None or c <= 0 or not r['Publication date'].strip():
        continue
    orgs = [o.strip().replace('\n', ' ') for o in r['Organization'].split(',') if o.strip()]
    uorgs = list(dict.fromkeys(orgs))
    org_txt = ', '.join(uorgs[:3]) + (f' +{len(uorgs) - 3} more' if len(uorgs) > 3 else '')
    og = sorted({ORG_MAP[o] for o in uorgs if o in ORG_MAP})
    ctys = []
    for cn in r['Country (of organization)'].split(','):
        cn = cn.strip()
        if not cn:
            continue
        if cn not in CTY:
            unknown_cty[cn] += 1
        code = CTY.get(cn, cn)
        if code not in ctys:
            ctys.append(code)
    cats = {x.strip() for x in r['Organization categorization'].split(',') if x.strip()}
    if cats == {'Industry'}:
        cat = 'I'
    elif cats == {'Academia'}:
        cat = 'A'
    elif 'Industry' in cats and 'Academia' in cats:
        cat = 'M'
    elif cats:
        cat = 'O'  # government, research collective, non-profit and their mixes
    else:
        cat = ''
    flags = ('n' if r['Model'] in notable else '') + ('f' if r['Frontier model'] == 'True' else '')
    dom_raw = ','.join(dict.fromkeys(d.strip() for d in r['Domain'].split(',') if d.strip()))
    hw = r['Training hardware'].split(',')[0].strip()
    models.append({
        'm': r['Model'].strip(), 'd': r['Publication date'].strip(), 'g': dom_group(r['Domain']), 'dm': dom_raw,
        'c': sig(c), 'cf': (r['Confidence'] or '')[:1], 'f': flags, 'org': org_txt, 'og': '|'.join(og),
        'cty': '|'.join(ctys), 'cat': cat, 'p': sig(num(r['Parameters'])), 'ds': sig(num(r['Training dataset size (total)'])),
        'hw': hw, 'hq': sig(num(r['Hardware quantity'])), 'th': sig(num(r['Training time (hours)'])),
        'mfu': sig(num(r['Hardware utilization (MFU)']), 2), 'cost': sig(num(r['Training compute cost (2023 USD)'])),
        'pw': sig(num(r['Training power draw (W)'])), 'ow': {'Yes': 'Y', 'No': 'N'}.get(r['Open model weights?'], ''),
    })
models.sort(key=lambda x: (x['d'], x['m']))
for i, mrow in enumerate(models):
    mrow['id'] = i
cols = ['id', 'm', 'd', 'g', 'dm', 'c', 'cf', 'f', 'org', 'og', 'cty', 'cat', 'p', 'ds', 'hw', 'hq', 'th', 'mfu', 'cost', 'pw', 'ow']
with open(f'{OUT}/models.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n')
    w.writeheader()
    w.writerows(models)
if unknown_cty:
    print('countries without a code (kept as names):', dict(unknown_cty))

# ---------------------------------------------------------------- hardware
hw_rows = []
used_hw = {m['hw'] for m in models if m['hw']}
for r in read_csv(f'{RAW}/ml_hardware.csv'):
    if not r['Release date'].strip():
        continue
    hw_rows.append({
        'n': r['Hardware name'].strip(), 'mf': r['Manufacturer'].strip(), 't': r['Type'].strip(), 'd': r['Release date'].strip(),
        'usd': sig(num(r['Release price (USD)'])), 'fp32': sig(num(r['FP32 (single precision) performance (FLOP/s)'])),
        'fp16': sig(num(r['FP16 (half precision) performance (FLOP/s)'])),
        't16': sig(num(r['Tensor-FP16/BF16 performance (FLOP/s)'])), 'fp8': sig(num(r['FP8 performance (FLOP/s)'])),
        'tdp': sig(num(r['TDP (W)'])),
    })
hw_rows.sort(key=lambda x: x['d'])
with open(f'{OUT}/hw.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(hw_rows[0].keys()), lineterminator='\n')
    w.writeheader()
    w.writerows(hw_rows)
hw_names = {h['n'] for h in hw_rows}
print('hardware used by models but missing from the hardware table:', sorted(used_hw - hw_names)[:30])

# ---------------------------------------------------------------- benchmarks (Epoch's own runs only)
z = zipfile.ZipFile(f'{RAW}/bench/benchmark_data.zip')
bmeta_all = list(csv.DictReader(io.StringIO(z.read('benchmark_metadata.csv').decode('utf-8'))))
mmeta = {r['model_version']: r for r in csv.DictReader(io.StringIO(z.read('model_metadata.csv').decode('utf-8'))) if r['model_version']}
model_names = {m['m'] for m in models}
BENCH = [  # key, file, label
    ('gpqa', 'gpqa_diamond.csv', 'GPQA Diamond'),
    ('math5', 'math_level_5.csv', 'MATH Level 5'),
    ('aime', 'otis_mock_aime_2024_2025.csv', 'OTIS Mock AIME 2024–25'),
    ('swe', 'swe_bench_verified.csv', 'SWE-bench Verified'),
    ('fm', 'frontiermath.csv', 'FrontierMath Tiers 1–3'),
]
bench_rows, bench_meta = [], []
for key, fn, label in BENCH:
    rows = list(csv.DictReader(io.StringIO(z.read(fn).decode('utf-8'))))
    best = {}
    for r in rows:
        s = num(r['Best score (across scorers)']) if r.get('Best score (across scorers)') else num(r['mean_score'])
        d = (r['Release date'] or '').strip()
        if s is None or not d:
            continue
        mv = r['Model version'].strip()
        meta = mmeta.get(mv, {})
        grp = meta.get('model_group', '') or ''
        name = meta.get('display_name') or grp or mv
        k = grp or mv
        if k not in best or s > best[k]['s']:
            best[k] = {'b': key, 'm': name, 'g': grp if grp in model_names else '', 'd': d, 's': round(s, 3), 'org': r['Organization'].strip()}
    bench_rows += sorted(best.values(), key=lambda x: x['d'])
    md = next((v for v in bmeta_all if v['source_file'] == fn), None)
    if key == 'swe':
        md = next(v for v in bmeta_all if v['benchmark'] == 'SWE-Bench verified')
    bench_meta.append({'key': key, 'label': label, 'released': md['release_date'], 'random': float(md['random_baseline']),
                       'ceiling': float(md['score_ceiling']), 'n': len(best)})
with open(f'{OUT}/bench.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['b', 'm', 'g', 'd', 's', 'org'], lineterminator='\n')
    w.writeheader()
    w.writerows(bench_rows)

# ---------------------------------------------------------------- electricity (Ember via OWID)
def owid(zipname):
    zz = zipfile.ZipFile(f'{RAW}/owid/{zipname}')
    name = [i.filename for i in zz.infolist() if i.filename.endswith('.csv')][0]
    out = {}
    for r in csv.DictReader(io.StringIO(zz.read(name).decode('utf-8'))):
        code = r['Code']
        if not code or (code.startswith('OWID_') and code != 'OWID_WRL'):
            continue
        v = num(list(r.values())[3])
        if v is None:
            continue
        out.setdefault(code, {'name': r['Entity'], 'y': {}})['y'][int(r['Year'])] = v
    return out


dem, pc, ci = owid('electricity-demand.zip'), owid('per-capita-electricity-demand.zip'), owid('carbon-intensity-electricity.zip')
elec = []
for code, v in dem.items():
    years = [y for y in v['y'] if y in pc.get(code, {}).get('y', {})]
    if not years:
        continue
    y = max(years)
    cy = ci.get(code, {}).get('y', {})
    elec.append({'code': 'WLD' if code == 'OWID_WRL' else code, 'name': v['name'], 'y': y, 'twh': sig(v['y'][y], 4),
                 'kwh': sig(pc[code]['y'][y], 4), 'gco2': sig(cy.get(y), 3) if cy.get(y) is not None else ''})
elec.sort(key=lambda x: x['name'])
with open(f'{OUT}/elec.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['code', 'name', 'y', 'twh', 'kwh', 'gco2'], lineterminator='\n')
    w.writeheader()
    w.writerows(elec)

# ---------------------------------------------------------------- meta
cov = {
    'all_models': len(allm),
    'with_compute': len(models),
    'with_cost_all': sum(1 for r in allm if num(r['Training compute cost (2023 USD)'])),
    'with_power_all': sum(1 for r in allm if num(r['Training power draw (W)'])),
    'notable_total': len(notable), 'frontier_total': len(frontier_csv),
}
meta = {
    'built': datetime.date.today().isoformat(),
    'coverage': cov,
    'bench': bench_meta,
    'sources': {
        'epoch_models': 'https://epoch.ai/data/ai-models', 'epoch_hardware': 'https://epoch.ai/data/machine-learning-hardware',
        'epoch_bench': 'https://epoch.ai/benchmarks/use-this-data', 'ember_owid': 'https://ourworldindata.org/grapher/electricity-demand',
    },
}
with open(f'{OUT}/meta.json', 'w', encoding='utf-8') as f:
    json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))

print('models', len(models), 'hw', len(hw_rows), 'bench', len(bench_rows), 'elec', len(elec))
print(json.dumps(meta['coverage']))
