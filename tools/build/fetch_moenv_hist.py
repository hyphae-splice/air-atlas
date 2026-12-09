"""Taiwan's monitoring archive (Ministry of Environment, airtw.moenv.gov.tw "歷年監測資料") -> yearly means per station.

The page lists, per year, a "全年逐時資料 / 全部" file (all stations, every hour) on Google Drive: years 2018- by choosing
the year in the page's form, earlier years in its "歷年" list. Each zip holds files (CSV or Excel) with rows
station, date, item, then 24 hourly columns; values carrying a flag (# instrument check, * program check, x manual
check, A alarm) are invalid. Newer years are 7-Zip archives (py7zr), older ones zip. Gases are ppb (NO2 x 1.91, SO2 x 2.66 at 20 °C); PM in µg/m³.
    python3 tools/build/fetch_moenv_hist.py <year> [<year> ...] out_dir
Writes out_dir/moenv_<year>.csv: site, k, year, mean, hours, coverage (% of the year's hours). Zips are deleted once read.
Licence: Open Government Data License, version 1.0 (Taiwan)."""
import io, os, re, sys, zipfile
from collections import defaultdict
import pandas as pd, requests

U = 'https://airtw.moenv.gov.tw/CHT/Query/His_Data.aspx'
years = [int(a) for a in sys.argv[1:-1]]; out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'airatlas.cc air quality atlas (+https://airatlas.cc)'
ITEM = {'PM2.5': ('pm', 1), 'PM10': ('pm10', 1), 'NO2': ('no2', 1.91), 'SO2': ('so2', 2.66)}

def links():
    h = S.get(U, timeout=60).text; L = {}
    form = lambda h: dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', h))
    opts = re.findall(r'<option[^>]*value="(\d{4})"[^>]*>([^<]+)</option>', h)
    for v, label in opts:
        f = form(h); f.update({'ctl00$CPH_Content$ddlQYear': v, 'ctl00$CPH_Content$btnQuery': '查詢'})
        r = S.post(U, data=f, timeout=90).text
        for y, link in re.findall(r"<tr><td>(\d{4})</td><td>全年逐時資料</td><td>全部</td><td><a[^>]*href='(https://drive\.google\.com/file/d/[^/']+)", r):
            L[int(y)] = link
        m = re.findall(r"<tr><td>全年逐時資料</td><td>全部</td><td><a[^>]*href='(https://drive\.google\.com/file/d/[^/']+)", r)
        if m and label.strip().isdigit(): L[int(label)] = m[0]
    return L

def rows_of(name, b):
    if name.lower().endswith('.csv'):
        for enc in ('utf-8-sig', 'big5', 'cp950'):
            try: t = b.decode(enc); break
            except UnicodeDecodeError: continue
        return pd.read_csv(io.StringIO(t), header=0, dtype=str)
    return pd.read_excel(io.BytesIO(b), header=0, dtype=str)

L = links(); print('links for', sorted(L), flush=True)
import gdown
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o3peak import mda8, Peak
for y in years:
    if y not in L: print(y, 'no file'); continue
    zp = f'{out}/{y}.zip'; fid = L[y].rsplit('/', 1)[1]
    if not os.path.exists(zp): gdown.download(id=fid, output=zp, quiet=True)
    acc = defaultdict(lambda: [0.0, 0]); PK = Peak()   # ozone peak-season MDA8 (o3peak.py), ppb x 1.995 = µg/m³ at 20 °C
    def take(df):
        df.columns = [str(c).strip() for c in df.columns]
        hc = [i for i, c in enumerate(df.columns) if re.fullmatch(r'\d{1,2}', c)]
        si = next(i for i, c in enumerate(df.columns) if '測站' in c); ii = next(i for i, c in enumerate(df.columns) if '測項' in c)
        di = next((i for i, c in enumerate(df.columns) if '日期' in c), None)
        for r in df.itertuples(index=False):
            it = str(r[ii]).strip()
            if it == 'O3' and di is not None and len(hc) == 24:
                m = re.search(r'\d{4}\D?(\d{1,2})\D?\d{1,2}', str(r[di]))
                if m:
                    hh = []
                    for i in hc:
                        try: x = float(r[i])
                        except (TypeError, ValueError): x = None
                        hh.append(x * 1.995 if x is not None and x >= 0 else None)
                    PK.add(str(r[si]).strip(), int(m.group(1)), mda8(hh))
            if it not in ITEM: continue
            k, f = ITEM[it]; a = acc[(str(r[si]).strip(), k)]
            for i in hc:
                try: x = float(r[i])
                except (TypeError, ValueError): continue   # flagged (#, *, x, A) or empty
                if not x >= 0: continue                    # NaN or negative
                a[0] += x * f; a[1] += 1
    def walk(z):
        for n in z.namelist():
            b = z.read(n)
            if n.lower().endswith('.zip'): walk(zipfile.ZipFile(io.BytesIO(b)))
            elif n.lower().endswith(('.csv', '.xls', '.xlsx')):
                try: take(rows_of(n, b))
                except Exception as e: print(y, n, 'unreadable', str(e)[:80], flush=True)
    if open(zp, 'rb').read(2) == b"7z":                 # newer years come as 7-Zip archives
        import py7zr, tempfile
        with tempfile.TemporaryDirectory(dir=out) as td:
            with py7zr.SevenZipFile(zp) as z7: z7.extractall(td)
            for root, _, fs in os.walk(td):
                for n in fs:
                    b = open(os.path.join(root, n), 'rb').read()
                    if n.lower().endswith('.zip'): walk(zipfile.ZipFile(io.BytesIO(b)))
                    elif n.lower().endswith(('.csv', '.xls', '.xlsx')):
                        try: take(rows_of(n, b))
                        except Exception as e: print(y, n, 'unreadable', str(e)[:80], flush=True)
    else:
        walk(zipfile.ZipFile(zp))
    nh = (366 if y % 4 == 0 else 365) * 24
    rows_ = [dict(site=s, k=k, year=y, mean=round(t / n, 2), hours=n, coverage=round(100 * n / nh, 1)) for (s, k), (t, n) in sorted(acc.items()) if n]
    rows_ += [dict(site=s, k='o3', year=y, mean=v, hours=nd, coverage=round(100 * nd / (nh / 24), 1)) for s, (v, nd) in sorted(PK.result().items())]   # hours = valid days
    pd.DataFrame(rows_).to_csv(f'{out}/moenv_{y}.csv', index=False)
    os.remove(zp); print(y, 'done', len({s for s, _ in acc}), 'stations', flush=True)
