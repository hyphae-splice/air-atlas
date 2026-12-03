"""Latest official measurements for North America from the U.S. EPA AirNow public file products (3 Dec 2026):
the hourly observation files (HourlyAQObs, https://files.airnowtech.org/airnow/YYYY/YYYYMMDD/) of the last 24 hours,
which hold the US, Canadian and some Mexican monitors with coordinates. Per monitor: 24-hour means of PM2.5, PM10,
NO2 and O3 in ug/m3 (as the European file), and the US AQI for the period on EPA's averaging (PM2.5 and PM10 24-hour
mean, ozone highest 8-hour mean, NO2 highest hour; PM2.5 breakpoints of 2024).
AirNow data are preliminary and not validated; they belong to the federal, state, local, tribal, Canadian and Mexican
agencies that run the monitors (AirNow Data Exchange Guidelines). Standard library only.
Writes OUT/stations_now.json: {fetched, source, stations: [[lat, lon, type, pm, pm10, no2, o3, t_end, aqi], ...]}
    python tools/live_stations_na.py <out_dir>"""
import csv, datetime as dt, io, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1] if len(sys.argv) > 1 else 'live_out'; os.makedirs(OUT, exist_ok=True)
U = 'https://files.airnowtech.org/airnow/{y}/{d}/HourlyAQObs_{d}{h}.dat'
now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
PPB = {'NO2': 1.88, 'OZONE': 1.96}   # ug/m3 per ppb at 25 C

def get(t):
    url = U.format(y=t.strftime('%Y'), d=t.strftime('%Y%m%d'), h=t.strftime('%H'))
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'})
            return t, list(csv.DictReader(io.StringIO(urllib.request.urlopen(req, timeout=120).read().decode('latin-1'))))
        except Exception as e: err = e
    print('missing', url, str(err)[:80], flush=True); return t, []

hours = [now - dt.timedelta(hours=k) for k in range(1, 31)]
with ThreadPoolExecutor(8) as ex: files = [f for f in ex.map(get, hours) if f[1]]
files.sort(key=lambda f: f[0])
if not files: sys.exit('no AirNow files')
last = files[-1][0]; files = [f for f in files if f[0] > last - dt.timedelta(hours=24)]
S = {}
for t, rows in files:
    for r in rows:
        if r.get('Status') != 'Active' or r.get('CountryCode') not in ('US', 'CA', 'MX'): continue
        try: la, lo = float(r['Latitude']), float(r['Longitude'])
        except Exception: continue
        s = S.setdefault(r['AQSID'], {'lat': la, 'lon': lo, 'v': {}, 't': t})
        s['t'] = max(s['t'], t)
        for k, unit_ok in (('PM25', ('UG/M3',)), ('PM10', ('UG/M3',)), ('NO2', ('PPB',)), ('OZONE', ('PPB',))):
            x = r.get(k)
            if x in ('', None) or r.get(k + '_Unit', '').upper() not in unit_ok: continue
            try: x = float(x)
            except ValueError: continue
            if -5 < x < 2000: s['v'].setdefault(k, {})[t] = max(x, 0)

def piece(v, B, I=(0, 50, 100, 150, 200, 300, 500)):
    if v is None: return None
    for i in range(1, len(B)):
        if v <= B[i]: return I[i - 1] + (v - B[i - 1]) / (B[i] - B[i - 1]) * (I[i] - I[i - 1])
    return 500

out = []
for code, s in S.items():
    v = s['v']; m = {}
    for k in ('PM25', 'PM10', 'NO2', 'OZONE'):
        x = v.get(k, {})
        if len(x) >= 12: m[k] = sum(x.values()) / len(x)
    if not m: continue
    o8 = None
    if len(v.get('OZONE', {})) >= 12:
        ts = sorted(v['OZONE']); vals = [v['OZONE'][t] for t in ts]
        runs = [sum(vals[i:i + 8]) / 8 for i in range(len(vals) - 7) if (ts[i + 7] - ts[i]).total_seconds() <= 9 * 3600]
        o8 = max(runs) if runs else None
    n1 = max(v['NO2'].values()) if len(v.get('NO2', {})) >= 12 else None
    subs = [piece(m.get('PM25'), (0, 9.0, 35.4, 55.4, 125.4, 225.4, 325.4)), piece(m.get('PM10'), (0, 54, 154, 254, 354, 424, 604)),
            piece(o8, (0, 54, 70, 85, 105, 200, 604)), piece(n1, (0, 53, 100, 360, 649, 1249, 2049))]
    subs = [x for x in subs if x is not None]
    r1 = lambda x: None if x is None else round(x, 1)
    out.append([round(s['lat'], 4), round(s['lon'], 4), '', r1(m.get('PM25')), r1(m.get('PM10')), r1(m['NO2'] * PPB['NO2'] if 'NO2' in m else None),
                r1(m['OZONE'] * PPB['OZONE'] if 'OZONE' in m else None), s['t'].strftime('%Y-%m-%dT%H:00Z'), round(max(subs)) if subs else None])
json.dump({'fetched': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'source': 'U.S. EPA AirNow (preliminary)', 'stations': out},
          open(os.path.join(OUT, 'stations_now.json'), 'w'), separators=(',', ':'))
print('done', len(out), 'monitors from', len(files), 'hourly files, last', last.strftime('%Y-%m-%dT%HZ'))
