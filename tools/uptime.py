"""Check that airatlas.cc is up: pages, data, photos, the daily forecast and the old-domain redirects.

Run by .github/workflows/uptime.yml every hour. Prints one line per check and
exits 1 if any check fails (the workflow then opens or updates an issue).
"""
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "air-atlas-uptime/1.0 (https://airatlas.cc)"}
SITE = "https://airatlas.cc"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(url, follow=True):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers=UA)
    try:
        with opener.open(req, timeout=30) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def page(path, must):
    s, _, b = get(SITE + path)
    return s == 200 and must.encode() in b, f"{s}, {len(b):,} bytes"


def data(path, key):
    s, _, b = get(SITE + path)
    try:
        ok = s == 200 and key in json.loads(b)
    except ValueError:
        ok = False
    return ok, f"{s}"


def photo(url):
    s, h, b = get(url)
    return s == 200 and len(b) > 1000 and "image" in h.get("Content-Type", h.get("content-type", "")), f"{s}, {len(b):,} bytes"


def fresh(path, hours=30):
    s, _, b = get(SITE + path)
    try:
        t = datetime.strptime(json.loads(b)["fetched"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    except (ValueError, KeyError):
        return False, f"{s}, no timestamp"
    age = (datetime.now(timezone.utc) - t).total_seconds() / 3600
    return age < hours, f"fetched {t:%Y-%m-%d %H:%M}Z ({age:.0f} h ago)"


def moved(src, dst):
    s, h, _ = get(src, follow=False)
    loc = h.get("Location") or h.get("location") or ""
    return s in (301, 308) and loc == dst, f"{s} → {loc or '(no Location)'}"


CHECKS = [
    ("Europe map", lambda: page("/europe/", "airatlas.cc")),
    ("North America map", lambda: page("/north-america/", "airatlas.cc")),
    ("City page", lambda: page("/europe/cities/london/", "London")),
    ("Cities table", lambda: page("/north-america/cities/", "New York")),
    ("Europe map data", lambda: data("/europe/meta.json", "cities")),
    ("North America health", lambda: data("/north-america/health.json", "regions")),
    ("Europe forecast is fresh", lambda: fresh("/europe/live.json")),
    ("North America forecast is fresh", lambda: fresh("/north-america/live.json")),
    ("Photos (img.airatlas.cc)", lambda: photo("https://img.airatlas.cc/tlw/1990/0.avif")),
    ("Photos, old address", lambda: photo("https://img.airmaps.earth/north-america/tlw/1990/0.avif")),
    ("airmaps.earth redirects", lambda: moved("https://airmaps.earth/europe/cities/london/?x=1", SITE + "/europe/cities/london/?x=1")),
    ("www.airmaps.earth redirects", lambda: moved("https://www.airmaps.earth/", SITE + "/")),
    ("www.airatlas.cc redirects", lambda: moved("https://www.airatlas.cc/north-america/", SITE + "/north-america/")),
]


def main():
    bad = 0
    for name, fn in CHECKS:
        try:
            ok, info = fn()
        except Exception as e:  # network errors count as failures
            ok, info = False, f"{type(e).__name__}: {e}"
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {info}")
    print(f"\n{len(CHECKS) - bad}/{len(CHECKS)} checks passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
