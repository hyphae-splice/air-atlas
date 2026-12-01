"""Fair test of the CAMS European reanalysis as the starting map (the "fair test" promised in METHODS):
the same station correction as production (build8.py settings), the same spatial block cross-validation
(2 x 2 degree blocks, 5 folds, every background station predicted without its block), run three times per
pollutant-year on different starting maps:

  current : the site's current starting map (fin_ext.npz)
  cams    : CAMS ensemble reanalysis annual metric on the same 0.1 degree grid
  blend   : geometric mean of the two

CAMS assimilates the EEA background stations, so scores at those stations flatter it even after block
cross-validation (CAMS has seen the held-out station). The independent test therefore scores only stations
CAMS does not assimilate: UK DEFRA sites from 2021 (the UK stopped reporting to the EEA after Brexit) and
OpenAQ reference monitors from networks outside the EEA set. All stations still train the correction.

Usage: python3 tools/build/cams_cv.py            (writes /home/claude/work/cams_cv.json and prints a table)
CAMS files: dl/cams2/cams/cams_<var>_<year>.npz from the cams-data branch (tools/cams_annual.py).
"""
import glob, json, os, numpy as np
from scipy.ndimage import map_coordinates

S = '/home/claude/site5'; DL = '/home/claude/dl'; F = np.load(f'{DL}/fin_ext.npz')
VAR = {'pm': 'particulate_matter_2.5um', 'no2': 'nitrogen_dioxide', 'pm10': 'particulate_matter_10um', 'o3': 'ozone', 'so2': 'sulphur_dioxide'}
SET = {'pm': (80, 1, True, True), 'no2': (150, 1, True, True), 'pm10': (150, 1, False, True), 'o3': (150, 1, True, True), 'so2': (150, 3, False, False)}  # L km, lam, Europe-wide bias, rural/urban split


def cams(k, y):
    f = f'{DL}/cams2/cams/cams_{VAR[k]}_{y}.npz'
    if not os.path.exists(f): return None, None
    z = np.load(f)
    if k == 'o3':  # WHO peak season: highest 6-month running mean of the monthly mean daily maximum 8-hour values
        m = z['mda8'].astype(np.float32); a = np.max([m[i:i + 6].mean(0) for i in range(7)], 0)
    else:
        a = z['mean'].astype(np.float32)
    return regrid(a), str(z['kind'])


def regrid(a):
    """CAMS -> the page grid (0.1 deg cell centres 34.05..69.95 N, -24.95..44.95 E). CAMS files come on three grids:
    420 x 700 cell centres from 30.05 N / -24.95 E (2020 on), and 421 x 701 or 401 x 701 grid points from 30.0 N / -25.0 E
    (2013-2019); all rows south -> north."""
    lat0, lon0 = (30.05, -24.95) if a.shape == (420, 700) else (30.0, -25.0)
    R, C = np.meshgrid((34.05 + 0.1 * np.arange(360) - lat0) / 0.1, (-24.95 + 0.1 * np.arange(700) - lon0) / 0.1, indexing='ij')
    return map_coordinates(a, [R, C], order=1, mode='nearest')


def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0


def at(a, la, lo):
    r = (la - 34.05) / 0.1; c = (lo + 24.95) / 0.1; z = np.nan_to_num(a, nan=-1)
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)


def corr(W, r, tr, te, lam, g):
    if tr.sum() == 0: return None
    b0 = np.median(r[tr]) * tr.sum() / (tr.sum() + 20) if g else 0.0; w = W[np.ix_(te, tr)]
    return b0 + (w @ (r[tr] - b0)) / (w.sum(1) + lam)


