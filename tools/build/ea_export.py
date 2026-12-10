"""Write the East Asia page data in the formats the Europe page reads (as na_export.py).

Inputs: dl/ea/fin.npz and near.npz (ea_build.py), dl/ea/st/*.json, work/ea_cv_*.json, dl/ne_50m_admin0.geojson.
Output (OUT, default site/east-asia):
  meta.json   grid, years 1998-2025, layers, the cities in ea_cities.py with yearly values, city means, held-out errors
  b/<k>/<y>.png  8-bit maps (row 0 = south), 0 = no data. Shown only over China (with Hong Kong and Macau), Taiwan,
              Japan, both Koreas and Mongolia: the monitors that correct the maps are there, and the page is about them.
              NO2 has no map before 2005 (satellite record); SO2 is blank more than 250 km from a monitor.
  st/<k>.json    monitors (s = [lat, lon, source, type], v = {year: [[i, value]]})
python3 ea_export.py [OUT]
"""
import json, os, sys
import numpy as np
import shapely
from shapely.geometry import shape
from PIL import Image
from scipy.ndimage import map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ea_cities import CITIES

D = '/home/claude/dl/ea'; W = '/home/claude/work'
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'east-asia')
Y = list(range(1998, 2026))
KS = ['pm', 'no2', 'pm10', 'so2'] + (['o3'] if os.path.exists('/home/claude/dl/ea/st/o3.json') else [])   # o3 once the archives carry it
Q = {'pm': [0.5, 150], 'no2': [0.5, 150], 'pm10': [0.5, 200], 'o3': [20, 200], 'so2': [0.05, 100]}   # same as Europe
NEAR_KM = {'so2': 250, 'o3': 250}   # ozone from 2015 is not blanked (see grid): with China's network its smooth level held up 500-1,500 km out
LA0, LO0, DD, NY, NX = 18.05, 73.05, 0.1, 360, 730
COUNTRIES = {'China', 'Hong Kong', 'Macao', 'Taiwan', 'Japan', 'South Korea', 'North Korea', 'Mongolia'}

F = np.load(f'{D}/fin.npz'); N = np.load(f'{D}/near.npz')
LAg, LOg = np.meshgrid(LA0 + DD * np.arange(NY), LO0 + DD * np.arange(NX), indexing='ij')
geo = [shape(f['geometry']) for f in json.load(open('/home/claude/dl/ne_50m_admin0.geojson'))['features'] if f['properties']['NAME'] in COUNTRIES]
assert len(geo) == len(COUNTRIES), len(geo)
MASK = shapely.contains_xy(shapely.union_all(geo).buffer(0.08), LOg, LAg)   # ~8 km margin keeps coastal cells


LEEDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'cn', 'leeds_cnemc_yearly.json')))


def public_stations(st, k):
    """Station values published on the page. China's national network: only the stations and years in the University of
    Leeds archive (Silver et al. 2020, doi:10.5518/878, CC BY 4.0: 197 stations, May 2014 - June 2020, so full years
    2015-2019), at Leeds's coordinates and with Leeds's values (yearly means from the hourly files, >= 75 % of hours, gases
    at 20 deg C as ours). The full network (quotsoft.net archive, 2014-2025) still corrects the maps, but its station
    values are not republished until its terms are known. Other networks are published as they are."""
    S = st['s']; used = sorted({i for y, L in st['v'].items() if int(y) >= Y[0] for i, _ in L if S[i][2] != 'cn-cnemc'})
    new = {i: j for j, i in enumerate(used)}; S2 = [S[i] for i in used]
    v = {y: [[new[i], x] for i, x in L if i in new] for y, L in st['v'].items() if int(y) >= Y[0]}
    for c, r in sorted(LEEDS.items()):
        vals = r['v'].get(k, {})
        if not vals: continue
        S2.append([round(r['lat'], 4), round(r['lon'], 4), 'cn-leeds', 'urban background']); n = len(S2) - 1
        for y, x in vals.items(): v.setdefault(y, []).append([n, x])
    return dict(st, s=S2, v={y: L for y, L in v.items() if L})


