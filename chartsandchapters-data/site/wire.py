"""Wire every Charts & Chapters story into the site: compact story menu in each story header,
home-page and 404 cards, sitemap and the offline file list. Re-run after adding a story."""
import os, re, json, hashlib, html
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'chartsandchapters')
ROOT = os.path.normpath(ROOT)

# slug, nav title, kicker, card colours (--g bg, --i ink, --a accent, --c chip, --e edge), status
STORIES = [
 ('names','The Name a Product Killed',None,None,None),
 ('sky','The Great Sky Rush',None,None,None),
 ('winds','Logbook Winds',None,None,None),
 ('tea','Tea or Cha','Words for tea in 230 languages','#F4EDE1;--i:#2B2118;--a:#B5442D;--c:#FFFAF2;--e:#2B2118','Real data'),
 ('passport','The Passport Premium','Incomes in 172 countries','#14213D;--i:#F5F1E8;--a:#FF6B7F;--c:#1D2C4F;--e:#3B4E7A','Real data'),
 ('air','The Air You Breathe','Dutch air, hour by hour, 2025','#EAF3F4;--i:#10282E;--a:#C2410C;--c:#FFFFFF;--e:#10282E','Real data'),
 ('pension','Same Pension Age, Different Retirements','The pension age, Netherlands and Europe','#F6EFE6;--i:#2A2433;--a:#B45309;--c:#FFFDF9;--e:#2A2433','Real data'),
 ('kilo','Life by the Kilo','The weight of life on Earth','#E9F0E1;--i:#1E2B1A;--a:#B4501A;--c:#F8FBF4;--e:#1E2B1A','Real data'),
 ('risk','Risk, Counted in People','Deaths in 30 European countries','#F2F4F7;--i:#1B2430;--a:#C2410C;--c:#FFFFFF;--e:#1B2430','Real data'),
 ('compute','The Compute Mountain','AI training compute, 1950–2026','#0E1116;--i:#E8ECF2;--a:#7CD4FF;--c:#171C24;--e:#2E3846','Real data'),
 ('sea','The Sea at Your Door','Sea level, 1880–2150','#E4EDF0;--i:#0C2233;--a:#0A6B78;--c:#FFFFFF;--e:#0C2233','Real data'),
 ('fleet','The Fleet Beyond the Horizon','Fishing fleets seen from space','#F3EFE4;--i:#10243A;--a:#B93C0E;--c:#FFFCF6;--e:#10243A','Real data'),
 ('mama','Hotel Mama','Leaving home across Europe, 2000–2025','#F6EEE4;--i:#2A1E2C;--a:#A3361F;--c:#FFFCF8;--e:#2A1E2C','Real data'),
 ('streets','The Streets Named After Men','Street names in 69 cities','#F3EFE6;--i:#14213D;--a:#1B3A6B;--c:#FFFDF8;--e:#14213D','Real data'),
 ('hotter','Hotter Than the Year You Were Born','Warming by country since 1940','#F6F1E9;--i:#211A16;--a:#1D5C78;--c:#FFFCF7;--e:#211A16','Real data'),
 ('day','24 Hours in Europe','A day in eleven countries','#F2F1F8;--i:#1C1A3A;--a:#B4400E;--c:#FFFFFF;--e:#1C1A3A','Real data'),
 ('words','Words That Rose and Fell','Printed words in eight languages','#F3F0F7;--i:#1D1A2B;--a:#6B2FA0;--c:#FFFFFF;--e:#1D1A2B','Real data'),
 ('birthday','The Birthday Calendar','Births by month and by day','#F6F1E9;--i:#1F2430;--a:#B3261E;--c:#FFFCF7;--e:#1F2430','Real data'),
]
N = len(STORIES)
esc = lambda s: html.escape(s, quote=True)

