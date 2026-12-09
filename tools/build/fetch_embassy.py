"""US Department of State air quality monitors in China (US Embassy Beijing from 2008; consulates in Shanghai and
Guangzhou from 2011, Chengdu from 2012, Shenyang from 2013): hourly PM2.5 -> yearly means.

Source: the State Department's historical files, now at
https://s3-us-west-1.amazonaws.com/files.airnowtech.org/airnow/EmbassyHistorical/<City>/<year>/<City>_PM2.5_<year>_YTD.csv
(the files behind EPA's embassy map, gispub.epa.gov/airnowembassy; the old host dosairnowdata.org no longer resolves;
US government data, public domain). The State Department stopped publishing new data in March 2025. The hourly files changed layout over time: older ones have 'Value', newer ones
'Raw Conc.'; missing hours are -999 and only rows whose QC Name is 'Valid' are used. A year counts with >= 75 % of its
hours. Reachable from the build workspace; also runs as monitor-archives.yml job embassy.
    python3 fetch_embassy.py <out_dir>   ->  <out_dir>/embassy_pm25.csv  (city, lat, lon, year, pm25, hours)
"""
import csv, io, os, re, sys, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/cn'
SITES = {'Beijing': (39.9540, 116.4680), 'Shanghai': (31.2100, 121.4450), 'Guangzhou': (23.1210, 113.3220),
         'Chengdu': (30.6300, 104.0730), 'Shenyang': (41.7830, 123.4250)}
B = 'https://s3-us-west-1.amazonaws.com/files.airnowtech.org/airnow/EmbassyHistorical'
UA = {'User-Agent': 'airatlas.cc build (+https://airatlas.cc)'}


def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read().decode('utf-8', 'replace')
    except Exception as e: print('  fail', u, e, flush=True); return None


rows = []
for city, (la, lo) in SITES.items():
    for y in range(2008, 2027):
        files = [f'{city}_PM2.5_{y}_YTD.csv']
        vals = {}
        for f in files:
            u = f if f.startswith('http') else f'{B}/{city}/{y}/{os.path.basename(f)}'
            t = get(u)
            if not t or 'Year' not in t: continue
            lines = t.splitlines(); h = next((i for i, l in enumerate(lines) if l.startswith('Site') and 'Year' in l), None)
            if h is None: continue
            for r in csv.DictReader(io.StringIO('\n'.join(lines[h:]))):
                try:
                    if (r.get('Parameter') or '').strip() not in ('PM2.5', 'PM2.5 - Principal'): continue
                    if (r.get('QC Name') or 'Valid').strip() != 'Valid': continue
                    v = float(r.get('Raw Conc.') or r.get('Value') or -999)
                    if v < 0 or int(r['Year']) != y: continue
                    vals[(int(r['Month']), int(r['Day']), int(r['Hour']))] = v
                except (ValueError, KeyError, TypeError):
                    continue
        n = len(vals); full = 8784 if y % 4 == 0 else 8760
        print(city, y, len(files), 'files', n, 'hours', flush=True)
        if n >= 0.75 * full: rows.append((city, la, lo, y, round(sum(vals.values()) / n, 1), n))
os.makedirs(OUT, exist_ok=True)
with open(f'{OUT}/embassy_pm25.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['city', 'lat', 'lon', 'year', 'pm25', 'hours']); w.writerows(rows)
print(len(rows), 'city-years')
