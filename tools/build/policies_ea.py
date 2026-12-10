"""Policy markers for the East Asia timeline, in the same format as Europe's (tools/build/policies.py):
what each policy did, what a published study or official evaluation measured, and a before/after
comparison from our own monitoring stations (same stations in both periods, >=2 of 3 years each;
2020 is never used because of COVID lockdowns).
Usage: python3 tools/build/policies_ea.py   ->  writes tools/regions/ea_policies.json, which tools/regions/east_asia.py
loads as POLICIES. The before/after numbers use the full station files (dl/ea/st, including the national network that
corrects the maps but is not republished): only counts and means are shown."""
import json, math, os, sys

ST = {p: json.load(open(f'/home/claude/dl/ea/st/{p}.json')) for p in ['pm', 'no2', 'pm10', 'so2', 'o3']}


def km(a, b, c, d):
    p = math.pi / 180
    h = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def inside(area, la, lo):
    """area: list of circles (lat, lon, r_km) and boxes (lat0, lat1, lon0, lon1)"""
    for a in area:
        if len(a) == 3 and km(la, lo, a[0], a[1]) <= a[2]:
            return True
        if len(a) == 4 and a[0] <= la <= a[1] and a[2] <= lo <= a[3]:
            return True
    return False


def sel(area=None, srcs=None, outside=None):
    """station filter on (lat, lon, source)"""
    def f(st):
        la, lo, src = st[0], st[1], st[2]
        if srcs and src not in srcs:
            return False
        if area and not inside(area, la, lo):
            return False
        if outside and inside(outside, la, lo):
            return False
        return True
    return f


def change(pol, f, before, after):
    s = ST[pol]
    def means(yrs):
        acc = {}
        for y in yrs:
            for i, v in s['v'].get(str(y), []):
                acc.setdefault(i, []).append(v)
        return {i: sum(v) / len(v) for i, v in acc.items() if len(v) >= 2}
    b, a = means(before), means(after)
    ids = [i for i in b if i in a and f(s['s'][i])]
    if len(ids) < 2:
        return None
    mb = sum(b[i] for i in ids) / len(ids)
    ma = sum(a[i] for i in ids) / len(ids)
    return {'n': len(ids), 'b': round(mb, 1), 'a': round(ma, 1), 'pct': round((ma / mb - 1) * 100)}


def yrs(a, b):
    return [y for y in range(a, b + 1) if y != 2020]



BTH26 = [(34.2, 40.6, 112.4, 119.0)]          # Beijing, Tianjin and the "2+26" cities (Hebei, Shanxi, Shandong, Henan)
SEOUL = [(37.0, 37.95, 126.4, 127.6)]         # Seoul, Incheon and Gyeonggi
CN = ['cn-cnemc']; YB = ['cn-yearbook']

