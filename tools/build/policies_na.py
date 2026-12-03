"""Policy markers for the North America timeline, in the same format as Europe's (tools/build/policies.py):
what each policy did, what a published study or official evaluation measured, and a before/after
comparison from our own monitoring stations (same stations in both periods, >=2 of 3 years each;
2020 is never used because of COVID lockdowns).
Usage: python3 tools/build/policies_na.py [site]   ->  writes tools/regions/na_policies.json,
which tools/regions/north_america.py loads as POLICIES."""
import json, math, os, sys

SITE = sys.argv[1] if len(sys.argv) > 1 else 'site'
ST = {p: json.load(open(f'{SITE}/north-america/st/{p}.json')) for p in ['pm', 'no2', 'pm10', 'so2']}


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


US = ['aqs', 'airnow']
EAST = [(24.0, 49.5, -95.0, -66.0)]
SIPCALL = [(30.0, 45.5, -92.0, -69.0)]
WEST = [(24.0, 49.5, -125.0, -100.0)]
CALIF = [(32.5, 35.0, -121.0, -114.4), (35.0, 36.0, -122.5, -115.6), (36.0, 37.5, -123.0, -117.0),
         (37.5, 39.0, -123.8, -119.6), (39.0, 42.0, -124.5, -120.0)]
PORTS = [(49.29, -123.11, 25), (47.60, -122.34, 25), (33.75, -118.22, 25), (37.80, -122.30, 25), (29.73, -95.27, 25),
         (29.95, -90.06, 25), (40.67, -74.05, 25), (39.26, -76.58, 25), (36.90, -76.30, 25), (32.08, -81.10, 25),
         (32.78, -79.93, 25), (39.90, -75.15, 25), (44.65, -63.57, 25), (45.27, -66.06, 25), (46.81, -71.20, 25)]
ONTARIO = [(41.6, 47.0, -84.0, -74.4)]
GREAT_LAKES_US = [(39.5, 45.5, -85.5, -73.5)]
MX_METROS = [(19.43, -99.13, 45), (20.67, -103.35, 35), (25.67, -100.31, 35)]

