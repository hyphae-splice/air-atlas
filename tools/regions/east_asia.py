"""East Asia page: region settings and the text blocks that differ from Europe.
Used by tools/make_region.py, which builds site/east-asia/index.html from site/europe/index.html.
Data: tools/build/ea_export.py (maps, cities, monitors), tools/build/ea_borders/ (borders)."""

import json

SLUG = 'east-asia'
NAME = 'East Asia'
PREVIEW = True          # noindex and a preview note until launch

REGION = {
    "id": "east-asia", "name": "East Asia", "lat0": 18, "lon0": 73,
    "rotate": [-112, -36],
    "fit": [[75.5, 39.5], [80, 44.5], [87, 48.5], [96, 49.5], [106, 50.5], [116, 49.5], [125, 53], [135, 48],
            [145.5, 44], [141, 36], [131, 31], [128, 26.5], [121.5, 22], [110, 18.5], [100, 21.5], [92, 27.5], [80, 31]],
    "search": [73, 18, 146, 54], "tl0": [73, 54],
    "box": [73.1, 18.1, 145.9, 53.9],
    "padr": 62,            # wider screens: keep Japan clear of the map buttons on the right
    "city": "Beijing",
    "cmp0": 2014,          # the city card measures change from this year (when monitors start correcting the maps over China)
    "res": "10 km",
    "marks": {"so2": [{"v": 20, "l": "Yearly level 20"}]},
    "feat": {"live": True, "fires": True, "health": True, "photos": False, "emis": True, "regions": False},
    "langs": ["en"],
    "hnote": " Baseline death rates: one national rate per country (World Bank; Taiwan: Ministry of the Interior), so cities with younger people than their country’s average, such as Tokyo or Shenzhen, are probably overestimated. At China’s high levels this method, whose risk keeps rising in a straight line, gives more deaths than the Global Burden of Disease study, whose risk curve flattens: about 2.1 million from PM2.5 in 2019, against GBD’s 1.42 million.",
    "aqi": "us",
    "liveSt": False,
    "cn": {"CN": "China", "HK": "Hong Kong", "MO": "Macau", "TW": "Taiwan", "JP": "Japan", "KR": "South Korea",
           "KP": "North Korea", "MN": "Mongolia"},
    "est": ["satu"],
    "src": {
        "satu": "Satellite-based estimate; corrected with monitors only in Japan, Korea and Taiwan (China's network starts in 2014)",
        "sat": "Satellite-based estimate, station-corrected",
        "sat25": "2024 satellite pattern, station-corrected",
        "none": "No map: satellite NO₂ starts in 2005",
        "ratio": "PM2.5 map × PM10/PM2.5 ratio at monitors, station-corrected",
        "mon": "Interpolated between monitors (blank far from any monitor)",
        "mono3": "From monitors in China, Korea and Taiwan; far from them (Japan, Mongolia, western China) the smooth regional level from the nearest monitors, typically within about 10 µg/m³ when tested",
    },
    "srcs": {"satu": "Satellite only (mostly)", "sat": "Satellite-based", "sat25": "Satellite-based", "none": "No map yet", "ratio": "Derived from PM2.5",
             "mon": "From monitors", "mono3": "From monitors, extended"},
    "noteSome": ". Dashed line: years before China's monitoring network (2014), mostly uncorrected satellite estimates.",
}

HEAD = ('<title>East Asia’s air pollution since 2005 - Air Atlas</title>\n'
        '<meta name="description" content="Interactive map of air pollution in China, Japan, Korea, Taiwan and Mongolia, 2005–2025: '
        'PM2.5, NO₂, PM10 and SO₂, from satellites and 6,000+ monitoring stations.">'
        '\n<link rel="canonical" href="https://airatlas.cc/east-asia/">'
        '\n<meta property="og:type" content="website">\n<meta property="og:site_name" content="Air Atlas">'
        '\n<meta property="og:title" content="East Asia’s air pollution since 2005">'
        '\n<meta property="og:url" content="https://airatlas.cc/east-asia/">'
        '\n<meta property="og:description" content="Air quality in China, Japan, Korea, Taiwan and Mongolia since 2005, mapped from space and 6,000+ monitoring stations.">'
        '\n<meta name="twitter:card" content="summary">'
        + ('\n<meta name="robots" content="noindex">' if PREVIEW else ''))

