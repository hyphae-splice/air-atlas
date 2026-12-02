"""Add sharper imagery to a site dir. mode 'full': every exported year + one file per city (hosted site).
mode 'lite': 2022 tiles only + city atlases of 9 (artifact preview, 512-file cap)."""
import json, os, sys, glob, shutil, math
from PIL import Image
S, mode = sys.argv[1], sys.argv[2]; X = '/home/claude/dl/tlx'; Cd = '/home/claude/dl/tlc'; L = '/home/claude/dl/lur'
M = json.load(open(f'{S}/meta.json')); C = M['cities']
for d in ('tlx', 'tlc'): shutil.rmtree(f'{S}/{d}', ignore_errors=True)
years = sorted(int(y) for y in os.listdir(X) if len(glob.glob(f'{X}/{y}/*.webp')) >= 25)
if mode == 'lite': years = [2022]
tiles = sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{X}/2022/*.webp'))
for y in years: shutil.copytree(f'{X}/{y}', f'{S}/tlx/{y}')
M['tlx'] = dict(years=years, tiles=tiles, **({'r2': M['tlx']['r2']} if (M.get('tlx') or {}).get('r2') else {}))   # r2: years served from the image host (2 Dec 2026)
os.makedirs(f'{S}/tlc'); cities = {}
def geo(i):
    g = json.load(open(f'{L}/out_{i}.json')); ny, nx = g['shape']
    return dict(lon0=round(g['lon0'], 6), lon1=round(g['lon0'] + nx * g['dlon'], 6), lat1=round(g['lat0'], 6), lat0=round(g['lat0'] - ny * g['dlat'], 6))
if mode == 'full':
    for i in range(len(C)):
        shutil.copy(f'{Cd}/{i}.webp', f'{S}/tlc/{i}.webp'); w, h = Image.open(f'{Cd}/{i}.webp').size
        cities[str(i)] = dict(f=f'{i}.webp', ox=0, oy=0, nx=w, ny=h, **geo(i))
else:
    for a in range(math.ceil(len(C) / 9)):
        ims = [(i, Image.open(f'{Cd}/{i}.webp')) for i in range(a * 9, min(len(C), a * 9 + 9))]
        tw = max(im.size[0] for _, im in ims); th = max(im.size[1] for _, im in ims); at = Image.new('RGB', (3 * tw, 3 * th))
        for k, (i, im) in enumerate(ims):
            ox, oy = (k % 3) * tw, (k // 3) * th; at.paste(im, (ox, oy)); cities[str(i)] = dict(f=f'a{a}.webp', ox=ox, oy=oy, nx=im.size[0], ny=im.size[1], **geo(i))
        at.save(f'{S}/tlc/a{a}.webp', 'WEBP', quality=72, method=6)
cy = []
if mode == 'full':   # sharp ~30 m city photos for the other years (AVIF), from tlc_years.py
    Y = '/home/claude/dl/tlc_y'
    for y in sorted(int(d) for d in os.listdir(Y) if d.isdigit()):
        fs = glob.glob(f'{Y}/{y}/*.avif')
        if len(fs) == len(C): shutil.copytree(f'{Y}/{y}', f'{S}/tlc/{y}', ignore=shutil.ignore_patterns('*.tmp')); cy.append(y)
M['tlc'] = dict(year=2022, years=sorted(cy + [2022]), cities=cities)
json.dump(M, open(f'{S}/meta.json', 'w'), separators=(',', ':'))
n = sum(len(fs) for _, _, fs in os.walk(S)); sz = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(S) for f in fs)
print(mode, 'years', years[0], '-', years[-1], len(years), '| files', n, '| MB', sz // 2**20)
