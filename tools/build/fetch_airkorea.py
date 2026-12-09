"""South Korea's validated (final) hourly data from AirKorea -> yearly means per station.

AirKorea publishes the National Institute of Environmental Research's final data as one zip per year (2001-), each
holding quarterly .xlsx files with rows: region, network (도시대기 urban, 도로변대기 roadside, 교외대기 suburban,
국가배경농도 national background, ...), station code, station name, hour (YYYYMMDDHH), SO2, CO, O3, NO2 (ppm), PM10,
PM25 (µg/m³), address. Invalid hours are -999. The download needs the page's session cookie.
    python3 tools/build/fetch_airkorea.py <year> [<year> ...] out_dir
Writes out_dir/airkorea_<year>.csv: code, name, net, addr, k, year, mean (µg/m³; NO2 x 1910 and SO2 x 2660 per ppm at
20 °C), hours, coverage (% of the year's hours). Each zip is deleted once read."""
import csv, io, os, sys, zipfile, re, http.cookiejar, urllib.request
from collections import defaultdict
from openpyxl import load_workbook

PAGE = 'https://www.airkorea.or.kr/web/last_amb_hour_data?pMENU_NO=123'
years = [int(a) for a in sys.argv[1:-1]]; out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [('User-Agent', 'airatlas.cc air quality atlas (+https://airatlas.cc)'), ('Referer', PAGE)]
html = op.open(PAGE, timeout=60).read().decode('utf-8', 'ignore')
seg = html[html.find('tblList download'):]
LINKS = {int(y): u for y, u in re.findall(r'(\d{4})년\*?\s*</[^>]+>.*?href="([^"]+)"', seg[:20000], re.S)}
COL = {'SO2': ('so2', 2660), 'NO2': ('no2', 1910), 'PM10': ('pm10', 1), 'PM25': ('pm', 1), 'O3': ('o3ppm', 1)}
O3F = 1995.0   # ppm -> µg/m³ at 20 °C (48 g/mol / 24.06 l/mol)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o3peak import mda8, Peak

for y in years:
    if y not in LINKS: print(y, 'no file'); continue
    zp = f'{out}/{y}.zip'
    if not os.path.exists(zp):
        with op.open('https://www.airkorea.or.kr' + LINKS[y], timeout=900) as r, open(zp, 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b)
    S = defaultdict(lambda: [0.0, 0]); meta = {}; D3 = {}
    z = zipfile.ZipFile(zp)
    for n in sorted(z.namelist()):
        if not n.lower().endswith(('.xlsx', '.csv')): continue
        if n.lower().endswith('.csv'):
            raw = z.read(n)
            for enc in ('utf-8-sig', 'cp949'):
                try: txt = raw.decode(enc); break
                except UnicodeDecodeError: pass
            rows = csv.reader(io.StringIO(txt))
        else:
            rows = load_workbook(io.BytesIO(z.read(n)), read_only=True).worksheets[0].iter_rows(values_only=True)
        hdr = None
        for r in rows:
            if hdr is None:
                hdr = [str(c).strip() if c is not None else '' for c in r]
                ix = {c: hdr.index(c) for c in COL if c in hdr}
                ic = next(i for i, c in enumerate(hdr) if '코드' in c); inm = next(i for i, c in enumerate(hdr) if '측정소명' in c)
                inet = next((i for i, c in enumerate(hdr) if c == '망'), None); iad = next((i for i, c in enumerate(hdr) if '주소' in c), None)
                it = next((i for i, c in enumerate(hdr) if any(t in c for t in ('측정일시', '일시', '시간', '일자', '측정일'))), None)
                if it is None:   # some years have no header name for it: the column whose values look like YYYYMMDDHH
                    it = None
                continue
            if not r or r[ic] is None: continue
            code = str(r[ic]).strip()
            if code not in meta: meta[code] = (str(r[inm]).strip(), str(r[inet]).strip() if inet is not None else '', str(r[iad]).strip() if iad is not None and r[iad] else '')
            for c, i in ix.items():
                v = r[i]
                try: v = float(v)
                except (TypeError, ValueError): continue
                if v < 0: continue
                k, f = COL[c]; a = S[(code, k)]; a[0] += v * f; a[1] += 1
                if c == 'O3' and it is None:
                    it = next((j for j, x in enumerate(r) if isinstance(x, (int, float, str)) and re.fullmatch(r'(19|20)\d{8}', str(x).split('.')[0] or '')), None)
                if c == 'O3' and it is not None:   # hourly ozone for the peak-season metric; hour 01-24 = the hour ending then
                    t = str(r[it]).strip()[:10]
                    if len(t) == 10 and t.isdigit(): D3.setdefault((code, t[:8]), [None] * 24)[min(max(int(t[8:]), 1), 24) - 1] = v * O3F
        print(y, n, len(meta), flush=True)
    PK = Peak()
    for (code, day), hh in D3.items(): PK.add(code, int(day[4:6]), mda8(hh))
    D3.clear()
    nh = (366 if y % 4 == 0 else 365) * 24
    with open(f'{out}/airkorea_{y}.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['code', 'name', 'net', 'addr', 'k', 'year', 'mean', 'hours', 'coverage'])
        for (code, k), (s, n) in sorted(S.items()):
            if k == 'o3ppm' or n == 0: continue
            nm, net, ad = meta[code]; w.writerow([code, nm, net, ad, k, y, round(s / n, 2), n, round(100 * n / nh, 1)])
        for code, (v, nd) in sorted(PK.result().items()):   # ozone peak-season MDA8 (µg/m³); 'hours' = valid days
            nm, net, ad = meta[code]; w.writerow([code, nm, net, ad, 'o3', y, v, nd, round(100 * nd / (nh / 24), 1)])
    os.remove(zp); print(y, 'done', len(meta), 'stations', flush=True)