MAST = ('<h1 class="brand"><span class="ttl">East Asia’s air pollution since 2005</span></h1>\n'
        ' <p class="intro" data-i18n="intro">Air quality in China, Japan, Korea, Taiwan and Mongolia since 2005, mapped from space and 6,000+ monitoring stations.'
        + (' <b>Preview</b>: being checked before launch.' if PREVIEW else ''))   # the page closes the </p>

ICON = '<svg viewBox="0 0 24 24" width="15" height="15" style="vertical-align:-2px" role="img" aria-label="{l}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">{p}</svg>'
I_FS = ICON.format(l='full screen', p='<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>')
I_CMP = ICON.format(l='compare', p='<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M12 3v18"/><path d="M8 10l-2 2 2 2M16 10l2 2-2 2"/>')
I_FIRE = ICON.format(l='wildfires', p='<path d="M12 21c-3.9 0-6.5-2.6-6.5-6.2 0-3.4 2.4-5.4 3.9-8.3.4 1.9 1.5 3 2.6 3.4-.2-2.6.9-4.9 3-6.9.3 3.3 4.5 5.7 4.5 10.6 0 4.3-3.1 7.4-7.5 7.4Z"/>')
I_BG = ICON.format(l='background map', p='<path d="M12 3.4 21 7.6 12 11.8 3 7.6Z"/><path d="M5.6 10.2 3 11.4l9 4.2 9-4.2-2.6-1.2"/>')
I_SH = ICON.format(l='share', p='<path d="M12 15V4M8 8l4-4 4 4"/><path d="M5 12v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>')

HOWTO = f"""<details class="howto" id="howto">
  <summary><h2>Using the map</h2></summary>
  <div class="cols c4" data-i18n="howto">
   <p><b>Colours</b> are yearly averages. Green meets the WHO guideline; yellow, orange, red and purple mean more pollution. <b>Squares</b> are monitoring stations (197 of China's national network for 2015–2019, Japan's from 1990, Korea's from 2001, Taiwan's from 1994, Hong Kong's from 1990, and Mongolia) and <b>dots</b> are 79 large cities. Hover or tap anywhere for the value, and pick a city to see its trend.</p>
   <p><b>Detail</b>: the map is drawn in 10 km squares; zoom in on any of the 79 cities to see NO₂ at 100 m, street by street, for every year since 2005. The street maps are model estimates from satellite, roads and land use, trained on the region's monitors; in cities the model hadn't seen, they were typically off by about 9 µg/m³. SO₂ comes from monitors alone, so it's left blank more than 250 km from a monitor. Until 2014 (the national network began in May 2014; 2015 is its first full year), China's monitors are the yearly city averages published by the National Bureau of Statistics (31 provincial capitals 2003–2012; 73–113 cities in 2013–14, with PM2.5) and the US Embassy and consulate PM2.5 monitors (Beijing from 2009, four more cities from 2012–13); away from those cities, mainland China's SO₂ is blank. PM10 is the PM2.5 map times the PM10/PM2.5 ratio measured at monitors; Japan measures a different particle size (SPM), so its PM10 comes from that ratio alone.</p>
   <p class="hy"><b>Years</b>: press ▶ to play from 2005, drag along the bars or use the ← → keys. The maps start in 2005, when satellite NO₂ begins: before that China had almost no monitors to check the satellite against. Striped bars are years before China's national monitoring network started (May 2014): over China the map is then the satellite estimate alone, which is less certain and probably too low in the most polluted years. 2025 uses the 2024 satellite pattern, corrected with 2025's monitors.</p>
   <p class="hf" hidden><b>Forecast</b>: the US Air Quality Index hour by hour for the days ahead, from the Copernicus (CAMS) global model in 40 km squares. PM2.5 and PM10 are corrected each day with the latest readings from about 1,350 monitors in China, Hong Kong and Japan; elsewhere the model stands alone and can run high.</p>
   <p><b>Tools</b>: {I_FIRE} shows wildfires from the last 7 days and {I_FS} goes full screen. Next to the timeline, {I_CMP} compares two years side by side and {I_SH} shares this view.</p>
  </div>
</details>"""

