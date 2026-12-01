"""Daily refresh of the live layer for 'Europe's Air since 1990'.
Writes OUT/live.json: CAMS Europe forecast (via Open-Meteo, free, no key) on a 0.75 deg land grid, daily for
yesterday, today and the next 3 days (European AQI daily max, PM2.5/PM10/NO2 daily mean, O3 daily max),
plus Sensor.Community outdoor PM2.5 24-hour means. Standard library only."""
import base64, json, os, sys, time, urllib.request, urllib.parse
OUT = sys.argv[1] if len(sys.argv) > 1 else "live_out"; os.makedirs(OUT, exist_ok=True)
LAT0, LON0, D, NY, NX = 34.375, -24.625, 0.75, 48, 94
MASK = bytes.fromhex("000001fffffffe00000cfffc000003fffffff803f039fff000000fffffffe01fecffffc00001ff8fffff00ffffffff000007ff803ffc07fffffffc00001fff801ffc3ffffffff00001ffffc1c0f8ffffffffc00003fffb8781ffffffffff00000ffff21e1ffffffffffc00001ffff039fffffffffff000007fffe0fffffff1fe0fc00003fffff3ffffffc0007f00000ffffff3ffffffc003fc00000f8fffffffffffd83ff00000007fffffffffffffffc0000003ffffffffffffffff0000001ffffffffffffffffc000003fffffffffffffffff000007fffffffffffffffffc0000fffffffffffffffffff00003ffffffffffffffffffc0000fffffffffffffffffff00023ffffffffffffffffffc001dfffffffffffffffffff0007fffffffffffffffffffc001ffffffffffffffffffff0003fffffffffffffffffffc0000fffffffffffffffffff00180ffffffffffffffffffc00f81ffffffffffffffffff000f07fffffffffffffffffc001c3ffffffffffffffffff000707fffffffffffffffffc000007fffffffffffffffff000080fffffffffffffffffc0003fffffffffffffffffff000007f3fffffffffffffffc00001fe3fffffffffffffffffe0ffe00fffffffffffffffffffe00003ffffffffffffffffff000007fffffffffffffffff800003fffffffffffffffffc000007ffffffffffffffffe000000fffffffffffff7ffc00000007fffffffffffc020000000007ffffffffffff800000000007ffffffffffffc00000000001ffffffffff")
pts = [(i, j) for i in range(NY) for j in range(NX) if MASK[(i * NX + j) >> 3] & (128 >> ((i * NX + j) & 7))]
def get(url, tries=4, raw=False):
    """Open-Meteo's free tier allows about 5,000 location-calls an hour, and the Europe and North America
    forecasts together use ~5,500, so a 429 means waiting for the hourly window: 5-minute waits, up to ~75 min."""
    k = busy = 0
    while True:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "air-atlas/1.0 (https://airatlas.cc)"})
            with urllib.request.urlopen(req, timeout=300) as r:
                b = r.read(); return b if raw else json.loads(b)
        except Exception as e:
            if getattr(e, "code", None) == 429 and busy < 15:
                busy += 1; print("rate limited, waiting 5 min", busy, flush=True); time.sleep(300); continue
            k += 1
            if k >= tries: raise RuntimeError(url[:120])
            print("retry", k, str(e)[:120], flush=True); time.sleep(30 * k)
VARS = ["european_aqi", "pm2_5", "pm10", "nitrogen_dioxide", "ozone"]
res = {v: [] for v in VARS}; days = None
for s in range(0, len(pts), 100):
    ch = pts[s:s + 100]
    q = urllib.parse.urlencode({"latitude": ",".join(f"{LAT0 + D * i:.3f}" for i, _ in ch), "longitude": ",".join(f"{LON0 + D * j:.3f}" for _, j in ch),
        "hourly": ",".join(VARS), "past_days": 1, "forecast_days": 4, "domains": "auto", "timezone": "GMT"})
    d = get("https://air-quality-api.open-meteo.com/v1/air-quality?" + q); d = d if isinstance(d, list) else [d]
    for x in d:
        t = x["hourly"]["time"]; days = days or sorted(set(z[:10] for z in t))
        for v in VARS:
            a = x["hourly"][v]; per = []
            for dd in days:
                vals = [a[k] for k in range(len(t)) if t[k].startswith(dd) and a[k] is not None]
                if not vals: per.append(None)
                elif v in ("european_aqi", "ozone"): per.append(max(vals))
                else: per.append(sum(vals) / len(vals))
            res[v].append(per)
    print("forecast", s, len(pts), flush=True); time.sleep(11)
def pack(v, scale):
    out = []
    for di in range(len(days)):
        b = bytes(255 if res[v][p][di] is None else max(0, min(254, round(res[v][p][di] * scale))) for p in range(len(pts)))
        out.append(base64.b64encode(b).decode())
    return out
sensors = []
for s in get("https://data.sensor.community/static/v2/data.24h.json"):
    loc = s.get("location", {})
    try: la, lo = float(loc["latitude"]), float(loc["longitude"])
    except Exception: continue
    if loc.get("indoor") == 1 or not (34 < la < 70 and -25 < lo < 45): continue
    vals = {x["value_type"]: x["value"] for x in s.get("sensordatavalues", [])}
    try: p2 = float(vals["P2"])
    except Exception: continue
    if 0 <= p2 < 300: sensors.append([round(la, 3), round(lo, 3), round(p2, 1)])
now = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
json.dump({"fetched": now, "days": days, "grid": {"lat0": LAT0, "lon0": LON0, "d": D, "ny": NY, "nx": NX}, "mask": base64.b64encode(MASK).decode(),
    "v": {"eaqi": pack("european_aqi", 1), "pm": pack("pm2_5", 2), "pm10": pack("pm10", 1), "no2": pack("nitrogen_dioxide", 2), "o3": pack("ozone", 1)},
    "scale": {"eaqi": 1, "pm": 2, "pm10": 1, "no2": 2, "o3": 1}, "sensors": sensors}, open(os.path.join(OUT, "live.json"), "w"), separators=(",", ":"))
print("done", now, len(pts), "grid points,", len(sensors), "sensors, days", days[0], "to", days[-1])
