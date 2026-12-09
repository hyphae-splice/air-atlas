# How Air Atlas is put together

(Moved here from the README on 2 Dec 2026.)

- `site/` is the whole website: static files, no server code. `site/europe/index.html` is the master page; `tools/make_region.py` builds `site/north-america/index.html` from it with the settings in `tools/regions/north_america.py`.
- `tools/make_cities.py` writes the plain city pages, the CSV downloads and the sitemap entries; `tools/csp.py` writes the content security policy into `site/_headers`. Both run at every deploy.
- `.github/workflows/daily.yml` refreshes the forecasts (`tools/forecast_cams.py`, CAMS from the Atmosphere Data Store, hourly; needs the `ADS_KEY` secret), the last 24 h of official station data (EEA; AirNow for North America) and the active fires at 05:17 and 09:17 UTC (and on every push to `main`, reusing the site's data when it is recent), rebuilds the region and city pages, then deploys to GitHub Pages and to the Cloudflare Worker `europe-air-map`.
- `.github/workflows/monthly.yml` checks for newer source data and opens an issue if it finds any. `cams.yml`, `cams-global.yml` and `photos-ee.yml` are one-off data jobs run by hand.
- `tools/build/` holds the one-off scripts that built the historical layers (they need Earth Engine and data-store credentials, which are never stored here).
- Tests: `tests/` (Playwright; run against a local server on port 8770, see each file's docstring).
- The 100 m street-level NO₂ layer: `tools/build/lur_*.py`, described in `docs/METHODS.md` sections 5 and 24. Its atlases live on R2 (`img.airatlas.cc/<region>/d3/<version>/`): `lur_pack.py <region> site --r2 <version>` writes them to `/home/claude/dl/<region>/d3/<version>/`, `stage_r2.sh` uploads them through the `r2-release` workflow.

## Image host cache
`img.airatlas.cc` is cached at Cloudflare's edge for 30 days (cache rule on the zone). After replacing files under the same path on R2, purge those URLs (Cloudflare API `POST /zones/<zone>/purge_cache` with `files`), or the old copies can be served for up to 30 days. New paths (a new `d3/<version>/` or a new year) need nothing.

## Photos on the image host (9 Dec 2026)
All satellite photo layers are now served from img.airatlas.cc (R2 bucket `airmaps-imagery`; North America under `north-america/`): whole-region photos `tl/` (`tlr2: true` in meta.json), Europe's 2022 close-ups `tlc/` (`tlc.r2: true`), and every year of the 1 km tiles `tlx/` (`tlx.r2` lists all years). These folders are no longer tracked in git (`.gitignore`); the local copies under `site/` are kept for building. `r2-sync.yml` uploads from the repository checkout, so to upload new photos either commit them on a short-lived branch and run the workflow on that branch, or upload from the workspace with `wrangler r2 object put` (needs an R2 token). After replacing files under the same path, purge them from the Cloudflare cache. The data maps (`b/`, `d1/`, `d2/`, station and city files) still ship with the site.

**Local copies of the street-level images (9 Dec 2026).** To save disk, the local staging folders `/home/claude/dl/<region>/d3/<version>/` can be deleted once uploaded; the published pages read the images from `img.airatlas.cc`. The development copy (`site5`, port 8769) reads `site5/d3/`, a link to that folder, so without it test5's street-level checks fail locally ("Detail: 5 km", 404 on `d3/...png`). Recreate with `python3 tools/build/lur_pack.py europe site --r2 v20261204` (about 440 MB; it rewrites identical files).
