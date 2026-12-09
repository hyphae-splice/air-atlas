"""Hong Kong's general monitoring stations, yearly means 1990-2025, from the Environmental Protection Department's EPIC
data portal (cd.epic.epd.gov.hk/EPICDI/air/yearly/, "Download CSV (By Station)"; downloaded in two parts because a
request may span at most 20 years) -> data/hk/epd_yearly.csv (SO2, NO2, RSP = PM10, FSP = PM2.5, µg/m³).

Replaces the Hong Kong stations that came through OpenAQ (source 'hk-epd', recent years only) in the East Asia station
files with the full EPD series. Station positions: EPD station locations, to about 100 m. Tap Mun is the rural station;
the others are urban background. The three roadside stations are left out, as elsewhere for the maps.
    python3 ea_hk_st.py   (rewrites dl/ea/st/{pm,no2,pm10,so2}.json; idempotent)
"""
import csv, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
XY = {'CENTRAL/WESTERN': (22.2849, 114.1444), 'EASTERN': (22.2829, 114.2219), 'KWAI CHUNG': (22.3571, 114.1294),
      'KWUN TONG': (22.3134, 114.2259), 'NORTH': (22.4967, 114.1284), 'SHAM SHUI PO': (22.3302, 114.1592),
      'SHATIN': (22.3766, 114.1847), 'SOUTHERN': (22.2475, 114.1601), 'TAI PO': (22.4510, 114.1645),
      'TAP MUN': (22.4713, 114.3608), 'TSEUNG KWAN O': (22.3177, 114.2595), 'TSUEN WAN': (22.3717, 114.1145),
      'TUEN MUN': (22.3911, 113.9767), 'TUNG CHUNG': (22.2888, 113.9437), 'YUEN LONG': (22.4453, 114.0225)}
rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'hk', 'epd_yearly.csv'))))
for k, col in (('pm', 'pm25'), ('pm10', 'pm10'), ('no2', 'no2'), ('so2', 'so2')):
    p = f'/home/claude/dl/ea/st/{k}.json'; st = json.load(open(p)); S = st['s']
    keep = [i for i, s in enumerate(S) if s[2] != 'hk-epd']; new = {i: j for j, i in enumerate(keep)}
    S2 = [S[i] for i in keep]; V = {y: [[new[i], v] for i, v in L if i in new] for y, L in st['v'].items()}
    idx = {}
    for r in rows:
        if not r[col]: continue
        if r['station'] not in idx:
            la, lo = XY[r['station']]; S2.append([la, lo, 'hk-epd', 'rural background' if r['station'] == 'TAP MUN' else 'urban background'])
            idx[r['station']] = len(S2) - 1
        V.setdefault(r['year'], []).append([idx[r['station']], float(r[col])])
    st['s'] = S2; st['v'] = V; json.dump(st, open(p, 'w'), separators=(',', ':'))
    n = sum(1 for L in V.values() for i, _ in L if S2[i][2] == 'hk-epd')
    print(k, len(idx), 'stations,', n, 'station-years, from', min(int(y) for y, L in V.items() if any(S2[i][2] == 'hk-epd' for i, _ in L)))
