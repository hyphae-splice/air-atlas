# Method and validation

How the maps are built, how they were tested, and how accurate they are. All accuracy numbers are from held-out tests: the stations being scored were not used to fit the step being tested.

## 1. Starting maps

- **PM2.5 1998–2024:** ACAG SatPM2.5 V6.GL.03 (satellite aerosol + GEOS-Chem + ground monitors, 0.01°; Shen et al. 2024).
- **NO₂ 2005–2024:** ACAG satellite NO₂ V4.GL.01 (OMI/TROPOMI + GEOS-Chem + monitors, 0.01°; method of Cooper et al. 2022), monthly → annual with ≥ 9 months, 1 ppb = 1.88 µg/m³.
- **Earlier years, and PM10, ozone, SO₂ in all years:** EMEP MSC-W rv5.8 (2026 reporting, 0.1°; Simpson et al. 2012), scaled cell by cell to the satellite products in their first overlapping years (PM2.5 1998–99, NO₂ 2005–06).
- **2025:** no satellite maps exist yet. Every pollutant uses EMEP 2025 × the smoothed 2024 ratio (map ÷ EMEP), i.e. the 2024 satellite pattern carried forward for PM2.5 and NO₂, then the 2025 station correction. Held-out accuracy for 2025 is in the table below.

## 2. Year-by-year station correction

`corrected = map × exp(R)`, where R is a smooth surface of `log(measured / map)` at that year's background stations (traffic and industrial sites excluded), with Gaussian distance weights and shrinkage towards no correction where stations are sparse:

    R(x) = b + Σ wᵢ (rᵢ − b) / (Σ wᵢ + λ),   wᵢ = exp(−dᵢ² / 2L²),   rᵢ capped at ±log 3

For NO₂, ozone and SO₂, rural and urban stations get separate surfaces, merged by population density (JRC GHSL 2020 at 1 km; rural below 100, urban above 500 inhabitants/km², linear between), as in the EEA's rural/urban mapping (Horálek et al.).

