"""Canada NAPS annual means (2005-2024) merged into the North America station files.
Reads the '1HR' section (annual Mean) of each AnnualSummaries file (CSV from 2016, XLSX before).
Gases ppb -> ug/m3 at 20 C (NO2 x1.91, SO2 x2.66). Site types from the NAPS station list:
T (transportation) -> urban traffic; PS (point source) -> industrial; RB -> rural background;
PE (population exposure) -> urban / suburban / rural background by urbanization (LU,MU / SU / NU)."""
import csv, glob, json, os, re
import pandas as pd

D = '/home/claude/dl/naps'; ST = '/home/claude/dl/na/st'
FAC = {'NO2': 1.91, 'SO2': 2.66, 'PM25': 1.0, 'PM10': 1.0}
POL = {'NO2': 'no2', 'SO2': 'so2', 'PM25': 'pm', 'PM10': 'pm10'}
rows = list(csv.reader(open(f'{D}/stations.csv', encoding='utf-8-sig')))
h = rows[4]; I = {k: h.index(k) for k in ('NAPS_ID', 'Latitude', 'Longitude', 'Site_Type', 'Urbanization')}
info = {}
for r in rows[5:]:
    if len(r) <= I['Urbanization'] or not r[I['NAPS_ID']].strip().isdigit(): continue
    st, ur = r[I['Site_Type']], r[I['Urbanization']]
    t = 'urban traffic' if st == 'T' else 'industrial' if st == 'PS' else 'rural background' if st == 'RB' or ur == 'NU' else 'suburban background' if ur == 'SU' else 'urban background'
    info[r[I['NAPS_ID']].strip().zfill(6)] = t

def table(f):
    """rows of the 1HR (or, for PM, 24HR if no 1HR) section as dicts"""
    if f.endswith('.csv'):
        lines = list(csv.reader(open(f, encoding='utf-8-sig', errors='replace')))
    else:   # older files: one sheet per section
        lines = []
        for sh, d in pd.read_excel(f, sheet_name=None, header=None, dtype=str).items():
            lines.append([f'****{sh.upper()}****']); lines += d.fillna('').values.tolist()
    out, sec, head = {}, None, None
    for ln in lines:
        c0 = str(ln[0]).strip() if ln else ''
        m = re.match(r'^\*+\s*([0-9A-Z]+)\s*\*+$', c0)
        if m: sec, head = m.group(1), None; continue
        if sec and c0 in ('NAPS ID', 'NAPS_ID'): head = [str(x).strip() for x in ln]; continue
        if sec and head and c0[:1].isdigit():
            out.setdefault(sec, []).append(dict(zip(head, [str(x).strip() for x in ln])))
    return out

S = {k: json.load(open(f'{ST}/{k}.json')) for k in POL.values()}
idx = {k: {} for k in S}; added = {k: 0 for k in S}
for k, s in S.items():
    for i, q in enumerate(s['s']):
        if q[2] == 'naps': idx[k][(q[0], q[1])] = i
for f in sorted(glob.glob(f'{D}/*/*')):
    m = re.search(r'(\d{4})_Annual(NO2|SO2|PM25|PM10)', os.path.basename(f))
    if not m: continue
    y, P = m.group(1), m.group(2); k = POL[P]; secs = table(f)
    sec = secs.get('1HR') or secs.get('24HR') or []
    s = S[k]; vals = s['v'].setdefault(y, []); n = 0
    for r in sec:
        try: la, lo, v = float(r['Latitude']), float(r['Longitude']), float(r.get('Mean', 'x'))
        except (ValueError, KeyError): continue
        if not (15 <= la <= 60 and -130 <= lo <= -60) or v < 0: continue
        nid = r['NAPS ID'].zfill(6); key = (round(la, 4), round(lo, 4))
        if key not in idx[k]:
            idx[k][key] = len(s['s']); s['s'].append([key[0], key[1], 'naps', info.get(nid, 'urban background')]); added[k] += 1
        vals.append([idx[k][key], round(v * FAC[P], 2)]); n += 1
    print(y, P, n, flush=True)
for k, s in S.items():
    json.dump(s, open(f'{ST}/{k}.json', 'w'), separators=(',', ':'))
print('Canadian stations added:', added)
