"""Which interpolator spreads the station corrections best? Same data, same spatial block CV (2x2 deg blocks, 5 folds).
  kernel  : Gaussian-weighted mean of log(obs/map) with shrinkage to 0 where stations are sparse (current method)
  idw     : inverse distance weighting, power p, within radius
  kriging : simple kriging of log(obs/map) (mean 0), exponential covariance, nugget share n, range a
All on a single (not rural/urban split) correction, so the interpolators are compared like for like."""
import json, sys, numpy as np
from scipy.ndimage import map_coordinates
from scipy.linalg import cho_factor, cho_solve
S = '/home/claude/site5'; F = np.load('/home/claude/dl/fin_ext.npz'); Y = list(range(1990, 2026)); k = sys.argv[1]
st = json.load(open(f'{S}/st/{k}.json'))
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
def at(a, la, lo):
    r = (la - 34.05) / 0.1; c = (lo + 24.95) / 0.1; z = np.nan_to_num(a, nan=-1)
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest'); v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
data = []
for y in Y:
    o = [(st['s'][i][0], st['s'][i][1], v) for i, v in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and v and v > 0 and 34.05 <= st['s'][i][0] <= 69.95 and -24.95 <= st['s'][i][1] <= 44.95]
    if len(o) < 5: continue
    a = np.array(o); fo = at(F[f'{k}_{y}'].astype(np.float32), a[:, 0], a[:, 1]); ok = np.isfinite(fo); a, fo = a[ok], fo[ok]
    X = xyz(a[:, 0], a[:, 1]); D = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1)); blk = (np.floor(a[:, 0] / 2) * 1000 + np.floor(a[:, 1] / 2)).astype(int)
    data.append(dict(v=a[:, 2], fo=fo, D=D, fold=(blk * 2654435761 % 2**32) % 5, r=np.log(np.clip(a[:, 2] / fo, 1 / 3, 3))))
def evaluate(pred):
    P, O, B = [], [], []
    for d in data:
        p = np.full(len(d['v']), np.nan)
        for f_ in range(5):
            tr = d['fold'] != f_; te = ~tr
            if tr.sum() < 3 or te.sum() == 0: continue
            p[te] = d['fo'][te] * np.exp(pred(d['D'][np.ix_(te, tr)], d['D'][np.ix_(tr, tr)], d['r'][tr]))
        P.append(p); O.append(d['v']); B.append(d['fo'])
    P, O, B = map(np.concatenate, (P, O, B)); ok = np.isfinite(P); e = P[ok] - O[ok]
    return dict(rmse=round(float(np.sqrt((e**2).mean())), 3), mae=round(float(np.abs(e).mean()), 3), bias_pct=round(float((P[ok].mean() / O[ok].mean() - 1) * 100), 1))
def kernel(L, lam): return lambda Dte, Dtr, r: (np.exp(-Dte**2 / (2 * L * L)) @ r) / (np.exp(-Dte**2 / (2 * L * L)).sum(1) + lam)
def idw(p, R):
    def f(Dte, Dtr, r):
        w = np.where(Dte < R, 1 / np.maximum(Dte, 1.0) ** p, 0); s = w.sum(1); return np.where(s > 0, (w @ r) / np.maximum(s, 1e-12), 0)
    return f
def kriging(a, nug):
    def f(Dte, Dtr, r):
        s2 = max(np.var(r), 1e-4); C = s2 * (1 - nug) * np.exp(-Dtr / a) + np.eye(len(r)) * s2 * nug; c = s2 * (1 - nug) * np.exp(-Dte / a)
        return c @ cho_solve(cho_factor(C, lower=True), r)
    return f
base = evaluate(lambda Dte, Dtr, r: np.zeros(Dte.shape[0]))
res = {'no correction': base}
res['kernel (best)'] = min((evaluate(kernel(L, lam)) for L in (40, 80, 150, 300) for lam in (0.3, 1, 3)), key=lambda s: s['rmse'])
res['idw (best)'] = min((evaluate(idw(p, R)) for p in (1, 2, 3) for R in (100, 300, 600)), key=lambda s: s['rmse'])
res['kriging (best)'] = min((evaluate(kriging(a, n)) for a in (50, 150, 400) for n in (0.2, 0.4, 0.6)), key=lambda s: s['rmse'])
print(k, json.dumps(res), flush=True); json.dump(res, open(f'/home/claude/work/interp_cv_{k}.json', 'w'))