def src(k, y):
    # before China's national network (2014), the PM2.5 and NO2 maps over most of the region are the satellite estimate alone
    if k == 'pm': return 'satu' if y < 2014 else ('sat25' if y > 2024 else 'sat')
    if k == 'no2': return 'none' if y < 2005 else ('satu' if y < 2014 else ('sat25' if y > 2024 else 'sat'))
    if k == 'pm10': return 'ratio'
    if k == 'o3': return 'mono3' if y >= 2015 else 'mon'
    return 'mon'   # SO2: from 2003-2011 China's 30 provincial capitals come in through the Statistical Yearbook


def grid(k, y):
    if f'{k}_{y}' not in F.files: return np.full((NY, NX), np.nan, np.float32)
    a = F[f'{k}_{y}'].astype(np.float32).copy(); a[~MASK] = np.nan
    if k in NEAR_KM and f'{k}_{y}' in N.files and not (k == 'o3' and y >= 2015): a[N[f'{k}_{y}'] > NEAR_KM[k]] = np.nan
    return a


def quant(a, k):
    lo, hi = Q[k]
    q = np.where(np.isfinite(a) & (a > 0), 1 + np.round(254 * np.log(np.clip(a, lo, hi) / lo) / np.log(hi / lo)), 0)
    return q.astype(np.uint8)


def at(a, la, lo):
    z = np.nan_to_num(a, nan=-1); r, c = (la - LA0) / DD, (lo - LO0) / DD
    v = float(map_coordinates(z, [[r], [c]], order=1, mode='nearest')[0])
    if v <= 0:   # coastal city: nearest land cell within 2 cells
        i, j = int(round(r)), int(round(c)); w = z[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3]; w = w[w > 0]
        v = float(np.median(w)) if w.size else -1
    return round(v, 1) if v > 0 else None


os.makedirs(f'{OUT}/st', exist_ok=True)
layers, cities = [], [dict(n=n, c=c, lat=la, lon=lo, v={}) for n, c, la, lo in CITIES]
means = {}
for k in KS:
    os.makedirs(f'{OUT}/b/{k}', exist_ok=True)
    for c in cities: c['v'][k] = []
    for y in Y:
        a = grid(k, y)
        Image.fromarray(quant(a, k), 'L').save(f'{OUT}/b/{k}/{y}.png', optimize=True)
        for c in cities: c['v'][k].append(at(a, c['lat'], c['lon']))
    vals = np.array([[v if v is not None else np.nan for v in c['v'][k]] for c in cities])
    with np.errstate(all='ignore'): mm = np.nanmean(vals, 0)
    means[k] = [round(float(x), 2) if np.isfinite(x) else None for x in mm]
    layers.append(dict(id=k, years=Y, q=Q[k], src=[src(k, y) for y in Y]))
    st = public_stations(json.load(open(f'{D}/st/{k}.json')), k)
    json.dump(st, open(f'{OUT}/st/{k}.json', 'w'), separators=(',', ':'))
    print(k, 'city mean', Y[0], means[k][0], '2025', means[k][-1])
val = {}
for k in KS:
    f = f'{W}/ea_cv_{k}.json'
    if os.path.exists(f):
        r = json.load(open(f)); val[k] = {'method': r['settings'], 'before': r['before'], 'after': r['after']}
land = MASK & np.isfinite(F[f'pm_{Y[-1]}'])
meta = dict(grid=dict(lat0=LA0, lon0=LO0, d=DD, ny=NY, nx=NX, nland=int(land.sum())), years=Y, layers=layers, cities=cities,
            eu=means, val=val, tl=[], base=dict(d=DD, lat0=LA0, lon0=LO0, nx=NX, ny=NY), d1={},
            d2=dict(year=0, d=0.01, tile=5, n=500, tiles={}), popshare={}, bsplit=True)
if os.path.exists(f'{OUT}/meta.json'):   # keep settings written by later steps (photos)
    old = json.load(open(f'{OUT}/meta.json'))
    for k in ('tl', 'tlbox', 'tlx', 'tlw', 'popshare'):
        if old.get(k) and not meta.get(k): meta[k] = old[k]
json.dump(meta, open(f'{OUT}/meta.json', 'w'), separators=(',', ':'))
print('wrote', OUT, round(os.path.getsize(f'{OUT}/meta.json') / 1024), 'kB meta,', len(cities), 'cities')
