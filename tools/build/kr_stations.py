"""Coordinates for South Korea's AirKorea stations (the yearly files give codes, names and addresses, not coordinates).

1. Each station's address is geocoded with OpenStreetMap Nominatim (South Korea only, 1 request a second, cached in
   dl/kr/geocode.json); if the full address fails, it retries without the street number, then with the district only.
2. If an OpenAQ Korean station (dl/ea/openaq_ea_yearly.csv, Korean names) has the same name within 15 km, its exact
   coordinates are used instead.
Network (망) from the latest year that names it: 도시대기 urban, 도로변대기 roadside, 교외대기 suburban, 국가배경농도
national background. Writes data/kr/stations_airkorea.csv: code, name, net, addr, lat, lon, how.
    python3 tools/build/kr_stations.py"""
import io, json, math, os, re, subprocess, time
import pandas as pd, requests

REPO = '/home/claude/europe-air-map'; GEO = '/home/claude/dl/kr/geocode.json'; OUT = f'{REPO}/data/kr/stations_airkorea.csv'
os.makedirs(os.path.dirname(OUT), exist_ok=True); os.makedirs(os.path.dirname(GEO), exist_ok=True)
geo = json.load(open(GEO)) if os.path.exists(GEO) else {}
H = {'User-Agent': 'airatlas.cc air quality atlas (+https://airatlas.cc)'}

def nominatim(q):
    if q in geo: return geo[q]
    time.sleep(1.1)
    try:
        r = requests.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format': 'json', 'limit': 1, 'countrycodes': 'kr'}, headers=H, timeout=30).json()
        geo[q] = [float(r[0]['lat']), float(r[0]['lon'])] if r else None
    except Exception:
        return None                      # network trouble: not cached, retried next run
    json.dump(geo, open(GEO, 'w'), ensure_ascii=False, indent=0); return geo[q]

def km(a, b, c, d): return 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(c - a) / 2) ** 2 + math.cos(math.radians(a)) * math.cos(math.radians(c)) * math.sin(math.radians(d - b) / 2) ** 2))

files = [l for l in subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', 'origin/monitor-data'], capture_output=True, text=True).stdout.split() if l.startswith('kr/airkorea_')]
d = pd.concat([pd.read_csv(io.BytesIO(subprocess.run(['git', '-C', REPO, 'show', 'origin/monitor-data:' + f], capture_output=True).stdout), dtype={'code': str}) for f in files])
d = d.sort_values('year')
net = d.dropna(subset=['net']).drop_duplicates('code', keep='last').set_index('code')['net']
st = d.drop_duplicates('code', keep='last')[['code', 'name', 'addr']].copy()
st['net'] = st.code.map(net).fillna('')
st['clean'] = st.name.str.replace(r'\(.*?\)', '', regex=True).str.strip()      # "원산리(폐쇄)" (closed) -> 원산리

oa = pd.read_csv('/home/claude/dl/ea/openaq_ea_yearly.csv'); oa = oa[oa.cc == 'KR'].drop_duplicates('loc')[['name', 'lat', 'lon']]
rows = []
for r in st.itertuples():
    a = str(r.addr); ll = None
    for q in (a, re.sub(r'\s+[\d-]+(번지)?$', '', a), ' '.join(a.split()[:3]), ' '.join(a.split()[:2])):
        ll = nominatim(q)
        if ll: break
    how = 'address' if ll else ''
    m = oa[oa.name == r.clean]
    if len(m) and ll:
        dd = [km(ll[0], ll[1], x.lat, x.lon) for x in m.itertuples()]; i = min(range(len(dd)), key=dd.__getitem__)
        if dd[i] < 15: ll = [m.lat.iloc[i], m.lon.iloc[i]]; how = 'openaq'
    elif len(m) == 1 and not ll:
        ll = [m.lat.iloc[0], m.lon.iloc[0]]; how = 'openaq (name only)'
    if ll and not (33 < ll[0] < 39 and 124 < ll[1] < 132): ll, how = None, ''
    rows.append(dict(code=r.code, name=r.name, net=r.net, addr=r.addr, lat=ll[0] if ll else None, lon=ll[1] if ll else None, how=how))
out = pd.DataFrame(rows); out.to_csv(OUT, index=False)
print(len(out), 'stations;', out.how.value_counts().to_dict(), '; without coordinates:', out.lat.isna().sum())
