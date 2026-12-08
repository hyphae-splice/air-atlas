"""EPA Ireland archives -> yearly means for add_ie.py, in the fetch_ie.py layout (code, name, lat, lon, k, year, mean,
coverage), plus a report of what each archive covers and where years are missing.

Inputs (unzipped by hand from the site owner's downloads, __MACOSX copies and "... copy" duplicates ignored):
  dl/ie_safer/pm10/    SAFER-Data PM10 archive, one file per station and year (.txt/.xls/.xlsx), daily or hourly, µg/m³
  dl/ie_safer/nox/     SAFER-Data NOx archive, hourly NOx / NO / NO2 in ppb or µg/m³; NO2 is kept (ppb x 1.91, 20 °C)
  dl/ie_safer/annual/  the EPA's validated national files for 2020-2025 (one workbook a year, a sheet per pollutant,
                       a column per station: PM2.5 and PM10 daily, NO2 hourly)
Station locations: exact for current EPA stations (dl/ie_yearly.csv from fetch_ie.py, and ie_safer_yearly.STATIONS),
otherwise geocoded from the place name (GeoNames IE, CC BY 4.0, then OpenStreetMap Nominatim, cached in
dl/ie_safer/geocode.json), then snapped to a known station within 1.5 km so the archive continues that station.
Coverage: share of the year's days with a value (hourly data: days with >= 18 hours).

    python3 tools/build/ie_archive_yearly.py   ->  dl/ie_archive_yearly.csv, dl/ie_archive_report.txt
Source: Environmental Protection Agency (Ireland). Conditions: cite the EPA; tell the original authors of any
published use."""
import glob, json, math, os, re, sys, time, warnings
from collections import defaultdict
import numpy as np, pandas as pd, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie_safer_yearly import STATIONS, read_any, series
warnings.filterwarnings('ignore')

DL = '/home/claude/dl'; D = f'{DL}/ie_safer'
GEO = f'{D}/geocode.json'; geo = json.load(open(GEO)) if os.path.exists(GEO) else {}
H = {'user-agent': 'airatlas.cc air quality atlas (+https://airatlas.cc)'}

def norm(s):
    s = re.sub(r'[^a-z]', '', s.lower().replace('&', 'and'))
    for x, y in (('street', 'st'), ('road', 'rd'), ('park', 'pk')): s = s.replace(x, y)
    return s
FIX = {'ballyfermott': 'ballyfermot', 'killkitt': 'kilkitt', 'dunlaoighre': 'dunlaoghaire', 'winetavern': 'winetavernst',
       'rathminesgrav': 'rathmines', 'carnsore': 'carnsorepoint', 'emo': 'emocourt', 'ennistown': 'ennis', 'stjohnsrdwest': 'stjohnsrd',
       'shannontown': 'shannon', 'citypaddybrownesrd': 'paddybrownesrd', 'cobhcarrig': 'carrignafoy'}
# sites the archives name by an abbreviation or a building: (Nominatim query, GeoNames fallback within the county)
ALIAS = {'hp': 'HeathertonPark', 'pp': 'PeoplesPark', 'rahoon': 'RahoonRoad', 'rahoonrd': 'RahoonRoad'}   # same station, other name
MANUAL = {'daa': ('Dublin Airport, Ireland', 'dublinairport'),
          'uccdistilleryfields': ('North Mall, Cork', 'cork'), 'carrignafoy': ('Carrignafoy, Cobh', 'cobh'),
          'clonskeaghrdrichview': ('Richview, Clonskeagh, Dublin', 'clonskeagh'), 'paddybrownesrd': ("Paddy Browne's Road, Waterford", 'waterford')}
COUNTIES = {'carlow', 'cavan', 'clare', 'cork', 'donegal', 'dublin', 'galway', 'kerry', 'kildare', 'kilkenny', 'laois', 'leitrim', 'limerick', 'longford',
            'louth', 'mayo', 'meath', 'monaghan', 'offaly', 'roscommon', 'sligo', 'tipperary', 'waterford', 'westmeath', 'wexford', 'wicklow'}