**Stations:** EEA AirBase (1990–2012) and e-Reporting (2013–2025; 2024–25 from verified E1a data), the EMEP rural network, UK DEFRA AURN sites (the EEA set lacks the UK after 2020; ozone not added because DEFRA's annual summaries lack the WHO peak-season metric), and OpenAQ reference monitors (see section 6).

**Model selection:** spatial block cross-validation (Roberts et al. 2017): stations grouped in 2° × 2° blocks, five folds, every station predicted by a correction fitted without its block, pooled over all years. Lowest pooled RMSE wins; if two variants are within 1%, the one that doesn't make any area type worse is preferred.

| Pollutant | Weighting distance | Rural/urban separately | Europe-wide bias term |
|---|---|---|---|
| PM2.5 | 80 km | yes | yes |
| NO₂ | 150 km | yes | yes |
| PM10 | 150 km | yes | no |
| Ozone (peak season) | 150 km | yes | yes |
| SO₂ | 80 km | no | no |

## 3. Accuracy at held-out background stations

Typical error = mean absolute error in µg/m³, mean bias in brackets. *Before* = starting map, *after* = corrected map.

| Pollutant | 1990s before → after | 2000–2012 before → after | 2013–2023 before → after | 2025 before → after | Station-years |
|---|---|---|---|---|---|
| PM2.5 | – → – | ±2.5 (-3%) → ±2.3 (-4%) | ±1.7 (-3%) → ±1.6 (-2%) | ±1.6 (+1%) → ±1.5 (-0%) | 9,411 |
| NO₂ | ±5.9 (-8%) → ±5.0 (-3%) | ±5.7 (-20%) → ±4.5 (-4%) | ±5.5 (-24%) → ±4.2 (-6%) | ±3.4 (-10%) → ±3.1 (-5%) | 34,235 |
| PM10 | ±6.1 (+8%) → ±5.2 (+3%) | ±4.9 (-2%) → ±4.3 (-2%) | ±4.1 (-3%) → ±3.8 (-1%) | ±3.4 (+11%) → ±2.9 (+2%) | 18,867 |
| Ozone (peak season) | ±9.6 (+4%) → ±7.3 (+0%) | ±6.9 (+2%) → ±6.0 (+0%) | ±7.1 (+2%) → ±6.5 (+0%) | ±5.9 (+1%) → ±5.7 (+0%) | 26,847 |
| SO₂ | ±5.9 (+31%) → ±4.3 (+10%) | ±2.5 (-2%) → ±2.2 (-0%) | ±3.7 (-36%) → ±3.6 (-15%) | ±3.0 (-50%) → ±2.9 (-31%) | 20,213 |

**By type of area (all years):**

| Pollutant | Rural | Suburban | Urban background |
|---|---|---|---|
| PM2.5 | ±2.1 (+5%) → ±1.9 (-1%) | ±1.6 (-4%) → ±1.6 (-3%) | ±1.9 (-5%) → ±1.7 (-3%) |
| NO₂ | ±3.3 (+13%) → ±3.0 (+7%) | ±4.6 (-17%) → ±4.2 (+0%) | ±7.2 (-30%) → ±5.1 (-10%) |
| PM10 | ±3.7 (+9%) → ±3.2 (+2%) | ±4.1 (+0%) → ±3.8 (-1%) | ±5.0 (-6%) → ±4.5 (-3%) |
| Ozone (peak season) | ±6.5 (-1%) → ±6.2 (-1%) | ±6.7 (+2%) → ±6.0 (-0%) | ±7.9 (+5%) → ±6.8 (+1%) |
| SO₂ | ±1.5 (-0%) → ±1.3 (-5%) | ±4.1 (+15%) → ±3.3 (+9%) | ±5.3 (-5%) → ±4.7 (-4%) |

**Typical relative error by distance to the nearest monitor** (median absolute % error; shown in the map's hover readout):

| Pollutant | < 25 km | 25–75 km | 75–200 km | > 200 km |
|---|---|---|---|---|
| PM2.5 | 10% | 9% | 11% | 16% |
| NO₂ | 19% | 18% | 24% | 42% |
| PM10 | 12% | 12% | 14% | 19% |
| Ozone (peak season) | 5% | 4% | 5% | 10% |
| SO₂ | 35% | 38% | 49% | 47% |

The "> 200 km" column comes from cross-validation, which leaves out blocks of monitors 2° across, so it only covers places roughly 200–300 km from the nearest kept monitor. Further out than 300 km the error has never been measured, so since 28 Nov 2026 the hover readout no longer shows a percentage there: it says the error is not measured that far out, or, where a country has no monitors for that pollutant and year at all, that the value is a satellite or model estimate only. (Before, the "> 200 km" figure was shown for any distance, which understated the error in places such as eastern Ukraine or central Turkey.)

Known weak spots: SO₂ (a few large point sources dominate; r ≈ 0.5 against stations), PM2.5 before 1998 (too few monitors to test), anywhere more than 200 km from a monitor, and 2025 (model + carried-forward satellite pattern, though held-out errors are no worse than recent years).

## 4. Which interpolator? Kernel vs IDW vs kriging

Same data and block cross-validation, single correction, best settings of each method. Held-out RMSE in µg/m³:

| Pollutant | No correction | Kernel with shrinkage (used) | Inverse distance weighting | Simple kriging |
|---|---|---|---|---|
| PM2.5 | 2.96 | 2.85 | 2.95 | 2.83 |
| NO₂ | 7.72 | 6.61 | 6.59 | 6.74 |
| PM10 | 7.26 | 6.56 | 6.55 | 6.62 |
| Ozone (peak season) | 10.65 | 9.78 | 9.76 | 9.71 |
| SO₂ | 8.75 | 7.61 | 8.04 | 7.95 |

The three are within about 2% of each other. The kernel method is never the worst and is the most robust, so it is kept.

## 5. Street-level NO₂ (100 m, 2005–2025, 584 windows in Europe and 490 in North America)

A 28 km square (±0.125° of latitude) around each window gets NO₂ at 100 m for every year from 2005 to 2025. Europe: the 88 city-page cities plus 36 more large cities without a city page (`data/lur_extra_europe.json`: cities of at least 345,000 people more than 24 km from an existing window, and in Türkiye and European Russia only cities of at least 1.2 million). North America: the 80 city-page cities. Window list: `tools/build/lur_windows.py`.

**Model.** Gradient-boosted land-use regression on log NO₂ at 20 m, averaged to 100 m (4 points per cell; cf. Vienneau et al. 2013; de Hoogh et al. 2016). Predictors: road length by class within 25–1000 m and distance to the nearest major road (Overture Maps / OpenStreetMap, release 2026-11-18), built-up and green fraction within 300 m and 1 km (ESA WorldCover 2021), the year's 1 km NO₂ at 1 and 5 km (Europe: the site's 1 km NO₂ field, `dl/fine`; North America: ACAG SatNO2 V4.GL.01 annual means of the monthly 0.01° files), the year, and location; in Europe also GHSL built-up area, non-residential built-up area and built volume for the year (JRC GHSL P2023A, 100 m, 5-yearly epochs interpolated), GHSL building height 2018, distance to airport runways, taxiways and aprons and to power plants, pier length within 1 km, and industrial land within 300 m and 1 km (Overture). One model per region (scikit-learn HistGradientBoosting, 250 trees, learning rate 0.08, 15 leaves).

**Training.** Every monitoring station inside a window, all station types, from the region's station file (the same yearly values the map shows), 2005–2024: Europe 9,830 station-years at 1,116 stations in 113 windows; North America 3,430 station-years at 329 stations in 72 windows. 2025 is predicted with the 2024 year term and that year's 1 km NO₂ (in Europe the 2024 satellite pattern carried forward; in North America the 2024 ACAG field × the 0.1° change of the site's 2025 map).

**Why every year needed retraining.** The first version (Nov 2026) was trained on 2021–23 only. Applied to earlier years it badly under-reads, because roads and land cover are fixed and the only thing that changes is the 1 km input; it misses that NO₂ next to roads fell faster than background NO₂ (newer cars). Training on all years lets the model learn that the road effect shrinks over time. The second row of each table below is that first approach, tested the same way.

**Cross-validation:** five folds, each holding out whole windows (cities), so every number is for cities the model never saw.

Europe

| Model | Stations | n | RMSE (µg/m³) | Bias | R² |
|---|---|---|---|---|---|
| 1 km input only (calibrated) | all | 9,830 | 12.57 | -2.25 | 0.299 |
| 1 km input only (calibrated) | traffic | 3,521 | 18.35 | -12.29 | -0.214 |
| 1 km input only (calibrated) | background | 5,409 | 7.82 | +3.42 | 0.375 |
| 1 km input only (calibrated) | 2005–2009 | 1,653 | 15.17 | -0.48 | 0.188 |
| 1 km input only (calibrated) | 2020–2024 | 3,238 | 9.31 | -0.55 | 0.3 |
| 1 km input only (calibrated) | traffic 2005–2009 | 579 | 22.22 | -14.66 | -0.524 |
| 1 km input only (calibrated) | traffic 2020–2024 | 1,098 | 12.62 | -7.0 | -0.074 |
| street-level, trained on 2021–23 only | all | 9,830 | 12.4 | -5.61 | 0.317 |
| street-level, trained on 2021–23 only | traffic | 3,521 | 18.57 | -11.76 | -0.245 |
| street-level, trained on 2021–23 only | background | 5,409 | 6.74 | -1.8 | 0.536 |
| street-level, trained on 2021–23 only | 2005–2009 | 1,653 | 17.11 | -10.34 | -0.032 |
| street-level, trained on 2021–23 only | 2020–2024 | 3,238 | 7.27 | -0.42 | 0.574 |
| street-level, trained on 2021–23 only | traffic 2005–2009 | 579 | 26.65 | -20.56 | -1.192 |
| street-level, trained on 2021–23 only | traffic 2020–2024 | 1,098 | 9.58 | -2.79 | 0.38 |
| street-level model | all | 9,830 | 9.48 | -0.82 | 0.601 |
| street-level model | traffic | 3,521 | 13.38 | -5.04 | 0.354 |
| street-level model | background | 5,409 | 6.46 | +1.84 | 0.573 |
| street-level model | 2005–2009 | 1,653 | 12.6 | -1.16 | 0.441 |
| street-level model | 2020–2024 | 3,238 | 6.76 | -0.43 | 0.632 |
| street-level model | traffic 2005–2009 | 579 | 18.59 | -7.96 | -0.067 |
| street-level model | traffic 2020–2024 | 1,098 | 8.9 | -3.19 | 0.466 |

North America

| Model | Stations | n | RMSE (µg/m³) | Bias | R² |
|---|---|---|---|---|---|
| 1 km input only (calibrated) | all | 3,430 | 9.15 | -1.9 | 0.581 |
| 1 km input only (calibrated) | traffic | 868 | 11.07 | -4.63 | 0.263 |
| 1 km input only (calibrated) | background | 2,539 | 8.4 | -1.06 | 0.665 |
| 1 km input only (calibrated) | 2005–2009 | 765 | 9.55 | -2.5 | 0.56 |
| 1 km input only (calibrated) | 2020–2024 | 994 | 8.95 | -2.41 | 0.422 |
| 1 km input only (calibrated) | traffic 2005–2009 | 113 | 10.85 | -0.92 | 0.352 |
| 1 km input only (calibrated) | traffic 2020–2024 | 325 | 11.36 | -6.2 | 0.12 |
| street-level, trained on 2021–23 only | all | 3,430 | 10.33 | -4.11 | 0.466 |
| street-level, trained on 2021–23 only | traffic | 868 | 9.47 | -2.9 | 0.461 |
| street-level, trained on 2021–23 only | background | 2,539 | 10.65 | -4.56 | 0.461 |
| street-level, trained on 2021–23 only | 2005–2009 | 765 | 13.88 | -8.7 | 0.07 |
| street-level, trained on 2021–23 only | 2020–2024 | 994 | 7.2 | -1.56 | 0.625 |
| street-level, trained on 2021–23 only | traffic 2005–2009 | 113 | 13.4 | -6.08 | 0.011 |
| street-level, trained on 2021–23 only | traffic 2020–2024 | 325 | 7.65 | -2.17 | 0.601 |
| street-level model | all | 3,430 | 7.15 | -0.77 | 0.745 |
| street-level model | traffic | 868 | 8.28 | -0.79 | 0.588 |
| street-level model | background | 2,539 | 6.74 | -0.76 | 0.784 |
| street-level model | 2005–2009 | 765 | 7.41 | -0.67 | 0.735 |
| street-level model | 2020–2024 | 994 | 6.65 | -1.21 | 0.68 |
| street-level model | traffic 2005–2009 | 113 | 9.58 | +1.05 | 0.494 |
| street-level model | traffic 2020–2024 | 325 | 7.67 | -1.66 | 0.599 |

**Extra inputs tested (2 Dec 2026, `lur_extra_test.py`).** GHSL lets the model see a city grow (built-up area changes every five years, where WorldCover is a 2021 snapshot) and building height stands in for street canyons; the Overture outlines stand in for airport, power-station, port and industrial emissions. Same cross-validation, four different splits of cities into folds. Europe, held-out R² overall / traffic sites: current model 0.593 / 0.333, 0.602 / 0.355, 0.576 / 0.299, 0.591 / 0.332; with GHSL and the outlines 0.601 / 0.354, 0.616 / 0.380, 0.613 / 0.373, 0.607 / 0.364, better in every split (background stations unchanged), so Europe uses them. North America gained nothing (GHSL 0.735–0.749 vs 0.748–0.761 without; the outlines within ±0.008 either way), so its model is unchanged. Europe's table above is the adopted model.

**Reading the numbers.** The model explains about 60% of the variation between held-out European stations and 75% in North America, and is right on average in every period (bias within ±1.6 µg/m³ except at traffic sites). Traffic stations sit at the kerb; a 100 m square averages over pavements, buildings and back streets, so the map reads lower than kerbside monitors, most of all in the 2000s when kerbside NO₂ in European cities was often 60–100 µg/m³ (Europe 2005–09: −8.6 µg/m³ at traffic sites). Treat the map as the typical level along a street, not the kerbside peak. Weak spots: roads are a 2026 snapshot, so a road built in 2015 appears in 2005 too (in Europe the built-up area does change over time, from GHSL; in North America land cover is the 2021 snapshot); the 1 km input before about 2010 rests on the coarser OMI satellite; windows without a monitor (11 in Europe, 8 in North America) depend entirely on what the model learned elsewhere.

**Independent check: London against the LAEI (2 Dec 2026, `tools/build/laei_check.py`).** The Greater London Authority's London Atmospheric Emissions Inventory 2022 models annual mean NO₂ at 20 m with a dispersion model built on London's own traffic counts and emissions (Open Government Licence v3.0). None of it went into our model. Averaging its 20 m cells into each of our 100 m cells in the London window (77,284 cells, 2022): correlation 0.786, our map -1.6 µg/m³ on average (20.6 vs 22.2), RMSE 2.9; at 1 km r = 0.828, RMSE 2.4. The street-scale pattern alone (each cell minus its 1 km neighbourhood) correlates at 0.703. As at the traffic monitors, the busiest roads read low: where the LAEI is 30–40 µg/m³ ours averages 28.4 (-4.1), and in its 57 cells of 40 or more, 31.7 vs 43.5. (Before the GHSL and land-use inputs: r 0.784, pattern 0.689, bias −1.0.) Results: `data/laei_check_london_2022.json`.

**On the page.** Zoomed in (scale ≥ 10) on NO₂ in a year from 2005 to 2025, the windows replace the coarser map and fade into it over their outer 4 km (into the 1 km map in 2024, the 5–10 km map in other years). Cells that are mostly open water (ESA WorldCover class 80, `lur_water.py`) are left to the coarser map: the land-use model has no roads or land cover to work with there and would only repeat the noise of the 1 km input (it showed as stripes on Lake Michigan). Atlases: `<region>/d3/<year>/no2_<a>.png`, 9 windows each, 8-bit on the page's log scale; `meta.json` → `d3` lists the years and where each window sits (`x<i>` keys are the windows without a city page). City pages with a window open their map on its latest year at 20 km across. Build: `lur_roads.py`, `lur_wc.py`, `lur_ghsl.py` and `lur_landuse.py` (Europe), `lur_sat_na.py` (North America), `lur_build.py <region> fit|predict`, `lur_water.py <region>`, `lur_pack.py <region>`.

## 6. OpenAQ

Yearly means for reference monitors (OpenAQ v3 `isMonitor`) in Türkiye, Ukraine, the Western Balkans, Moldova, Georgia and western Russia; PM2.5, PM10, NO₂, SO₂; station-years with ≥ 75% coverage. OpenAQ does not report station type, so a monitor is added only where no EEA/DEFRA background station lies within 50 km that year, and it is treated as urban. Result: of 663 qualifying station-years most duplicate stations already in the EEA set; 68 fill real gaps (Kosovo, Bosnia and Herzegovina, Serbia, Türkiye). Ukraine had no OpenAQ reference monitor with enough coverage.

**Second round (29 Nov 2026, `tools/build/fetch_openaq2.py`, `tools/build/add_openaq2.py`).** The 2024–25 EEA station files turned out to be incomplete for several EU/EEA countries (Austria almost empty, Spain about a third, the Nordics, Ireland, the Baltics, Croatia, Bulgaria, Hungary, Romania; Italy had no PM in 2023). OpenAQ carries many of the same official monitors (mostly via the EEA's up-to-date feed, so unverified values). 5,680 sensors in 18 countries still reporting in 2023 or later were fetched (PM2.5, PM10, NO₂; 2023–25). Merge rules:
- **Same monitor as an existing station** (within 300 m, same pollutant): the OpenAQ yearly mean fills the missing year under that station, so it keeps its official type and only background stations enter the correction. Rejected if more than 2.5× from the station's own 2019–23 median.
- **New monitor**: added as 'OpenAQ, type not reported' (treated as urban background) only where no EEA background station lies within 50 km that year, as before.

Result: NO₂ 798 station-years continue EEA stations and 27 come from new monitors (Spain 295, Austria 137, Italy 133, Romania 55, Norway 39 …); PM2.5 335 + 116; PM10 741 + 170; 19 rejected by the sanity check. Cross-validated accuracy is unchanged (NO₂ held-out MAE 4.24 µg/m³, PM2.5 1.74). The biggest change is in Spanish cities for 2024–25, e.g. Barcelona NO₂ 2025 from 20 to 26 µg/m³. Still missing: Türkiye 2023–25 (OpenAQ has nothing after 2023) and most of Ireland.

**NO₂ over the sea, 1990–2004 (`tools/build/no2_sea_mask.py`, run after `split_base.py`).** The satellite-based NO₂ used from 2005 covers land only. The EMEP model used before 2005 also covers the sea, but it was scaled by the 2005–06 satellite/model ratio, and at sea, where there's no satellite value, that ratio fell back to the land median (about 1.9). This roughly doubled the shipping-lane values (about 20 → 40 µg/m³ in the Channel) and made the sea switch off abruptly in 2005. The model years are therefore cut to the area the satellite years cover: any pixel with no NO₂ value in 2005, 2006 or 2007. The same applies to the air-quality index built from NO₂. City values, averages and health figures are unaffected (nobody lives at sea).

**Sharper 5 km images before the satellite years (`tools/build/downscale_d1.py`, run after `no2_sea_mask.py`; 9 Dec 2026).** NO₂ 1990–2004 and PM2.5 1990–1997 come from the EMEP model at 0.1° (about 7 × 11 km), and the 5 km images used to double each cell, so towns showed as hard-edged rectangles when zoomed in (site owner's report: Leeds/Sheffield, 1998). These images now carry the fine pattern of the first three satellite years, scaled by the model's change, as the health figures already did: image(y) = P × bilinear(F(y)) ÷ bilinear(cell mean of P), where P is the mean station-corrected 5 km image of 2005–07 (NO₂) or 1998–2000 (PM2.5) and F(y) the station-corrected 0.1° field; three passes of × bilinear(F ÷ cell mean of the image) then restore each 0.1° cell's mean (median difference after the passes 0.7 % for NO₂, 0.3 % for PM2.5, within the images' 8-bit steps). The air-quality index images for those years are rebuilt from the new PM2.5 and NO₂. Only the 5 km images change: city values, the 20 km map, averages and health figures are as before. Limitation: the pattern inside each 10 km cell is that of 2005–07, so a road or plant that opened or closed between 1990 and 2005 appears at its later strength within its cell.

**One value per station per year (`tools/build/st_dedupe.py`, run last).** The 1990–2014 history can give one map station several yearly values: EEA stations with more than one sampling point for a pollutant, and EMEP rural sites with more than one series in the TFMM file. Those are merged into their mean, the usual station-level value (7,266 repeats across the five station files, nearly all before 2013). Before this the map drew stacked dots at those stations.

## 7. Health toll

EEA method (natural-cause mortality above the WHO 2021 guideline levels), at 1 km:

- AF = 1 − exp(−ln(RR)/10 · max(0, C − C₀)); deaths = Σ AF × baseline deaths over 1 km cells.
- PM2.5: RR 1.08 (95% CI 1.06–1.09) per 10 µg/m³, C₀ = 5 µg/m³ (Chen & Hoek 2020; recommended by WHO and COMEAP).
- NO₂: RR 1.02 (1.01–1.04) per 10 µg/m³, C₀ = 10 µg/m³ (Huangfu & Atkinson 2020).
- Concentrations: the station-corrected 1 km maps (before the satellite record: the first satellite year's 1 km pattern × the corrected change). Population: JRC GHSL 2020 at 1 km, scaled by World Bank population over time. Baseline: World Bank crude death rate × 0.95 (natural causes), spread within each country over its NUTS 3 regions in proportion to Eurostat regional crude death rates (`demo_r_gind3`, mean of 2017–19 and 2022–23; UK from its 2017–18 figures), so the national population-weighted average is unchanged (`tools/build/health1km_r.py`). Cities with younger populations get a lower baseline than their country's average: London's PM2.5 toll for 2023 falls from 1,033 to 605, Paris from 2,411 to 1,569. Countries outside the NUTS system keep a single national rate.
- PM2.5 and NO₂ estimates overlap and must not be added.

**Check against the EEA:** for the EU-27 in 2023 this method gives 173,630 (132,343–193,784) PM2.5 deaths; the EEA's official figure is 182,000. For NO₂: 36,439 (18,411–71,391); EEA 34,000. Both official figures lie inside our ranges. With a single national death rate per country the figures were 175,817 and 38,999; regional rates move NO₂ closer to the EEA because NO₂ is highest in cities, where crude death rates are lowest. A first version at 10 km gave 159,648 for PM2.5, below the EEA's figure, because coarse cells smooth the city peaks where most people live; that is why the calculation runs at 1 km.

| Year | Europe, PM2.5 | Europe, NO₂ |
|---|---|---|
| 1990 | 811,815 (627,894–899,611) | 281,852 (145,573–532,017) |
| 2000 | 501,774 (384,692–558,424) | 172,984 (89,180–327,780) |
| 2010 | 507,161 (389,084–564,235) | 138,846 (70,532–269,211) |
| 2020 | 360,999 (275,904–402,370) | 84,883 (42,976–165,652) |
| 2023 | 287,599 (219,667–320,659) | 58,594 (29,654–114,437) |
| 2024 | 293,616 (224,343–327,309) | 52,758 (26,710–102,983) |
| 2025 | 322,877 (246,830–359,836) | 56,934 (28,862–110,861) |

The 2025 rise follows the measurements: at 850 background stations reporting in both years, PM2.5 rose 4–6% from 2024 to 2025, and the excess above 5 µg/m³ about 8%.


**Life expectancy (city card and city pages).** Years of life expectancy lost = 0.098 × (PM2.5 − 5 µg/m³), floored at zero: the Air Quality Life Index relationship (Ebenstein et al. 2017, PNAS; 0.98 years per 10 µg/m³ of long-term PM2.5), measured against the WHO 2021 guideline. It is applied to the city's yearly PM2.5 value and is a population average, not a forecast for any one person. It answers a different question from the death estimates above (how much shorter lives are on average, rather than how many deaths are brought forward), so the two are shown side by side and not combined.

**City pages and downloads (`tools/make_cities.py`, run at every deploy).** One static page per city under `/<region>/cities/<slug>/` and one CSV per city under `/<region>/data/cities/`, plus `/<region>/data/cities.csv` with every city and year. The values are the same as in `meta.json` and `health.json`; the `_method` columns say how each value was made (satellite-based, model, model + 2024 satellite pattern; for North America reconstruction, estimated, derived from PM2.5, from monitors). North America pages are noindex while that map is a preview.

## 8. Imagery and labels

- 1984–2022: Google Earth Timelapse annual mosaics (Landsat/Sentinel-2), CC-BY 4.0, via Earth Engine; about 1 km tiles for every year from 1990, and about 30 m windows (28 km square) around each of the 88 cities for every year 1990–2022. The city windows are exported from the same Earth Engine asset (`projects/ee-earth-timelapse/assets/annual`) by `tools/build/tlc_years.py` and stored as AVIF (quality 50; 2022 stays WebP). 2023–25 windows come from Sentinel-2 (May to mid-September median of scenes under 20% cloud, Cloud Score+ ≥ 0.6) on the same grid, colour-matched per city to its 2022 Timelapse window, with gaps filled from 2022 (`tools/build/tlc_s2.py`). Zoomed in, the page shows the city photo for the year on screen. Browsers without AVIF support fall back to the 2022 window too. The page has one setting (`IMG`) to load these photos from another host, such as Cloudflare R2, instead of the site itself.
- Town windows (from 28 Nov 2026; North America's 353 from 1 Dec 2026, see NORTH_AMERICA.md): the same 28 km windows, 30 m, around 617 more towns of over 100,000 people (GeoNames), made the same way as the city windows: Timelapse up to 2022, colour-matched Sentinel-2 for 2023–25. Shown from about 8× zoom; years still being exported fall back to the nearest finished year.
- Street-level tiles (from 28 Nov 2026; North America's 80 cities from 1 Dec 2026): Sentinel-2 at its full 10 m, around the 88 cities, each city window split 3 × 3 into 834-pixel tiles and colour-matched to that year's 30 m window. Sentinel-2 began in 2015 with full coverage from 2017, so these can exist for 2017–2025 only (2019–2025 published so far) and are shown from about 64× zoom (the zoom limit is now 400×), only for the exact year on screen. Made by `tools/build/photos_more.py`; all photos are hosted on Cloudflare R2 (img.airatlas.cc) and copied there by the `r2-release` workflow from a temporary staging branch.
- 2023–2025: Copernicus Sentinel-2 surface reflectance, May–mid-September median of scenes under 20% cloud with Cloud Score+ masking; land colour-matched to Timelapse 2022 by per-channel histogram matching, seas and lakes kept from Timelapse 2022. Whole-Europe photos at 1 km, plus the city and town windows described here.
- Place and street labels: CARTO Voyager label tiles (© CARTO, © OpenStreetMap contributors), from city zoom upward, on the hosted site.

## 9. Policy markers on the timeline

Fourteen laws and decisions are marked under the timeline, filtered to the pollutant on screen. Each card gives what the policy did, what a published study or official evaluation found, and a before/after comparison from this project's own data.

**Measured change.** The same monitoring stations (every type: background, traffic and industrial) are averaged over three years before and three years after the policy. A station counts only if it has at least two of the three years in both periods. The year 2020 is never used, because of COVID lockdowns. The same calculation is repeated for a comparison area over the same years: a ring around the city for local policies (for example 40–250 km around London), or the rest of Europe for national and sea-area policies. Europe-wide policies have no comparison area.

**Map fallback.** UK SO₂ stations change identifiers between the EEA (before 2013) and DEFRA (from 2015) records, so no station appears in both periods. For that card only, the change is the average of the corrected map over a box around Great Britain, compared with the rest of the map.

**What it doesn't show.** A before/after difference includes weather, the economy and every other policy at the same time. The comparison area removes some of that, but these are descriptive numbers, not causal estimates. The published studies linked on each card use stronger designs (for example difference-in-differences or weather normalisation).

Source script: `tools/build/policies.py`. It embeds the result in `site/index.html` (`<script id="poldata">`).

| Year | Policy | Measured here | Comparison area | Published evidence |
|---|---|---|---|---|
| 1990 | Dublin bans smoky coal | not measured: Our records start in 1990, so there is no "before" to compare here. | – | [The Lancet, 2002 (Clancy et al.), via Harvard Gazette](https://news.harvard.edu/gazette/story/2002/10/report-clears-the-air-on-coal-ban-in-dublin) |
| 1993 | Catalytic converters on all new petrol cars | NO2 1990–1992 → 2000–2002: 34.4 → 25.9 µg/m³, **-25%** (236 stations, across Europe) | – | [European Environment Agency, EU emission inventory report](https://www.eea.europa.eu/ds_resolveuid/b99badca3b565a9b948545e788b8b964) |
| 1999 | Gothenburg Protocol: national caps on emissions | SO2 1990–1992 → 2008–2010: 17.2 → 3.2 µg/m³, **-82%** (146 stations, across Europe) | – | [European Environment Agency, 2012](https://www.eea.europa.eu/highlights/eleven-member-states-exceed-air) |
| 2001 | Large Combustion Plant Directive tightened | SO2 2004–2006 → 2014–2016: 7.7 → 2.8 µg/m³, **-63%** (166 stations, across Europe) | – | [European Environment Agency, Report 7/2019](https://www.eea.europa.eu/publications/effectiveness-of-eu-policy-on) |
| 2008 | Germany’s first low-emission zones | PM10 2005–2007 → 2009–2011: 29.0 → 27.1 µg/m³, **-7%** (12 stations, Berlin) | -5% (the area 30–200 km around Berlin) | [Morfeld et al., 2014, Pneumologie](https://thieme-connect.de/products/all/doi/10.1055/s-0033-1359180) |
| 2013 | UK carbon price floor squeezes out coal | SO2 2010–2012 → 2016–2018: 1.0 → 0.5 µg/m³, **-52%** (satellite map, Great Britain) | -25% (the rest of Europe) | [Ember, The UK’s journey to a coal power phase-out, 2024](https://ember-energy.org/latest-insights/the-uks-journey-to-a-coal-power-phase-out) |
| 2015 | Low-sulphur ship fuel in the North Sea and Baltic | SO2 2012–2014 → 2015–2017: 3.3 → 2.8 µg/m³, **-13%** (35 stations, around the North Sea and Baltic) | -9% (the rest of Europe) | [CE Delft for NABU, 2016](https://en.nabu.de/topics/traffic/25234.html) |
| 2016 | Stricter limits for power stations and large plants | SO2 2013–2015 → 2017–2019: 4.5 → 3.8 µg/m³, **-15%** (187 stations, across Europe) | – | [European Environment Agency, emissions from large combustion plants](https://www.eea.europa.eu/ims/emissions-and-energy-use-in) |
| 2017 | Real-world emissions test for new cars | NO2 2014–2016 → 2022–2024: 23.1 → 15.8 µg/m³, **-32%** (1907 stations, across Europe) | – | [ICCT TRUE Initiative, Brussels study, 2021](https://theicct.org/wp-content/uploads/2021/12/TRUE-Brussels-report-2021-11-19.pdf) |
| 2018 | Madrid Central low-emission zone | NO2 2016–2018 → 2021–2023: 39.8 → 28.8 µg/m³, **-28%** (24 stations, central Madrid) | -20% (the area 30–200 km around Madrid) | [Lebrusán & Toutouh, 2021, Air Quality, Atmosphere & Health](https://dspace.mit.edu/handle/1721.1/132013) |
| 2019 | London Ultra Low Emission Zone | NO2 2016–2018 → 2021–2023: 43.7 → 24.2 µg/m³, **-45%** (8 stations, London) | -29% (the area 40–250 km around London) | [University of Birmingham study, 2025](https://www.birmingham.ac.uk/news/2025/londons-ulez-cut-air-pollution-high-vehicle-compliance-left-little-room-for-post-expansion-gains) |
| 2019 | Kraków bans coal and wood heating | PM10 2016–2018 → 2021–2023: 46.9 → 31.4 µg/m³, **-33%** (4 stations, Kraków) | -29% (the area 25–150 km around Kraków) | [AGH University for Kraków Smog Alert, via Notes from Poland](https://notesfrompoland.com/2021/01/28/pioneering-anti-smog-measures-improve-air-in-one-of-polands-most-polluted-cities/) |
| 2020 | Global cap on sulphur in ship fuel | SO2 2017–2019 → 2021–2023: 4.1 → 3.1 µg/m³, **-23%** (41 stations, Mediterranean port cities) | -14% (the rest of Europe) | [International Maritime Organization, 2025](https://www.imo.org/en/mediacentre/pages/whatsnew-2254.aspx) |
| 2020 | Spain shuts half its coal plants | SO2 2017–2019 → 2021–2023: 4.9 → 3.6 µg/m³, **-27%** (27 stations, within 40 km of the closed plants) | -14% (the rest of Europe) | [Spanish national emissions inventory (MITECO), via Energías Renovables, 2021](https://www.energias-renovables.com/panorama/espana-ha-reducido-sus-emisiones-apenas-cinco-20211223) |

## 10. Text removed from the page (kept for later)

**The air quality index.** One number per place and year. It takes the year's average PM2.5, PM10 and NO₂, scores each against the WHO's 2021 guidelines, and shows the worst of the three. 50 or less means all three meet the WHO guideline. (The page showed a table of index bands, ratings and meanings, built from `AQC`/`AQM` in the page script.)

**Forecast.** The daily worst hour on the European Air Quality Index, the scale the EEA uses for day-to-day air: yesterday, today and the next three days. It comes from the CAMS European forecast and is refreshed every morning. It's a different scale from the yearly index. Short spells matter for it, and in winter its PM2.5 limits are looser than the WHO yearly guideline. Squares on yesterday and today are official stations: their last 24 hours of measurements, scored on the same index. Small dots are citizen sensors (Sensor.Community) showing PM2.5. Cheap sensors read high in fog and humid weather.

**What you're looking at** (now shortened into "Reading the map"). Colours show pollution levels: green meets the WHO guideline, then yellow, orange, red and purple as pollution rises. Squares are measurements from official monitoring stations. Dots are 88 major cities. Zooming in sharpens the map from 20 km squares to 5 km (PM2.5, NO₂ and the index) or 10 km (PM10, ozone, SO₂). For 2024 it goes down to 1 km, and for NO₂ around the 88 cities down to 100 m, street by street. The background is a satellite photo of that year: Google Earth Timelapse up to 2022, then cloud-free Sentinel-2 summer composites, colour-matched to Timelapse, for 2023–25. It sharpens as you zoom: about 1 km across Europe, and about 30 m around the 88 cities (2022 photo).

**How the map is built.**
1. For each year, start from the best available map: satellite-based estimates where they exist (PM2.5 from 1998, NO₂ from 2005), otherwise the EMEP model, scaled to match the satellites in the years both exist.
2. Correct that year's map with that year's measurements from monitoring stations away from busy roads. This is the same idea as the EEA's official air quality maps (regression, interpolation of the leftover differences, and separate rural and urban maps).
3. Test every step on stations in regions left out of the fit, and keep a step only if it lowers the error there.
4. Publish the remaining error, by period, by kind of area and by distance from the nearest monitor: hover the map to see it for any place, and see the tables above.

**Side-panel health line.** For the selected city, the panel showed early deaths a year linked to PM2.5 above the WHO guideline among people within 15 km, with the uncertainty range, e.g. "Health: about 2.9k early deaths a year (range 2.3k–3.3k) linked to PM2.5 above the WHO guideline, among the 2.4 million people within 15 km, 2024." The numbers are still in `site/health.json` (`cities`), and the code (`healthCity`) is still in the page; restoring `<p class="hline" id="cityhealth"></p>` in the city card brings it back.

**Timeline note** (removed Nov 2026). Under the year bars: "Bars: average of 88 cities. Striped years come from a model rather than satellites. Drag along the bars or use the ← → keys. ◆ marks a law or decision that changed the air: click it." On the Today tab: "Bars: average of 88 cities for each day. Refreshed every morning." Restoring `<span id="scalenote"></span>` under the timeline brings it back (`scaleNote`).

**Map source chip.** A label at the top-left of the map named the source of the year on screen and the photo year, e.g. "Satellite-based estimates · photo 2022", or "CAMS forecast · updated …" on the Today tab. Restoring `<div class="srcchip" id="srcchip"></div>` in the map box brings it back (`updChip`).

## 11. Data sources

**Satellite-based maps:** PM2.5 from 1998 and NO₂ from 2005 at about 1 km (Washington University ACAG datasets, combining satellite data, a chemistry model and ground monitors).

**Model years:** before that, and for PM10, ozone and SO₂, the EMEP model (the official European air pollution model), adjusted to match the satellites and monitors.

**Stations:** European Environment Agency measurements, 1990–2025, OpenAQ reference monitors where the EEA files lack them (2023–25 for 18 EU/EEA countries; Kosovo, Bosnia and Herzegovina, Serbia and Türkiye before), the EMEP rural network, and UK DEFRA (AURN) sites, which the EEA set lacks after 2020. Stations that closed before 2015 are shown only where their location could be found (about half).

**Forecast:** Copernicus Atmosphere Monitoring Service (CAMS) European forecast via Open-Meteo, and Sensor.Community citizen sensors. Updated daily.

**Street-level NO₂:** roads from OpenStreetMap (via Overture Maps), land cover from ESA WorldCover, trained on EEA stations 2021–2023.

**Imagery:** Google Earth Timelapse (Google, Landsat, Copernicus), CC‑BY 4.0, via Google Earth Engine.

### Technical details (as previously shown on the page)

PM2.5: ACAG SatPM2.5 V6.GL.03 (1998–2024, 0.01°). NO₂: ACAG SatNO₂ V4.GL.01 (2005–2024, 0.01°, monthly → annual with ≥ 9 months, 1 ppb = 1.88 µg/m³). EMEP MSC‑W rv5.8 (2026 reporting), scaled cell by cell to the satellite products in 1998–99 (PM2.5) and 2005–06 (NO₂). Ozone is WHO's peak-season metric. **Station correction (all layers, every year):** corrected = map × exp(R), where R is a smooth surface of log(measured ÷ map) at that year's background stations (rural, suburban and urban background; traffic and industrial sites excluded), with Gaussian distance weights and shrinkage towards no correction where stations are sparse. For NO₂, ozone and SO₂, rural and urban stations are corrected separately and merged by population density (GPW v4.11, 2020: rural below 100, urban above 500 inhabitants/km²), following the EEA practice of mapping rural and urban areas separately. The weighting distance (40–300 km), shrinkage and an optional Europe-wide bias term were chosen per pollutant by spatial block cross-validation (2° × 2° blocks, five folds); the chosen settings and all test results are in the method notes on GitHub. Corrections are capped at a factor of 3. Index breakpoints are 50/100/150/200/250 at the WHO guideline and interim targets 4–1: PM2.5 5/10/15/25/35, PM10 15/20/30/50/70, NO₂ 10/15/20/30/40 (15 is halfway, since WHO has no NO₂ interim target 4). The index reaches 300 at PM2.5 50, PM10 100 or NO₂ 60. Detail levels are 0.2° → 0.05° (0.1° for EMEP-only layers) → 0.01° tiles for 2024. Forecast: CAMS Europe ensemble on a 0.75° land grid, the daily maximum of hourly European AQI (0–20 good … above 100 extremely poor). Sensors: outdoor PM2.5, 24‑hour means. Stations: EEA AirBase 1990–2012 and e‑Reporting 2013–2023 (≥ 75% coverage), EMEP TFMM rural set 1990–2012. Live stations: EEA up-to-date (E2a, unverified) hourly data, 24‑hour means of PM2.5, PM10, NO₂ and O₃ scored on EEA index bands (which are set for hourly NO₂ and O₃, so 24‑hour means read lower). Street-level NO₂: gradient-boosted land-use regression on log NO₂ at 20 m, averaged to 100 m, in a 28 km window round each city. Predictors: road length by class (motorway/trunk, primary/secondary, tertiary, local) within 25–1000 m and distance to the nearest major road (Overture 2026-11-18), built-up and green fraction within 300 m and 1 km (WorldCover 2021), satellite NO₂ at 1 km and 5 km, location and year. Trained on 1,691 station-years at 670 stations of every type; five-fold cross-validation holding out whole cities. Applied to 2024 satellite NO₂, feathered into the 1 km map at the window edge.

## 12. References

- Shen S, Li C, van Donkelaar A, Jacobs N, Wang C, Martin RV (2024). *ACS ES&T Air*. doi:10.1021/acsestair.3c00054
- Cooper MJ, Martin RV, Hammer MS et al. (2022). *Nature* 601, 380–387. doi:10.1038/s41586-021-04229-0
- Simpson D et al. (2012). *Atmos. Chem. Phys.* 12, 7825–7865. doi:10.5194/acp-12-7825-2012
- Horálek J et al. European air quality maps (annual ETC reports, e.g. ETC HE Report 2024/4).
- Roberts DR et al. (2017). *Ecography* 40, 913–929. doi:10.1111/ecog.02881
- Vienneau D et al. (2013). *Environ. Sci. Technol.* 47, 13555–13564. doi:10.1021/es403089q
- de Hoogh K et al. (2016). *Environ. Res.* 151, 1–10. doi:10.1016/j.envres.2016.07.005
- Chen J, Hoek G (2020). *Environ. Int.* 143, 105974. doi:10.1016/j.envint.2020.105974
- Huangfu P, Atkinson R (2020). *Environ. Int.* 144, 105998. doi:10.1016/j.envint.2020.105998
- EEA (2025). Harm to human health from air pollution in Europe: burden of disease status 2025.
- Hoesly R, Smith SJ et al. (2024). CEDS v_2024_07_08. Zenodo. doi:10.5281/zenodo.12803197
- Schiavina M et al. GHS-POP R2023A, JRC; World Bank World Development Indicators (SP.POP.TOTL, SP.DYN.CDRT.IN).
- World Health Organization (2021). WHO global air quality guidelines.

### Headline figure: people meeting the WHO guideline (from 29 Nov 2026)
The third headline figure was "land meeting the WHO guideline", the share of map cells at or below the guideline. It now shows the share of **people** in the 44 countries who live where the yearly mean meets the WHO guideline (AQG), from `tools/build/popshare.py`: PM2.5 and NO₂ on the same station-corrected 1 km maps as the health toll, PM10, ozone and the index on the corrected 0.1° maps, weighted by GHSL 2020 population at 1 km for every year. 2025: PM2.5 2%, NO₂ 34%, PM10 41%, ozone (peak season) under 1%. The land share stays as a fallback in the page code.

### Text moved or reworded on 29 Nov 2026
"Reading the map" moved from "What's in the air" to directly under the map and was rewritten as four short notes (colours, zoom, timeline, background). Its previous text: "Colours show pollution levels: green meets the WHO guideline, then yellow, orange, red and purple as pollution rises. Squares are official monitoring stations. Dots are 88 major cities. Zooming in sharpens the map from 20 km squares to 5–10 km, to 1 km for 2024, and to 100 m street-level NO₂ around the 88 cities. The label in the corner shows the current detail. The background is a satellite photo of that year … Under the timeline, the dark markers are laws and decisions that changed the air. Click one to see what it did and how much pollution changed nearby." A new block explains PM10, ozone (peak-season measure), SO₂ (EU ecosystem limit) and the air quality index. Health toll numbers are written in full (323,000 rather than 323k).

### Station hover (29 Nov 2026)
Hovering a station now shows its type as a coloured icon and title (traffic orange, industrial purple, urban background blue, suburban background teal, rural background green, type not reported grey) and the measured value. Removed from the map hover: "Map shows … here" on stations, and "Typical error here ±…% · nearest monitor … km" on the map (the error table in section 2 is unchanged).

### "What is measured and what is estimated" (removed from the page 29 Nov 2026)
- **Measured:** the squares, which are individual monitoring stations.
- **Estimated from satellites and monitors:** PM2.5 from 1998 and NO₂ from 2005, at 1 km.
- **Estimated from a model and monitors:** PM2.5 before 1998, NO₂ before 2005, and PM10, ozone and SO₂ in every year. These are the striped years on the timeline for PM2.5 and NO₂.
- **Statistical estimate:** the 100 m NO₂ street map, and the health toll. **Forecast:** the Today tab.

The page's last section is now just the references (in two columns on wide screens).

### EEA verified data for Türkiye, Austria, Ireland and Spain (29 Nov 2026, `tools/build/fetch_e1a_fill.py`, `add_e1a_fill.py`)
The first 2024–25 fetch could only use files whose names contained a known station code, which missed Austria and Ireland entirely, part of Spain, and Türkiye's 2023–25 files. Each EEA file holds the sampling point's whole record (2013 on), so unnamed files are now assigned to stations by **fingerprint**: their yearly means for 2013–2022 are compared with every station of that pollutant in the country, accepted when the median difference over ≥ 3 years is under 2% and the next-best station is ≥ 3× worse. Where both sources already had a value, they agree to a median 0.5% (92% within 5%). Added (official, verified): NO₂ 935 station-years (Türkiye 400, Austria 261, Spain 229, Ireland 45), PM2.5 346, PM10 748, SO₂ 603. OpenAQ is applied afterwards and now only fills what is still missing. Held-out accuracy unchanged (NO₂ MAE 4.29 µg/m³, PM2.5 1.77). Biggest effect: Turkish cities 2023–25, which had been left uncorrected (e.g. Ankara NO₂ 2025 50 → 88 µg/m³, back in line with its 2015–22 level of 69–78).

### Page speed (29 Nov 2026)
d3 and topojson-client are served from the site (`lib/`, ISC licences) instead of two CDNs; meta.json, borders and the first map layer are preloaded; the Today data loads when the browser is idle; the health data loads when its section comes within 800 px; the drag underlay is built at idle. Local test, desktop: figures shown after 1.2 s instead of 2.4 s, main thread blocked 0.44 s instead of 1.8 s, longest freeze 0.18 s instead of 0.75 s.

### CAMS European reanalysis vs the current model base (2019–22, background stations)
Ozone (peak season): CAMS R² 0.53–0.57, MAE 6.1–6.8 µg/m³; current base R² 0.29–0.34, MAE 7.5–8.0. PM10: CAMS R² 0.64–0.70, MAE 3.4–3.9 (bias −13 to −18%); current base R² 0.31–0.51, MAE 4.0–5.3. The validated reanalysis assimilates these same stations, so this flatters CAMS; a fair test is the spatial block cross-validation after correction, once CAMS covers more years.

## 13. Wildfires (29 Nov 2026)
- **Burned area by year (2001–2025):** NASA MODIS MCD64A1 Collection 6.1 (500 m, monthly) in Earth Engine. A 500 m pixel counts as burned in a year if any month has a burn date; the share of burned pixels is averaged to the page's 0.1° grid (`tools/build/fires_burned.py`). Cells with ≥ 0.3% burned are stored per year in `fires/<year>.json` (flat row, column, permille; ~100 kB a year) with `fires/index.json`. Drawn as dark burn scars when the flame button is on; hovering gives the share of the 10 km square burned. MODIS starts in late 2000, so there is no burned-area layer for 1990–2000. Across the whole grid (which includes North Africa and western Russia) the burned area is 25,000–85,000 km² a year.
- **Active fires (Today tab):** NASA FIRMS VIIRS 375 m near-real-time detections from Suomi NPP, NOAA-20 and NOAA-21, last 7 days, public CSV files (no key), nominal and high confidence only, merged within ~1 km per day (`tools/fires_now.py`, run by the daily workflow). Note that FIRMS also detects some industrial heat sources (gas flares, steelworks) and agricultural burning.
- The flame state is kept in the link (`~fire`).

## 14. Ireland: EPA national network (29 Nov 2026)
`tools/build/fetch_ie.py` reads hourly readings of the EPA's national stations from airquality.ie (`EPA-*` codes; local and low-cost monitors are skipped), six months per request, and keeps yearly means with ≥ 75% time coverage for 2022–2025. Station locations come from each station page. `tools/build/add_ie.py` merges them into the official set before OpenAQ: monitors within 300 m of a known station continue it; the others are new 'EPA Ireland' stations, typed suburban background when no background station lies within 50 km (the EPA's small-town monitors measure residential solid-fuel smoke), otherwise shown but not used for the correction. Ozone is skipped (the page uses the WHO peak-season metric). Result: Irish PM2.5 goes from 4 station-years for 2022–25 to about 190 (53 new stations), PM10 about 200, NO₂ about 50. The EPA's SAFER archive (daily PM2.5 spreadsheets) and data.gov.ie's modelled annual maps were checked: the first could fill pre-2022 years later; the second are model outputs, not measurements.


**EPA archives added (8 Dec 2026, `tools/build/ie_archive_yearly.py`).** The site owner downloaded three more EPA sets: the SAFER-Data PM10 archive (one file per station and year, 1996–2019, daily or hourly), the SAFER-Data NOₓ archive (hourly NOₓ/NO/NO₂, 1988–2019) and the EPA's validated national files for 2020–2025 (one workbook a year, a column per station; PM2.5 and PM10 daily, NO₂ hourly). The reader handles four file layouts (tab- or space-separated text, .xls, .xlsx, with or without an hour column), 6-character ID prefixes on the 2017–19 file names, misspelt station names (Ballyfermott, Killkitt, Dunlaoighre, Laoise, Wetmeath …) and instrument suffixes in the national files (LECKEL, BAM, Fidas, SWAM). Each station's files are pooled by date before yearly means are taken, because some files run into the next year and a few carry the wrong year in their name (12 files). Coverage: share of days with a value (hourly data: days with ≥ 18 hours); the merge keeps ≥ 75 %.

- **NO₂ units.** NO₂ in ppb is converted with 1.91 (20 °C). The label is not trusted: where a file also has NO and NOₓ in ppb, the reader tests whether NOₓ = NO + NO₂ holds with NO₂ in ppb or in µg/m³ and uses whichever fits (median error under 15 %). 133 files were checked; 5 labelled ppb were in fact µg/m³ (Rathmines 1988, 1989, 1991, 1992 and Cork Blackpool 2000). Without the check, Rathmines 1988–92 read 86–98 µg/m³ instead of 30–51.
- **Locations.** Current EPA stations take their exact position from airquality.ie; older sites are geocoded from the place name (OpenStreetMap Nominatim, then GeoNames limited to the right county) and moved onto a known station if one lies within 1 km. Bare town names ("Wexford", "Monaghan") match only a station in that town. A few names are abbreviations (HP = Heatherton Park, PP = People's Park, MTU = Bishopstown, DAA = Dublin Airport). One column, "Waterford IW" (NO₂ 2023–24), could not be placed and is left out. Geocoded sites are accurate to a few hundred metres, enough for a 10 km map.
- **Priority.** For the same station and year: the validated national files first, then airquality.ie (not yet validated for the latest year), then the SAFER PM2.5 archive. Official EEA values still come first; the Irish data only fills missing station-years. `add_ie.py` now starts from the station files as they were before any Irish additions, so it can be re-run.
- **Station types.** The merge's rule was "suburban background when no background station lies within 50 km that year". Ireland's EEA background stations are only reported from about 2016, so with the archive almost every pre-2016 station passed that test, city-centre traffic sites included (Winetavern Street read 34.7 µg/m³ NO₂ in 2010 and pulled Dublin's map up by a third). Now: a new station within 1 km of an official one takes its official type (Winetavern Street, Old Station Road and South Link Road in Cork are urban traffic, so they are shown but not used for the correction); archive years before 2016 are tested against 2016's background stations; Rathmines is set by hand as urban background (the EPA's long-running Dublin background site).
- **Step check.** An archive year more than 1.7× above or below the median of the same station's years within ±4 years (at least 3 of them), and more than 10 µg/m³ from it, is left out; 2020 is exempt (lockdowns). It removes 4 station-years: Coleraine Street NO₂ 2001–03 (18, 68, 69 µg/m³ around a steady 31; the 2002–03 files are internally consistent, so probably an instrument or site problem) and Old Station Road NO₂ 2005 (53 vs 28).
- **Result.** 1,410 station-years from 100 stations (1,167 with ≥ 75 % coverage; the 2021 workbook's NO₂ is left out, see below). After the merge, Ireland has PM2.5 381 station-years (62 new stations), PM10 538 (67), NO₂ 225 (24).
- **Years missing inside a station's run** (`dl/ie_archive_report.txt`; most look like genuine gaps in the record, some may be files missing from the download). NO₂: Dundalk 2003–17, Paddy Browne's Road (Waterford) 2002–18, Mullingar 2002–11, People's Park (Limerick) 2001–05, Glashaboy 1996–99, Ringsend 2013–16 (building works), Ballyfermot 2004–05 and 2011–12, Kilkitt 2004–06, Castlebar 2010–11, Old Station Road (Cork) 2003 and 2007, Blanchardstown 2010, and 2015 at six stations (Castlebar, Enniscorthy, Emo Court, Portlaoise, Seville Lodge, Kilkitt). PM10: Dundalk 2003–17, Mullingar 2002–11, Drogheda 2003–07, Wood Quay 1999–2003, Ringsend 2013–17, Bray 2007–09 and 2011, Rathmines 1999–2000 and 2002, Phoenix Park and College Green 1999–2000, Ennis 2008 and 2013, Blanchardstown 2010 and 2012, Ballyfermot 2011–12, Kilkitt 2004–05, Tallaght 2012, Eyre Square 2003, Drogheda North 2008. The 2020–2025 national files are all present. Rathmines NO₂ 1990 has only 2½ days of data in its file.
## 15. Page features added 29 Nov 2026
- **Share:** a button in the timeline bar copies a link to the exact view (layer, year, city, fires, comparison and the map position `~v=lat,lon,zoom`), downloads a PNG of the map with title, colour scale and credits, or opens the phone's share sheet.
- **Compare two years:** a swipe divider shows another year on the left of the map (default the first year) and the timeline year on the right; the left year is chosen from a list; kept in the link (`~cmp=1990`).
- **Offline cache:** `sw.js` keeps map data and photos so repeat visits open instantly and the page works offline with the last data; the page and daily files are always fetched fresh when online.
- **Per-year data:** `b/<pollutant>/<year>.png` (~20 kB each, `tools/build/split_base.py` after `build8.py`); the year on screen loads first, the rest when idle; play waits for all years. Local test: figures shown after 0.33 s on desktop (was 2.4 s this morning) and 1.2 s on a 4× slower phone.
- **One engine for regions:** grid origin, projection, place-search box, photo tile origin and region name come from a JSON block (`<script id="region">`), so the North America page can reuse the same page code.
- **Accessibility:** axe-core audit (WCAG 2.1 AA and best practice) now reports no issues in light or dark mode: badge text picks the colour with the better contrast, a `main` landmark, and the year slider is its own focusable element (policy markers are no longer nested in it). The page also passes the W3C Nu HTML Checker (HTML and inline CSS) with no errors; the footer badges link to the live check.
- **Air quality index removed** from the tabs (old `#aqi…` links open PM2.5). The Today tab keeps the EEA's European Air Quality Index.
- **Footer:** every page ends with "© 2026 airatlas.cc". The licences (code MIT, maps and data CC BY 4.0) are in the repository, linked from the GitHub link in the sources list.
- **Emissions panel ("What [country] emits"):** stacked CEDS emissions by sector, 1990–2022, for the selected city's country. Hovering (or tapping) a year shows that year's total and each sector's share, largest first; the sector key under the chart was removed (30 Nov 2026) because the hover list names each colour.
- **Screen readers (30 Nov 2026):** skip link to the map; a status line reads the view after each change; ranking buttons, health bars and charts have spoken names and summaries.

## 16. Independent check against the World Bank (29 Nov 2026)
The World Bank indicator EN.ATM.PM25.MC.M3 ("PM2.5 air pollution, mean annual exposure", population-weighted, by country, 1990–2023) is an independent satellite/model estimate. Compared with this page's population-weighted country exposure (health.json, `pwe_pm`) for 42 countries, 1,428 country-years: R² 0.73 overall, 0.91–0.95 for 2010–2023 (0.57 in 1990, 0.69 in 2000); this page reads on average ~10% lower (median ratio 0.89; 0.98 in 2019). Largest differences: Latvia (0.59), Andorra, Montenegro, Cyprus and Bosnia (0.66–0.77), where the World Bank estimate is higher (desert dust and fewer monitors). The 1990→2023 decline agrees: median country −54% here, −51% World Bank. The World Bank data is country-level only, so it is used as a check, not on the map. Copy: `dl/worldbank_pm25.json` (CC BY 4.0, World Bank).

## 17. Site checks (29 Nov 2026)
- **W3C Nu HTML Checker** (HTML and inline CSS): no errors.
- **axe-core** (WCAG 2.1 AA + best practice), light and dark: no issues.
- **Lighthouse** (local server, no compression): accessibility, best practices and SEO 100; performance 87 desktop, 65 on the simulated slow phone (the remaining cost is drawing the background photos on a test machine without a graphics chip). Fixed from it: layout shift when the headline figures fill in (placeholders), the title link's accessible name, and d3 is now a custom bundle of the modules used (`tools/d3-entry.js`, built with esbuild: 37 kB gzipped instead of 93 kB).
- **Random click-through test** (`tests/test_monkey.py`: tabs, years, fires, compare, full screen, background, zoom, cities, play, share on desktop, phone and dark mode): no script errors, no failed requests.
- **Ireland SAFER archive** (EPA, daily PM2.5 2003–2019, 28 stations, 110 station-years): would fill Irish PM2.5 before 2022 (currently 0–4 station-years a year). Downloads imply accepting the EPA's data download disclaimer, which asks for proper citation (the suggested citation is on each dataset page); it does not ask users to notify the EPA; not added until the site owner accepts them.

### Policy markers added and page text removed (29 Nov 2026)
Three region-wide markers, each measured with the same background stations before and after (no reference area, as for the other Europe-wide markers):
- **1993, catalytic converters on all new petrol cars** (first Euro standard). NO₂ at 236 stations, 1990–92 vs 2000–02: 34.4 → 25.9 µg/m³ (−25%). Source: EEA EU emission inventory report (road transport NOx −40% since 1990, mainly three-way catalysts and lorry standards).
- **2016, Industrial Emissions Directive limits for large combustion plants.** SO₂ at 187 stations, 2013–15 vs 2017–19: 4.5 → 3.8 µg/m³ (−15%). Source: EEA indicator on large combustion plants (SO₂ and dust −94%, NOx −73%, 2004–2024).
Not added: the 2005 PM10 limit values (no sourced measured effect found) and the 1994 Oslo sulphur protocol (overlaps the Gothenburg marker).
Removed from the page (kept here): the policy card sentence "A before/after change also includes weather and other policies; the comparison helps show what's specific to this place." and reference 10, "Policy markers: each one links its own source. The before/after numbers compare the same background monitors over three years either side, never using 2020 (COVID lockdowns); see the method notes on GitHub." The year readout on the timeline now always sits beside the year line instead of across it.

### EPA Ireland PM2.5 archive (SAFER), added 30 Nov 2026
All 110 files of the EPA's SAFER PM2.5 archive (isoID 77, 2003–2019, daily values) were downloaded by hand (the site asks for a picture code) and read with `tools/build/ie_safer_yearly.py`: 110 station-years from 22 stations, of which 86 have at least 75% of days and are used. The year is taken from the dates in each file, because some file names are wrong (`D059ECDublin_Marino_PM25_2015_day.xlsx` holds 2016) or have none. None of the 86 overlapped station-years we already had; 85 continue existing stations (EEA or EPA Ireland) and 1 is a new station (Cork, Old Station Road, closed). Merged by `add_ie.py` like the airquality.ie data. Effect: Irish PM2.5 stations per year 0 → 1 (2005), 4 (2009), 9 (2015), 18 (2019); Ireland's population-weighted PM2.5 rises by 0.1–0.5 µg/m³ in those years, as the small-town monitors record winter solid-fuel smoke the satellite map underestimates. Source: Environmental Protection Agency (Ireland), SAFER-Data; conditions: cite the EPA and tell the original authors of any published use.

## 18. New name and address (30 Nov 2026)
The site is now **Air Atlas** at **airatlas.cc** (previously Air Maps at airmaps.earth; the repository is `hyphae-splice/air-atlas`). The old domain redirects every path to the same path on airatlas.cc with a 301, so old links and citations keep working; photos are served from `img.airatlas.cc` (the same R2 bucket also stays reachable at `img.airmaps.earth`). The credit for reuse is "Air Atlas (airatlas.cc), CC BY 4.0". The logo is four offset circles in the map's green → yellow → orange → red, touching at the top. Both sharing images carry the new name.

## 19. CAMS reanalysis as the starting map: the fair test (1 Dec 2026)
CAMS European air quality reanalyses now cover 2013–2025 (PM2.5 from 2023), so the test promised above was run (`tools/build/cams_cv.py`): the production station correction and the same 2 × 2° block cross-validation, starting from (a) the current maps, (b) CAMS, (c) the geometric mean of the two. CAMS assimilates the EEA background stations, so scores at those stations flatter it even when held out; the deciding scores use only stations CAMS does not see: UK DEFRA sites from 2021 (the UK stopped reporting to the EEA after Brexit) and OpenAQ reference monitors from other networks.

| Held-out MAE at independent stations, 2021–2025 (µg/m³) | current | CAMS | blend |
|---|---|---|---|
| PM2.5 (2023–2025) | 1.22 | 1.24 | **1.16** |
| NO₂ | 2.75 | **2.34** | 2.35 |
| PM10 | 2.20 | **1.82** | 1.92 |
| SO₂ (85 station-years) | 0.55 | 0.47 | 0.47 |
| Ozone | no independent stations | | |

CAMS (or the blend) is the better starting map for NO₂ and PM10 near monitors, by about 15 %. It is also much lower than the current maps away from monitors (median CAMS/current over the grid: NO₂ about 0.5, PM10 0.6–0.8, PM2.5 0.7–0.8), and SO₂ from CAMS runs about 20 % low overall. Switching from 2013 would therefore lower rural and sea values and the health estimates, and put a step into every long series at 2012/2013.

**Far from monitors** (`cams_cv_dist.py`): at independent stations more than 40 km from any station the correction could use, CAMS still does as well or better (NO₂ MAE 2.27 vs 2.74, PM10 1.73 vs 2.06, PM2.5 1.29 vs 1.29, blend 1.23). Weighted by population, raw CAMS is 15–25 % below the current maps; the largest gaps (CAMS at about half) are over sea and thinly populated land, where no independent station can check either map.

**Carrying the adjustment back** (`cams_transfer.py`): R = the smoothed mean of blend/current over 2013–2017 (SO₂ 2016–2020, PM2.5 2023–2025), applied to the starting map of earlier years and run through the same correction and block cross-validation. CAMS assimilated nothing for those years, so every station is independent:

| Held-out MAE (µg/m³) | current | current × R |
|---|---|---|
| NO₂ 1995–2004 / 2005–2012 | 4.75 / 4.41 | **4.24 / 4.00** |
| PM10 1995–2004 / 2005–2012 | 4.93 / 4.32 | **4.70 / 4.04** |
| Ozone 1995–2004 / 2005–2012 | 6.43 / 5.80 | **6.28 / 5.51** |
| SO₂ 1995–2004 / 2005–2012 | 3.46 / 2.43 | **3.08 / 2.10** |
| PM2.5 2000–2011 / 2012–2022 | **2.11** / 1.63 | 2.19 / **1.58** (fit weaker, bias −1 point) |

Bias is unchanged within about a point except where noted. So for NO₂, PM10, ozone and SO₂, the blend from the CAMS years with its mean spatial adjustment applied to every earlier year is better in every period tested, and keeps one method across the series (no step at 2013). PM2.5 keeps the satellite-based maps.

**Adopted (1 Dec 2026), for NO₂, PM10 and ozone** (`tools/build/cams_blend.py`, then `build8.py` with `FIN_EXT=dl/fin_ext_cams.npz FINE_DIR=dl/fine_cams CAMS_A=dl/cams_A.npz`, `split_base.py`, `no2_sea_mask.py`, `downscale_d1.py`, `health1km_r.py`, `popshare.py`). The starting map is F × A: in 2013–2025 A = √(CAMS / F); before 2013, A = the cell-by-cell mean of that over 2013–2017. The same A multiplies the city values' starting point and the 1 km NO₂ maps, before the station correction (settings unchanged). A first version smoothed the carried-back A over ~20 km; at the cities that left steps of 3–7 % in 2013, so the final version uses it unsmoothed. Held-out results of the full rebuild against the old method on the same stations (block cross-validation, MAE):

| | 1990–1999 | 2000–2012 | 2013–2023 | 2024–2025 |
|---|---|---|---|---|
| NO₂ | 5.04 → **4.60** | 4.56 → **4.12** | 4.20 → **3.81** | 3.50 → **3.26** |
| PM10 | 5.24 → **4.87** | 4.45 → **4.05** | 3.89 → **3.12** | 3.80 → **3.16** |
| Ozone | 7.44 → **7.19** | 5.98 → **5.56** | 6.52 → **5.65** | 5.85 → **4.91** |

Before 2013 every station is independent of CAMS; from 2013 CAMS has assimilated many of them, so those columns flatter it (the independent-station test above is the fair one there). Bias moves by at most two points (PM10 2000–2012: −2.9 % → −4.8 %). The change from 2012 to 2013 in the city averages is the same as before (NO₂ −3.4 % vs −3.9 %, PM10 −8.1 % vs −8.6 %, ozone −0.9 % vs −1.2 %): the blend shifts levels steadily (88-city PM10 about 13 % lower in every year, ozone about 3 % higher, NO₂ within 1–2 % until 2020 and up to 6 % higher in 2024–25) and leaves the trends as they were. Estimated early deaths linked to NO₂ change by −6 % to +3 % (2019: 107,100 → 100,900); PM2.5 results do not change.

**SO₂ left out.** In the full rebuild the SO₂ blend lowered the error (2000–2012: 2.67 → 2.35) but pushed the bias the wrong way in both halves (1990s +10 % → +15 %, from 2013 −13 % → −21 %) and put a step into 2016, when CAMS SO₂ starts; for a trend map that is the worse trade. SO₂ keeps the old starting map.

## 21. Ukraine, Belarus, Moldova and European Russia: data tested (3 Dec 2026)

East of Poland, Lithuania and Romania the station files hold no monitors, so the maps there are the starting map (satellite and model) with only the general correction, not a local one. Kyiv's NO₂ comes out near 17–25 µg/m³ and Minsk's near 20. Sources found and what they show (`data/east/`):

| Source | What | Compared with our map |
|---|---|---|
| Moldova, State Hydrometeorological Service (dataset.gov.md, chart data) | annual NO₂ and SO₂, Chișinău, Bălți, Tiraspol, 2005–2014; manual sampling | Chișinău NO₂ 38–58 µg/m³ vs 12–18 on the map, about 3× |
| Ukraine, Central Geophysical Observatory, annual review 2024 (Table 1.2) | annual means as multiples of the daily limit (NO₂ 0.04 mg/m³), manual network of 120 posts in 35 cities | Kyiv 2.8× = about 110 µg/m³ vs 16.5 on the map (about 7×); Kherson 4.3× = about 170 |
| Ukrainian Hydrometeorological Center, daily city files (2024–2026) | 4 samples a day at one post per city, mg/m³ | same manual method; NO₂ 50–180 µg/m³ on single days |
| OpenAQ: Moscow city network (Mosecom, automatic) | 45 stations, 2016 only, at most 19% of the year | not a usable year |
| OpenAQ: US Embassy Chișinău (AirNow, PM2.5) | 2021 at 78% coverage: 21.4 µg/m³ | map 14.0; one station-year only |
| Belstat (Belarus, annual city means 2005–2025) | automatic and manual | site not reachable from the build machine; to do |
| SaveEcoBot (Ukraine's automatic state stations, Ecozagroza) | needs an API key; bulk collection only with permission | to do |

**Decision.** The manual networks (photometric samples a few times a day, the Soviet-era method) read 3–7 times our map and 2–4 times what automatic monitors read in comparable EU cities, beyond any plausible map error, so their levels cannot be mixed with the automatic EEA/AQS data that drive the correction. The automatic data available cover too little of a year (Moscow) or a single station-year (Chișinău). Nothing was added to the maps. Instead the city pages of the six cities with no NO₂ or PM2.5 monitor within 100 km (Kyiv, Kharkiv, Odesa, Minsk, Moscow, St Petersburg) now say that their values are satellite and model estimates without a local correction. Next: Belstat's table (to be downloaded by hand), and SaveEcoBot or the Ukrainian ministry for automatic stations, which would be tested the same way (held-out cities) before use.

## 22. Forecast view: review and notes for later (3 Dec 2026)

The tab was renamed from "Today & forecast" to "Forecast", so it doesn't read as live measurement. Day labels now follow the visitor's own date ("Today" is their today, even before the morning refresh), and a shared link to a forecast day keeps its offset from today rather than a fixed position.

How it works now: one daily grid per day (yesterday plus four days) from the CAMS forecast via Open-Meteo, about 80 km in Europe and 110 km in North America, refreshed once a day at 05:17 UTC. Europe adds the EEA's last 24 hours of station readings and Sensor.Community PM2.5 sensors; North America has no live readings. Zooming in does not add detail.

For comparison, Google's Air Quality API gives hourly values on a 500 m grid with a 96-hour forecast, and IQAir combines government stations with its own sensors and gives a 7-day forecast. Our view is coarser but open about its source.

Notes for later, when there is more data or time (items 1–4 done the same day, see §23):
1. ~~Europe: switch to the CAMS European forecast at 0.1° (about 10 km), an ensemble of 11 models, hourly for 4 days, from the Atmosphere Data Store. North America: the CAMS global forecast at 0.4°.~~ Done.
2. ~~NO₂ at 100 m: scale the forecast by the street-level pattern divided by its neighbourhood mean. Needs a check against station readings before it's shown.~~ Done, with the check.
3. ~~Hourly frames instead of one value per day, and a second refresh.~~ Done (two refreshes, 05:17 and 09:17 UTC).
4. ~~North America live readings.~~ Done, from AirNow's public file products (no key or sign-up).
5. Score each day's forecast against the next day's station readings and publish the hit rate. Still to do; it would also tell whether the NO₂ street factor (0.87, fitted on one day) holds.
6. ~~North America's file starts on yesterday in UTC, which for a visitor in the Americas in the evening is their today.~~ Done 4 Dec: it now starts the day before (6 days).
7. ~~PM2.5 in North America: a bias correction from the AirNow readings.~~ Done 4 Dec (§23).

## 23. Forecast, version 2: hourly CAMS fields, NO₂ at street level, North American monitors (3 Dec 2026)

`tools/forecast_cams.py <region> <site folder>` (daily workflow, 05:17 and 09:17 UTC; the old Open-Meteo scripts stay as the fallback).

**Sources.** Europe: the CAMS European air quality forecast, ensemble median of 11 models, 0.1° (about 10 km), hourly, 4 days from 00 UTC, from the Copernicus Atmosphere Data Store (on ADS, lead times 0–48 h by 06:45 UTC and 49–96 h by 08:30 UTC). Yesterday comes from the previous day's run. If today's run is not out (the 05:17 refresh), the previous run is used and the file reaches one day less far. North America: the CAMS global atmospheric composition forecast, 0.4°, hourly; PM2.5 and PM10 are surface fields, NO₂, O₃ and SO₂ are mass mixing ratios on the lowest model level (137), turned into µg/m³ with the air density from surface pressure and 2 m temperature (ρ = p / (287.05 T)). The newest of today's 00 UTC run, yesterday's 12 UTC run and yesterday's 00 UTC run that is published is used.

**Index.** Europe: the European Air Quality Index on the same breakpoints the page already used for stations (PM2.5 and PM10 as 24-hour running means, NO₂, O₃ and SO₂ hourly), as the maximum of the sub-indices; 0–100 for Good to Very poor and above 100 for Extremely poor. North America: the US AQI (EPA), PM2.5 on the 2024 breakpoints, PM as 24-hour running means, ozone as 8-hour running means in ppb (÷1.96), NO₂ hourly in ppb (÷1.88). The daily value is the worst hour (index, ozone) or the daily mean (PM2.5, PM10, NO₂), as before.

**Files.** `live.json` (days, grid, per-city hourly values for the 88 or 80 cities, Sensor.Community sensors for Europe), `live/d_<v>.png` (daily fields, one frame per day) and `live/h_<v>_<day>.png` (hourly fields of the index and NO₂, 24 frames a day). PNG pixels are 0 for no data and 1 + value × scale otherwise; for the index the scale is 1/LQ, so an hourly frame's bytes are the page's colour codes as they are. Land mask: 1:50m Natural Earth countries, a cell counts as land if any of 3 × 3 sample points is on land (`tools/regions/forecast_mask_<region>.json`). The page loads the daily index and NO₂ at once (about 450 kB for Europe), the other daily pollutants only when the tooltip needs them, and each day's hourly file (1–2 MB) only when an hour is chosen or played. `tools/reuse_live.py` copies the images along with `live.json`, so a deploy never pairs one day's file with another day's images.

**Check against stations, 1–2 Dec 2026** (24 hours ending at each station's last hour; `work/val_fc.py`, `val_na.py`).

| | stations | old: Open-Meteo, 0.75° / 1° | new: CAMS 0.1° / 0.4° |
|---|---|---|---|
| Europe NO₂, all | 1,359 | bias −9.1, RMSE 14.5, r 0.53 | bias −5.3, RMSE 11.9, r 0.62 |
| Europe NO₂, traffic | 353 | −14.9, 19.0, 0.53 | −9.3, 15.1, 0.60 |
| Europe PM2.5, all | 658 | −3.8, 14.2, 0.54 | −1.7, 14.2, 0.56 |
| North America NO₂ (AirNow) | 423 | −8.3, 14.8, 0.57 | −3.0, 11.9, 0.67 |
| North America PM2.5 (AirNow) | 1,282 | +0.0, 5.0, 0.45 | +1.4, 6.3, 0.42 |

µg/m³. One day only; better everywhere except North American PM2.5.

**NO₂ at street level.** In the Forecast tab's NO₂ view, at 100 m zoom inside the 100 m windows: forecast × (2025 yearly 100 m map ÷ its mean over one forecast cell) × 0.87. The ratio keeps the forecast's area mean; the factor 0.87 removes the overall bias. At the 291 EEA stations inside the windows (same day):

| | RMSE all | r all | bias traffic | bias background |
|---|---|---|---|---|
| 10 km forecast alone | 13.5 | 0.56 | −4.6 | +1.2 |
| × street pattern | 14.6 | 0.63 | +5.6 | +3.5 |
| × street pattern^0.5 | 13.3 | 0.60 | −0.0 | +2.2 |
| × street pattern × 0.87 (used) | 12.8 | 0.63 | +0.7 | −0.0 |

The square root was tried first, but it shrinks London's street contrast to ±12%, which no colour scale shows. 0.87 is fitted on one day (in-sample, one parameter); the daily scoring in §22 item 5 would show whether it holds. The forecast's NO₂ colour scale (`no2f`) is steeper than the yearly one between 20 and 50 µg/m³, where city values sit, with ticks at 25 (WHO 24-hour guideline), 50 and 100; tooltips compare daily means with 25 and hours with the WHO 1-hour guideline of 200.

**North American monitors.** `tools/live_stations_na.py`: the last 24 hourly observation files (HourlyAQObs) from AirNow's public file products, about 1,700 active monitors in the US, Canada and Mexico with at least 12 hours. Per monitor: 24-hour means in µg/m³ (NO₂ ×1.88, O₃ ×1.96 from ppb), and the US AQI for the period on EPA's averaging (PM 24-hour mean, highest 8-hour ozone, highest hour of NO₂). AirNow data are preliminary and belong to the agencies that run the monitors; the page says so and credits them (AirNow Data Exchange Guidelines).

**North America, 4 Dec 2026.** The file now starts two days before today (both days from the 12 UTC run before them), so a visitor in the Americas in the evening, whose today is UTC's yesterday, still has a yesterday (6 days, 144 hours; the address word for the extra day is `before`). PM2.5 is corrected with the AirNow monitors (`live_stations_na.py` now runs first): per monitor r = ln((24-hour mean + 1) / (forecast over the same hours + 1)), capped at ±1.5, smoothed into a field with a Gaussian of 75 km and shrunk towards no change where monitors are few (C = Σwr / (Σw + 2)); every hour's PM2.5 becomes (pm + 1)·e^C − 1, and the US AQI is computed from that. Tested on 27 Nov – 3 Dec 2026 by correcting each day's runs with the previous day's monitors and comparing with what they then measured (`tools/build/pm_corr_check_na.py`, about 6,000 monitor-days):

| lead | RMSE raw → corrected | bias raw → corrected |
|---|---|---|
| next day | 5.3 → 4.1 | +1.3 → +0.1 |
| 2 days | 5.4 → 4.8 | +1.6 → +0.7 |
| 3 days | 4.9 → 4.2 | +1.2 → +0.5 |

µg/m³. Smoothing lengths of 150 and 300 km, a weaker shrink, and applying half the correction were all slightly worse. On 3 Dec the median monitor ratio was 0.91 (the forecast about 10% high). `live.json` records `pm_corr` (monitors used, median ratio).

**Page.** The timeline shows every hour as a bar (city average); a bar picks that hour (`~h=<UTC hour>` in the address), a day's name or Escape the whole day, and ▶ plays the hours (about 4 a second). Hours are labelled in the visitor's own time. The side panel has an hourly chart for the chosen city with a dashed "now" line. The Index / NO₂ switch sits under the big label (`~no2`). Monitors and sensors show on yesterday and today; in the NO₂ view only monitors with NO₂, coloured by it.

## 24. More 100 m windows: suburbs and nearby towns (3 Dec 2026)

The 100 m NO₂ layer covered 124 windows in Europe and 80 in North America, each a 28 km square around a city. 160 windows were added in Europe and 110 in North America (now 284 and 190), placed where the most people live outside the existing ones (`tools/build/lur_expand.py`, list in `data/lur_more_<region>.json`):

- On the 0.01° GHSL population grid (GHS-POP 2020), the 28 km window that covers the most people not yet covered is added, again and again. "Covered" means inside a window's fully weighted interior; the page fades each window into the coarser map over its outer 4 km, so a new window beside a city overlaps it by at least that strip. The first picks are the suburbs of the largest cities (Istanbul, Moscow, London, Paris, Mexico City, New York, Los Angeles), then satellite towns and free-standing towns. The last window added still covers about 390,000 people in Europe and 470,000 in North America (where the 1 km input allows), so there is room for more.
- Europe: only the Europe page's countries, and only where the site's 1 km NO₂ field (the model's input) exists. North America: the US, Canada and Mexico.
- Inputs as for the other windows (`lur_wc.py`, `lur_roads.py`, `lur_ghsl.py` and `lur_landuse.py` for Europe, `lur_sat_na.py` for North America; `lur_water.py`), and the same fitted models: training is unchanged, the new windows are only predicted.
- One difference: each 100 m cell is predicted from the 20 m sample at its centre instead of the mean of four samples (`'more': True` in the window list), which makes prediction four times faster (about 25 s a window for all 21 years instead of 80 s). Cells along roads come out slightly sharper; the overall level is the same.
- On the page, overlapping windows are blended by how far inside each one a point is (each window's weight rises from 0 at its edge to 1 at 4 km in), so there are no seams where windows meet.
- Faster loading (4 Dec 2026): one window per PNG (about 35 kB) instead of 9 grouped by number, so a city view loads only the windows on screen (London: about 10 files, 0.35 MB, instead of 10 atlases, 3 MB); the page starts loading the windows in view from zoom 5 (the layer shows from 10), nearest the centre first, and at street level also the years either side. Folder `v20261204`.
- The atlases (284 + 190 windows × 21 years) are served from the image domain instead of the repository: `img.airatlas.cc/<region>/d3/v20261203/<year>/no2_<a>.png` (meta.json `d3.r2`). The folder name changes with every new set, so a cached atlas from an older layout is never mixed in. Locally the page reads `site/<region>/d3/`, a link to the staging folder (ignored by git).

## 20. City pages, translations, photos (1 Dec 2026)
- **City pages** show the street-level NO₂ estimate (section 5: 100 m, 28 km square; until 2 Dec 2026 a still picture of 2024 over the city's 2022 satellite photo window, now the interactive map), right under the headline figures, with the page's NO₂ colours, a 5 km scale bar and the model's typical error (`tools/street_maps.py` → `site/<region>/sm/<slug>.webp`, about 50 kB each; Europe's 88 cities, the only ones with street-level data). The PM2.5 map snapshot and the country's emissions mix added on 1 Dec were removed the same day.
- **Translations**: every page (not the docs) in English, German, French, Spanish, Italian and Polish. The language is `?lang=xx` if given, else the one picked in the EN/DE/FR/ES/IT/PL menu at the top right (kept in localStorage, shared by region and city pages), else the browser's. `site/i18n/<lang>.json` holds the strings and templates and is fetched only for a language other than English. Country names come from the browser (Intl.DisplayNames).
- **Photos as AVIF**: the yearly photos are WebP at quality 72 and the originals were not kept. Re-encoding the WebP files as AVIF saves only 25–30 % at the same visual quality and loses detail; doing it properly means rebuilding each year's photo from Earth Engine and encoding AVIF from the original. Not done yet.
- **1 km photos for every year restored (1 Dec 2026).** Europe's 1 km photo tiles exist for every year 1990–2022 (`site/europe/tlx/<year>/`), but from 29 Nov the page's settings listed only 2022, so every year showed the 2022 photo when zoomed in. The year list is back to 1990–2022 (2023–25 use 2022) and `tests/test_meta.py` now checks it against the folders. North America's 1 km layer was only exported for 2022 until 1 Dec 2026; it now has every year 1990–2022 too (`TLX_YEARS=1990-2022 python3 tools/build/na_photos.py tlx meta`, 30 AVIF tiles a year, about 4 MB a year, in the repo).
- **Region by time zone (1 Dec 2026).** The bare address airatlas.cc opens North America for browsers in an American time zone (`America/…`, plus `US/`, `Canada/`, `Mexico/` and Hawaii) and Europe otherwise. No IP lookup is involved. A region picked with the region buttons is remembered in the browser and wins over the time zone. Links to a region page are never redirected; without JavaScript the address opens Europe.
- **Time-lapse shows city dots only (1 Dec 2026).** While the time-lapse plays, monitor squares (and today's sensors) are hidden, because the monitors reporting change from year to year and flicker; they come back on pause. City dots stay.
- **City pages match the region pages' width (1 Dec 2026):** the same 1440 px content width inside `max(3vw,14px)` padding, the same header height and logo, the same small-screen rules, so the edges don't jump when moving between a region map and a city page. On wide screens the street-level map's key and caption sit beside it.
- **Why 2023–25 photos are partly 2022:** Google's Earth Timelapse annual mosaics stop at 2022 (its last update, in 2023, added 2021 and 2022). For 2023–25 we make our own Sentinel-2 summer composites, colour-matched to 2022, for the city and town windows and the 10 m tiles, and for Europe's whole-region photo. The 1 km tiles (both regions) and North America's whole-region photo still show 2022 for those years: a continent-wide Sentinel-2 composite didn't blend with Timelapse at that scale.
- **2023–25 blending retried (2 Dec 2026), not adopted.** `tools/build/recent_photos.py` tried change transfer for the 1 km tiles: Timelapse 2022 × (Sentinel-2 year ÷ Sentinel-2 2022), both composites made the same way, water left at 2022. Plain ratios gave whole-tile colour casts (pink over Quebec's forest, warmer over Turkey) and seams at Sentinel-2 strip edges; dividing by the median ratio within 20 km and fading out changes under 10 % removed the casts and the sea problems but left cloud and smoke streaks and strip seams in the boreal test tile, and also cancels very large real changes such as Quebec's 2023 burns. Where it was clean it added almost nothing visible over 2022, so the 1 km layer and North America's whole-region photo keep showing 2022 for 2023–25. Other sources checked: EOX Sentinel-2 cloudless (2018–24 under a non-commercial share-alike licence; full-resolution files sold), Copernicus Data Space quarterly cloudless mosaics (open, global, 10 m, from 2015) and NASA's Harmonized Landsat Sentinel-2 (30 m, open, in Earth Engine) — the last two are the candidates if this is tried again.
- **City photos restored (2 Dec 2026).** Since 29 Nov, Europe's city photo settings (`tlc` in meta.json) pointed at old combined 2022 files (`a0.webp`…) that no longer exist and had lost their year list, so zooming into a European city showed no sharp photo in any year. Cause: the working copy (`/home/claude/site5`) still held the old combined files and settings, and the Europe rebuild copies its meta.json over the repo's. Both copies now use one file per city with years 1990–2025, and `tests/test_meta.py` checks the files and the year list. The page asks for the yearly city photos only when the photo host is set; locally it uses the bundled 2022 ones.
- **Interactive street map on city pages (2 Dec 2026).** Each city page shows the region map embedded straight away (`../../?embed#<layer>-<year>-<city>~km=<width>`, an iframe that loads as it nears the screen), at full content width and up to 780 px tall, with what it shows in a closed "About this map" dropdown below it (since 2 Dec 2026; at first it sat behind a click-to-load picture). Europe opens on NO₂ 2024 at street level over the 2022 city photo (`~km=20`, about 200× zoom); North America on its latest NO₂ year (`~km=40`) behind a 2022 satellite photo of the city. The embed mode had broken (the projection wasn't ready when it framed the city, and the title block showed above the map); both fixed, and the "Open the full map" link moved beside the zoom buttons, clear of the colour key. `tests/test_explore.py` covers it.
- **Page tidy-up (2 Dec 2026):** NO₂ is the default layer (the side panel chart follows it); the PM2.5 / NO₂ buttons at the top also switch the health toll; the "Cities ranked by …" title no longer repeats the year; the side panel's dashed-line note is gone; "How to read the map" is a closed dropdown; the Mediterranean emission control area marker was removed from the timeline; neighbouring photo tiles overlap by a hair so no seam line shows.
- **Standard map by default (2 Dec 2026).** Region pages and the maps on city pages open on the standard (light or dark) map; the satellite photo is one click away (the layers button) and the choice is remembered. City pages no longer have the "About this map" dropdown. "How to read the map" is now "Using the map": four short notes on colours, detail, years and the map tools. The Europe loading picture shows the new default (NO₂ on the standard map).
- **More satellite photo years (2 Dec 2026).** The 250 m photo layer (`tlm`, 2.5° tiles on R2) is live for 1990–2022 in both regions (286 tiles a year in Europe, 389 in North America); for 2023–25 the page skips it and shows that year's 1 km photo instead of an older 250 m one. The 1 km layer (`tlx`) now runs to 2025: 2023–25 come from Harmonized Landsat Sentinel-2 (`recent_hls.py`, contrast mode, matched to the 2022 Timelapse photo), since Timelapse stops at 2022. North America's 10 m tiles cover the 80 largest cities for every year 2017–2025, and its 80 city windows (30 m) have every year 1990–2025; the 353 town windows have the anchor years.
- **Every page in six languages (2 Dec 2026).** The Europe and North America pages, their policy markers, all city pages and the city lists are translated into German, French, Spanish, Italian and Polish (the docs stay in English). The browser's language picks one (`?lang=de` etc. forces it). Sources: `tools/i18n/<lang>.json` (exact strings, sentence patterns, city-page templates, whole paragraphs, policy markers), checked against the list of everything to translate in `tools/i18n/master.py` by `python3 tools/i18n/build.py site`, which fails on anything missing or on a placeholder that does not match and writes `site/i18n/<lang>.json`. City pages mark their sentences with `data-t` (template + arguments) and load `/i18n.js`; numbers are written the local way (8,0 · 1.954), and country names come from the browser. When page text changes, add the new English to master.py and the translations to the five files, then rebuild. City pages: the country now sits beside the city name, and the “· air quality 1990–2025” line is gone.
- **Street-level NO₂ for every year, more cities, and North America (2 Dec 2026).** The 100 m NO₂ layer now covers every year 2005–2025 instead of 2024 only, 36 more European cities (124 windows), and North America's 80 cities. Both regional models are retrained on 2005–2024 station data; see section 5 for why and how accurate it is.
- **Photos served only from the image host (2 Dec 2026).** Files that were both in the repository and on R2 (`airmaps-imagery`, checked file count and bytes per year first) were removed from the repository: Europe's yearly city photo windows (`site/europe/tlc/<year>/`, 310 MB) and 1 km photo tiles for 1990–2022 (`site/europe/tlx/1990…2022`, 106 MB; `meta.json` → `tlx.r2` lists the years the page now loads from `img.airatlas.cc`). Kept in the repository: the 2022 city windows (`tlc/<i>.webp`, the page's fallback) and the 2023–25 1 km tiles of both regions and North America's 1 km tiles, which are not on R2. The unused street-map pictures (`site/europe/sm`) and `tools/street_maps.py` went too. Every copy of the site, local test servers included, now loads photos from the image host (it allows any origin). The site folder went from 850 MB to 433 MB.
- **Interactive city chart, sources (2 Dec 2026).** In the side panel, hovering the city's chart moves the year line to that year and shows its value in the line above; leaving shows the map's year again; a click (or ← → Home End with the chart focused) shows that year on the map. The policy card's source now sits under "What studies found" (it is the source of that paragraph; "Our monitors" is our own calculation). The Europe health chart has a source note (baseline death rates and risk functions), like North America's.
- **Deeper zoom, plain legend numbers, steadier header (3 Dec 2026).** The map now zooms to about 5 m per screen pixel on any screen (the old fixed limit gave phones only about 37 m, so a 100 m square was 2–3 pixels). Legend, timeline and side-panel ticks show plain numbers, with the guideline marked "WHO 10" (interim target names stay in the hover text and "Using the map"). The header subtitle always sits under the title. Basemap tiles no longer vanish far north: a view needing more than 48 tiles now uses the next coarser zoom instead of none (Moscow, St Petersburg, Oslo and Helsinki had no street map or labels on larger screens). The North America page and all city pages use Europe's copy of the font and libraries, so switching regions reuses the browser's copies.
- **Timeline guideline labels (3 Dec 2026).** The lines on the year bars under the map read "40 (IT-1) 30 (IT-2) 20 (IT-3) 10 (AQG)": the value first, the WHO step in brackets (hover still explains each).
- **Eastern gap and label tidying (3 Dec 2026).** Data for Ukraine, Belarus, Moldova and Russia tested (section 21): none comparable enough to add; the six cities with no monitor within 100 km now say so on their pages. The resolution label at the bottom right reads e.g. "1 km" or "100 m street level" (no "detail"/"estimate"); legend ticks are plain numbers; the emissions chart's hover box is slightly smaller. While the time-lapse plays, the selected city loses its ring and name box (like the station squares, which already hide). The resolution label no longer adds "· zoom in".
- **Smaller page fixes (2 Dec 2026).** City-page maps no longer show the resolution label ("100 m street-level estimate"); the legend no longer shows "… µg/m³, beyond this scale" when a standard lies off the colour scale (the US NO₂ standard of 101 µg/m³); the country code sits closer to the city name in page titles and the side panel; the North America page no longer has blank space below the footer (screen-reader labels in the scrolling health list were positioned against the page).
- **Language menu back; city list A–Z (2 Dec 2026).** A small EN/DE/FR/ES/IT/PL menu sits at the top right of every page; the choice is remembered and the page reloads in that language (same map view). The maps embedded in city pages no longer show the big year label. The city lists open sorted A–Z by city name, and re-sort in the reader's language after translation (Athen, Belgrad …).
- **City page buttons (2 Dec 2026):** the "Open … on the map" and "All … cities" buttons are gone (the map is on the page; the breadcrumb links to the list); "Download CSV" sits just above "Show all years", and the year-by-year table sorts by any column like the city list (`cities/sort.js`). The city list page likewise has only its CSV download, below the table.


## 25. More policy markers, timeline spacing, accessibility (3 Dec 2026)
- **New markers.** Europe: first EU air quality limits take effect (Jan 2005; 1996 framework + 1999 limits, PM10 2005 / NO₂ 2010), first PM2.5 standard (May 2008, Ambient Air Quality Directive; mentions the 2005 Thematic Strategy), new national emission cuts (Dec 2016, from the 2013 Clean Air Policy Package; also the 2015 Medium Combustion Plant Directive). The Gothenburg card's title now names the 2001 National Emission Ceilings Directive. North America: Clean Air Act Amendments (Nov 1990, no "before"), U.S.–Canada Air Quality Agreement (Mar 1991, Canadian monitors 1990–92 vs 2000–02), Tier 2 cars and low-sulphur gasoline in the US and Canada (Jan 2004, includes Canada's Sulphur in Gasoline Regulations under CEPA 1999), ultra-low-sulphur diesel in Mexico City, Guadalajara and Monterrey (Feb 2009; no comparison area because nearly all long-running Mexican monitors are in those cities). Considered and left out: the Maastricht and Amsterdam treaties (no pollution limits) and Mexico's 2012 General Law on Climate Change (a greenhouse gas law with no measured air quality effect). All policy numbers were rebuilt from the current station files and `dl/fin_corr.npz` (1 Dec), which moved two older cards slightly (Gothenburg 146 → 145 stations, UK coal −52% → −49%).
- **Timeline markers** no longer overlap on phones: markers closer than 14 px are spread evenly around their dates (month-accurate) and kept inside the plot.
- **Accessibility:** city ranking buttons take their name from their own text (country code hidden from screen readers, full country name and unit read instead), and the dark text on colour badges is pure black so red badges pass 4.5:1. Lighthouse accessibility: 100 on both region pages.
- **Image host caching (3 Dec 2026).** A cache rule on the airatlas.cc zone (`http_request_cache_settings`: host `img.airatlas.cc`, edge TTL 30 days, errors 60 s, browser TTL from the files' own 7 days) keeps photos and NO₂ atlases at Cloudflare's edge for 30 days instead of 7. Caching already worked before (an earlier "not cached" reading came from HEAD requests, which Cloudflare reports as DYNAMIC). A file re-uploaded under the same path can stay old at the edge for up to 30 days: purge it (Cloudflare API, purge by URL) after replacing files.
- **Faster on phones (3 Dec 2026).** City pages load the embedded map only after the page has loaded and the browser is idle (`site/mapload.js`), behind a loading card that fades when the map reports its first draw; on data saver, 2G/3G or ≤ 2 GB memory the card offers "Show the interactive map" instead. In the map, data files and map/label tiles arriving one after another trigger one redraw 120 ms after the last (`drawData`), not a full repaint each, and an embedded map builds its zoomed-out background only once someone reaches for it. Lighthouse (live, simulated phone): Europe 75 → 78, North America 70 → 73, London city page 71 → 77 (blocking time 2.5 s → 1.0 s).
- **North America's sharp photos for 2023–25.** Its whole-region photo stops at 2022 and the photo year followed it, so the 1 km, town and 10 m layers showed 2022 for 2023–25 although their 2023–25 files exist. `meta.json` `tlsrc` now maps 2023–25 to the 2022 whole-region image while the other layers use the year on screen (`na_photos.py meta` writes it). The photo tile cache now keeps at least every tile the current view needs (it was fixed at 36, which made dense areas refetch tiles in a loop).
- **10 m tiles for the extra NO₂ areas (`tlhx`).** The 196 European and 110 North American 100 m NO₂ windows outside the city 10 m tiles get Sentinel-2 10 m tiles on exactly the NO₂ window (3 × 3 tiles of 834 px), 2017–2025, colour-matched to that year's Timelapse photo (2022 for 2023–25): `tools/build/tlhx_windows.py`, `photos_more.py --only tlhx:<year>`, workflow `photos-tlhx.yml` (one job per region and year). On R2: 1.99 GB in all (North America 990 tiles a year, about 96 MB; Europe 1,764 a year), all nine years switched on 8 Dec 2026 (Europe 2017–18 had 25 tiles missing after the first run; re-run, and missing tiles fall back to the 30 m photos). Drawn under the city tiles where they overlap; `meta.json` `tlhx.years` lists the years on R2.

## 26. Random-input test, two fixes, North America references (8 Dec 2026)

- **Random-input ("monkey") test** (`tests/test_monkey.py [base_url] [--actions N] [--seeds N]`). On the Europe and North America pages, the German page, two city pages and the cities list, at 1440 and 390 px, it makes random taps, clicks on any visible control, drags, wheel zooms (with and without Ctrl), key presses and page scrolls, then checks: no script or console errors, the map canvas still sized, nothing marked hidden still showing, no sideways overflow, the PM2.5 chip still switches and the year label is still a year. Each run is seeded, and a failure prints the seed and the last actions so it can be repeated. The first run found two bugs:
  - Moving the pointer over an embedded map (city pages) before it had its size threw "Cannot read properties of undefined (reading 'rotate')": the hover handler used the map projection before the first resize created it. The hover, draw, share-link and background-image functions now wait for it.
  - Saving the map as an image failed ("tainted canvas") once satellite photo tiles had been drawn: they were loaded without CORS, which locks the canvas. The photo host and the CARTO tiles both send `Access-Control-Allow-Origin: *` on every response (checked on cached and uncached tiles, with and without an Origin header), so all map images now load in CORS mode, and the export shows "Could not make the image" instead of failing silently if a canvas is still locked.
  After the fixes: 132 of 132 checks (6 pages × 2 sizes × 3 seeds × 100 actions; run time about 35 minutes).
- **Irish NO₂ 2015 and 2021: two different source errors.** Where EEA and the EPA's own files hold a value for the same station and year, they agree exactly in most years (median ratio 1.00 for PM2.5, PM10 and NO₂ in 2016–2020 and 2022–2025). Two NO₂ years did not:
  - *2015, EEA wrong.* EEA's values are about half the EPA archive's at 3 of 4 matched stations (Coleraine Street 9.6 vs 25.2 µg/m³); 0.5 ≈ 1/1.91, so ppb labelled µg/m³. The EPA values fit the neighbouring years. `add_ie.py` uses the EPA figure wherever EEA's copy differs by more than 25 % (3 station-years in 2015, plus Coleraine Street 2016–17, 1 PM10 and 2 SO₂ values), and drops an unmatched Irish 2015 EEA value that is below 0.65× the same station's 2014/2016 mean (5 stations; Northern Ireland, part of the UK's reporting, is left alone, using the page's own borders). EEA's 2014 Irish records are also half of 2013's, but none reach the station files.
  - *2021, EPA workbook wrong.* The validated 2021 workbook's NO₂ sheet ("Daily") reads 1.5–2× each station's 2020 and 2022 means, and NO₂ exceeds NOₓ on some days, which cannot happen with averages over the same hours: these look like daily maximum hourly values, not daily means. EEA's 2021 copy follows the trend, so the workbook's NO₂ is left out (its PM sheets agree with EEA).
- **Headline stats removed** (site owner's request): the four figures beside the title on the Europe and North America pages (average, change since 1990, share within the WHO guideline, worst city) are gone, with the two-column header that held them. The same figures remain in the city ranking and the charts.
- **Effect of the Irish archive on the maps.** Dublin NO₂ for 1995–2012 rises from 19–25 to 25–36 µg/m³: before, the map had no Irish NO₂ station-years for those years and relied on the satellite pattern alone; now it is anchored by Rathmines and Coleraine Street (EEA: urban background). Held-out errors are unchanged Europe-wide (NO₂ MAE 3.91 → 3.92 µg/m³, PM10 RMSE 6.12 → 6.02).
- **North America references.** The page showed a health toll, emissions, population shares and street-level NO₂ but cited only the PM2.5/NO₂ satellite maps, Meng et al., the cross-validation paper and the WHO guidelines. Added the sources those features use (the same as Europe's): Chen & Hoek 2020 and Huangfu & Atkinson 2020 (risk functions), GHS-POP (population), CEDS (emissions) and Horálek et al. (the station-correction method), plus the North American counterparts of Europe's land-use-regression references: Novotny et al. 2011 (US national NO₂ LUR), Hystad et al. 2011 (Canada) and Bechle et al. 2015 (US NO₂ at about 100 m, 2000–2010). 13 references, up from 5.

## 27. Map layout and controls (8 Dec 2026, site owner's requests)

- **Desktop sizes.** The map is back to `min(76vh, 760px)` tall (the one-screen fit of 3 Dec made it about 490 px on a 900 px screen), the timeline is 168 px (was 122, and 150 before that), and the city list keeps at least 250 px, so about six cities show beside the map.
- **Map controls in two joined blocks:** zoom (+ −), then the tools (full screen, wildfires, split view, background). Split view moved from beside the timeline into the map's tools on every page; the old timeline button is hidden but still does the work. On phones the tools stay behind ⋯.
- **Share** left the map: "Copy link to this view" and "Download image" are plain links under the timeline (with "Share…" where the browser has a share sheet), translated in all five languages.
- **Monitors thinned when zoomed out:** at the whole-region view at most one monitor per 11 px cell is drawn (6 px up to 3× zoom, all from 3×), so the map colours stay readable. Hover and the station list still use every monitor.
- **"Detail: 20 km"** instead of "20 km" in the corner, so it doesn't read as a scale bar (translated).
- **Phones: Forecast on the map.** The Forecast chip leaves the pollutant row (the five pollutants now share its full width) and a Forecast button sits beside the year on the map; it hides while the forecast is showing, and a pollutant chip goes back.
- **Undo (reset view) button removed** from all maps; policy markers still reset the view.
- Fixed on the way: leaving the forecast on a phone before its data had loaded threw an error (a label read the forecast days); it also happened on the live site.

## 28. City-page openings, local links; draft site menu (8 Dec 2026)

- **How the air has changed** (one sentence per city, in the opening paragraph; `change_sentence()` in `make_cities.py`). If a policy marker is for the city itself (Dublin coal ban, Germany's low-emission zones, Madrid Central, London's ULEZ, Kraków's heating ban, Mexico's ultra-low-sulphur diesel), it says how that pollutant has changed since the year before the policy. Otherwise it takes PM2.5 or NO₂, whichever changed more since its first year (SO₂ or PM10 only if both changed by less than 25 %), finds the steepest five-year fall, and names a marker that applies to the city and pollutant if one starts in that window ("around the time of", not "because of"). Markers apply by place: the city, its country, the EU by membership in that year, Europe, or a named region (eastern US west to 95° W, California, Ontario); the shipping markers are left out. Translated in all five languages, policy titles included.
- **Local air quality information** near the foot of each city page: the national network's site where one was found and checked (31 countries) and, for European cities, the EEA's European Air Quality Index. City websites are not listed: too many to keep checked.
- **Site menu (draft, not live).** A menu in the top bar, left-aligned after the logo: Regions, Cities (all cities on one page at /cities/, plus each region's list) and About (About, How the maps are made, Data sources, Questions, Contact, Disclaimer, Privacy). Phones get one Menu button that opens the same links as a sheet. A preview region is listed only on its own pages. Built only with `NAV_DRAFT=1` (`tools/make_cities.py`, `tools/make_pages.py`, then `tools/nav.py site`); the region buttons stay in the page, hidden, so other regions can still be built from the Europe page. Contact: info@airatlas.cc (forwarded by Cloudflare Email Routing).

## 29. City-page notes moved to the docs (9 Dec 2026, site owner's request)

City pages no longer carry the note under the charts or the * in the yearly table, and no longer say "(Air Quality Life Index method)" or list local air quality links (§28). For the record, the note said: dashed lines and * in the table mark years estimated rather than corrected with monitors. Europe: years from a chemistry model and monitors, before satellite data, and the latest year for PM2.5 and NO₂ (the 2024 satellite pattern carried forward); every year for PM10, ozone and SO₂. North America: years reconstructed before satellite data (PM2.5 from Meng et al. 2019; NO₂ from the 2005 satellite pattern and monitor trends). Values are for the area around the city centre, from the same station-corrected maps as the main page. The green dashed line is the WHO 2021 guideline; on North America pages a grey dotted line marks the US national annual standard. Cities with no usable monitor within 100 km keep a one-line warning that their values are satellite and model estimates without a local correction. The life-expectancy figure still follows the Air Quality Life Index method (§ on health). The charts keep their dashed estimated years.

## 30. Policy markers, source credits, sharper early maps (9 Dec 2026, site owner's requests)

- **Policy markers.** Removed Germany's first low-emission zones (Jan 2008, Berlin, Cologne, Hanover) and the note "Our records start in 1990, so there is no \"before\" to compare here." (Dublin coal ban, US Clean Air Act Amendments), from the build scripts, the North America marker file and the translations. Berlin's and Cologne's city pages now use the general sentence. Europe has 16 markers, North America 10.
- **Source credits.** North America's "Data, sources and code" now credits what its page uses and Europe already credited: World Bank population and death rates, CDC (US states), Statistics Canada and INEGI (Mexico) death rates, Earth Timelapse and Sentinel-2 photos, ESA WorldCover and Overture Maps (street-level NO₂). Europe now links Natural Earth like North America. North America's health heading said "Europe" until the script ran (seen by search engines and with scripts off); `make_region.py` now sets it to the region name.
- **5 km images before the satellite years:** see "Sharper 5 km images" in the map section.
- **Shipping markers removed (9 Dec 2026, site owner's request):** low-sulphur ship fuel in the North Sea and Baltic (Jan 2015), the global ship-fuel sulphur cap (2020) and the North American low-sulphur shipping zone (2015). Europe now has 14 markers, North America 9.
- **Moscow, St Petersburg and Nizhny Novgorod visible (9 Dec 2026, site owner's report: Moscow's city-page map showed no NO₂).** Russia is in the faded area outside the data (`nofade`), which also hid the 100 m street-level windows of its three cities. Circles of 130, 110 and 90 km around them (`nofadeKeep` [lon, lat, km] in the Europe region settings) are now cut out of the fade before it is blurred, so the map shows around those cities and fades out beyond.
- **Wildfire button back on city-page maps (9 Dec 2026, site owner's request).** The embedded map had hidden it since 8 Dec (`html.embed #firebtn`); it now shows there as on the full map (in the "⋯" menu on phones).
- **300 more street-level windows in Europe (9 Dec 2026, site owner's request): 284 → 584.** Picked by `lur_expand.py` (new `APPEND=1` keeps the earlier list and window numbers), each still covering 228,000–390,000 people not yet covered; the window interiors now cover about 386 M people (some outside the region) against 251 M before. Inputs fetched and predicted in three batches of 100 (`LUR_RANGE=a-b` on `lur_wc/roads/ghsl/landuse/water.py`; inputs deleted after each batch, so a retrain would fetch them again), same fitted model. Packed into the same R2 folder `europe/d3/v20261204/` (the 284 existing files came out byte-identical) and only the new files uploaded (`stage_r2_d3_new.sh`, new paths, no purge needed). 10 m photos for the new windows: `data/tlhx_europe.json` now lists 496 windows; the page's `tlhx.w` is switched to them once the photos-tlhx run has finished.
- **Shared view links without a city fixed.** A link like `#no2-2024~v=50.91,5.85,80` failed with "Could not load the data files: proj is not a function" (the view was applied before the map was laid out); `viewTo` now waits for the projection.
- **300 more street-level windows in North America (9 Dec 2026): 190 → 490.** Picked with `lur_expand.py` (`APPEND=1`); the window interiors now cover about 278 M people. North America's windows also need their crop of the 1 km satellite NO₂ (`sat.npz`), so `lur_sat_na.py` was re-run for all 490 windows (sat.npz 108 → 285 MB); predicted with the same model in batches of 60 (`LUR_RANGE` now also applies to `lur_build.py predict`), inputs deleted after each batch. The 190 existing files came out byte-identical. Upload: the first run lost 244 of 6,300 files to Cloudflare's API rate limit (three upload workflows were running at once); the bucket was listed, the 244 were uploaded again, and all 10,290 files (490 windows × 21 years) are on R2. Lesson: run one R2 upload workflow at a time.

### Split view (11 Dec 2026)
- Default compare year: 2005 (the best-measured period: satellite NO₂ and the 100 m street-level maps start then);
  East Asia uses its `cmp0` (2014). If the current year is 2005, it compares with the latest year.
- The compare year has its own image buffer and cache (`IMG2`, `RK2`): a view change recolours two pictures, not
  three (before, the current year was recoloured twice because the compare pass overwrote its cache), and street-level
  tiles of the compare year that arrive late are drawn (before, the compare picture was cached by view only).
- Measured (headless, New York at street level, 3 zoom steps): main thread blocked ~1,310 ms → ~1,200 ms with the
  split, against ~850 ms without; the rest is the per-pixel colouring of two full-resolution pictures.

### Drawing at street zoom (11 Dec 2026)
- Progressive colouring: at street zoom (full screen resolution) a quarter-resolution picture is coloured and shown at
  once, and the full one is coloured in ~10 ms slices between frames and swapped in; in the split view the visible
  half of each side first, the hidden halves after. The coordinate grid behind each pixel uses one exact projection
  point every 8 pixels at street zoom (4 before; the projection is near-linear there). Finished pictures are
  pixel-identical to before (checked at five views, with and without the split). Main-thread blocking over three
  zoom steps at street zoom (headless): 950 → 635 ms, split 990 → 742 ms.
- Year maps: only the two years either side and the default compare year are fetched at first; the rest when someone
  points at or focuses the timeline or the play button, or after ~8 s idle on fast connections (not on data-saver or
  2G/3G), and all on play. Before: everything after the first idle moment; the rest once the
  timeline is touched (or all on play). First visit: about 780 kB less (desktop 2.7 → 1.9 MB, phone 1.7 → 1.0 MB).
- GPU (WebGL 2) colouring, same pictures, JavaScript fallback: see docs/BUILD.md.

### One value per station per year, again (11 Dec 2026)
The 8 Dec rebuild (Irish EPA archives) ran add_openaq2.py and build8.py without st_dedupe.py, so the Europe station
files again held several series for some EMEP and EEA monitors before 2015 (PM2.5 246 station-years, NO₂ 697, PM10 424,
SO₂ 759), drawn as stacked values in the station history and counted several times in the 1990–2014 map corrections.
add_openaq2.py now runs st_dedupe.py itself (the station's mean of its sampling points / EMEP series, as before), and the
maps, health figures and policy numbers were rebuilt (rebuild_ie.sh). tests/test_station.py checks it.
