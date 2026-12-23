"""Latest measurements for East Asia's forecast correction (11 Dec 2026): China's national monitoring network, from
quotsoft.net's daily files (china_sites_<YYYYMMDD>.csv, copied through the day from the China National Environmental
Monitoring Centre's real-time platform; the same source as the yearly station data, fetch_quotsoft.py). Per monitor,
at the latest hour with data: the rolling 24-hour means the network itself reports (PM2.5_24h, PM10_24h, NO2_24h) and
the highest 8-hour ozone of the last 24 hours, in ug/m3, and the US AQI on EPA's averaging (as live_stations_na.py:
PM2.5 and PM10 24-hour means, ozone highest 8-hour mean, NO2 highest hour; PM2.5 breakpoints of 2024).
Hong Kong (15 Dec 2026): the Environmental Protection Department's past-24-hour feed (all stations, hourly, ug/m3;
open data, free reuse with attribution). Taiwan (15 Dec 2026, when MOENV_API_KEY is set): the Ministry of
Environment's hourly AQI history (aqx_p_488; Open Government Data License 1.0), gases from ppb. For both, the same
24-hour means are computed here from the hourly values (at least 18 of 24 hours). Roadside and traffic stations are
written with type 'traffic', which the correction leaves out (they read above the area around them).
Korea (15 Dec 2026, when AIRKOREA_API_KEY is set): AirKorea's real-time service for the whole country in one request
(getCtprvnRltmMesureDnsty, sidoName=전국, ver=1.3), which carries the network's own 24-hour PM2.5 and PM10 means;
stations are matched to data/kr/stations_airkorea.csv by province and name. 
Japan (23 Dec 2026): the nine national stations (国設局) in the Ministry of the Environment's AEROS / Soramame-kun API,
under its Public Data License 1.0 (credit, and say the data were processed). ONLY these nine: the API's terms say other
stations' data need the local governments' and NIES's agreement (docs/EAST_ASIA.md). Data are real-time and not validated. Standard library only.
Coordinates: data/cn/stations_cnemc*.csv, data/tw/stations_moenv.csv, Hong Kong below.
Writes OUT/stations_now.json: {fetched, source, stations: [[lat, lon, type, pm, pm10, no2, o3, t_end, aqi], ...]}
    python tools/live_stations_ea.py <out_dir>
"""
import time, csv, datetime as dt, io, json, os, sys, urllib.request

OUT = sys.argv[1]
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
U = 'https://quotsoft.net/air/data/china_sites_{d}.csv'
BJ = dt.timezone(dt.timedelta(hours=8))
PPB = {'NO2': 1.88, 'O3': 1.96}   # ug/m3 per ppb at 25 C

XY = {}
for f, kc in (('stations_cnemc.csv', 'station_code'), ('stations_cnemc_2.csv', 'ID')):
    for r in csv.DictReader(open(os.path.join(REPO, 'data', 'cn', f), encoding='utf-8')):
        try: XY.setdefault(r[kc].strip(), (float(r['lat']), float(r['lon'])))
        except (ValueError, KeyError): pass


def get(d):
    url = U.format(d=d.strftime('%Y%m%d')); err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'})
            return list(csv.reader(io.StringIO(urllib.request.urlopen(req, timeout=120).read().decode('utf-8-sig'))))
        except Exception as e: err = e
    print('missing', url, str(err)[:80], flush=True); return []


