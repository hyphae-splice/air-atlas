"""US EPA AQS annual means -> station files in the same format as the Europe site (st/<pol>.json).
Valid years only (Completeness Indicator Y). Gases converted to ug/m3 at 20 C, as the EU does
(NO2 1 ppb = 1.91 ug/m3, SO2 1 ppb = 2.66 ug/m3). Near-road network monitors and microscale monitors
are labelled 'urban traffic' (excluded from the background correction, like EEA traffic stations);
the rest take AQS Location Setting: urban / suburban / rural background.
Region: lat 15..60, lon -130..-60. Writes /home/claude/dl/na/st/<pol>.json"""
import json, os, pandas as pd

D = '/home/claude/dl/aqs'; OUT = '/home/claude/dl/na/st'; os.makedirs(OUT, exist_ok=True)
P = {'pm': ([88101, 88502], 1.0), 'pm10': ([81102], 1.0), 'no2': ([42602], 1.91), 'so2': ([42401], 2.66)}
sites = pd.read_csv(f'{D}/sites.zip', dtype=str, usecols=['State Code', 'County Code', 'Site Number', 'Location Setting'])
sites['key'] = sites['State Code'].str.zfill(2) + '-' + sites['County Code'].str.zfill(3) + '-' + sites['Site Number'].str.zfill(4)
setting = dict(zip(sites.key, sites['Location Setting'].fillna('')))
mon = pd.read_csv(f'{D}/monitors.zip', dtype=str, usecols=['State Code', 'County Code', 'Site Number', 'Parameter Code', 'Measurement Scale', 'Networks'])
mon['key'] = mon['State Code'].str.zfill(2) + '-' + mon['County Code'].str.zfill(3) + '-' + mon['Site Number'].str.zfill(4)
road = set(mon[mon['Networks'].fillna('').str.contains('NEAR ROAD', case=False) | mon['Measurement Scale'].fillna('').str.contains('MICRO', case=False)]['key'])
def typ(k):
    if k in road: return 'urban traffic'
    s = setting.get(k, '').upper()
    return 'rural background' if s == 'RURAL' else 'suburban background' if s == 'SUBURBAN' else 'urban background'

st = {k: {'s': [], 'idx': {}, 'v': {}} for k in P}
for y in range(1990, 2026):
    f = f'{D}/annual_{y}.zip'
    if not os.path.exists(f): print('missing', y); continue
    a = pd.read_csv(f, low_memory=False, dtype={'State Code': str, 'County Code': str, 'Site Num': str})
    a = a[(a['Completeness Indicator'] == 'Y') & a.Latitude.between(15, 60) & a.Longitude.between(-130, -60)]
    a['key'] = a['State Code'].str.zfill(2) + '-' + a['County Code'].str.zfill(3) + '-' + a['Site Num'].str.zfill(4)
    for k, (codes, fac) in P.items():
        b = a[a['Parameter Code'].isin(codes)]
        if k == 'pm': b = b[b['Sample Duration'].astype(str).str.contains('24|1 HOUR', regex=True)]
        g = b.groupby('key').agg(lat=('Latitude', 'first'), lon=('Longitude', 'first'), v=('Arithmetic Mean', 'mean'))
        S = st[k]; rows = []
        for key, r in g.iterrows():
            if key not in S['idx']:
                S['idx'][key] = len(S['s']); S['s'].append([round(r.lat, 4), round(r.lon, 4), 'aqs', typ(key)])
            v = float(r.v) * fac
            if 0 <= v < 1000: rows.append([S['idx'][key], round(v, 2)])
        S['v'][str(y)] = rows
    print(y, {k: len(st[k]['v'].get(str(y), [])) for k in P}, flush=True)
for k, S in st.items():
    json.dump({'s': S['s'], 'v': S['v']}, open(f'{OUT}/{k}.json', 'w'), separators=(',', ':'))
    print(k, 'stations', len(S['s']), 'traffic', sum(1 for x in S['s'] if x[3] == 'urban traffic'))
