"""Canada ozone, WHO peak-season metric, 2005-2024, from the NAPS annual summary files already downloaded
(dl/naps/<year>/<year>_AnnualO3.xlsx or _EN.csv). Their DMax8hr section gives, per station, the monthly means of the
daily maximum 8-hour average (reported when at least 50% of the month's days are valid). As for the US (na_o3.py):
the highest 6-consecutive-month running mean within the year, at least 6 valid months in a row; ppb -> ug/m3 at
20 C (x 2.0). Site types from the NAPS station list (as na_naps.py). Appends to /home/claude/dl/na/st/o3.json;
re-running replaces the NAPS part.
"""
import csv
import glob
import json
import numpy as np
import pandas as pd

D = '/home/claude/dl/naps'
OUT = '/home/claude/dl/na/st/o3.json'
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

rows = list(csv.reader(open(f'{D}/stations.csv', encoding='utf-8-sig')))
h = rows[4]
I = {k: h.index(k) for k in ('NAPS_ID', 'Site_Type', 'Urbanization')}
info = {}
for r in rows[5:]:
    if len(r) <= I['Urbanization'] or not r[I['NAPS_ID']].strip().isdigit():
        continue
    st, ur = r[I['Site_Type']], r[I['Urbanization']]
    # ozone is a regional pollutant: traffic and point-source sites stay in the file but are not background
    info[r[I['NAPS_ID']].strip().zfill(6)] = ('urban traffic' if st == 'T' else 'industrial' if st == 'PS' else
                                              'rural background' if st == 'RB' or ur == 'NU' else
                                              'suburban background' if ur == 'SU' else 'urban background')


def dmax8(f):
    """DataFrame of the DMax8hr section: NAPS ID, Latitude, Longitude, January..December (ppb)."""
    if f.endswith('.xlsx'):
        return pd.read_excel(f, sheet_name='DMax8hr', dtype={'NAPS ID': str})
    lines = list(csv.reader(open(f, encoding='utf-8-sig', errors='replace')))
    start = next(i for i, l in enumerate(lines) if l and 'DMAX8HR' in l[0] and l[0].startswith('*****'))
    hdr = lines[start + 1]
    body = []
    for l in lines[start + 2:]:
        if not l or l[0].startswith('*****'):
            break
        body.append(l[:len(hdr)])
    return pd.DataFrame(body, columns=hdr)


def peak(months):
    a = np.array([float(x) if str(x).strip() not in ('', 'nan', 'None') else np.nan for x in months])
    if np.isfinite(a).sum() < 6:
        return None
    runs = [a[i:i + 6].mean() for i in range(7) if np.isfinite(a[i:i + 6]).all()]
    return round(float(max(runs)) * 2.0, 1) if runs else None


st = json.load(open(OUT))
keep = [i for i, s in enumerate(st['s']) if s[2] != 'naps']
remap = {old: new for new, old in enumerate(keep)}
st['s'] = [st['s'][i] for i in keep]
st['v'] = {y: [[remap[i], v] for i, v in vs if i in remap] for y, vs in st['v'].items()}
idx = {}
n_years = {}
for f in sorted(glob.glob(f'{D}/*/*_AnnualO3*')):
    y = int(f.split('/')[-2])
    d = dmax8(f)
    d['NAPS ID'] = d['NAPS ID'].astype(str).str.strip().str.zfill(6)
    cnt = 0
    for _, r in d.iterrows():
        v = peak([r.get(m) for m in MONTHS])
        if v is None:
            continue
        sid = r['NAPS ID']
        if sid not in idx:
            try:
                la, lo = float(r['Latitude']), float(r['Longitude'])
            except (TypeError, ValueError):
                continue
            if not (15 <= la <= 60 and -130 <= lo <= -60):
                continue
            idx[sid] = len(st['s'])
            st['s'].append([round(la, 4), round(lo, 4), 'naps', info.get(sid, 'urban background')])
        st['v'].setdefault(str(y), []).append([idx[sid], v])
        cnt += 1
    n_years[y] = cnt
json.dump(st, open(OUT, 'w'), separators=(',', ':'))
vals = [v for y in st['v'] for i, v in st['v'][y] if st['s'][i][2] == 'naps']
print('NAPS ozone stations:', len(idx), '| station-years by year:', n_years)
print('median peak-season ozone at NAPS sites:', round(float(np.median(vals)), 1), 'ug/m3; US AQS median:',
      round(float(np.median([v for y in st['v'] for i, v in st['v'][y] if st['s'][i][2] != 'naps'])), 1))
