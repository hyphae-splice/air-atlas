"""EPA Ireland PM2.5 archive (SAFER-Data, isoID 77, 2003-2019) -> yearly means in the same CSV layout as
fetch_ie.py (code, name, lat, lon, k, year, mean, coverage), so add_ie.py can merge them.

Files are per station and year (.xlsx, .xls or .txt), daily or hourly values in ug/m3. Coverage is the share
of days in the year with a value (hourly files: days with at least 18 hours). Station coordinates come from
the EPA station list (airquality.ie), or for closed stations from the EEA station metadata.

Source: Environmental Protection Agency (Ireland), SAFER-Data. Conditions: cite the EPA; tell the original
authors of any published use.

SAFER asks for a picture code (CAPTCHA) before downloads, to keep bots from copying its datasets, so the
files are downloaded by hand in a browser (one code per 30-minute session) and then read here.

python3 ie_safer_yearly.py SAFER_DIR  ->  dl/ie_safer_yearly.csv
"""
import glob
import os
import re
import sys
import numpy as np
import pandas as pd

# file-name station -> (code, name, lat, lon); EPA codes as on airquality.ie where the station still runs
STATIONS = {
    'Carlow_CarlowTown': ('EPA-54', 'Carlow Town', 52.839751, -6.931922),
    'Clare_Ennis': ('EPA-25', 'Ennis, Co. Clare', 52.843206, -8.989332),
    'Cork_Cobh': ('EPA-60', 'Cobh Carrignafoy, Co. Cork', 51.855057, -8.287827),
    'Cork_HeathertonPark': ('EPA-10', 'Heatherton Park, Cork', 51.881867, -8.457129),
    'Cork_OldStationRoad': ('SAFER-CORK-OSR', 'Old Station Road, Cork', 51.8975, -8.4565),
    'Cork_OldstationRoad': ('SAFER-CORK-OSR', 'Old Station Road, Cork', 51.8975, -8.4565),
    'Cork_UCCDistilleryFields': ('EPA-21', 'University College Cork', 51.900018, -8.486343),
    'D059ECDublin_Marino': ('EPA-47', 'Marino, Dublin 3', 53.368098, -6.227940),
    'Dublin_Marino': ('EPA-47', 'Marino, Dublin 3', 53.368098, -6.227940),
    'Dublin_Ballyfermot': ('EPA-50', 'Ballyfermot, Dublin 10', 53.340159, -6.351706),
    'Dublin_ColeraineSt': ('SAFER-DUB-COL', 'Coleraine Street, Dublin 7', 53.3540, -6.2780),
    'Dublin_DavittRd': ('EPA-49', 'Davitt Road, Inchicore, Dublin 12', 53.336258, -6.309002),
    'Dublin_Finglas': ('EPA-46', 'Finglas, Dublin 11', 53.390252, -6.305162),
    'Dublin_PhoenixPark': ('EPA-48', 'Phoenix Park, Dublin 8', 53.364641, -6.348076),
    'Dublin_Rathmines': ('EPA-22', 'Rathmines, Dublin 6', 53.322029, -6.267154),
    'Dublin_Ringsend': ('EPA-17', 'Ringsend, Dublin 4', 53.341938, -6.214116),
    "Dublin_St.Anne'sPark": ('EPA-52', "St. Anne's Park, Dublin 5", 53.372904, -6.179390),
    "Dublin_St.John'sRoad": ('EPA-57', "St. John's Road, Kilmainham, Dublin 8", 53.345806, -6.294603),
    'Longford_LongfordTown': ('EPA-43', 'Longford Town', 53.725554, -7.791275),
    'Mayo_Claremorris': ('EPA-103', 'Claremorris, Co. Mayo', 53.686607, -9.013405),
    'Roscommon_RoscommonTown': ('EPA-53', 'Roscommon Town', 53.629979, -8.194658),
    "Waterford_Browne'sRd": ('EPA-59', "Paddy Browne's Road, Waterford", 52.246975, -7.141646),
    'Wexford_Enniscorthy': ('EPA-24', 'Enniscorthy, Co. Wexford', 52.500490, -6.570340),
    'Wicklow_Bray': ('EPA-13', 'Bray, Co. Wicklow', 53.187251, -6.121964),
}


