"""Build the Words That Rose and Fell data files from the filtered Ngram rows.

Run with:  python3 -I build.py RAWDIR OUTDIR
RAWDIR holds totalcounts-<lang>.txt and filtered/<lang>-*.tsv.gz (made by fetch_filter.sh).
OUTDIR is the story folder (chartsandchapters/words/).

What it does, per language:
  1. Reads every filtered row (plain rows only: POS-tagged rows such as she_PRON are
     breakdowns of the plain row 'she' and were dropped by ngfilter, so nothing is
     counted twice). Lower-cases each token and sums all case variants
     ('She' + 'she' + 'SHE' -> 'she'). Keeps tokens made only of letters of the
     language's own script.
  2. Turns yearly counts into frequency per million words, using Google's
     totalcounts-1 file for the same language as the denominator (as the Ngram Viewer
     does). Years with fewer than MIN_YEAR_TOKENS tokens in the corpus are stored as gaps.
  3. Chooses the vocabulary: the union of the most frequent words in every 20-year
     period of the language's range (so words that were common in 1850 but faded are
     kept), plus hand-picked words (concept sets, examples). The per-period cut-off K
     is raised until the vocabulary reaches the target size N[lang].
  4. Encodes each word's yearly series compactly (see encode()) and writes
     w-<lang>.json; writes meta.json (languages, corpus sizes, concept sets).
"""
import gzip, json, math, os, re, sys, unicodedata, glob
import numpy as np

RAW, OUT = sys.argv[1], sys.argv[2]
Y0, NY = 1800, 220                      # columns in the filtered files: 1800..2019
ALL_LANGS = ['eng', 'ger', 'fre', 'spa', 'ita', 'rus', 'heb', 'chi_sim']
LANGS = os.environ.get('WORDS_LANGS', ' '.join(ALL_LANGS)).split()
NAMES = {'eng': 'English', 'ger': 'German', 'fre': 'French', 'spa': 'Spanish', 'ita': 'Italian',
         'rus': 'Russian', 'heb': 'Hebrew', 'chi_sim': 'Chinese (simplified)'}
SHORT = {'eng': 'EN', 'ger': 'DE', 'fre': 'FR', 'spa': 'ES', 'ita': 'IT', 'rus': 'RU', 'heb': 'HE', 'chi_sim': 'ZH'}
# Years shown per language: where the corpus has enough books (see README).
RANGE = {'eng': (1800, 2019), 'ger': (1800, 2019), 'fre': (1800, 2019), 'spa': (1800, 2019),
         'ita': (1800, 2019), 'rus': (1840, 2019), 'heb': (1850, 2011), 'chi_sim': (1974, 2009)}
MIN_YEAR_TOKENS = 3_000_000
N = json.loads(os.environ.get('WORDS_N', '{}')) or {
    'eng': 4000, 'ger': 1500, 'fre': 1500, 'spa': 1200, 'ita': 1000, 'rus': 1000, 'heb': 600, 'chi_sim': 1200}
SCRIPT = {'eng': 'LATIN', 'ger': 'LATIN', 'fre': 'LATIN', 'spa': 'LATIN', 'ita': 'LATIN',
          'rus': 'CYRILLIC', 'heb': 'HEBREW', 'chi_sim': 'CJK'}
ONE_LETTER = {'eng': {'a', 'i'}, 'fre': {'a', 'à', 'y'}, 'spa': {'a', 'y', 'o', 'e', 'u'},
              'ita': {'a', 'e', 'è', 'o', 'i'}, 'ger': set(),
              'rus': {'в', 'и', 'с', 'к', 'у', 'о', 'я', 'а'}, 'heb': set()}
ROMAN = re.compile(r'^(?=[ivxlcdm]{2,}$)m{0,4}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})$')
ROMAN_OK = {'eng': {'mix', 'dim', 'mid', 'lid', 'civil', 'dc'}, 'fre': {'di', 'mi', 'dix', 'mil', 'cc'},
            'spa': {'mi', 'vi', 'di', 'mil', 'cid', 'id'}, 'ita': {'di', 'mi', 'vi', 'ci', 'li', 'mix', 'mill'},
            'ger': {'mix', 'dc'}}

