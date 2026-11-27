# Method and validation

How the maps are built, how they were tested, and how accurate they are. All numbers below are from held-out tests: the stations being scored were not used to fit the step being tested.

## 1. Starting maps

- **PM2.5 1998–2024:** ACAG SatPM2.5 V6.GL.03 (satellite aerosol + GEOS-Chem + ground monitors, 0.01°; Shen et al. 2024).
- **NO₂ 2005–2024:** ACAG satellite NO₂ V4.GL.01 (OMI/TROPOMI + GEOS-Chem + monitors, 0.01°; method of Cooper et al. 2022), monthly → annual with ≥ 9 months, 1 ppb = 1.88 µg/m³.
- **Earlier years and PM10, ozone, SO₂:** EMEP MSC-W rv5.8 (2026 reporting, 0.1°; Simpson et al. 2012), scaled cell by cell to the satellite products in their first overlapping years (PM2.5 1998–99, NO₂ 2005–06).

## 2. Year-by-year station correction

For pollutant *k* and year *y*: `corrected = map × exp(R)`, where R is a smooth surface of `log(measured / map)` at that year's background stations
(rural, suburban and urban background; traffic and industrial sites excluded), with Gaussian distance weights and shrinkage towards no correction where stations are sparse:

    R(x) = b + Σ wᵢ (rᵢ − b) / (Σ wᵢ + λ),   wᵢ = exp(−dᵢ² / 2L²),   rᵢ capped at ±log 3

For NO₂, ozone and SO₂, rural and urban stations get separate surfaces, merged by population density (GPW v4.11, 2020; rural below 100, urban above 500 inhabitants/km², linear between), as in the EEA's rural/urban mapping.

**Stations:** EEA AirBase (1990–2012) and e-Reporting (2013–2024, 2024 from verified E1a data), the EMEP rural network, and UK DEFRA AURN sites (added because the EEA set lacks the UK after 2020; ozone not added because DEFRA's annual summaries don't include the WHO peak-season metric).

**How settings were chosen:** spatial block cross-validation (Roberts et al. 2017): stations grouped in 2° × 2° blocks, five folds, every station predicted by a correction fitted without its block, pooled over all years. Per pollutant, the variant with the lowest pooled RMSE was kept; when two variants were within 1%, the one that didn't make any area type worse was preferred.

| Pollutant | Weighting distance | Rural/urban separately | Europe-wide bias term |
|---|---|---|---|
| PM2.5 | 80 km | no | no |
| NO₂ | 300 km | yes | no |
| PM10 | 150 km | no | no |
| Ozone (peak season) | 150 km | yes | no |
| SO₂ | 80 km | yes | no |

## 3. Accuracy at held-out background stations

Typical error = mean absolute error in µg/m³, with mean bias in brackets. *Before* is the starting map, *after* is the corrected map.

| Pollutant | 1990s before | 1990s after | 2000–2012 before | 2000–2012 after | 2013–2023 before | 2013–2023 after | Station-years |
|---|---|---|---|---|---|---|---|
| PM2.5 | – | – | ±2.5 (-3%) | ±2.4 (-2%) | ±1.7 (-3%) | ±1.6 (-2%) | 8,477 |
| NO₂ | ±5.9 (-8%) | ±5.4 (-2%) | ±5.7 (-20%) | ±4.8 (-5%) | ±5.5 (-24%) | ±4.5 (-9%) | 32,670 |
| PM10 | ±6.1 (+8%) | ±5.3 (+3%) | ±4.9 (-2%) | ±4.5 (-2%) | ±4.1 (-3%) | ±3.8 (-1%) | 17,646 |
| Ozone (peak season) | ±9.6 (+4%) | ±7.8 (+0%) | ±6.9 (+2%) | ±6.1 (+0%) | ±7.1 (+2%) | ±6.7 (+0%) | 25,424 |
| SO₂ | ±5.9 (+31%) | ±4.3 (+10%) | ±2.5 (-2%) | ±2.3 (-1%) | ±3.7 (-35%) | ±3.6 (-20%) | 19,592 |

**By type of area (all years):**

| Pollutant | Rural before → after | Suburban before → after | Urban background before → after |
|---|---|---|---|
| PM2.5 | ±2.2 (+5%) → ±2.1 (+4%) | ±1.6 (-4%) → ±1.6 (-4%) | ±1.9 (-5%) → ±1.8 (-5%) |
| NO₂ | ±3.3 (+12%) → ±3.3 (+8%) | ±4.7 (-18%) → ±4.6 (-2%) | ±7.4 (-31%) → ±5.5 (-13%) |
| PM10 | ±3.7 (+9%) → ±3.5 (+6%) | ±4.1 (-0%) → ±3.8 (-2%) | ±5.2 (-7%) → ±4.5 (-4%) |
| Ozone (peak season) | ±6.6 (-1%) → ±6.3 (-2%) | ±6.7 (+2%) → ±6.1 (+0%) | ±8.0 (+5%) → ±7.0 (+2%) |
| SO₂ | ±1.5 (+1%) → ±1.4 (-5%) | ±4.2 (+16%) → ±3.4 (+8%) | ±5.3 (-3%) → ±4.7 (-4%) |

