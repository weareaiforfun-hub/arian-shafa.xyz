"""Build the processed data files for Charts & Chapters story 9, "Risk, Counted in People".

Run from anywhere with:  python3 -I build.py RAW_DIR OUT_DIR
  RAW_DIR  folder holding the downloads made by fetch.sh
  OUT_DIR  chartsandchapters/risk

Writes lt.csv, causes.csv, nltime.csv and curated.json (see README.md for the field list).
"""
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jsonstat  # noqa: E402

RAW, OUT = sys.argv[1], sys.argv[2]

NAMES = {
    'BE': 'Belgium', 'BG': 'Bulgaria', 'CZ': 'Czechia', 'DK': 'Denmark', 'DE': 'Germany', 'EE': 'Estonia',
    'IE': 'Ireland', 'EL': 'Greece', 'ES': 'Spain', 'FR': 'France', 'HR': 'Croatia', 'IT': 'Italy',
    'CY': 'Cyprus', 'LV': 'Latvia', 'LT': 'Lithuania', 'LU': 'Luxembourg', 'HU': 'Hungary', 'MT': 'Malta',
    'NL': 'Netherlands', 'AT': 'Austria', 'PL': 'Poland', 'PT': 'Portugal', 'RO': 'Romania', 'SI': 'Slovenia',
    'SK': 'Slovakia', 'FI': 'Finland', 'SE': 'Sweden', 'IS': 'Iceland', 'NO': 'Norway', 'CH': 'Switzerland',
    'EU27_2020': 'EU-27 average',
}
EUROSTAT_GEOS = [g for g in NAMES if g != 'NL']   # NL comes from CBS
SMALL = {'CY', 'IS', 'LU', 'MT'}                    # under 1 million people: pool the latest three years

# 21 age bands shared by Eurostat hlth_cd_aro and CBS 7052_95
BANDS = [('Y_LT1', [0], '10010'), ('Y1-4', range(1, 5), '51300')]
CBS_KEYS = ['70200', '70300', '70400', '70500', '70600', '70700', '70800', '70900', '71000', '71100',
            '71200', '71300', '71400', '71500', '71600', '71700', '71800', '71900']
for i, lo in enumerate(range(5, 95, 5)):
    BANDS.append(('Y%d-%d' % (lo, lo + 4), range(lo, lo + 5), CBS_KEYS[i]))
BANDS.append(('Y_GE95', range(95, 101), '22000'))
assert len(BANDS) == 21

GROUPS = ['circ', 'cancer', 'resp', 'brain', 'acc', 'suic', 'birth']   # 'other' = total minus these
EXTRA = ['tra', 'fal', 'asl', 'mat']
ES_MAP = {'tot': ['TOTAL'], 'circ': ['I'], 'cancer': ['C00-D48'], 'resp': ['J'], 'brain': ['F', 'G_H'],
          'acc': ['ACC'], 'suic': ['X60-X84_Y870'], 'birth': ['P', 'Q'],
          'tra': ['V_Y85'], 'fal': ['W00-W19'], 'asl': ['X85-Y09_Y871'], 'mat': ['O']}
CBS_MAP = {'tot': ['TotaalOnderliggendeDoodsoorzaken_1'], 'circ': ['TotaalZiektenVanHartEnVaatstelsel_43'],
           'cancer': ['TotaalNieuwvormingen_8'], 'resp': ['TotaalZiektenVanDeAdemhalingsorganen_50'],
           'brain': ['TotaalPsychischeStoornissen_35', 'TotaalZiektenZenuwstelselEnZintuigen_39'],
           'acc': ['TotaalOngevallen_81'], 'suic': ['k_172Zelfdoding_89'],
           'birth': ['k_14AandoeningenVDPerinatalePeriode_71', 'TotaalAangeborenAfwijkingen_72'],
           'tra': ['TotaalVervoersongevallen_82'], 'fal': ['k_1712AccidenteleVal_85'],
           'asl': ['k_173MoordEnDoodslag_90'], 'mat': ['k_13ZwangerschapBevallingEnKraambed_70']}
