"""CAMS fair test, part 2: held-out error at independent stations (UK DEFRA 2021+, OpenAQ networks CAMS does not
assimilate) by distance to the nearest station the correction could use (same folds as cams_cv.py). Far stations
show which starting map is right where the correction has little to work with: the question that decides
whether CAMS's much lower rural values are real. Writes /home/claude/work/cams_cv_dist.json.
"""
import json, numpy as np
src = open('/home/claude/europe-air-map/tools/build/cams_cv.py').read().split("out = {}")[0]
exec(src)
BINS = [(0, 15), (15, 40), (40, 1e9)]
res = {}
for k in ('pm', 'no2', 'pm10', 'so2'):
    st = json.load(open(f'{S}/st/{k}.json')); L, lam, g, split = SET[k]; acc = {n: {b: ([], []) for b in BINS} for n in ('current', 'cams', 'blend')}
    for y in range(2021, 2026):
        ca, kind = cams(k, y)
        if ca is None or f'{k}_{y}' not in F.files: continue
        o = [(s[0], s[1], v, s[3].split()[0], s[2]) for i, v in st['v'].get(str(y), []) for s in [st['s'][i]]
             if s[3].endswith('background') and v and v > 0 and 34.05 <= s[0] <= 69.95 and -24.95 <= s[1] <= 44.95]
        la, lo, v = (np.array([x[j] for x in o], float) for j in range(3)); ar = np.array([x[3] for x in o])
        ind = np.array([x[4] in ('defra', 'openaq') for x in o])
        cur = at(F[f'{k}_{y}'].astype(np.float32), la, lo); cm = at(ca, la, lo); ok = np.isfinite(cur) & np.isfinite(cm)
        la, lo, v, ar, cur, cm, ind = la[ok], lo[ok], v[ok], ar[ok], cur[ok], cm[ok], ind[ok]
        X = xyz(la, lo); fold = ((np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(np.int64) * 2654435761 % 2**32) % 5
        D = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1)); dn = np.array([D[i, fold != fold[i]].min() for i in range(len(v))])
        for name, fo in (('current', cur), ('cams', cm), ('blend', np.sqrt(cur * cm))):
            p = cv(v, fo, ar, la, lo, L, lam, g, split)
            for b in BINS:
                m = ind & (dn >= b[0]) & (dn < b[1]) & np.isfinite(p)
                acc[name][b][0].extend(v[m]); acc[name][b][1].extend(p[m])
    res[k] = {}
    for b in BINS:
        lab = f'{b[0]}-{b[1] if b[1] < 1e8 else "+"} km'
        res[k][lab] = {n: score(np.array(acc[n][b][0]), np.array(acc[n][b][1])) if len(acc[n][b][0]) > 10 else None for n in acc}
        print(k, lab, '  '.join(f"{n}: MAE {r['mae']} bias {r['bias']:+}% (n {r['n']})" if r else f'{n}: -' for n, r in res[k][lab].items()), flush=True)
json.dump(res, open('/home/claude/work/cams_cv_dist.json', 'w'), indent=1)