# exact locations: EPA stations on airquality.ie, and the PM2.5 archive's list
EX = {}
if os.path.exists(f'{DL}/ie_yearly.csv'):
    for r in pd.read_csv(f'{DL}/ie_yearly.csv').drop_duplicates('code').itertuples():
        nm = re.sub(r'^Station \d+\s*|\([^)]*\)\s*', '', r.name).strip(); EX[r.code] = (nm, r.lat, r.lon)
for key, (code, nm, la, lo) in STATIONS.items(): EX.setdefault(code, (nm, la, lo))
EXN = [(code, norm(nm), nm, la, lo) for code, (nm, la, lo) in EX.items()]

# known station positions (any pollutant) from the station files before the Irish additions, for snapping
KNOWN = []
for k in ('pm', 'pm10', 'no2', 'so2'):
    p = f'{DL}/st_pre_openaq_before_ie/{k}.json'
    if os.path.exists(p):
        for s in json.load(open(p))['s']:
            if 51.2 < s[0] < 55.6 and -10.8 < s[1] < -5.3: KNOWN.append((s[0], s[1]))
KNOWN = np.array(sorted(set(KNOWN)))

def km(a, b, c, d): return 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(c - a) / 2) ** 2 + math.cos(math.radians(a)) * math.cos(math.radians(c)) * math.sin(math.radians(d - b) / 2) ** 2))

GN = None
def geonames(q, near=None, county=False):
    """Best GeoNames match for a place name: populated places first, then by population; with near=(lat, lon) only
    places within 60 km of it count (the county's centre). county=True looks up a county (ADM1/ADM2)."""
    global GN
    if GN is None:
        GN = defaultdict(list)
        for line in open(f'{DL}/geonames/IE.txt', encoding='utf8'):
            f = line.split('\t')
            for n in {f[1], f[2]}: GN[norm(n)].append((f[6], f[7], int(f[14] or 0), float(f[4]), float(f[5])))
    c = GN.get(norm(q), [])
    if county: c = [x for x in c if x[1].startswith('ADM')]
    if near: c = [x for x in c if km(x[3], x[4], *near) < 60]
    if not c: return None
    c = sorted(c, key=lambda t: (t[0] != 'P', -t[2])); return c[0][3], c[0][4]


def nominatim(q):
    if q in geo: return geo[q]
    time.sleep(1.1)
    try:
        r = requests.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format': 'json', 'limit': 1, 'countrycodes': 'ie'}, headers=H, timeout=30).json()
        geo[q] = [float(r[0]['lat']), float(r[0]['lon'])] if r else None
    except Exception:
        geo[q] = None
    json.dump(geo, open(GEO, 'w'), indent=0); return geo[q]

