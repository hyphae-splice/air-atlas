"""Ireland: hourly readings of the EPA's national stations from airquality.ie (EPA-* codes only; AQG-*, TNO*, FIDAS-*
and K-* are local / low-cost monitors and are skipped), six months per request, reduced to yearly means with >= 75 %
time coverage. Station coordinates come from each station's page. Output: dl/ie_yearly.csv
(code, name, lat, lon, k, year, mean, coverage). Polite: 2 requests at a time."""
import requests, re, json, time, calendar, csv, os
from concurrent.futures import ThreadPoolExecutor
B = 'https://airquality.ie'; OUT = '/home/claude/dl/ie_yearly.csv'; YEARS = range(2022, 2026)
S = requests.Session(); S.headers['User-Agent'] = 'airmaps.earth research (annual means for an air-pollution map)'
BAD = []
def get(url):
    for t in range(4):
        try:
            r = requests.get(url, timeout=(20, 120), headers=S.headers)
            if r.status_code == 200: return r.text
            BAD.append(r.status_code)
        except Exception as e: BAD.append(type(e).__name__)
        time.sleep(10 * (t + 1))
    return ''
home = get(B + '/stations'); codes = [c for c in json.loads(re.search(r'"monitors":(\[[^\]]*\])', home).group(1)) if re.fullmatch(r'EPA-\d+', c)]
print(len(codes), 'EPA stations', flush=True)
def info(c):
    s = get(f'{B}/station/{c}'); name = re.search(r'<title>([^<|]+)', s)
    v = [float(x) for x in re.findall(r'(?:lat|lng|latitude|longitude)["\']?\s*[:=]\s*["\']?(-?\d+\.\d+)', s)]
    pairs = [(v[i], v[i + 1]) for i in range(0, len(v) - 1, 2) if 51 < v[i] < 56 and -11 < v[i + 1] < -5]
    pairs = [q for q in pairs if (round(q[0], 2), round(q[1], 3)) != (53.56, -7.696)]   # skip the page's map centre
    return c, (name.group(1).strip() if name else c), pairs[0] if pairs else None
with ThreadPoolExecutor(3) as ex: ST = [x for x in ex.map(info, codes) if x[2]]
print(len(ST), 'with coordinates', flush=True)
PAR = {'PM<sub>2.5</sub>': 'pm', 'PM<sub>10</sub>': 'pm10', 'NO<sub>2</sub>': 'no2', 'SO<sub>2</sub>': 'so2', 'O<sub>3</sub>': 'o3'}
MON = [(y, h) for y in YEARS for h in (1, 2)]   # half-years
def month(job):
    c, y, h = job; d0, d1 = ('1+Jan', '30+Jun') if h == 1 else ('1+Jul', '31+Dec')
    s = get(f'{B}/readings?station={c}&dateFrom={d0}+{y}&dateTo={d1}+{y}'); out = {}
    pos = [(m.start(), m.group(1)) for m in re.finditer(r"name: '([^']+)'", s)]
    for j, (p0, name) in enumerate(pos):
        k = PAR.get(name)
        if not k: continue
        chunk = s[p0:pos[j + 1][0] if j + 1 < len(pos) else len(s)]
        vals = [float(v) for v in re.findall(r'Date\.UTC\([^)]*\),\s*(-?\d+(?:\.\d+)?)', chunk)]
        sm, n = out.get(k, (0.0, 0)); out[k] = (sm + sum(v for v in vals if v >= 0), n + sum(1 for v in vals if v >= 0))
    return c, y, h, out
jobs = [(c, y, m) for c, _, _ in ST for y, m in MON]; acc = {}
from concurrent.futures import as_completed
with ThreadPoolExecutor(2) as ex:
    for i, fu in enumerate(as_completed([ex.submit(month, j) for j in jobs])):
        c, y, m, out = fu.result()
        for k, (sm, n) in out.items():
            a = acc.setdefault((c, k, y), [0.0, 0]); a[0] += sm; a[1] += n
        if i % 25 == 0: print(i, '/', len(jobs), 'refusals so far', len(BAD), BAD[-3:], flush=True)
info_ = {c: (nm, ll) for c, nm, ll in ST}
with open(OUT, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['code', 'name', 'lat', 'lon', 'k', 'year', 'mean', 'coverage'])
    for (c, k, y), (sm, n) in sorted(acc.items()):
        hrs = (366 if calendar.isleap(y) else 365) * 24
        if n: w.writerow([c, info_[c][0], info_[c][1][0], info_[c][1][1], k, y, round(sm / n, 2), round(100 * n / hrs, 1)])
print('done', flush=True)
