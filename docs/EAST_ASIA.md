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
| Monitors | OpenAQ part done (below). National archives for the years before 2023 still to fetch. |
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

## Decisions to make
- Forecast index: China's AQI (HJ 633), Japan and Korea have their own scales; the US AQI is a neutral common choice, the European index matches the Europe page. Proposed: US AQI (as North America), with the national scales named in the tooltips.
- PM2.5 before 1998: none from ACAG; the map would start in 1998 (Europe and North America start in 1990).

## Stages after this
2. Station correction and held-out errors (Japan, Korea, Taiwan, Hong Kong first; China from the research archives if the terms allow).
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
