"""OpenAQ v3 reference monitors for EU/EEA countries whose 2023-25 EEA station files are incomplete
(Austria, Spain, Italy 2023, the Nordics, Ireland, the Baltics, Croatia, Bulgaria, Hungary, Romania...).
Same output and filters as fetch_openaq.py (yearly means, appended to dl/openaq_yearly.csv, resumable by sensor),
but only sensors still reporting in 2023 or later, only PM2.5, PM10 and NO2, and only the years 2023-2025.
Usage: python fetch_openaq2.py [--count]"""
import requests, time, os, csv, sys, threading
from concurrent.futures import ThreadPoolExecutor
K = open('/home/claude/secrets/openaq_key.txt').read().strip(); H = {'X-API-Key': K}; B = 'https://api.openaq.org/v3'
C = {'AT': 89, 'ES': 67, 'IT': 91, 'NO': 53, 'SE': 54, 'FI': 55, 'IE': 78, 'LV': 52, 'HR': 103, 'BG': 110, 'HU': 75,
     'RO': 74, 'IS': 192, 'MT': 223, 'SI': 104, 'DK': 71, 'EE': 51, 'LT': 44}
PAR = {'pm25': 'pm', 'pm10': 'pm10', 'no2': 'no2'}; OUT = '/home/claude/dl/openaq_yearly.csv'
lock = threading.Lock(); stamps = []
def throttle():  # at most 55 requests in any 60 s (the free key allows 60)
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
for cc, cid in C.items():
    page = 1
    while True:
        res = get('/locations', countries_id=cid, monitor='true', limit=1000, page=page).get('results', [])
        for l in res:
            la, lo = l['coordinates']['latitude'], l['coordinates']['longitude']; last = (l.get('datetimeLast') or {}).get('utc') or ''
            if not (34 < la < 72 and -25 < lo < 45) or last[:4] < '2023': continue
            for s in l['sensors']:
                n = s['parameter']['name']
                if n in PAR and s['parameter']['units'] in ('µg/m³', 'ppm', 'ppb'):
                    locs.append((cc, l['id'], l['name'], la, lo, s['id'], PAR[n], s['parameter']['units'], (l.get('provider') or {}).get('name', '')))
        if len(res) < 1000: break
        page += 1
    print(cc, 'sensors so far', len(locs), flush=True)
done = set()
if os.path.exists(OUT):
    for r in csv.DictReader(open(OUT)): done.add(int(r['sensor']))
todo = [a for a in locs if a[5] not in done]; print('to fetch', len(todo), f'(about {len(todo) / 55:.0f} min)', flush=True)
if '--count' in sys.argv: sys.exit()
f = open(OUT, 'a', newline=''); w = csv.writer(f)
def one(a):
    cc, lid, nm, la, lo, sid, k, u, prov = a
    d = get(f'/sensors/{sid}/years', datetime_from='2023-01-01', datetime_to='2025-12-31', limit=100)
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