POLLUTANTS = """<h2>What's in the air</h2>
 <div class="cols c4 wia" data-i18n="wia">
  <div>
   <h3>PM2.5: fine particles</h3>
   <p>Specks of soot, dust and droplets smaller than 2.5 thousandths of a millimetre, about thirty times thinner than a hair. In East Asia they come from coal burned in power plants, industry and home heating, from traffic, farming and crop burning, and in spring from dust blown off the Gobi and Taklamakan deserts.</p>
   <p class="why"><b>Why it's harmful:</b> they're small enough to get deep into the lungs and into the blood. Breathing them for years raises the risk of heart attacks, strokes, lung cancer and lung disease. It's the air pollutant that causes the most early deaths.</p>
  </div>
  <div>
   <h3>NO₂: nitrogen dioxide</h3>
   <p>A gas made when fuel burns hot, above all in vehicle engines, so it's highest along busy roads and in city centres. Coal power plants and heavy industry add more, which is why it's high across the North China Plain.</p>
   <p class="why"><b>Why it's harmful:</b> it irritates and inflames the airways, makes asthma worse and is linked to children developing asthma. It also helps form fine particles and ozone. Because it drops off quickly away from roads, it varies street by street.</p>
  </div>
  <div>
   <h3>PM10 and SO₂</h3>
   <p><b>PM10</b> is PM2.5 plus coarser dust, pollen, sea salt and wear from brakes, tyres and roads, up to 10 thousandths of a millimetre. Desert dust makes it especially high in north-western China.</p>
   <p><b>SO₂</b> comes from burning coal and oil that contain sulphur. Coal made it a major problem across China until the 2000s and 2010s, when power plants fitted scrubbers. The WHO sets only a daily level for it (40 µg/m³), so the map uses 20 µg/m³ as a yearly reference level.</p>
   <p><b>Ozone</b> forms in sunlight from NO₂ and other gases, so it peaks in summer and downwind of cities. The map shows the WHO's peak-season measure (the highest six-month average of daily 8-hour maxima), from the hourly data of China's, Korea's and Taiwan's monitors. Japan publishes only yearly summaries of a related measure (photochemical oxidants), and Mongolia and western China have few or no monitors, so there the map shows the smooth regional level of the nearest monitors: a broad estimate, not a measurement. Tested by leaving out whole areas (Korea, Taiwan, China west of 95–105°E), it was typically within about 10–12 µg/m³. Before 2015, when China's network starts, the only ozone monitors are in Korea and Taiwan, so the map is left blank more than 250 km from them.</p>
  </div>
  <div>
   <h3>How much is too much</h3>
   <p>The WHO's 2021 guidelines say yearly averages should stay below <b>5 µg/m³</b> for PM2.5 and <b>10 µg/m³</b> for NO₂ (µg/m³: micrograms, or millionths of a gram, in each cubic metre of air). There's no level known to be completely safe; those are the points where clear harm shows up in studies.</p>
   <p>National yearly standards for PM2.5 are looser: 35 µg/m³ in China (Grade II, from 2016), and 15 µg/m³ in Japan, South Korea and Taiwan. On this map, green means a place meets the WHO guideline.</p>
   <p>The marks on the legend's colour bar come from the same WHO guidelines. <b>AQG</b> is the guideline itself. <b>IT‑1 to IT‑4</b> are interim targets: steps towards the guideline for places still far above it. IT‑1 is the loosest (35 µg/m³ for PM2.5, 40 for NO₂) and each step after it is stricter.</p>
  </div>
 </div>
"""