# ---------- hand-picked words ----------
# Chapter 3 concept sets: one word per language (lower case, as merged). Notes are shown on the page.
CONCEPTS = [
    ('war', 'War', ['war', 'krieg', 'guerre', 'guerra', 'guerra', 'война', 'מלחמה', '战争'], ''),
    ('peace', 'Peace', ['peace', 'frieden', 'paix', 'paz', 'pace', 'мир', 'שלום', '和平'],
     'Russian мир also means “world”; Hebrew שלום is also “hello”.'),
    ('love', 'Love', ['love', 'liebe', 'amour', 'amor', 'amore', 'любовь', 'אהבה', '爱情'],
     'English “love” is also a verb; Chinese 爱情 is romantic love only.'),
    ('god', 'God', ['god', 'gott', 'dieu', 'dios', 'dio', 'бог', 'אלוהים', '上帝'], ''),
    ('freedom', 'Freedom', ['freedom', 'freiheit', 'liberté', 'libertad', 'libertà', 'свобода', 'חופש', '自由'],
     'English also uses “liberty”; Hebrew חופש also means “holiday”.'),
    ('science', 'Science', ['science', 'wissenschaft', 'science', 'ciencia', 'scienza', 'наука', 'מדע', '科学'],
     'German Wissenschaft covers all scholarship, not only the natural sciences.'),
    ('revolution', 'Revolution', ['revolution', 'revolution', 'révolution', 'revolución', 'rivoluzione', 'революция', 'מהפכה', '革命'], ''),
    ('democracy', 'Democracy', ['democracy', 'demokratie', 'démocratie', 'democracia', 'democrazia', 'демократия', 'דמוקרטיה', '民主'],
     'Chinese 民主 also means “democratic”.'),
    ('coffee', 'Coffee', ['coffee', 'kaffee', 'café', 'café', 'caffè', 'кофе', 'קפה', '咖啡'],
     'French and Spanish café is also a café, the place.'),
    ('tea', 'Tea', ['tea', 'tee', 'thé', 'té', 'tè', 'чай', 'תה', '茶'], ''),
    ('woman', 'Woman', ['woman', 'frau', 'femme', 'mujer', 'donna', 'женщина', 'אשה', '妇女'],
     'German Frau also means “Mrs” and “wife”, French femme also “wife”. Hebrew uses two spellings (אשה, אישה); the older one is shown.'),
    ('telephone', 'Telephone', ['telephone', 'telefon', 'téléphone', 'teléfono', 'telefono', 'телефон', 'טלפון', '电话'],
     'English “phone” is counted separately and is not included.'),
    ('computer', 'Computer', ['computer', 'computer', 'ordinateur', 'computadora', 'computer', 'компьютер', 'מחשב', '计算机'],
     'Spain says ordenador, Latin America computadora; Chinese also uses 电脑.'),
    ('climate', 'Climate', ['climate', 'klima', 'climat', 'clima', 'clima', 'климат', 'אקלים', '气候'], ''),
    ('europe', 'Europe', ['europe', 'europa', 'europe', 'europa', 'europa', 'европа', 'אירופה', '欧洲'], ''),
    ('horse', 'Horse', ['horse', 'pferd', 'cheval', 'caballo', 'cavallo', 'лошадь', 'סוס', '马'],
     'Chinese 马 is also a common family name.'),
]
EXTRA = {
    'eng': '''he she him her his hers herself himself tea coffee war peace love hate god science religion church
      telephone phone television radio computer internet email online website software telegraph typewriter
      horse car train railway railroad steam electricity atomic nuclear climate pollution environment carbon
      democracy freedom liberty slavery slave women men woman man girl boy mother father child children family
      king queen president empire nation europe america china russia germany france africa india japan britain
      thee thou thy hath doth whilst shall ought gentleman lady sir madam fellow
      gay feminism gender racism terrorism globalization sustainability vaccine virus pandemic influenza cholera
      pizza jazz rock hippie disco pop movie cinema film photograph camera video robot rocket moon planet
      dinosaur evolution darwin einstein napoleon hitler stalin lincoln shakespeare marx freud
      happiness wellbeing stress anxiety depression trauma identity diversity inclusion
      okay ok cool awesome weird nice wonderful splendid fortnight
      wireless motorcar aeroplane airplane telegram wagon carriage candle lamp gas oil coal plastic
      communism socialism capitalism fascism nazi soviet cold dollar euro bitcoin blog smartphone app selfie''',
    'ger': '''er sie ihm ihr tee kaffee krieg frieden liebe gott wissenschaft telefon fernsehen computer internet
      pferd auto eisenbahn daß dass muß muss thür tür giebt gibt brod brot theil teil thun tun seyn sein
      kaiser könig republik demokratie freiheit europa deutschland frankreich russland amerika
      frau mann kind mutter vater familie klima umwelt atom''',
    'fre': '''il elle lui thé café guerre paix amour dieu science téléphone télévision ordinateur internet
      cheval voiture automobile chemin roi empereur république démocratie liberté europe france allemagne angleterre
      femme homme enfant mère père famille climat environnement atome''',
    'spa': '''él ella té café guerra paz amor dios ciencia teléfono televisión computadora ordenador internet
      caballo coche automóvil ferrocarril rey presidente república democracia libertad europa españa américa méxico
      mujer hombre niño madre padre familia clima ambiente átomo''',
    'ita': '''lui lei tè caffè guerra pace amore dio scienza telefono televisione computer internet
      cavallo automobile macchina ferrovia re presidente repubblica democrazia libertà europa italia francia
      donna uomo bambino madre padre famiglia clima ambiente atomo''',
    'rus': '''он она чай кофе война мир любовь бог наука телефон телевизор компьютер интернет лошадь машина
      автомобиль царь император президент революция советский ленин сталин демократия свобода европа россия
      америка женщина мужчина ребенок мать отец семья климат атом''',
    'heb': '''הוא היא תה קפה מלחמה שלום אהבה אלוהים מדע טלפון טלוויזיה מחשב סוס מכונית מלך נשיא
      מהפכה דמוקרטיה חופש אירופה ישראל אשה אישה איש ילד אם אב משפחה אקלים''',
    'chi_sim': '''他 她 茶 咖啡 战争 和平 爱情 上帝 科学 电话 电视 计算机 电脑 马 汽车 皇帝 主席 革命 民主 自由
      欧洲 中国 美国 妇女 女人 男人 孩子 母亲 父亲 家庭 气候 原子 经济 改革 毛泽东 社会主义 共产党 市场''',
}


