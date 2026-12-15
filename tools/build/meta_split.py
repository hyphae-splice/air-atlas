"""A lighter first download for the map (15 Dec 2026): meta.json without the settings that only matter once the map
is zoomed in (100 m windows d3, photo windows tlw / tlhx / tlc / tlh), as m.json, and those settings as mz.json.
Europe's first visit drops from 78 to ~41 kB (gzipped), North America's from 58 to ~29.
meta.json stays complete (the build scripts, city pages, tests and the public data download read it). The page asks
for m.json when its preload link names it (this step rewrites the link in the region pages it finds), then fetches
mz.json when idle or at the first zoom; every use of those settings already copes with them arriving later.
    python3 tools/build/meta_split.py <site/region>"""
import json, os, sys

ZOOM = ('d3', 'tlw', 'tlhx', 'tlc', 'tlh')


def _put(p, obj):
    s = json.dumps(obj, separators=(',', ':'), ensure_ascii=False)
    if os.path.exists(p) and open(p, encoding='utf8').read() == s: return 0
    open(p, 'w', encoding='utf8').write(s); return 1


def split(rdir):
    if not os.path.exists(os.path.join(rdir, 'meta.json')): return 0   # a page-only build (tests)
    m = json.load(open(os.path.join(rdir, 'meta.json'), encoding='utf8'))
    z = {k: m[k] for k in ZOOM if k in m}
    n = 0
    if z:
        n += _put(os.path.join(rdir, 'm.json'), {**{k: v for k, v in m.items() if k not in z}, 'z': 1})
        n += _put(os.path.join(rdir, 'mz.json'), z)
    else:   # nothing to defer (East Asia today): no split files, the page keeps reading meta.json
        for f in ('m.json', 'mz.json'):
            if os.path.exists(os.path.join(rdir, f)): os.remove(os.path.join(rdir, f)); n += 1
    pg = os.path.join(rdir, 'index.html')
    if os.path.exists(pg):
        s = open(pg, encoding='utf8').read()
        a, b = '<link rel="preload" href="meta.json" as="fetch" crossorigin>', '<link rel="preload" href="m.json" as="fetch" crossorigin>'
        t = s.replace(a, b) if z else s.replace(b, a)
        if t != s: open(pg, 'w', encoding='utf8').write(t); n += 1
    return n


if __name__ == '__main__':
    print(split(sys.argv[1]), 'files written')