def station_of(fn):
    """Station key from the file name. The year is taken from the dates inside the file: some names are wrong
    (D059ECDublin_Marino_PM25_2015_day.xlsx holds 2016) or have no year (Cork_OldStationRoad_PM25_ugm3_day.xlsx)."""
    m = re.match(r"(.+?)_PM2\.?5_", os.path.basename(fn))
    return (m.group(1), None) if m else (None, None)


def read_any(fn):
    ext = fn.lower().rsplit('.', 1)[-1]
    if ext in ('xlsx', 'xls'):
        sheets = pd.read_excel(fn, sheet_name=None, header=None)
        return max(sheets.values(), key=lambda d: d.size)
    with open(fn, 'rb') as fh:
        raw = fh.read().decode('latin-1')
    sep = '\t' if raw.count('\t') > raw.count(',') else (';' if raw.count(';') > raw.count(',') else ',')
    from io import StringIO
    # data rows can end with a trailing separator, so allow more fields than the header has
    return pd.read_csv(StringIO(raw), sep=sep, header=None, names=range(6), engine='python')


def series(df, year=None):
    """Find the date column and the PM2.5 column; return (year, Series of values indexed by timestamp).
    The year is the one most of the dates fall in."""
    best = None
    for c in df.columns:
        t = pd.to_datetime(df[c], errors='coerce', dayfirst=True)
        if year is None and t.notna().sum() > 20:
            yy = int(t.dt.year.mode().iloc[0])
        else:
            yy = year
        ok = t.notna() & (t.dt.year == yy)
        if ok.sum() > 20 and (best is None or ok.sum() > best[1]):
            best = (c, ok.sum(), t, yy)
    if best is None:
        return None, None
    dc, _, t, year = best
    # a separate time column (hourly files) is added to the date
    vals = None
    for c in df.columns:
        if c == dc:
            continue
        v = pd.to_numeric(df[c], errors='coerce')
        good = v.notna() & t.notna()
        if good.sum() > 20 and v[good].between(-5, 1000).mean() > .95 and v[good].median() > 0.3:
            if vals is None or good.sum() > vals[1]:
                vals = (c, good.sum(), v)
    if vals is None:
        return year, None
    s = pd.Series(vals[2].values, index=t.values)
    s = s[s.index.notna()]
    s = s[(s.index.year == year) & s.notna() & (s >= 0)]
    return year, s


def main():
    d = sys.argv[1]
    rows, skipped = [], []
    for fn in sorted(glob.glob(os.path.join(d, '*'))):
        if os.path.basename(fn).startswith('_'):
            continue
        key, _ = station_of(fn)
        if key not in STATIONS:
            skipped.append((os.path.basename(fn), 'station not in the list'))
            continue
        try:
            y, s = series(read_any(fn))
        except Exception as e:
            skipped.append((os.path.basename(fn), f'unreadable: {e}'))
            continue
        if s is None or len(s) < 20:
            skipped.append((os.path.basename(fn), 'no date / value columns found'))
            continue
        per_day = s.groupby(s.index.normalize()).agg(['mean', 'count'])
        hourly = per_day['count'].median() > 3
        days = per_day[per_day['count'] >= 18] if hourly else per_day
        ndays = 366 if pd.Timestamp(y, 12, 31).dayofyear == 366 else 365
        code, name, la, lo = STATIONS[key]
        rows.append(dict(code=code, name=name, lat=la, lon=lo, k='pm', year=y, mean=round(float(days['mean'].mean()), 2),
                         coverage=round(100 * len(days) / ndays, 1), file=os.path.basename(fn), res='hourly' if hourly else 'daily'))
    out = pd.DataFrame(rows).sort_values(['code', 'year'])
    # one value per station-year: the file with the best coverage
    out = out.sort_values('coverage').drop_duplicates(['code', 'year'], keep='last').sort_values(['code', 'year'])
    out.to_csv('/home/claude/dl/ie_safer_yearly.csv', index=False)
    print(out.to_string(index=False))
    print(f'{len(out)} station-years from {out.code.nunique()} stations; {len(skipped)} files skipped')
    for s in skipped:
        print('  skipped', *s)


if __name__ == '__main__':
    main()
