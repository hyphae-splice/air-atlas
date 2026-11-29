# North America page: plan and status

Target address: `airmaps.earth/north-america/`. Same page code as Europe, driven by a region settings file.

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
| Ozone and SO₂ base maps | workflow ready: `cams-global.yml` fetches CAMS EAC4 monthly means for 2003–2024 (lowest model level, 0.75°). Run it after the European CAMS run finishes (the data store queues requests per user); the EAC4 licence must be accepted once on the ADS dataset page. Ozone before 2003 and the fine detail will come from the ~1,100 US ozone monitors. |

Still to do in stage 2:

- Early NO₂ 1990–2004 from the 2005 satellite pattern carried back with the station trend. MERRA-2 is not used for trends (it shows +4% for US PM2.5 2000–2020 where monitors show −45%).
- PM10, ozone, SO₂ base maps: MERRA-2 GMI vs CAMS global reanalysis, chosen by held-out error after station correction.
- Station correction and spatial block cross-validation exactly as in Europe; published errors per period and area type.

## Stage 3: the page
- Region settings: projection (Albers equal-area), borders, the largest ~80 metro areas, the satellite photo windows.
- Health toll: county death rates (CDC WONDER), Statistics Canada and INEGI for Mexico, GHSL population.
- Policy markers: Clean Air Act Amendments (1990) and the Acid Rain Program (1995), the NOx SIP Call (2003–04), Tier 2 vehicles and ultra-low-sulphur diesel (2004–07), the Mercury and Air Toxics Standards (2015–16), Ontario's coal phase-out (2014).
- Today tab: CAMS global forecast via Open-Meteo, EPA AirNow for current station readings (free key).
- Satellite photos: Timelapse covers the region; Sentinel-2 windows for the metro areas as for Europe.
