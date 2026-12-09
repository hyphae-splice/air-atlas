"""City pages and CSV downloads (tools/make_cities.py): every city has a page and a CSV, values match meta.json,
internal links resolve, preview regions are noindex and out of the sitemap, and the map links to each page."""
import csv, json, os, re, sys
SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
from make_cities import slug, REGIONS
R = []
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
sm = open(os.path.join(SITE, 'sitemap.xml')).read()
for region, cfg in REGIONS.items():
    base = os.path.join(SITE, region)
    if not os.path.exists(os.path.join(base, 'meta.json')): continue   # a region not built on this branch (East Asia lives on draft/east-asia)
    meta = json.load(open(os.path.join(base, 'meta.json')))
    cities = meta['cities']; Y = meta['years']
    pages = [os.path.join(base, 'cities', slug(c['n']), 'index.html') for c in cities]
    check(f'{region}: a page for every city', all(os.path.exists(p) for p in pages))
    check(f'{region}: a CSV for every city', all(os.path.exists(os.path.join(base, 'data/cities', slug(c['n']) + '.csv')) for c in cities))
    rows = list(csv.DictReader(open(os.path.join(base, 'data/cities.csv'), encoding='utf8')))
    check(f'{region}: cities.csv has every city and year', len(rows) == len(cities) * len(Y))
    ok = True
    for r in rows:
        c = next(c for c in cities if c['n'] == r['city']); v = c['v']['pm'][Y.index(int(r['year']))]
        if (v is None) != (r['pm25_ugm3'] == '') or (v is not None and abs(float(r['pm25_ugm3']) - v) > 1e-9): ok = False; break
        if v is not None and abs(float(r['life_expectancy_lost_years']) - round(max(0, v - 5) * 0.098, 2)) > 1e-9: ok = False; break
    check(f'{region}: CSV values and life expectancy match meta.json', ok)
    bad = []
    for p in pages[:20] + [os.path.join(base, 'cities', 'index.html')]:
        t = open(p, encoding='utf8').read(); d = os.path.dirname(p)
        for h in re.findall(r'href="([^"#:]+)(?:#[^"]*)?"', t):
            if h.startswith('/'): tgt = os.path.join(SITE, h.lstrip('/'))
            else: tgt = os.path.normpath(os.path.join(d, h))
            if os.path.isdir(tgt): tgt = os.path.join(tgt, 'index.html')
            if not os.path.exists(tgt): bad.append((p, h))
    check(f'{region}: internal links on city pages resolve {bad[:2] if bad else ""}', not bad)
    t0 = open(pages[0], encoding='utf8').read()
    check(f'{region}: city pages run only the menu, the table sorter, the translation script and the map loader (the map is an embedded page)', sorted(x for x in re.findall(r'<script(?![^>]*application/ld\+json)[^>]*>', t0) if 'nav.js' not in x) == sorted(['<script src="../sort.js" defer>', '<script src="/i18n.js" defer>', '<script src="/mapload.js" defer>']))   # nav.js: draft menu builds only
    noidx = 'name="robots" content="noindex"' in t0
    check(f'{region}: indexing matches the region setting', noidx == (not cfg['index']))
    check(f'{region}: sitemap lists the city pages only if indexed', (f'/{region}/cities/' in sm) == cfg['index'])
    m = open(os.path.join(base, 'index.html'), encoding='utf8').read()
    check(f'{region}: the map links to the city pages', 'id="cityname"><a href="cities/' in m)
    ix = open(os.path.join(base, 'cities', 'index.html'), encoding='utf8').read()
    check(f'{region}: cities table is sortable (script file, numeric sort keys)', 'class="ci sortable"' in ix and '<script src="sort.js"' in ix and os.path.exists(os.path.join(base, 'cities', 'sort.js')) and ix.count('data-v=') == 4 * len(cities))
    import html as _h, unicodedata as _u
    _names = [''.join(ch for ch in _u.normalize('NFD', _h.unescape(x).lower().replace('ł', 'l')) if not _u.combining(ch)) for x in re.findall(r'<tr><td><a href="[^"]*">([^<]*)</a>', ix)]
    check(f'{region}: cities listed A–Z by name, City column marked as the sort', _names == sorted(_names) and '<th scope="col" aria-sort="ascending">City</th>' in ix)
    check(f'{region}: no "1 years"', ' 1 years' not in ix and all(' 1 years' not in open(p, encoding='utf8').read() for p in pages))
print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
