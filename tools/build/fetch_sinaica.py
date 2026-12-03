"""Mexico's national air quality archive (SINAICA, INECC) -> yearly means per station, to fill the years before OpenAQ.

Station list: data/mx/stations_sinaica.csv (from the rsinaica package by Diego Valle-Jones, MIT; SINAICA's station table).
For each station, pollutant (PM2.5, PM10, NO2, SO2) and two-year window from max(start, first_year) to last_year, asks
https://sinaica.inecc.gob.mx/pags/datGrafs.php for validated hourly data (tipoDatos=V), or unvalidated data where the
window has no validated data, and keeps yearly means with the share of the year's hours that have a value.
    python3 tools/build/fetch_sinaica.py out.csv [--years 1997 2016] [--shard i n]
Output columns: station_id, name, network, lat, lon, k, year, mean, hours, coverage, units, kind (V or C).
Gases are in ppm as SINAICA gives them (NO2 x 1910, SO2 x 2660 for µg/m³ at 20 °C, done when building station files).
Polite: one request at a time with a short pause."""
import csv, json, re, sys, time
from collections import defaultdict
import requests

URL = 'https://sinaica.inecc.gob.mx/pags/datGrafs.php'
H = {'user-agent': 'airatlas.cc air quality atlas (+https://airatlas.cc)'}
PAR = {'PM2.5': ('pm', 'µg/m³', 175), 'PM10': ('pm10', 'µg/m³', 600), 'NO2': ('no2', 'ppm', .21), 'SO2': ('so2', 'ppm', .2)}
out = sys.argv[1]
y0, y1 = (int(sys.argv[sys.argv.index('--years') + 1]), int(sys.argv[sys.argv.index('--years') + 2])) if '--years' in sys.argv else (1997, 2016)
si, sn = (int(sys.argv[sys.argv.index('--shard') + 1]), int(sys.argv[sys.argv.index('--shard') + 2])) if '--shard' in sys.argv else (0, 1)
S = [r for r in csv.DictReader(open('data/mx/stations_sinaica.csv')) if r['lat'] not in ('', 'NA')]
S = [r for i, r in enumerate(sorted(S, key=lambda r: int(r['station_id']))) if i % sn == si]

def ask(sid, p, start, kind):
    for i in range(5):
        try:
            r = requests.post(URL, data=dict(estacionId=sid, param=p, fechaIni=start, rango=6, tipoDatos=kind, datoBase=1), headers=H, timeout=90)
            m = re.search(r'var\s+dat\s*=\s*(\[[\s\S]*?\]);', r.text)
            return json.loads(m.group(1)) if m else []
        except Exception:
            time.sleep(5 * (i + 1))
    return None

w = csv.writer(open(out, 'w', newline='')); w.writerow(['station_id', 'name', 'network', 'lat', 'lon', 'k', 'year', 'mean', 'hours', 'coverage', 'units', 'kind'])
for n, s in enumerate(S):
    start = y0
    for c in ('date_started', 'year_started'):
        try: start = max(y0, int(str(s[c])[:4])); break
        except ValueError: pass
    for p, (k, unit, cap) in PAR.items():
        for ys in range(start - (start - y0) % 2, y1 + 1, 2):
            if ys > y1: break
            for kind in ('V', ''):
                d = ask(s['station_id'], p, f'{ys}-01-01', kind); time.sleep(0.3)
                if d: break
            if not d: continue
            acc = defaultdict(list)
            for x in d:
                try: v = float(x['valorAct'] if 'valorAct' in x else x.get('valor'))
                except (TypeError, ValueError): continue
                y = int(str(x['fecha'])[:4])
                if 0 <= v <= cap and y0 <= y <= y1 and ys <= y < ys + 2: acc[y].append(v)   # a window also returns the next window's first day
            for y, vs in sorted(acc.items()):
                hrs = 8784 if y % 4 == 0 else 8760
                w.writerow([s['station_id'], s['station_name'], s['network_name'], s['lat'], s['lon'], k, y, round(sum(vs) / len(vs), 5), len(vs), round(100 * len(vs) / hrs, 1), unit, kind or 'C'])
    print(f'{n + 1}/{len(S)} {s["station_name"]}', flush=True)
