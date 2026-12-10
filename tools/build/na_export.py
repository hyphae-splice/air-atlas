"""Write the North America page data in the same formats the Europe page reads.

Inputs: dl/na/fin.npz and near.npz (na_build.py), dl/na/st/*.json, dl/na/popdens.npz, work/na_cv_*.json.
Output (OUT, default site/north-america):
  meta.json   grid, years, layers (log-scale 8-bit ranges as Europe), 80 cities with yearly values,
              region means, share of people within the WHO guideline, held-out errors
  b/<k>/<y>.png  8-bit maps (row 0 = south), 0 = no data; ozone and SO2 blank more than 250 km from a monitor
              (SO2: 60 km around a city whose monitors are the only ones within 250 km, from na_reach.py)
  st/<k>.json    monitors (as Europe: s = [lat, lon, source, type], v = {year: [[i, value]]})

python3 na_export.py [OUT]
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from na_cities import CITIES

D = '/home/claude/dl/na'
W = '/home/claude/work'
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'north-america')
Y = list(range(1990, 2026))
KS = ['pm', 'no2', 'pm10', 'o3', 'so2']
Q = {'pm': [0.5, 150], 'no2': [0.5, 150], 'pm10': [0.5, 200], 'o3': [20, 200], 'so2': [0.05, 100]}   # same as Europe
NEAR_KM = {'o3': 250, 'so2': 250}
LA0, LO0, DD, NY, NX = 15.05, -129.95, 0.1, 450, 700
WHO = {'pm': 5, 'no2': 10, 'pm10': 15, 'o3': 60, 'so2': 20}     # the page's green level for each layer

F = np.load(f'{D}/fin.npz'); N = np.load(f'{D}/near.npz')
P = np.load(f'{D}/popdens.npz')['p001']
area = (111.32 * 0.01) ** 2 * np.cos(np.radians(15.005 + 0.01 * np.arange(4500)))[:, None]
POP = (P * area).reshape(NY, 10, NX, 10).sum((1, 3))            # people per 0.1 deg cell


def src(k, y):
    if k == 'pm':
        return 'meng' if y < 1998 else ('sat25' if y > 2024 else 'sat')
    if k == 'no2':
        return 'back' if y < 2005 else ('sat25' if y > 2024 else 'sat')
    if k == 'pm10':
        return 'ratio'
    if k == 'o3' and O3F is not None:
        return 'monf'
    return 'mon'


REACH = np.load(f'{D}/reach.npz') if os.path.exists(f'{D}/reach.npz') else None   # na_reach.py: 60 km around isolated city networks


O3F = np.load(f'{D}/o3_fill.npz') if os.path.exists(f'{D}/o3_fill.npz') else None   # na_o3_fill.py
def _fillarea():   # land of the US, Canada and Puerto Rico plus a ~30 km coastal strip, 0.1 deg, row 0 = south
    import rasterio.features as rf
    from rasterio.transform import from_origin
    from scipy.ndimage import binary_dilation
    g = json.load(open('/home/claude/dl/ne_50m_admin0.geojson'))
    m = rf.rasterize([(f['geometry'], 1) for f in g['features'] if f['properties']['ADM0_A3'] in ('USA', 'CAN', 'PRI')],
                     out_shape=(NY, NX), transform=from_origin(LO0 - 0.05, LA0 - 0.05 + NY * 0.1, 0.1, 0.1), fill=0, dtype='uint8')
    return binary_dilation(m[::-1].astype(bool), iterations=3)   # the strip keeps coastal cities' sampling whole
FILLA = _fillarea() if O3F is not None else None


def grid(k, y):
    a = F[f'{k}_{y}'].astype(np.float32).copy()
    if k == 'o3' and O3F is not None and f'o3_{y}' in N.files:
        # US, Canada, Puerto Rico and their coasts: beyond 150 km from a monitor blend into the CAMS-based fill, fully beyond 350 km (na_o3_fill.py)
        d = N[f'o3_{y}'].astype(np.float32); w = np.clip((d - 150) / 200, 0, 1) * FILLA   # near.npz is uint16 km
        f = O3F[f'o3_{y}']; ok = np.isfinite(a) & (a > 0) & (f > 0)
        a = np.where(ok, np.exp((1 - w) * np.log(np.where(ok, a, 1)) + w * np.log(np.where(ok, f, 1))), a).astype(np.float32)
        lim = REACH[f'o3_{y}'] if REACH is not None and f'o3_{y}' in REACH.files else NEAR_KM['o3']
        a[(d > lim) & ~FILLA] = np.nan            # Mexico, Central America, the open sea: blank far from monitors, as before
        return a
    if k in NEAR_KM and f'{k}_{y}' in N.files:
        lim = REACH[f'{k}_{y}'] if REACH is not None and f'{k}_{y}' in REACH.files else NEAR_KM[k]
        a[N[f'{k}_{y}'] > lim] = np.nan
    return a


def quant(a, k):
    lo, hi = Q[k]
    q = np.where(np.isfinite(a) & (a > 0), 1 + np.round(254 * np.log(np.clip(a, lo, hi) / lo) / np.log(hi / lo)), 0)
    return q.astype(np.uint8)


def at(a, la, lo):
    z = np.nan_to_num(a, nan=-1)
    v = float(map_coordinates(z, [[(la - LA0) / DD], [(lo - LO0) / DD]], order=1, mode='nearest')[0])
    return round(v, 1) if v > 0 else None


os.makedirs(f'{OUT}/st', exist_ok=True)
layers, cities = [], [dict(n=n, c=c, lat=la, lon=lo, v={}) for n, c, la, lo in CITIES]
means, popshare = {}, {}
land = None
for k in KS:
    os.makedirs(f'{OUT}/b/{k}', exist_ok=True)
    for c in cities:
        c['v'][k] = []
    popshare[k] = {}
    for y in Y:
        a = grid(k, y)
        if land is None:
            land = np.isfinite(F[f'pm_{y}'])
        Image.fromarray(quant(a, k), 'L').save(f'{OUT}/b/{k}/{y}.png', optimize=True)
        for c in cities:
            c['v'][k].append(at(a, c['lat'], c['lon']))
        ok = np.isfinite(a) & (POP > 0)
        if ok.any() and k in WHO:
            popshare[k][str(y)] = round(float(POP[ok & (a <= WHO[k])].sum() / POP[ok].sum()), 4)
    vals = np.array([[v if v is not None else np.nan for v in c['v'][k]] for c in cities])
    means[k] = [round(float(x), 2) if np.isfinite(x) else None for x in np.nanmean(vals, 0)]
    layers.append(dict(id=k, years=Y, q=Q[k], src=[src(k, y) for y in Y]))
    st = json.load(open(f'{D}/st/{k}.json'))
    json.dump(st, open(f'{OUT}/st/{k}.json', 'w'), separators=(',', ':'))
    print(k, 'city mean 1990', means[k][0], '2025', means[k][-1], '| people within WHO level 2025:', popshare[k].get('2025'))

val = {}
for k in KS:
    f = f'{W}/na_cv_{k}{"_flat" if k in ("o3", "so2") else ""}.json'
    if os.path.exists(f):
        r = json.load(open(f))
        val[k] = {'method': r['settings'], 'all': r['all'], 'period': r['period'], 'area': r['area']}
meta = dict(grid=dict(lat0=LA0, lon0=LO0, d=DD, ny=NY, nx=NX, nland=int(land.sum())), years=Y, layers=layers, cities=cities,
            eu=means, val=val, tl=[], base=dict(d=DD, lat0=LA0, lon0=LO0, nx=NX, ny=NY), d1={},
            d2=dict(year=0, d=0.01, tile=5, n=500, tiles={}), popshare=popshare, bsplit=True)
if os.path.exists(f'{OUT}/meta.json'):   # keep what later steps wrote: photos (na_photos.py, tlhx_windows.py), street-level NO2 (d3, lur_pack.py) ...
    old = json.load(open(f'{OUT}/meta.json'))
    for k, v in old.items():                # every key this script does not write, and its empty 'tl'
        if k not in meta or (k == 'tl' and v and not meta[k]): meta[k] = v
json.dump(meta, open(f'{OUT}/meta.json', 'w'), separators=(',', ':'))
print('wrote', OUT, round(os.path.getsize(f'{OUT}/meta.json') / 1024), 'kB meta,', len(cities), 'cities')
# The 1990-1997 PM2.5 reconstruction (and PM10 made from it) also covers the sea; the satellite years don't. Cut the early
# years to the satellite years' area so the sea doesn't switch off in 1998 (see sea_mask.py).
import subprocess
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sea_mask.py'), OUT, 'pm,pm10', '1990', '1997', 'pm', '1998,1999,2000'], check=True)
