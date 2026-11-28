"""US ozone, WHO peak-season metric: for each monitor and year, monthly means of the daily maximum 8-hour
average (AQS daily files, 'Ozone 8-hour 2015' rows, 1st Max Value), then the highest 6-consecutive-month
running mean within the year. Months need >= 50% valid days; at least 6 valid months in a row.
ppm -> ug/m3 at 20 C (x 2000). Site types as in na_stations.py. Writes /home/claude/dl/na/st/o3.json"""
import json, os, pandas as pd, numpy as np

D = '/home/claude/dl/aqs'

sites = pd.read_csv(f'{D}/sites.zip', dtype=str, usecols=['State Code', 'County Code', 'Site Number', 'Location Setting'])
sites['key'] = sites['State Code'].str.zfill(2) + '-' + sites['County Code'].str.zfill(3) + '-' + sites['Site Number'].str.zfill(4)
setting = dict(zip(sites.key, sites['Location Setting'].fillna('')))
def typ(k):
    s = setting.get(k, '').upper()
    return 'rural background' if s == 'RURAL' else 'suburban background' if s == 'SUBURBAN' else 'urban background'
S = {'s': [], 'v': {}}; idx = {}
for y in range(1990, 2026):
    a = pd.read_csv(f'{D}/daily_44201_{y}.zip', low_memory=False, dtype={'State Code': str, 'County Code': str, 'Site Num': str},
                    usecols=['State Code', 'County Code', 'Site Num', 'Latitude', 'Longitude', 'Date Local', 'Pollutant Standard', '1st Max Value'])
    a = a[a['Pollutant Standard'].astype(str).str.contains('8-hour', case=False) & a.Latitude.between(15, 60) & a.Longitude.between(-130, -60)]
    a['key'] = a['State Code'].str.zfill(2) + '-' + a['County Code'].str.zfill(3) + '-' + a['Site Num'].str.zfill(4)
    a['m'] = pd.to_datetime(a['Date Local']).dt.month
    d = a.groupby(['key', 'Date Local', 'm']).agg(v=('1st Max Value', 'max'), lat=('Latitude', 'first'), lon=('Longitude', 'first')).reset_index()
    mon = d.groupby(['key', 'm']).agg(v=('v', 'mean'), n=('v', 'size')).reset_index()
    days = {m: pd.Period(f'{y}-{m:02d}').days_in_month for m in range(1, 13)}
    mon = mon[mon.n >= mon.m.map(days) * 0.5]
    loc = d.groupby('key').agg(lat=('lat', 'first'), lon=('lon', 'first'))
    rows = []
    for key, g in mon.groupby('key'):
        arr = np.full(12, np.nan); arr[g.m.values - 1] = g.v.values
        best = np.nanmax([arr[i:i + 6].mean() if np.isfinite(arr[i:i + 6]).all() else np.nan for i in range(7)]) if np.isfinite(arr).sum() >= 6 else np.nan
        if not np.isfinite(best): continue
        if key not in idx:
            idx[key] = len(S['s']); S['s'].append([round(loc.lat[key], 4), round(loc.lon[key], 4), 'aqs', typ(key)])
        rows.append([idx[key], round(float(best) * 2000, 1)])
    S['v'][str(y)] = rows
    print(y, len(rows), 'monitors, median %.0f ug/m3' % np.median([r[1] for r in rows]) if rows else '', flush=True)
json.dump(S, open('/home/claude/dl/na/st/o3.json', 'w'), separators=(',', ':'))
print('ozone monitors', len(S['s']))
