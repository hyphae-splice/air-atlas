"""Policy markers for the timeline: what each policy did, what published studies found,
and a before/after comparison from our own background monitoring stations.

Measured change: the same stations (with >=2 of 3 years in both periods) averaged
over the 'before' and 'after' years, inside the policy's area and in a reference
area over the same years. 2020 is never used (COVID lockdowns).
Writes site5/policies.json."""
import json, math, sys

SITE = sys.argv[1] if len(sys.argv) > 1 else 'site'
ST = {p: json.load(open(f'{SITE}/st/{p}.json')) for p in ['pm', 'no2', 'pm10', 'so2']}

def km(a, b, c, d):
    p = math.pi / 180
    h = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))

# area tests: list of circles (lat, lon, r_km) and boxes (lat0, lat1, lon0, lon1)
def inside(area, la, lo):
    if area == 'europe':
        return True
    for a in area:
        if len(a) == 3 and km(la, lo, a[0], a[1]) <= a[2]:
            return True
        if len(a) == 4 and a[0] <= la <= a[1] and a[2] <= lo <= a[3]:
            return True
    return False

def ring(la, lo, r0, r1):
    return lambda a, b: r0 < km(la, lo, a, b) <= r1

def change(pol, sel, before, after):
    s = ST[pol]
    def means(yrs):
        acc = {}
        for y in yrs:
            for i, v in s['v'].get(str(y), []):
                acc.setdefault(i, []).append(v)
        return {i: sum(v) / len(v) for i, v in acc.items() if len(v) >= 2}
    b, a = means(before), means(after)
    ids = [i for i in b if i in a and sel(s['s'][i][0], s['s'][i][1])]
    if len(ids) < 2:
        return None
    mb = sum(b[i] for i in ids) / len(ids)
    ma = sum(a[i] for i in ids) / len(ids)
    return {'n': len(ids), 'b': round(mb, 1), 'a': round(ma, 1), 'pct': round((ma / mb - 1) * 100)}

import numpy as np
FIN = np.load(sys.argv[2] if len(sys.argv) > 2 else 'fin_corr.npz')
LA = 34.05 + 0.1 * np.arange(360); LO = -24.95 + 0.1 * np.arange(700)
LLA, LLO = np.meshgrid(LA, LO, indexing='ij')

def map_change(pol, area, before, after, invert=False):
    msk = np.zeros(LLA.shape, bool)
    for a in area:
        if len(a) == 4:
            msk |= (LLA >= a[0]) & (LLA <= a[1]) & (LLO >= a[2]) & (LLO <= a[3])
    if invert:
        msk = ~msk
    f = lambda yy: np.nanmean([np.nanmean(np.where(msk, FIN[f'{pol}_{y}'].astype(np.float32), np.nan)) for y in yy])
    mb, ma = float(f(before)), float(f(after))
    return {'n': 0, 'src': 'map', 'b': round(mb, 1), 'a': round(ma, 1), 'pct': round((ma / mb - 1) * 100)}

def yrs(a, b):
    return [y for y in range(a, b + 1) if y != 2020]

MED_PORTS = [(41.38, 2.17, 20), (43.30, 5.37, 20), (44.41, 8.93, 20), (40.85, 14.27, 20), (37.94, 23.65, 20),
             (35.90, 14.51, 20), (39.47, -0.38, 20), (38.12, 13.36, 20), (45.65, 13.78, 20), (36.72, -4.42, 20)]
NS_BALTIC = [(51.0, 58.0, 2.5, 11.0), (54.0, 60.5, 10.0, 30.0)]
GB = [(49.9, 59.0, -6.5, 1.8)]
ES_COAL = [(42.62, -6.56, 40), (42.85, -5.62, 40), (43.18, -6.47, 40), (43.22, -8.43, 40), (41.0, -0.37, 40),
           (42.83, -4.85, 40), (38.18, -5.03, 40)]

