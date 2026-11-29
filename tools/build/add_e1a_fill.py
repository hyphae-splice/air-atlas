"""Merge dl/e1a_fill.csv (fetch_e1a_fill.py) into the official station files (dl/st_pre_openaq), filling only
station-years that are missing. Several sampling points of one station are averaged. Run add_openaq2.py afterwards."""
import json, shutil, os, pandas as pd
D = '/home/claude/dl/st_pre_openaq'
if not os.path.exists(D + '_before_e1a_fill'): shutil.copytree(D, D + '_before_e1a_fill')
d = pd.read_csv('/home/claude/dl/e1a_fill.csv'); d = d[(d.i >= 0) & (d.val > 0) & (d.val < 500)]
d = d.groupby(['k', 'i', 'year']).agg(val=('val', 'mean'), cc=('cc', 'first')).reset_index()
for k in ('pm', 'pm10', 'no2', 'so2'):
    st = json.load(open(f'{D}_before_e1a_fill/{k}.json')); n = {}
    for (y, g) in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), []); have = {i for i, _ in cur}
        for i, v, cc in zip(g.i, g.val, g.cc):
            if int(i) in have: continue
            cur.append([int(i), round(float(v), 1)]); n[cc] = n.get(cc, 0) + 1
    json.dump(st, open(f'{D}/{k}.json', 'w'), separators=(',', ':')); print(k, 'added', n)
