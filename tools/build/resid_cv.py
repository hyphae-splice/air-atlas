"""Year-specific station correction of the 0.1 deg fields, tested with spatial block cross-validation.
Model: corrected = F * exp(R), R(x) = b + sum_i w_i (r_i - b) / (sum_i w_i + lam), w_i = exp(-d^2 / 2L^2),
r_i = log(obs_i / F_i) at background stations of that year, b = shrunk median of r_i (continent-wide bias), optional.
Held-out evaluation: stations grouped in 2x2 deg blocks, 5 folds; every station is predicted by a correction fitted without its block."""
import json, numpy as np, itertools, sys
from scipy.ndimage import gaussian_filter, map_coordinates
S = '/home/claude/site5'; F = np.load('/home/claude/dl/fin.npz'); Y = list(range(1990, 2025)); NY, NX = 360, 700
KS = sys.argv[1:] or ['pm', 'no2', 'pm10', 'o3', 'so2']
def field(k, y): return F[f'{k}_{y}'].astype(np.float32)
def obs(k, y, st):
    out = []
    for i, v in st['v'].get(str(y), []):
        la, lo, kind, typ = st['s'][i]
        if not typ.endswith('background') or v is None or v <= 0: continue
        if not (34.05 <= la <= 69.95 and -24.95 <= lo <= 44.95): continue
        out.append((la, lo, v))
    return np.array(out) if out else np.zeros((0, 3))
def at(a, la, lo):  # bilinear on the 0.1 deg grid, NaN-aware via nearest fallback
    r = (la - 34.05) / 0.1; c = (lo + 24.95) / 0.1
    v = map_coordinates(np.nan_to_num(a, nan=-1), [r, c], order=1, mode='nearest'); n = map_coordinates(np.nan_to_num(a, nan=-1), [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
def rfield(la, lo, r, L, lam, glob):
    b = 0.0
    if glob and len(r): b = np.median(r) * len(r) / (len(r) + 20)  # shrink the continent-wide bias when there are few stations
    gr = np.clip(np.round((la - 34.05) / 0.1).astype(int), 0, NY - 1); gc = np.clip(np.round((lo + 24.95) / 0.1).astype(int), 0, NX - 1)
    num = np.zeros((NY, NX)); den = np.zeros((NY, NX)); np.add.at(num, (gr, gc), r - b); np.add.at(den, (gr, gc), 1)
    sy = L / 11.1; sx = L / (11.1 * np.cos(np.radians(50))); norm = 2 * np.pi * sy * sx
    num = gaussian_filter(num, (sy, sx), mode='constant', truncate=3) * norm; den = gaussian_filter(den, (sy, sx), mode='constant', truncate=3) * norm
    return b + num / (den + lam), den
def score(o, p):
    ok = np.isfinite(o) & np.isfinite(p); o, p = o[ok], p[ok]; e = p - o
    return dict(n=int(len(o)), rmse=round(float(np.sqrt((e**2).mean())), 2), bias_pct=round(float((p.mean() / o.mean() - 1) * 100), 1),
                r=round(float(np.corrcoef(o, p)[0, 1]), 3) if len(o) > 2 else None, mae=round(float(np.abs(e).mean()), 2))
PERIODS = {'1990-1999': range(1990, 2000), '2000-2012': range(2000, 2013), '2013-2023': range(2013, 2024)}
GRID = [(L, lam, g) for L in (40, 80, 150, 300) for lam in (0.3, 1, 3) for g in (False, True)]
RES = {}
for k in KS:
    st = json.load(open(f'{S}/st/{k}.json')); data = {}
    for y in Y:
        o = obs(k, y, st)
        if len(o) < 5: continue
        f = field(k, y); fo = at(f, o[:, 0], o[:, 1]); ok = np.isfinite(fo); o, fo = o[ok], fo[ok]
        blk = (np.floor(o[:, 0] / 2) * 1000 + np.floor(o[:, 1] / 2)).astype(int); fold = (blk * 2654435761 % 2**32) % 5
        la = np.radians(o[:, 0]); lo = np.radians(o[:, 1]); xyz = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
        D2 = ((xyz[:, None, :] - xyz[None, :, :])**2).sum(-1)
        data[y] = (o, fo, fold, D2)
    best = None; table = {}
    for (L, lam, g) in GRID:
        P = []; O = []; B = []; YY = []
        for y, (o, fo, fold, D2) in data.items():
            r = np.log(np.clip(o[:, 2] / fo, 1 / 3, 3)); p = np.full(len(o), np.nan); W = np.exp(-D2 / (2 * L * L))
            for f_ in range(5):
                tr = fold != f_; te = ~tr
                if tr.sum() < 3 or te.sum() == 0: continue
                b0 = np.median(r[tr]) * tr.sum() / (tr.sum() + 20) if g else 0.0
                w = W[np.ix_(te, tr)]; R = b0 + (w @ (r[tr] - b0)) / (w.sum(1) + lam)
                p[te] = fo[te] * np.exp(R)
            P.append(p); O.append(o[:, 2]); B.append(fo); YY.append(np.full(len(o), y))
        P, O, B, YY = map(np.concatenate, (P, O, B, YY)); ok = np.isfinite(P)
        s = score(O[ok], P[ok]); table[(L, lam, g)] = s
        if best is None or s['rmse'] < best[1]['rmse']: best = ((L, lam, g), s, P, O, B, YY)
    (L, lam, g), s, P, O, B, YY = best
    rep = {'chosen': dict(L_km=L, lam=lam, continent_bias=g), 'periods': {}}
    for nm, yrs in PERIODS.items():
        m = np.isin(YY, list(yrs)) & np.isfinite(P)
        if m.sum() >= 20: rep['periods'][nm] = {'before': score(O[m], B[m]), 'after_heldout': score(O[m], P[m])}
    RES[k] = rep
    print(k, 'chosen', rep['chosen'], flush=True)
    for nm, v in rep['periods'].items(): print('  ', nm, 'before', v['before'], '\n   ', ' ' * len(nm), 'after ', v['after_heldout'], flush=True)
json.dump(RES, open(f'/home/claude/work/resid_cv_{"_".join(KS)}.json', 'w'), indent=1)
