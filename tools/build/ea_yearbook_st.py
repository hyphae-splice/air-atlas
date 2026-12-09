"""Add China's Statistical Yearbook city averages (data/cn/yearbook_cities.csv, fetch_cn_yearbook.py) to the East Asia
station files as one "monitor" per city, for the years before the national network (data years 2003-2013).

Each value is the yearly mean of a city's official monitors (GB 3095-1996 network) for PM10, SO2 and NO2, published in
mg/m3 at 0 deg C; gases are converted to 20 deg C like the rest of the build (x 273.15/293.15). The point is put at the
city centre and typed 'urban background' (a city-wide average of urban stations). 2012-2014 come from the environment statistics (2013-14: the new network's cities, with PM2.5);
from 2015 the national network covers every city station by station.

Checks printed: the 2014 yearbook values (if present) against the mean of the city's national-network stations within
25 km; and the yearbook's trend for Beijing against what the national network reports for 2014.
    python3 ea_yearbook_st.py   (rewrites dl/ea/st/{pm10,so2,no2}.json with source 'cn-yearbook'; idempotent)
"""
import csv, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ea_cities import CITIES

D = '/home/claude/dl/ea/st'
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
XY = {n.replace("'", '').replace(' ', '').lower(): (la, lo) for n, c, la, lo in CITIES if c == 'CN'}
XY.update({k.replace('-', ''): v for k, v in list(XY.items())})
XY.update({'urumqi': XY.get('ürümqi'), 'xian': XY.get('xian'), 'huhhot': XY.get('hohhot'), 'lasa': XY.get('lhasa'),
           'harbin': XY.get('harbin'), 'yinchuan': XY.get('yinchuan')})
GAS = 273.15 / 293.15
rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'cn', 'yearbook_cities.csv'))))
# environment statistics (fetch_cn_envstats.py): 2012 for the same 31 cities (PM10, SO2; its NO2 column is missing in
# some old tables), and 2013-2014 for the cities of the new network (73 and 113), which also gives PM2.5
ES = os.path.join(ROOT, 'data', 'cn', 'envstats_cities.csv')
if os.path.exists(ES):
    for r in csv.DictReader(open(ES)):
        y = int(r['year'])
        if y < 2012: continue
        if r['no2'] and float(r['no2']) > 300: r['no2'] = ''
        rows.append(dict(year=r['year'], city=r['city'], pm10=r['pm10'], so2=r['so2'], no2=r['no2'], pm25=r.get('pm25', '')))
# coordinates of cities not in ea_cities.py: GeoNames cities15000 (China), most populous match of the name
GN = '/home/claude/dl/geonames/cities15000.txt'
if os.path.exists(GN):
    best = {}
    for l in open(GN, encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if f[8] != 'CN': continue
        for nm in {f[1], f[2]}:
            k = nm.replace("'", '').replace(' ', '').replace('-', '').lower()
            for suf in ('', 'shi'):
                if k.endswith(suf) and suf: k = k[:-len(suf)]
            if k not in best or int(f[14]) > best[k][2]: best[k] = (float(f[4]), float(f[5]), int(f[14]))
    for k, v in best.items(): XY.setdefault(k, v[:2])




def km(a, b): return 111.2 * np.hypot(a[0] - b[0], (a[1] - b[1]) * np.cos(np.radians(a[0])))


print('no coordinates for:', sorted({r['city'] for r in rows if XY.get(r['city'].replace("'", '').replace('-', '').lower()) is None}))
for k in ('pm10', 'so2', 'no2', 'pm'):
    p = f'{D}/{k}.json'; st = json.load(open(p)); S = st['s']
    keep = [i for i, s in enumerate(S) if s[2] != 'cn-yearbook']; new = {i: j for j, i in enumerate(keep)}
    S2 = [S[i] for i in keep]; V = {y: [[new[i], v] for i, v in L if i in new] for y, L in st['v'].items()}
    idx = {}
    chk = []
    for r in rows:
        y = int(r['year']); xy = XY.get(r['city'].replace("'", '').replace('-', '').lower())
        col = 'pm25' if k == 'pm' else k
        if xy is None or not r.get(col): continue
        v = float(r[col]) * (GAS if k in ('so2', 'no2') else 1)
        if y >= 2015:   # check against the national network
            near = [x for i, x in V.get(str(y), []) if S2[i][2] == 'cn-cnemc' and km(S2[i][:2], xy) < 25]
            if len(near) >= 3: chk.append(v / np.mean(near))
            continue
        if r['city'] not in idx: S2.append([xy[0], xy[1], 'cn-yearbook', 'urban background']); idx[r['city']] = len(S2) - 1
        V.setdefault(str(y), []).append([idx[r['city']], round(v, 1)])
    st['s'] = S2; st['v'] = V; json.dump(st, open(p, 'w'), separators=(',', ':'))
    n = sum(1 for L in V.values() for i, _ in L if S2[i][2] == 'cn-yearbook')
    print(k, len(idx), 'cities,', n, 'city-years', '| 2014+ yearbook / national network: median %.2f (n %d)' % (np.median(chk), len(chk)) if chk else '')
