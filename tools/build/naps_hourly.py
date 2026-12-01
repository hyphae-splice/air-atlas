"""Canada NAPS 1990-2004 from the hourly files: annual means per station, to extend the Canadian monitor record
back from 2005 (the annual summaries start then).

For each pollutant-year it streams the hourly CSV from the ECCC data catalogue, keeps stations with at least 75 %
of the year's hours, and writes one row per station-year to dl/naps/hourly_annual.csv:
  pollutant, naps_id, lat, lon, year, mean (ug/m3; ppb converted at 20 C: NO2 x1.91, SO2 x2.66, O3 x2.00),
  coverage, o3_peak (ozone only: WHO peak season = highest 6-month running mean of monthly means of the
  daily maximum 8-hour mean, months with >= 75 % of days).
Usage: python3 tools/build/naps_hourly.py [first_year last_year]
Source: Environment and Climate Change Canada, National Air Pollution Surveillance (NAPS) program,
Open Government Licence - Canada.
"""
import csv, io, os, sys, time
import numpy as np
import pandas as pd
import requests

B = ('https://data-donnees.az.ec.gc.ca/api/file?path=/air/monitor/national-air-pollution-surveillance-naps-program/'
     'Data-Donnees/{y}/ContinuousData-DonneesContinu/HourlyData-DonneesHoraires/{p}_{y}.csv')
POL = {'NO2': ('no2', 1.91), 'SO2': ('so2', 2.66), 'O3': ('o3', 2.00), 'PM25': ('pm', 1.0), 'PM10': ('pm10', 1.0)}
OUT = '/home/claude/dl/naps/hourly_annual.csv'
H = [f'H{i:02d}' for i in range(1, 25)]


def fetch(p, y):
    for t in range(4):
        try:
            r = requests.get(B.format(p=p, y=y), timeout=600, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'})
            if r.status_code == 404: return None
            r.raise_for_status(); return r.content.decode('utf-8-sig', errors='replace')
        except Exception as e:
            print(p, y, 'retry', t, str(e)[:80], flush=True); time.sleep(20 * (t + 1))
    return None


def parse(text):
    lines = text.splitlines()
    h = next(i for i, l in enumerate(lines) if l.startswith('Pollutant//'))
    d = pd.read_csv(io.StringIO('\n'.join(lines[h:])), header=0, dtype=str)
    name = {c: c.split('//')[0].strip() for c in d.columns}   # columns by name: some files add a method column
    d = d.rename(columns=name).rename(columns={'NAPS ID': 'id', 'Latitude': 'lat', 'Longitude': 'lon', 'Date': 'date'})
    d = d[['id', 'lat', 'lon', 'date'] + H]; d[['lat', 'lon']] = d[['lat', 'lon']].astype(float)
    v = np.array(d[H].apply(pd.to_numeric, errors='coerce').to_numpy(float)); v[v < 0] = np.nan          # -999 = missing; zeros are valid
    return d, v


def o3_peak(dates, v, fac):
    """WHO peak-season metric from hourly ozone (hour-ending local standard time) for one station."""
    s = pd.Series(v.ravel() * fac, index=pd.DatetimeIndex(np.repeat(pd.to_datetime(dates).values, 24)) + pd.to_timedelta(np.tile(np.arange(24), len(dates)), 'h'))
    m8 = s.rolling(8, min_periods=6).mean()
    day = m8.resample('D').agg(lambda x: x.max() if x.notna().sum() >= 18 else np.nan)
    mon = day.resample('MS').agg(lambda x: x.mean() if x.notna().sum() >= 0.75 * len(x) else np.nan)
    if len(mon) < 12: return np.nan
    r = [mon.iloc[i:i + 6].mean() if mon.iloc[i:i + 6].notna().all() else np.nan for i in range(7)]
    return np.nanmax(r) if np.isfinite(r).any() else np.nan


def main(y0, y1):
    done = set()
    if os.path.exists(OUT):
        done = {(r['pollutant'], int(r['year'])) for r in csv.DictReader(open(OUT))}
    new = not os.path.exists(OUT); f = open(OUT, 'a', newline=''); w = csv.writer(f)
    if new: w.writerow(['pollutant', 'naps_id', 'lat', 'lon', 'year', 'mean', 'coverage', 'o3_peak'])
    for y in range(y0, y1 + 1):
        nh = 24 * (366 if y % 4 == 0 else 365)
        for p, (k, fac) in POL.items():
            if (k, y) in done: continue
            t = fetch(p, y)
            if t is None: print(p, y, 'no file', flush=True); continue
            d, v = parse(t); n = 0
            for sid, idx in d.groupby('id').indices.items():
                vv = v[idx]; cov = np.isfinite(vv).sum() / nh
                if cov < 0.75: continue
                peak = o3_peak(d['date'].values[idx], vv, fac) if k == 'o3' else ''
                w.writerow([k, str(sid).zfill(6), d['lat'].values[idx[0]], d['lon'].values[idx[0]], y,
                            round(float(np.nanmean(vv)) * fac, 2), round(cov, 3), '' if peak == '' or not np.isfinite(peak) else round(float(peak), 1)])
                n += 1
            f.flush(); print(p, y, n, 'stations with >= 75 % of hours', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; main(int(a[0]) if a else 1990, int(a[1]) if len(a) > 1 else 2004)