LOC = {}
def locate(raw):
    """raw: a station name from a file name ('Dublin_Rathmines') or an annual-file column ('Dublin Ballyfermot')."""
    if raw in LOC: return LOC[raw]
    parts = list(dict.fromkeys(p for p in re.split(r'[_\s,]+', raw.strip()) if p and p.lower() != 'city'))
    words = [{'laoise': 'laois', 'wetmeath': 'westmeath'}.get(norm(p), norm(p)) for p in parts]
    county = next((w for w in words if w in COUNTIES), None)
    site = ''.join(w for w in words if w not in COUNTIES and w) or (county or '')
    site = FIX.get(site, site)
    if site in ALIAS and norm(raw) != norm((county or '') + ALIAS[site]):
        LOC[raw] = locate(f'{(county or "").title()}_{ALIAS[site]}'); return LOC[raw]
    res = None
    if site and len(site) > 3:   # an exact EPA station whose name contains the site
        m = [(code, nm, la, lo) for code, n, nm, la, lo in EXN if (site in n and 'co' + site not in n) or (len(n) > 4 and n in site)]
        if county: m = [x for x in m if county in norm(x[1])] or m
        if len(m) >= 1: code, nm, la, lo = m[0]; res = (code, nm, la, lo, 'exact')
    if res is None and site in MANUAL:
        q, alt = MANUAL[site]; ll = nominatim(q) or geonames(alt)
        if ll: res = ('SAFER-' + site.upper()[:14], q.replace(', Ireland', ''), float(ll[0]), float(ll[1]), 'geocoded by hand-set name')
    if res is None and site:
        label = ' '.join(re.sub(r'([a-z])([A-Z])', r'\1 \2', p) for p in parts if norm(p) not in COUNTIES and norm(p) not in ('laoise', 'wetmeath'))
        cc = geonames('County ' + county.title(), county=True) if county else None
        ll = nominatim(f'{label}, County {county.title()}, Ireland' if county else f'{label}, Ireland')
        if ll and cc and km(ll[0], ll[1], *cc) > 70: ll = None             # landed in another county
        if ll is None: ll = geonames(site, near=cc)
        if ll is not None:
            la, lo = ll; how = 'geocoded'
            if len(KNOWN):
                d = [km(la, lo, a, b) for a, b in KNOWN]; j = int(np.argmin(d))
                if d[j] < 1.0: la, lo = KNOWN[j]; how = f'snapped {d[j]:.1f} km'
            if not label: label = f'{county.title()} town'; county = None
            name = f'{label}, Dublin' if county == 'dublin' else f'{label}, Co. {county.title()}' if county else label
            res = ('SAFER-' + re.sub(r'[^A-Z0-9]', '', site.upper())[:14], name, float(la), float(lo), how)
    LOC[raw] = res; return res

UNITCHK = []
def col_series(fn, pat):
    """One pollutant column of an archive file; (year, Series in µg/m³). Layout: Date, optional Time/Hour (0-23, 1-24
    or HH:MM), then pollutant columns in any order, with the unit in the header or the row under it. NO2 in ppb x 1.91."""
    if fn.lower().endswith('.txt'):
        rows = [re.split(r'[\t ]+', l.strip()) for l in open(fn, encoding='latin-1') if l.strip()]
        df = pd.DataFrame(rows)
    else:
        df = read_any(fn)
    df.columns = range(df.shape[1])
    hr = col = None
    for r in range(min(6, len(df))):
        for c in range(df.shape[1]):
            if re.match(r'^\s*' + pat + r'(\b|\(|_|$)', str(df.iat[r, c]), re.I): hr, col = r, c; break
        if col is not None: break
    if col is None: return None, None
    unit = str(df.iat[hr, col]) + ' ' + (str(df.iat[hr + 1, col]) if hr + 1 < len(df) else '')
    f = 1.0
    if pat.startswith('NO2') and not re.search(r'ug|µg', unit, re.I):
        f = 1.0 if (not re.search(r'ppb', unit, re.I) and re.search(r'ug', os.path.basename(fn), re.I)) else 1.91
    data = df.iloc[hr + 1:]
    if pat.startswith('NO2'):
        # some files label NO2 'ppb' when it is in µg/m³ (and the reverse); NOx = NO + NO2 in ppb tells which it is
        hdr = [str(df.iat[hr, c]).strip().lower() for c in range(df.shape[1])]
        cno = next((c for c, h in enumerate(hdr) if re.match(r'^no(\b|\(|$)', h) and not h.startswith('no2')), None)
        cnx = next((c for c, h in enumerate(hdr) if h.startswith('nox')), None)
        nx_unit = (hdr[cnx] + ' ' + str(df.iat[hr + 1, cnx]) if cnx is not None and hr + 1 < len(df) else '').lower()
        if cno is not None and cnx is not None and 'ppb' in nx_unit:
            no, nx, n2 = (pd.to_numeric(data[c], errors='coerce') for c in (cno, cnx, col))
            okk = no.notna() & nx.notna() & n2.notna() & (nx > 10)
            if okk.sum() > 200:
                e_ppb = ((no + n2 - nx).abs() / nx)[okk].median(); e_ug = ((no + n2 / 1.91 - nx).abs() / nx)[okk].median()
                if min(e_ppb, e_ug) < .15: f = 1.91 if e_ppb < e_ug else 1.0
                UNITCHK.append((os.path.basename(fn), 'ppb' if f == 1.91 else 'ug/m3', round(float(e_ppb), 3), round(float(e_ug), 3)))
    d0 = data[0]
    t = pd.to_datetime(d0, format='%d-%b-%y', errors='coerce') if fn.lower().endswith('.txt') else pd.to_datetime(d0, errors='coerce')
    if t.isna().mean() > .5: t = pd.to_datetime(d0, errors='coerce', dayfirst=True)
    if df.shape[1] > 1 and col != 1 and re.match(r'^\s*(time|hour|hr)', str(df.iat[hr, 1]), re.I):
        h = data[1]; hn = pd.to_numeric(h, errors='coerce')
        if hn.notna().mean() > .5:
            t = t.dt.normalize() + pd.to_timedelta(hn.fillna(0) - (1 if hn.max() == 24 else 0), unit='h')
        else:
            hh = pd.to_numeric(h.astype(str).str.extract(r'(\d{1,2}):')[0], errors='coerce')
            t = t.dt.normalize() + pd.to_timedelta(hh.fillna(0), unit='h')
    v = pd.to_numeric(data[col], errors='coerce')
    ok = t.notna() & v.notna() & (v >= -2) & (v < 2000)
    if ok.sum() < 20: return None, None
    y = int(t[ok].dt.year.mode().iloc[0])       # main year; readings in other years are kept and pooled by date
    return y, pd.Series((v[ok] * f).values, index=t[ok].values)

