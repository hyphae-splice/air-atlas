# Europe's Air since 1990

Interactive map of air pollution in Europe, 1990–2024: an air quality index (WHO 2021), PM2.5, NO₂, PM10, ozone and SO₂,
with monitoring stations, satellite fire detections, 100 m street-level NO₂ around 88 cities, and a daily CAMS forecast.

- `site/` is the whole website: static files, no build step.
- `.github/workflows/daily.yml` refreshes the forecast, the last 24 h of official station data and the last 48 h of fires every morning, then deploys to GitHub Pages (and to Cloudflare Pages if `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` secrets are set).
- `.github/workflows/monthly.yml` checks for newer source data and opens an issue if it finds any.
- `tools/build/` holds the one-off scripts that built the historical layers (they need Earth Engine credentials, which are never stored here).

## Turn on hosting
Settings → Pages → Source: **GitHub Actions**. Then run "Refresh forecast and deploy" once from the Actions tab.

## Sources and licences
ACAG SatPM2.5 / SatNO₂ (Washington University), EMEP MSC-W, EEA air quality data, CAMS via Open-Meteo, Sensor.Community,
NASA FIRMS, Overture Maps / © OpenStreetMap contributors (ODbL), ESA WorldCover (CC-BY 4.0), Google Earth Timelapse (CC-BY 4.0), Natural Earth.