def valid(tok, lang):
    if not tok.isalpha():
        return False
    sc = SCRIPT[lang]
    for ch in tok:
        try:
            nm = unicodedata.name(ch)
        except ValueError:
            return False
        if not nm.startswith(sc):
            return False
    if lang != 'chi_sim' and len(tok) == 1 and tok not in ONE_LETTER.get(lang, set()):
        return False
    if lang in ROMAN_OK and ROMAN.match(tok) and tok not in ROMAN_OK[lang]:
        return False
    return True


def totals(lang):
    t = np.zeros(NY, dtype=np.float64)
    for x in open(os.path.join(RAW, f'totalcounts-{lang}.txt')).read().split():
        y, m, p, v = x.split(',')
        y = int(y)
        if Y0 <= y < Y0 + NY:
            t[y - Y0] = int(m)
    return t


def merge(lang):
    acc, nvar = {}, {}
    for fn in sorted(glob.glob(os.path.join(RAW, 'filtered', f'{lang}-*.tsv.gz'))):
        with gzip.open(fn, 'rt', encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.rstrip('\n').split('\t')
                key = parts[0].lower()
                if not valid(key, lang):
                    continue
                c = np.array(parts[1:], dtype=np.int64)
                if key in acc:
                    acc[key] += c; nvar[key] += 1
                else:
                    acc[key] = c; nvar[key] = 1
    return acc, nvar


# ---------- compact encoding ----------
S_LEV = 115.0          # levels per decade of frequency: one level = a 2.0% step
F_MIN = 1e-6           # frequency per million at level 0 (level 0 itself means zero)
ALPHA = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'


def level(f):
    if not (f > 0):
        return 0
    return max(1, int(round(math.log10(f / F_MIN) * S_LEV)))


def unlevel(L):
    return 0.0 if L == 0 else F_MIN * 10 ** (L / S_LEV)


def _bits(levels, k):
    out, prev = [], 0
    for L in levels:
        d = L - prev; prev = L
        z = 2 * d if d >= 0 else -2 * d - 1          # zigzag
        w = z + (1 << k)                              # Exp-Golomb, order k
        nb = w.bit_length() - 1
        out.append('0' * (nb - k) + format(w, 'b'))
    return ''.join(out)


def encode(levels):
    """Yearly levels -> text. Each year's level is stored as the change from the year
    before (zigzag), written with an Exp-Golomb code of order k (k chosen per word, 0-3,
    and stored as the first letter), and the bit string is packed 6 bits per letter of a
    64-letter alphabet (padding with zeros). Gap years (too few books) are stored as
    level 0; the page hides them using the language's list of gap years."""
    best = None
    for k in range(4):
        b = _bits(levels, k)
        if best is None or len(b) < len(best[1]):
            best = (k, b)
    k, b = best
    b += '0' * (-len(b) % 6)
    return ALPHA[k] + ''.join(ALPHA[int(b[i:i + 6], 2)] for i in range(0, len(b), 6))


def decode(s, n):
    k = ALPHA.index(s[0])
    bits = ''.join(format(ALPHA.index(c), '06b') for c in s[1:])
    pos, prev, vals = 0, 0, []
    for _ in range(n):
        q = 0
        while bits[pos] == '0':
            q += 1; pos += 1
        w = int(bits[pos:pos + q + k + 1], 2); pos += q + k + 1
        z = w - (1 << k)
        d = (z >> 1) if z % 2 == 0 else -((z + 1) >> 1)
        prev += d; vals.append(prev)
    return vals


def main():
    meta = {'source': 'Google Books Ngram Viewer data, version 3 (20200217), 1-grams; CC BY 3.0',
            'enc': {'S': S_LEV, 'F': F_MIN, 'alpha': ALPHA}, 'langs': [], 'concepts': []}
    concept_series = {c[0]: {} for c in CONCEPTS}
    report = {}
    for li, lang in enumerate(LANGS):
        tot = totals(lang)
        ya, yb = RANGE[lang]
        i0, i1 = ya - Y0, yb - Y0 + 1
        acc, nvar = merge(lang)
        if not acc:
            print('no data for', lang); continue
        keys = list(acc.keys())
        C = np.vstack([acc[k] for k in keys])[:, i0:i1].astype(np.float64)
        T = tot[i0:i1]
        gap = T < MIN_YEAR_TOKENS
        Fq = np.where(gap, 0.0, C / np.where(T > 0, T, 1) * 1e6)
        # 20-year periods inside the range (the last one may be shorter)
        periods = [(s, min(s + 20, i1 - i0)) for s in range(0, i1 - i0, 20)]
        if periods[-1][1] - periods[-1][0] < 10 and len(periods) > 1:
            a, b = periods.pop(); periods[-1] = (periods[-1][0], b)
        PM = np.vstack([C[:, a:b][:, ~gap[a:b]].sum(1) / T[a:b][~gap[a:b]].sum() * 1e6 for a, b in periods]).T
        idx = {k: i for i, k in enumerate(keys)}
        forced = [w for w in EXTRA.get(lang, '').split() if w in idx]
        missing_forced = [w for w in EXTRA.get(lang, '').split() if w not in idx]
        ci = ALL_LANGS.index(lang)
        for cid, _, words, _ in CONCEPTS:
            w = words[ci]
            if w in idx:
                forced.append(w)
            else:
                missing_forced.append(w)
        forced = list(dict.fromkeys(forced))
        order = [np.argsort(-PM[:, p]) for p in range(PM.shape[1])]
        target = N[lang]

        def vocab_for(K):
            s = set(idx[w] for w in forced)
            for o in order:
                s.update(o[:K].tolist())
            return s
        lo, hi = 1, target
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if len(vocab_for(mid)) <= target:
                lo = mid
            else:
                hi = mid - 1
        K = lo
        V = sorted(vocab_for(K), key=lambda i: -PM[i].max())
        words = [keys[i] for i in V]
        # min period frequency among the frequency-chosen words (the effective cut-off)
        cut = [float(PM[order[p][K - 1], p]) for p in range(PM.shape[1])]
        enc = []
        maxerr = 0.0
        for i in V:
            lv = [level(f) for f in Fq[i]]
            e = encode(lv)
            back = [unlevel(L) for L in decode(e, len(lv))]
            for f, b in zip(Fq[i], back):
                if f > 0:
                    maxerr = max(maxerr, abs(b / f - 1))
            enc.append(e)
        gaps = [ya + j for j in range(i1 - i0) if gap[j]]
        data = {'lang': lang, 'y0': ya, 'y1': yb, 'gaps': gaps, 'n': len(words), 'words': words, 'enc': enc}
        fn = os.path.join(OUT, f'w-{lang}.json')
        with open(fn, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        size = os.path.getsize(fn)
        # full-precision copy of the chosen series, for verify.py (kept out of the site)
        np.savez_compressed(os.path.join(RAW, f'fullprec_{lang}.npz'), words=np.array(words), F=Fq[V], y0=ya)
        # concept series go into meta.json too (chapter 3 shows all languages at once)
        for cid, _, cw, _ in CONCEPTS:
            w = cw[ci]
            if w in idx:
                concept_series[cid][lang] = encode([level(f) for f in Fq[idx[w]]])
        meta['langs'].append({'id': lang, 'name': NAMES[lang], 'short': SHORT[lang], 'y0': ya, 'y1': yb, 'gaps': gaps,
                              'n': len(words), 'file': f'w-{lang}.json',
                              'tokens': int(T[~gap].sum()),
                              'tot': [int(round(x / 1e5)) for x in T],  # corpus size per year, in units of 100,000 words
                              'cut': round(min(cut), 3), 'K': K})
        report[lang] = dict(words=len(words), K=K, cut=[round(c, 2) for c in cut], size=size, maxerr=round(maxerr, 4),
                            candidates=len(keys), missing_forced=missing_forced,
                            merged_variants=int(sum(nvar[keys[i]] for i in V)))
        print(lang, json.dumps(report[lang], ensure_ascii=False))
    for cid, label, cw, note in CONCEPTS:
        meta['concepts'].append({'id': cid, 'label': label, 'words': dict(zip(ALL_LANGS, cw)), 'note': note,
                                 'enc': concept_series[cid]})
    with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
