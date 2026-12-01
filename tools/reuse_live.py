"""On a push (not the daily run), reuse today's live data from the deployed site instead of recomputing it.

The forecasts take about 20 minutes to rebuild (Open-Meteo is queried point by point), so a code-only push
would otherwise wait that long. For each file below this copies the live copy from airatlas.cc into site/ if it
was fetched less than MAX_H hours ago, and writes reused=<names> / missing=<names> to $GITHUB_OUTPUT so the
workflow only reruns the refresh steps whose file could not be reused.

Usage: python tools/reuse_live.py
"""
import json
import os
import urllib.request
from datetime import datetime, timezone

SITE = "https://airatlas.cc"
MAX_H = 20
FILES = {  # step name -> file
    "eu_forecast": "europe/live.json",
    "na_forecast": "north-america/live.json",
    "eu_stations": "europe/stations_now.json",
    "eu_fires": "europe/fires_now.json",
    "na_fires": "north-america/fires_now.json",
}


def age_h(stamp):
    for fmt in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M%z"):
        try:
            t = datetime.strptime(stamp, fmt)
            t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
            return (datetime.now(timezone.utc) - t).total_seconds() / 3600
        except ValueError:
            pass
    return 1e9


reused, missing = [], []
for name, path in FILES.items():
    try:
        req = urllib.request.Request(f"{SITE}/{path}", headers={"User-Agent": "air-atlas-build/1.0"})
        raw = urllib.request.urlopen(req, timeout=60).read()
        h = age_h(json.loads(raw)["fetched"])
        if h < MAX_H:
            open(os.path.join("site", path), "wb").write(raw)
            reused.append(name)
            print(f"reused {path} ({h:.1f} h old)")
            continue
        print(f"{path} is {h:.0f} h old: will refresh")
    except Exception as e:
        print(f"{path}: {type(e).__name__}: will refresh")
    missing.append(name)

with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f:
    f.write(f"reused={' '.join(reused)}\nmissing={' '.join(missing)}\n")
