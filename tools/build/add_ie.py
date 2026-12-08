"""Merge Irish EPA yearly means (>= 75 % coverage) into the official station files (dl/st_pre_openaq), filling only
missing station-years (and replacing an EEA value that differs from the EPA's own figure for that station and year by
more than 25 %: EEA's Irish NO2 for 2015 and 2021 is mostly in ppb). Sources, best first when two give the same station-year:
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
TYPE = {'EPA-22': 'urban background'}
def ireland_test():
    """(lat, lon) -> inside the Republic of Ireland, from the page's own borders (TopoJSON)"""
    from matplotlib.path import Path
    t = json.load(open('/home/claude/site5/borders.topo.json')); sc, tr = t['transform']['scale'], t['transform']['translate']
    arcs = []
    for a in t['arcs']:
        x = y = 0; pts = []
        for dx, dy in a: x += dx; y += dy; pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
        arcs.append(pts)
    ring = lambda r: [p for i in r for p in (arcs[i] if i >= 0 else arcs[~i][::-1])]
    obj = next(iter(t['objects'].values()))
    g = next(g for g in obj['geometries'] if (g.get('properties') or {}).get('iso') == 'IRL' or g.get('id') == 'IRL' or (g.get('properties') or {}).get('ADM0_A3') == 'IRL')
    polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
    paths = [Path(ring(pl[0])) for pl in polys]
    return lambda la, lo: any(P.contains_point((lo, la)) for P in paths)
IN_IE = ireland_test()   # Rathmines: the EPA's long-running Dublin urban background site
def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float)); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
for k in ('pm', 'pm10', 'no2', 'so2'):
    st = json.load(open(f'{D}/{k}.json')); S0 = len(st['s']); XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']])
    newid = {}; nm = nn = 0; fixed = {}; rep = []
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
                elif j < S0 and j not in fixed.setdefault(y, set()):
                    # the EEA copy of an EPA value: where they differ by more than 25 %, the EPA's own figure wins
                    # (EEA's Irish NO2 for 2015 and 2021 is mostly ppb labelled µg/m³, about 0.5x the EPA value)
                    e = next(x for x in cur if x[0] == j)
                    if abs(np.log(e[1] / v)) > np.log(1.25): rep.append((k, y, code, e[1], round(float(v), 1))); e[1] = round(float(v), 1)
                    fixed[y].add(j)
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
    if k == 'no2':
        # EEA's Irish NO2 for 2015 is mostly ppb labelled µg/m³ (about 0.5x the EPA value at 3 of 4 matched stations);
        # an unmatched 2015 value below 0.65x the same station's 2014/2016 mean is dropped
        V = {(i, int(y)): v for y, l in st['v'].items() for i, v in l}
        drop15 = set()
        for (i, y), v in list(V.items()):
            if y != 2015 or i >= S0 or i in fixed.get(2015, set()) or not IN_IE(*st['s'][i][:2]): continue
            nb = [V[(i, x)] for x in (2014, 2016) if (i, x) in V]
            if nb and v < 0.65 * np.mean(nb): drop15.add(i); rep.append((k, 2015, f'EEA station {i}', v, 'dropped'))
        st['v']['2015'] = [e for e in st['v']['2015'] if e[0] not in drop15]
        print(f'  2015: {len(drop15)} Irish EEA NO2 values dropped (about half their 2014/2016 level, no EPA figure to replace them)')
    json.dump(st, open(f'{D}/{k}.json', 'w'), separators=(',', ':'))
    print(f'{k}: {nm} station-years continue known stations, {nn} from {len(newid)} new EPA Ireland stations, {len(rep)} EEA values replaced by the EPA figure')
    for r in rep: print('   ', r)
