"""North America page: region settings and the text blocks that differ from Europe.
Used by tools/make_region.py, which builds site/north-america/index.html from site/europe/index.html."""

import json

SLUG = 'north-america'
NAME = 'North America'
PREVIEW = False         # True: noindex and a preview note (used before launch)

REGION = {
    "id": "north-america", "name": "North America", "lat0": 15, "lon0": -130,
    "rotate": [97, -40],
    "fit": [[-125, 49], [-124.5, 40], [-117, 32.5], [-110, 23], [-97, 16.5], [-87, 21.5], [-80.5, 25], [-70, 41.5],
            [-64, 46], [-74, 50], [-95, 54], [-123, 54]],
    "search": [-130, 15, -60, 60], "tl0": [-130, 60],
    "box": [-129.9, 15.1, -60.1, 59.9],
    "city": "New York",
    "res": "10 km",
    "marks": {"so2": [{"v": 20, "l": "Yearly level 20"}]},
    # US EPA yearly standards (NAAQS) where the measure matches the map's yearly mean:
    # PM2.5 primary 9.0 ug/m3 (3-year average of annual means), NO2 53 ppb x 1.91, SO2 secondary 10 ppb x 2.66.
    # Ozone (4th-highest daily 8-hour maximum) and PM10 (24-hour) have no comparable yearly standard.
    "std": {"pm": {"v": 9, "l": "US standard 9", "s": "US 9"}, "no2": {"v": 101, "l": "US yearly standard: 101", "s": "US 101"},
            "so2": {"v": 27, "l": "US standard 27", "s": "US 27"}},
    "feat": {"live": True, "fires": True, "health": True, "photos": True, "emis": True, "regions": True},
    "langs": ["en", "de", "fr", "es", "it", "pl"],
    "aqi": "us", "imgp": "north-america/",
    "hnote": " Baseline death rates by state and province: CDC (US), Statistics Canada, INEGI (Mexico).",
    "cn": {"US": "the US", "CA": "Canada", "MX": "Mexico", "PR": "Puerto Rico"},
    "est": ["meng", "back"],
    "src": {
        "meng": "Reconstruction (Meng et al. 2019) joined to satellite data, station-corrected",
        "sat": "Satellite-based estimate, station-corrected",
        "sat25": "2024 satellite pattern, station-corrected",
        "back": "2005 satellite pattern carried back with monitor trends, station-corrected",
        "ratio": "PM2.5 map × PM10/PM2.5 ratio at monitors, station-corrected",
        "mon": "Interpolated between monitors (blank far from any monitor)",
        "monf": "Interpolated between monitors; far from them in the US and Canada, a broad estimate from the CAMS reanalysis adjusted to the nearest monitors (blank far from monitors in Mexico)",
    },
    "srcs": {"meng": "Reconstruction", "sat": "Satellite-based", "sat25": "Satellite-based", "back": "Estimated",
             "ratio": "Derived from PM2.5", "mon": "From monitors", "monf": "From monitors, extended"},
    "noteSome": ". Dashed line: years reconstructed before satellite data.",
}

