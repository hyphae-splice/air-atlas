"""East Asia station files from three sources, in the page's station format (dl/ea/st/<pm|no2|pm10|so2>.json).

- Japan: NIES annual values per station (monitor-data branch, jp/nies_yearly.csv), fiscal years (April-March) 1990-2024,
  filed under the calendar year they start in (9 of their 12 months). Already µg/m³ at 20 °C. Valid if >= 250 measurement
  days (the Japanese rule for an annual value). Type 1 -> urban background, 2 (roadside) -> urban traffic. SPM is not
  PM10 (cut near 7 µm) and is not used for the maps.
- China: the national network's hourly data via quotsoft.net (cn/quotsoft_<year>.csv), 2014-2025, >= 75 % of hours.
  Gases were reported at 0 °C until 31 Aug 2018 and at 25 °C from 1 Sep 2018 (HJ 633/663 revision), so NO2 and SO2 are
  rescaled to 20 °C: x 273.15/293.15 before, x 298.15/293.15 after (2018: the day-weighted mix). PM is at actual
  conditions both times. National control sites avoid roadsides: typed urban background. Coordinates from
  data/cn/stations_cnemc*.csv.
- South Korea: AirKorea's validated hourly data (kr/airkorea_<year>.csv, 2001-), >= 75 % of hours, gases from ppm at 20 °C;
  network gives the type (roadside -> urban traffic, urban -> urban background, suburban -> suburban background, national
  background -> rural background); coordinates from data/kr/stations_airkorea.csv (tools/build/kr_stations.py).
- Taiwan: MOENV's yearly hourly archive (tw/moenv_<year>.csv, 1990-), >= 75 % of hours, gases from ppb at 20 °C;
  stations matched by name to data/tw/stations_moenv.csv, which gives coordinates and type.
- OpenAQ (dl/ea/openaq_ea_yearly.csv, ea_stations.py rules: >= 75 % coverage, ppb x 1.91): Korea, Taiwan, Hong Kong,
  Mongolia, and Japan for years the NIES file lacks. A sensor within 300 m of an archive station continues it (keeps its
  type). Hong Kong's roadside stations (Causeway Bay, Mong Kok) and Taiwan's traffic stations (Sanchong, Zhongli, Yonghe,
  Fuxing, Datong, Fengshan) are typed urban traffic; Korea's roadside network can't be told apart in OpenAQ's data.
    python3 tools/build/ea_stations2.py [path/to/monitor-data checkout]"""
import io, json, os, subprocess, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

REPO = '/home/claude/europe-air-map'; DL = '/home/claude/dl/ea'; OUT = f'{DL}/st'
os.makedirs(OUT, exist_ok=True)
def branch(path):
    return pd.read_csv(io.BytesIO(subprocess.run(['git', '-C', REPO, 'show', f'origin/monitor-data:{path}'], capture_output=True, check=True).stdout), dtype={'code': str})
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0

rows = []   # k, year, lat, lon, src, type, value, key
# Japan
j = branch('jp/nies_yearly.csv')
j = j[j.k.isin(['pm', 'no2', 'so2']) & (j.days >= 250) & (j['mean'] >= 0)]
for r in j.itertuples():
    rows.append((r.k, int(r.fy), r.lat, r.lon, 'jp-nies', 'urban traffic' if r.type == 2 else 'urban background', r.mean, f'jp{r.code}'))
nj = len(rows)
# China
S = pd.concat([pd.read_csv(f'{REPO}/data/cn/stations_cnemc.csv', dtype=str), pd.read_csv(f'{REPO}/data/cn/stations_cnemc_2.csv', dtype=str)])
S = S.drop_duplicates('station_code'); S = S.set_index('station_code')[['lat', 'lon']].astype(float)
GAS = {y: (273.15 / 293.15 if y < 2018 else 298.15 / 293.15 if y > 2018 else (243 * 273.15 + 122 * 298.15) / 365 / 293.15) for y in range(2014, 2026)}
nc_miss = set()
for y in range(2014, 2026):
    c = branch(f'cn/quotsoft_{y}.csv'); c = c[(((c.coverage >= 75) & c.k.isin(['pm', 'pm10', 'no2', 'so2'])) | ((c.coverage >= 50) & (c.k == 'o3'))) & (c['mean'] >= 0)]   # o3: peak-season MDA8, coverage = % of days
    for r in c.itertuples():
        if r.code not in S.index: nc_miss.add(r.code); continue
        la, lo = S.loc[r.code]
        v = r.mean * (GAS[y] if r.k in ('no2', 'so2', 'o3') else 1)
        rows.append((r.k, y, la, lo, 'cn-cnemc', 'urban background', v, f'cn{r.code}'))
