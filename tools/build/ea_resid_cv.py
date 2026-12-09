"""East Asia station correction, chosen by spatial block cross-validation (the North America method, na_resid_cv.py).

Base: the ACAG satellite maps (dl/ea/pm25_sat.npz 1998-2024, no2_sat.npz 2005-2024, 0.1°, cell centres 18.05 N, 73.05 E).
Correction: Gaussian-kernel average of log(monitor / base) over background monitors (length L, damping lam, optional
shrink towards the median g). Every monitor is predicted with its whole 2 x 2 deg block left out (5 folds by block).
Scored on 2015-2024 (when China's network is in), overall and by country.
    python3 tools/build/ea_resid_cv.py <pm|no2|pm10|so2>   (pm10, so2: bases from ea_base2.py; scored 2015-2025)   ->  /home/claude/work/ea_cv_<k>.json"""
import json, sys, numpy as np
from scipy.ndimage import map_coordinates

k = sys.argv[1]; D = '/home/claude/dl/ea'
Z = np.load(f'{D}/' + {'pm': 'pm25_sat', 'no2': 'no2_sat', 'pm10': 'base_pm10', 'so2': 'base_so2', 'o3': 'base_o3'}[k] + '.npz'); YS = list(Z['years']); A = Z[k]
st = json.load(open(f'{D}/st/{k}.json'))
LA0, LO0 = 18.05, 73.05
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
def at(a, la, lo):
    z = np.nan_to_num(a, nan=-1); r = (la - LA0) / 0.1; c = (lo - LO0) / 0.1
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
def country(src): return src.split('-')[0]

data = []
for y in range(2015, 2026 if k in ('pm10', 'so2', 'o3') else 2025):
    if y not in YS: continue
    o = [(st['s'][i][0], st['s'][i][1], v, country(st['s'][i][2])) for i, v in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and v > 0]
    la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); cc = np.array([x[3] for x in o])
    fo = at(A[YS.index(y)].astype(np.float32), la, lo); ok = np.isfinite(fo)
    la, lo, v, cc, fo = la[ok], lo[ok], v[ok], cc[ok], fo[ok]
    X = xyz(la, lo); D2 = ((X[:, None] - X[None]) ** 2).sum(-1)
    blk = (np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(int); fold = np.unique(blk, return_inverse=True)[1] % 5
    data.append(dict(y=y, v=v, fo=fo, cc=cc, D2=D2, fold=fold, r=np.log(np.clip(v / fo, .25, 4))))
    print(y, len(v), flush=True)

def score(pred):
    v = np.concatenate([d['v'] for d in data]); cc = np.concatenate([d['cc'] for d in data])
    out = {}
    for name, m in [('all', np.ones(len(v), bool))] + [(c, cc == c) for c in sorted(set(cc))]:
        if m.sum() < 20: continue
        e = pred[m] - v[m]
        out[name] = dict(n=int(m.sum()), mae=round(float(np.abs(e).mean()), 2), rmse=round(float(np.sqrt((e ** 2).mean())), 2),
                         bias=round(float(np.median(e)), 2), r2=round(float(np.corrcoef(pred[m], v[m])[0, 1] ** 2), 3))
    return out

base = score(np.concatenate([d['fo'] for d in data]))
best = None; res = []
for L in tuple(int(x) for x in __import__("os").environ.get("LS", "25,50,100,200").split(",")):
    for lam in (0.5, 2, 5):
        for g in (0, 1):
            pred = []
            for d in data:
                p = np.empty(len(d['v']))
                W = np.exp(-d['D2'] / (2 * L * L))
                for f in range(5):
                    te = d['fold'] == f; tr = ~te
                    r = d['r'][tr]; b0 = np.median(r) * len(r) / (len(r) + 20) if g else 0.0
                    w = W[np.ix_(te, tr)]
                    p[te] = d['fo'][te] * np.exp(b0 + (w @ (r - b0)) / (w.sum(1) + lam))
                pred.append(p)
            s = score(np.concatenate(pred)); res.append(dict(L=L, lam=lam, g=g, **{'mae': s['all']['mae'], 'rmse': s['all']['rmse']}))
            print(L, lam, g, s['all'], flush=True)
            if best is None or s['all']['mae'] < best[1]['all']['mae']: best = (dict(L=L, lam=lam, g=g), s)
json.dump(dict(settings=best[0], after=best[1], before=base, grid=res), open(f'/home/claude/work/ea_cv_{k}' + __import__('os').environ.get('TAG', '') + '.json', 'w'), indent=1)
print('\nbefore', json.dumps(base)); print('best', best[0], json.dumps(best[1]))
