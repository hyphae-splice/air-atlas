"""East Asia (4 Dec 2026): OpenAQ v3 reference monitors in Japan, South Korea, Taiwan, Hong Kong, Macau, Mongolia and China,
yearly means 2015-2025 for
PM2.5, PM10, NO2 and SO2. Ozone is left out: the map's ozone measure (peak-season mean of the daily 8-hour maximum) can't be
made from yearly means. Resumable by sensor. Writes dl/ea/openaq_ea_yearly.csv (same columns as dl/openaq_yearly.csv).
Usage: python fetch_openaq_ea.py [--count] [ISO ...]"""
import csv, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import requests
K = open('/home/claude/secrets/openaq_key.txt').read().strip(); H = {'X-API-Key': K}; B = 'https://api.openaq.org/v3'
PAR = {'pm25': 'pm', 'pm10': 'pm10', 'no2': 'no2', 'so2': 'so2'}; OUT = '/home/claude/dl/ea/openaq_ea_yearly.csv'
ISOS = [a for a in sys.argv[1:] if not a.startswith('--') and ',' not in a] or ['JP', 'KR', 'TW', 'HK', 'MO', 'MN', 'CN']
ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None   # e.g. --only pm,no2
lock = threading.Lock(); stamps = []
def throttle():  # at most 55 requests in any 60 s (the key allows 60)
    while True:
        with lock:
            now = time.time(); stamps[:] = [t for t in stamps if now - t < 60]
            if len(stamps) < 55: stamps.append(now); return
        time.sleep(0.5)
def get(path, **p):
    for t in range(6):
        throttle()
        try: r = requests.get(B + path, params=p, headers=H, timeout=120)
        except Exception: time.sleep(5); continue
        if r.status_code == 429 or r.status_code >= 500: time.sleep(15 * (t + 1)); continue
        return r.json()
    return {}
locs = []
for ISO in ISOS:
  page = 1; n0 = len(locs); nl = 0
  while True:
    res = get('/locations', iso=ISO, monitor='true', limit=1000, page=page).get('results', [])
    for l in res:
        la, lo = l['coordinates']['latitude'], l['coordinates']['longitude']
        if not (18 < la < 54 and 73 < lo < 146): continue
        nl += 1
        for s in l['sensors']:
            n = s['parameter']['name']
            if n in PAR and s['parameter']['units'] in ('µg/m³', 'ppm', 'ppb'):
                locs.append((ISO, l['id'], l['name'], la, lo, s['id'], PAR[n], s['parameter']['units'], (l.get('provider') or {}).get('name', '')))
    if len(res) < 1000: break
    page += 1
  prov = {}
  for a in locs[n0:]: prov[a[8]] = prov.get(a[8], 0) + 1
  print(ISO, nl, 'locations', len(locs) - n0, 'sensors', dict(sorted(prov.items(), key=lambda x: -x[1])[:4]), flush=True)
done = set()
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT)): done.add(int(r['sensor']))
todo = [a for a in locs if a[5] not in done and (ONLY is None or a[6] in ONLY)]; print('sensors', len(locs), 'to fetch', len(todo), f'(about {len(todo) / 55:.0f} min)', flush=True)
if '--count' in sys.argv: sys.exit()
new = not os.path.exists(OUT); f = open(OUT, 'a', newline=''); w = csv.writer(f)
if new: w.writerow(['cc', 'loc', 'name', 'lat', 'lon', 'sensor', 'k', 'units', 'provider', 'year', 'mean', 'coverage'])
def one(a):
    cc, lid, nm, la, lo, sid, k, u, prov = a
    d = get(f'/sensors/{sid}/years', datetime_from='2015-01-01', datetime_to='2025-12-31', limit=100)
    rows = []
    for r in d.get('results', []):
        fr, to = r['period']['datetimeFrom']['local'], r['period']['datetimeTo']['local']
        y = int(fr[:4]) if fr[5:7] == '01' else int(to[:4])
        rows.append([cc, lid, nm, la, lo, sid, k, u, prov, y, r['value'], (r.get('coverage') or {}).get('percentCoverage') or 0])
    return rows or [[cc, lid, nm, la, lo, sid, k, u, prov, 0, '', 0]]
with ThreadPoolExecutor(4) as ex:
    for i, rows in enumerate(ex.map(one, todo)):
        with lock:
            for r in rows: w.writerow(r)
        if i % 100 == 0: f.flush(); print(i, '/', len(todo), flush=True)
f.close(); print('done', flush=True)
