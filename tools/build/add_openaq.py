"""Add OpenAQ reference-monitor yearly means to the station sets, only where the EEA/DEFRA sets have no background
station within 50 km that year. OpenAQ does not report station type, so these are labelled 'urban background (type not reported)'
and treated as urban in the rural/urban correction; values more than 3x the starting map are capped by the correction itself."""
import json, numpy as np, pandas as pd, shutil
S = '/home/claude/site5'; d = pd.read_csv('/home/claude/dl/openaq_yearly.csv')
d = d[(d.year >= 2015) & (d.year <= 2025) & (pd.to_numeric(d['mean'], errors='coerce') > 0) & (d.coverage >= 75)].copy(); d['mean'] = d['mean'].astype(float)
conv = {('no2', 'ppb'): 1.88, ('so2', 'ppb'): 2.62, ('no2', 'ppm'): 1880, ('so2', 'ppm'): 2620}
d['v'] = [m * conv.get((k, u), 1.0) for m, k, u in zip(d['mean'], d.k, d.units)]
d = d[d.v < 500].groupby(['k', 'loc', 'year']).agg(lat=('lat', 'first'), lon=('lon', 'first'), v=('v', 'mean'), cc=('cc', 'first')).reset_index()
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
rep = {}
for k in ('pm', 'pm10', 'no2', 'so2'):
    shutil.copy(f'/home/claude/dl/st_pre_openaq/{k}.json', f'{S}/st/{k}.json')  # idempotent: start from the pre-OpenAQ files
    st = json.load(open(f'{S}/st/{k}.json')); n = 0; byc = {}
    for y, g in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), [])
        bg = np.array([st['s'][i][:2] for i, _ in cur if st['s'][i][3].endswith('background')]) if cur else np.zeros((0, 2))
        allp = np.array([st['s'][i][:2] for i, _ in cur]) if cur else np.zeros((0, 2))
        Xb = xyz(bg[:, 0], bg[:, 1]) if len(bg) else None
        for la, lo, v, cc in zip(g.lat, g.lon, g.v, g.cc):
            if len(allp) and (np.abs(allp[:, 0] - la) + np.abs(allp[:, 1] - lo)).min() < 0.01: continue  # same monitor already present
            if Xb is not None and np.sqrt(((Xb - xyz(np.array([la]), np.array([lo])))**2).sum(-1)).min() < 50: continue
            st['s'].append([round(la, 3), round(lo, 3), 'openaq', 'urban background']); cur.append([len(st['s']) - 1, round(float(v), 1)]); n += 1; byc[cc] = byc.get(cc, 0) + 1
    json.dump(st, open(f'{S}/st/{k}.json', 'w'), separators=(',', ':')); rep[k] = (n, byc)
for k, (n, byc) in rep.items(): print(k, 'station-years added', n, dict(sorted(byc.items(), key=lambda x: -x[1])))
