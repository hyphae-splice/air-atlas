# East Asia page: plan and status

Same page code as Europe and North America, driven by a region settings file (`tools/regions/east_asia.py`, to come). Agreed scope (3 Dec 2026): China (with Hong Kong and Macau), Mongolia, both Koreas, Japan and Taiwan. North Korea appears on the satellite maps only (no monitor data). First version: yearly maps since 1998, monitors, city pages, forecast and health toll; street-level 100 m NO₂ in a second pass.

## Region and grids
- Area: lat 18–54°N, lon 73–146°E (Hainan to Heilongjiang, Xinjiang to Hokkaido). Grid 0.1° (360 × 730, cell centres at .05), rows south to north; 1 km for the health toll and zoomed-in detail later.
- Units: µg/m³; gases from ppb at 20 °C as the EU does (NO₂ × 1.91, SO₂ × 2.66), as for North America.

## Stage 1: data foundations (started 3 Dec 2026)
| Item | Status |
|---|---|
| Satellite PM2.5 (ACAG V6.GL.03, 0.1°, annual 1998–2024), cropped from the global files (`tools/build/ea_pm25.py` → `dl/ea/pm25_sat.npz`) | done. Land mean 18.7 µg/m³ (1998), 25.0 (2008), 21.9 (2023). Beijing cell: 42 (1998), 90 (2013), 46 (2022). |
| Satellite NO₂ (ACAG SatNO₂ V4.GL.01, monthly 0.01°, 2005–2024) | done: `.github/workflows/ea-no2.yml` read the East Asia window from each 780 MB monthly file in five parallel jobs (`tools/build/ea_no2_extract.py`, about 45 minutes); `tools/build/ea_no2_annual.py` makes yearly means at 0.1° (ppb × 1.88 → µg/m³, `dl/ea/no2_sat.npz`) and keeps the 2024 mean at 1 km (`dl/ea/no2_1km_2024.npz`). 2005 → 2024 at the city cells: Beijing 60 → 35, Shanghai 58 → 37, Tokyo 58 → 30, Seoul 57 → 38, Taipei 42 → 20, Ulaanbaatar 19 → 21 µg/m³. |
| Monitors | done for Japan (1990–), China (2015–) and OpenAQ (2023–): `tools/build/ea_stations2.py` → `dl/ea/st/<pm|no2|pm10|so2>.json` (see stage 2). Korea and Taiwan before 2023 still to fetch. |
| CAMS global forecast | ready: `tools/forecast_cams.py` needs only an East Asia box (and the index choice, below). |


## Monitors from OpenAQ and a first satellite check (3 Dec 2026)
`tools/build/fetch_openaq_ea.py --only pm,no2 HK TW MN KR JP` (resumable) fetches yearly means per sensor for 4,410 sensors; `tools/build/ea_stations.py` keeps station-years with ≥ 75 % time coverage, converts ppb at 20 °C, averages sensors at the same site and writes `dl/ea/st_pm.json` / `st_no2.json` in the page's station format. China (7,408 sensors on OpenAQ, mostly the "ChinaAQIData" feed) is left out until its terms are settled.

**Coverage limit.** OpenAQ's Japanese (Ministry of the Environment) and Korean feeds start in 2023, Taiwan's and Hong Kong's are patchy before then, so almost all usable station-years are 2024–2025 (1,805 PM2.5 and 2,139 NO₂ stations; about 1,600–1,900 station-years a year). That is enough to check and correct the recent maps, not to correct the trend since 1998. For the history: Japan's NIES archive (from 1970; GitHub Actions, since the site is not reachable from the workspace), AirKorea's validated yearly data (2001–), Taiwan's MOENV open data (1982–) and Hong Kong's EPD (1990s–).

**Satellite maps against the monitors, before any correction** (station-years with a satellite year, almost all 2024; medians, µg/m³):

| | PM2.5 n | monitors | satellite | ratio | R² | NO₂ n | monitors | satellite | ratio | R² |
|---|---|---|---|---|---|---|---|---|---|---|
| Japan | 921 | 8.4 | 12.0 | 1.44 | 0.24 | 1,218 | 13.1 | 11.7 | 0.89 | 0.49 |
| South Korea | 554 | 14.2 | 19.5 | 1.37 | 0.35 | 556 | 20.8 | 16.2 | 0.78 | 0.56 |
| Taiwan | 209 | 15.2 | 16.8 | 1.11 | 0.67 | 213 | 19.5 | 14.3 | 0.73 | 0.59 |
| Hong Kong | 48 | 17.3 | 16.5 | 0.96 | 0.47 | 49 | 40.6 | 20.8 | 0.51 | 0.02 |
| Mongolia | 14 | 60.4 | 65.7 | 1.09 | 0.09 | 7 | 37.3 | 21.9 | 0.59 | 0.24 |
| All | 1,746 | 10.0 | 13.2 | 1.32 | 0.76 | 2,043 | 16.1 | 13.3 | 0.83 | 0.49 |

