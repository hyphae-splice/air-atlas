"""China Statistical Yearbook (National Bureau of Statistics), table "Ambient Air Quality in Main/Major Cities":
yearly mean PM10, SO2 and NO2 for the provincial capitals and a few other large cities (about 31-35), data years 2003-2013.
These are the city averages of the official monitoring stations under the 1996 standard (GB 3095-1996), reported in mg/m3
at standard conditions (0 deg C); 2013 data (2014 edition) come from the new network.

    python3 fetch_cn_yearbook.py  ->  data/cn/yearbook_cities.csv  (year, city, pm10, so2, no2 in µg/m3 as published, ×1000)
Pages are found by trying the chapter page numbers of each edition (the table moved between chapters 11 and 12).
"""
import csv, html, os, re, sys, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'cn', 'yearbook_cities.csv')
UA = {'User-Agent': 'Mozilla/5.0 (airatlas.cc build)'}


def get(u):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
    except Exception:
        return None
    for enc in ('utf-8', 'gb18030'):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode('latin-1')


def find(ed):
    base = f'https://www.stats.gov.cn/sj/ndsj/{"yb2004-c" if ed == 2004 else ed}/html/'
    for ch in (12, 11):
        for n in range(1, 45):
            for suf in ('e', 'ae'):
                u = f'{base}L{ch}{n:02d}{suf}.htm'; t = get(u)
                if t and re.search(r'Ambient\s+Air\s+Quality\s+in\s+(Main|Major)\s+Cities', t, re.I): return u, t
    return None, None


def parse(t):
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S | re.I):
        cells = [html.unescape(re.sub(r'<[^>]+>', '', c)).replace('\xa0', ' ').strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]
        cells = [c for c in cells if c]
        if len(cells) >= 4 and re.match(r"^[A-Za-z][A-Za-z' \-\.]+$", cells[0]):
            try: v = [float(x) for x in cells[1:4]]
            except ValueError: continue
            if all(0 < x < 1.5 for x in v): rows.append((cells[0].replace(' ', '').replace('\u2019', "'"), *[round(x * 1000) for x in v]))
    return rows


def main():
    out = []
    for ed in range(2004, 2016):
        u, t = find(ed)
        if not t: print(ed, 'table not found', file=sys.stderr); continue
        m = re.search(r'\((\d{4})\)', t); yr = int(m.group(1)) if m else ed - 1
        rows = parse(t); print(ed, '->', yr, len(rows), 'cities', u, flush=True)
        out += [(yr,) + r for r in rows]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['year', 'city', 'pm10', 'so2', 'no2']); w.writerows(out)


if __name__ == '__main__':
    main()
