"""North America final maps: base x exp(station correction), with the settings chosen by na_resid_cv.py.

pm, no2, pm10: satellite / derived base maps; o3, so2: flat base (monitors only, since the CAMS
reanalysis made the held-out error worse). The correction uses every background monitor that year.
Also writes, for every cell and year, the distance to the nearest monitor used, so the page can fade
monitor-only maps (o3, so2) where no monitor is near.

python3 na_build.py  ->  dl/na/fin.npz ({k}_{y}, float32, 450 x 700), dl/na/near.npz ({k}_{y} km, uint16)
"""
import json
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

D = '/home/claude/dl/na'
W = '/home/claude/work'
Y = list(range(1990, 2026))
BASE = {'pm': 'map', 'no2': 'map', 'pm10': 'map', 'o3': 'flat', 'so2': 'flat'}
LA0, LO0, NY, NX = 15.05, -129.95, 450, 700
lat = LA0 + 0.1 * np.arange(NY); lon = LO0 + 0.1 * np.arange(NX)
LA, LO = np.meshgrid(lat, lon, indexing='ij')


def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 6371.0


G = xyz(LA, LO).reshape(-1, 3)
# the correction is smooth (kernel length 40 km or more), so it is computed on a 0.2 deg grid and interpolated
lat2 = LA0 + 0.05 + 0.2 * np.arange(NY // 2); lon2 = LO0 + 0.05 + 0.2 * np.arange(NX // 2)
LA2, LO2 = np.meshgrid(lat2, lon2, indexing='ij'); GC = xyz(LA2, LO2).reshape(-1, 3)
_r = (lat - lat2[0]) / 0.2; _c = (lon - lon2[0]) / 0.2; UPS = np.meshgrid(_r, _c, indexing='ij')


def up(a):
    return map_coordinates(a.reshape(NY // 2, NX // 2).astype(np.float64), UPS, order=1, mode='nearest').reshape(-1).astype(np.float32)

P = np.load(f'{D}/popdens.npz')['p001']
U = np.clip((P.reshape(NY, 10, NX, 10).mean((1, 3)) - 100) / 400, 0, 1).reshape(-1)   # cell mean density
M = np.load(f'{D}/base_all.npz'); F = np.load(f'{D}/base_flat.npz')


def at(a, la, lo):
    z = np.nan_to_num(a, nan=-1); r = (la - LA0) / 0.1; c = (lo - LO0) / 0.1
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)


G2 = (GC ** 2).sum(1)


def field(Xs, r, L, lam, g, chunk=60000):
    """Kernel-weighted correction on the grid; squared distances as |g|^2 + |x|^2 - 2 g.x (one matrix product)."""
    b0 = np.median(r) * len(r) / (len(r) + 20) if g else 0.0
    rr = (r - b0).astype(np.float64); X2 = (Xs ** 2).sum(1)
    out = np.empty(len(GC), np.float32)
    for i in range(0, len(GC), chunk):
        d2 = np.maximum(G2[i:i + chunk, None] + X2[None] - 2.0 * (GC[i:i + chunk] @ Xs.T), 0)
        w = np.exp(-d2 / (2 * L * L))
        out[i:i + chunk] = b0 + (w @ rr) / (w.sum(1) + lam)
    return up(out)


fin, near, summary = {}, {}, {}
for k, base in BASE.items():
    cv = json.load(open(f'{W}/na_cv_{k}{"_flat" if base == "flat" else ""}.json'))
    s = cv['settings']; L, lam, g, split = s['L'], s['lam'], s['g'], s['split']
    st = json.load(open(f'{D}/st/{k}.json')); B = F if base == 'flat' else M
    for y in Y:
        o = [(st['s'][i][0], st['s'][i][1], v, st['s'][i][3].split()[0]) for i, v in st['v'].get(str(y), [])
             if st['s'][i][3].endswith('background') and v and v > 0 and 15.05 <= st['s'][i][0] <= 59.95 and -129.95 <= st['s'][i][1] <= -60.05]
        b = B[f'{k}_{y}'].astype(np.float32)
        if len(o) < 5:
            fin[f'{k}_{y}'] = b; continue
        la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); ar = np.array([x[3] for x in o])
        fo = at(b, la, lo); ok = np.isfinite(fo); la, lo, v, ar, fo = la[ok], lo[ok], v[ok], ar[ok], fo[ok]
        Xs = xyz(la, lo); r = np.log(np.clip(v / fo, 1 / 4, 4))
        R = field(Xs, r, L, lam, g)
        if split:
            ru = ar == 'rural'
            Rr = field(Xs[ru], r[ru], L, lam, g) if ru.sum() >= 3 else R
            Ru = field(Xs[~ru], r[~ru], L, lam, g) if (~ru).sum() >= 3 else R
            R = (1 - U) * Rr + U * Ru
        fin[f'{k}_{y}'] = (b.reshape(-1) * np.exp(R)).reshape(NY, NX).astype(np.float32)
        dist, _ = cKDTree(Xs).query(G)
        near[f'{k}_{y}'] = np.minimum(dist, 65000).reshape(NY, NX).astype(np.uint16)
    summary[k] = {y: round(float(np.nanmean(fin[f'{k}_{y}'])), 2) for y in (1990, 2000, 2010, 2020, 2025)}
    print(k, base, s, summary[k], flush=True)
np.savez_compressed(f'{D}/fin.npz', **fin)
np.savez_compressed(f'{D}/near.npz', **near)
