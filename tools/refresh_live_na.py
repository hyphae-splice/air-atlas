"""Daily refresh of the forecast layer for the North America page.
Writes OUT/live.json in the same format as refresh_live_eu.py: the CAMS global forecast (via Open-Meteo, free, no key) on a
1 deg land grid, daily for yesterday, today and the next 3 days: US AQI (EPA) daily max in the slot the page reads as its
index ('eaqi'), PM2.5 / PM10 / NO2 daily mean, O3 daily max. No sensor network (Sensor.Community is sparse here).
Standard library only."""
import base64, json, os, sys, time, urllib.request, urllib.parse
OUT = sys.argv[1] if len(sys.argv) > 1 else "live_out"; os.makedirs(OUT, exist_ok=True)
LAT0, LON0, D, NY, NX = 15.5, -129.5, 1.0, 45, 70
MASK = bytes.fromhex("00000000ffffe000080000000fffff400020000001fffe01c2138000000ffff8077ffc000000ffe7e00af800000003ff1fc07c200000001ff87f7fee000000007fe0fdffe00000003bff80e1fe00000001dfff000ff80000000ffffc007fc00000003ffff001fe00000003fffffe07f00000000ffffffe7f800000003ffffffffc00000001fffffffff800000007ffffffffe00000003fffffffffe0000003ffffffffffc000001fffffffffff800000ffffffffffff000003fffffffffffc00001ffffffffffff00000ffffffffffffe00003ffffffffffffe8001ffffffffffffffc007ffffffffffffff801fffffffffffffffc07fffffffffffffffc1ffffffffffffffff07fffffffffffffffc1ffffffffffffffff07fffffffffffffffc7ffffffffffffffff3ffffffffffffffffdffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffc")
pts = [(i, j) for i in range(NY) for j in range(NX) if MASK[(i * NX + j) >> 3] & (128 >> ((i * NX + j) & 7))]
def get(url, tries=4):
    """Open-Meteo's free tier allows about 5,000 location-calls an hour, and the Europe and North America
    forecasts together use ~5,500, so a 429 means waiting for the hourly window: 5-minute waits, up to ~75 min."""
    k = busy = 0
    while True:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "airatlas.cc/1.0 (https://airatlas.cc)"})
            with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read())
        except Exception as e:
            if getattr(e, "code", None) == 429 and busy < 15:
                busy += 1; print("rate limited, waiting 5 min", busy, flush=True); time.sleep(300); continue
            k += 1
            if k >= tries: raise RuntimeError(url[:120])
            print("retry", k, str(e)[:120], flush=True); time.sleep(30 * k)
VARS = ["us_aqi", "pm2_5", "pm10", "nitrogen_dioxide", "ozone"]
res = {v: [] for v in VARS}; days = None
for s in range(0, len(pts), 100):
    ch = pts[s:s + 100]
    q = urllib.parse.urlencode({"latitude": ",".join(f"{LAT0 + D * i:.3f}" for i, _ in ch), "longitude": ",".join(f"{LON0 + D * j:.3f}" for _, j in ch),
        "hourly": ",".join(VARS), "past_days": 1, "forecast_days": 4, "domains": "cams_global", "timezone": "GMT"})
    d = get("https://air-quality-api.open-meteo.com/v1/air-quality?" + q); d = d if isinstance(d, list) else [d]
    for x in d:
        t = x["hourly"]["time"]; days = days or sorted(set(z[:10] for z in t))
        for v in VARS:
            a = x["hourly"][v]; per = []
            for dd in days:
                vals = [a[k] for k in range(len(t)) if t[k].startswith(dd) and a[k] is not None]
                if not vals: per.append(None)
                elif v in ("us_aqi", "ozone"): per.append(max(vals))
                else: per.append(sum(vals) / len(vals))
            res[v].append(per)
    print("forecast", s, len(pts), flush=True); time.sleep(11)
def pack(v, scale):
    out = []
    for di in range(len(days)):
        b = bytes(255 if res[v][p][di] is None else max(0, min(254, round(res[v][p][di] * scale))) for p in range(len(pts)))
        out.append(base64.b64encode(b).decode())
    return out
now = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
json.dump({"fetched": now, "days": days, "index": "us", "grid": {"lat0": LAT0, "lon0": LON0, "d": D, "ny": NY, "nx": NX}, "mask": base64.b64encode(MASK).decode(),
    "v": {"eaqi": pack("us_aqi", 0.5), "pm": pack("pm2_5", 2), "pm10": pack("pm10", 1), "no2": pack("nitrogen_dioxide", 2), "o3": pack("ozone", 1)},
    "scale": {"eaqi": 0.5, "pm": 2, "pm10": 1, "no2": 2, "o3": 1}, "sensors": []}, open(os.path.join(OUT, "live.json"), "w"), separators=(",", ":"))
print("done", now, len(pts), "grid points, days", days[0], "to", days[-1])
