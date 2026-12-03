"""Static checks on each region's meta.json against the files on disk (no browser needed).
Catches a build step quietly overwriting a list, as happened to Europe's 1 km photo years and city photos (29 Nov - 2 Dec 2026).
python3 tests/test_meta.py [site]"""
import json, os, sys
S = sys.argv[1] if len(sys.argv) > 1 else 'site'
ok = 0; bad = []
def chk(c, m):
    global ok
    if c: ok += 1
    else: bad.append(m)

for reg in ('europe', 'north-america'):
    base = os.path.join(S, reg); m = json.load(open(os.path.join(base, 'meta.json')))
    t = m.get('tlx')
    if t:
        on_disk = sorted(int(d) for d in os.listdir(os.path.join(base, 'tlx')) if d.isdigit())
        chk([y for y in t['years'] if y not in t.get('r2', [])] == on_disk, f'{reg}: 1 km photo years not on the image host {t["years"][:3]}… match the folders {on_disk[:3]}…')
        ext = t.get('ext', 'webp')
        chk(all(os.path.exists(os.path.join(base, 'tlx', str(y), f'{x}.{ext}')) for y in t['years'] if y not in t.get('r2', []) for x in t['tiles']), f'{reg}: every 1 km photo tile not on the image host exists in the repo')
    c = m.get('tlc')
    if c:
        chk(all(os.path.exists(os.path.join(base, 'tlc', q['f'])) for q in c['cities'].values()), f'{reg}: every 2022 city photo exists')
        chk(len(c.get('years', [])) >= 30, f'{reg}: city photos list their years ({len(c.get("years", []))})')
    if 'd3' in m:
        d = m['d3']; ys = d.get('years', []); A = {c['a'] for c in d['cities'].values()}
        chk(ys and ys == list(range(ys[0], ys[-1] + 1)), f'{reg}: 100 m NO2 for a run of years ({ys[:1]}–{ys[-1:]})')
        if os.path.isdir(os.path.join(base, 'd3')):
            chk(all(os.path.exists(os.path.join(base, 'd3', str(y), f'no2_{a}.png')) for y in ys for a in A), f'{reg}: every year has every 100 m atlas')
        elif d.get('r2'):   # served from the image domain (3 Dec 2026): spot-check the first and last year of every atlas
            import urllib.request
            def up(u):
                try: return urllib.request.urlopen(urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'air-atlas-test/1.0'}), timeout=30).status == 200
                except Exception: return False
            miss = [f'{y}/{a}' for y in (ys[0], ys[-1]) for a in sorted(A) if not up(f'https://img.airatlas.cc/{d["r2"]}{y}/no2_{a}.png')]
            chk(not miss, f'{reg}: 100 m atlases on R2 ({miss[:4]})')
        else: chk(False, f'{reg}: 100 m atlases neither here nor on R2')
        chk(all(k.isdigit() and int(k) < len(m['cities']) or (k.startswith('x') and c.get('n')) for k, c in d['cities'].items()), f'{reg}: 100 m windows are city-page cities or named extra windows')
    chk(not os.path.exists(os.path.join(base, 'cm')), f'{reg}: old map snapshots removed')
print(f'{ok}/{ok + len(bad)} checks passed'); [print('FAIL', x) for x in bad]; sys.exit(1 if bad else 0)
