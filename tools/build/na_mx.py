"""Add Mexican monitors (OpenAQ: INECC SINAICA network and AirNow, from fetch_openaq_mx.py) to the North America
station files, so Mexico's maps are station-corrected like the US and Canada from 2016.

Keeps station-years with >= 60% time coverage (OpenAQ's SINAICA feed has gaps; 75% would leave almost nothing before 2025),
2016-2025, positive values below 500 ug/m3. Gases reported in ppm/ppb are converted at 20 C as for the US
(NO2 1 ppb = 1.91 ug/m3, SO2 1 ppb = 2.66 ug/m3). A monitor within 300 m of an existing station for the same pollutant
(US EPA AQS also holds some Mexican border sites) fills only years that station lacks; others are added as new stations,
source 'sinaica' or 'airnow', type unknown -> treated as urban background. Starts from dl/na/st_pre_mx each time.

python3 na_mx.py"""
import json, os, shutil
import numpy as np, pandas as pd
D = '/home/claude/dl/na'; ST = f'{D}/st'; PRE = f'{D}/st_pre_mx'
if not os.path.isdir(PRE): shutil.copytree(ST, PRE)
d = pd.read_csv(f'{D}/openaq_mx_yearly.csv')
d = d[(d.year >= 2016) & (d.year <= 2025) & (pd.to_numeric(d['mean'], errors='coerce') > 0) & (d.coverage >= 60)].copy()
d['mean'] = d['mean'].astype(float)
conv = {('no2', 'ppb'): 1.91, ('so2', 'ppb'): 2.66, ('no2', 'ppm'): 1910, ('so2', 'ppm'): 2660}
d['v'] = [m * conv.get((k, u), 1.0) for m, k, u in zip(d['mean'], d.k, d.units)]
d['src'] = np.where(d.provider.str.contains('AirNow', case=False), 'airnow', 'sinaica')
d = d[d.v < 500].groupby(['k', 'loc', 'year']).agg(lat=('lat', 'first'), lon=('lon', 'first'), v=('v', 'mean'), src=('src', 'first')).reset_index()
def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float))
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
for k in ('pm', 'pm10', 'no2', 'so2'):
    shutil.copy(f'{PRE}/{k}.json', f'{ST}/{k}.json'); st = json.load(open(f'{ST}/{k}.json'))
    XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']]); newid = {}; fill = new = 0
    for y, g in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), []); have = {i for i, _ in cur}
        for loc, la, lo, v, src in zip(g['loc'], g.lat, g.lon, g.v, g.src):
            dist = np.sqrt(((XS - xyz([la], [lo])) ** 2).sum(-1)); j = int(dist.argmin())
            if dist[j] < 0.3:
                if j not in have: cur.append([j, round(float(v), 1)]); have.add(j); fill += 1
                continue
            if loc not in newid: st['s'].append([round(la, 3), round(lo, 3), src, 'urban background']); newid[loc] = len(st['s']) - 1
            if newid[loc] not in have: cur.append([newid[loc], round(float(v), 1)]); have.add(newid[loc]); new += 1
    json.dump(st, open(f'{ST}/{k}.json', 'w'), separators=(',', ':'))
    print(f'{k}: {new} station-years from {len(newid)} new Mexican stations, {fill} filling existing stations')
