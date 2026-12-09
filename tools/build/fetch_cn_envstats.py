"""China environment statistics (National Bureau of Statistics, 环境统计资料 / "Environmental statistics", data years
2003-2014), table "主要城市空气质量指标" (Ambient Air Quality in Major Cities) and its continuation pages (续表).

Up to 2012 the table gives the yearly mean PM10, SO2 and NO2 of the provincial capitals and other key cities in mg/m3
(GB 3095-1996 network); from 2013 the cities of the new network (74 in 2013-14) with SO2, NO2, PM10, CO, O3 and PM2.5 in
µg/m3. Column order and units are read from each table's header.

    python3 fetch_cn_envstats.py  ->  data/cn/envstats_cities.csv  (year, city, pm10, so2, no2, pm25 in µg/m3 as published)
Gases are as published (0 deg C reference); ea_yearbook_st.py converts them.
"""
import csv, html, os, re, sys, time, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'cn', 'envstats_cities.csv')
B = 'https://www.stats.gov.cn/zt_18555/ztsj/hjtjzl'
UA = {'User-Agent': 'Mozilla/5.0 (airatlas.cc build)'}


def get(u, tries=3):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode('utf-8', 'replace')
        except Exception:
            time.sleep(2 + 3 * k)
    return None


def table_links(year):
    out = []
    for n in [''] + [f'_{i}' for i in range(1, 25)]:
        t = get(f'{B}/{year}/index{n}.html')
        if not t: break
        for href, title in re.findall(r'href="([^"]+)"[^>]*>\s*([^<]*主要城市空气质量[^<]*)<', t):
            u = href if href.startswith('http') else (f'{B}/{year}/' + href.lstrip('./'))
            if u not in [x[0] for x in out]: out.append((u, title.strip()))
        if out and '空气质量' not in t and len(out) >= 1 and n: pass
    return out


COLS = {'二氧化硫': 'so2', '二氧化氮': 'no2', '可吸入颗粒': 'pm10', '细颗粒物': 'pm25', '一氧化碳': 'co', '臭氧': 'o3', '空气质量': 'days'}


def parse(t, prev=None):
    rows = []; order = None; fallback = prev
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S | re.I):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).replace('\xa0', ' ').strip() for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]
        c = [x for x in c if x]
        if not c: continue
        if order is None and any(k in ''.join(c) for k in COLS):
            order = [v for x in c for k, v in COLS.items() if x.startswith(k)]
            continue
        if order is None and fallback and len(c) >= 3 and re.match(r"^[A-Z][A-Za-z' \-\.]+$", c[1] if len(c) > 1 else ''): order = fallback
        if order and len(c) >= 3 and re.match(r"^[A-Z][A-Za-z' \-\.]+$", c[1] if len(c) > 1 else ''):
            nums = c[2:]
            try: vals = [float(x) for x in nums[:len(order)]]
            except ValueError: continue
            rec = dict(zip(order, vals)); rows.append((c[1].replace(' ', ''), rec))
    return order, rows


def main():
    out = []
    for year in range(2003, 2015):
        links = table_links(year); n0 = len(out); last = None
        for u, title in links:
            m = re.search(r'\((\d{4})年\)', title); y = int(m.group(1)) if m else year
            t = get(u)
            if not t: continue
            order, rows = parse(t, last); last = order or last
            if y <= 2012:   # old tables are always PM10, SO2, NO2 (then days); some headers are misread, so re-read in that order
                rows = [(cty, dict(zip(['pm10', 'so2', 'no2'], [v for k, v in sorted(rec.items(), key=lambda kv: order.index(kv[0]))][:3]))) for cty, rec in rows]
            for city, rec in rows:
                g = {k: rec.get(k) for k in ('pm10', 'so2', 'no2', 'pm25')}
                if any(v is not None and v < 1.5 for v in (g['pm10'], g['so2'], g['no2'])):   # mg/m3 (to 2012)
                    g = {k: (round(v * 1000) if v is not None else None) for k, v in g.items()}
                out.append((y, city, g['pm10'], g['so2'], g['no2'], g['pm25']))
        print(year, len(links), 'pages', len(out) - n0, 'city rows', flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    seen = set(); rows = []
    for r in out:
        if (r[0], r[1]) in seen: continue
        seen.add((r[0], r[1])); rows.append(r)
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['year', 'city', 'pm10', 'so2', 'no2', 'pm25']); w.writerows(rows)
    print(len(rows), 'rows ->', OUT)


if __name__ == '__main__':
    main()