**Typical relative error by distance to the nearest monitor** (median absolute % error; shown in the map's hover readout):

| Pollutant | < 25 km | 25–75 km | 75–200 km | > 200 km |
|---|---|---|---|---|
| PM2.5 | 11% | 9% | 11% | 16% |
| NO₂ | 20% | 19% | 25% | 39% |
| PM10 | 11% | 12% | 14% | 19% |
| Ozone (peak season) | 5% | 4% | 5% | 10% |
| SO₂ | 36% | 38% | 50% | 46% |

Known weak spots: SO₂ (dominated by a few large point sources; correlation with stations r ≈ 0.5), PM2.5 before 1998 (too few monitors to test), and anywhere more than 200 km from a monitor.

## 4. Which interpolator? Kernel vs IDW vs kriging

Same data, same block cross-validation, single (not rural/urban) correction so the methods are compared like for like. Held-out RMSE in µg/m³ (lower is better), best settings of each method:

| Pollutant | No correction | Kernel with shrinkage (used) | Inverse distance weighting | Simple kriging |
|---|---|---|---|---|
| PM2.5 | 2.98 | 2.88 | 2.99 | 2.86 |
| NO₂ | 7.83 | 6.69 | 6.67 | 6.83 |
| PM10 | 7.38 | 6.68 | 6.66 | 6.73 |
| Ozone (peak season) | 10.75 | 9.85 | 9.83 | 9.77 |
| SO₂ | 8.79 | 7.63 | 8.07 | 7.98 |

The three are within about 2% of each other for every pollutant. The kernel method is never the worst and is the most robust (IDW is clearly worse for PM2.5 and SO₂, kriging for SO₂), so it is kept. Kriging's main extra, an uncertainty estimate, is covered here by the empirical error-by-distance table above.

## 5. Street-level NO₂ (100 m, 88 cities, 2024)

Gradient-boosted land-use regression on log NO₂ at 20 m, averaged to 100 m (cf. Vienneau et al. 2013; de Hoogh et al. 2016). Predictors: road length by class within 25–1000 m and distance to the nearest major road (Overture Maps / OpenStreetMap), built-up and green fraction within 300 m and 1 km (ESA WorldCover 2021), satellite NO₂ at 1 and 5 km, location and year. Trained on EEA stations of every type, 2021–2023; five-fold cross-validation holding out whole cities:

| | n | RMSE (µg/m³) | Bias | R² |
|---|---|---|---|---|
| 1 km satellite only (calibrated) | all | 1,691 | 9.33 | -1.76 | 0.205 |
| 1 km satellite only (calibrated) | traffic | 669 | 12.34 | -7.74 | -0.273 |
| 1 km satellite only (calibrated) | background | 892 | 6.85 | +2.3 | 0.27 |
| street-level model | all | 1,691 | 7.02 | -0.74 | 0.55 |
| street-level model | traffic | 669 | 8.64 | -2.47 | 0.377 |
| street-level model | background | 892 | 5.63 | +0.73 | 0.507 |

Anchoring the street map to the satellite at 0.5–4 km scales was tested and rejected: it raised the held-out error at monitors (RMSE 7.0 → 8.1).

## 6. What is measured and what is estimated

- **Measured:** the station squares.
- **Satellite + monitors:** PM2.5 from 1998, NO₂ from 2005.
- **Model + monitors:** PM2.5 before 1998, NO₂ before 2005, PM10, ozone and SO₂ in all years.
- **Statistical estimate:** the 100 m NO₂ street map.
- **Forecast:** CAMS European ensemble via Open-Meteo.

## 7. References

- Shen S, Li C, van Donkelaar A, Jacobs N, Wang C, Martin RV (2024). Enhancing global estimation of fine particulate matter concentrations by including geophysical a priori information in deep learning. *ACS ES&T Air*. doi:10.1021/acsestair.3c00054
- Cooper MJ, Martin RV, Hammer MS et al. (2022). Global fine-scale changes in ambient NO₂ during COVID-19 lockdowns. *Nature* 601, 380–387. doi:10.1038/s41586-021-04229-0
- Simpson D et al. (2012). The EMEP MSC-W chemical transport model – technical description. *Atmos. Chem. Phys.* 12, 7825–7865. doi:10.5194/acp-12-7825-2012
- Horálek J et al. European air quality maps, regression – interpolation – merging mapping (annual ETC reports, e.g. ETC HE Report 2024/4, maps for 2022).
- Roberts DR et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40, 913–929. doi:10.1111/ecog.02881
- Vienneau D et al. (2013). Western European land use regression incorporating satellite- and ground-based measurements of NO₂ and PM10. *Environ. Sci. Technol.* 47, 13555–13564. doi:10.1021/es403089q
- de Hoogh K et al. (2016). Development of West-European PM2.5 and NO₂ land use regression models incorporating satellite-derived and chemical transport modelling data. *Environ. Res.* 151, 1–10. doi:10.1016/j.envres.2016.07.005
- Hoesly R, Smith SJ et al. (2024). CEDS v_2024_07_08 release emission data. Zenodo. doi:10.5281/zenodo.12803197
- CIESIN (2018). Gridded Population of the World, v4.11. NASA SEDAC.
- World Health Organization (2021). WHO global air quality guidelines.