def yearly(s, y):
    per_day = s.groupby(s.index.normalize()).agg(['mean', 'count'])
    hourly = per_day['count'].median() > 3
    days = per_day[per_day['count'] >= 18] if hourly else per_day
    nd = 366 if y % 4 == 0 else 365
    return float(days['mean'].mean()), 100 * len(days) / nd

rows, skipped, relabel = [], [], []
POOL, META, FILES = defaultdict(list), {}, defaultdict(list)
for k, sub in (('pm10', 'pm10'), ('no2', 'nox')):
    for fn in sorted(glob.glob(f'{D}/{sub}/**/*', recursive=True)):
        b = os.path.basename(fn)
        if os.path.isdir(fn) or b.startswith('._') or ' copy' in b: continue
        b2 = re.sub(r'^[0-9A-F]{6}(?=[A-Z][a-z])', '', b)              # 2017-2019 files carry a 6-character ID prefix
        m = re.match(r'(.+?)_?(PM10|PM2\.?5|NOx|NO2)(?=[_ .])', b2, re.I) or re.match(r'(.+?)_(?:19|20)\d\d', b2) or re.match(r'([A-Za-z]+?)(NOx|NO2)', b2)
        if not m: skipped.append((b, 'no station in name')); continue
        if k == 'pm10' and re.search(r'PM2\.?5', b2, re.I): continue
        loc = locate(m.group(1))
        if not loc: skipped.append((b, f'station {m.group(1)!r} not located')); continue
        try:
            fy = re.search(r'(?:19|20)\d\d', b2); fy = int(fy.group(0)) if fy else None
            y, s = col_series(fn, 'NO2' if k == 'no2' else 'PM10')
            if s is None and k == 'pm10' and not fn.lower().endswith('.txt'): y, s = series(read_any(fn))
            if s is not None and fy and y != fy: relabel.append((b, y))
        except Exception as e:
            skipped.append((b, f'unreadable: {str(e)[:60]}')); continue
        if s is None or len(s) < 20: skipped.append((b, 'no date / value columns')); continue
        POOL[(loc[0], k)].append(s); META[(loc[0], k)] = loc; FILES[(loc[0], k)].append(b)