COLS = ['tot'] + GROUPS + EXTRA

missing = []

# ---------- Eurostat deaths (residents) ----------
aro = {}
for y in ('2021', '2022', '2023'):
    ids, v, _ = jsonstat.read(os.path.join(RAW, 'aro_%s.json' % y))
    ix = {k: ids.index(k) for k in ids}
    for key, val in v.items():
        aro[(key[ix['geo']], key[ix['sex']], key[ix['age']], key[ix['icd10']], y)] = val

ids, pj, _ = jsonstat.read(os.path.join(RAW, 'pjan.json'))
pix = {k: ids.index(k) for k in ids}
pop1 = {}
for key, val in pj.items():
    pop1[(key[pix['geo']], key[pix['sex']], key[pix['age']], key[pix['time']])] = val


def pjan_age(a):
    return 'Y_LT1' if a == 0 else ('Y_OPEN' if a == 100 else 'Y%d' % a)


def avg_pop(geo, sex, ages, year):
    """Mid-year population approximated as the mean of 1 January of `year` and of `year + 1`."""
    tot = 0.0
    for a in ages:
        vals = [pop1.get((geo, sex, pjan_age(a), str(int(year) + k))) for k in (0, 1)]
        if None in vals:
            missing.append(('pjan', geo, sex, a, year))
            vals = [x for x in vals if x is not None] or [0]
        tot += sum(vals) / len(vals)
    return tot


causes_rows = []
suppressed = []
for geo in EUROSTAT_GEOS:
    years = ['2021', '2022', '2023'] if geo in SMALL else ['2023']
    for sex in ('F', 'M'):
        for b, (es_age, ages, _) in enumerate(BANDS):
            row = {'g': geo, 's': sex, 'b': b}
            row['pop'] = round(sum(avg_pop(geo, sex, ages, y) for y in years) / len(years))
            # Eurostat suppresses whole age bands as confidential in some small countries: keep them blank
            if any((geo, sex, es_age, 'TOTAL', y) not in aro for y in years):
                suppressed.append((geo, sex, es_age))
                for col in COLS:
                    row[col] = None
                causes_rows.append(row)
                continue
            for col in COLS:
                t = 0
                for y in years:
                    for code in ES_MAP[col]:
                        val = aro.get((geo, sex, es_age, code, y))
                        if val is None:
                            missing.append(('aro', geo, sex, es_age, code, y))
                            val = 0
                        t += val
                row[col] = round(t / len(years), 1 if len(years) > 1 else 0)
            causes_rows.append(row)

# ---------- CBS 7052_95 (Netherlands) ----------
cbs = json.load(open(os.path.join(RAW, 'cbs_7052_95.json')))['value']
SEXK = {'3000': 'M', '4000': 'F'}
BAND_BY_CBS = {k: i for i, (_, _, k) in enumerate(BANDS)}
nltime = []
for r in cbs:
    sex = SEXK.get(r['Geslacht'].strip())
    b = BAND_BY_CBS.get(r['Leeftijd'].strip())
    year = int(r['Perioden'][:4])
    if sex is None or b is None or year > 2024:
        continue   # 2025 is provisional at CBS; keep definitive years only
    row = {'y': year, 's': sex, 'b': b, 'pop': round(r['GemiddeldeBevolking_96'] or 0)}
    for col in COLS:
        row[col] = sum((r.get(f) or 0) for f in CBS_MAP[col])
    nltime.append(row)
nltime.sort(key=lambda r: (r['y'], r['s'], r['b']))
for r in nltime:
    if r['y'] == 2024:
        causes_rows.append({'g': 'NL', 's': r['s'], 'b': r['b'], 'pop': r['pop'], **{c: r[c] for c in COLS}})

# sanity: groups never exceed the total
for r in causes_rows:
    if r['tot'] is not None:
        assert sum(r[g] for g in GROUPS) <= r['tot'] + 0.01, r

