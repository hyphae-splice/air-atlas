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

## One-command build and tests (11 Dec 2026)

- `python3 tools/build_site.py` rebuilds the whole site: copies the Europe master (`/home/claude/site5/index.html`) in,
  builds every region page whose site folder exists (`site/north-america`, `site/east-asia`), the city pages, the
  content-security hashes and the translations. `--test` then runs the standard tests (static checks first, then the
  browser tests; it starts the local servers on :8769/:8770 if needed); `--test-only` skips the build. Data exports
  (`na_export.py`, `ea_export.py`, health, policies) are not rerun: they need `/home/claude/dl` and change numbers.
- Shared region code is in `tools/build/regionlib.py`: `write_meta` (keeps every setting later steps wrote; used by
  both exports), the policy-marker helpers and the EEA health formula. Changes there apply to every region.
- `tests/fixtures.py`: local browser tests set the page clock to the forecast's fetch time (so "Today" matches the
  local forecast however old it is) and load street-level tiles missing locally from `img.airatlas.cc`. test5 and
  test_d3years use it; local runs are expected to pass completely now (no "known failures").
- `tests/test_meta.py`: meta.json must keep its street-level and photo settings after a rebuild.

## East Asia preview on main (11 Dec 2026)

The preview moved from the `draft/east-asia` branch to main. `PREVIEW = True` in `tools/regions/east_asia.py` keeps it
unlisted: noindex on every page, no link from the other regions or the home page, not in the sitemap (city pages via
`index=False` in make_cities.py). The daily workflow refreshes its forecast and wildfires. To launch: set
`PREVIEW = False`, add the region to the menus and the sitemap, and rebuild.

## Earth Engine jobs and the monthly quota

The project's non-commercial quota (Contributor tier, 1,000 EECU-hours) resets on the 1st of each month at midnight
Pacific time; when it runs out the project is in restricted mode (few concurrent requests; exports refused), as on
10 Dec 2026. Run the Earth Engine-heavy jobs early in the month and one at a time: the sharp photos
(`photos-tlhx.yml`, parallel 1-2), the burned-area history (`tools/build/fires_burned.py`, which now resumes) and any
new street-level inputs (`lur_ghsl.py`, `lur_landuse.py`). The population grid for East Asia comes from the JRC server
instead (`ea_popdens.py`), so it does not need Earth Engine.

**Street-level inputs without Earth Engine (15 Dec 2026).** `lur_wc.py` and `lur_water.py` now read ESA WorldCover
straight from ESA's Cloud-Optimised GeoTIFFs on AWS (`tools/build/lur_direct.py`; only the window's part of each tile
is fetched). Earth Engine's copy sits half a 10 m pixel south of ESA's files and its `toUint8` truncates; with both
reproduced, 99 % of 20 m cells are within 5 percentage points. The deciding test (`lur_direct_predcheck.py`) rebuilt
the 100 m NO₂ of 20 windows per region for all 21 years with the new inputs and the same model: 95 % of cells
identical, 99 % within 0.6 µg/m³, every window's mean the same to 0.01 µg/m³ (`work/lur_direct_pred_*_wc.json`).
Open water: 98 % of cells identical, 0.04 % change between land and water (`work/lur_direct_water_*.json`).
`LUR_EE=1` uses Earth Engine as before.

GHSL (`lur_ghsl.py`, Europe only) switched too (15 Dec 2026): `lur_direct.ghsl_many` reads the JRC's 1000 km tile
zips in place, one at a time (8–50 MB each, 16 layers per tile), deleting each after use. The files equal Earth
Engine's in every cell (both take the nearest 100 m cell), and the 100 m NO₂ of 20 windows on tiles R4_C19 and R3_C19
is unchanged for all 21 years (median and 95th-percentile difference 0, means equal to 0.01;
`work/lur_direct_pred_europe_ghsl.json`). The JRC server stalls at times; downloads time out and retry. **The street
maps no longer need Earth Engine in any region.**

## Loading in pieces (15 Dec 2026)

- **Detail maps (5–10 km, Europe):** `tools/build/d1_tiles.py` cuts each layer-year into 10° tiles,
  `site/europe/d1/<k>/<year>/<i>_<j>.png` (tile i, j = rows i·n…, columns j·n… of the old whole-region image, row 0 at the
  southern edge; sea-only tiles left out), and writes `meta.d1[k].t = {s, tiles, years}`. `build_site.py --europe-data`
  does this from the master folder's `d1/` instead of copying the whole images. The page fetches the tiles in view,
  nearest the centre first, then the years either side when idle, and copies them into one region-sized grid per
  layer-year, so drawing (JavaScript and GPU) still sees one grid; its `.v` counts tiles in, which redoes the picture and
  re-uploads the GPU texture. Zooming into Milan on PM10: 2.4 MB → 17 kB; Paris NO₂: 289 → 84 kB. Pixel-identical.
