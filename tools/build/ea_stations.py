"""East Asia monitors -> station files, and a first check of the satellite maps against them.

Input: dl/ea/openaq_ea_yearly.csv (tools/build/fetch_openaq_ea.py: yearly means per OpenAQ sensor, with % time coverage).
Station-years need >= 75 % time coverage (as AQS, NAPS and RAMA). Gases in ppb are converted at 20 °C (NO2 x 1.91).
Sensors at the same location and pollutant are averaged. Output, in the page's station format:
    dl/ea/st_<pm|no2>.json  {"s": [[lat, lon, source, type], ...], "v": {"<year>": [[i, value], ...]}}
Then compares each station-year with its 0.1° satellite cell (dl/ea/pm25_sat.npz, no2_sat.npz) by country.
    python3 tools/build/ea_stations.py"""
import json, numpy as np, pandas as pd

DL = '/home/claude/dl/ea'
MINCOV = 75
d = pd.read_csv(f'{DL}/openaq_ea_yearly.csv')
d = d[(d.year >= 1990) & d['mean'].notna() & (d.coverage >= MINCOV) & (d['mean'] >= 0)].copy()
d.loc[(d.k == 'no2') & (d.units == 'ppb'), 'mean'] *= 1.91
d.loc[(d.k == 'no2') & (d.units == 'ppm'), 'mean'] *= 1910
SRC = {'Ministry of the Environment Air Pollutant Wide Area Monitoring System': 'jp-moe', 'Korea Air Ministry of Environment': 'kr-me',
       'Taiwan': 'tw-moenv', 'Hong Kong': 'hk-epd', 'Tsag-Agaar.gov.mn': 'mn-namem', 'Agaar.mn': 'mn-agaar', 'AirNow': 'airnow'}
d['src'] = d.provider.map(SRC).fillna('other')
g = d.groupby(['k', 'cc', 'loc', 'year']).agg(lat=('lat', 'first'), lon=('lon', 'first'), src=('src', 'first'), v=('mean', 'mean')).reset_index()

SAT = {k: {'years': list(z['years']), 'a': z[n][:]} for k, n, z in (('pm', 'pm', np.load(f'{DL}/pm25_sat.npz')), ('no2', 'no2', np.load(f'{DL}/no2_sat.npz')))}
def cell(k, y, la, lo):
    z = SAT[k]; ys = z['years']
    if y not in ys: return None
    r, c = int((la - 18) / 0.1), int((lo - 73) / 0.1)
    if not (0 <= r < 360 and 0 <= c < 730): return None
    v = z['a'][ys.index(y), r, c]
    return None if not np.isfinite(v) or v <= 0 else float(v)

for k in ('pm', 'no2'):
    q = g[g.k == k]; locs = q.drop_duplicates('loc')[['loc', 'lat', 'lon', 'src']].reset_index(drop=True)
    idx = {l: i for i, l in enumerate(locs['loc'])}
    st = {'s': [[round(r.lat, 5), round(r.lon, 5), r.src, ''] for r in locs.itertuples()], 'v': {}}
    for r in q.itertuples(): st['v'].setdefault(str(r.year), []).append([idx[r.loc], round(r.v, 1)])
    json.dump(st, open(f'{DL}/st_{k}.json', 'w'), separators=(',', ':'))
    print(f'\n{k}: {len(locs)} stations, station-years by year', {y: len(v) for y, v in sorted(st['v'].items())})
    rows = []
    for r in q.itertuples():
        s = cell(k, r.year, r.lat, r.lon)
        if s is not None: rows.append((r.cc, r.year, r.v, s))
    t = pd.DataFrame(rows, columns=['cc', 'year', 'mon', 'sat'])
    print(f'{"":4s} {"n":>5s} {"monitors":>9s} {"satellite":>9s} {"sat/mon":>8s} {"R2":>5s} {"RMSE":>5s}')
    for cc, u in list(t.groupby('cc')) + [('all', t)]:
        if len(u) < 5: continue
        r2 = np.corrcoef(u.mon, u.sat)[0, 1] ** 2; rmse = np.sqrt(np.mean((u.sat - u.mon) ** 2))
        print(f'{cc:4s} {len(u):5d} {u.mon.median():9.1f} {u.sat.median():9.1f} {u.sat.median() / u.mon.median():8.2f} {r2:5.2f} {rmse:5.1f}')
