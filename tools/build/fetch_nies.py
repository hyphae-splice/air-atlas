"""Japan's national air monitoring archive (NIES "環境展望台", tenbou.nies.go.jp/download/) -> yearly means per station.

Downloads, for each fiscal year (April-March) 1990-2024, the national annual-value files (type "td", all prefectures)
for SO2 (01), NO2 (03), SPM (10) and PM2.5 (12), and the station file (type "tm") for coordinates and station type.
    python3 tools/build/fetch_nies.py [first_year last_year]
Output: dl/ea/nies_yearly.csv  code, name, lat, lon, type (1 = general/background, 2 = roadside), k, fy, mean, days
  mean in µg/m³ (NO2 x 1910 and SO2 x 2660 per ppm at 20 °C; SPM mg/m³ x 1000), days = valid measurement days.
Files are kept in dl/ea/nies/ and not downloaded again. Data: National Institute for Environmental Studies, from the
prefectures' continuous monitoring (大気汚染常時監視), credit NIES."""
import csv, io, json, os, sys, time, zipfile
import requests

B = 'https://tenbou.nies.go.jp/download/api/'
H = {'user-agent': 'airatlas.cc air quality atlas (+https://airatlas.cc)'}
DL = os.environ.get('NIES_DL', '/home/claude/dl/ea/nies')
OUT = os.environ.get('NIES_OUT', '/home/claude/dl/ea/nies_yearly.csv')
MAT = {'01': ('so2', 2660), '03': ('no2', 1910), '10': ('spm', 1000), '12': ('pm', 1)}
y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1990, 2024)
os.makedirs(DL, exist_ok=True)

def post(u, d):
    for i in range(8):
        try:
            r = requests.post(B + u, data=d, headers=H, timeout=180)
            if r.status_code == 200: return r
        except Exception: pass
        time.sleep(4 * (i + 1))
    raise RuntimeError(f'{u} {d} failed')

def get(t, name):
    p = f'{DL}/{name}'
    if not os.path.exists(p) or os.path.getsize(p) < 100:
        open(p, 'wb').write(post('archivedownload.php', {'type': t, 'file': name}).content); time.sleep(0.5)
    z = zipfile.ZipFile(p); return list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode('shift_jis', errors='replace'))))

def num(s):
    try: return float(s)
    except ValueError: return None

rows = []
for fy in range(y0, y1 + 1):
    have = {f['name'] for f in post('searchfile.php', {'type': 'td', 'prefs': json.dumps(['00']), 'years': json.dumps([str(fy)]), 'materials': json.dumps(list(MAT))}).json()['files']}
    st = {}
    for r in get('tm', f'TM{fy}0000.zip')[1:]:
        try:
            lat = float(r[9]) + float(r[10]) / 60 + float(r[11]) / 3600; lon = float(r[12]) + float(r[13]) / 60 + float(r[14]) / 3600
            st[r[1]] = (round(lat, 5), round(lon, 5), r[8].strip() or r[5])
        except (ValueError, IndexError): pass
    n = 0
    for m, (k, f) in MAT.items():
        name = f'TD{fy}{m}00.zip'
        if name not in have: continue
        t = get('td', name); h = t[0]
        ci = {c: h.index(c) for c in h}
        mcol = next(c for c in h if c.startswith('年平均値'))
        for r in t[1:]:
            if len(r) < len(h) // 2: continue
            code = r[ci['測定局コード']]; v = num(r[ci[mcol]]); days = num(r[ci['有効測定日数(日)']])
            if v is None or code not in st: continue
            la, lo, nm = st[code]
            rows.append([code, nm, la, lo, r[ci['測定局区分コード']], k, fy, round(v * f, 2), int(days or 0)]); n += 1
    print(fy, len(st), 'stations,', n, 'station-pollutant rows', flush=True)

with open(OUT, 'w', newline='') as fo:
    w = csv.writer(fo); w.writerow(['code', 'name', 'lat', 'lon', 'type', 'k', 'fy', 'mean', 'days']); w.writerows(rows)
print('rows', len(rows))
