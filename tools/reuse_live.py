"""Reuse today's live data from the deployed site instead of recomputing it, whenever the site's copy is newer.

Runs on pushes in the GitHub workflow, and as wrangler's build command before every `wrangler deploy`, so a deploy
from the plain repository files (Cloudflare's Git build, which knows nothing of the daily refresh) also ships the
current forecast instead of the copy committed to the repository.

The forecasts take several minutes to rebuild, so a code-only push would otherwise wait that long. A forecast in
the newer format (live.json "v": 2, 3 Dec 2026) comes with its images (live/d_<v>.png, live/h_<v>_<day>.png),
which are copied with it; an older-format live.json on the site counts as missing, so the push rebuilds it. For each file below this copies the live copy from airatlas.cc into site/ if it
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
    "na_stations": "north-america/stations_now.json",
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
        j = json.loads(raw); h = age_h(j["fetched"])
        if name.endswith("_forecast") and j.get("v") != 2:
            print(f"{path} is in the old format: will refresh"); missing.append(name); continue
        if local_age(path) <= h:                       # the copy here is as new or newer (e.g. just refreshed)
            print(f"kept local {path}"); reused.append(name); continue
        if h < MAX_H:
            if name.endswith("_forecast"):             # its images first, so live.json never points at missing ones
                d = os.path.join("site", os.path.dirname(path), "live"); os.makedirs(d, exist_ok=True)
                names = [f"d_{v}.png" for v in j["scale"]] + [f"h_{v}_{k}.png" for v in j.get("hourly", []) for k in range(len(j["days"]))]
                for n in names:
                    rq = urllib.request.Request(f"{SITE}/{os.path.dirname(path)}/live/{n}", headers={"User-Agent": "air-atlas-build/1.0"})
                    open(os.path.join(d, n), "wb").write(urllib.request.urlopen(rq, timeout=60).read())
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
