"""East Asia corrected maps: satellite base x exp(station correction), settings from ea_resid_cv.py (work/ea_cv_<k>.json).

Correction from every background monitor that year (needs >= 5, or >= 3 where the correction is local only: no overall offset;
PM10 before 2015 has none, since its base is already scaled to the 2015-17 corrected maps); computed on a 0.2° grid and interpolated (the kernel is
25 km or longer). Years without monitors keep the satellite map. Monitor years after the last satellite year (2025) start from the
latest satellite map and take that year's correction (as Europe's latest year). Also writes the distance to the nearest monitor used.
    python3 tools/build/ea_build.py  ->  dl/ea/fin.npz ({k}_{y}, float32, 360 x 730), dl/ea/near.npz ({k}_{y} km, uint16)"""
import json, numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

D = '/home/claude/dl/ea'; W = '/home/claude/work'
LA0, LO0, NY, NX = 18.05, 73.05, 360, 730
lat = LA0 + 0.1 * np.arange(NY); lon = LO0 + 0.1 * np.arange(NX); LA, LO = np.meshgrid(lat, lon, indexing='ij')
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 6371.0
G = xyz(LA, LO).reshape(-1, 3)
lat2 = LA0 + 0.05 + 0.2 * np.arange(NY // 2); lon2 = LO0 + 0.05 + 0.2 * np.arange(NX // 2)
LA2, LO2 = np.meshgrid(lat2, lon2, indexing='ij'); GC = xyz(LA2, LO2).reshape(-1, 3); G2 = (GC ** 2).sum(1)
UPS = np.meshgrid((lat - lat2[0]) / 0.2, (lon - lon2[0]) / 0.2, indexing='ij')
def up(a): return map_coordinates(a.reshape(NY // 2, NX // 2).astype(np.float64), UPS, order=1, mode='nearest').reshape(-1).astype(np.float32)
def at(a, la, lo):
    z = np.nan_to_num(a, nan=-1); r = (la - LA0) / 0.1; c = (lo - LO0) / 0.1
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
def field(Xs, r, L, lam, g, chunk=40000):
    b0 = np.median(r) * len(r) / (len(r) + 20) if g else 0.0
    rr = (r - b0).astype(np.float64); X2 = (Xs ** 2).sum(1); out = np.empty(len(GC), np.float32)
    for i in range(0, len(GC), chunk):
        d2 = np.maximum(G2[i:i + chunk, None] + X2[None] - 2.0 * (GC[i:i + chunk] @ Xs.T), 0)
        w = np.exp(-d2 / (2 * L * L)); out[i:i + chunk] = b0 + (w @ rr) / (w.sum(1) + lam)
    return up(out)

P2 = [float(x) for x in __import__('os').environ.get('EA_PASS2', '15,0.3').split(',')] if __import__('os').environ.get('EA_PASS2', '15,0.3') != 'off' else None   # km, lambda; 'off' for one pass
KS = __import__('os').environ.get('EA_KS', 'pm,no2').split(',')   # pm10, so2 after ea_base2.py
old = dict(np.load(f'{D}/fin.npz')) if KS != ['pm', 'no2'] else {}; oldn = dict(np.load(f'{D}/near.npz')) if old else {}
fin, near = {k_: v for k_, v in old.items() if k_.split('_')[0] not in KS}, {k_: v for k_, v in oldn.items() if k_.split('_')[0] not in KS}
for k, f in [(k, {'pm': 'pm25_sat', 'no2': 'no2_sat', 'pm10': 'base_pm10', 'so2': 'base_so2', 'o3': 'base_o3'}[k]) for k in KS]:
    Z = np.load(f'{D}/{f}.npz'); YS = [int(y) for y in Z['years']]; A = Z[k]
    s = json.load(open(f'{W}/ea_cv_{k}.json'))['settings']; st = json.load(open(f'{D}/st/{k}.json'))
    last = max(int(y) for y in st['v'])            # monitor years after the last satellite year (2025): the latest satellite map as base
    todo = [(y, A[yi]) for yi, y in enumerate(YS)] + [(y, A[-1]) for y in range(YS[-1] + 1, last + 1)]
    # PM10 before 2015: years are done newest first, and where a year has no monitor nearby the correction of the next
    # monitored year is carried back (China's yearbook cities start in 2003, Korea in 2001), fading in over ~100 km
    back = k == 'pm10'; Rc = None
    if back: todo = sorted(todo, key=lambda t: -t[0])
    for y, a in todo:
        b = a.astype(np.float32)
        carry = back and y < 2015 and Rc is not None
        o = [(st['s'][i][0], st['s'][i][1], v) for i, v in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and v > 0]
        g = s['g'] and not (k == 'pm10' and y < 2015)   # before 2015 the PM10 base is PM2.5 x the 2015-17 corrected ratio: no overall offset
        if len(o) < (5 if g else 3):
            fin[f'{k}_{y}'] = (b.reshape(-1) * np.exp(Rc)).reshape(NY, NX).astype(np.float32) if carry else b; continue
            # (a local-only correction fades away from the monitors, so 3 are enough)
        la, lo, v = (np.array(t) for t in zip(*o)); fo = at(b, la, lo); ok = np.isfinite(fo)
        Xs = xyz(la[ok], lo[ok]); r = np.log(np.clip(v[ok] / fo[ok], .25, 4))
        R = field(Xs, r, s['L'], s['lam'], g)
        if P2:   # second, short-range pass on what the first leaves at the monitors (9 Dec 2026): monitored places keep their values
            b0 = np.median(r) * len(r) / (len(r) + 20) if g else 0.0
            d2 = np.maximum((Xs ** 2).sum(1)[:, None] + (Xs ** 2).sum(1)[None] - 2.0 * (Xs @ Xs.T), 0); w = np.exp(-d2 / (2 * s['L'] ** 2))
            r1 = b0 + (w @ (r - b0)) / (w.sum(1) + s['lam']); R = R + field(Xs, r - r1, P2[0], P2[1], 0)
        dist, _ = cKDTree(Xs).query(G)
        if carry: R = R + (1 - np.exp(-dist ** 2 / (2 * 100.0 ** 2))).astype(np.float32) * Rc   # far from this year's monitors: the later correction
        if back and y < 2015: Rc = R.astype(np.float32)   # from 2015 the base is not ratio-scaled, so nothing is carried across 2015
        fin[f'{k}_{y}'] = (b.reshape(-1) * np.exp(R)).reshape(NY, NX).astype(np.float32)   # NaN (sea, no data) stays NaN
        near[f'{k}_{y}'] = np.minimum(dist, 65000).reshape(NY, NX).astype(np.uint16)
    print(k, s, {y: round(float(np.nanmean(fin[f'{k}_{y}'])), 1) for y in (YS[0], 2013, 2019, YS[-1], last) if f'{k}_{y}' in fin}, flush=True)
np.savez_compressed(f'{D}/fin.npz', **fin); np.savez_compressed(f'{D}/near.npz', **near)
