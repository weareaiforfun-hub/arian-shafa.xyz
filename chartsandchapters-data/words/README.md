# Data prep: 17 · Words That Rose and Fell

Builds the data files for `chartsandchapters/words/` from the Google Books Ngram corpus.
Downloaded and built on **2026-12-09**.

## Source

| Source | Exact URL(s) | Licence | Licence verified? |
|---|---|---|---|
| Google Books Ngram dataset, version 20200217 (v3), 1-grams | Dataset page: https://storage.googleapis.com/books/ngrams/books/datasetsv3.html. Shard lists: `https://storage.googleapis.com/books/ngrams/books/20200217/<lang>/<lang>-1-ngrams_exports.html`. Shards: `http://storage.googleapis.com/books/ngrams/books/20200217/<lang>/1-000NN-of-000MM.gz` (fetched over https) | CC BY 3.0 (Creative Commons Attribution 3.0 Unported) | Yes: the dataset page and each shard-list page say the datasets are "licensed under a Creative Commons Attribution 3.0 Unported License" |
| Same dataset, total counts | `http://storage.googleapis.com/books/ngrams/books/20200217/<lang>/totalcounts-1` (linked from each shard-list page) | CC BY 3.0 | Yes, same pages |

Languages (`<lang>`): `eng`, `ger`, `fre`, `spa`, `ita`, `rus`, `heb`, `chi_sim`. Shard counts:
English 24, German 8, French 6, Spanish 3, Italian 2, Russian 2, Hebrew 1, Chinese 1
(47 shards, about 36 GB compressed; English alone is about 13.4 GB).

Papers cited on the page (not data sources): Michel et al. 2011, *Science* 331:176
(doi:10.1126/science.1199644); Pechenick, Danforth & Dodds 2015, *PLoS ONE* 10(10):e0137041
(doi:10.1371/journal.pone.0137041).

## Rebuild

Needs `curl`, `gzip`, a C compiler, Python 3 with **numpy**. Raw files go in a scratch
folder that is never committed. Only the filtered rows (about 550 MB for all eight
languages) are written to disk: whole shards are streamed and never stored.

```bash
RAW=/path/to/raw/words            # scratch, never commit
mkdir -p "$RAW"
gcc -O2 -o "$RAW/../ngfilter" ngfilter.c

# 1. shard lists and total counts, per language
for l in eng ger fre spa ita rus heb chi_sim; do
  curl -sS "https://storage.googleapis.com/books/ngrams/books/20200217/$l/$l-1-ngrams_exports.html" > "$RAW/${l}_exports.html"
  grep -o "http://storage.googleapis.com/books/ngrams/books/20200217/$l/1-[0-9]*-of-[0-9]*\.gz" "$RAW/${l}_exports.html" | sort -u > "$RAW/${l}_urls.txt"
  curl -sS "https://storage.googleapis.com/books/ngrams/books/20200217/$l/totalcounts-1" > "$RAW/totalcounts-$l.txt"
done

# 2. stream every shard through the filter (4 in parallel, resumable; ~15 min here)
bash fetch_filter.sh "$RAW" "$RAW/../ngfilter"

# 3. build the shipped files (~2 min)
python3 -I build.py "$RAW" ../../chartsandchapters/words
```

`build.py` also writes `build_report.json` (vocabulary cut-offs, sizes, maximum
rounding error, forced words that were missing) and `RAW/fullprec_<lang>.npz`
(the full-precision per-million series of the chosen words, used only to check the
figures quoted on the page).

## Files written

| File | Size | What it holds |
|---|---|---|
| `meta.json` | 37 KB | Encoding constants, per language: name, years shown, words tracked, total tokens, yearly corpus size (units of 100,000 tokens, index 0 = first year shown), vocabulary cut-offs; the 16 concept sets for Chapter 3 (word per language plus a note) |
| `w-eng.json` | 701 KB | 4,000 English words |
| `w-ger.json` | 260 KB | 1,500 German words |
| `w-fre.json` | 258 KB | 1,498 French words |
| `w-spa.json` | 243 KB | 1,200 Spanish words |
| `w-ita.json` | 183 KB | 1,000 Italian words |
| `w-rus.json` | 197 KB | 1,000 Russian words |
| `w-heb.json` | 106 KB | 600 Hebrew words |
| `w-chi_sim.json` | 91 KB | 2,000 Chinese (simplified) words |

Total shipped data: about 2.08 MB. The page loads `meta.json` and `w-eng.json` at start
(declared in `ccMount`) and fetches another language's file from the same folder only when
the reader picks that language.

## Method