The satellite PM2.5 reads about 40 % high in Japan and Korea, and the 0.1° NO₂ cells read low against city monitors, most of all in Hong Kong, where many sites are at the roadside (OpenAQ doesn't give the site type, so roadside and background are mixed here). Both are what the station correction (stage 2, same method as Europe and North America) is for; the 100 m NO₂ layer later handles the street-level contrast.

## Monitor sources (researched 3 Dec 2026)
| Country | Source | Terms | Notes |
|---|---|---|---|
| Japan | NIES "大気汚染常時監視データ", monthly and annual values per station from 1970 and hourly values (tenbou.nies.go.jp/download) | CC BY (Japan's open data portal listing) | About 1,800 stations; NO₂, SPM, Ox, SO₂, PM2.5 (from 2010). Not reachable from the workspace: fetch in GitHub Actions. |
| South Korea | AirKorea final (validated) data (airkorea.or.kr); Seoul's hourly data 1988– on data.seoul.go.kr | Seoul: KOGL type 1 (attribution, commercial use and changes allowed); AirKorea: to confirm | PM2.5 nationally from 2015. |
| Taiwan | MOENV open data platform (data.moenv.gov.tw), hourly and yearly station values | Open Government Data License (compatible with CC BY 4.0) | |
| China | No official historical download from CNEMC. Research archives: University of Leeds dataset with CNEMC station time series (CC BY 4.0); the community archive at quotsoft.net/air (2014–, terms not stated) | Leeds: CC BY 4.0; quotsoft: ask before use | ACAG already calibrates its PM2.5 and NO₂ with these monitors, so the satellite maps are reasonable even without a Chinese station correction. City annual means from the official bulletins could check the city pages. |
| Hong Kong | EPD open data (Hong Kong open data terms) | attribution | Long records (from the 1990s). |
| Mongolia | OpenAQ (Ulaanbaatar: Mongolian agency and the US embassy) | provider terms | |

## Stage 2: station files and correction (8 Dec 2026)
**Station files** (`tools/build/ea_stations2.py`): Japan's NIES annual values (fiscal years filed under the year they start; ≥ 250 valid days; roadside stations typed urban traffic), China's national network from quotsoft.net (2014–2025, ≥ 75 % of hours; NO₂ and SO₂ rescaled to 20 °C: China reported gases at 0 °C until 31 Aug 2018 and at 25 °C after), and OpenAQ (Korea, Taiwan, Hong Kong, Mongolia; Japan only for 2025). An OpenAQ sensor within 300 m of an archive station continues it. Hong Kong's roadside sites (Causeway Bay, Mong Kok) and Taiwan's traffic stations are typed urban traffic; Korea's roadside network can't be told apart in OpenAQ. 274 Chinese station codes have no coordinates in the two station tables and are left out. Station-years in 2024: PM2.5 3,415, NO₂ 3,799, PM10 1,633, SO₂ 2,529; Japan gives about 1,700–1,900 NO₂ and SO₂ station-years a year back to 1990.

**Correction** (`tools/build/ea_resid_cv.py`, `ea_build.py`; the North America method): satellite map × exp(kernel average of log(monitor / satellite) at background monitors), settings chosen by leaving out whole 2° × 2° blocks, scored on 2015–2024 (µg/m³):

| | PM2.5 MAE before | after | NO₂ MAE before | after |
|---|---|---|---|---|
| All | 3.66 | 2.61 | 4.94 | 4.15 |
| China | 3.93 | 3.49 | 5.50 | 4.34 |
| Japan | 3.09 | 1.15 | 4.14 | 3.82 |
| South Korea | 5.64 | 2.00 | 6.10 | 5.44 |
| Taiwan | 2.14 | 1.51 | 5.71 | 4.20 |
| Hong Kong | 1.52 | 1.72 | 18.95 | 11.83 |

PM2.5: 200 km kernel, little damping (300 and 500 km tested, no better); the satellite's 40 % high reading in Japan and Korea goes (bias +3.1 → −0.1 and +5.8 → +0.5). NO₂: 50 km kernel, shrunk to the median. Hong Kong NO₂ stays 12 µg/m³ low when the whole area is left out: its general stations sit among dense traffic, which a 0.1° cell can't resolve; the final maps use its monitors, and the 100 m layer (stage 4) is for the street-level contrast.

Corrected 2024 cells: Beijing PM2.5 38.5 (satellite 45.9), Shanghai 31.0, Tokyo 9.2, Seoul 17.5, Taipei 11.2, Ulaanbaatar 57.5; NO₂ Beijing 32.5, Seoul 41.4, Tokyo 28.1. Output: `dl/ea/fin.npz` (PM2.5 1998–2024, NO₂ 2005–2024), `near.npz`.

**Korea added (9 Dec 2026).** AirKorea's validated hourly data, 2001–2025 (`tools/build/fetch_airkorea.py`, GitHub Actions; one zip of quarterly spreadsheets per year, needing the page's session cookie), gives 693 stations with their network: roadside (도로변대기) → urban traffic, urban (도시대기) → urban background, suburban (교외대기) → suburban background, national background (국가배경농도) → rural background. Coordinates (`tools/build/kr_stations.py` → `data/kr/stations_airkorea.csv`): 608 from the OpenAQ station of the same Korean name within 15 km, 85 by geocoding the address with OpenStreetMap Nominatim. PM2.5 from 2015 (Korea's national PM2.5 network), NO₂, SO₂ and PM10 from 2001. With the full record the satellite PM2.5 is close to Korea's monitors over 2015–2022 (bias +0.2 µg/m³; the 40 % high reading was a 2023–24 feature), and the correction takes Korea's held-out MAE from 2.46 to 2.20 (PM2.5) and 9.53 to 6.27 (NO₂). Corrected Seoul PM2.5: 24.8 (2015), 22.1 (2020), 19.7 (2024); NO₂ 70.8, 48.6, 44.4.

**Taiwan (started 9 Dec 2026).** MOENV's yearly archive of hourly data for all stations, 1982–2025, is listed on airtw.moenv.gov.tw (歷年監測資料) as Google Drive files (zip, or 7-Zip from about 2018); `tools/build/fetch_moenv_hist.py` reads them (tested: 2010, 75 stations; 2024, 77; 1995, 66 with PM10 and gases only). Stations and types from the ministry's station list (`data/tw/stations_moenv.csv`, dataset AQX_P_07: 8 traffic, 5 industrial, 3 background). Workflow job `taiwan`, 1990–2025.

**Trends (updated 15 Dec 2026):** Korea's and Taiwan's archives are now in (`monitor-data` branch, `kr/`, `tw/`), so their years are corrected; city trends on the page are given from 2014, the first year of China's national network, because China's earlier years are the satellite estimate alone (striped bars).

## Decisions to make
- Forecast index: China's AQI (HJ 633), Japan and Korea have their own scales; the US AQI is a neutral common choice, the European index matches the Europe page. Proposed: US AQI (as North America), with the national scales named in the tooltips.
- PM2.5 before 1998: none from ACAG; the map would start in 1998 (Europe and North America start in 1990).

## Stages after this
2. Station correction and held-out errors: done for PM2.5 and NO₂ (above); Korea and Taiwan archives, base maps for years without satellite data, PM10/SO₂/ozone still to do.
3. The page: region settings, borders (Natural Earth 1:50m), ~80 largest metro areas, policy markers (China's 2013 Action Plan and 2018 Blue Sky plan, Japan's 2001 NOx-PM law, Korea's 2019 fine-dust act), health toll (World Bank death rates, GHSL population), emissions (CEDS), fires, photos, forecast.
4. Street-level 100 m NO₂ around the largest cities.

## National archives (started 3 Dec 2026)
Workflow `monitor-archives.yml` saves yearly means per station to the `monitor-data` branch:
- **China**, `cn/quotsoft_<year>.csv`, 2014-05-13 onwards: the national network's hourly data as copied each day from the
  China National Environmental Monitoring Centre's real-time platform by quotsoft.net (`tools/build/fetch_quotsoft.py`).
  Stations are codes (1001A…); coordinates from copies of the national station table in `data/cn/` (see its README).
  2019: about 1,440 stations per pollutant with ≥ 75 % of hours. Before 2014 the University of Leeds archive (CC BY) is
  the remaining option. OpenAQ's China feed duplicates this network for recent years and is not needed.
- **Japan**, `jp/nies_yearly.csv`, fiscal years (April–March) 1990–2024: NIES annual values per station for SO₂, NO₂,
  SPM and PM2.5, with station type (1 background, 2 roadside) (`tools/build/fetch_nies.py`; tenbou.nies.go.jp/download/,
  reachable from the workspace too). About 2,000 stations a year. SPM (≤ ~7 µm) is not PM10 and is kept separately.
- **Taiwan**: MOENV open data (Open Government Data License, version 1) needs a free API key, registered by the site
  owner on data.moenv.gov.tw and stored as the GitHub secret `MOENV_API_KEY`; the workflow step is added once it exists.
- **South Korea**: AirKorea's validated yearly data, next.

## EDGAR emissions as a guide to NO₂ before 2005: tested, not adopted (9 Dec 2026)

East Asia has no NO₂ map before 2005 (the satellite record starts then; China's monitors start in 2013–15). EDGAR v8.1
(JRC, NOx emissions 1970–2022 on the same 0.1° grid, CC BY 4.0; `tools/build/fetch_edgar.py`) was tested as a way to carry
the 2005–07 map back: map(y) = map(2005–07) × (EDGAR(y) ÷ EDGAR(2005–07))^b, with EDGAR smoothed over 0–200 km
(`tools/build/edgar_test.py`, results in `work/edgar_test.json`).

- **Monitors 1990–2004** (20,287 background station-years: Japan 18,961, Taiwan 683, Korea 643), error in log(NO₂ ÷ 2005–07):
  carrying the 2005–07 map back unchanged 0.164; EDGAR with b = 1 0.173–0.224; EDGAR with b fitted on the other countries
  0.14–0.30 (the fitted b changes sign between countries); the country's own monitor median 0.111. Correlation of EDGAR's
  change with the monitors' change: 0.08–0.12.
- **National levels are off:** Japan 1990→2005–07, monitors −10 %, EDGAR −39 %; Taiwan monitors −10 %, EDGAR +45 %;
  Korea 2001→2005–07 monitors −3 %, EDGAR −11 %. (NO₂ falls more slowly than NOx because a growing share of NOx is emitted
  as NO₂, and EDGAR's national totals differ from national inventories.)
- **China:** against the satellite maps 2014–21 EDGAR does no better than no change (correlation −0.47 to 0.09); against
  China's monitors from 2015–16 it gets the national median about right to 2020 (−12 % both) but not to 2022 (monitors −22 %,
  EDGAR −10 %), and has no skill station by station (correlation −0.09 to 0.11).

So EDGAR adds no reliable information about how NO₂ changed, nationally or locally, and East Asia's NO₂ maps keep starting in
2005. Europe does not need it either: its pre-2005 years come from the EMEP model, which already runs on emission inventories
at the same 0.1° resolution, so EDGAR could not add detail inside a cell. If earlier East Asian NO₂ is wanted, the better
route is the monitors themselves (Japan from 1990, Taiwan 1994, Korea 2001 — the "country monitor median" row is the
benchmark), shown only where monitors exist.

## Stage 3: the page, first preview (9 Dec 2026)

Built on the draft branch `draft/east-asia` (not deployed) while the monitor data terms are settled (see below).

- **Layers.** PM2.5 (1998–2025) and NO₂ (2005–2025) as before; **PM10** and **SO₂** added the North America way
  (`tools/build/ea_base2.py`, then `EA_KS=pm10,so2 ea_build.py`): PM10 starts from 1.6 × the corrected PM2.5 map and is
  corrected with PM10 monitors (China, Korea, Taiwan; Japan measures SPM instead, so Japan's PM10 rests on the ratio);
  before 2015, when China has no PM10 monitors, the start is PM2.5 × the 2015–17 corrected PM10/PM2.5 ratio (smoothed
  ~50 km; median 1.77, 5–95 % 1.64–2.29). SO₂ starts flat (the year's monitor median) and is the monitors' interpolation,
  blank more than 250 km from a monitor (mainland China is empty before 2014). Held-out error (2 × 2° blocks, 2015–25):
  PM10 MAE 9.59 → 6.48 µg/m³ (L 100 km), SO₂ 4.25 → 2.81 µg/m³ (L 100 km). Ozone waits for a peak-season metric
  from hourly monitor data.
- **Area shown.** Maps are cut to China (with Hong Kong and Macau), Taiwan, Japan, both Koreas and Mongolia (Natural
  Earth 1:50m, 8 km margin); borders of the neighbours are drawn (`tools/build/ea_borders/`, 34 kB).
- **Cities.** 79 (`tools/build/ea_cities.py`): 50 in mainland China spread across the provinces, Hong Kong, Macau,
  14 in Japan, 7 in South Korea, Pyongyang, 4 in Taiwan, Ulaanbaatar.
- **Data export.** `tools/build/ea_export.py` → `site/east-asia/` (meta.json, b/<k>/<y>.png, st/<k>.json).
  Page: `tools/regions/east_asia.py` + `make_region.py east_asia` (PREVIEW: noindex, English only, no live forecast,
  fires, health, photos or emissions yet; no policy markers yet). City pages: `make_cities.py` (noindex).
- **Years before China's network.** Before 2014 the PM2.5 and NO₂ maps over China (and Japan's PM2.5 before 2010) are
  the satellite estimate alone. They look low in the most polluted places: Beijing reads 41 µg/m³ in 1998 and 53 in
  2002, against roughly 100 measured in studies of that time. These years are labelled "satellite only (mostly)",
  drawn striped/dashed, and city pages measure changes from 2014 (`cmp0`). Options to improve them: Japan's SPM
  monitors (from 1990) and Taiwan's/Korea's PM10 as a trend guide for PM2.5, and the US embassy monitors in Beijing,
  Shanghai, Guangzhou, Chengdu and Shenyang (2008–2017).
- **Page code changes (all regions):** the pollutant chips show only the layers a region has, a link to a missing
  layer falls back to the default, and an empty city list in a year with no map says so ("No map for this year.").
  `make_region.py` builds the region menu for any number of regions (a region in preview links to the others; they
  don't link back until launch).

**Open: data terms before going live.** The page republishes yearly station values (the squares and st/*.json):
China's from the quotsoft.net archive (terms not stated; ask its maintainer, or use the University of Leeds CNEMC
dataset, CC BY 4.0, where it covers the years) and AirKorea's (terms to confirm). Japan (NIES), Taiwan (MOENV, Open
Government Data License) and OpenAQ are fine with credit.

## Chinese monitor data: Leeds archive, Statistical Yearbook (9 Dec 2026)

- **Station values shown for China** now come only from the University of Leeds archive (Silver et al. 2020,
  doi:10.5518/878, CC BY 4.0): 197 stations of the national network, May 2014 – June 2020 (full years 2015–2019,
  ~180 stations a year), at Leeds's coordinates. Its values match our quotsoft copy to within 1 % (median ratio 1.000 for
  all four pollutants over ~330 matched station-years). The full network (quotsoft.net, 2014–2025, ~1,500 stations) still
  corrects the maps; its station values are not republished. Leeds credits the same archive (Xiaolei Wang, quotsoft.net).
- **AirKorea:** Korea's public data portal lists AirKorea's air quality data as free to use without restriction
  ("이용허락범위 제한 없음"); credited as Korea Environment Corporation, AirKorea.
- **China Statistical Yearbook** (National Bureau of Statistics, table "Ambient Air Quality in Major Cities";
  `tools/build/fetch_cn_yearbook.py` → `data/cn/yearbook_cities.csv`): yearly city averages of PM10, SO₂ and NO₂ for 30
  provincial capitals, data years 2003–2011 (the 2013–2015 editions use a different page layout and are not read yet;
  Xi'an is skipped by the name parser). Added as one urban-background monitor per city (`ea_yearbook_st.py`; gases ×
  273.15/293.15). Checks: PM10 yearbook ÷ map at the city, median 1.02; NO₂ 0.79 over 2003–11, but the change from the
  2011 yearbook to the 2015 national network (−1 %) matches the satellite's change (−2 %), so the gap is in the early
  satellite years, not the yearbook; SO₂ 5.0 (the map had no Chinese monitors before 2014).
- **SO₂ starting level** is now a smooth regional field (Gaussian ~400 km weighted geometric mean of the year's
  monitors) instead of one regional median, which Japan's many monitors set at ~7 µg/m³ and which capped the correction
  for Chinese cities. Held-out error 2015–25: MAE 2.81 → 2.75 µg/m³ (L 100 km, λ 2). City-centre values in 2003–06 read
  about 70 % of the yearbook figure (the correction blends each city with its surroundings); by 2011 they agree.
- **Earlier Chinese sources not used yet:** daily API reports (2000–2013, 42–120 cities; PM10 can be recovered on days
  it was the main pollutant) and the US embassy and consulate PM2.5 monitors (Beijing 2008–, Shanghai and Guangzhou
  2011–, Chengdu 2012–, Shenyang 2013–; US government data). The embassy files' host is not reachable from the build
  workspace; a GitHub Action could fetch them.

## Earlier Chinese data, part 2 (9 Dec 2026)

- **US Embassy and consulate PM2.5** (`tools/build/fetch_embassy.py` → `data/cn/embassy_pm25.csv`). The old host
  dosairnowdata.org no longer resolves; the same hourly files are public at
  `s3-us-west-1.amazonaws.com/files.airnowtech.org/airnow/EmbassyHistorical/<City>/<year>/<City>_PM2.5_<year>_YTD.csv`
  (the files behind EPA's embassy map; US government data). The State Department stopped publishing in March 2025.
  56 city-years with ≥ 75 % of hours: Beijing 2009–2024, Shanghai 2012–2022 (+2024), Guangzhou 2012–2025, Chengdu
  2013–2019, Shenyang 2013–2025. Against national-network stations within 15 km (2015+): median ratio 1.00 (5–95 %
  0.91–1.16, 42 city-years). Added to the PM2.5 monitors for years up to 2014 (`ea_embassy_st.py`; 14 monitor-years).
  Beijing: about 100 µg/m³ every year 2009–2014 (99–104), then 83 (2015), 59 (2017), 39 (2020).
- **Environment statistics** (National Bureau of Statistics, 环境统计资料; `tools/build/fetch_cn_envstats.py` →
  `data/cn/envstats_cities.csv`): the same 31-city table as the yearbook for 2004–2012 (several of its old tables lack the
  NO₂ column; the fifth figure is the number of good days, so NO₂ above 300 is dropped), and the new-network cities for
  2013 (73) and 2014 (113) with SO₂, NO₂, PM10, CO, O₃ and PM2.5. Used for 2012–2014 (`ea_yearbook_st.py`, which now
  merges both sources; cities outside `ea_cities.py` are placed with GeoNames cities15000, most populous match). With the
  yearbook (2003–2011, 31 cities now that Xi'an parses): 133 cities, 486 city-years for PM10 and SO₂, 455 for NO₂, 185
  for PM2.5. The 2009 environment-statistics page is not found; the yearbook covers that year.
- **Daily air pollution index (2000–2013):** no open copy found (the ministry's data centre is offline; remaining copies
  are research datasets with restricted terms, or aqicn, whose terms do not allow reuse). Not used.
- **Effect on the maps (city centre, PM2.5 µg/m³, before → after):** Beijing 2013 88.5 → 118, 2014 86.6 → 94.5;
  Shijiazhuang 2013 105 → 147; Chengdu 2013 75 → 91; Guangzhou 2013 48 → 53.
- **Correction range in sparse years, tested.** Holding out each Chinese city in turn (2013–14 PM2.5, 194 city-years),
  the error of log PM2.5 is 0.211 with no correction, 0.098 with the cross-validated range (L 200 km, λ 0.5), 0.124 at
  100 km and 0.138–0.157 at 50–75 km; SO₂ (2006/08/11) and NO₂ (2008/11/13) differ little between ranges (0.52–0.57 and
  0.23–0.26). So the range stays. Known limit: a monitored city's own value is not reproduced exactly when its neighbours
  differ — Beijing 2013 reads 118 against 89 (official city mean) and 102 (embassy), pulled up by Hebei. A second,
  short-range pass on the remaining residuals would fix this at monitored places without changing the held-out error much.

## Second correction pass, ozone, Hong Kong history (9 Dec 2026)

- **Second, short-range correction pass** (`ea_build.py`, `EA_PASS2=15,0.3`, `off` to disable). After the first,
  cross-validated kernel (L 50–200 km), what it leaves at the monitors is spread again with a 15 km kernel (λ 0.3), so
  monitored places keep close to their own values. Held-out test (each of up to 150 monitors left out of both passes;
  error of log concentration), first pass → with the second pass: PM2.5 2013 0.093 → 0.084, 2014 0.081 → 0.075,
  2019 0.099 → 0.091; NO₂ 2011 0.268 → 0.240, 2019 0.209 → 0.187; SO₂ 2008 0.476 → 0.409, 2019 0.318 → 0.227. At the
  monitors themselves 0.086 → 0.053 (PM2.5 2013). Beijing PM2.5 2013 now reads 100 (monitors: 89 official city mean,
  102 embassy) instead of 118. (Europe and North America might gain the same way; not tested yet.)
- **Ozone (peak-season MDA8, the WHO 2021 metric)**, new layer. `tools/build/o3peak.py` (shared): daily maximum 8-hour
  mean from the hourly values (17 windows ending 07–23 h, ≥ 6 valid hours each, ≥ 13 windows), monthly means of ≥ 15
  valid days, then the highest mean of 6 consecutive months within the year. Added to the hourly archive fetchers for
  China (quotsoft, 2014–; gases converted to 20 °C as before), Korea (AirKorea, ppm × 1995) and Taiwan (MOENV, ppb ×
  1.995); rows `k = o3` on the monitor-data branch, 'hours' = valid days, kept at ≥ 50 % of days. Japan's NIES archive
  has only yearly summaries of photochemical oxidants, so Japan is blank. Map: smooth regional level (as SO₂), then the
  monitor correction; blank > 250 km from a monitor. 2,485 stations (1990–: Taiwan; 2001–: Korea; 2014–: China).
  Held-out error 2015–25 (2 × 2° blocks): MAE 9.32 → 7.91 µg/m³, R² 0.62 → 0.69 (L 50 km, λ 0.5). Map mean 98.8 µg/m³
  (2013) → 112.0 (2019) → 110.8 (2025). Korea 2004 had no ozone rows (its files name the time column differently);
  the detection was widened and Korea re-run.
- **Hong Kong 1990–2025** (EPD's EPIC portal, yearly means by station; `data/hk/epd_yearly.csv`, `ea_hk_st.py`):
  15 general stations (Tap Mun rural, the others urban background); SO₂ and NO₂ from 1990, PM10 from 1993, PM2.5 from
  2000. Replaces the Hong Kong stations that came through OpenAQ (recent years only).
- **Build order** (the station files are regenerated from the archives by `ea_stations2.py`, so the additions follow it):
  `ea_stations2.py` → `ea_yearbook_st.py` → `ea_embassy_st.py` → `ea_hk_st.py` → `EA_KS=pm ea_build.py` →
  `ea_base2.py` → `EA_KS=no2,so2,o3 ea_build.py` → `ea_base2.py ratio` → `EA_KS=pm10 ea_build.py` → `ea_export.py`.

## Markers, emissions, health and an early-years fix (10 Dec 2026)

- **Policy markers** (`tools/build/policies_ea.py` → `tools/regions/ea_policies.json`, loaded as `POLICIES`): China's 11th
  Five-Year Plan SO₂ target (2006), Greater Tokyo's diesel low-emission zones (2003), Korea's Special Act on Seoul
  Metropolitan Air Quality (2005), China's 2013 Action Plan, clean winter heating in the "2+26" cities (2017) and the 2018
  Three-Year Blue Sky plan. Each cites its study; four carry a before/after from our monitors (same stations, both
  periods), e.g. "2+26" PM2.5 74.8 (2015–16) → 56.3 (2018–19), 149 stations. The numbers use the full station files,
  including China's national network, which is not republished. The page's marker filter now also shows markers on the
  ozone layer.
- **Emissions chart**: CEDS v2024_07_08 by country and sector (`ceds_export.py east_asia`), China, Hong Kong, Macau,
  Taiwan, Japan, both Koreas and Mongolia.
- **Health toll** (`tools/build/ea_health.py`, EEA method as Europe and North America): population GHSL GHS-POP 2020,
  30″ tiles from the JRC server resampled to 0.01° with an area-weighted sum (`ea_popdens.py`; Earth Engine was in
  restricted mode). Baseline: World Bank crude death rates × 0.95; Taiwan (not in World Bank data) from the Ministry of
  the Interior (Health and Welfare Report 2024, table 1). National rates only, so younger cities (Tokyo, Shenzhen) are
  probably overestimated; provinces/prefectures are a next step. NO₂ from 2005 (the page chart now handles years without
  an estimate). 2019 PM2.5: China 2.10 million (1.65–2.32), against GBD 2019's 1.42 million: the EEA function keeps rising
  in a straight line where GBD's curve flattens at China's levels; the page says so. Japan 45,000, South Korea 35,000,
  Taiwan 14,600. Japan's 2025 figure rises about 30 % because its 2025 PM2.5 is about 1 µg/m³ higher (the same NIES
  stations show 8.4 → 9.3), close to the 5 µg/m³ threshold.
- **Early-years fix** (`ea_build.py`): (1) corrections without an overall offset fade away from the monitors, so they now
  run with 3 monitors instead of 5. Taiwan's five PM2.5 stations of 1998–99 had been left out, so Taipei read 12–13 µg/m³
  then and 24 from 2000 (now 31, 20, 24). (2) PM10 before 2015 has no overall offset: its base (PM2.5 × the 2015–17
  corrected ratio) is already scaled. With the offset taken from Taiwan and Hong Kong alone before 2001, all of China
  moved ×1.53, ×1.68, ×0.89, ×1.23 in 1998–2001 (Beijing 111, 112, 77, 112). (3) Years are done newest first, and away from
  that year's monitors the next monitored year's correction is carried back, fading in over ~100 km. This removes the
  jumps where monitors start (Beijing 2002 → 2003 was 94 → 142; Seoul 2000 → 2001, 43 → 68). Beijing 1998–2004 now reads
  89, 80, 105, 112, 114, 142, 146.
- **Known gap**: Beijing has no PM10 station-years in 2015–16 (PM2.5 and NO₂ have 9 stations each), so those two years
  are the base map (154, 140 µg/m³, against the official ~100). To check in the quotsoft/Leeds PM10 coverage.
- City pages for English-only regions have no language menu.

## Ozone coverage (10 Dec 2026)

The ozone map had been blanked more than 250 km from a monitor, which left Japan (it reports photochemical oxidants,
not ozone), Mongolia, North Korea and western China empty. Tested two ways of filling it, by predicting areas whose
monitors were left out (2015–24, typical error in µg/m³):

| left out | monitors' smooth level, extended | CAMS EAC4 adjusted to monitors | CAMS scaled alone |
|---|---|---|---|
| China west of 105°E | 10.5 | 11.5 | 14.8 |
| China west of 100°E | 9.4 | 11.3 | 13.7 |
| China west of 95°E | 10.1 | 11.9 | 12.2 |
| Korea | 12.2 | 13.0 | – |
| Taiwan | 9.8 | 10.8 | – |

Near monitors, CAMS as the starting map was worse too (held-out MAE 14.6 → 11.5 after correction, against 9.3 → 7.9):
raw EAC4 peak-season ozone (scaled ×1.59 to the MDA8 metric) is ~+20 µg/m³ too high in Korea and Taiwan and ~−9 in
China. So CAMS was not adopted (`tools/build/ea_o3_cams.py` kept as a record; `tools/cams_global.py ... ea` fetches
EAC4 for 17–55 N, 72–147 E; data in dl/ea/cams, 2003–2025). Instead the ozone map is no longer blanked from 2015,
when China's network covers the region (label "From monitors, extended"; the page explains it is a broad estimate
far from monitors). Before 2015 only Korea and Taiwan have ozone monitors, so the 250 km blanking stays.

## Starting in 2005 (11 Dec 2026)

The page now covers 2005–2025 (`Y` in ea_export.py and ea_health.py; texts; the 1998–2004 year maps removed). 2005 is
when satellite NO₂ (OMI) starts, and before it China had almost no monitors to check the satellite against (the
yearbook cities start in 2003, the national network in 2014–15). Researched first, ways to fill 1998–2004:
- NO₂: Geddes et al. (2016), ground-level NO₂ from GOME/SCIAMACHY/GOME-2, 1996–2012, 0.1°, open (NASA SEDAC,
  doi:10.7927/H4JW8BTT) — but three-year running means, and GOME's footprint is ~40 × 320 km: broad trends, not yearly
  maps comparable with OMI.
- PM2.5, China only: ChinaHighPM2.5 (Wei et al., 1 km, 2000–, CC BY 4.0, ~3 GB a year) and TAP (Tsinghua, 2000–,
  registration) — machine-learning models trained mostly on post-2013 monitors and run backwards, so their early years
  are model estimates like our satellite-only years.
- Chinese monitors before 2005: weekly reports 1998–2000 (TSP and NOx, not comparable), daily API for 42 then 86 cities
  from 2000–01 (a concentration only for the day's main pollutant), the yearbook from 2003 (already used).
None gives checked yearly maps for 1998–2004, so they were not added; ChinaHighPM2.5 could serve later as an independent
comparison for 2005–2013. Greater Tokyo's 2003 diesel ban is no longer a timeline marker (before the first year).

## Forecast correction (11 Dec 2026)

`tools/live_stations_ea.py` reads China's network for the last 24 hours from quotsoft.net's same-day file (the
rolling 24-hour means the network reports, ozone's highest 8-hour mean, US AQI) and writes `stations_now.json`; the
forecast then scales PM2.5 near monitors as in North America (`pm_correct`). First run: 1,336 monitors with coordinates
(the station lists lack some newer codes), median monitor/forecast ratio 0.83; Beijing's daily PM2.5 forecast went
from ~200 to ~80 µg/m³ against 38–61 at its monitors over the last day. OpenAQ has Japan (~1,480 monitors), Korea
(~630), Taiwan (~90) and Hong Kong live, but only as latest hours; adding them needs 24-hour means (their national
feeds or OpenAQ hourly series per sensor). Not yet tested over several days as North America's was.

## Polish (15 Dec 2026)

- Forecast: PM10 is now corrected with China's monitors the same way as PM2.5 (`pm_correct(..., 'pm10', 4)`, East Asia
  only). CAMS's desert dust ran far above the monitors: Beijing's PM10 forecast fell from 178 to 55 µg/m³ for a day when
  its monitors read 23 over the previous 24 hours; median monitor/forecast ratio 1.16 over 1,336 monitors. Japan, Korea,
  Taiwan and Hong Kong are still uncorrected: OpenAQ gives only their latest hour, and 24-hour means would need an OpenAQ
  key as a GitHub secret (or the national feeds).
- City pages open their map at ~160 km (was 40 km): East Asia has only the 10 km grid, which looked like a blur at 40 km.
  The borders keep 30 % of Natural Earth's points (was 6 %), so coasts such as Tokyo Bay are no longer straight lines.
- Text: the SO₂ yearly reference level no longer points to the Europe page; the dates of China's network (May 2014,
  first full year 2015) are given the same way in both places.

## More live monitors (15 Dec 2026)

`tools/live_stations_ea.py` now adds Hong Kong (EPD's past-24-hour feed, 18 stations, µg/m³; open data) and Taiwan
(MOENV aqx_p_488, ~80 stations, gases from ppb at 25 °C, paged 1,000 rows at a time; runs when `MOENV_API_KEY` is set,
which the daily workflow passes from the repository secret of that name). 24-hour means are computed from the hours
(18 of 24 needed), ozone's highest 8-hour mean (6 of 8), US AQI as for China. Roadside/traffic stations are written
with type 'traffic', which `pm_correct` leaves out. Test run: 1,416 monitors (China 1,333, Hong Kong 14, Taiwan 69);
PM2.5 median monitor/forecast ratio 0.81, PM10 1.13.

Japan: AEROS (soramame.env.go.jp) has a key-free API of hourly preliminary values by prefecture and month, but its terms
say data from stations other than the national ones (most of them) should be cleared with the local governments and
NIES first, so it isn't used yet. Korea: AirKorea's real-time API needs a key (data.go.kr).

## Street-level NO₂ (100 m), stage 1 (15 Dec 2026)

The street maps no longer need Earth Engine (docs/BUILD.md), so East Asia can have them. Training data: 1,168 monitors
inside 75 of the 79 city windows, ~13,700 monitor-years 2005–2025, ~4,000 of them roadside (mostly Japan and Korea);
Foshan, Kashgar, Linyi and Pyongyang have none inside their windows. `.github/workflows/ea-lur.yml` (run by hand)
reads 1 km ACAG SatNO2 crops around each window (`tools/build/ea_lur_sat.py`; 2025 = 2024 × the window's change in
the site's 0.1° map), fetches roads (Overture) and land cover (ESA WorldCover, direct), trains the model and tests it
on whole windows left out (five folds), as for Europe and North America. Nothing is published by stage 1; stage 2
(predict, pack, upload to R2, page settings) follows only if the held-out test is as good as the other regions'.

### Stage 1 result and stage 2 (15 Dec 2026)

Held-out test (five folds of whole windows, 13,073 monitor-years, 918 monitors, 75 windows): R² 0.71, RMSE 9.0 µg/m³,
bias −1.3 (Europe's model 0.60, North America's 0.75); roadside 0.60 (Europe 0.35, North America 0.59); background
0.74; 2005–09 0.63, 2020–24 0.73. The 1 km satellite input alone: 0.58. Passed, so stage 2
(`.github/workflows/ea-lur-predict.yml`) predicted 2005–2025 for the 79 windows, left open water to the coarser map,
packed one PNG per window and year (53 MB) and uploaded them to img.airatlas.cc/east-asia/d3/v20261215/; meta.json's
`d3` came back as an artifact and was applied. Examples (window means): Shanghai 48.9 → 33.2 µg/m³ (2005 → 2024),
Xi'an 35.8 → 33.4.

## Japan's live monitors: AEROS / Soramame-kun (23 Dec 2026)

`live_stations_ea.py japan()` reads the nine national stations (国設局: Sapporo, Nonodake, Tokyo Shinjuku, Kawasaki,
Nagoya, Osaka, Amagasaki, Matsue, Omuta) from the Ministry of the Environment's key-free API, one request per station.
The API page says national stations' data follow the Ministry's site rules (Public Data License 1.0: credit, and say
the data were processed) and that every other station's data need the local governments' and NIES's agreement, so only
the nine are used until they reply. Whole-prefecture requests time out on their side (502 after 60 s); one station takes
~1 s. The API runs about half a day behind; Sapporo had been silent since 19 Dec and is skipped (36-hour rule). SPM is
not PM10, so Japan has no PM10 correction. With 75 km smoothing and shrinkage nine stations correct the forecast only
partly, and only around those cities.

Page: map framed clear of the buttons (`padr`), a selected city's label flips left at the right edge, forecast day boxes
use the legend's short names when narrow, help text and credits cover the forecast and the street maps.