def read(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()
def write(p, t): open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(t)

def chapters(slug):
    pg = read(f'{slug}/page.html')
    m = re.search(r'<nav class="dw-steps"[^>]*>(.*?)</nav>', pg, re.S)
    if not m: return []
    return [re.sub(r'<[^>]+>', '', re.sub(r'<i>.*?</i>', '', a)).strip() for a in re.findall(r'<a[^>]*>(.*?)</a>', m.group(1), re.S)]

def meta(slug, prop):
    m = re.search(r'<meta property="og:%s" content="([^"]*)"' % prop, read(f'{slug}/index.html'))
    return html.unescape(m.group(1)) if m else ''

# 1) compact story menu in every story header
def nav_for(i):
    slug, title = STORIES[i][0], STORIES[i][1]
    prev_i, next_i = (i - 1) % N, (i + 1) % N
    items = ''.join(
        f'<li><a href="../{s}/"{" aria-current=\"page\"" if j == i else ""}><i>{j+1}</i>{esc(t)}</a></li>'
        for j, (s, t, *_ ) in enumerate(STORIES))
    return (f'<nav aria-label="Stories" class="cc-nav">'
            f'<a class="cc-step" href="../{STORIES[prev_i][0]}/" rel="prev" aria-label="Previous story: {esc(STORIES[prev_i][1])}" title="Previous: {esc(STORIES[prev_i][1])}">‹</a>'
            f'<details class="cc-menu"><summary>Story {i+1} of {N}<span class="cc-all"> · all stories</span></summary>'
            f'<ol aria-label="All stories">{items}</ol></details>'
            f'<a class="cc-step" href="../{STORIES[next_i][0]}/" rel="next" aria-label="Next story: {esc(STORIES[next_i][1])}" title="Next: {esc(STORIES[next_i][1])}">›</a></nav>')

for i, st in enumerate(STORIES):
    p = f'{st[0]}/index.html'; t = read(p)
    t2, n = re.subn(r'<nav aria-label="Stories"[^>]*>.*?</nav>', nav_for(i), t, count=1, flags=re.S)
    assert n == 1, p
    write(p, t2)

# 2) cards on the home page and the 404 page
def _lum(h):
    h = h.lstrip('#'); f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(int(h[k:k + 2], 16) / 255) for k in (0, 2, 4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def _contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True); return (x + 0.05) / (y + 0.05)
def accent_text(colours):
    # The card's number and "Read the story" use the accent colour as text: keep it at 4.5:1 or better on the card.
    v = dict(kv.split(':') for kv in ('--g:' + colours).split(';'))
    bg, a = v['--g'], v['--a']
    if _contrast(a, bg) >= 4.5: return colours
    dark_bg = _lum(bg) < 0.2; c = a.lstrip('#'); rgb = [int(c[k:k + 2], 16) for k in (0, 2, 4)]
    for step in range(1, 40):
        t = step / 40; m = [round(x + (255 - x) * t) if dark_bg else round(x * (1 - t)) for x in rgb]
        h = '#' + ''.join(f'{x:02X}' for x in m)
        if _contrast(h, bg) >= 4.5: return colours + ';--at:' + h
    return colours

def card(i, prefix, with_chapters):
    slug, title, kick, colours, status = STORIES[i]
    colours = accent_text(colours)
    ch = chapters(slug)
    lst = ''.join(f'<li>{esc(c)}</li>' for c in ch)
    return (f'    <a class="story" href="{prefix}{slug}/" style="--g:{colours}">\n'
            f'      <span class="no">Story {i+1} · {len(ch)} chapters</span>\n'
            f'      <span class="kick">{esc(kick)}</span>\n'
            f'      <span class="t">{esc(title)}</span>\n'
            f'      <span class="d">{esc(meta(slug, "description"))}</span>\n'
            + (f'      <ol class="chap" aria-label="Chapters">{lst}</ol>\n' if with_chapters else '') +
            f'      <span class="row"><span class="st">{status}</span><span class="go">Read the story <span aria-hidden="true">→</span></span></span>\n'
            f'    </a>\n')

for page, prefix, with_ch in (('index.html', '', True), ('404.html', '/', False)):
    t = read(page)
    t = re.sub(r'\n    <!-- new stories -->.*?<!-- /new stories -->', '', t, flags=re.S)
    new = '\n    <!-- new stories -->\n' + ''.join(card(i, prefix, with_ch) for i in range(3, N)) + '    <!-- /new stories -->'
    t, n = re.subn(r'(<section class="shelf" aria-label="Stories">.*?)(\n  </section>)', lambda m: m.group(1) + new + m.group(2), t, count=1, flags=re.S)
    assert n == 1, page
    write(page, t)

# 3) sitemap
urls = ['https://chartsandchapters.arian-shafa.xyz/'] + [f'https://chartsandchapters.arian-shafa.xyz/{s[0]}/' for s in STORIES]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')

# 4) offline list + new version from the content of every file
files = []
for d in ['assets'] + [s[0] for s in STORIES]:
    for base, dirs, names in os.walk(os.path.join(ROOT, d)):   # include sub-folders (e.g. streets/c/)
        dirs[:] = sorted(x for x in dirs if not x.startswith('.'))
        rel = os.path.relpath(base, ROOT).replace(os.sep, '/')
        for f in sorted(names):
            if f.startswith('.'): continue
            files.append(f'{d}/' if f == 'index.html' and rel == d and d != 'assets' else f'{rel}/{f}')
files = sorted(set(files + ['./', 'manifest.webmanifest']))
h = hashlib.sha1()
for f in files:
    p = os.path.join(ROOT, 'index.html' if f == './' else (f + 'index.html' if f.endswith('/') else f))
    h.update(open(p, 'rb').read())
sw = read('sw.js')
sw = re.sub(r'const V = "[^"]*";', f'const V = "cc-{h.hexdigest()[:12]}";', sw)
sw = re.sub(r'const ALL = \[.*?\];', 'const ALL = ' + json.dumps(files, ensure_ascii=False) + ';', sw, flags=re.S)
write('sw.js', sw)
print('stories', N, 'offline files', len(files))