**Filter (`ngfilter.c`).** Reads a decompressed shard on stdin. Skips tokens that contain
`_` (part-of-speech-tagged rows such as `she_PRON`, which are breakdowns of the plain row
`she` and would double-count it; checked on sample words such as `she`) or an ASCII digit. Keeps a
token if, in at least one 20-year period from 1800–1819 to 2000–2019 whose corpus has at
least 200 million tokens, it reaches 0.2 per million. Writes the token and its yearly match
counts for 1800–2019.

**Merge.** Every token is lower-cased and its case variants summed (`She` + `she` + `SHE`
→ `she`). Tokens must consist only of letters of the language's own script (Latin,
Cyrillic, Hebrew, CJK); single letters are dropped except real one-letter words
(English `a`, `i`; French `a`, `à`, `y`; Spanish `a`, `y`, `o`, `e`, `u`; Italian `a`,
`e`, `è`, `o`, `i`; Russian `в`, `и`, `с`, `к`, `у`, `о`, `я`, `а`; none in German and
Hebrew; every single Chinese character is kept). Roman numerals (`ii`, `xiv` …) are dropped
in the Latin-script languages, except real words that look like one (`ROMAN_OK` in
`build.py`, e.g. `mix`, `civil`, `dim`, `mid`, `lid` in English, `dix`, `mil` in French).

**Per million.** Yearly match count ÷ the language's `totalcounts-1` match count for that
year × 1,000,000, as the Ngram Viewer does. Google's totals include punctuation and
numbers, so the shares are of all tokens, not only words.

**Years shown.** Where the corpus is big enough to be stable: English, German, French,
Spanish, Italian 1800–2019; Russian 1840–2019 (before the mid-1830s mostly under 2 million
tokens and a few hundred volumes a year; from 1840 about 10 million and growing); Hebrew
1850–2011 (under 5 million tokens a year before 1850; 2.7 million tokens in 2012 against
163 million in 2000); Chinese 1974–2009 (0.75 million tokens in 1968, 433 million in 1988, under 14
million in 2015; in the 1950s–60s a few single characters dominate). Inside those ranges,
any year under 3 million tokens would be stored as a gap; none is.

**Vocabulary.** For each 20-year period in the range (the last one is 2000–2019, or the
end of the range), rank words by mean frequency per million; take the union of the top K
of every period, and raise K until the union reaches the target size (English 4,000,
German 1,500, French 1,500, Spanish 1,200, Italian 1,000, Russian 1,000, Hebrew 600,
Chinese 2,000). Then add hand-picked words (`EXTRA` in `build.py`: the Chapter 3 concept
words in every language, and the page's examples such as `she`/`he`, `tea`/`coffee`,
`telephone`, `internet`, `email`, `blog`) if they pass the filter. Only `selfie` (English)
did not. The resulting cut-off is about 33–39 per million in English, 74–81 in German and
French, 100–129 in Spanish and Italian, 125–149 in Russian, 191–241 in Hebrew and 63–67
in Chinese (per period, see `build_report.json`). Sizes were chosen to fit the ~2 MB data
budget: about 175 bytes per word.

**Encoding.** For each year, level `L = round(log10(f / 1e-6) × 115)` (f = per million;
0 means under 0.000001 per million). Steps are 2% apart, so a decoded value is within 1%
of the true value (`maxerr` 1.01% in `build_report.json`). The yearly levels are stored as
zig-zagged changes from the year before, written as an Exp-Golomb code of order k (0–3,
chosen per word and stored as the first letter), and packed 6 bits per letter in the
alphabet `0-9A-Za-z-_`. `decode()` in `build.py` and `WR.decode` in `page.html` are the
same algorithm.

## Figures on the page checked at full precision

These are hard-coded in `page.html` and were checked against `fullprec_<lang>.npz` (and
the raw total counts) rather than the rounded files:

- German `fich` (a misread long-s `ſich`): average 237 per million 1800–1849, 264 in 1918, 0.05 in 2019.
- `teil` overtook `theil` in 1902; Russian `как` overtook `какъ` in 1918; French `était` led `étoit` every year from 1811; German `dass` led `daß` every year 1865–1902 (and in 1860 and 1863), lost the lead from 1903, after the 1901 spelling conference, and took it back in 2003.
- Russian `кпсс` in books dated 1917: about 49 per million. German `seyn`: 83 per million in 1968 against 18 in 1918.
- Chinese corpus: 0.75 million tokens dated 1968, 433 million dated 1988, under 14 million dated 2015. Hebrew: 2.7 million dated 2012, 163 million dated 2000.
- The `coffee`/`tea` crossing: at full precision coffee is ahead every year from 1939, but only by 0.9% in 1939 and 0.3% in 1948. The page treats years where two words are within 2% as level, so rounding cannot flip a lead.

Everything else on the page (peaks, ratios, birth-year lists, fading words) is computed in
the browser from the shipped files.