# ---------- life tables ----------
ids, lt, _ = jsonstat.read(os.path.join(RAW, 'lt.json'))
lix = {k: ids.index(k) for k in ids}
q = {}
for key, val in lt.items():
    q[(key[lix['geo']], key[lix['sex']], key[lix['age']], key[lix['time']])] = val
ids, m95, _ = jsonstat.read(os.path.join(RAW, 'lt_m95.json'))
mix = {k: ids.index(k) for k in ids}
m95d = {}
for key, val in m95.items():
    if key[mix['indic_de']] == 'DEATHRATE':
        m95d[(key[mix['geo']], key[mix['sex']], key[mix['time']])] = val

lt_rows = []
for geo in NAMES:
    years = ['2022', '2023', '2024'] if geo in SMALL else ['2024']
    for sex in ('F', 'M'):
        vals = []
        for a in range(95):
            code = 'Y_LT1' if a == 0 else 'Y%d' % a
            xs = [q.get((geo, sex, code, y)) for y in years]
            if None in xs:
                missing.append(('lt', geo, sex, code))
                xs = [x for x in xs if x is not None]
            vals.append(round(sum(xs) / len(xs) * 1e6))
        ms = [m95d[(geo, sex, y)] for y in years]
        q95 = 1 - math.exp(-sum(ms) / len(ms))   # annual probability of dying in the open 95+ group
        vals.append(round(q95 * 1e6))
        lt_rows.append({'g': geo, 's': sex, 'yrs': '-'.join(sorted({years[0], years[-1]})), 'q': ' '.join(map(str, vals))})

# ---------- micromort rungs from CBS travel data ----------
deaths = json.load(open(os.path.join(RAW, 'cbs_71936.json')))['value']
km = json.load(open(os.path.join(RAW, 'cbs_84687.json')))['value']
TRAVEL_YEARS = ['2022', '2023', '2024', '2025']


def dsum(mode):
    return sum(r['Verkeersdoden_1'] for r in deaths if r['WijzeVanDeelname'] == mode and r['Perioden'][:4] in TRAVEL_YEARS)


def ksum(*modes):
    return sum(r['Vervoersprestatie_1'] for r in km if r['Vervoerwijzen'] in modes and r['Perioden'][:4] in TRAVEL_YEARS) * 1e9


travel = {
    'walk': (dsum('A048748'), ksum('A018985')),
    'bike': (dsum('A048749'), ksum('A018984')),
    'car': (dsum('A048753'), ksum('A048583', 'A048584')),
}
per_km = {k: d / k_ * 1e6 for k, (d, k_) in travel.items()}   # micromorts per km

# maternal: EU-27 deaths from pregnancy/childbirth causes (O00-O99), 2023, per live birth
ids, br, _ = jsonstat.read(os.path.join(RAW, 'births.json'))
births_eu23 = br[('A', 'LBIRTH', 'EU27_2020', '2023')]
mat_eu23 = sum(aro.get(('EU27_2020', 'F', a, 'O', '2023'), 0) for a, _, _ in BANDS)
mm_birth = mat_eu23 / births_eu23 * 1e6

