"""Latest official measurements from EEA up-to-date (E2a) data: 24-hour mean ending at each station's latest hour,
for PM2.5, PM10, NO2 and O3. Needs sp_coords.json (sampling point -> lat, lon, type, station code). Writes OUT/stations_now.json."""
import requests, io, json, sys, os, time, datetime as dt, pandas as pd
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1] if len(sys.argv) > 1 else "live_out"; os.makedirs(OUT, exist_ok=True)
LK = json.load(open(sys.argv[2] if len(sys.argv) > 2 else "st_lookup.json")); ST, NAT, SPM = LK["st"], LK["nat"], LK["sp"]
import re
def match(u):
    cc, n = u.split("/")[-2], u.split("/")[-1][:-8]
    if n in SPM: return SPM[n]
    for t in re.split(r"[._\-]", n):
        if t in ST: return t
        if f"{cc}:{t}" in NAT: return NAT[f"{cc}:{t}"]
        if cc == "CZ" and "CZ0" + t[:4] in ST and len(t) == 5: return "CZ0" + t[:4]
    return None
A = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"; POL = {6001: "pm", 5: "pm10", 8: "no2", 7: "o3"}
now = dt.datetime.now(dt.timezone.utc); a = (now - dt.timedelta(days=2)).strftime("%Y-%m-%dT00:00:00Z"); b = now.strftime("%Y-%m-%dT23:59:59Z")
body = {"countries": [], "cities": [], "pollutants": [f"http://dd.eionet.europa.eu/vocabulary/aq/pollutant/{k}" for k in POL], "dataset": 1, "source": "API", "dateTimeStart": a, "dateTimeEnd": b, "aggregationType": "hour"}
cty = [c["countryCode"] for c in requests.get(A + "/Country", timeout=60).json()]; urls = []
for c in cty:
    for k in range(3):
        try: urls += [u for u in requests.post(A + "/ParquetFile/urls", json={**body, "countries": [c]}, timeout=300).text.split() if u.startswith("https://")]; break
        except Exception: time.sleep(10)
urls = [(u, match(u)) for u in urls]; urls = [x for x in urls if x[1]]
print("files with coordinates", len(urls), flush=True)
cut = pd.Timestamp(now.replace(tzinfo=None)) - pd.Timedelta(hours=60)
def job(x):
    u, code = x
    for k in range(3):
        try:
            r = requests.get(u, timeout=120); d = pd.read_parquet(io.BytesIO(r.content), columns=["Pollutant", "Start", "Value", "Validity", "AggType"]); break
        except Exception: time.sleep(5)
    else: return None
    d = d[(d.AggType == "hour") & (d.Start >= cut) & (d.Validity > -99) & d.Value.notna()]
    if d.empty: return None
    p = POL.get(int(d.Pollutant.iloc[0])); last = d.Start.max(); w = d[d.Start > last - pd.Timedelta(hours=24)]
    v = w.Value.astype(float); v = v[(v >= 0) & (v < 2000)]
    if len(v) < 12: return None
    la, lo, typ = ST[code]
    return [code, la, lo, typ, p, round(float(v.mean()), 1), last.strftime("%Y-%m-%dT%H:00Z")]
with ThreadPoolExecutor(int(os.environ.get('THREADS', 32))) as ex: rows = [r for r in ex.map(job, urls) if r]
st = {}
for code, la, lo, typ, p, v, t in rows:
    s = st.setdefault(code, {"lat": la, "lon": lo, "type": typ, "t": t}); s[p] = max(v, s.get(p, 0)); s["t"] = max(s["t"], t)
json.dump({"fetched": now.strftime("%Y-%m-%dT%H:%MZ"), "stations": [[s["lat"], s["lon"], s["type"], s.get("pm"), s.get("pm10"), s.get("no2"), s.get("o3"), s["t"]] for s in st.values()]},
          open(os.path.join(OUT, "stations_now.json"), "w"), separators=(",", ":"))
print("done", len(st), "stations", flush=True)
