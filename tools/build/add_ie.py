"""Merge Irish EPA yearly means (dl/ie_yearly.csv from fetch_ie.py and dl/ie_safer_yearly.csv from ie_safer_yearly.py, >= 75 % coverage) into the official station
files (dl/st_pre_openaq), filling only missing station-years. A monitor within 300 m of a known station continues
that station (keeps its EEA type); others are added as 'EPA Ireland' stations, typed suburban background when no
background station lies within 50 km that year (Irish EPA small-town monitors measure residential solid-fuel smoke),
otherwise kept for display only as 'type not reported'. Ozone is skipped (the page uses the WHO peak-season metric,
which needs hourly data). Run after add_e1a_fill.py and before add_openaq2.py."""
import json, os, numpy as np, pandas as pd
D = '/home/claude/dl/st_pre_openaq'
# airquality.ie (fetch_ie.py, 2022-) and the EPA SAFER PM2.5 archive (ie_safer_yearly.py, 2003-2019)
d = pd.concat([pd.read_csv(f) for f in ('/home/claude/dl/ie_yearly.csv', '/home/claude/dl/ie_safer_yearly.csv') if os.path.exists(f)], ignore_index=True)
d = d[(d.coverage >= 75) & (d.k != 'o3') & (d['mean'] > 0)]
def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float)); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
for k in ('pm', 'pm10', 'no2', 'so2'):
    st = json.load(open(f'{D}/{k}.json')); S0 = len(st['s']); XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']])
    newid = {}; nm = nn = 0
    for y, g in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), []); have = {i for i, _ in cur}
        bg = [i for i, _ in cur if i < S0 and st['s'][i][3].endswith('background')]; Xb = XS[bg] if bg else None
        for code, la, lo, v in zip(g.code, g.lat, g.lon, g['mean']):
            x = xyz([la], [lo]); dist = np.sqrt(((XS - x) ** 2).sum(-1)); j = int(dist.argmin())
            if dist[j] < 0.3:
                if j not in have: cur.append([j, round(float(v), 1)]); have.add(j); nm += 1
                continue
            if code not in newid:
                far = Xb is None or np.sqrt(((Xb - x) ** 2).sum(-1)).min() >= 50
                st['s'].append([round(la, 4), round(lo, 4), 'epa-ie', 'suburban background' if far else 'type not reported']); newid[code] = len(st['s']) - 1
                XS = np.vstack([XS, x])
            i = newid[code]
            if i not in have: cur.append([i, round(float(v), 1)]); have.add(i); nn += 1
    json.dump(st, open(f'{D}/{k}.json', 'w'), separators=(',', ':'))
    print(f'{k}: {nm} station-years continue known stations, {nn} from {len(newid)} new EPA Ireland stations')
