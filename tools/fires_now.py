"""Last 48 h of satellite fire detections over Europe from NASA FIRMS' public VIIRS NOAA-20 file (no key needed),
binned to 0.05 deg cells. Writes OUT/fires_now.json; leaves the old file in place if the download fails."""
import csv, io, json, os, sys, datetime as dt, urllib.request, collections
OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
URL = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Europe_48h.csv"
try:
    raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "europe-air-map"}), timeout=120).read().decode()
except Exception as e:
    print("FIRMS download failed, keeping previous file:", e); sys.exit(0)
cells = collections.Counter(); days = set()
for r in csv.DictReader(io.StringIO(raw)):
    la, lo = float(r["latitude"]), float(r["longitude"])
    if not (34 <= la <= 70 and -25 <= lo <= 45) or r.get("confidence", "n") == "l": continue
    cells[(int(la // 0.05), int(lo // 0.05))] += 1; days.add(r["acq_date"])
p = []
for (a, b), n in cells.items(): p += [round(a * 0.05 + 0.025, 3), round(b * 0.05 + 0.025, 3), n]
json.dump({"fetched": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "days": sorted(days), "src": "NASA FIRMS VIIRS NOAA-20, last 48 h", "p": p},
          open(os.path.join(OUT, "fires_now.json"), "w"), separators=(",", ":"))
print("fire cells", len(cells))
