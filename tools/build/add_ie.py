"""Merge Irish EPA yearly means (>= 75 % coverage) into the official station files (dl/st_pre_openaq), filling only
missing station-years. Sources, best first when two give the same station-year:
  dl/ie_archive_yearly.csv  ie_archive_yearly.py: the EPA's validated national files 2020-2025 (PM2.5, PM10, NO2), and the
                            SAFER-Data PM10 (1996-2019) and NOx (1988-2019) archives
  dl/ie_yearly.csv          fetch_ie.py: airquality.ie, 2022- (not yet validated for the latest year)
  dl/ie_safer_yearly.csv    ie_safer_yearly.py: the SAFER-Data PM2.5 archive, 2003-2019
A monitor within 300 m of a known station continues that station (keeps its EEA type); others are added as 'EPA Ireland'
stations: within 1 km of a known station they take its EEA type (same site, other coordinates); otherwise suburban
background when no background station lies within 50 km in its first year (years before 2016 are tested against 2016's backgrounds) (Irish EPA small-town monitors measure residential
solid-fuel smoke), else kept for display only as 'type not reported'. Rathmines is set by hand (urban background). Ozone is
skipped (the page uses the WHO peak-season metric, which needs hourly data). Starts each run from the station files as
they were before any Irish additions (dl/st_pre_openaq_before_ie), so it can be re-run. Run after add_e1a_fill.py and
before add_openaq2.py."""
import json, os, shutil, numpy as np, pandas as pd
D = '/home/claude/dl/st_pre_openaq'; SNAP = '/home/claude/dl/st_pre_openaq_before_ie'
if os.path.isdir(SNAP):
    for k in ('pm', 'pm10', 'no2', 'so2'): shutil.copy(f'{SNAP}/{k}.json', f'{D}/{k}.json')
SRC = ('/home/claude/dl/ie_archive_yearly.csv', '/home/claude/dl/ie_yearly.csv', '/home/claude/dl/ie_safer_yearly.csv')
d = pd.concat([pd.read_csv(f).assign(rank=r) for r, f in enumerate(SRC) if os.path.exists(f)], ignore_index=True)
d = d[(d.coverage >= 75) & (d.k != 'o3') & (d['mean'] > 0)]
d = d.sort_values(['rank', 'coverage'], ascending=[True, False]).drop_duplicates(['code', 'k', 'year'])   # rows in priority order
TYPE = {'EPA-22': 'urban background'}   # Rathmines: the EPA's long-running Dublin urban background site
def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float)); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
for k in ('pm', 'pm10', 'no2', 'so2'):
    st = json.load(open(f'{D}/{k}.json')); S0 = len(st['s']); XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']])
    newid = {}; nm = nn = 0
    # Irish EEA backgrounds start around 2016, so archive years before then are tested against 2016's backgrounds;
    # testing them on their own made almost every pre-2016 station 'far from any background', traffic sites included
    BG16 = [i for i, _ in st['v'].get('2016', []) if i < S0 and st['s'][i][3].endswith('background')]
    for y, g in d[d.k == k].groupby('year'):
        cur = st['v'].setdefault(str(y), []); have = {i for i, _ in cur}
        bg = [i for i, _ in cur if i < S0 and st['s'][i][3].endswith('background')]
        if int(y) < 2016: bg = sorted(set(bg) | set(BG16))
        Xb = XS[bg] if bg else None
        for code, la, lo, v in zip(g.code, g.lat, g.lon, g['mean']):
            x = xyz([la], [lo]); dist = np.sqrt(((XS - x) ** 2).sum(-1)); j = int(dist.argmin())
            if dist[j] < 0.3:
                if j not in have: cur.append([j, round(float(v), 1)]); have.add(j); nm += 1
                continue
            if code not in newid:
                d0 = np.sqrt(((XS[:S0] - x) ** 2).sum(-1)); j0 = int(d0.argmin())
                if code in TYPE: t = TYPE[code]
                elif d0[j0] < 1.0: t = st['s'][j0][3]                      # the same site under slightly different coordinates
                elif Xb is None or np.sqrt(((Xb - x) ** 2).sum(-1)).min() >= 50: t = 'suburban background'
                else: t = 'type not reported'
                st['s'].append([round(la, 4), round(lo, 4), 'epa-ie', t]); newid[code] = len(st['s']) - 1
                XS = np.vstack([XS, x])
            i = newid[code]
            if i not in have: cur.append([i, round(float(v), 1)]); have.add(i); nn += 1
    json.dump(st, open(f'{D}/{k}.json', 'w'), separators=(',', ':'))
    print(f'{k}: {nm} station-years continue known stations, {nn} from {len(newid)} new EPA Ireland stations')