# a station's files are pooled by date (some files run into the next year, a few carry the wrong year in their name),
# then each calendar year is averaged
for (code, k), ss in POOL.items():
    a = pd.concat(ss); a = a[~a.index.duplicated()].sort_index()
    _, name, la, lo, how = META[(code, k)]
    for y, g in a.groupby(a.index.year):
        if len(g) < 20: continue
        mean, cov = yearly(g, y)
        rows.append(dict(code=code, name=name, lat=la, lon=lo, k=k, year=int(y), mean=round(mean, 2), coverage=round(cov, 1), file=f'{len(FILES[(code, k)])} files', src='SAFER', how=how))

# the validated national files, 2020-2025
SHEET = {'pm': r'^PM2\.5(\s*daily)?\s*$', 'pm10': r'^PM10\s*$', 'no2': r'^NO2\s*$'}
for fn in sorted(glob.glob(f'{D}/annual/*.xlsx')):
    b = os.path.basename(fn); xl = pd.ExcelFile(fn)
    for k, pat in SHEET.items():
        sh = [n for n in xl.sheet_names if re.match(pat, n.strip(), re.I)]
        if k == 'pm' and len(sh) > 1: sh = [n for n in sh if 'daily' in n.lower()] or sh
        if not sh: continue
        if k == 'no2' and b.startswith('2021'):
            # the 2021 workbook's NO2 sheet ('Daily') holds what look like daily maximum hourly values: every station is
            # 1.5-2x its 2020 and 2022 means and NO2 exceeds NOx on some days; EEA's 2021 copy follows the trend
            skipped.append((f'{b}:NO2', 'daily maxima, not means (left out)')); continue
        df = xl.parse(sh[0], header=None)
        hr = next(r for r in range(6) if str(df.iat[r, 0]).strip().lower() == 'date')
        names = df.iloc[hr]; data = df.iloc[hr + 1:]
        t = pd.to_datetime(data.iloc[:, 0], errors='coerce')
        first = 2 if str(names.iloc[1]).strip().lower() in ('time', 'hour') else 1
        if first == 2: t = t.dt.normalize() + pd.to_timedelta(pd.to_numeric(data.iloc[:, 1], errors='coerce').fillna(0) - 1, unit='h')
        y = int(t.dt.year.mode().iloc[0])
        for c in range(first, df.shape[1]):
            nm = str(names.iloc[c]).strip()
            if not nm or nm == 'nan': continue
            v = pd.to_numeric(data.iloc[:, c], errors='coerce'); ok = t.notna() & v.notna() & (t.dt.year == y) & (v >= -2)
            if ok.sum() < 20: continue
            if re.match(r'^[\d.\-]+$', nm): continue                     # summary columns
            nm = re.sub(r'^MTU\b', 'Cork Bishopstown ', nm.replace('_', ' '))
            m2 = re.search(r'\(([A-Za-z ]+)\)', nm)
            clean = m2.group(1) if m2 and re.search(r'trailer|fidas|cit', nm, re.I) and not re.search(r'cit', m2.group(1), re.I) else nm
            clean = re.sub(r'\b(LECKEL|BAM|FIDAS|SWAM|TEOM|PM10|PM2\.5|MTU|Trailer\s*\d*|and)\b|&|\(CIT\)', ' ', clean, flags=re.I).strip()
            loc = locate(clean)
            if not loc: skipped.append((f'{b}:{sh[0]}:{nm}', 'not located')); continue
            mean, cov = yearly(pd.Series(v[ok].values, index=t[ok].values), y)
            code, name, la, lo, how = loc
            rows.append(dict(code=code, name=name, lat=la, lon=lo, k=k, year=y, mean=round(mean, 2), coverage=round(cov, 1), file=f'{b}:{nm}', src='validated', how=how))

