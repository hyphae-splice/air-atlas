"""Mexico City monitors (SEDEMA SIMAT, RAMA network) 1986-2025 merged into the North America station files.

Step 1 (cached in dl/cdmx/annual.csv): read the yearly hourly workbooks <yy>RAMA.zip from
  http://www.aire.cdmx.gob.mx/descargas/Opendata/Bases_publicas/RAMA/<yy>RAMA.zip
  (one .xls per pollutant: FECHA, HORA 1-24 hour-ending local standard time, one column per station, -99 = missing).
  Station-years need >= 75 % of the year's hours, as for EPA AQS and NAPS. Gases in ppb are converted at 20 C as for
  the US (NO2 x1.91, SO2 x2.66, O3 x2.00). Ozone uses the WHO peak-season metric (naps_hourly.o3_peak).
Step 2: merge. A RAMA monitor within 300 m of an existing station for the same pollutant (the SINAICA/AirNow copies
  from OpenAQ, 2016 on) takes over that station: RAMA's official values replace the OpenAQ ones and fill the other
  years. Others are added as new stations, source 'rama', typed urban background (Ajusco, a forest site at 2,940 m,
  as rural background). Starts from dl/na/st_pre_cdmx each time (taken on the first run), so run after na_mx.py.

Station locations: http://www.aire.cdmx.gob.mx/descargas/Opendata/catalogos/cat_estacion.csv

python3 tools/build/na_cdmx.py           (both steps; step 1 is skipped if annual.csv exists)
"""
import csv, glob, io, json, os, shutil, sys, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from naps_hourly import o3_peak

D = '/home/claude/dl/cdmx'; NA = '/home/claude/dl/na'; ST = f'{NA}/st'; PRE = f'{NA}/st_pre_cdmx'
POL = {'NO2': ('no2', 1.91), 'SO2': ('so2', 2.66), 'O3': ('o3', 2.00), 'PM25': ('pm', 1.0), 'PM10': ('pm10', 1.0)}
RURAL = {'AJU'}


def parse_year(z):
    out = []
    zf = zipfile.ZipFile(z)
    for name in zf.namelist():
        stem = os.path.splitext(os.path.basename(name))[0]
        y, p = int(stem[:4]), stem[4:].upper()
        if p not in POL: continue
        k, fac = POL[p]
        d = pd.read_excel(io.BytesIO(zf.read(name)))
        d = d[pd.to_numeric(d['HORA'], errors='coerce').between(1, 24)]
        dates = pd.to_datetime(d['FECHA']).dt.normalize()
        nh = 24 * (366 if y % 4 == 0 else 365)
        for c in d.columns[2:]:
            v = pd.to_numeric(d[c], errors='coerce').to_numpy(float).copy()
            v[(v < 0) | (v > 2000)] = np.nan
            cov = np.isfinite(v).sum() / nh
            if cov < 0.75: continue
            peak = ''
            if k == 'o3':
                # hourly series indexed by hour start, as o3_peak expects a day x 24 grid
                g = pd.DataFrame({'d': dates.values, 'h': d['HORA'].astype(int).values - 1, 'v': v})
                grid = g.pivot_table(index='d', columns='h', values='v', aggfunc='mean').reindex(columns=range(24))
                peak = o3_peak(grid.index.values, grid.to_numpy(float), fac)
                peak = round(float(peak), 1) if np.isfinite(peak) else ''
            out.append([k, c, y, round(float(np.nanmean(v)) * fac, 2), round(cov, 3), peak])
    return out


def step1():
    rows = []
    for z in sorted(glob.glob(f'{D}/*RAMA.zip')):
        r = parse_year(z); rows += r; print(os.path.basename(z), len(r), flush=True)
    with open(f'{D}/annual.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['k', 'code', 'year', 'mean', 'coverage', 'o3_peak']); w.writerows(rows)


def xyz(la, lo):
    la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float))
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0


def step2():
    cat = pd.read_csv(f'{D}/cat_estacion.csv', skiprows=1, encoding='latin-1')
    loc = {r.cve_estac: (float(r.latitud), float(r.longitud)) for r in cat.itertuples()}
    a = pd.read_csv(f'{D}/annual.csv')
    a['v'] = np.where(a.k == 'o3', pd.to_numeric(a.o3_peak, errors='coerce'), a['mean'])
    a = a[a.v.notna() & a.code.isin(loc.keys())]
    if not os.path.isdir(PRE): shutil.copytree(ST, PRE)
    for k in ('pm', 'pm10', 'no2', 'so2', 'o3'):
        shutil.copy(f'{PRE}/{k}.json', f'{ST}/{k}.json'); st = json.load(open(f'{ST}/{k}.json'))
        XS = xyz([s[0] for s in st['s']], [s[1] for s in st['s']]); sid = {}; took = new = rep = 0
        g = a[a.k == k]
        for code in sorted(g.code.unique()):
            la, lo = loc[code]
            dist = np.sqrt(((XS - xyz([la], [lo])) ** 2).sum(-1)); j = int(dist.argmin())
            if dist[j] < 0.3 and st['s'][j][2] in ('sinaica', 'airnow'):
                st['s'][j] = [round(la, 4), round(lo, 4), 'rama', st['s'][j][3]]; sid[code] = j; took += 1
            else:
                st['s'].append([round(la, 4), round(lo, 4), 'rama', 'rural background' if code in RURAL else 'urban background'])
                sid[code] = len(st['s']) - 1; new += 1
        for (code, y), v in g.groupby(['code', 'year']).v.first().items():
            cur = st['v'].setdefault(str(y), []); i = sid[code]
            old = [e for e in cur if e[0] == i]
            if old: old[0][1] = round(float(v), 1); rep += 1
            else: cur.append([i, round(float(v), 1)])
        json.dump(st, open(f'{ST}/{k}.json', 'w'), separators=(',', ':'))
        print(f'{k}: {len(g)} station-years, {new} new stations, {took} OpenAQ stations taken over ({rep} values replaced), '
              f'years {g.year.min()}-{g.year.max()}')


if __name__ == '__main__':
    if not os.path.exists(f'{D}/annual.csv'): step1()
    step2()
