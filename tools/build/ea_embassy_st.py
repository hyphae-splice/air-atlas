"""Add the US Embassy (Beijing, 2008-) and consulate (Shanghai, Guangzhou 2011-, Chengdu 2012-, Shenyang 2013-) PM2.5
monitors (data/cn/embassy_pm25.csv, fetch_embassy.py) to the East Asia PM2.5 station file, for the years before China's
national network covers the cities (to 2014). Each is one monitor, typed 'urban background'. From 2015 they agree with the
national stations within 15 km (median ratio 1.00, 5-95 % 0.91-1.16, 42 city-years), so later years add nothing.
    python3 ea_embassy_st.py   (rewrites dl/ea/st/pm.json with source 'us-embassy'; idempotent)"""
import csv, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
p = '/home/claude/dl/ea/st/pm.json'; st = json.load(open(p)); S = st['s']
keep = [i for i, s in enumerate(S) if s[2] != 'us-embassy']; new = {i: j for j, i in enumerate(keep)}
S2 = [S[i] for i in keep]; V = {y: [[new[i], v] for i, v in L if i in new] for y, L in st['v'].items()}
idx = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'cn', 'embassy_pm25.csv'))):
    if int(r['year']) > 2014: continue
    if r['city'] not in idx: S2.append([float(r['lat']), float(r['lon']), 'us-embassy', 'urban background']); idx[r['city']] = len(S2) - 1
    V.setdefault(r['year'], []).append([idx[r['city']], float(r['pm25'])])
st['s'] = S2; st['v'] = V; json.dump(st, open(p, 'w'), separators=(',', ':'))
print(len(idx), 'monitors,', sum(1 for L in V.values() for i, _ in L if S2[i][2] == 'us-embassy'), 'monitor-years')
