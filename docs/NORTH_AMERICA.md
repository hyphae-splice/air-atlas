# North America page: plan and status

Live at [airatlas.cc/north-america/](https://airatlas.cc/north-america/), listed in the region switcher and the sitemap. Same page code as Europe, driven by a region settings file.

**Status (1 Dec 2026).** Maps 1990–2025 for PM2.5, NO₂, PM10, ozone and SO₂ with station correction and held-out errors; 80 metro areas with their own pages and CSVs; health toll by country and by state, province and territory (91); Mexican monitors (SINAICA/AirNow via OpenAQ); Canadian monitors from 1990 (NAPS hourly files 1990–2004, annual summaries from 2005); emissions by sector (CEDS) and wildfires (FIRMS active fires daily, MODIS burned area 2001–2025); satellite photos with 1 km detail and street-level city windows; the forecast in US AQI. Not yet: ozone and SO₂ far from monitors (the maps fade out there). The sections below are the build log, oldest first.

## Region and grids
- Area: lat 15–60°N, lon 130–60°W (contiguous US, southern Canada, Mexico). Alaska, Hawaii and Puerto Rico later.
- Grids: 0.1° (450 × 700, same scale as Europe's 360 × 700), then 1 km for the health toll and zoomed-in detail.
- Units: µg/m³ throughout; gases converted from ppb at 20 °C as the EU does (NO₂ × 1.91, SO₂ × 2.66).

## Stage 1: data foundations (started 28 Nov 2026)
| Item | Status |
|---|---|
| US EPA AQS annual means 1990–2025 → station files (`tools/build/na_stations.py`) | done: PM2.5 2,398 monitors, PM10 2,853, NO₂ 1,074, SO₂ 1,468; near-road and microscale monitors labelled `urban traffic` and kept out of the background correction |
| Satellite PM2.5 (ACAG V6.GL.03, 0.1°), 1998–2024 | done (cropped from the global files) |
| Satellite NO₂ (ACAG SatNO₂ V4.GL.01, monthly 0.01°), 2005–2024 (`tools/build/na_no2_extract.py`) | done: 240 months, annual means at 0.1° (ppb × 1.88, as for Europe) and 1 km for 2024 |

First check, satellite PM2.5 vs US background monitors (0.1° cell, not yet held out):

| Year | Monitors | R² | Bias | RMSE | Monitor mean |
|---|---|---|---|---|---|
| 2000 | 627 | 0.80 | −0.62 | 1.89 | 12.8 |
| 2005 | 1,053 | 0.85 | −0.38 | 1.65 | 11.5 |
| 2010 | 1,107 | 0.73 | −0.24 | 1.64 | 9.0 |
| 2015 | 1,092 | 0.62 | +0.06 | 1.53 | 7.8 |
| 2020 | 1,020 | 0.56 | +0.00 | 2.00 | 7.8 |
| 2024 | 1,091 | 0.55 | +0.37 | 1.51 | 6.7 |

Satellite NO₂ vs US background monitors (0.1° cell):

| Year | Monitors | R² | Bias | RMSE | Monitor mean |
|---|---|---|---|---|---|
| 2005 | 352 | 0.70 | −15.1 | 17.8 | 34.8 |
| 2010 | 317 | 0.67 | −11.8 | 14.5 | 26.2 |
| 2015 | 336 | 0.71 | −8.8 | 11.8 | 21.6 |
| 2020 | 338 | 0.70 | −6.9 | 10.0 | 18.7 |
| 2024 | 311 | 0.65 | −6.8 | 9.9 | 18.5 |

At 1 km (2024) the bias is still −6.1 µg/m³ (R² 0.73), against −1.9 for Europe's raw satellite map and background stations in 2019. US NO₂ monitors sit closer to traffic than EEA background stations, even outside the near-road network, so the satellite map reads low against them; the station correction is essential here, and the area-type split (urban / rural) matters more than in Europe.

ACAG uses many of these monitors in its own calibration, so these are upper bounds on accuracy. The held-out test comes with the station correction (stage 2), using the same spatial block cross-validation as Europe.

## Stage 2: complete the maps (started 28 Nov 2026)
| Item | Status |
|---|---|
| Canada NAPS annual means 2005–2024 (`tools/build/na_naps.py`) | done: PM2.5 322 stations, NO₂ 258, SO₂ 234, PM10 124; NAPS site types mapped to traffic / industrial / urban / suburban / rural background. 1990–2004 needs the hourly files. |
| US ozone, WHO peak season, 1990–2025 (`tools/build/na_o3.py`) | done: 2,414 monitors, about 1,150–1,200 a year; median about 88 µg/m³ |
| PM2.5 1990–1997 from Meng et al. 2019 (CC BY 4.0) | downloaded and averaged to 0.1°. 1990→1998 change at 353 PM10 sites: Meng PM2.5 −22%, PM10 monitors −20% (MERRA-2: −7%). Meng reads about 14% below ACAG V6 in 1998 (R² 0.69 across cells), so early years are scaled to join at 1998 (`tools/build/na_pm25_early.py`: 1998 ratio smoothed over ~50 km, median ×1.11). After the join, 1998 matches the satellite map (mean 7.49 vs 7.46 µg/m³, R² 0.93). Land mean: 1990 8.9, 1997 7.0, 1998 7.5 (1998 was a heavy fire-smoke year). |

| NO₂ 1990–2004 (`tools/build/na_no2_early.py`) | done: 2005 satellite map × the local change at monitors since 2005 (kernel 300 km, shrunk to the continental median). 1990 is 40% above 2005 at the median monitor; leave-one-out error of that ratio 6–15%. Canada has no monitor data before 2005 here, so it follows nearby US monitors. |
| PM10 base maps 1990–2024 (`tools/build/na_pm10.py`) | done: PM2.5 map × the local PM10/PM2.5 ratio at ~300–400 co-located sites (median ratio 1.7 in 1999 rising to 2.5 in 2024 as PM2.5 fell faster). Leave-one-out PM10 error 10–15% at those sites; against all ~600–800 PM10 monitors R² 0.16–0.46 before station correction (Europe's model base: 0.31–0.51). |
| Ozone and SO₂ base maps | done (see below; CAMS EAC4 2003–2025 is now on the `cams-data` branch, tested and not used for ozone and SO₂). Original note: `cams-global.yml` fetches CAMS EAC4 monthly means for 2003–2024 (lowest model level, 0.75°). Run it after the European CAMS run finishes (the data store queues requests per user); the EAC4 licence must be accepted once on the ADS dataset page. Ozone before 2003 and the fine detail will come from the ~1,100 US ozone monitors. |

Still to do in stage 2:

- Early NO₂ 1990–2004 from the 2005 satellite pattern carried back with the station trend. MERRA-2 is not used for trends (it shows +4% for US PM2.5 2000–2020 where monitors show −45%).
- ~~PM10, ozone, SO₂ base maps~~ done: CAMS tested and rejected for ozone and SO₂ (below).
- ~~Station correction and spatial block cross-validation~~ done, see the stage 2 result below.

## Stage 2 result: station correction and held-out errors (29 Nov 2026)
Same method as Europe (`tools/build/na_resid_cv.py`): base map × a smooth correction from log(monitor / base) at background monitors, either one field or separate rural and urban fields blended by population density (GHSL 2020 at 1 km via Earth Engine, `na_popdens.py`). Every monitor is predicted with its whole 2 × 2° block left out (5 folds, 1990–2025, US EPA AQS and Canada NAPS). Settings (kernel length, damping, median shrink, split) are chosen by the lowest held-out RMSE. Base maps: `na_base.py`; final maps: `na_build.py` (`dl/na/fin.npz`, plus distance to the nearest monitor in `near.npz`).

| Pollutant | Base map | Monitor-years | R² before → after | MAE µg/m³ | Bias | Chosen |
|---|---|---|---|---|---|---|
| PM2.5 | satellite (ACAG V6) / Meng 1990–97 | 30,273 | 0.76 → **0.79** | 1.2 → **1.1** | -2% → -2% | rural/urban split, L 150 km |
| NO₂ | satellite (ACAG SatNO₂) / carried back 1990–2004 | 14,026 | 0.30 → **0.80** | 12.3 → **6.6** | -42% → -6% | one field, L 40 km |
| PM10 | PM2.5 × PM10/PM2.5 ratio | 26,973 | 0.27 → **0.40** | 5.3 → **5.0** | -11% → -5% | one field, L 80 km |
| Ozone (peak season) | monitors only | 40,408 | 0.07 → **0.46** | 10.8 → **7.6** | -1% → -0% | one field, L 80 km |
| SO₂ | monitors only | 16,871 | 0.33 → **0.55** | 7.0 → **5.5** | -13% → -6% | one field, L 80 km |

Held-out R² / MAE (µg/m³) by period and by area type:

| Pollutant | 1990–99 | 2000–09 | 2010–19 | 2020–25 | Rural | Suburban | Urban |
|---|---|---|---|---|---|---|---|
| PM2.5 | 0.83 / 1.3 | 0.83 / 1.1 | 0.67 / 1.1 | 0.62 / 1.1 | 0.76 / 1.1 | 0.79 / 1.1 | 0.75 / 1.1 |
| NO₂ | 0.73 / 8.9 | 0.71 / 7.3 | 0.68 / 5.3 | 0.64 / 4.9 | 0.59 / 5.0 | 0.77 / 6.9 | 0.75 / 7.5 |
| PM10 | 0.36 / 5.0 | 0.32 / 5.3 | 0.45 / 4.5 | 0.48 / 4.9 | 0.33 / 5.5 | 0.42 / 4.8 | 0.38 / 4.8 |
| Ozone (peak season) | 0.33 / 10.6 | 0.43 / 7.7 | 0.52 / 6.2 | 0.59 / 5.7 | 0.51 / 6.9 | 0.45 / 7.7 | 0.38 / 9.2 |
| SO₂ | 0.40 / 9.2 | 0.46 / 5.8 | 0.10 / 2.6 | -0.01 / 2.2 | 0.36 / 6.3 | 0.65 / 5.5 | 0.65 / 4.7 |

What this shows:
- **PM2.5** is the strongest map: the satellite base already fits (R² 0.76) and the correction mainly removes the rural/urban bias (rural +6% → +1%, urban −5% → −3%).
- **NO₂** needs the correction most: the satellite map reads about 40% low against US monitors (they sit closer to traffic than EEA background stations). After correction the bias is −6% and R² 0.80. A short kernel (40 km) wins: NO₂ varies city by city.
- **PM10** stays weak (R² 0.40), as in Europe: coarse dust is local and monitors are noisy.
- **Ozone and SO₂: the CAMS reanalysis makes things worse.** With EAC4 as the base, held-out R² is 0.34 for ozone and 0.40 for SO₂; with a flat base (monitors only) it is 0.46 and 0.55. EAC4's 0.75° cells and its ozone bias (about −23% against the WHO peak-season measure, which uses daily 8-hour maxima) don't help at monitor scale. So both maps are interpolated from monitors, and the page should fade them where the nearest monitor is far (`near.npz`), especially in Mexico and northern Canada.
- **SO₂ after 2010** can't be mapped between monitors (R² about 0): levels are low (2–3 µg/m³, far below the 20 µg/m³ level) and dominated by single plants. The map is a broad picture; the monitors themselves are the reliable part. Its bias (−26 to −42%) comes from a few very high monitors next to plants.
- Final maps checked against all background monitors (in-sample, 2024): R² PM2.5 0.63, NO₂ 0.81, PM10 0.63, ozone 0.77, SO₂ 0.18. The correction is computed on a 0.2° grid and interpolated to 0.1° (it varies over 40 km or more).
- Caveat for PM10: in the 2023–24 Canadian smoke the PM10 base takes the US PM10/PM2.5 ratio (about 2.5), which overstates smoke PM10 (smoke is mostly fine particles); there are few Canadian PM10 monitors to correct it. To revisit before the page shows PM10 for Canada.
- Ozone and SO₂ are only shown within about 250 km of a monitor (see `near.npz`); elsewhere the page will show no colour rather than an extrapolation.
- Mexico had no monitor data in this set at first; SINAICA and AirNow monitors (via OpenAQ, 2016–2025) were added on 30 Nov 2026.

## Stage 3 progress: the page (preview, 30 Nov 2026)
Originally live but unlisted; made public on 30 Nov 2026 (indexed, in the sitemap and the region switcher).

- **One page code for every region.** `tools/make_region.py north_america` builds `site/north-america/index.html` from the Europe page: it swaps the blocks marked `<!--r:…-->` (title and description, header, Using the map, What's in the air, References, footer), the region settings and the policy markers, and fails if a block is missing. The deploy workflow runs it before every deploy, and `tests/test_na.py` checks the committed page matches a fresh build.
- **Region settings** (`tools/regions/north_america.py`): azimuthal equal-area projection centred on 97° W, 40° N; data box for the edge fade; default city; country names; source labels; which features exist (`feat`: forecast, fires, photos, health, emissions all off for now); which sources count as estimates (striped bars: Meng PM2.5 before 1998, carried-back NO₂ before 2005).
- **Data** (`tools/build/na_export.py`): 8-bit maps per pollutant and year at 0.1° (12 MB), monitor files, 80 metro areas (`na_cities.py`: 60 US, 9 Canada, 10 Mexico, San Juan) sampled from the final maps, the 80-city averages, the share of people within the WHO level (GHSL population), and the held-out errors. Ozone and SO₂ are blank more than 250 km from a monitor.
- **Borders**: Natural Earth 1:50m countries, US states and Canadian provinces (`tools/build/na_borders/make_topo.js`, 128 kB).

Still to do for the page:
- ~~Ozone for Canada~~ 2005–2024 done (`na_naps_o3.py`, from the NAPS annual summaries' monthly means of daily 8-hour maxima): 320 stations, about 190–216 a year. Canadian monitors read 5% above US monitors within 40 km (184 pairs). Held-out ozone R² 0.46 → 0.49. Before 2005 Canada still needs the NAPS hourly files.
- Mexico monitors (SINAICA) for all pollutants; until then Mexico's PM2.5 and NO₂ are satellite-only, and its early NO₂ (before 2005) follows US monitor trends.
- PM10 in wildfire smoke (see above).
- Health toll (CDC WONDER, Statistics Canada, INEGI death rates), policy markers, satellite photos, the Today tab (AirNow), wildfires (FIRMS for the region), emissions (CEDS for US, CA, MX).
- Finer detail (1 km) around cities, as for Europe.
- Then link it from the Europe page and remove noindex.

## Data sources for the gaps (researched 30 Nov 2026)
| Gap | Source | Notes |
|---|---|---|
| Canada ozone 2005–2024 | NAPS annual summary files already downloaded (`dl/naps/<year>/…AnnualO3`) | The DMax8hr sheet has monthly means of the daily maximum 8-hour average per station: exactly what the WHO peak-season measure needs (highest 6-month running mean). No new download. |
| Canada, all pollutants 1990–2004 | NAPS hourly continuous data, Open Government Portal / ECCC data catalogue (Open Government Licence – Canada) | Hourly files by year and pollutant; the community toolbox `napsdataanalysis` (GitHub) automates download. |
| Mexico, all pollutants | SINAICA (INECC national system, 100+ stations; validated data at sinaica.inecc.gob.mx/data.php?tipo=V; R package `rsinaica`) | Coverage varies by station and year; check the licence before publishing (Mexican open data normally uses the Libre Uso MX terms). |
| Mexico City 1986– | SIMAT / RAMA hourly database, aire.cdmx.gob.mx and datos.cdmx.gob.mx (R package `aire.zmvm`) | The longest record in the region: ozone, NO₂, SO₂, PM10 since 1986, PM2.5 since 2003. Licence to confirm. |
| Guadalajara | Jalisco open data, historical air quality CSVs (datos.jalisco.gob.mx) | Licence not stated on the portal: ask before use. |
| Any gaps left | OpenAQ archive on AWS (`openaq-data-archive`, anonymous access) | Licences vary by provider. |
| PM10 in smoke | Method change, no new data: take the PM10/PM2.5 ratio from co-located NAPS sites in Canada and cap it where PM2.5 is unusually high (smoke is mostly fine particles) | |
| Health toll, US | CDC WONDER, deaths and population by county 1999– | Use restricted to statistical reporting; never show counts or rates based on 9 or fewer deaths. County totals are fine for the EEA-style method. |
| Health toll, Canada | Statistics Canada tables 13-10-0709 (deaths by province), 17-10-0153 (population change by census division) | Statistics Canada Open Licence. |
| Health toll, Mexico | INEGI registered deaths 1990–2024 by state and municipality (microdata and open data) | INEGI open terms. |
| Satellite photos | Google Earth Timelapse annual mosaics 1984–2022 on Earth Engine, global, CC BY 4.0 (same as Europe); Sentinel-2 for 2023– and city windows | Same scripts as Europe with a North America box. |
| Forecast tab | CAMS global forecast, 0.4°, hourly, from the Atmosphere Data Store (Open-Meteo as the fallback); current readings from AirNow's public file products (no key; data marked preliminary; credit the agencies) | Canada's AQHI feed from the MSC Datamart is an option. |
| Wildfires | NASA FIRMS VIIRS active fires and MODIS MCD64A1 burned area (both global; same scripts as Europe) | |
| Emissions | CEDS v_2025_03_18 by country and sector, 1750–2023, CC BY 4.0 (covers US, CA, MX) | Same chart as Europe. |

## Stage 3: the page
- Region settings: projection (Albers equal-area), borders, the largest ~80 metro areas, the satellite photo windows.
- Health toll: county death rates (CDC WONDER), Statistics Canada and INEGI for Mexico, GHSL population.
- Forecast tab: CAMS global forecast (Atmosphere Data Store), EPA AirNow file products for current monitor readings.
- Satellite photos: Timelapse covers the region; Sentinel-2 windows for the metro areas as for Europe.

## Health toll (`tools/build/na_health.py`)

Same method as the Europe page (EEA approach): PM2.5 RR 1.08 (1.06–1.09) per 10 µg/m³ above 5; NO₂ RR 1.02 (1.01–1.04) per 10 µg/m³ above 10. Exposure is the station-corrected 10 km map taken to 1 km (bilinear; coastal cells use the nearest land value) and weighted by GHSL 2020 population at 1 km, scaled over time by World Bank population. Baseline deaths: World Bank crude death rate × 0.95; the rate is spread over each country's states and provinces in proportion to their own crude death rates, keeping the national mean: US states from CDC all-cause deaths 2015–2017 over GHSL population; Canadian provinces and territories from Statistics Canada table 13-10-0710-01 (mean 2015–2019); Mexican states from INEGI's *Estadísticas de Defunciones Registradas 2023* (chart 4, deaths per 100,000 by state of residence). Boundaries: Natural Earth 10m admin-1.

The health section shows **states & provinces** by default (91 inside the map area), or **countries**. The list scrolls and ends level with the chart and its caption. Per-100,000 rates are crude, not age-standardised, so places with older populations rank higher partly for that reason (the note saying so under the list was removed on 1 Dec 2026 to keep the panel short; this caveat stays here). Regional sums match the country totals to within 0.3% (cells on borders and at the coast).

Results, 2019 (PM2.5 central, range): US 46,700 (35,500–52,200), Canada 2,300 (1,700–2,600), Mexico 58,400 (44,800–65,000). Mexico's figure uses the SINAICA/AirNow monitors (OpenAQ) to correct the satellite PM2.5. 2020–21 rise with the COVID-19 jump in baseline deaths; 2023 with the Canadian wildfire smoke.

## Mexican monitors (`fetch_openaq_mx.py`, `na_mx.py`)

INECC's SINAICA network and AirNow sites in Mexico via OpenAQ, yearly means 2016–2025 for PM2.5, PM10, NO₂ and SO₂ (the ozone measure can't be made from yearly means). OpenAQ's SINAICA feed has gaps, so station-years need ≥ 60% time coverage (75% would leave almost nothing before 2025). Added: 69 PM2.5, 93 PM10, 83 NO₂ and 83 SO₂ stations. Held-out R² after adding them: PM2.5 0.78, NO₂ 0.79, PM10 0.41, SO₂ 0.53 (unchanged within noise). Mexico City PM2.5 2023: 20.6 µg/m³.

## Photos (`na_photos.py`, `photos_more.py` via the photos-ee workflow)

Region-wide photo per year 1984–2022 (Google Earth Timelapse, ~3 km), 10° tiles at ~1 km for 2022 (AVIF, in the repo), and 30 m windows around the 80 metros on R2 (`north-america/tlw/<year>/<k>.avif`, made by running the photos-ee workflow with region `north-america`). 2023–2025 show the 2022 region-wide photo: a continental Sentinel-2 median doesn't blend with Timelapse at that scale.

## Forecast (`tools/forecast_cams.py north-america`, twice a day; 3 Dec 2026)

The CAMS global atmospheric composition forecast from the Copernicus Atmosphere Data Store at 0.4°, hourly, yesterday to +3 days, shown as the US AQI (EPA, PM2.5 breakpoints of 2024) computed from the concentrations; gases are converted from mass mixing ratios on the lowest model level with the air density. Official monitors of the last 24 hours come from AirNow's public hourly observation files (`tools/live_stations_na.py`, about 1,700 monitors in the US, Canada and Mexico; preliminary data, credited to the agencies). Details and the check against the monitors: METHODS.md section 23. Until 3 Dec 2026: CAMS via Open-Meteo on a 1° grid (`tools/refresh_live_na.py`, now the fallback) and no monitors.

## Sea in 1990–1997 (`sea_mask.py`, run by `na_export.py`)

The Meng et al. reconstruction used for PM2.5 before 1998 also covers the sea; the satellite PM2.5 from 1998 covers land only. PM2.5 and PM10 (made from it) for 1990–1997 are cut to the area the 1998–2000 maps cover, so the ocean doesn't switch off in 1998. Same fix as Europe's NO₂ before 2005.

## Canada 1990–2004, emissions and wildfires (1 Dec 2026)
- **Canadian monitors 1990–2004.** `tools/build/naps_hourly.py` reads the NAPS hourly files for 1990–2004 (ECCC data catalogue), keeps stations with at least 75 % of the year's hours and writes annual means (ozone: the WHO peak-season metric from the hourly values); `tools/build/na_naps_early.py` merges them into the station files with the same site types as `na_naps.py`. Checked on 2005, where both the hourly files and the official annual summaries exist: median ratio 1.000 at the same stations for NO₂, SO₂, PM2.5 and PM10 (mean difference 0.05–0.3 µg/m³) and ozone within 1 µg/m³. This adds about 5,000 station-years (NO₂ 1,197, SO₂ 1,014, ozone 1,876, PM2.5 474 from 2000, PM10 451 from 1995). Then `na_resid_cv.py` (pm, no2, pm10, o3 flat, so2 flat), `na_build.py`, `na_reach.py`, `na_export.py`, `na_health.py`. The held-out test re-chose the settings for NO₂ (L 40 → 80 km, damping 1 → 3), ozone (L 80 → 150 km) and SO₂ (Europe-wide bias term on); overall NO₂ bias improved from −5.5 % to −3.7 %. Canadian cities' 1990s values were overstated before (no monitors to anchor them): Toronto NO₂ 1990 63.9 → 47.7 µg/m³, SO₂ 41.5 → 18.6; Montreal ozone 1990 94.8 → 78.0. US and Mexican values and every year from 2005 are unchanged.
- **Emissions panel.** `tools/build/ceds_export.py north_america site/north-america/ceds.json` (the same sector grouping as Europe; the script reproduces Europe's file). US NOₓ 2022: 6.8 Mt; SO₂: 1.7 Mt.
- **Wildfires.** `tools/build/fires_burned.py north_america site/north-america` (MODIS MCD64A1 on the 0.1° grid, 2001–2025; 2023: about 143,000 km² burned inside the map area) and `tools/fires_now.py site/north-america` in the daily workflow (FIRMS VIIRS regional files for the US, Canada and Central America, the global file only if none of those can be read).

## State and province averages on the map (1 Dec 2026)
`na_health.py` also writes `regions.json` (population-weighted mean of every pollutant, every year, for the 91 states, provinces and territories) and `regions.png` (the state index of each 0.1° map cell, first row = south like the map layers). Hovering the map shows, under the value at the pointer, "<state>, where people live: <value>" for the pollutant and year shown. Both files load on the first hover.

## Mexico City monitors 1988–2025 (`tools/build/na_cdmx.py`, 1 Dec 2026)
SEDEMA's SIMAT publishes the RAMA network's hourly data for every year from 1986 as one zip per year (`descargas/Opendata/Bases_publicas/RAMA/<yy>RAMA.zip`, an .xls per pollutant) with a station catalogue. Yearly means need ≥ 75 % of hours, as for AQS and NAPS; ppb converted at 20 °C; ozone as the WHO peak-season metric from the hourly data. Run after `na_mx.py` (it starts from its own snapshot, `dl/na/st_pre_cdmx`). Added 2,345 station-years: NO₂ 571 (from 1988), SO₂ 697 (1988), ozone 506 (1988), PM10 364 (1995), PM2.5 207 (2004); 21 SINAICA copies of the same monitors were taken over, keeping RAMA's official values. City medians: NO₂ 97 µg/m³ in 1990 (3 stations) → 61 in 1995 → 44 in 2025; SO₂ 150 → 43 → 8; PM2.5 30 in 2005 → 19 in 2025. Licence: the site gives none (footer "Derechos reservados"); credited in the page, permission to be confirmed with SEDEMA (calidadaire@sedema.cdmx.gob.mx).

NO₂ correction settings: with RAMA included, the block cross-validation switched to a 300 km kernel with little damping (RMSE 9.53 vs 10.77 for the previous 80 km, damping 3, shared shift). The switch comes from Mexico City alone: its ~20 monitors sit in one 2° × 2° block and are held out together, which never happens in the real map, and without them the test picks 80 km / damping 3 again (held-out R² 0.773, MAE 6.78 µg/m³). The 300 km kernel also raised Los Angeles NO₂ 2010 from 70 to 84 µg/m³ (monitor median 46). So NO₂ keeps the settings chosen without RAMA (`work/na_cv_no2.json` notes this) while RAMA monitors are used in the correction. `na_resid_cv.py` now records every setting's score (`grid`) and takes `STDIR` (another station set) and `BASE` (another starting map) for tests like these.

## Tested and not adopted (1 Dec 2026)
- **Anenberg & Mohegh global surface NO₂ (1 km; 1990, 1995, 2000, 2005)** as the 1990–2004 starting map instead of the 2005 satellite map carried back with monitor trends. Block cross-validation on the same monitors: held-out R² 0.759 → 0.747 and MAE 6.91 → 7.14 µg/m³ overall, 1990s R² 0.663 → 0.622. Its trend is too flat: at Mexico City's monitors it gives 55–58 µg/m³ for 1990–2005 where they measured 97 → 63.
- **Satellite NO₂ change for 2025** (TROPOMI 2025 ÷ 2024 annual columns from Earth Engine; TEMPO is the same kind of column data for North America only and needs a NASA Earthdata login). At 293 background monitors with both years the satellite change has no correlation with the measured change (r = 0.0; the same for 2023 → 2024), and using it raises the error (MAE of the log change 0.148 → 0.163). 2025 keeps the 2024 pattern plus the 2025 monitor correction.

## Sharper photos for towns and cities (from 1 Dec 2026)
- **Town windows:** 353 more 28 km, ~30 m windows around towns of 100,000+ people (GeoNames; 214 US, 95 Mexico, 44 Canada), each at least 11 km from another window, as for Europe's 617 (`tools/build/na_towns.py` → `data/na_town_windows.json`, appended after the 80 city windows in `data/na_windows.json` so the city windows keep their numbers). Same years as the city windows: 1990, 1995, 2000, 2005, 2010, 2015 and 2022 from Timelapse, 2023–25 Sentinel-2 colour-matched to 2022. Shown from about 8× zoom.
- **10 m street-level tiles:** Sentinel-2 at full resolution for the 80 city windows, 2017–2025, each window split 3 × 3 into 834-pixel tiles and colour-matched to the same year's 30 m view (the city window where one exists, otherwise that year's Timelapse view, made on the fly and not kept). Shown from about 64× zoom. `photos_more.py` with `PHOTO_TLH_N=80`.
- Exported on GitHub's machines straight to R2 (`photos-ee.yml`, region `north-america`; resumable, files already on R2 are skipped). About 95 kB per window-year and 74 kB per tile: roughly 335 MB for the towns and 480 MB for the 10 m tiles.
- `na_photos.py meta` lists the town windows and 10 m years only once every file is on R2 (`R2_KEYS=<list of keys>`), so the page never asks for a missing photo. The page's 10 m layer reads North America's tiles from its city windows (`tlh.src = 'tlw'`).
- **City windows every year:** the 80 city windows are also exported for every Timelapse year between the anchors (1991–2021, `tlwc` in `photos-ee.yml`; about 2,080 files, 200 MB), like Europe's city windows. The page reads them from `tlw.cy` (years the city windows have) and `tlw.nc` (the first 80 windows are cities); towns keep the anchor years.

## Policy markers

Six laws and decisions are marked under the timeline, built by `tools/build/policies_na.py` into `tools/regions/na_policies.json` (loaded as `POLICIES` by `tools/regions/north_america.py`). Each card gives what the policy did, what a published study or official evaluation measured, and a before/after from our own stations, calculated as for Europe (METHODS.md §9): the same stations in both three-year periods (at least two years each), 2020 never used, and a comparison area over the same years. The Mexico City 1991 marker (refinery closure and catalytic converters) was removed on 2 Dec 2026.

| Year | Policy | Measured here | Comparison area | Published evidence |
|---|---|---|---|---|
| 1995 | Acid Rain Program caps power-plant sulphur | SO2 1992–1994 → 1996–1998: 29.8 → 22.7 µg/m³, **-24%** (357 stations, the eastern US) | -36% (the western US) | [US EPA, Power Sector Programs Progress Report](https://www.epa.gov/node/284904) |
| 2003 | NOx SIP Call cuts summer smog emissions | NO2 2000–2002 → 2005–2007: 43.8 → 36.9 µg/m³, **-16%** (114 stations, the states covered) | -13% (the western US) | [US EPA, Evaluating Ozone Control Programs in the Eastern United States, 2005](https://www.epa.gov/sites/default/files/2015-08/documents/ozonenbp-2004.pdf) |
| 2012 | California makes old diesel trucks clean up | NO2 2009–2011 → 2016–2018: 30.2 → 24.5 µg/m³, **-19%** (72 stations, California) | -14% (the other western states) | [Lawrence Berkeley National Laboratory, 2014](https://newscenter.lbl.gov/2014/12/11/air-pollution-down-thanks-to-californias-regulation-of-diesel-trucks/) |
| 2014 | Ontario closes its last coal power plant | SO2 2003–2005 → 2015–2017: 9.0 → 3.3 µg/m³, **-63%** (6 stations, southern Ontario) | -84% (the neighbouring US states) | [Fraser Institute, via Fraser Forum](https://fraserinstitute.org/node/11466) |
| 2015 | Low-sulphur ship fuel off North American coasts | SO2 2009–2011 → 2016–2018: 6.4 → 2.1 µg/m³, **-67%** (35 stations, 25 km of 15 major ports) | -57% (the rest of North America) | [Anastasopolos et al., Environment and Climate Change Canada, 2021](https://science.gc.ca/site/science/en/node/875) |
| 2015 | Power-plant toxics and cross-state rules take effect | SO2 2012–2014 → 2016–2018: 6.2 → 2.8 µg/m³, **-54%** (210 stations, the eastern US) | -25% (the western US) | [US EPA, Power Sector Programs Progress Report](https://www.epa.gov/node/284904) |

Ontario is measured with SO₂, not PM2.5: Canada's NAPS network changed PM2.5 instruments around 2010–13, which raised readings and makes a before/after across those years unreliable (Ontario PM2.5 rose 15% from 2010–12 to 2015–17 while neighbouring US states fell 18%). Not added: Tier 2 vehicle standards (2004–09) and the 2007 heavy-duty diesel rule, which have no single start date or area to compare.

## SO₂ around isolated city networks

SO₂ is mapped from monitors only (no satellite base), and the map is shown up to 250 km from the nearest monitor. Where one city's monitors are the only ones for 250 km, that spread copied the city's readings across the whole region: Mexico City's 1991 levels (about 150 µg/m³ at its monitors) appeared over Puebla, Querétaro and Cuernavaca as a 500 km disc. `tools/build/na_reach.py` now groups monitors into clusters (single linkage at 100 km); a cluster spanning less than 150 km with no other monitor within 250 km counts as an isolated city network, and the map is shown only within 60 km of it. `na_export.py` applies this limit (`dl/na/reach.npz`). It removes about a fifth of the SO₂ map area, all of it far from any monitor: around Mexico City in every year, and around single monitors in the western US and Canada (for example El Paso, Boise, Las Vegas, Winnipeg). Cities with no SO₂ monitor within reach (Puebla, Querétaro, and some years of Denver, San Antonio and Albuquerque) now show no SO₂ value instead of a borrowed one. Other layers are unchanged.

## Street-level NO₂ at 100 m (2 Dec 2026)

The 80 cities get the same 100 m NO₂ layer as Europe, for every year 2005–2025 (METHODS.md section 5 has the method and both regions' cross-validation). Differences from Europe: the 1 km input is ACAG SatNO2 itself (annual means of the monthly 0.01° files already used for the 10 km map, `tools/build/lur_sat_na.py`), because North America has no 1 km map of its own; the model is trained on North American monitors only (AQS, NAPS, SINAICA and Mexico City's network: 3,430 station-years at 329 stations inside the windows, 2005–2024). Held out by whole city, it explains 75% of the variation between stations (traffic sites 59%), with no drift across the period. Eight cities have no monitor inside their window (Mexican cities mostly) and rely on the model alone. Zoomed in, the 100 m windows fade into the 10 km map over their outer 4 km. City pages now open their map on the 100 m layer of the latest year, 20 km across.


## Mexico before 2016: SINAICA's own archive (3 Dec 2026)
OpenAQ's SINAICA feed starts in 2016, so long Mexican records were Mexico City's RAMA only. `tools/build/fetch_sinaica.py`
(workflow `monitor-archives.yml`, 4 shards) asks SINAICA (sinaica.inecc.gob.mx) for validated hourly data (unvalidated only
where a two-year window has none) for its 200 stations (`data/mx/stations_sinaica.csv`, from the rsinaica package, MIT),
PM2.5, PM10, NO₂ and SO₂, 1997–2016, and saves yearly means with hour coverage to `monitor-data:mx/`. Guadalajara has
records from at least 2006, Mexico City's suburbs from 2007, Monterrey from about 2012. Next: merge into the North America
station files and give the Mexico diesel card a comparison area (cities without 15 ppm diesel in 2009).

## Ozone far from monitors (10 Dec 2026)

Ozone had been blank more than 250 km from a monitor (most of northern Canada, Canada before 2005, Mexico). Filling
those areas was tested by leaving whole areas' monitors out, 2010–24 (typical error, µg/m³; flat median / monitors'
smooth ~400 km level / CAMS EAC4 adjusted to the monitors / CAMS × a): Canada north of 50°N 10.9 / 8.7 / 9.2 / 10.7;
all Canada 12.7 / 7.6 / 7.0 / 8.9; US interior West 16.3 / 5.8 / 6.7 / 28.6; Texas + Louisiana 9.9 / 8.1 / 6.8 / 9.8;
Florida 10.5 / 6.9 / 5.8 / 9.5; Mexico City 33.7 / 44.8 / 64.0 / 66.8 (all far too low). Adopted
(`tools/build/na_o3_fill.py`, used by `na_export.py`): on US, Canadian and Puerto Rican land plus a ~30 km coastal
strip, the map blends from the monitor-based map into the CAMS fill between 150 and 350 km from the nearest monitor;
near monitors nothing changes (city values change only where they were blank, and by under 1.5 µg/m³ at a few cities
150–350 km from monitors). Mexico, Central America and the open sea keep the 250 km blanking. Source label "From
monitors, extended"; the how-to text (all six languages) says ozone far from monitors is a broad CAMS-based estimate.
