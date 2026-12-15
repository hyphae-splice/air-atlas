"""Build another region's page from the Europe page, so all regions share one page code.

The Europe page marks its region-specific blocks with <!--r:NAME--> ... <!--/r:NAME--> (head, mast, howto,
pollutants, refs, foot). This script swaps those blocks, the region settings (<script id="region">), the policy
markers (<script id="poldata">), the map's label and the region switcher, then writes SITE/<slug>/index.html.
It stops with an error if any expected block is missing, so a change to the Europe page can't silently
break another region.

python3 tools/make_region.py north_america [site_dir]
"""
import importlib
import json
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, 'regions'))
R = importlib.import_module(sys.argv[1])
site = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, '..', 'site')
t = open(os.path.join(site, 'europe', 'index.html'), encoding='utf8').read()


def block(name, new):
    global t
    pat = re.compile(r'<!--r:%s-->.*?<!--/r:%s-->' % (name, name), re.S)
    if len(pat.findall(t)) != 1:
        sys.exit(f'block {name} not found exactly once in the Europe page')
    t = pat.sub(lambda _: f'<!--r:{name}-->{new}<!--/r:{name}-->', t)


def swap(old, new):
    global t
    if t.count(old) != 1:
        sys.exit(f'expected exactly one {old[:60]!r} in the Europe page')
    t = t.replace(old, new)


swap('<h3 id="htitle">Europe</h3>', f'<h3 id="htitle">{R.NAME}</h3>')
for name in ('head', 'mast', 'howto', 'pollutants', 'refs', 'foot'):
    block(name, getattr(R, name.upper()))
t, n = re.subn(r'(<script type="application/json" id="region">).*?(</script>)',
               lambda m: m.group(1) + json.dumps(R.REGION, ensure_ascii=False, separators=(',', ':')) + m.group(2), t, count=1, flags=re.S)
if n != 1:
    sys.exit('region settings not found')
t, n = re.subn(r'(<script type="application/json" id="poldata">).*?(</script>)', lambda m: m.group(1) + json.dumps(getattr(R, 'POLICIES', []), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + m.group(2), t, count=1, flags=re.S)
if n != 1:
    sys.exit('policy markers not found')
swap('aria-label="Heat map of air pollution in Europe"', f'aria-label="Heat map of air pollution in {R.NAME}"')
# region switcher: the current region gets aria-current
_regs = [('europe', 'Europe'), ('north-america', 'North America')]
if R.SLUG not in dict(_regs): _regs.append((R.SLUG, R.NAME))          # a region in preview links back to the others; they don't link to it yet
swap('<nav class="regions" aria-label="Regions"><a href="/europe/" aria-current="page">Europe</a><a href="/north-america/">North America</a></nav>',
     '<nav class="regions" aria-label="Regions">' + ''.join(f'<a href="/{s_}/"' + (' aria-current="page"' if s_ == R.SLUG else '') + f'>{n_}</a>' for s_, n_ in _regs) + '</nav>')
# the city card's starting link (before the script fills it) names the region's default city
_c = R.REGION.get('city', 'London')
swap('<h2 id="cityname"><a href="cities/london/">London</a></h2>', f'<h2 id="cityname"><a href="cities/{re.sub(r"[^a-z0-9]", "", _c.lower())}/">{_c}</a></h2>')
# the Europe placeholder picture is replaced by the region's own (or nothing)
if not os.path.exists(os.path.join(site, R.SLUG, 'placeholder.jpg')):
    swap('<img class="ph" id="ph" src="placeholder.jpg" alt="" aria-hidden="true" fetchpriority="high">', '<div class="ph" id="ph" aria-hidden="true"></div>')
    swap('<link rel="preload" href="placeholder.jpg" as="image" fetchpriority="high">', '')
os.makedirs(os.path.join(site, R.SLUG), exist_ok=True)
out = os.path.join(site, R.SLUG, 'index.html')
# share Europe's font and libraries (same files): switching regions then reuses the browser's copies instead of
# showing the top bar in a fallback font until the second copy arrives
for a_, b_ in (('url(lib/geist.woff2)', 'url(/europe/lib/geist.woff2)'), ('href="lib/geist.woff2"', 'href="/europe/lib/geist.woff2"'),
               ('src="lib/d3.custom.min.js"', 'src="/europe/lib/d3.custom.min.js"'), ('src="lib/topojson-client.min.js"', 'src="/europe/lib/topojson-client.min.js"')):
    assert a_ in t, a_; t = t.replace(a_, b_)
open(out, 'w', encoding='utf8').write(t)
print('wrote', out, len(t), 'bytes')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build')); import meta_split   # m.json / mz.json and the preload link
print('light meta:', meta_split.split(os.path.join(site, R.SLUG)), 'files written')