ncn = len(rows) - nj
# South Korea (AirKorea validated hourly data -> kr/airkorea_<year>.csv; coordinates from data/kr/stations_airkorea.csv)
KRT = {'도로변대기': 'urban traffic', '도시대기': 'urban background', '교외대기': 'suburban background', '국가배경농도': 'rural background'}
kr_years = set()
if os.path.exists(f'{REPO}/data/kr/stations_airkorea.csv'):
    KS = pd.read_csv(f'{REPO}/data/kr/stations_airkorea.csv', dtype={'code': str}).dropna(subset=['lat']).set_index('code')
    kf = [l for l in subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', 'origin/monitor-data'], capture_output=True, text=True).stdout.split() if l.startswith('kr/airkorea_')]
    for f in kf:
        c = branch(f); c = c[(((c.coverage >= 75) & c.k.isin(['pm', 'pm10', 'no2', 'so2'])) | ((c.coverage >= 50) & (c.k == 'o3'))) & (c['mean'] >= 0)]   # o3: peak-season MDA8, coverage = % of days
        for r in c.itertuples():
            if r.code not in KS.index: continue
            q = KS.loc[r.code]
            rows.append((r.k, int(r.year), q.lat, q.lon, 'kr-airkorea', KRT.get(q.net, 'urban background'), r.mean, f'kr{r.code}'))
            kr_years.add(int(r.year))
nkr = len(rows) - nj - ncn
# Taiwan (MOENV yearly archive -> tw/moenv_<year>.csv; stations matched by name to data/tw/stations_moenv.csv)
tw_years = set()
if os.path.exists(f'{REPO}/data/tw/stations_moenv.csv'):
    TS = pd.read_csv(f'{REPO}/data/tw/stations_moenv.csv'); TS['site'] = TS.site.str.replace('台', '臺'); TS = TS.set_index('site')   # 台/臺: both spellings occur
    tf = [l for l in subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', 'origin/monitor-data'], capture_output=True, text=True).stdout.split() if l.startswith('tw/moenv_')]
    for f in tf:
        c = branch(f); c = c[(((c.coverage >= 75) & c.k.isin(['pm', 'pm10', 'no2', 'so2'])) | ((c.coverage >= 50) & (c.k == 'o3'))) & (c['mean'] >= 0)]   # o3: peak-season MDA8, coverage = % of days
        for r in c.itertuples():
            site = str(r.site).replace('台', '臺')
            if site not in TS.index: continue
            q = TS.loc[site]
            rows.append((r.k, int(r.year), q.lat, q.lon, 'tw-moenv', q.type, r.mean, f'tw{site}'))
            tw_years.add(int(r.year))
ntw = len(rows) - nj - ncn - nkr
# OpenAQ
o = pd.read_csv(f'{DL}/openaq_ea_yearly.csv')
o = o[(o.year >= 1990) & o['mean'].notna() & (o.coverage >= 75) & (o['mean'] >= 0)].copy()
o.loc[(o.k == 'no2') & (o.units == 'ppb'), 'mean'] *= 1.91
o.loc[(o.k == 'no2') & (o.units == 'ppm'), 'mean'] *= 1910
SRC = {'Ministry of the Environment Air Pollutant Wide Area Monitoring System': 'jp-moe', 'Korea Air Ministry of Environment': 'kr-me',
       'Taiwan': 'tw-moenv', 'Hong Kong': 'hk-epd', 'Tsag-Agaar.gov.mn': 'mn-namem', 'Agaar.mn': 'mn-agaar', 'AirNow': 'airnow'}
o['src'] = o.provider.map(SRC).fillna('openaq')
o = o.groupby(['k', 'cc', 'loc', 'year']).agg(lat=('lat', 'first'), lon=('lon', 'first'), src=('src', 'first'), name=('name', 'first'), v=('mean', 'mean')).reset_index()
TRAFFIC = ('Causeway Bay', 'Mong Kok', '三重', '中壢', '永和', '復興', '大同', '鳳山', 'Sanchong', 'Zhongli', 'Yonghe', 'Fuxing', 'Datong', 'Fengshan')
jy = {int(y) for y in j.fy.unique()}
for r in o.itertuples():
    if r.cc == 'JP' and r.year in jy: continue          # NIES has these years (with station types)
    if r.cc == 'KR' and r.year in kr_years: continue    # AirKorea has these years (validated, with station types)
    if r.cc == 'TW' and r.year in tw_years: continue    # MOENV's archive has these years (with station types)
    t = 'urban traffic' if any(n in str(r.name) for n in TRAFFIC) else 'urban background'
    rows.append((r.k, int(r.year), r.lat, r.lon, r.src, t, r.v, f'oa{r.loc}'))
noa = len(rows) - nj - ncn - nkr - ntw
d = pd.DataFrame(rows, columns=['k', 'year', 'lat', 'lon', 'src', 'type', 'v', 'key'])
d = d[(d.lat.between(18, 54)) & (d.lon.between(73, 146))]

for k in ('pm', 'no2', 'pm10', 'so2', 'o3'):
    q = d[d.k == k]
    st = q.drop_duplicates('key')[['key', 'lat', 'lon', 'src', 'type']].reset_index(drop=True)
    # OpenAQ sensors within 300 m of an archive station continue it
    arch = st[~st.key.str.startswith('oa')]; same = {}
    if len(arch):
        T = cKDTree(xyz(arch.lat.values, arch.lon.values))
        for r in st[st.key.str.startswith('oa')].itertuples():
            dd, i = T.query(xyz(np.array([r.lat]), np.array([r.lon]))[0])
            if dd < 0.3: same[r.key] = arch.key.iloc[i]
    st = st[~st.key.isin(same)].reset_index(drop=True); idx = {kk: i for i, kk in enumerate(st.key)}
    out = {'s': [[round(r.lat, 5), round(r.lon, 5), r.src, r.type] for r in st.itertuples()], 'v': {}}
    seen = set()
    for r in q.sort_values('key').itertuples():
        i = idx[same.get(r.key, r.key)]
        if (i, r.year) in seen: continue
        seen.add((i, r.year)); out['v'].setdefault(str(r.year), []).append([i, round(float(r.v), 1)])
    json.dump(out, open(f'{OUT}/{k}.json', 'w'), separators=(',', ':'))
    by = {y: len(v) for y, v in sorted(out['v'].items(), key=lambda t: int(t[0]))}
    print(f'{k}: {len(st)} stations ({len(same)} OpenAQ sensors joined to archive stations); station-years:', by)
print(f'rows: Japan {nj}, China {ncn} ({len(nc_miss)} station codes without coordinates), Korea {nkr}, Taiwan {ntw}, OpenAQ {noa}')