out = pd.DataFrame(rows)
# step check on the archives: a year more than 1.7x above or below the median of the same station's other years within
# +-4 years (at least 3 of them, >= 75 % coverage) and more than 10 µg/m³ from it is left out (2020 exempt: lockdowns) (instrument faults, site changes; e.g. Coleraine Street
# NO2 2002-03 at 68-70 µg/m³ between 18 and 31)
drop = []
good = out[(out.coverage >= 75) & (out.src == 'SAFER')]   # the old archives only
for (code, k), g in good.groupby(['code', 'k']):
    v = dict(zip(g.year, g['mean']))
    for y, m in v.items():
        nb = [v[x] for x in v if x != y and abs(x - y) <= 4]
        if len(nb) >= 3:
            med = float(np.median(nb))
            if y != 2020 and abs(m - med) > 10 and (m > 1.7 * med or m < med / 1.7): drop.append((code, k, y, m, round(med, 1)))   # 2020: lockdowns
if drop:
    key = {(c, k, y) for c, k, y, _, _ in drop}
    out = out[[(c, k, y) not in key for c, k, y in zip(out.code, out.k, out.year)]]
out = out.sort_values(['src', 'coverage'], ascending=[True, True]).drop_duplicates(['code', 'k', 'year'], keep='last')   # 'validated' sorts after 'SAFER'
out = out.sort_values(['k', 'code', 'year'])
out.to_csv(f'{DL}/ie_archive_yearly.csv', index=False)

# report: coverage, and years missing inside each station's run (possible missing files)
rep = [f'{len(out)} station-years ({(out.coverage >= 75).sum()} with >= 75 % coverage) from {out.code.nunique()} stations', '']
for (k, src), g in out.groupby(['k', 'src']):
    rep.append(f'{k} {src}: {len(g)} station-years, {g.code.nunique()} stations, {g.year.min()}-{g.year.max()}')
rep.append('\nYears missing inside a station run (SAFER archives) - files that may not have been downloaded:')
for (k, code), g in out[out.src == 'SAFER'].groupby(['k', 'code']):
    ys = sorted(g.year); gaps = [y for y in range(ys[0], ys[-1] + 1) if y not in ys and not (k in ('pm10', 'no2') and y >= 2020)]
    if gaps: rep.append(f'  {k} {g.name.iloc[0]} ({code}): has {ys[0]}-{ys[-1]}, missing {gaps}')
rep.append('\nFiles whose dates are mostly in another year than their name says (kept, by date):')
rep += [f'  {a}: mostly {b}' for a, b in relabel]
lab = [u for u in UNITCHK if (u[1] == 'ppb') != bool(re.search(r'ppb', u[0], re.I) or not re.search(r'ug', u[0], re.I))]
rep.append(f'\n{len(drop)} station-years left out by the step check (value vs median of the station\'s years within 4 years):')
rep += [f'  {k} {c} {y}: {m} vs {med}' for c, k, y, m, med in drop]
rep.append(f'\nNO2 units checked against NOx = NO + NO2 in {len(UNITCHK)} files; NO2 found in µg/m³ despite a ppb label, or the reverse:')
rep += [f'  {a}: {b} (error if ppb {c}, if µg/m³ {d})' for a, b, c, d in UNITCHK if b == 'ug/m3' and not re.search(r'ug', a, re.I)]
rep.append('\nLocations:')
for raw, l in sorted(LOC.items(), key=lambda x: str(x[1])):
    rep.append(f'  {raw!r} -> {l}')
rep.append(f'\n{len(skipped)} files skipped:')
rep += [f'  {a}: {b}' for a, b in skipped]
open(f'{DL}/ie_archive_report.txt', 'w').write('\n'.join(rep))
print('\n'.join(rep[:12]))