P = [
 dict(id='dublin', y=1990, m=9, t='Dublin bans smoky coal', where='Dublin', pol=['pm', 'pm10', 'so2'], at=[53.35, -6.26, 7],
      what='Ireland banned the sale of bituminous ("smoky") coal in Dublin after years of winter smog. The ban was later extended to the whole country.',
      found='In the six years after the ban, black smoke in Dublin was about 70% lower than in the six years before, and death rates from heart and lung disease fell.',
      src=['The Lancet, 2002 (Clancy et al.), via Harvard Gazette', 'https://news.harvard.edu/gazette/story/2002/10/report-clears-the-air-on-coal-ban-in-dublin'],
      meas=None, note='Our records start in 1990, so there is no "before" to compare here.'),
 dict(id='catalyst', y=1993, m=1, t='Catalytic converters on all new petrol cars', where='EU', pol=['no2'], at=None,
      what='From the start of 1993 every new petrol car sold in the EU had to meet limits that, in practice, required a three-way catalytic converter (the first "Euro" standard).',
      found='The EEA reports that road transport NOx emissions have fallen by 40% since 1990, mainly thanks to three-way catalytic converters in cars and stricter rules for lorries.',
      src=['European Environment Agency, EU emission inventory report', 'https://www.eea.europa.eu/ds_resolveuid/b99badca3b565a9b948545e788b8b964'],
      meas=dict(pol='no2', area='europe', b=yrs(1990, 1992), a=yrs(2000, 2002), ref=None), where_m='across Europe'),
 dict(id='gothenburg', y=1999, m=12, t='Gothenburg Protocol and EU emission ceilings', where='Europe', pol=['so2', 'no2', 'pm', 'pm10'], at=None,
      what='European countries agreed binding ceilings on sulphur dioxide, nitrogen oxides, VOCs and ammonia. The EU wrote the same caps into law in 2001 with the National Emission Ceilings Directive.',
      found='Sulphur oxide emissions across Europe fell 82% between 1990 and 2010, though 11 countries still missed at least one of their 2010 ceilings.',
      src=['European Environment Agency, 2012', 'https://www.eea.europa.eu/highlights/eleven-member-states-exceed-air'],
      where_m='across Europe', meas=dict(pol='so2', area='europe', b=yrs(1990, 1992), a=yrs(2008, 2010), ref=None)),
 dict(id='lcpd', y=2001, m=10, t='Large Combustion Plant Directive tightened', where='EU', pol=['so2', 'pm', 'pm10'], at=None,
      what='Stricter limits on sulphur dioxide, nitrogen oxides and dust from power stations and big industrial boilers, applying in full from 2008. Replaced in 2010 by the Industrial Emissions Directive.',
      found='From 2004 to 2015, SO₂ from large combustion plants fell 81% and dust 77%; the EEA found the directive was the main reason.',
      src=['European Environment Agency, Report 7/2019', 'https://www.eea.europa.eu/publications/effectiveness-of-eu-policy-on'],
      where_m='across Europe', meas=dict(pol='so2', area='europe', b=yrs(2004, 2006), a=yrs(2014, 2016), ref=None)),
 dict(id='eulimits', y=2005, m=1, t='First EU air quality limits take effect', where='EU', pol=['pm10', 'no2'], at=None,
      what='A 1996 framework directive set up EU-wide rules for air quality, and a 1999 directive gave them numbers: legal limits for PM10 from 2005 and for NO₂ from 2010. Areas above a limit had to draw up plans to meet it.',
      found='The EEA reports that the share of city dwellers exposed above EU standards fell steadily from 2000 to 2024. In 2024 about 6% were still above the PM10 standards, and almost nobody above the annual NO₂ limit.',
      src=['European Environment Agency, Exceedance of air quality standards', 'https://www.eea.europa.eu/ims/exceedance-of-air-quality-standards'],
      meas=dict(pol='pm10', area='europe', b=yrs(2002, 2004), a=yrs(2006, 2008), ref=None), where_m='across Europe'),
 dict(id='aaqd', y=2008, m=5, t='EU sets its first limit for fine particles', where='EU', pol=['pm'], at=None,
      what='Following the 2005 Thematic Strategy on Air Pollution, the EU merged its air quality rules into one directive and added the first standard for PM2.5: 25 µg/m³, a target from 2010 and a legal limit from 2015.',
      found='The European Commission’s 2019 review found the rules helped bring pollution and limit breaches down, but did less to make governments act quickly enough to meet them.',
      src=['European Commission, Fitness Check of the Ambient Air Quality Directives, 2019', 'https://commission.europa.eu/news/fitness-check-ambient-air-quality-directives-concludes-they-have-been-partially-effective-improving-2019-11-29_en'],
      meas=dict(pol='pm', area='europe', b=yrs(2008, 2010), a=yrs(2015, 2017), ref=None), where_m='across Europe'),
 dict(id='umweltzone', y=2008, m=1, t='Germany’s first low-emission zones', where='Berlin, Cologne, Hanover', pol=['pm10', 'no2'], at=[52.52, 13.40, 8],
      what='Berlin, Cologne and Hanover barred the oldest diesel and petrol vehicles from their centres. Dozens of German cities followed.',
      found='Not every policy shows up clearly: a study of 19 German cities found the first-stage zones cut PM10 by 1% or less.',
      src=['Morfeld et al., 2014, Pneumologie', 'https://thieme-connect.de/products/all/doi/10.1055/s-0033-1359180'],
      meas=dict(pol='pm10', area=[(52.52, 13.40, 15)], b=yrs(2005, 2007), a=yrs(2009, 2011), ref=('ring', 52.52, 13.40, 30, 200), refl='the area 30–200 km around Berlin'), where_m='in Berlin'),
 dict(id='ukcoal', y=2013, m=4, t='UK carbon price floor squeezes out coal', where='Great Britain', pol=['so2', 'pm'], at=[53.5, -2.0, 4],
      what='An extra carbon tax on power stations made coal more expensive than gas. Coal went from almost 40% of British electricity in 2012 to 2% in 2019, and the last coal plant, Ratcliffe-on-Soar, closed in September 2024.',
      found='Ember found the carbon price floor had a significant effect, driving a sharp fall in coal generation.',
      src=['Ember, The UK’s journey to a coal power phase-out, 2024', 'https://ember-energy.org/latest-insights/the-uks-journey-to-a-coal-power-phase-out'],
      meas=dict(pol='so2', area=GB, b=yrs(2010, 2012), a=yrs(2016, 2018), ref='rest', refl='the rest of Europe', mapok=True), where_m='in Great Britain'),
 dict(id='seca', y=2015, m=1, t='Low-sulphur ship fuel in the North Sea and Baltic', where='North Sea, Baltic, Channel', pol=['so2'], at=[56.0, 9.0, 4],
      what='Ships in the North Sea, Baltic and English Channel had to switch to fuel with 0.1% sulphur, down from 1%.',
      found='A study for NABU found SO₂ concentrations near shipping lanes fell by 50% or more.',
      src=['CE Delft for NABU, 2016', 'https://en.nabu.de/topics/traffic/25234.html'],
      where_m='around the North Sea and Baltic', meas=dict(pol='so2', area=NS_BALTIC, b=yrs(2012, 2014), a=yrs(2015, 2017), ref='rest', refl='the rest of Europe')),
 dict(id='ied', y=2016, m=1, t='Stricter limits for power stations and large plants', where='EU', pol=['so2', 'pm', 'pm10'], at=None,
      what='The Industrial Emissions Directive’s tighter emission limits for large combustion plants became binding at the start of 2016, replacing the older Large Combustion Plant rules.',
      found='The EEA reports that between 2004 and 2024 emissions from large combustion plants fell by more than 94% for SO₂ and dust and by 73% for NOx; since 2016 mainly through this directive.',
      src=['European Environment Agency, emissions from large combustion plants', 'https://www.eea.europa.eu/ims/emissions-and-energy-use-in'],
      meas=dict(pol='so2', area='europe', b=yrs(2013, 2015), a=yrs(2017, 2019), ref=None), where_m='across Europe'),
 dict(id='necd2016', y=2016, m=12, t='New national emission cuts for 2020 and 2030', where='EU', pol=['pm', 'so2', 'no2', 'pm10'], at=None,
      what='The 2013 Clean Air Policy Package led to a new National Emission Ceilings Directive, with cuts each country had to reach by 2020 and deeper ones by 2030, now covering fine particles (PM2.5) too. A 2015 directive from the same package set the first limits for medium-sized boilers and engines (1–50 MW).',
      found='The EEA reports that in 2022, 16 EU countries met their 2020 commitments for all five pollutants, while 11 missed at least one. Ammonia, mostly from farming, has fallen only slightly since 2005.',
      src=['European Environment Agency, NEC Directive reporting status 2024', 'https://www.eea.europa.eu/publications/national-emission-reduction-commitments-directive-2024'],
      meas=dict(pol='pm', area='europe', b=yrs(2014, 2016), a=yrs(2021, 2023), ref=None), where_m='across Europe',
      note='Many other rules changed over these years too, so this is the combined change.'),
 dict(id='rde', y=2017, m=9, t='Real-world emissions test for new cars', where='EU', pol=['no2'], at=None,
      what='After the diesel emissions scandal, new car models had to pass an on-road test as well as the lab test, with all new cars covered from 2019.',
      found='Roadside measurements in Brussels found NOₓ from diesel cars approved under the on-road test (Euro 6d-TEMP and 6d) was 63% and 74% lower than from earlier Euro 6 diesels.',
      src=['ICCT TRUE Initiative, Brussels study, 2021', 'https://theicct.org/wp-content/uploads/2021/12/TRUE-Brussels-report-2021-11-19.pdf'],
      where_m='across Europe', meas=dict(pol='no2', area='europe', b=yrs(2014, 2016), a=yrs(2022, 2024), ref=None), note='Cars, buses, heating and industry all changed over these years, so this is the combined change.'),
 dict(id='madrid', y=2018, m=11, t='Madrid Central low-emission zone', where='Madrid', pol=['no2'], at=[40.42, -3.70, 9],
      what='Madrid closed its historic centre to most polluting through-traffic.',
      found='Studies of the Plaza del Carmen monitor found NO₂ fell significantly, without pushing pollution into nearby streets.',
      src=['Lebrusán & Toutouh, 2021, Air Quality, Atmosphere & Health', 'https://dspace.mit.edu/handle/1721.1/132013'],
      meas=dict(pol='no2', area=[(40.42, -3.70, 12)], b=yrs(2016, 2018), a=yrs(2021, 2023), ref=('ring', 40.42, -3.70, 30, 200), refl='the area 30–200 km around Madrid'), where_m='in central Madrid'),
 dict(id='ulez', y=2019, m=4, t='London Ultra Low Emission Zone', where='London', pol=['no2', 'pm'], at=[51.51, -0.13, 8],
      what='Older petrol and diesel vehicles had to pay a daily charge to enter central London. The zone grew to the North and South Circular roads in 2021 and to all of London in 2023.',
      found='NO₂ at roadside sites in central London fell by about 20% within three months. A follow-up found no detectable extra effect from the 2023 expansion, as most vehicles already complied.',
      src=['University of Birmingham study, 2025', 'https://www.birmingham.ac.uk/news/2025/londons-ulez-cut-air-pollution-high-vehicle-compliance-left-little-room-for-post-expansion-gains'],
      meas=dict(pol='no2', area=[(51.51, -0.13, 20)], b=yrs(2016, 2018), a=yrs(2021, 2023), ref=('ring', 51.51, -0.13, 40, 250), refl='the area 40–250 km around London'), where_m='in London'),
 dict(id='krakow', y=2019, m=9, t='Kraków bans coal and wood heating', where='Kraków', pol=['pm', 'pm10'], at=[50.06, 19.94, 9],
      what='Kraków became the first Polish city to ban burning coal and wood for heating, after replacing more than 25,000 old stoves and boilers.',
      found='PM2.5 and PM10 in the 2019/20 heating season were about 45% lower than in 2012/13, a much bigger improvement than in the rest of the province.',
      src=['AGH University for Kraków Smog Alert, via Notes from Poland', 'https://notesfrompoland.com/2021/01/28/pioneering-anti-smog-measures-improve-air-in-one-of-polands-most-polluted-cities/'],
      meas=dict(pol='pm10', area=[(50.06, 19.94, 12)], b=yrs(2016, 2018), a=yrs(2021, 2023), ref=('ring', 50.06, 19.94, 25, 150), refl='the area 25–150 km around Kraków'), where_m='in Kraków'),
 dict(id='imo2020', y=2020, m=1, t='Global cap on sulphur in ship fuel', where='All seas', pol=['so2'], at=[39.0, 12.0, 3],
      what='Outside the special control areas, ships worldwide had to cut the sulphur in their fuel from 3.5% to 0.5%.',
      found='The IMO says the cap cut sulphur oxide emissions from shipping by 70%.',
      src=['International Maritime Organization, 2025', 'https://www.imo.org/en/mediacentre/pages/whatsnew-2254.aspx'],
      meas=dict(pol='so2', area=MED_PORTS, b=yrs(2017, 2019), a=yrs(2021, 2023), ref='rest', refl='the rest of Europe'), where_m='in Mediterranean port cities'),
 dict(id='escoal', y=2020, m=6, t='Spain shuts half its coal plants', where='Spain', pol=['so2'], at=[41.5, -4.5, 5],
      what='Seven coal power stations closed on 30 June 2020, the deadline to meet EU industrial emission limits, rather than pay for cleaner equipment.',
      found='Spain’s national inventory shows sulphur oxide emissions fell 24% in 2020, driven by a sharp drop in coal burning that cut power-sector emissions by 55%. The COVID-19 lockdowns also played a part that year.',
      src=['Spanish national emissions inventory (MITECO), via Energías Renovables, 2021', 'https://www.energias-renovables.com/panorama/espana-ha-reducido-sus-emisiones-apenas-cinco-20211223'],
      meas=dict(pol='so2', area=ES_COAL, b=yrs(2017, 2019), a=yrs(2021, 2023), ref='rest', refl='the rest of Europe'), where_m='within 40 km of the closed plants'),
]