P = [
 dict(id='fyp11', y=2006, m=3, t='China’s 11th Five-Year Plan: a 10% cut in sulphur dioxide', where='China', pol=['so2'], at=[33.0, 112.0, 1.4],
      what='For the first time, China set a binding national target for an air pollutant: total SO₂ emissions were to fall 10% from 2005 to 2010. Coal power plants had to fit flue-gas desulphurisation, and many small, inefficient plants were shut.',
      found='Independent NASA satellite measurements show the target was met: China’s SO₂ emissions fell about 11% over the five years.',
      src=['Stoerk T, Compliance, efficiency and instrument choice: evidence from air pollution control in China (Grantham Research Institute, LSE)', 'https://www.lse.ac.uk/granthaminstitute/publication/compliance-efficiency-and-instrument-choice-evidence-from-air-pollution-control-in-china/'],
      meas=dict(pol='so2', f=sel(srcs=YB), b=yrs(2003, 2005), a=yrs(2009, 2011), ref=None), where_m='in 31 provincial capitals'),
 dict(id='tokyolez', y=2003, m=10, t='Greater Tokyo bans dirty diesel trucks and buses', where='Tokyo, Saitama, Kanagawa and Chiba', pol=['pm10', 'no2'], at=[35.7, 139.6, 9],
      what='Four prefectures around Tokyo, home to about 36 million people, barred diesel trucks and buses that broke their particle limits unless they were fitted with an approved particle filter. Tokyo and Saitama tightened the limits in 2006.',
      found='A study of 2000–2008 found the low-emission zones cut hourly particle concentrations at roadside monitors by about 5% on average, relative to prefectures without them, and reduced the share of low-birthweight babies.',
      src=['Nishitateno S, Burke PJ, Effects of low emission zones on air quality, new vehicle registrations, and birthweights: evidence from Japan, Environmental and Resource Economics, 2024', 'https://link.springer.com/article/10.1007/s10640-024-00875-w'],
      meas=None, note=None),
 dict(id='seoulact', y=2005, m=1, t='Special Act on Seoul Metropolitan Air Quality', where='Seoul, Incheon and Gyeonggi', pol=['pm10', 'no2'], at=[37.5, 127.0, 8],
      what='Korea’s Special Act, passed in December 2003, took effect in January 2005 with a ten-year plan for the capital region: emission caps for large plants, low-emission vehicles and filters for older diesels. Its targets for 2014 were 40 µg/m³ of PM10 and 22 ppb of NO₂.',
      found='In December 2013 Korea adopted a second ten-year plan for 2015–2024, which switched the goal from concentration targets to reducing the risk to people’s health.',
      src=['Seoul Metropolitan Government, Seoul Policies That Work: diesel vehicle emission control', 'https://seoulsolution.kr/sites/default/files/policy/%ED%99%98%EA%B2%BD_1_Diesel%20Vehicle%20Emission%20Control%20Devices.pdf'],
      meas=dict(pol='pm10', f=sel(SEOUL, ['kr-airkorea']), b=yrs(2002, 2004), a=yrs(2012, 2014), ref=None), where_m='in the Seoul region'),
 dict(id='apap', y=2013, m=9, t='China’s Air Pollution Prevention and Control Action Plan', where='China', pol=['pm', 'pm10', 'so2'], at=[34.0, 113.0, 1.4],
      what='After the severe smog of early 2013, China’s State Council issued its toughest clean-air plan yet: PM2.5 in the Beijing–Tianjin–Hebei region was to fall 25% by 2017 (Beijing to about 60 µg/m³), with targets for the Yangtze and Pearl River deltas, stricter industrial standards, coal-boiler closures and cleaner vehicles.',
      found='National population-weighted PM2.5 fell from 67.4 µg/m³ in 2013 to 45.5 in 2017, a 32% drop. Emissions fell 59% for SO₂, 21% for NOx and 33% for primary PM2.5 over the same years.',
      src=['Zhang Q et al., Drivers of improved PM2.5 air quality in China from 2013 to 2017, PNAS 116, 24463, 2019; Xue T et al., Science China Earth Sciences 62, 1847, 2019', 'https://doi.org/10.1073/pnas.1907956116'],
      meas=None, note=None),
 dict(id='heating', y=2017, m=10, t='Clean winter heating in Beijing and the “2+26” cities', where='Beijing, Tianjin and 26 cities around them', pol=['pm', 'so2'], at=[37.8, 115.8, 4],
      what='Millions of homes in Beijing, Tianjin and 26 surrounding cities switched from coal stoves to gas or electric heating, and small coal burning was banned, under a winter action plan that started in late 2017.',
      found='From 2015 to 2021, the PM2.5 that winter heating adds in the “2+26” cities fell 41%, against 13% in other northern cities, which the study estimates avoided over 23,000 early deaths in 2021.',
      src=['Song C et al., Environmental Science & Technology, 2023 (University of Birmingham and Nankai University)', 'https://birmingham.ac.uk/news/2023/chinas-stricter-clean-heating-policies-may-have-saved-thousands-of-lives'],
      meas=dict(pol='pm', f=sel(BTH26, CN), b=yrs(2015, 2016), a=yrs(2018, 2019), ref=None), where_m='in the “2+26” area'),
 dict(id='bluesky', y=2018, m=7, t='Three-Year Action Plan to win the “Blue Sky” war', where='China', pol=['pm', 'so2', 'no2', 'o3'], at=[33.0, 112.0, 1.4],
      what='The second phase of China’s clean-air drive covered every city: by 2020, PM2.5 in cities above the national standard was to be at least 18% lower than in 2015, SO₂ and NOx emissions at least 15% lower, and 80% of days were to have good air. It also turned attention to ozone.',
      found='The government reported that cities above the PM2.5 standard were 28.8% lower in 2020 than in 2015, and that national average PM2.5 fell to 33 µg/m³ in 2020.',
      src=['State Council, 打赢蓝天保卫战三年行动计划 (2018); results as reported by China Daily, 2021', 'https://www.gov.cn/xinwen/2018-07/03/content_5303212.htm'],
      meas=dict(pol='pm', f=sel(srcs=CN), b=yrs(2016, 2017), a=yrs(2019, 2021), ref=None), where_m='across China'),
]

out = []
for p in P:
    q = {k: v for k, v in p.items() if k not in ('meas', 'where_m')}
    m = p.get('meas')
    r = change(m['pol'], m['f'], m['b'], m['a']) if m else None
    if r:
        r.update(pol=m['pol'], b0=m['b'][0], b1=m['b'][-1], a0=m['a'][0], a1=m['a'][-1], where=p.get('where_m', p['where']))
        q['x'] = r
    print(f"{p['y']} {p['id']:10s}", r and {k: r[k] for k in ('n', 'b', 'a', 'pct')})
    out.append(q)
out.sort(key=lambda q: (q['y'], q['m']))
dst = os.path.join(os.path.dirname(__file__), '..', 'regions', 'ea_policies.json')
json.dump(out, open(dst, 'w'), ensure_ascii=False, indent=1)
print('wrote', os.path.normpath(dst), len(out))