- **Stations:** `tools/build/st_split.py` (run by `build_site.py` for every region) writes `st/<k>/s.json` and
  `st/<k>/<year>.json` next to `st/<k>.json` (still the build scripts' file) and sets `meta.stsplit`. The page fetches the
  list and the year on screen (Europe NO₂: 233 → 44 kB gzipped on a first visit), other years as they're shown, and
  every year when someone reaches for the timeline or opens a station's history.
- Base maps (`b/<k>/<year>.png`, 20–70 kB), 1 km tiles (`d2/`) and 100 m windows (`d3/`) were already loaded this way.
- **Map settings:** `tools/build/meta_split.py` (run by `build_site.py` for Europe and by `make_region.py` for each
  region page it writes) writes `m.json` (meta.json without the zoomed-in settings `d3`, `tlw`, `tlhx`, `tlc`, `tlh`) and
  `mz.json` (those settings), and points the page's preload link at `m.json`. The page reads `m.json`, falls back to
  `meta.json` if it's missing, and fetches `mz.json` when idle (within 2 s) or at the first wheel, touch or key.
  Europe's first visit: 78 → 41 kB gzipped; North America 58 → 29. `meta.json` stays complete for scripts, tests
  and the public download.
- `tests/test_tiles.py` checks the tiles and stations.

## Stale data (15 Dec 2026)

The daily job keeps yesterday's file when a refresh fails. `tools/uptime.py` (hourly, opens a `site-down` issue) now
checks every daily file's `fetched` time: forecasts (30 h) and monitor readings and fires (36 h) in all three regions.
On the map the forecast's source line reads "updated 3 hours ago" in the page's language, with ⚠ after 36 hours.

## GPU (WebGL 2) colouring (11 Dec 2026)

`GPUC` in the page (after `raster()`; not `GPU`, which is a browser built-in for WebGPU): a WebGL 2 fragment shader with the same rules as `rasterRows` — the 4-texel
sampling with "skip empty cells, need 30 % weight" (`sampleQ`), street-level windows blended by distance from their
edges (packed into one texture atlas, up to 48 windows), the 1 km tiles (second atlas, up to 32), the year cross-fade,
the edge fade and the street-zoom transparency; the colour table is a 256×1 texture. The result is read back into the
same image buffer, so the split view, backdrop, labels and stations are unchanged.
- Falls back to JavaScript (`rasterRows`, with progressive drawing) when: no WebGL 2; the context is lost; software
  WebGL (SwiftShader, llvmpipe: Chrome's fallback on blocklisted or old graphics, slower than the JavaScript path);
  the first four full pictures average over ~60 ms per megapixel; the live-street adjustment (Forecast view); more
  windows or tiles than the atlases take; `?gpu=0` in the address. `?gpu=1` forces it (tests).
- Same pictures: `tests/test_gpu.py` draws six views both ways and compares pixels (at most 0.2 % differing, ≤ 20 by
  more than a faint shade, none by more than 30). Measured: 5–340 pixels of 471,000 differ, by one colour step
  (32-bit floats on the GPU).
- Bug found while testing: creating a texture binds it to the active slot, so textures created mid-frame replaced the
  colour table; texture creation now uses its own slot (TEXTURE15).
- Speed could only be measured here on software WebGL; on a real graphics chip the shader takes a few ms per frame
  and the read-back ~5–10 ms, against ~250–300 ms for JavaScript at full street-zoom resolution.

## Accessibility (15 Dec 2026)

axe-core (WCAG 2.0/2.1 A and AA plus best practice) on the Europe, North America and East Asia maps, a city page and a
city list, desktop and phone: no violations (52 rules pass on the map page). By hand: the map takes the keyboard
(Tab to it, arrows pan a fifth of the view, + and − zoom, 0 resets; described to screen readers); the ranked cities
(their `all:unset` had removed the focus ring) and the timeline's policy markers (circles, while the focus style only
styled paths) now show the orange focus ring. The zoom buttons' names ("Zoom in" on a "+") are fine for a symbol.
Colour scale under simulated colour blindness (Machado 2009): for protanopia and deuteranopia the cleanest step (dark
green) and the red step have nearly the same lightness, and yellow and amber run together; a proposed scale with a
lighter start fixes both. Not changed yet: it changes the look of every page.

## Repository size (15 Dec 2026)

Looked at moving generated files to R2: the daily job's checkout takes 3 s (shallow), the site has 9,153 files (the
Cloudflare limit is 20,000), and the photo folders in the repo (`tlx`, `tl`, `tlc`, ~230 MB) are served from the site,
not from img.airatlas.cc, so they would need uploading first. Moving them wouldn't shrink the 1.4 GB history. Worth
doing when the file count nears the limit; not now.
