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
| Monitors | sources below; next. |
| CAMS global forecast | ready: `tools/forecast_cams.py` needs only an East Asia box (and the index choice, below). |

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
