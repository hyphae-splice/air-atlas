"""Compare a single station correction with separate rural / urban corrections merged by population density
(u = 0 below 100 inhabitants/km2, 1 above 500, linear between; density from GPW v4.11 2020 at 1 km at the station's location).
Spatial block CV (2x2 deg blocks, 5 folds), every station predicted without its block."""
import json, sys, numpy as np
from scipy.ndimage import map_coordinates
S = '/home/claude/site5'; F = np.load('/home/claude/dl/fin_ext.npz'); P = np.load('/home/claude/dl/popdens.npz')['p001']; Y = list(range(1990, 2026))
k = sys.argv[1]; st = json.load(open(f'{S}/st/{k}.json'))
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
def at(a, la, lo):
    r = (la - 34.05) / 0.1; c = (lo + 24.95) / 0.1; z = np.nan_to_num(a, nan=-1)
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest'); v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
def urb(la, lo):
    d = P[np.clip(((la - 34.005) / 0.01).round().astype(int), 0, 3599), np.clip(((lo + 24.995) / 0.01).round().astype(int), 0, 6999)]
    return np.clip((d - 100) / 400, 0, 1)
data = {}
for y in Y:
    o = [(st['s'][i][0], st['s'][i][1], v, st['s'][i][3].split()[0]) for i, v in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and v and v > 0 and 34.05 <= st['s'][i][0] <= 69.95 and -24.95 <= st['s'][i][1] <= 44.95]
    if len(o) < 5: continue
    la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); ar = np.array([x[3] for x in o])
    fo = at(F[f'{k}_{y}'].astype(np.float32), la, lo); ok = np.isfinite(fo); la, lo, v, ar, fo = la[ok], lo[ok], v[ok], ar[ok], fo[ok]
    X = xyz(la, lo); D2 = ((X[:, None] - X[None]) ** 2).sum(-1); blk = (np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(int)
    data[y] = dict(v=v, fo=fo, ar=ar, D2=D2, fold=(blk * 2654435761 % 2**32) % 5, u=urb(la, lo), rural=ar == 'rural', r=np.log(np.clip(v / fo, 1 / 3, 3)))
def corr(W, r, tr_m, te, lam, g):
    if tr_m.sum() == 0: return None
    b0 = np.median(r[tr_m]) * tr_m.sum() / (tr_m.sum() + 20) if g else 0.0; w = W[np.ix_(te, tr_m)]
    return b0 + (w @ (r[tr_m] - b0)) / (w.sum(1) + lam)
def run(L, lam, g, split):
    Po, Oo, Bo, Ar = [], [], [], []
    for y, d in data.items():
        W = np.exp(-d['D2'] / (2 * L * L)); p = np.full(len(d['v']), np.nan)
        for f_ in range(5):
            tr = d['fold'] != f_; te = ~tr
            if tr.sum() < 3 or te.sum() == 0: continue
            Rall = corr(W, d['r'], tr, te, lam, g)
            if split:
                Rr = corr(W, d['r'], tr & d['rural'], te, lam, g); Ru = corr(W, d['r'], tr & ~d['rural'], te, lam, g)
                Rr = Rall if Rr is None else Rr; Ru = Rall if Ru is None else Ru; R = (1 - d['u'][te]) * Rr + d['u'][te] * Ru
            else: R = Rall
            p[te] = d['fo'][te] * np.exp(R)
        Po.append(p); Oo.append(d['v']); Bo.append(d['fo']); Ar.append(d['ar'])
    return [np.concatenate(x) for x in (Po, Oo, Bo, Ar)]
def sc(o, p): e = p - o; return dict(n=len(o), mae=round(float(np.abs(e).mean()), 3), rmse=round(float(np.sqrt((e**2).mean())), 3), bias_pct=round(float((p.mean() / o.mean() - 1) * 100), 1))
res = []
for split in (False, True):
    for L in (40, 80, 150, 300):
        for lam in (0.3, 1, 3):
            for g in (False, True):
                p, o, b, ar = run(L, lam, g, split); ok = np.isfinite(p)
                res.append(dict(split=split, L=L, lam=lam, g=g, all=sc(o[ok], p[ok]), **{a: sc(o[ok & (ar == a)], p[ok & (ar == a)]) for a in ('rural', 'suburban', 'urban')},
                                before={a: sc(o[ok & (ar == a)], b[ok & (ar == a)]) for a in ('rural', 'suburban', 'urban')} | {'all': sc(o[ok], b[ok])}))
best = {s: min([r for r in res if r['split'] == s], key=lambda r: r['all']['rmse']) for s in (False, True)}
for s, r in best.items():
    print(k, 'split' if s else 'single', 'L', r['L'], 'lam', r['lam'], 'g', r['g'], '| all MAE', r['before']['all']['mae'], '->', r['all']['mae'], 'RMSE', r['before']['all']['rmse'], '->', r['all']['rmse'],
          '| rural MAE', r['before']['rural']['mae'], '->', r['rural']['mae'], 'bias', r['before']['rural']['bias_pct'], '->', r['rural']['bias_pct'],
          '| urban MAE', r['before']['urban']['mae'], '->', r['urban']['mae'], 'bias', r['before']['urban']['bias_pct'], '->', r['urban']['bias_pct'], flush=True)
json.dump({'best': {('split' if s else 'single'): r for s, r in best.items()}}, open(f'/home/claude/work/resid_cv2_{k}.json', 'w'), indent=1)