REFS = """<h2>References</h2>
 <div>
  <div>
   <ol class="refs">
    <li>Shen S, Li C, van Donkelaar A, Jacobs N, Wang C, Martin RV (2024). Enhancing global estimation of fine particulate matter concentrations by including geophysical a priori information in deep learning. <i>ACS ES&amp;T Air</i>. <a href="https://doi.org/10.1021/acsestair.3c00054">doi:10.1021/acsestair.3c00054</a> (satellite PM2.5, 1998–2024)</li>
    <li>Cooper MJ, Martin RV, Hammer MS et al. (2022). Global fine-scale changes in ambient NO₂ during COVID-19 lockdowns. <i>Nature</i> 601, 380–387. <a href="https://doi.org/10.1038/s41586-021-04229-0">doi:10.1038/s41586-021-04229-0</a> (satellite NO₂, 2005–2024)</li>
    <li>Horálek J et al. European air quality maps (annual ETC reports), regression – interpolation – merging mapping, e.g. <a href="https://www.eionet.europa.eu/etcs/etc-he/products/etc-he-products/etc-he-reports/etc-he-report-2024-4-air-quality-maps-of-eea-member-and-cooperating-countries-for-2022-pm10-pm2-5-o3-no2-nox-and-bap-spatial-estimates-and-their-uncertainties">ETC HE Report 2024/4</a> (the station-correction method)</li>
    <li>Roberts DR et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. <i>Ecography</i> 40, 913–929. <a href="https://doi.org/10.1111/ecog.02881">doi:10.1111/ecog.02881</a></li>
    <li>Chen J, Hoek G (2020). Long-term exposure to PM and all-cause and cause-specific mortality: a systematic review and meta-analysis. <i>Environ. Int.</i> 143, 105974. <a href="https://doi.org/10.1016/j.envint.2020.105974">doi:10.1016/j.envint.2020.105974</a></li>
    <li>Huangfu P, Atkinson R (2020). Long-term exposure to NO₂ and O₃ and all-cause and respiratory mortality: a systematic review and meta-analysis. <i>Environ. Int.</i> 144, 105998. <a href="https://doi.org/10.1016/j.envint.2020.105998">doi:10.1016/j.envint.2020.105998</a></li>
    <li>World Health Organization (2021). WHO global air quality guidelines. <a href="https://www.who.int/publications/i/item/9789240034228">who.int</a></li>
    <li>Schiavina M et al. GHS-POP R2023A: GHS population grid, multitemporal. European Commission, Joint Research Centre.</li>
    <li>Hoesly R, Smith SJ et al. (2024). CEDS v_2024_07_08 release emission data. Zenodo. <a href="https://doi.org/10.5281/zenodo.12803197">doi:10.5281/zenodo.12803197</a></li>
    <li>Health Effects Institute (2020). State of Global Air 2020 (GBD 2019 estimates). <a href="https://www.stateofglobalair.org/">stateofglobalair.org</a></li>
   </ol></div>
 </div>
"""