def china():
    today = dt.datetime.now(BJ).date()
    rows = {}   # (type, hour as Beijing datetime) -> {station: value}
    for d in (today - dt.timedelta(days=1), today):
        R = get(d)
        if not R: continue
        head = R[0]
        for r in R[1:]:
            if len(r) < 4: continue
            try: t = dt.datetime.strptime(r[0], '%Y%m%d').replace(hour=int(r[1]), tzinfo=BJ)
            except ValueError: continue
            vals = {}
            for code, x in zip(head[3:], r[3:]):
                if x not in ('', None):
                    try: vals[code] = float(x)
                    except ValueError: pass
            if vals: rows[(r[2], t)] = vals
    if not rows: print('no China files'); return []
    last = max(t for (k, t) in rows if k == 'PM2.5_24h')
    win = [last - dt.timedelta(hours=h) for h in range(24)]


    def piece(v, B, I=(0, 50, 100, 150, 200, 300, 500)):
        if v is None: return None
        for i in range(1, len(B)):
            if v <= B[i]: return I[i - 1] + (v - B[i - 1]) / (B[i] - B[i - 1]) * (I[i] - I[i - 1])
        return 500


    out = []; t_end = (last + dt.timedelta(hours=1)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z')   # hour h covers h..h+1
    for code, (la, lo) in XY.items():
        pm, pm10, no2 = (rows.get((k, last), {}).get(code) for k in ('PM2.5_24h', 'PM10_24h', 'NO2_24h'))
        o8s = [rows.get(('O3_8h', t), {}).get(code) for t in win]; o8s = [x for x in o8s if x is not None]
        n1s = [rows.get(('NO2', t), {}).get(code) for t in win]; n1s = [x for x in n1s if x is not None]
        o8 = max(o8s) if len(o8s) >= 12 else None; n1 = max(n1s) if len(n1s) >= 12 else None
        if pm is None and pm10 is None and no2 is None: continue
        if pm is not None and not (0 <= pm < 1500): pm = None
        subs = [piece(pm, (0, 9.0, 35.4, 55.4, 125.4, 225.4, 325.4)), piece(pm10, (0, 54, 154, 254, 354, 424, 604)),
                piece(None if o8 is None else o8 / PPB['O3'], (0, 54, 70, 85, 105, 200, 604)),
                piece(None if n1 is None else n1 / PPB['NO2'], (0, 53, 100, 360, 649, 1249, 2049))]
        subs = [x for x in subs if x is not None]
        out.append([round(la, 4), round(lo, 4), '', r1(pm), r1(pm10), r1(no2), r1(o8), t_end, round(max(subs)) if subs else None])
    print('China:', len(out), 'monitors, 24 hours to', last.strftime('%Y-%m-%d %H:00'), 'Beijing time'); return out


r1 = lambda x: None if x is None else round(x, 1)


def aqi(pm, pm10, o8, n1):
    """US AQI from 24-hour PM2.5 and PM10, highest 8-hour ozone and highest-hour NO2 (ug/m3), as china()"""
    B = lambda v, b: None if v is None else next((I0 + (v - b0) / (b1 - b0) * (I1 - I0) for (b0, b1, I0, I1) in
          zip(b, b[1:], (0, 50, 100, 150, 200, 300), (50, 100, 150, 200, 300, 500)) if v <= b1), 500)
    subs = [B(pm, (0, 9.0, 35.4, 55.4, 125.4, 225.4, 325.4)), B(pm10, (0, 54, 154, 254, 354, 424, 604)),
            B(None if o8 is None else o8 / PPB['O3'], (0, 54, 70, 85, 105, 200, 604)),
            B(None if n1 is None else n1 / PPB['NO2'], (0, 53, 100, 360, 649, 1249, 2049))]
    subs = [x for x in subs if x is not None]; return round(max(subs)) if subs else None


def from_hours(H, last):
    """H: {hour (aware datetime): {pm, pm10, no2, o3}} for one station -> 24-hour means, highest 8-hour ozone and
    highest-hour NO2 over the 24 hours to `last`, needing 18 of 24 hours (6 of 8 for an ozone 8-hour mean)"""
    win = [last - dt.timedelta(hours=h) for h in range(24)]
    def mean(k):
        v = [H[t][k] for t in win if t in H and H[t].get(k) is not None]; return sum(v) / len(v) if len(v) >= 18 else None
    o8 = []
    for t in win:
        v = [H[u]['o3'] for u in (t - dt.timedelta(hours=h) for h in range(8)) if u in H and H[u].get('o3') is not None]
        if len(v) >= 6: o8.append(sum(v) / len(v))
    n1 = [H[t]['no2'] for t in win if t in H and H[t].get('no2') is not None]
    return mean('pm'), mean('pm10'), mean('no2'), (max(o8) if len(o8) >= 12 else None), (max(n1) if len(n1) >= 18 else None)


def _get(url, tries=3, **kw):
    err = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'}, **kw)
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception as e: err = e
    print('missing', url.split('?')[0], str(err)[:80], flush=True); return None


HK_XY = {'CENTRAL/WESTERN': (22.2849, 114.1444), 'EASTERN': (22.2829, 114.2219), 'KWAI CHUNG': (22.3571, 114.1294),
         'KWUN TONG': (22.3134, 114.2259), 'NORTH': (22.4967, 114.1284), 'SHAM SHUI PO': (22.3302, 114.1592),
         'SHA TIN': (22.3766, 114.1847), 'SOUTHERN': (22.2475, 114.1601), 'TAI PO': (22.4510, 114.1645),
         'TAP MUN': (22.4713, 114.3608), 'TSEUNG KWAN O': (22.3177, 114.2595), 'TSUEN WAN': (22.3717, 114.1145),
         'TUEN MUN': (22.3911, 113.9767), 'TUNG CHUNG': (22.2888, 113.9437), 'YUEN LONG': (22.4453, 114.0225),
         'CAUSEWAY BAY': (22.2802, 114.1850), 'CENTRAL': (22.2819, 114.1582), 'MONG KOK': (22.3224, 114.1684)}   # as ea_hk_st.py; roadside sites last
HK_ROAD = {'CAUSEWAY BAY', 'CENTRAL', 'MONG KOK'}


def hong_kong():
    import re, email.utils
    b = _get('https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml')
    if not b: return []
    t = b.decode('utf-8'); S = {}
    for blk in re.findall(r'<PollutantConcentration>(.*?)</PollutantConcentration>', t, re.S):
        g = lambda k: (re.search(f'<{re.escape(k)}>([^<]*)</', blk) or [None, None])[1]
        name = (g('StationName') or '').strip().upper()
        try: h = email.utils.parsedate_to_datetime(g('DateTime'))
        except Exception: continue
        f = lambda k: (lambda x: float(x) if x not in (None, '', '-') else None)(g(k))
        S.setdefault(name, {})[h] = dict(pm=f('PM2.5'), pm10=f('PM10'), no2=f('NO2'), o3=f('O3'))   # hour ending at h (EPD's convention)
    out = []
    for name, H in S.items():
        if name not in HK_XY or not H: continue
        last = max(H); pm, pm10, no2, o8, n1 = from_hours(H, last)
        if pm is None and pm10 is None and no2 is None: continue
        la, lo = HK_XY[name]
        out.append([la, lo, 'traffic' if name in HK_ROAD else '', r1(pm), r1(pm10), r1(no2), r1(o8),
                    last.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z'), aqi(pm, pm10, o8, n1)])
    print('Hong Kong:', len(out), 'stations'); return out


def taiwan():
    key = os.environ.get('MOENV_API_KEY')
    if not key: print('Taiwan: no MOENV_API_KEY, skipped'); return []
    import urllib.parse
    TW = {r['siteid']: r for r in csv.DictReader(open(os.path.join(REPO, 'data', 'tw', 'stations_moenv.csv'), encoding='utf-8'))}
    recs = []
    for off in (0, 1000, 2000, 3000):   # the API returns at most 1,000 rows (~12 hours of ~84 stations), newest first
        q = urllib.parse.urlencode({'api_key': key, 'limit': 1000, 'offset': off, 'format': 'JSON', 'sort': 'datacreationdate desc'})
        b = _get('https://data.moenv.gov.tw/api/v2/aqx_p_488?' + q)
        if not b: break
        r = json.loads(b); r = r.get('records', r) if isinstance(r, dict) else r; recs += r
        if len(r) < 1000: break
    if not recs: return []
    TZ = dt.timezone(dt.timedelta(hours=8)); S = {}
    f = lambda x: (lambda v: v if v is not None and v >= 0 else None)(float(x)) if x not in (None, '', '-', 'x', 'ND') and str(x).replace('.', '', 1).lstrip('-').isdigit() else None
    for r in recs:
        try: start = dt.datetime.strptime(r['datacreationdate'], '%Y-%m-%d %H:%M').replace(tzinfo=TZ)
        except (KeyError, ValueError): continue
        no2, o3 = f(r.get('no2')), f(r.get('o3'))
        S.setdefault(r.get('siteid'), {})[start + dt.timedelta(hours=1)] = dict(pm=f(r.get('pm2.5')), pm10=f(r.get('pm10')),
            no2=None if no2 is None else no2 * PPB['NO2'], o3=None if o3 is None else o3 * PPB['O3'])   # hour ending
    out = []
    for sid, H in S.items():
        st = TW.get(sid)
        if not st or not H: continue
        last = max(H); pm, pm10, no2, o8, n1 = from_hours(H, last)
        if pm is None and pm10 is None and no2 is None: continue
        out.append([round(float(st['lat']), 4), round(float(st['lon']), 4), 'traffic' if 'traffic' in st.get('type', '') else '',
                    r1(pm), r1(pm10), r1(no2), r1(o8), last.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z'), aqi(pm, pm10, o8, n1)])
    print('Taiwan:', len(out), 'stations'); return out


def korea(resp=None):
    """resp: a parsed response, for testing without a key"""
    key = os.environ.get('AIRKOREA_API_KEY')
    if resp is None:
        if not key: print('Korea: no AIRKOREA_API_KEY, skipped'); return []
        import urllib.parse
        q = urllib.parse.urlencode({'serviceKey': key, 'returnType': 'json', 'numOfRows': 1000, 'pageNo': 1, 'sidoName': '전국', 'ver': '1.3'})
        b = _get('https://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty?' + q)
        if not b: return []
        resp = json.loads(b)
    items = resp.get('response', {}).get('body', {}).get('items', []) or []
    XYk = {}
    for r in csv.DictReader(open(os.path.join(REPO, 'data', 'kr', 'stations_airkorea.csv'), encoding='utf-8')):
        if '폐쇄' in r['name']: continue                       # closed
        try: XYk[(r['addr'].split()[0][:2], r['name'].strip())] = (float(r['lat']), float(r['lon']))
        except (ValueError, IndexError): pass
    TZ = dt.timezone(dt.timedelta(hours=9))
    f = lambda x: None if x in (None, '', '-') else (lambda v: v if v >= 0 else None)(float(x)) if str(x).replace('.', '', 1).isdigit() else None
    out, miss = [], 0
    for it in items:
        xy = XYk.get(((it.get('sidoName') or '')[:2], (it.get('stationName') or '').strip()))
        if not xy: miss += 1; continue
        try: t = dt.datetime.strptime(it['dataTime'].replace(' 24:00', ' 00:00'), '%Y-%m-%d %H:%M').replace(tzinfo=TZ)
        except (KeyError, ValueError): continue
        if it['dataTime'].endswith('24:00'): t += dt.timedelta(days=1)
        pm, pm10, n = f(it.get('pm25Value24')), f(it.get('pm10Value24')), f(it.get('no2Value'))
        if pm is None and pm10 is None: continue
        n1 = None if n is None else n * 1000 * PPB['NO2']     # ppm, this hour only: used for the index, not stored as a mean
        out.append([round(xy[0], 4), round(xy[1], 4), 'traffic' if '도로변' in (it.get('mangName') or '') else '',
                    r1(pm), r1(pm10), None, None, t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z'), aqi(pm, pm10, None, n1)])
    print('Korea:', len(out), 'stations' + (f', {miss} not matched to coordinates' if miss else '')); return out


JP = {'01102020': (43.0817, 141.3333), '04501010': (38.5536, 141.1719), '13104010': (35.6819, 139.7144), '14131030': (35.5150, 139.7122),
      '23101010': (35.1750, 136.9756), '27115010': (34.6825, 135.5192), '28202020': (34.7256, 135.4136), '32201060': (35.4747, 133.0131),
      '40202010': (33.0300, 130.4458)}   # Sapporo, Nonodake, Tokyo (Shinjuku), Kawasaki, Nagoya, Osaka, Amagasaki, Matsue, Omuta


def japan():
    """one small request per national station, a second apart (the API asks for no high-frequency use). The API runs about
    half a day behind; a station silent for more than 36 hours is left out. SPM is not PM10, so PM10 stays empty."""
    TZ = dt.timezone(dt.timedelta(hours=9)); now = dt.datetime.now(TZ); a = (now - dt.timedelta(days=3)).strftime('%Y%m'); b = now.strftime('%Y%m')
    def f(x):
        try: v = float(x)
        except (TypeError, ValueError): return None
        return max(v, 0.0) if v > -10 else None                # small negatives are instrument noise around zero
    out = []
    for i, (code, (la, lo)) in enumerate(JP.items()):
        if i: time.sleep(1)
        r = _get(f'https://soramame.env.go.jp/soramame/api/data_search?Start_YM={a}&End_YM={b}&TDFKN_CD={code[:2]}&SKT_CD={code}&REQUEST_DATA=NO2,PM2_5,OX', tries=2)
        try: rows = json.loads(r) if r else []
        except ValueError: rows = []
        H = {}
        for x in rows:
            if x.get('SKT_CD') != code: continue
            t = dt.datetime.strptime(x['SKT_DATE'], '%Y/%m/%d').replace(tzinfo=TZ) + dt.timedelta(hours=int(x['SKT_TIME']))   # hour ending, 01-24
            no2, ox = f(x.get('NO2')), f(x.get('OX'))
            H[t] = dict(pm=f(x.get('PM2_5')), pm10=None, no2=None if no2 is None else no2 * 1000 * PPB['NO2'], o3=None if ox is None else ox * 1000 * PPB['O3'])
        H = {t: v for t, v in H.items() if any(q is not None for q in v.values())}
        if not H or now - max(H) > dt.timedelta(hours=36): print('Japan: no recent data for', code); continue
        last = max(H); pm, pm10, no2, o8, n1 = from_hours(H, last)
        if pm is None and no2 is None: continue
        out.append([la, lo, '', r1(pm), None, r1(no2), r1(o8), last.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:00Z'), aqi(pm, None, o8, n1)])
    print('Japan:', len(out), 'national stations'); return out


out = china(); src = ["China National Environmental Monitoring Centre (via quotsoft.net)"]
for name, fn, label in (('hk', hong_kong, 'Hong Kong Environmental Protection Department'), ('tw', taiwan, "Taiwan's Ministry of Environment"),
                        ('kr', korea, 'AirKorea (Korea Environment Corporation)'),
                        ('jp', japan, "Japan's Ministry of the Environment, AEROS (Soramame-kun), national stations, processed by airatlas.cc")):
    try:
        x = fn()
        if x: out += x; src.append(label)
    except Exception as e: print(name, 'failed:', str(e)[:120])
if not out: sys.exit('no monitors at all')
json.dump({'fetched': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'source': '; '.join(src) + ', real-time (not validated)', 'stations': out},
          open(os.path.join(OUT, 'stations_now.json'), 'w'), separators=(',', ':'))
print('done', len(out), 'monitors')
