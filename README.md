<img src="site/icon.svg" alt="Air Atlas logo" width="96" height="96">

# Air Atlas

**Interactive maps of outdoor air pollution since 1990: PM2.5, NO₂, PM10, ozone and SO₂, for Europe and North America. Built from satellites, chemistry models and 11,000+ official monitoring stations. With estimated health toll, city pages and a daily forecast.**

Live site: https://airatlas.cc

## Logo and icons
The logo is a blurred band of the map's colour scale, from clean green to deep purple, in a circle. Files, all in `site/` and served from the site root:

| File | Size | Use |
|---|---|---|
| [`icon.svg`](site/icon.svg) | vector | the logo; the same drawing is inlined as each page's favicon |
| [`favicon.ico`](site/favicon.ico) | 16, 32, 48 px | browsers and search engines that ask for `/favicon.ico` |
| [`apple-touch-icon.png`](site/apple-touch-icon.png) | 180 px, white background | iPhone and iPad home screen |
| [`icon-192.png`](site/icon-192.png), [`icon-512.png`](site/icon-512.png) | 192 and 512 px, transparent | larger copies for posts, press and any future web-app manifest |

The PNG and ICO files are rendered from `icon.svg` (headless Chromium, so the blur comes out exactly as in the browser); re-render them if the SVG changes.

## Licence
Code: MIT (`LICENSE`). Maps and data made by this project: CC BY 4.0 (`LICENSE-DATA.md`). Source data keep their own licences.

## Sources and licences
ACAG SatPM2.5 / SatNO₂ (Washington University), EMEP MSC-W, EEA air quality data, CAMS forecasts (Copernicus Atmosphere Data Store), U.S. EPA AirNow, Sensor.Community,
Overture Maps / © OpenStreetMap contributors (ODbL), ESA WorldCover (CC-BY 4.0), Google Earth Timelapse (CC-BY 4.0), Natural Earth.