CBS_DEATHS_URL = 'https://opendata.cbs.nl/statline/#/CBS/nl/dataset/71936ned/table'
CBS_KM_URL = 'https://opendata.cbs.nl/statline/#/CBS/nl/dataset/84687NED/table'
activities = [
    {'id': 'walk', 'label': 'Walk 5 km in the Netherlands', 'mm': round(per_km['walk'] * 5, 3), 'kind': 'data',
     'how': 'Pedestrians killed on Dutch roads, 2022–2025 (%d) ÷ kilometres walked by people aged 6+ (%.1f billion) × 5 km.' % (travel['walk'][0], travel['walk'][1] / 1e9),
     'src': 'CBS 71936ned (road deaths by mode) and 84687NED (passenger-kilometres; 2024–2025 provisional)', 'url': CBS_DEATHS_URL, 'url2': CBS_KM_URL},
    {'id': 'bike', 'label': 'Cycle 20 km in the Netherlands', 'mm': round(per_km['bike'] * 20, 3), 'kind': 'data',
     'how': 'Cyclists killed on Dutch roads, 2022–2025 (%d) ÷ kilometres cycled (%.1f billion) × 20 km.' % (travel['bike'][0], travel['bike'][1] / 1e9),
     'src': 'CBS 71936ned and 84687NED', 'url': CBS_DEATHS_URL, 'url2': CBS_KM_URL},
    {'id': 'car', 'label': 'Drive or ride 100 km by car in the Netherlands', 'mm': round(per_km['car'] * 100, 3), 'kind': 'data',
     'how': 'Car occupants killed on Dutch roads, 2022–2025 (%d) ÷ kilometres travelled as car driver or passenger (%.1f billion) × 100 km.' % (travel['car'][0], travel['car'][1] / 1e9),
     'src': 'CBS 71936ned and 84687NED', 'url': CBS_DEATHS_URL, 'url2': CBS_KM_URL},
    {'id': 'birth', 'label': 'Give birth (EU-27)', 'mm': round(mm_birth, 1), 'kind': 'data',
     'how': 'Deaths from pregnancy and childbirth causes (ICD-10 O00–O99) in the EU-27 in 2023 (%d) ÷ live births in 2023 (%s).' % (mat_eu23, format(births_eu23, ',')),
     'src': 'Eurostat hlth_cd_aro and demo_gind', 'url': 'https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_aro/default/table', 'url2': 'https://ec.europa.eu/eurostat/databrowser/view/demo_gind/default/table'},
    {'id': 'sky', 'label': 'One skydive (United States)', 'mm': 2.7, 'kind': 'study',
     'how': 'USPA counted 10 deaths in about 3.65 million civilian jumps in 2023: 0.27 per 100,000 jumps. In 2022 the rate was 0.51.',
     'src': 'United States Parachute Association, safety FAQ and 2023 fatality summary (figures checked via search extract)', 'url': 'https://uspa.org/Find/FAQs/Safety'},
    {'id': 'run', 'label': 'Run a marathon or half marathon (United States)', 'mm': 3.9, 'kind': 'study',
     'how': 'Among 10.9 million US race entrants, 2000–2010, 42 died after cardiac arrest: 0.39 per 100,000.',
     'src': 'Kim JH et al. (2012), Cardiac arrest during long-distance running races, New England Journal of Medicine 366:130–140 (abstract figures checked via search extract)', 'url': 'https://pubmed.ncbi.nlm.nih.gov/22236223/'},
]

headlines = [
    {'id': 'cruk', 'label': 'Processed meat: “around 17%” more bowel cancer', 'kind': 'cited',
     'base': 56, 'rr': 1.17, 'per': 'lifetime cases of bowel cancer per 1,000 people (UK)',
     'groups': ['eat the least processed meat', 'eat the most processed meat'],
     'note': 'Cancer Research UK: about 56 in 1,000 of the lowest eaters and about 66 in 1,000 of the highest eaters get bowel cancer in their lifetime, “around a 17 per cent higher risk”. CRUK calls these ball-park figures.',
     'src': 'Cancer Research UK (26 Oct 2015), Processed meat and cancer: what you need to know (figures checked via search extract)',
     'url': 'https://news.cancerresearchuk.org/2015/10/26/processed-meat-and-cancer-what-you-need-to-know/'},
    {'id': 'iarc', 'label': 'Each 50 g of processed meat a day: +18%', 'kind': 'relative-only',
     'base': None, 'rr': 1.18, 'per': 'cases of bowel (colorectal) cancer per 1,000 people',
     'groups': ['eat 50 g less a day', 'eat 50 g more a day'],
     'note': 'IARC: “each 50 gram portion of processed meat eaten daily increases the risk of colorectal cancer by 18%”. IARC gives no baseline, so this headline cannot be counted in people until you pick one. It is a different comparison from Cancer Research UK’s 17% (highest vs lowest eaters); do not combine them.',
     'src': 'International Agency for Research on Cancer (26 Oct 2015), Press release No. 240 (wording checked via search extract)',
     'url': 'https://www.iarc.who.int/wp-content/uploads/2018/07/pr240_E.pdf'},
]