out = []
for p in P:
    q = {k: v for k, v in p.items() if k != 'meas'}
    m = p.get('meas')
    if m:
        area = m['area']
        sel = lambda a, b, area=area: inside(area, a, b)
        r = change(m['pol'], sel, m['b'], m['a'])
        usemap = r is None and m.get('mapok')
        if usemap:
            r = map_change(m['pol'], area, m['b'], m['a'])
        if r:
            r.update(pol=m['pol'], b0=m['b'][0], b1=m['b'][-1], a0=m['a'][0], a1=m['a'][-1], where=p.get('where_m', p['where']))
            ref = m['ref']
            if usemap:
                rr = map_change(m['pol'], area, m['b'], m['a'], invert=True)
            elif ref == 'rest':
                rr = change(m['pol'], lambda a, b, area=area: not inside(area, a, b), m['b'], m['a'])
            elif ref:
                rr = change(m['pol'], ring(*ref[1:]), m['b'], m['a'])
            else:
                rr = None
            if rr:
                r['ref'] = rr
                r['refl'] = m['refl']
            q['x'] = r
        print(f"{p['y']} {p['id']:11s}", r and {k: r[k] for k in ('n', 'b', 'a', 'pct')}, r and r.get('ref'))
    else:
        print(f"{p['y']} {p['id']:11s} (no measurement)")
    out.append(q)

# embed into the page (keeps the file count unchanged)
import re
ip = f'{SITE}/index.html'
h = open(ip).read()
blob = json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
h2, n = re.subn(r'(<script type="application/json" id="poldata">).*?(</script>)', lambda m: m.group(1) + blob + m.group(2), h, flags=re.S)
assert n == 1
open(ip, 'w').write(h2)
print('embedded', len(blob), 'bytes')
