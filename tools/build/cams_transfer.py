"""CAMS fair test, part 3: can the spatial adjustment CAMS implies be carried back to years before CAMS?

R = exp(mean over 2013-2017 (PM2.5: 2023-2025) of log(blend / current)), smoothed (Gaussian, sigma 2 cells), where blend = sqrt(current x CAMS).
For the years before (NO2, PM10: 1995-2012; PM2.5: 2000-2022) the starting map current x R is run through the production station correction with the same block
cross-validation as cams_cv.py. CAMS did not exist (and assimilated nothing) for those years, so every station is
an independent check. If current x R does as well or better there, the blend can be used from 2013 with the same
adjustment applied to every earlier year: no step in the series and one method throughout.
Writes /home/claude/work/cams_transfer.json.
"""
import json, numpy as np
from scipy.ndimage import gaussian_filter
exec(open('/home/claude/europe-air-map/tools/build/cams_cv.py').read().split("out = {}")[0])
res = {}
import sys
for k in (sys.argv[1:] or ['no2', 'pm10', 'pm']):
    logs = []
    for y in (range(2023, 2026) if k == 'pm' else range(2016, 2021) if k == 'so2' else range(2013, 2018)):   # CAMS from 2023 (PM2.5), 2016 (SO2)
        ca, _ = cams(k, y); a = F[f'{k}_{y}'].astype(np.float32)
        logs.append(np.where(np.isfinite(a) & np.isfinite(ca) & (a > 0) & (ca > 0), 0.5 * np.log(ca / a), np.nan))
    m = np.nanmean(logs, 0); w = np.isfinite(m); R = np.exp(gaussian_filter(np.nan_to_num(m), 2) / np.maximum(gaussian_filter(w.astype(float), 2), 1e-6))
    st = json.load(open(f'{S}/st/{k}.json')); L, lam, g, split = SET[k]; res[k] = {}
    for per, yrs in ((('2000-2011', range(2000, 2012)), ('2012-2022', range(2012, 2023))) if k == 'pm' else (('1995-2004', range(1995, 2005)), ('2005-2012', range(2005, 2013)))):
        acc = {'current': ([], []), 'current x R': ([], [])}
        for y in yrs:
            if f'{k}_{y}' not in F.files: continue
            o = [(s[0], s[1], v, s[3].split()[0]) for i, v in st['v'].get(str(y), []) for s in [st['s'][i]]
                 if s[3].endswith('background') and v and v > 0 and 34.05 <= s[0] <= 69.95 and -24.95 <= s[1] <= 44.95]
            if len(o) < 20: continue
            la, lo, v = (np.array([x[j] for x in o], float) for j in range(3)); ar = np.array([x[3] for x in o])
            a = F[f'{k}_{y}'].astype(np.float32); cur = at(a, la, lo); adj = at(a * R, la, lo); ok = np.isfinite(cur) & np.isfinite(adj)
            for name, fo in (('current', cur[ok]), ('current x R', adj[ok])):
                p = cv(v[ok], fo, ar[ok], la[ok], lo[ok], L, lam, g, split); acc[name][0].extend(v[ok]); acc[name][1].extend(p)
        res[k][per] = {n: score(np.array(o_), np.array(p_)) for n, (o_, p_) in acc.items()}
        print(k, per, '  '.join(f"{n}: MAE {r['mae']} bias {r['bias']:+}% R2 {r['r2']} (n {r['n']})" for n, r in res[k][per].items()), flush=True)
json.dump(res, open(f"/home/claude/work/cams_transfer_{'_'.join(sys.argv[1:]) or 'main'}.json", 'w'), indent=1)
