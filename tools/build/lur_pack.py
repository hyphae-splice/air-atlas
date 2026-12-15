"""Pack the yearly 100 m NO2 predictions (lur_build.py predict) into the page's atlases and meta.json.
For each year: <site>/<region>/d3/<year>/no2_<a>.png, rows south -> north, the same layout every year. Since 4 Dec 2026
one window per file (about 35 kB): a city view needs only the windows on screen, about a tenth of the bytes of the
earlier 3 x 3 atlases, whose windows were grouped by number, not by place. --per 9 packs the old way. Cells that are mostly open water (lur_water.py) are left empty (0), so the coarser map shows
there. meta.json gets d3 = {ind, years, cities: {key: placement}, cv, n}: key is the city index for
city-page cities and 'x<i>' for the extra windows. Europe's meta is also written to the working copy (site5).
    python3 tools/build/lur_pack.py <region> [site] [--r2 VERSION]
With --r2 the atlases are also copied to /home/claude/dl/<region>/d3/<VERSION>/ for stage_r2.sh, and meta.json's d3.r2
says the page should load them from the image domain (img.airatlas.cc/<region>/d3/<VERSION>/<year>/no2_<a>.png).
The folder name changes with every new set, so a cached atlas from an older layout is never mixed in. The copy in
site/<region>/d3 is then only for local testing (git ignores it; the page uses it on localhost)."""
import json, math, os, shutil, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lur_windows import windows, DIRS, REPO
A_ = [a for a in sys.argv[1:] if not a.startswith('--')]; R2V = sys.argv[sys.argv.index('--r2') + 1] if '--r2' in sys.argv else None
if R2V: A_.remove(R2V)
REG = A_[0]; SITE = A_[1] if len(A_) > 1 else os.path.join(REPO, 'site')
D = DIRS[REG]; W = windows(REG); PER = int(sys.argv[sys.argv.index('--per') + 1]) if '--per' in sys.argv else 1
if '--per' in sys.argv: A_.remove(str(PER))
ids = [i for i in range(len(W)) if os.path.exists(f'{D}/y/g{i}.json')]
G = {i: json.load(open(f'{D}/y/g{i}.json')) for i in ids}
years = sorted(int(y) for y in os.listdir(f'{D}/y') if y.isdigit() and all(os.path.exists(f'{D}/y/{y}/{i}.npy') for i in ids))
out = os.path.join(SITE, REG, 'd3')
if R2V:   # write straight into the R2 staging folder; site/<region>/d3 becomes a link to it for local testing
    st = os.path.join(os.environ.get('R2_STAGE', '/home/claude/dl'), REG, 'd3', R2V); shutil.rmtree(st, ignore_errors=True); os.makedirs(st)   # R2_STAGE: GitHub Actions
    if os.path.islink(out): os.remove(out)
    else: shutil.rmtree(out, ignore_errors=True)
    os.symlink(st, out); out = st
else: shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
WATER = {i: np.load(f'{D}/water_{i}.npy') > 50 for i in ids if os.path.exists(f'{D}/water_{i}.npy')}   # lur_water.py
cities = {}; size = 0
groups = [ids[a * PER:(a + 1) * PER] for a in range(math.ceil(len(ids) / PER))]
th = max(G[i]['shape'][0] for i in ids); tw = max(G[i]['shape'][1] for i in ids); C3 = 3 if PER > 1 else 1
for a, grp in enumerate(groups):
    for k, i in enumerate(grp):
        g = G[i]; ny, nx = g['shape']; oy, ox = (k // 3) * th, (k % 3) * tw
        key = str(i) if W[i]['page'] else f'x{i}'
        cities[key] = dict(a=a, ox=ox, oy=oy, nx=nx, ny=ny, dlat=round(g['dlat'], 7), dlon=round(g['dlon'], 7), lat0=round(g['lat0'] - ny * g['dlat'], 6), lon0=round(g['lon0'], 6))
        if not W[i]['page']: cities[key]['n'] = W[i]['n']
for y in years:
    os.makedirs(f'{out}/{y}')
    for a, grp in enumerate(groups):
        atlas = np.zeros((3 * th, 3 * tw), np.uint8) if PER > 1 else np.zeros(tuple(G[grp[0]]['shape']), np.uint8)
        for k, i in enumerate(grp):
            x = np.load(f'{D}/y/{y}/{i}.npy')
            if i in WATER: x = np.where(WATER[i], 0, x)   # open water: left to the coarser map
            x = x[::-1]; oy, ox = (k // 3) * th, (k % 3) * tw; atlas[oy:oy + x.shape[0], ox:ox + x.shape[1]] = x
        f = f'{out}/{y}/no2_{a}.png'; Image.fromarray(atlas).save(f, optimize=True); size += os.path.getsize(f)
cv = json.load(open(f'{D}/cv.json'))
metas = [os.path.join(SITE, REG, 'meta.json')] + (['/home/claude/site5/meta.json'] if REG == 'europe' else [])
for p in metas:
    m = json.load(open(p)); m['d3'] = dict(ind='no2', years=years, cities=cities, cv=cv, n=len(ids))
    if R2V: m['d3']['r2'] = f'{REG}/d3/{R2V}/'
    json.dump(m, open(p, 'w'), separators=(',', ':'))
if R2V: print('staged for R2 in', out)
if REG == 'europe':   # the working copy reads the same atlases
    l = '/home/claude/site5/d3'
    if os.path.islink(l) or os.path.exists(l): (os.remove if os.path.islink(l) else shutil.rmtree)(l)
    os.symlink(os.path.abspath(out), l)
print(REG, len(ids), 'windows,', len(years), 'years', years[0], '-', years[-1], ',', len(groups), 'atlases a year,', round(size / 1e6, 1), 'MB')