screening = {
    'nl_breast_detect_2023': {'value': 0.75, 'unit': '% of participants',
                              'text': 'In 2023 the Dutch breast cancer screening programme found breast cancer in 0.75% of the women screened: about 7.5 in every 1,000.',
                              'src': 'RIVM, Landelijke monitor bevolkingsonderzoek borstkanker 2023 (published 7 Nov 2024; figure checked via search extract)',
                              'url': 'https://www.rivm.nl/documenten/landelijke-monitor-bevolkingsonderzoek-borstkanker-2023'},
    'programmes': [
        {'id': 'breast', 'label': 'Breast cancer', 'who': 'women aged 50 to 75', 'from': 50, 'to': 75, 'every': 2, 'sex': 'F',
         'src': 'RIVM, bevolkingsonderzoek borstkanker (schedule checked via search extract)', 'url': 'https://www.rivm.nl/bevolkingsonderzoek-borstkanker'},
        {'id': 'bowel', 'label': 'Bowel cancer', 'who': 'everyone aged 55 to 75', 'from': 55, 'to': 75, 'every': 2, 'sex': 'B',
         'src': 'RIVM, bevolkingsonderzoek darmkanker (schedule checked via search extract)', 'url': 'https://www.rivm.nl/bevolkingsonderzoek-darmkanker'},
    ],
    'classic': {'prev': 1, 'sens': 90, 'fpr': 9,
                'text': 'In a training session run by Gerd Gigerenzer, 160 gynaecologists were told: 1% of women screened have breast cancer, the test flags 90% of them, and 9% of healthy women are flagged too. Asked how many women with a positive result actually have cancer, the most common answer was 90%. The right answer is about 1 in 10.',
                'src': 'Gigerenzer G, Gaissmaier W, Kurz-Milcke E, Schwartz LM, Woloshin S (2007), Helping doctors and patients make sense of health statistics, Psychological Science in the Public Interest 8(2):53–96 (figures checked via search extract)',
                'url': 'https://pubmed.ncbi.nlm.nih.gov/26161749/'},
}

meta = {
    'countries': [{'g': g, 'name': NAMES[g], 'small': g in SMALL} for g in sorted(NAMES, key=lambda g: (g == 'EU27_2020', NAMES[g]))],
    'years': {'eurostat_deaths': '2023 (2021–2023 pooled for Cyprus, Iceland, Luxembourg and Malta)', 'cbs_deaths': '2024',
              'life_tables': '2024 (2022–2024 averaged for Cyprus, Iceland, Luxembourg and Malta)', 'nltime': '1950–2024'},
    'bands': [b[0] for b in BANDS],
}

os.makedirs(OUT, exist_ok=True)


def write_csv(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(cols)
        for r in rows:
            w.writerow(['' if r[c] is None else ('%g' % r[c]) if isinstance(r[c], float) else r[c] for c in cols])


write_csv('lt.csv', lt_rows, ['g', 's', 'yrs', 'q'])
write_csv('causes.csv', causes_rows, ['g', 's', 'b', 'pop'] + COLS)
write_csv('nltime.csv', nltime, ['y', 's', 'b', 'pop', 'tot'] + GROUPS)
json.dump({'meta': meta, 'headlines': headlines, 'activities': activities, 'screening': screening},
          open(os.path.join(OUT, 'curated.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

print('suppressed bands:', len(suppressed), sorted({g for g, _, _ in suppressed}))
print('missing cells:', len(missing), missing[:12])
print('per km micromorts:', {k: round(v, 4) for k, v in per_km.items()}, 'birth', round(mm_birth, 1), mat_eu23, births_eu23)
for n in ('lt.csv', 'causes.csv', 'nltime.csv', 'curated.json'):
    print(n, os.path.getsize(os.path.join(OUT, n)))
