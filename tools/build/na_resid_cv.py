"""North America station correction, chosen by spatial block cross-validation (as resid_cv2.py for Europe).

Base map x exp(correction), the correction being a Gaussian-kernel average of log(monitor / base) at
background monitors (length L, damping lam, optional shrink of the median g), either one field or
separate rural and urban fields blended by population density (u = 0 below 100 people/km2, 1 above
500; GHSL 2020). Every monitor is predicted with its whole 2 x 2 deg block left out (5 folds).

python3 na_resid_cv.py <pm|no2|pm10|o3|so2> [flat]
  flat: use a flat base (the monitors' median) instead of the CAMS map, to test what CAMS adds.
Output: work/na_cv_<k>[_flat].json (best settings and errors per area type and period).
"""
import json
import sys
import numpy as np
from scipy.ndimage import map_coordinates

D = '/home/claude/dl/na'
k = sys.argv[1]
FLAT = len(sys.argv) > 2 and sys.argv[2] == 'flat'
import os
B = np.load(f'{D}/base_flat.npz' if FLAT else os.environ.get('BASE', f'{D}/base_all.npz'))   # BASE: test another base file
P = np.load(f'{D}/popdens.npz')['p001']
st = json.load(open(os.environ.get('STDIR', f'{D}/st') + f'/{k}.json'))   # STDIR: test another station set
Y = list(range(1990, 2026))
LA0, LO0 = 15.05, -129.95


def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0


def at(a, la, lo):
    r = (la - LA0) / 0.1
    c = (lo - LO0) / 0.1
    z = np.nan_to_num(a, nan=-1)
    v = map_coordinates(z, [r, c], order=1, mode='nearest')
    n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n)
    return np.where(v > 0, v, np.nan)


def urb(la, lo):
    d = P[np.clip(((la - 15.005) / 0.01).round().astype(int), 0, 4499), np.clip(((lo + 129.995) / 0.01).round().astype(int), 0, 6999)]
    return np.clip((d - 100) / 400, 0, 1)


data = {}
for y in Y:
    o = [(st['s'][i][0], st['s'][i][1], v, st['s'][i][3].split()[0]) for i, v in st['v'].get(str(y), [])
         if st['s'][i][3].endswith('background') and v and v > 0 and 15.05 <= st['s'][i][0] <= 59.95 and -129.95 <= st['s'][i][1] <= -60.05]
    if len(o) < 5 or f'{k}_{y}' not in B.files:
        continue
    la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); ar = np.array([x[3] for x in o])
    fo = at(B[f'{k}_{y}'].astype(np.float32), la, lo)
    ok = np.isfinite(fo)
    la, lo, v, ar, fo = la[ok], lo[ok], v[ok], ar[ok], fo[ok]
    X = xyz(la, lo)
    D2 = ((X[:, None] - X[None]) ** 2).sum(-1)
    blk = (np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(int)
    data[y] = dict(v=v, fo=fo, ar=ar, D2=D2, fold=(blk * 2654435761 % 2**32) % 5, u=urb(la, lo),
                   rural=ar == 'rural', r=np.log(np.clip(v / fo, 1 / 4, 4)))


def corr(W, r, tr_m, te, lam, g):
    if tr_m.sum() == 0:
        return None
    b0 = np.median(r[tr_m]) * tr_m.sum() / (tr_m.sum() + 20) if g else 0.0
    w = W[np.ix_(te, tr_m)]
    return b0 + (w @ (r[tr_m] - b0)) / (w.sum(1) + lam)


def run(L, lam, g, split):
    Po, Oo, Bo, Ar, Yr = [], [], [], [], []
    for y, d in data.items():
        W = np.exp(-d['D2'] / (2 * L * L))
        p = np.full(len(d['v']), np.nan)
        for f_ in range(5):
            tr = d['fold'] != f_; te = ~tr
            if tr.sum() < 3 or te.sum() == 0:
                continue
            Rall = corr(W, d['r'], tr, te, lam, g)
            if split:
                Rr = corr(W, d['r'], tr & d['rural'], te, lam, g); Ru = corr(W, d['r'], tr & ~d['rural'], te, lam, g)
                Rr = Rall if Rr is None else Rr; Ru = Rall if Ru is None else Ru
                R = (1 - d['u'][te]) * Rr + d['u'][te] * Ru
            else:
                R = Rall
            p[te] = d['fo'][te] * np.exp(R)
        Po.append(p); Oo.append(d['v']); Bo.append(d['fo']); Ar.append(d['ar']); Yr.append(np.full(len(p), y))
    return [np.concatenate(x) for x in (Po, Oo, Bo, Ar, Yr)]


def sc(o, p):
    if len(o) < 3:
        return None
    e = p - o
    r2 = 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum()
    return dict(n=int(len(o)), mae=round(float(np.abs(e).mean()), 3), rmse=round(float(np.sqrt((e ** 2).mean())), 3),
                bias_pct=round(float((p.mean() / o.mean() - 1) * 100), 1), r2=round(float(r2), 3))


res = []
for split in (False, True):
    for L in (40, 80, 150, 300):
        for lam in (0.3, 1, 3):
            for g in (False, True):
                p, o, b, ar, yr = run(L, lam, g, split)
                ok = np.isfinite(p)
                res.append(dict(split=split, L=L, lam=lam, g=g, all=sc(o[ok], p[ok]),
                                before=sc(o[ok], b[ok]), _p=p, _o=o, _b=b, _ar=ar, _yr=yr))
best = min(res, key=lambda r: r['all']['rmse'])
p, o, b, ar, yr = best['_p'], best['_o'], best['_b'], best['_ar'], best['_yr']
ok = np.isfinite(p)
rep = {'pollutant': k, 'base': 'flat' if FLAT else 'map', 'settings': {x: best[x] for x in ('split', 'L', 'lam', 'g')},
       'grid': [{x: r[x] for x in ('split', 'L', 'lam', 'g')} | {'rmse': r['all']['rmse'], 'mae': r['all']['mae']} for r in res],
       'all': {'before': sc(o[ok], b[ok]), 'after': sc(o[ok], p[ok])}, 'area': {}, 'period': {}}
for a in ('rural', 'suburban', 'urban'):
    m = ok & (ar == a)
    rep['area'][a] = {'before': sc(o[m], b[m]), 'after': sc(o[m], p[m])}
for lo_, hi in ((1990, 1999), (2000, 2009), (2010, 2019), (2020, 2025)):
    m = ok & (yr >= lo_) & (yr <= hi)
    rep['period'][f'{lo_}-{hi}'] = {'before': sc(o[m], b[m]), 'after': sc(o[m], p[m])}
single = min([r for r in res if not r['split']], key=lambda r: r['all']['rmse'])
rep['best_single_rmse'] = single['all']['rmse']
json.dump(rep, open(f'/home/claude/work/na_cv_{k}{"_flat" if FLAT else ""}{os.environ.get("TAG", "")}.json', 'w'), indent=1)
a = rep['all']
print(k, rep['base'], rep['settings'], '| R2', a['before']['r2'], '->', a['after']['r2'], '| MAE', a['before']['mae'], '->', a['after']['mae'],
      '| bias%', a['before']['bias_pct'], '->', a['after']['bias_pct'], '| single-field RMSE', single['all']['rmse'], 'best', a['after']['rmse'], flush=True)
