"""Pack the new data into site5: street-level NO2 atlases (d3/), fires.json, stations_now.json; update meta.json."""
import json, math, os, numpy as np, glob
from PIL import Image
S = '/home/claude/site5'; L = '/home/claude/dl/lur'; F = '/home/claude/dl/fires'
M = json.load(open(f'{S}/meta.json')); C = M['cities']
lo, hi = dict((l['id'], l['q']) for l in M['layers'])['no2']
def q(v): return np.where(np.isfinite(v), np.clip(np.round(1 + 254 * np.log(np.maximum(v, lo) / lo) / math.log(hi / lo)), 1, 255), 0).astype(np.uint8)

# street-level NO2: 9 cities per atlas (3 x 3), rows south -> north
os.makedirs(f'{S}/d3', exist_ok=True)
for f in glob.glob(f'{S}/d3/*'): os.remove(f)
ids = [i for i in range(len(C)) if os.path.exists(f'{L}/out_{i}.npy')]; cities = {}; PER = 9
for a in range(math.ceil(len(ids) / PER)):
    grp = ids[a * PER:(a + 1) * PER]; arrs = [np.load(f'{L}/out_{i}.npy')[::-1] for i in grp]
    th = max(x.shape[0] for x in arrs); tw = max(x.shape[1] for x in arrs); atlas = np.zeros((3 * th, 3 * tw), np.uint8)
    for k, (i, x) in enumerate(zip(grp, arrs)):
        oy, ox = (k // 3) * th, (k % 3) * tw; atlas[oy:oy + x.shape[0], ox:ox + x.shape[1]] = q(x)
        g = json.load(open(f'{L}/out_{i}.json')); ny, nx = x.shape
        cities[str(i)] = dict(a=a, ox=ox, oy=oy, nx=nx, ny=ny, dlat=round(g['dlat'], 7), dlon=round(g['dlon'], 7), lat0=round(g['lat0'] - ny * g['dlat'], 6), lon0=round(g['lon0'], 6))
    Image.fromarray(atlas).save(f'{S}/d3/no2_{a}.png', optimize=True)
cv = json.load(open(f'{L}/cv.json'))
M['d3'] = dict(ind='no2', year=2024, cities=cities, cv=cv)

# fires: yearly 0.1 deg cells (MODIS, FIRMS) + recent VIIRS cells
fy = {}
for y in range(2001, 2025):
    p = f'{F}/fire_{y}.npy'
    if not os.path.exists(p): continue
    A = np.load(p).reshape(180, 2, 350, 2).sum((1, 3)); idx = np.flatnonzero(A >= 200)
    fy[y] = np.column_stack([idx, A.ravel()[idx].round()]).astype(int).ravel().tolist()
rec = json.load(open(f'{F}/recent.json')) if os.path.exists(f'{F}/recent.json') else None
json.dump({'g': {'d': 0.2, 'lat0': 70, 'lon0': -25, 'nx': 350}, 'y': fy, 'src': 'NASA FIRMS MODIS: fire pixel-days per 0.2 deg square per year, shown where >= 200'}, open(f'{S}/fires.json', 'w'), separators=(',', ':'))
M['fires'] = dict(years=sorted(fy))
if rec: json.dump(rec, open(f'{S}/fires_now.json', 'w'), separators=(',', ':'))
if os.path.exists('/home/claude/work/live_out/stations_now.json'):
    os.system(f'cp /home/claude/work/live_out/stations_now.json {S}/stations_now.json')
json.dump(M, open(f'{S}/meta.json', 'w'), separators=(',', ':'))
print('d3 atlases', math.ceil(len(ids) / PER), 'cities', len(ids), '| fire years', len(fy), 'fires.json KB', os.path.getsize(f'{S}/fires.json') // 1024,
      '| d3 KB', sum(os.path.getsize(f) for f in glob.glob(f'{S}/d3/*')) // 1024)