FOOT = """<h2>Data, sources and code</h2>
 <p class="links"><a href="https://tenbou.nies.go.jp/download/">NIES (Japan)</a> · <a href="https://www.airkorea.or.kr/">AirKorea</a> · <a href="https://airtw.moenv.gov.tw/">MOENV (Taiwan)</a> · <a href="https://doi.org/10.5518/878">China national network (University of Leeds archive)</a> · <a href="https://quotsoft.net/air/">quotsoft.net</a> · <a href="https://www.stats.gov.cn/sj/ndsj/">China Statistical Yearbook</a> · <a href="https://gispub.epa.gov/airnowembassy/">US Embassy monitors (AirNow)</a> · <a href="https://cd.epic.epd.gov.hk/EPICDI/air/yearly/">Hong Kong EPD</a> · <a href="https://soramame.env.go.jp/">AEROS / Soramame-kun (Japan, forecast)</a> · <a href="https://ads.atmosphere.copernicus.eu/">CAMS forecast</a> · <a href="https://openaq.org/">OpenAQ</a> · <a href="https://sites.wustl.edu/acag/datasets/">ACAG</a> · <a href="https://www.who.int/publications/i/item/9789240034228">WHO guidelines 2021</a> · <a href="https://human-settlement.emergency.copernicus.eu/">GHSL population (JRC)</a> · <a href="https://www.pnnl.gov/projects/ceds">CEDS emissions</a> · <a href="https://data.worldbank.org/">World Bank population and death rates</a> · <a href="https://www.moi.gov.tw/">Taiwan Ministry of the Interior</a> · <a href="https://www.naturalearthdata.com/">Natural Earth</a> · <a href="https://github.com/hyphae-splice/air-atlas">GitHub</a></p>
 <p class="lic" data-i18n="lic">Japanese monitor data: National Institute for Environmental Studies, air pollution monitoring data (yearly values; fiscal years April–March). Korean monitor data: Korea Environment Corporation, AirKorea validated data, 2001–2025 (Korea public data, free to use with credit); yearly means computed from the hourly files (at least 75 % of hours). Taiwanese monitor data: Ministry of Environment, Taiwan (Open Government Data License); yearly means computed from the hourly files. Chinese monitor data: China National Environmental Monitoring Centre (CNEMC), hourly data archived by Xiaolei Wang (quotsoft.net). The station values shown (2015–2019, 197 stations) are from Silver, Conibear, Reddington, Knote, Arnold and Spracklen (2020), University of Leeds, doi:10.5518/878, CC BY 4.0; the maps are corrected with the full network, 2014–2025. Yearly means computed from the hourly files (at least 75 % of hours), gases converted to 20 °C. Chinese city averages 2003–2014: National Bureau of Statistics of China, China Statistical Yearbook and Environmental Statistics, table “Ambient Air Quality in Major Cities” (PM10, SO₂, NO₂, and PM2.5 from 2013; gases converted from 0 °C to 20 °C). US Embassy Beijing and consulates in Shanghai, Guangzhou, Chengdu and Shenyang: hourly PM2.5, US Department of State and US EPA (AirNow), public domain. Hong Kong: Environmental Protection Department, yearly means of its general stations 1990–2025 (EPIC data portal). Mongolian monitor data via OpenAQ, from Mongolia's air quality agency. Forecast: Copernicus Atmosphere Monitoring Service (CAMS), modified with real-time monitor readings from China (CNEMC via quotsoft.net), Hong Kong (Environmental Protection Department) and Japan (nine national stations: Ministry of the Environment, <a href="https://soramame.env.go.jp/">AEROS, “Soramame-kun”</a>, Public Data License 1.0, processed by airatlas.cc). Street maps: roads from Overture Maps (© OpenStreetMap contributors), land cover from ESA WorldCover 2021 (CC BY 4.0). Ozone: the WHO peak-season measure computed from the hourly data of China's, Korea's and Taiwan's networks. Satellite PM2.5 and NO₂: Atmospheric Composition Analysis Group, Washington University in St. Louis (PM2.5 CC BY 4.0). Map and labels © <a href="https://carto.com/attributions">CARTO</a>, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL). Natural Earth: public domain. Place search: Photon by komoot, data © OpenStreetMap contributors (ODbL).</p>
"""

import os as _os
POLICIES = json.load(open(_os.path.join(_os.path.dirname(__file__), 'ea_policies.json')))   # tools/build/policies_ea.py
