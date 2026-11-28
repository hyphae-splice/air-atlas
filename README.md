# Europe's Air since 1990

**Interactive map of Europe's air pollution since 1990: PM2.5, NO₂, PM10, ozone, SO₂ and a WHO-based index, built from satellites, models and 5,000+ monitoring stations, with held-out validation, 100 m street-level NO₂ for 88 cities and a daily forecast.**

Live site: https://hyphae-splice.github.io/europe-air-map/ · Method and validation: [docs/METHODS.md](docs/METHODS.md)


- `site/` is the whole website: static files, no build step.
- `.github/workflows/daily.yml` refreshes the forecast and the last 24 h of official station data every morning, then deploys to GitHub Pages and, when `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` secrets are set, to the Cloudflare Worker `europe-air-map`.
- `.github/workflows/monthly.yml` checks for newer source data and opens an issue if it finds any.
- `tools/build/` holds the one-off scripts that built the historical layers (they need Earth Engine credentials, which are never stored here).

## Turn on hosting
Settings → Pages → Source: **GitHub Actions**. Then run "Refresh forecast and deploy" once from the Actions tab.

## Licence
Code: MIT (`LICENSE`). Maps and data made by this project: CC BY 4.0 (`LICENSE-DATA.md`). Source data keep their own licences.

## Sources and licences
ACAG SatPM2.5 / SatNO₂ (Washington University), EMEP MSC-W, EEA air quality data, CAMS via Open-Meteo, Sensor.Community,
Overture Maps / © OpenStreetMap contributors (ODbL), ESA WorldCover (CC-BY 4.0), Google Earth Timelapse (CC-BY 4.0), Natural Earth.

## Method
Each year's map starts from satellite-based estimates (PM2.5 from 1998, NO₂ from 2005) or the EMEP model, and is then corrected with that
year's background-station measurements (`tools/build/build8.py`). Every step is tested with spatial block cross-validation
(`tools/build/resid_cv2.py`, `tools/build/interp_cv.py`); results are in [docs/METHODS.md](docs/METHODS.md) and `docs/validation.json`.