def cv(v, fo, ar, la, lo, L, lam, g, split):
    X = xyz(la, lo); W = np.exp(-((X[:, None] - X[None]) ** 2).sum(-1) / (2 * L * L))
    fold = ((np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(np.int64) * 2654435761 % 2**32) % 5
    r = np.log(np.clip(v / fo, 1 / 3, 3)); rural = ar == 'rural'; p = np.full(len(v), np.nan)
    for f_ in range(5):
        tr = fold != f_; te = ~tr
        if tr.sum() < 3 or te.sum() == 0: continue
        R = corr(W, r, tr, te, lam, g)
        if split:
            Rr = corr(W, r, tr & rural, te, lam, g); Ru = corr(W, r, tr & ~rural, te, lam, g)
            R = np.where(np.isin(ar[te], ['urban', 'suburban']), R if Ru is None else Ru, R if Rr is None else Rr)
        p[te] = fo[te] * np.exp(R)
    return p


def score(o, p):
    ok = np.isfinite(p); o, p = o[ok], p[ok]; e = p - o
    return dict(n=int(ok.sum()), mae=round(float(np.abs(e).mean()), 2), bias=round(float((p.mean() / o.mean() - 1) * 100), 1),
                r2=round(float(np.corrcoef(o, p)[0, 1] ** 2), 3))


out = {}
for k in VAR:
    st = json.load(open(f'{S}/st/{k}.json')); L, lam, g, split = SET[k]; out[k] = {}
    for y in range(2013, 2026):
        ca, kind = cams(k, y)
        if ca is None or f'{k}_{y}' not in F.files: continue
        o = [(s[0], s[1], v, s[3].split()[0], s[2]) for i, v in st['v'].get(str(y), []) for s in [st['s'][i]]
             if s[3].endswith('background') and v and v > 0 and 34.05 <= s[0] <= 69.95 and -24.95 <= s[1] <= 44.95]
        if len(o) < 20: continue
        la, lo, v = (np.array([x[j] for x in o], float) for j in range(3)); ar = np.array([x[3] for x in o])
        ind = np.array([x[4] in ('defra', 'openaq') and (x[4] != 'defra' or y >= 2021) for x in o])
        cur = at(F[f'{k}_{y}'].astype(np.float32), la, lo); cm = at(ca, la, lo); ok = np.isfinite(cur) & np.isfinite(cm)
        la, lo, v, ar, cur, cm, ind = la[ok], lo[ok], v[ok], ar[ok], cur[ok], cm[ok], ind[ok]; bl = np.sqrt(cur * cm)
        row = {'kind': kind, 'n': int(ok.sum()), 'n_independent': int(ind.sum())}
        for name, fo in (('current', cur), ('cams', cm), ('blend', bl)):
            p = cv(v, fo, ar, la, lo, L, lam, g, split)
            row[name] = {'before': score(v, fo), 'after': score(v, p), 'p': p, 'o': v, 'ind': ind}
        out[k][y] = row
# pooled scores: all stations (flattering CAMS) and the independent stations only
res = {}
for k, rows in out.items():
    res[k] = {}
    for name in ('current', 'cams', 'blend'):
        for sub_, yrs in (('all_2013_25', range(2013, 2026)), ('independent_2021_25', range(2021, 2026))):
            o = np.concatenate([rows[y][name]['o'][rows[y][name]['ind']] if sub_.startswith('ind') else rows[y][name]['o'] for y in rows if y in yrs] or [np.array([])])
            p = np.concatenate([rows[y][name]['p'][rows[y][name]['ind']] if sub_.startswith('ind') else rows[y][name]['p'] for y in rows if y in yrs] or [np.array([])])
            res[k].setdefault(sub_, {})[name] = score(o, p) if len(o) > 10 else None
    for sub_ in ('all_2013_25', 'independent_2021_25'):
        print(k, sub_, '  '.join(f"{n}: MAE {r['mae']} bias {r['bias']:+}% R2 {r['r2']} (n {r['n']})" if r else f'{n}: -' for n, r in res[k][sub_].items()), flush=True)
json.dump(res, open('/home/claude/work/cams_cv.json', 'w'), indent=1)