P = [
 dict(id='caaa', y=1990, m=11, t='Clean Air Act Amendments of 1990', where='United States', pol=['so2', 'no2', 'pm', 'pm10'], at=[39.0, -96.0, 1.6],
      what='The biggest overhaul of US air law since 1970. It created the Acid Rain Program, tightened limits for new cars and their fuels, controlled toxic air pollutants and set new deadlines for cities to meet air quality standards.',
      found='EPA estimates that by 2020 the 1990 amendments were preventing over 230,000 early deaths a year, with benefits more than 30 times the costs.',
      src=['US EPA, Benefits and Costs of the Clean Air Act 1990–2020, 2011', 'https://www.epa.gov/clean-air-act-overview/benefits-and-costs-clean-air-act-1990-2020-second-prospective-study'],
      meas=None, note='Our records start in 1990, so there is no "before" to compare here.'),
 dict(id='usca', y=1991, m=3, t='U.S.–Canada Air Quality Agreement', where='United States and Canada', pol=['so2'], at=[47.0, -85.0, 2.2],
      what='The two countries agreed to cut the sulphur dioxide and nitrogen oxides that cross the border and cause acid rain. Canada capped its national SO₂ emissions at 3.2 million tonnes a year from 2000, and an Ozone Annex added smog-forming pollutants in 2000.',
      found='Canada’s SO₂ emissions in 2020 were 78% lower than in 1990, and both countries have met their commitments under the agreement since 2007.',
      src=['Environment and Climate Change Canada, Review and Assessment of the Air Quality Agreement, 2023', 'https://www.canada.ca/en/environment-climate-change/services/air-pollution/issues/transboundary/canada-united-states-air-quality-agreement-overview/review-assessment-2023.html'],
      meas=dict(pol='so2', f=sel(srcs=['naps']), b=yrs(1990, 1992), a=yrs(2000, 2002), ref=None), where_m='in Canada'),
 dict(id='arp', y=1995, m=1, t='Acid Rain Program caps power-plant sulphur', where='United States', pol=['so2'], at=[39.0, -84.0, 2.2],
      what='The 1990 Clean Air Act Amendments created a national cap-and-trade programme for sulphur dioxide from power plants. Its first phase, covering the largest coal plants, began in January 1995.',
      found='Regional average SO₂ concentrations in the eastern US fell 95% from 1989–91 to 2020–22. The first year alone brought a 22% drop.',
      src=['US EPA, Power Sector Programs Progress Report', 'https://www.epa.gov/node/284904'],
      meas=dict(pol='so2', f=sel(EAST, US), b=yrs(1992, 1994), a=yrs(1996, 1998),
                ref=sel(WEST, US), refl='the western US'), where_m='in the eastern US'),
 dict(id='noxsip', y=2003, m=5, t='NOx SIP Call cuts summer smog emissions', where='Eastern US', pol=['no2'], at=[39.0, -82.0, 2.4],
      what='Power plants and large boilers in about 20 eastern states and Washington, DC had to cut nitrogen oxide emissions during the summer ozone season, through a cap-and-trade programme starting in 2003–04.',
      found='In 2004, summer NOₓ emissions from the covered plants were 30% lower than in 2003 and 50% lower than in 2000. After weather adjustment, ozone fell more than twice as fast as before.',
      src=['US EPA, Evaluating Ozone Control Programs in the Eastern United States, 2005', 'https://www.epa.gov/sites/default/files/2015-08/documents/ozonenbp-2004.pdf'],
      meas=dict(pol='no2', f=sel(SIPCALL, US), b=yrs(2000, 2002), a=yrs(2005, 2007),
                ref=sel(WEST, US), refl='the western US'), where_m='in the states covered',
      note='Most NO₂ at monitors comes from traffic, so cuts at power plants show up more in ozone than here.'),
 dict(id='tier2', y=2004, m=1, t='Cleaner cars and low-sulphur gasoline in the US and Canada', where='United States and Canada', pol=['no2'], at=[42.0, -95.0, 1],
      what='From 2004, new cars, SUVs and light trucks in the US had to meet the much stricter Tier 2 limits, phased in by 2009, and gasoline was cut to 30 ppm sulphur on average by 2005. Canada matched both, with its vehicle rules and the Sulphur in Gasoline Regulations made under the Canadian Environmental Protection Act, 1999.',
      found='A study of US fuel use found NOₓ from gasoline vehicles fell steadily from 1990 to 2010, while NOₓ from diesel trucks held steady or rose until 2007, when tighter truck rules began.',
      src=['McDonald et al., 2012, Journal of Geophysical Research', 'https://doi.org/10.1029/2012JD018304'],
      meas=dict(pol='no2', f=sel(srcs=US + ['naps']), b=yrs(2001, 2003), a=yrs(2010, 2012), ref=None), where_m='in the US and Canada',
      note='Rules for diesel trucks from 2007 also cut NOₓ over these years, so this is the combined change.'),
 dict(id='mxulsd', y=2009, m=2, t='Ultra-low-sulphur diesel in Mexico’s biggest cities', where='Mexico City, Guadalajara, Monterrey', pol=['so2', 'pm'], at=[21.5, -101.0, 4.5],
      what='A 2006 fuel standard cut diesel from 500 to 15 ppm sulphur: first along the US border in 2007, then in Mexico City, Guadalajara and Monterrey in 2009. It was meant to reach the whole country in 2009 too; a 2016 standard moved that to 2018.',
      found='The ICCT reported in 2014 that only the border region and the three big cities had 15 ppm diesel, while the rest of Mexico still got diesel with up to 500 ppm, in breach of the standard.',
      src=['International Council on Clean Transportation, 2014', 'https://theicct.org/sites/default/files/publications/ICCTupdate_NOM-044_20141222.pdf'],
      meas=dict(pol='so2', f=sel(MX_METROS, ['sinaica', 'rama']), b=yrs(2006, 2008), a=yrs(2010, 2012), ref=None), where_m='in Mexico City, Guadalajara and Monterrey',
      note='Almost all of our long-running Mexican monitors are in these three cities, so there is no comparison area here.'),
 dict(id='carbtruck', y=2012, m=1, t='California makes old diesel trucks clean up', where='California', pol=['no2', 'pm'], at=[36.5, -119.5, 3.5],
      what='California’s Truck and Bus Regulation, after a 2010 rule for port trucks, required diesel trucks and buses to fit particle filters and then newer engines, starting in 2012. By 2023 nearly all had to have 2010-standard engines.',
      found='At the Port of Oakland, average truck emissions fell 76% for black carbon and 53% for NOₓ between 2009 and 2013. The particle filters raised directly emitted NO₂, though.',
      src=['Lawrence Berkeley National Laboratory, 2014', 'https://newscenter.lbl.gov/2014/12/11/air-pollution-down-thanks-to-californias-regulation-of-diesel-trucks/'],
      meas=dict(pol='no2', f=sel(CALIF, US), b=yrs(2009, 2011), a=yrs(2016, 2018),
                ref=sel(WEST, US, outside=CALIF), refl='the other western states'), where_m='in California'),
 dict(id='ontcoal', y=2014, m=4, t='Ontario closes its last coal power plant', where='Ontario', pol=['so2', 'pm'], at=[43.7, -79.4, 5],
      what='Ontario phased out coal-fired electricity between 2005 and 2014, replacing it mainly with nuclear, gas and renewables. The last coal plant, Thunder Bay, burned its final coal in April 2014.',
      found='Not every policy shows up clearly: a Fraser Institute study linked the phase-out to 6–12% lower urban PM2.5, not statistically significant in Toronto or Hamilton, and found falling US emissions mattered more.',
      src=['Fraser Institute, via Fraser Forum', 'https://fraserinstitute.org/node/11466'],
      meas=dict(pol='so2', f=sel(ONTARIO, ['naps']), b=yrs(2003, 2005), a=yrs(2015, 2017),
                ref=sel(GREAT_LAKES_US, US), refl='the neighbouring US states'), where_m='in southern Ontario'),
 dict(id='naeca', y=2015, m=1, t='Low-sulphur ship fuel off North American coasts', where='US and Canadian coasts', pol=['so2'], at=[42.0, -95.0, 1],
      what='Within 200 nautical miles of the US and Canadian coasts, ships had to burn fuel with at most 1% sulphur from August 2012 and 0.1% from January 2015, down from 3.5%.',
      found='At Canadian port cities, hourly SO₂ fell 28% to 83%, with the biggest drops in coastal cities once the 0.1% limit took effect.',
      src=['Anastasopolos et al., Environment and Climate Change Canada, 2021', 'https://science.gc.ca/site/science/en/node/875'],
      meas=dict(pol='so2', f=sel(PORTS), b=yrs(2009, 2011), a=yrs(2016, 2018),
                ref=sel(outside=PORTS), refl='the rest of North America'), where_m='within 25 km of 15 major ports'),
 dict(id='mats', y=2015, m=4, t='Power-plant toxics and cross-state rules take effect', where='United States', pol=['so2'], at=[39.0, -84.0, 2.2],
      what='The Mercury and Air Toxics Standards (from April 2015) and the Cross-State Air Pollution Rule (from 2015) pushed coal plants to fit scrubbers or close.',
      found='Average SO₂ concentrations in the eastern US fell 23% from 2014 to 2015, one of the three largest one-year drops since 1995.',
      src=['US EPA, Power Sector Programs Progress Report', 'https://www.epa.gov/node/284904'],
      meas=dict(pol='so2', f=sel(EAST, US), b=yrs(2012, 2014), a=yrs(2016, 2018),
                ref=sel(WEST, US), refl='the western US'), where_m='in the eastern US'),
]

out = []
for p in P:
    q = {k: v for k, v in p.items() if k != 'meas'}
    m = p.get('meas')
    r = change(m['pol'], m['f'], m['b'], m['a']) if m else None
    if r:
        r.update(pol=m['pol'], b0=m['b'][0], b1=m['b'][-1], a0=m['a'][0], a1=m['a'][-1], where=p.get('where_m', p['where']))
        if m.get('ref'):
            rr = change(m['pol'], m['ref'], m['b'], m['a'])
            if rr:
                r['ref'] = rr
                r['refl'] = m['refl']
        q['x'] = r
    print(f"{p['y']} {p['id']:10s}", r and {k: r[k] for k in ('n', 'b', 'a', 'pct')}, r and r.get('ref'))
    out.append(q)
out.sort(key=lambda q: (q['y'], q['m']))
dst = os.path.join(os.path.dirname(__file__), '..', 'regions', 'na_policies.json')
json.dump(out, open(dst, 'w'), ensure_ascii=False, indent=1)
print('wrote', os.path.normpath(dst), len(out))
