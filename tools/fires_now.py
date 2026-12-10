"""Active fires, last 7 days, for the Today tab: NASA FIRMS VIIRS 375 m near-real-time detections (Suomi NPP and
NOAA-20), public CSV files, no key needed. Keeps nominal/high-confidence detections inside the Europe page box,
merges detections within ~1 km on the same day, and writes <site>/fires_now.json (box from the site folder name):
{"fetched": ISO time, "fires": [[lat, lon, frp_MW, days_ago], ...]}. FIRMS data: NASA, free to use with credit.
Usage: python tools/fires_now.py site/europe   (or site/north-america, site/east-asia)"""
import sys, io, json, datetime as dt, requests, pandas as pd
OUT = sys.argv[1] + '/fires_now.json'
NA = sys.argv[1].rstrip('/').endswith('north-america')
EA = sys.argv[1].rstrip('/').endswith('east-asia')
MULTI = NA or EA                             # boxes spanning several FIRMS regional files
LAT, LON, REG = (((15, 60), (-130, -60), ('USA_contiguous_and_Hawaii', 'Canada', 'Central_America', 'Global')) if NA else
                 ((17, 55), (72, 147), ('Russia_Asia', 'SouthEast_Asia', 'South_Asia', 'Global')) if EA else
                 ((34, 72), (-25, 45), ('Europe', 'Global')))
B = 'https://firms.modaps.eosdis.nasa.gov/data/active_fire'
SRC = [('suomi-npp-viirs-c2', 'SUOMI_VIIRS_C2'), ('noaa-20-viirs-c2', 'J1_VIIRS_C2'), ('noaa-21-viirs-c2', 'J2_VIIRS_C2')]
frames = []
for d, f in SRC:
    got = []
    for region in REG:                       # regional files first; the global file only if none of them could be read
        if region == 'Global' and got: break
        try:
            r = requests.get(f'{B}/{d}/csv/{f}_{region}_7d.csv', timeout=180)
            if r.ok and r.text.startswith('latitude'):
                got.append(pd.read_csv(io.StringIO(r.text), usecols=['latitude', 'longitude', 'acq_date', 'confidence', 'frp'])); print(d, region, len(got[-1]))
                if not MULTI: break
        except Exception as e: print(d, region, 'failed', str(e)[:80])
    frames += got
if not frames: sys.exit('no FIRMS file could be read; keeping the previous fires_now.json')
a = pd.concat(frames)
a = a[(a.latitude.between(*LAT)) & (a.longitude.between(*LON)) & (a.confidence.astype(str).str.lower().str[0] != 'l')]
if EA:   # only the page's countries (the box also takes in India and Southeast Asia)
    import base64, os, numpy as np
    K = json.load(open(os.path.join(os.path.dirname(__file__), 'regions', 'ea_firemask.json')))
    km = np.unpackbits(np.frombuffer(base64.b64decode(K['bits']), np.uint8))[:K['ny'] * K['nx']].reshape(K['ny'], K['nx'])
    r = ((K['lat1'] - a.latitude) / K['d']).astype(int).clip(0, K['ny'] - 1); c = ((a.longitude - K['lon0']) / K['d']).astype(int).clip(0, K['nx'] - 1)
    a = a[km[r.values, c.values] == 1]
today = dt.datetime.now(dt.timezone.utc).date()
a['ago'] = [(today - dt.date.fromisoformat(x)).days for x in a.acq_date]
a['la'] = (a.latitude / 0.01).round().astype(int); a['lo'] = (a.longitude / 0.01).round().astype(int)
g = a.groupby(['la', 'lo', 'ago']).agg(lat=('latitude', 'mean'), lon=('longitude', 'mean'), frp=('frp', 'sum')).reset_index()
fires = [[round(r.lat, 3), round(r.lon, 3), round(float(r.frp), 1), int(r.ago)] for r in g.itertuples()]
json.dump({'fetched': dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes'), 'fires': fires}, open(OUT, 'w'), separators=(',', ':'))
print(len(fires), 'fire detections written')
