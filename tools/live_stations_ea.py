"""Latest measurements for East Asia's forecast correction (11 Dec 2026): China's national monitoring network, from
quotsoft.net's daily files (china_sites_<YYYYMMDD>.csv, copied through the day from the China National Environmental
Monitoring Centre's real-time platform; the same source as the yearly station data, fetch_quotsoft.py). Per monitor,
at the latest hour with data: the rolling 24-hour means the network itself reports (PM2.5_24h, PM10_24h, NO2_24h) and
the highest 8-hour ozone of the last 24 hours, in ug/m3, and the US AQI on EPA's averaging (as live_stations_na.py:
PM2.5 and PM10 24-hour means, ozone highest 8-hour mean, NO2 highest hour; PM2.5 breakpoints of 2024).
Japan, Korea and Taiwan are not in it yet: OpenAQ carries their monitors live but only as single latest hours, and
the correction needs 24-hour means (docs/EAST_ASIA.md). Data are real-time and not validated. Standard library only.
Coordinates: data/cn/stations_cnemc*.csv.
Writes OUT/stations_now.json: {fetched, source, stations: [[lat, lon, type, pm, pm10, no2, o3, t_end, aqi], ...]}
    python tools/live_stations_ea.py <out_dir>
"""
import csv, datetime as dt, io, json, os, sys, urllib.request

OUT = sys.argv[1]
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
U = 'https://quotsoft.net/air/data/china_sites_{d}.csv'
BJ = dt.timezone(dt.timedelta(hours=8))
PPB = {'NO2': 1.88, 'O3': 1.96}   # ug/m3 per ppb at 25 C

XY = {}
for f, kc in (('stations_cnemc.csv', 'station_code'), ('stations_cnemc_2.csv', 'ID')):
    for r in csv.DictReader(open(os.path.join(REPO, 'data', 'cn', f), encoding='utf-8')):
        try: XY.setdefault(r[kc].strip(), (float(r['lat']), float(r['lon'])))
        except (ValueError, KeyError): pass


def get(d):
    url = U.format(d=d.strftime('%Y%m%d')); err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'})
            return list(csv.reader(io.StringIO(urllib.request.urlopen(req, timeout=120).read().decode('utf-8-sig'))))
        except Exception as e: err = e
    print('missing', url, str(err)[:80], flush=True); return []


today = dt.datetime.now(BJ).date()
rows = {}   # (type, hour as Beijing datetime) -> {station: value}
for d in (today - dt.timedelta(days=1), today):
    R = get(d)
    if not R: continue
    head = R[0]
    for r in R[1:]:
        if len(r) < 4: continue
        try: t = dt.datetime.strptime(r[0], '%Y%m%d').replace(hour=int(r[1]), tzinfo=BJ)
        except ValueError: continue
        vals = {}
        for code, x in zip(head[3:], r[3:]):
            if x not in ('', None):
                try: vals[code] = float(x)
                except ValueError: pass
        if vals: rows[(r[2], t)] = vals
if not rows: sys.exit('no China files')
last = max(t for (k, t) in rows if k == 'PM2.5_24h')
win = [last - dt.timedelta(hours=h) for h in range(24)]


def piece(v, B, I=(0, 50, 100, 150, 200, 300, 500)):
    if v is None: return None
    for i in range(1, len(B)):
        if v <= B[i]: return I[i - 1] + (v - B[i - 1]) / (B[i] - B[i - 1]) * (I[i] - I[i - 1])
    return 500


r1 = lambda x: None if x is None else round(x, 1)
out = []; t_end = (last + dt.timedelta(hours=1)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z')   # hour h covers h..h+1
for code, (la, lo) in XY.items():
    pm, pm10, no2 = (rows.get((k, last), {}).get(code) for k in ('PM2.5_24h', 'PM10_24h', 'NO2_24h'))
    o8s = [rows.get(('O3_8h', t), {}).get(code) for t in win]; o8s = [x for x in o8s if x is not None]
    n1s = [rows.get(('NO2', t), {}).get(code) for t in win]; n1s = [x for x in n1s if x is not None]
    o8 = max(o8s) if len(o8s) >= 12 else None; n1 = max(n1s) if len(n1s) >= 12 else None
    if pm is None and pm10 is None and no2 is None: continue
    if pm is not None and not (0 <= pm < 1500): pm = None
    subs = [piece(pm, (0, 9.0, 35.4, 55.4, 125.4, 225.4, 325.4)), piece(pm10, (0, 54, 154, 254, 354, 424, 604)),
            piece(None if o8 is None else o8 / PPB['O3'], (0, 54, 70, 85, 105, 200, 604)),
            piece(None if n1 is None else n1 / PPB['NO2'], (0, 53, 100, 360, 649, 1249, 2049))]
    subs = [x for x in subs if x is not None]
    out.append([round(la, 4), round(lo, 4), '', r1(pm), r1(pm10), r1(no2), r1(o8), t_end, round(max(subs)) if subs else None])
json.dump({'fetched': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'source': "China National Environmental Monitoring Centre, real-time (via quotsoft.net; not validated)", 'stations': out},
          open(os.path.join(OUT, 'stations_now.json'), 'w'), separators=(',', ':'))
print('done', len(out), 'monitors, 24 hours to', last.strftime('%Y-%m-%d %H:00'), 'Beijing time')
