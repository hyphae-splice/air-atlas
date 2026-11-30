# Air Atlas

**Interactive maps of outdoor air pollution since 1990: PM2.5, NO₂, PM10, ozone and SO₂, for Europe and North America. Built from satellites, chemistry models and 11,000+ official monitoring stations, with held-out validation, the estimated health toll, city pages with CSV downloads and a daily forecast.**

Live site: https://airatlas.cc ([Europe](https://airatlas.cc/europe/) · [North America](https://airatlas.cc/north-america/)) · Methods and validation: [docs/METHODS.md](docs/METHODS.md) · North America notes: [docs/NORTH_AMERICA.md](docs/NORTH_AMERICA.md)

## How it is put together
- `site/` is the whole website: static files, no server code. `site/europe/index.html` is the master page; `tools/make_region.py` builds `site/north-america/index.html` from it with the settings in `tools/regions/north_america.py`.
- `tools/make_cities.py` writes the plain city pages, the CSV downloads and the sitemap entries; `tools/csp.py` writes the content security policy into `site/_headers`. Both run at every deploy.
- `.github/workflows/daily.yml` refreshes the forecasts, the last 24 h of official station data and the active fires every morning (and on every push to `main`), rebuilds the region and city pages, then deploys to GitHub Pages and to the Cloudflare Worker `europe-air-map`.
- `.github/workflows/monthly.yml` checks for newer source data and opens an issue if it finds any. `cams.yml`, `cams-global.yml` and `photos-ee.yml` are one-off data jobs run by hand.
- `tools/build/` holds the one-off scripts that built the historical layers (they need Earth Engine and data-store credentials, which are never stored here).
- Tests: `tests/` (Playwright; run against a local server on port 8770, see each file's docstring).

## Licence
Code: MIT (`LICENSE`). Maps and data made by this project: CC BY 4.0 (`LICENSE-DATA.md`). Source data keep their own licences.

## Sources and licences
ACAG SatPM2.5 / SatNO₂ (Washington University), EMEP MSC-W, EEA air quality data, CAMS via Open-Meteo, Sensor.Community,
Overture Maps / © OpenStreetMap contributors (ODbL), ESA WorldCover (CC-BY 4.0), Google Earth Timelapse (CC-BY 4.0), Natural Earth.
