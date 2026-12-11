"""Add OpenAQ reference-monitor yearly means (dl/openaq_yearly.csv, from fetch_openaq.py and fetch_openaq2.py) to the
station sets. Replaces add_openaq.py. Starts from the pre-OpenAQ files each time, so it can be re-run.

1. Same monitor as an EEA/DEFRA station (within 300 m, same pollutant): the OpenAQ value fills a year the station file
   lacks, under that station, so it keeps its official type (traffic / industrial / background, urban / rural).
   Rejected if it is more than 2.5x away from that station's own 2019-2023 median (unit or feed errors).
2. Otherwise: added as a new station labelled 'OpenAQ' (type not reported, treated as urban background) only where
   there is no EEA background station within 50 km that year, as before.
Keeps station-years with >= 75% time coverage, 2015-2025."""
import os
import json, shutil, numpy as np, pandas as pd
S = '/home/claude/site5'; d = pd.read_csv('/home/claude/dl/openaq_yearly.csv')
d = d[(d.year >= 2015) & (d.year <= 2025) & (pd.to_numeric(d['mean'], errors='coerce') > 0) & (d.coverage >= 75)].copy(); d['mean'] = d['mean'].astype(float)
conv = {('no2', 'ppb'): 1.88, ('so2', 'ppb'): 2.62, ('no2', 'ppm'): 1880, ('so2', 'ppm'): 2620}
d['v'] = [m * conv.get((k, u), 1.0) for m, k, u in zip(d['mean'], d.k, d.units)]
d = d[d.v < 500].groupby(['k', 'loc', 'year']).agg(lat=('lat', 'first'), lon=('lon', 'first'), v=('v', 'mean'), cc=('cc', 'first')).reset_index()
def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float)); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
rep = {}
for k in ('pm', 'pm10', 'no2', 'so2'):
    shutil.copy(f'/home/claude/dl/st_pre_openaq/{k}.json', f'{S}/st/{k}.json')
    st = json.load(open(f'{S}/st/{k}.json')); S0 = len(st['s'])
    XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']])
    hist = {}                                           # station -> 2019-2023 values, for the sanity check
    for y in range(2019, 2024):
        for i, v in st['v'].get(str(y), []): hist.setdefault(i, []).append(v)
    n_match = n_new = n_rej = 0; byc = {}; newid = {}
    for y, g in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), []); have = {i for i, _ in cur}
        bg = [i for i, _ in cur if i < S0 and st['s'][i][3].endswith('background')]
        Xb = XS[bg] if bg else None
        for loc, la, lo, v, cc in zip(g['loc'], g.lat, g.lon, g.v, g.cc):
            x = xyz([la], [lo]); dist = np.sqrt(((XS - x) ** 2).sum(-1)); j = int(dist.argmin())
            if dist[j] < 0.3:                                # same monitor as an existing station
                if j in have: continue
                h = hist.get(j); m = float(np.median(h)) if h else 0.0
                if m > 0 and not (1 / 2.5 < v / m < 2.5): n_rej += 1; continue
                cur.append([j, round(float(v), 1)]); have.add(j); n_match += 1; byc[cc] = byc.get(cc, 0) + 1; continue
            if Xb is not None and np.sqrt(((Xb - x) ** 2).sum(-1)).min() < 50: continue
            if loc not in newid:
                st['s'].append([round(la, 3), round(lo, 3), 'openaq', 'urban background']); newid[loc] = len(st['s']) - 1
            if newid[loc] in have: continue
            cur.append([newid[loc], round(float(v), 1)]); have.add(newid[loc]); n_new += 1; byc[cc] = byc.get(cc, 0) + 1
    json.dump(st, open(f'{S}/st/{k}.json', 'w'), separators=(',', ':')); rep[k] = (n_match, n_new, n_rej, byc)
for k, (a, b, r, byc) in rep.items():
    print(f'{k}: {a} station-years continue EEA stations, {b} from new OpenAQ stations, {r} rejected by the sanity check |',
          dict(sorted(byc.items(), key=lambda x: -x[1])))
# one value per station per year (the mean of a station's sampling points / EMEP series): part of this step since
# 11 Dec 2026, after the 8 Dec rebuild skipped st_dedupe.py and the maps were corrected with repeated station-years
import subprocess, sys as _sys
subprocess.run([_sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'st_dedupe.py'), S], check=True)
