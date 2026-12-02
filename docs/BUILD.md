# How Air Atlas is put together

(Moved here from the README on 2 Dec 2026.)

- `site/` is the whole website: static files, no server code. `site/europe/index.html` is the master page; `tools/make_region.py` builds `site/north-america/index.html` from it with the settings in `tools/regions/north_america.py`.
- `tools/make_cities.py` writes the plain city pages, the CSV downloads and the sitemap entries; `tools/csp.py` writes the content security policy into `site/_headers`. Both run at every deploy.
- `.github/workflows/daily.yml` refreshes the forecasts, the last 24 h of official station data and the active fires every morning (and on every push to `main`), rebuilds the region and city pages, then deploys to GitHub Pages and to the Cloudflare Worker `europe-air-map`.
- `.github/workflows/monthly.yml` checks for newer source data and opens an issue if it finds any. `cams.yml`, `cams-global.yml` and `photos-ee.yml` are one-off data jobs run by hand.
- `tools/build/` holds the one-off scripts that built the historical layers (they need Earth Engine and data-store credentials, which are never stored here).
- Tests: `tests/` (Playwright; run against a local server on port 8770, see each file's docstring).
- The 100 m street-level NO₂ layer: `tools/build/lur_*.py`, described in `docs/METHODS.md` section 5.
