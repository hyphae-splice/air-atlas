"""Canada NAPS 1990-2004 merged into the North America station files, from the annual means that
naps_hourly.py computed from the hourly files (stations with >= 75 % of the year's hours).

Same station matching and site types as na_naps.py (2005 on). Ozone uses the WHO peak-season metric (o3_peak).
Re-running replaces the NAPS values for 1990-2004 and leaves every other year and network untouched.
Checked against the official 2005 annual summaries at the same stations: median ratio 1.000 for NO2, SO2,
PM2.5 and PM10 (mean absolute difference 0.05-0.3 ug/m3) and ozone within 1 ug/m3.
"""
import csv
import json

D = '/home/claude/dl/naps'; ST = '/home/claude/dl/na/st'
rows = list(csv.reader(open(f'{D}/stations.csv', encoding='utf-8-sig')))
h = rows[4]; I = {k: h.index(k) for k in ('NAPS_ID', 'Site_Type', 'Urbanization')}
info = {}
for r in rows[5:]:
    if len(r) <= I['Urbanization'] or not r[I['NAPS_ID']].strip().isdigit(): continue
    st, ur = r[I['Site_Type']], r[I['Urbanization']]
    info[r[I['NAPS_ID']].strip().zfill(6)] = ('urban traffic' if st == 'T' else 'industrial' if st == 'PS' else
                                             'rural background' if st == 'RB' or ur == 'NU' else
                                             'suburban background' if ur == 'SU' else 'urban background')

H = list(csv.DictReader(open(f'{D}/hourly_annual.csv')))
for k in ('no2', 'so2', 'pm', 'pm10', 'o3'):
    s = json.load(open(f'{ST}/{k}.json'))
    idx = {(q[0], q[1]): i for i, q in enumerate(s['s']) if q[2] == 'naps'}
    naps = set(idx.values()); added = n = 0
    for y in range(1990, 2005):                        # drop earlier runs of this script
        s['v'][str(y)] = [e for e in s['v'].get(str(y), []) if e[0] not in naps]
    for r in H:
        y = int(r['year'])
        if r['pollutant'] != k or y > 2004: continue
        v = r['o3_peak'] if k == 'o3' else r['mean']
        if not v: continue
        la, lo = round(float(r['lat']), 4), round(float(r['lon']), 4)
        if not (15 <= la <= 60 and -130 <= lo <= -60): continue
        if (la, lo) not in idx:
            idx[(la, lo)] = len(s['s']); s['s'].append([la, lo, 'naps', info.get(r['naps_id'], 'urban background')]); added += 1
        s['v'].setdefault(str(y), []).append([idx[(la, lo)], round(float(v), 2)]); n += 1
    s['v'] = dict(sorted(s['v'].items()))
    json.dump(s, open(f'{ST}/{k}.json', 'w'), separators=(',', ':'))
    print(k, n, 'station-years 1990-2004;', added, 'new stations')