LD = {"@context": "https://schema.org", "@graph": [{"@type": "Dataset", "@id": "https://airatlas.cc/north-america/#dataset", "name": "North America's air pollution since 1990: yearly maps", "description": "Yearly average maps of fine particles (PM2.5), nitrogen dioxide (NO2), PM10, ozone (WHO peak-season measure) and sulphur dioxide (SO2) across the US, Canada and Mexico from 1990 to 2025, built from satellite data corrected with 6,000+ monitoring stations (US EPA, Environment and Climate Change Canada, Mexico's INECC), with held-out accuracy, the estimated health toll, a daily forecast and values for 80 metro areas.", "url": "https://airatlas.cc/north-america/", "keywords": ["air quality", "air pollution", "PM2.5", "NO2", "PM10", "ozone", "SO2", "United States", "Canada", "Mexico", "air quality map", "AQI"], "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True, "creator": {"@id": "https://airatlas.cc/#org"}, "publisher": {"@id": "https://airatlas.cc/#org"}, "temporalCoverage": "1990/2025", "spatialCoverage": {"@type": "Place", "name": "North America (US, Canada, Mexico)", "geo": {"@type": "GeoShape", "box": "15 -130 60 -60"}}, "variableMeasured": ["PM2.5 annual mean (µg/m³)", "NO2 annual mean (µg/m³)", "PM10 annual mean (µg/m³)", "Ozone peak-season mean of daily 8-hour maxima (µg/m³)", "SO2 annual mean (µg/m³)"], "measurementTechnique": "Satellite-derived maps corrected with monitoring-station data; accuracy checked by spatial block cross-validation", "citation": "Air Atlas (airatlas.cc), CC BY 4.0", "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": "https://airatlas.cc/north-america/data/cities.csv", "name": "Every metro area and year, all pollutants, life expectancy and health estimates (CSV)"}, {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": "https://airatlas.cc/north-america/meta.json", "name": "City values, regional averages and accuracy (JSON)"}]}]}

HEAD = ('<title>North America’s air pollution since 1990 - Air Atlas</title>\n'
        '<meta name="description" content="Interactive map of air pollution in the US, Canada and Mexico, 1990–2025: '
        'PM2.5, NO₂, PM10, ozone and SO₂, from satellites and 6,000+ monitoring stations.">'
        '\n<link rel="canonical" href="https://airatlas.cc/north-america/">'
        '\n<meta property="og:type" content="website">\n<meta property="og:site_name" content="Air Atlas">'
        '\n<meta property="og:title" content="North America’s air pollution since 1990">'
        '\n<meta property="og:url" content="https://airatlas.cc/north-america/">'
        '\n<meta property="og:description" content="35 years of air quality in the US, Canada and Mexico, mapped from space and 6,000+ monitoring stations.">'
        '\n<meta property="og:image" content="https://airatlas.cc/north-america/og.jpg">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
        '\n<meta name="twitter:card" content="summary_large_image">'
        + ('\n<meta name="robots" content="noindex">' if PREVIEW else
           '\n<script type="application/ld+json">' + json.dumps(LD, ensure_ascii=False, separators=(',', ':')) + '</script>'))

MAST = ('<h1 class="brand"><span class="ttl">North America’s air pollution since 1990</span></h1>\n'
        ' <p class="intro" data-i18n="intro">35 years of air quality in the US, Canada and Mexico, mapped from space and 6,000+ monitoring stations.'
        + (' <b>Preview</b>: being checked before launch.' if PREVIEW else ''))   # the page closes the </p>

ICON = '<svg viewBox="0 0 24 24" width="15" height="15" style="vertical-align:-2px" role="img" aria-label="{l}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">{p}</svg>'
I_FS = ICON.format(l='full screen', p='<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>')
I_CMP = ICON.format(l='compare', p='<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M12 3v18"/><path d="M8 10l-2 2 2 2M16 10l2 2-2 2"/>')
I_FIRE = ICON.format(l='wildfires', p='<path d="M12 21c-3.9 0-6.5-2.6-6.5-6.2 0-3.4 2.4-5.4 3.9-8.3.4 1.9 1.5 3 2.6 3.4-.2-2.6.9-4.9 3-6.9.3 3.3 4.5 5.7 4.5 10.6 0 4.3-3.1 7.4-7.5 7.4Z"/>')
I_BG = ICON.format(l='background map', p='<path d="M12 3.4 21 7.6 12 11.8 3 7.6Z"/><path d="M5.6 10.2 3 11.4l9 4.2 9-4.2-2.6-1.2"/>')
I_SH = ICON.format(l='share', p='<path d="M12 15V4M8 8l4-4 4 4"/><path d="M5 12v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>')

HOWTO = f'''<details class="howto" id="howto">
  <summary><h2>Using the map</h2></summary>
  <div class="cols c4" data-i18n="howto">
   <p><b>Colours</b> are yearly averages. Green meets the WHO guideline; yellow, orange, red and purple mean more pollution. <b>Squares</b> are monitoring stations (US EPA, Environment Canada, Mexico's national network from 2016 and Mexico City's own from 1988) and <b>dots</b> are 80 large metro areas. Hover or tap anywhere for the value, and pick a city to see its trend since 1990.</p>
   <p><b>Detail</b>: the map is drawn in 10 km squares; zoom in on the 80 cities, their suburbs or nearby towns (190 areas) to see NO₂ at 100 m, street by street, for every year since 2005. Ozone and SO₂ come from monitors, so SO₂ is left blank far from a monitor: beyond 250 km, or beyond 60 km where one city's monitors are the only ones around, which leaves most of Mexico and the far north empty. Far from ozone monitors in the US and Canada (mostly the far north), ozone is a broad estimate from the CAMS reanalysis adjusted to the nearest monitors; in Mexico it is left blank like SO₂. Canadian ozone monitors are included from 2005.</p>
   <p class="hy"><b>Years</b>: press ▶ to play from 1990, drag along the bars or use the ← → keys. Striped bars are years reconstructed before satellite data (PM2.5 before 1998, NO₂ before 2005). Each ◆ marks a law or decision that changed the air: click it to see what it did and what our monitors measured.</p>
   <p class="hf" hidden><b>Forecast</b>: the US Air Quality Index hour by hour for the last two days, today and three days ahead, from the CAMS global forecast (about 40 km), with PM2.5 corrected by the AirNow monitors. Click a bar for that hour or a day’s name for the whole day, and press ▶ to play the hours. The switch on the map shows NO₂ instead. Squares are official monitors (AirNow, preliminary) for yesterday and today.</p>
   <p><b>Tools</b>: {I_BG} switches between the standard map and a satellite photo of the year on screen, sharper around 433 cities and towns and down to individual streets around the 80 largest from 2017. {I_FIRE} shows wildfires and {I_FS} goes full screen. Next to the timeline, {I_CMP} compares two years side by side and {I_SH} shares this view.</p>
  </div>
</details>'''

POLLUTANTS = '''<h2>What's in the air</h2>
 <div class="cols c4 wia" data-i18n="wia">
  <div>
   <h3>PM2.5: fine particles</h3>
   <p>Specks of soot, dust and droplets smaller than 2.5 thousandths of a millimetre, about thirty times thinner than a hair. In North America they come from traffic, power plants, industry, wood burning, farming and, more and more, wildfire smoke, which can push a whole year's average up across large areas (as in 2023).</p>
   <p class="why"><b>Why it's harmful:</b> they're small enough to get deep into the lungs and into the blood. Breathing them for years raises the risk of heart attacks, strokes, lung cancer and lung disease. It's the air pollutant that causes the most early deaths.</p>
  </div>
  <div>
   <h3>NO₂: nitrogen dioxide</h3>
   <p>A gas made when fuel burns hot, above all in vehicle engines, so it's highest along busy roads and in city centres. Power plants and industry add more.</p>
   <p class="why"><b>Why it's harmful:</b> it irritates and inflames the airways, makes asthma worse and is linked to children developing asthma. It also helps form fine particles and ozone. Because it drops off quickly away from roads, it varies street by street.</p>
  </div>
  <div>
   <h3>PM10, ozone and SO₂</h3>
   <p><b>PM10</b> is PM2.5 plus coarser dust, pollen, sea salt and wear from brakes, tyres and roads, up to 10 thousandths of a millimetre. Dry regions of the West and Mexico get a lot of wind-blown dust.</p>
   <p><b>Ozone</b> isn't released directly: sunlight turns traffic and industry gases into it, so it peaks in summer, in sunny places and downwind of cities. The map shows the WHO's peak-season measure, the average of each day's highest 8 hours over the six worst months.</p>
   <p><b>SO₂</b> comes from burning coal and oil that contain sulphur. Coal power plants made it a major problem in the eastern US in 1990 (acid rain); it has fallen by more than 90% since. The WHO sets only a daily level for it (40 µg/m³), so the map uses 20 µg/m³ as its yearly level, as on the Europe page.</p>
  </div>
  <div>
   <h3>How much is too much</h3>
   <p>The WHO's 2021 guidelines say yearly averages should stay below <b>5 µg/m³</b> for PM2.5 and <b>10 µg/m³</b> for NO₂ (µg/m³: micrograms, or millionths of a gram, in each cubic metre of air). There's no level known to be completely safe; those are the points where clear harm shows up in studies.</p>
   <p>The US yearly standard for PM2.5 is 9 µg/m³ (since 2024; 12 before) and 53 ppb for NO₂ (about 100 µg/m³). Canada's 2025 standards are 8.8 µg/m³ for PM2.5 and 17 ppb for NO₂. On this map, green means a place meets the WHO guideline; the black mark on the legend shows the US standard.</p>
   <p>The marks on the legend's colour bar come from the same WHO guidelines. <b>AQG</b> is the guideline itself. <b>IT‑1 to IT‑4</b> are interim targets: steps towards the guideline for places still far above it. IT‑1 is the loosest (35 µg/m³ for PM2.5, 40 for NO₂) and each step after it is stricter.</p>
  </div>
 </div>
'''

REFS = '''<h2>References</h2>
 <div>
  <div>
   <ol class="refs">
    <li>Shen S, Li C, van Donkelaar A, Jacobs N, Wang C, Martin RV (2024). Enhancing global estimation of fine particulate matter concentrations by including geophysical a priori information in deep learning. <i>ACS ES&amp;T Air</i>. <a href="https://doi.org/10.1021/acsestair.3c00054">doi:10.1021/acsestair.3c00054</a> (satellite PM2.5, 1998–2024)</li>
    <li>Cooper MJ, Martin RV, Hammer MS et al. (2022). Global fine-scale changes in ambient NO₂ during COVID-19 lockdowns. <i>Nature</i> 601, 380–387. <a href="https://doi.org/10.1038/s41586-021-04229-0">doi:10.1038/s41586-021-04229-0</a> (satellite NO₂, 2005–2024)</li>
    <li>Meng J, Li C, Martin RV, van Donkelaar A, Hystad P, Brauer M (2019). Estimated long-term (1981–2016) concentrations of ambient fine particulate matter across North America from chemical transport modeling, satellite remote sensing, and ground-based measurements. <i>Environ. Sci. Technol.</i> 53, 5071–5079. <a href="https://doi.org/10.1021/acs.est.8b06875">doi:10.1021/acs.est.8b06875</a> (PM2.5, 1990–1997)</li>
    <li>Horálek J et al. European air quality maps (annual ETC reports), regression – interpolation – merging mapping, e.g. <a href="https://www.eionet.europa.eu/etcs/etc-he/products/etc-he-products/etc-he-reports/etc-he-report-2024-4-air-quality-maps-of-eea-member-and-cooperating-countries-for-2022-pm10-pm2-5-o3-no2-nox-and-bap-spatial-estimates-and-their-uncertainties">ETC HE Report 2024/4</a> (the station-correction method)</li>
    <li>Roberts DR et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. <i>Ecography</i> 40, 913–929. <a href="https://doi.org/10.1111/ecog.02881">doi:10.1111/ecog.02881</a></li>
    <li>Novotny EV, Bechle MJ, Millet DB, Marshall JD (2011). National satellite-based land-use regression: NO₂ in the United States. <i>Environ. Sci. Technol.</i> 45, 4407–4414. <a href="https://doi.org/10.1021/es103578x">doi:10.1021/es103578x</a></li>
    <li>Hystad P, Setton E, Cervantes A et al. (2011). Creating national air pollution models for population exposure assessment in Canada. <i>Environ. Health Perspect.</i> 119, 1123–1129. <a href="https://doi.org/10.1289/ehp.1002976">doi:10.1289/ehp.1002976</a></li>
    <li>Bechle MJ, Millet DB, Marshall JD (2015). National spatiotemporal exposure surface for NO₂: monthly scaling of a satellite-derived land-use regression, 2000–2010. <i>Environ. Sci. Technol.</i> 49, 12297–12305. <a href="https://doi.org/10.1021/acs.est.5b02882">doi:10.1021/acs.est.5b02882</a></li>
    <li>Chen J, Hoek G (2020). Long-term exposure to PM and all-cause and cause-specific mortality: a systematic review and meta-analysis. <i>Environ. Int.</i> 143, 105974. <a href="https://doi.org/10.1016/j.envint.2020.105974">doi:10.1016/j.envint.2020.105974</a></li>
    <li>Huangfu P, Atkinson R (2020). Long-term exposure to NO₂ and O₃ and all-cause and respiratory mortality: a systematic review and meta-analysis. <i>Environ. Int.</i> 144, 105998. <a href="https://doi.org/10.1016/j.envint.2020.105998">doi:10.1016/j.envint.2020.105998</a></li>
    <li>World Health Organization (2021). WHO global air quality guidelines. <a href="https://www.who.int/publications/i/item/9789240034228">who.int</a></li>
    <li>Schiavina M et al. GHS-POP R2023A: GHS population grid, multitemporal. European Commission, Joint Research Centre.</li>
    <li>Hoesly R, Smith SJ et al. (2024). CEDS v_2024_07_08 release emission data. Zenodo. <a href="https://doi.org/10.5281/zenodo.12803197">doi:10.5281/zenodo.12803197</a></li>
   </ol></div>
 </div>
'''

FOOT = '''<h2>Data, sources and code</h2>
 <p class="links"><a href="https://www.epa.gov/aqs">US EPA Air Quality System</a> · <a href="https://www.canada.ca/en/environment-climate-change/services/air-pollution/monitoring-networks-data/national-air-pollution-program.html">Canada NAPS</a> · <a href="http://www.aire.cdmx.gob.mx/">Mexico City SIMAT</a> · <a href="https://www.airnow.gov/">U.S. EPA AirNow</a> · <a href="https://sites.wustl.edu/acag/datasets/">ACAG</a> · <a href="https://atmosphere.copernicus.eu/">CAMS</a> · <a href="https://www.who.int/publications/i/item/9789240034228">WHO guidelines 2021</a> · <a href="https://human-settlement.emergency.copernicus.eu/">GHSL population (JRC)</a> · <a href="https://www.pnnl.gov/projects/ceds">CEDS emissions</a> · <a href="https://data.worldbank.org/">World Bank population and death rates</a> · <a href="https://data.cdc.gov/d/bi63-dtpu">CDC state death rates</a> · <a href="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1310071001">Statistics Canada death rates</a> · <a href="https://www.inegi.org.mx/">INEGI death rates</a> · <a href="https://firms.modaps.eosdis.nasa.gov/">NASA FIRMS</a> · <a href="https://lpdaac.usgs.gov/products/mcd64a1v061/">MODIS burned area (MCD64A1)</a> · <a href="https://earthengine.google.com/timelapse/">Earth Timelapse</a> · <a href="https://dataspace.copernicus.eu/">Sentinel-2 (Copernicus)</a> · <a href="https://esa-worldcover.org/">ESA WorldCover</a> · <a href="https://overturemaps.org/">Overture Maps</a> · <a href="https://www.naturalearthdata.com/">Natural Earth</a> · <a href="https://github.com/hyphae-splice/air-atlas">GitHub</a></p>
 <p class="lic" data-i18n="lic">US monitor data: US Environmental Protection Agency, Air Quality System (public domain). Canadian monitor data: Environment and Climate Change Canada, National Air Pollution Surveillance programme, Open Government Licence – Canada. Canadian monitor data 1990–2004 are annual means computed from NAPS hourly files (stations with at least 75 % of hours). Mexico City monitor data 1988–2025: Secretaría del Medio Ambiente de la Ciudad de México (SEDEMA), Sistema de Monitoreo Atmosférico, RAMA network; annual means computed from the hourly files (at least 75 % of hours). Monitor readings of the last 24 hours: U.S. EPA AirNow and its partner agencies in the US, Canada and Mexico; preliminary data, not validated. Satellite PM2.5 and NO₂: Atmospheric Composition Analysis Group, Washington University in St. Louis (PM2.5 CC BY 4.0). PM2.5 1990–1997: Meng et al. 2019, CC BY 4.0. Contains modified Copernicus Atmosphere Monitoring Service information 2025–2026 (used to test the ozone and SO₂ maps, and for the forecast: the CAMS global atmospheric composition forecast). Population: GHSL (European Commission, JRC) and World Bank, CC BY 4.0. Baseline death rates: World Bank (national), US Centers for Disease Control and Prevention (states), Statistics Canada (provinces, Open Government Licence – Canada) and INEGI (Mexican states). Emissions: Community Emissions Data System (CEDS v2024_07_08, Hoesly et al.), CC BY 4.0. Fire data: NASA FIRMS (VIIRS active fires) and MODIS MCD64A1 burned area (NASA LP DAAC), NASA open data. Map and labels © <a href="https://carto.com/attributions">CARTO</a>, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL). Satellite photos: Google Earth Timelapse (Google, Landsat, Copernicus), CC BY 4.0; 2023–25 photos contain modified Copernicus Sentinel data. Street-level NO₂: roads and land use from Overture Maps / OpenStreetMap (ODbL) and ESA WorldCover 2021 (CC BY 4.0). Natural Earth: public domain. Place search: Photon by komoot, data © OpenStreetMap contributors (ODbL).</p>
'''

# timeline policy markers: built by tools/build/policies_na.py (evidence + our monitors' before/after)
import json as _json, os as _os
POLICIES = _json.load(open(_os.path.join(_os.path.dirname(__file__), 'na_policies.json')))
