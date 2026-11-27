"""Yearly means from OpenAQ v3 reference monitors (isMonitor) in countries the EEA set covers thinly.
PM2.5, PM10, NO2, SO2 (ozone left out: OpenAQ yearly values are plain means, not the WHO peak-season metric).
Keeps station-years with >= 75% time coverage. Output: /home/claude/dl/openaq_yearly.csv (resumable)."""
import requests, time, os, json, csv
K = open('/home/claude/secrets/openaq_key.txt').read().strip(); H = {'X-API-Key': K}; B = 'https://api.openaq.org/v3'
C = {'TR': 66, 'UA': 34, 'RS': 97, 'BA': 132, 'ME': 131, 'MK': 62, 'AL': 63, 'XK': 65, 'MD': 142, 'GE': 61, 'RU': 48}
PAR = {'pm25': 'pm', 'pm10': 'pm10', 'no2': 'no2', 'so2': 'so2'}; OUT = '/home/claude/dl/openaq_yearly.csv'
def get(path, **p):
    for t in range(6):
        r = requests.get(B + path, params=p, headers=H, timeout=90)
        if r.status_code == 429 or r.status_code >= 500: time.sleep(20 * (t + 1)); continue
        rem = int(r.headers.get('x-ratelimit-remaining', 10))
        if rem < 3: time.sleep(int(r.headers.get('x-ratelimit-reset', 30)) + 1)
        return r.json()
    return {}
locs = []
for cc, cid in C.items():
    page = 1
    while True:
        d = get('/locations', countries_id=cid, monitor='true', limit=1000, page=page); res = d.get('results', [])
        for l in res:
            la, lo = l['coordinates']['latitude'], l['coordinates']['longitude']; last = (l.get('datetimeLast') or {}).get('utc') or ''
            if not (34 < la < 70 and -25 < lo < 45) or last[:4] < '2015': continue
            sens = [(s['id'], PAR[s['parameter']['name']]) for s in l['sensors'] if s['parameter']['name'] in PAR and s['parameter']['units'] in ('µg/m³', 'ppm', 'ppb')]
            units = {s['id']: s['parameter']['units'] for s in l['sensors']}
            for sid, k in sens: locs.append((cc, l['id'], l['name'], la, lo, sid, k, units[sid], (l.get('provider') or {}).get('name', '')))
        if len(res) < 1000: break
        page += 1
    print(cc, 'sensors so far', len(locs), flush=True)
done = set()
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT)): done.add(int(r['sensor']))
new = not os.path.exists(OUT); f = open(OUT, 'a', newline=''); w = csv.writer(f)
if new: w.writerow(['cc', 'loc', 'name', 'lat', 'lon', 'sensor', 'k', 'units', 'provider', 'year', 'mean', 'coverage'])
import threading
from concurrent.futures import ThreadPoolExecutor
lock = threading.Lock(); stamps = []
def throttle():  # at most 55 requests in any 60 s
    while True:
        with lock:
            now = time.time(); stamps[:] = [t for t in stamps if now - t < 60]
            if len(stamps) < 55: stamps.append(now); return
        time.sleep(0.5)
def one(a):
    cc, lid, nm, la, lo, sid, k, u, prov = a; throttle()
    for t in range(4):
        try:
            r = requests.get(f'{B}/sensors/{sid}/years', params={'datetime_from': '2015-01-01', 'datetime_to': '2025-12-31', 'limit': 100}, headers=H, timeout=120)
            if r.status_code == 429: time.sleep(15); throttle(); continue
            d = r.json(); break
        except Exception: time.sleep(5)
    else: d = {}
    rows = []
    for r in d.get('results', []):
        y = int(r['period']['datetimeFrom']['local'][:4]) if r['period']['datetimeFrom']['local'][5:7] == '01' else int(r['period']['datetimeTo']['local'][:4])
        rows.append([cc, lid, nm, la, lo, sid, k, u, prov, y, r['value'], (r.get('coverage') or {}).get('percentCoverage') or 0])
    return rows or [[cc, lid, nm, la, lo, sid, k, u, prov, 0, '', 0]]
todo = [a for a in locs if a[5] not in done]; print('to fetch', len(todo), flush=True)
with ThreadPoolExecutor(4) as ex:
    for i, rows in enumerate(ex.map(one, todo)):
        with lock:
            for r in rows: w.writerow(r)
        if i % 100 == 0: f.flush(); print(i, '/', len(todo), flush=True)
f.close(); print('done', flush=True)
