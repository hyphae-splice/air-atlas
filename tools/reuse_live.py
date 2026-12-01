"""Reuse today's live data from the deployed site instead of recomputing it, whenever the site's copy is newer.

Runs on pushes in the GitHub workflow, and as wrangler's build command before every `wrangler deploy`, so a deploy
from the plain repository files (Cloudflare's Git build, which knows nothing of the daily refresh) also ships the
current forecast instead of the copy committed to the repository.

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
def local_age(path):
    try:
        return age_h(json.load(open(os.path.join("site", path)))["fetched"])
    except Exception:
        return 1e9


for name, path in FILES.items():
    try:
        req = urllib.request.Request(f"{SITE}/{path}", headers={"User-Agent": "air-atlas-build/1.0"})
        raw = urllib.request.urlopen(req, timeout=60).read()
        h = age_h(json.loads(raw)["fetched"])
        if local_age(path) <= h:                       # the copy here is as new or newer (e.g. just refreshed)
            print(f"kept local {path}"); reused.append(name); continue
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
