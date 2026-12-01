# Asia page: plan

**Status (1 Dec 2026): planning.** Nothing built yet. Same page code as Europe and North America, driven by a region settings file (`tools/regions/asia.py`).

## Where to start

The satellite and model inputs (ACAG PM2.5 and NO₂, CEDS emissions, FIRMS fires, Earth Engine photos) are all global, so drawing the map costs about the same per square kilometre anywhere in Asia. What changes from place to place is the number of ground monitors to check and correct the map against.

OpenAQ reference monitors per area, counting those reporting in 2025 (checked 1 Dec 2026; NO₂ counts include monitors that report in ppm):

| Area | Countries counted | PM2.5 | NO₂ | Comment |
|---|---|---|---|---|
| East Asia | JP, KR, TW, HK (CN: see note) | 1,825 | 1,822 | Dense networks; national archives go back to the 1990s or earlier |
| South Asia | IN, PK, BD, NP, LK | 531 | 318 | Almost all in India (CPCB, continuous from about 2015) |
| Southeast Asia | TH, VN, ID, PH, MY, LA, MM, SG | 245 | 119 | Mostly Thailand |
| Central Asia | KZ, UZ, KG, TJ, TM, AF, MN | 9 | 0 | One or two PM2.5 monitors per country; Mongolia's 41 NO₂ monitors stopped reporting to OpenAQ |

Note: OpenAQ lists 1,000+ Chinese monitors but only 4 reported in 2025; its China feed is stale. China's national network (CNEMC, about 1,600 sites from 2014) needs its own source.

**Central Asia is the fastest area to build but the hardest to stand behind.** With about nine PM2.5 monitors and no NO₂, the station correction would change almost nothing and there would be no held-out error to publish. Its PM2.5 is also mostly desert dust (Karakum, Kyzylkum, the dried Aral Sea bed), where the satellite PM2.5 is least reliable. We can still show it, but it should carry a "few monitors" note.

**Recommendation:** build one Asia page over the whole area in stages. Stage 1 draws every area from the global inputs at once. Stage 2 adds station correction area by area, starting with East Asia, where the monitors are best. Central Asia is on the map from Stage 1 and flagged as estimate-only. If we want a smaller first release, use the East Asia box (lat 18–54°N, lon 100–146°E).

## Region and grid
- Area: lat 11°S–55°N, lon 34–150°E (the Middle East and Iran to Japan; Indonesia; Central Asia and Mongolia; Siberia left out). It overlaps the Europe map over Turkey and the Caucasus.
- Grid: 0.1° (660 × 1,160, about 420,000 land cells; North America has 315,000), then 1 km tiles for the latest year and the health toll.
- Units: µg/m³, gases converted at 20 °C as for the other regions.

## Storage estimate

North America is measured. The Asia figures scale it by land area (map images and photos compress the sea to almost nothing) and by city count.

| | North America (measured) | Central Asia only | Whole Asia |
|---|---|---|---|
| Map images, 5 pollutants × 36 years | 12 MB | ~4 MB | ~20 MB |
| Wide photos 1984–2022 + 1 km mosaic | 27 MB | ~8 MB | ~45 MB |
| City photo windows (R2) | 100 MB (80 cities) | ~15 MB (10 cities) | ~200–250 MB (100–120 cities) |
| Stations, cities, fires, health | 10 MB | ~3 MB | ~20 MB |
| **Total live** | **~150 MB** | **~30 MB** | **~300–350 MB** |
| Raw downloads while building | 7 GB | ~2 GB | ~12–15 GB |

Limits: R2 holds 1.66 GB of the 10 GB free tier, and the site has 5,578 files; Asia adds about 700. **The build machine has only 6.3 GB free**, so global downloads are cropped to Asia as they arrive and deleted, and the North America build intermediates (`dl/na`, 7 GB) are archived before Stage 1.

## Data sources

| Layer | Source | Years | Notes |
|---|---|---|---|
| PM2.5 | ACAG SatPM2.5 V6.GL.03 (global, 0.01°) | 1998–2024 | Same product as Europe and North America. 1990–97 from an aerosol reanalysis (MERRA-2, 0.5°, from 1980) scaled to ACAG in 1998–99 |
| NO₂ | ACAG SatNO₂ V4.GL.01 (global, monthly 0.01°) | 2005–2024 | Same as the other regions |
| NO₂ before 2005 | Anenberg & Mohegh global surface NO₂, 1 km (figshare 12968114 / NASA GES DISC SFC_NITROGEN_DIOXIDE_CONC) | 1990, 1995, 2000 (also 2005–2020) | Land-use regression scaled by OMI. The 1990, 1995, 2000 and 2005 files are already downloaded (`dl/anen`). Tested in North America (1 Dec 2026): worse than carrying the 2005 satellite map back with monitor trends, and its trend is too flat. Use only where there are no early monitors, and mark those years as estimates |
| PM10, ozone, SO₂ | CAMS global reanalysis (EAC4, 0.75°) | 2003–2025 | Coarse; Stage 3 |
| Monitors | Japan NIES, Korea AirKorea, Taiwan MOENV, India CPCB, China CNEMC, Thailand PCD; OpenAQ for recent years | Varies; CNEMC from 2014, CPCB continuous from about 2015 | Bulk archives to be checked one by one; some may need a manual download |
| Emissions | CEDS by sector (as North America) | 1990–2022 | |
| Fires | FIRMS active fires (daily), MODIS MCD64A1 burned area | 2001–2025 | Large seasonal burning in Southeast Asia, Punjab and the Kazakh steppe |
| Photos | Earth Engine Timelapse annual mosaics; Sentinel-2 for city windows 2023–25 | 1984–2022 (+2023–25 cities) | Monsoon cloud may leave gaps over Southeast Asia and Bangladesh |
| Forecast | Open-Meteo (CAMS global) | daily | The free limit (about 5,000 calls an hour) is already used by Europe and North America, so Asia needs a coarser point grid (about 1°) and its own hour |
| Health | GBD baseline rates by country; GHS-POP population | | As North America |

## Stages

1. **Prep.** Free disk space; write `tools/regions/asia.py` (box, grid, cities, languages); copy the North America build scripts to Asia versions with the region as a setting.
2. **Stage 1: maps without correction.** PM2.5 and NO₂ 1990–2025 for all of Asia, photos, fires, emissions. Page live as a preview, with a note that the maps are not yet checked against monitors.
3. **Stage 2: station correction and held-out errors**, area by area: East Asia (Japan, Korea, Taiwan, Hong Kong) → India → Thailand and Vietnam → China (CNEMC) → Central Asia (few monitors; flagged rather than corrected).
4. **Stage 3: the rest.** PM10, ozone and SO₂; health toll by country and province; city pages; forecast; languages (likely ja, zh, ko, hi, ru first).

## Not used (checked 1 Dec 2026)
- IASI (AERIS): measures ammonia, CO, ozone and other gases but not NO₂.
- AMT preprint amt-2018-21: IASI nitrous oxide (N₂O, a greenhouse gas), not NO₂.
- OMNO2d (OMI, 0.25°): far coarser than the ACAG product, which already builds on OMI and TROPOMI.
- TEMPO NO₂ L3 (North America only, from Aug 2023) and the UW–Madison SAGE OMI/TROPOMI grids (built for EPA's EJSCREEN, so aimed at the US): possible later sources for North American NO₂ in 2025, the year ACAG doesn't cover yet.
