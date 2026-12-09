"""China's national monitoring network, hourly, from quotsoft.net's daily files (copied each day from the China National
Environmental Monitoring Centre's real-time platform, since 13 May 2014) -> yearly means per station.
    python3 tools/build/fetch_quotsoft.py <year> out.csv
Reads https://quotsoft.net/air/data/china_sites_<YYYYMMDD>.csv for every day of the year (one file per day: rows are
hour x pollutant, columns are station codes), keeps the hourly PM2.5, PM10, NO2 and SO2 rows (µg/m³) and the ozone peak-season MDA8 (o3peak.py; rows k = o3, 'hours' =
valid days), and writes
code, k, year, mean, hours, coverage. Coordinates come from data/cn/stations_cnemc*.csv when the station files are built.
Polite: one file at a time; a missing day is skipped."""
import csv, datetime, io, sys, time
from collections import defaultdict
import requests
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o3peak import mda8, Peak

Y = int(sys.argv[1]); out = sys.argv[2]
H = {'user-agent': 'airatlas.cc air quality atlas (+https://airatlas.cc)'}
K = {'PM2.5': 'pm', 'PM10': 'pm10', 'NO2': 'no2', 'SO2': 'so2'}
CAP = {'pm': 1000, 'pm10': 2000, 'no2': 1000, 'so2': 3000}
s = defaultdict(float); n = defaultdict(int); PK = Peak()   # ozone: peak-season MDA8 (o3peak.py)
d = datetime.date(Y, 1, 1); end = min(datetime.date(Y, 12, 31), datetime.date.today() - datetime.timedelta(days=2))
days = 0
while d <= end:
    if d >= datetime.date(2014, 5, 13):
        txt = None
        for i in range(4):
            try:
                r = requests.get(f'https://quotsoft.net/air/data/china_sites_{d:%Y%m%d}.csv', headers=H, timeout=120)
                if r.status_code == 200: txt = r.content.decode('utf-8-sig', errors='replace')
                break
            except Exception: time.sleep(10 * (i + 1))
        if txt:
            rd = csv.reader(io.StringIO(txt)); hdr = next(rd); days += 1; o3 = defaultdict(lambda: [None] * 24)
            for row in rd:
                if len(row) > 3 and row[2] == 'O3':
                    try: hr = int(row[1])
                    except ValueError: continue
                    for code, v in zip(hdr[3:], row[3:]):
                        try: x = float(v)
                        except ValueError: continue
                        if 0 <= x <= 1000 and 0 <= hr < 24: o3[code][hr] = x
                    continue
                k = K.get(row[2] if len(row) > 2 else '')
                if not k: continue
                for code, v in zip(hdr[3:], row[3:]):
                    if not v: continue
                    try: x = float(v)
                    except ValueError: continue
                    if 0 <= x <= CAP[k]: s[code, k] += x; n[code, k] += 1
            for code, hh in o3.items(): PK.add(code, d.month, mda8(hh))
    d += datetime.timedelta(days=1)
    if d.day == 1: print(Y, d, days, 'files', flush=True)
hrs = 8784 if Y % 4 == 0 else 8760
with open(out, 'w', newline='') as fo:
    w = csv.writer(fo); w.writerow(['code', 'k', 'year', 'mean', 'hours', 'coverage'])
    for (code, k), t in sorted(s.items()):
        w.writerow([code, k, Y, round(t / n[code, k], 2), n[code, k], round(100 * n[code, k] / hrs, 1)])
    for code, (v, nd) in sorted(PK.result().items()):   # 'hours' holds the valid days here
        w.writerow([code, 'o3', Y, v, nd, round(100 * nd / (366 if Y % 4 == 0 else 365), 1)])
print(Y, days, 'daily files,', len(s), 'station-pollutants')
