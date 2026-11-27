"""Verified EEA measurements (E1a) for 2024 and 2025 at background stations: annual statistics per sampling point.
mean = annual mean (>= 75% time coverage); o3peak = WHO peak season: max 6-month running mean of monthly means of the daily max 8-h mean.
Files hold the whole 2013- record, so each is streamed, reduced and discarded. Output appended to e1a_2024_25.csv (resumable)."""
import requests, io, json, os, re, sys, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
A = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"; OUT = "/home/claude/dl/e1a_2024_25.csv"
LK = json.load(open("/home/claude/work/st_lookup.json")); ST, NAT, SPM = LK["st"], LK["nat"], LK["sp"]
POL = {6001: "pm", 5: "pm10", 8: "no2", 7: "o3", 1: "so2"}
def match(u):
    cc, n = u.split("/")[-2], u.split("/")[-1][:-8]
    if n in SPM: return SPM[n]
    for t in re.split(r"[._\-]", n):
        if t in ST: return t
        if f"{cc}:{t}" in NAT: return NAT[f"{cc}:{t}"]
        if cc == "CZ" and len(t) == 5 and "CZ0" + t[:4] in ST: return "CZ0" + t[:4]
    return None
done = set(pd.read_csv(OUT).url) if os.path.exists(OUT) else set()
jobs = []
for k, nm in POL.items():
    for c in [x["countryCode"] for x in requests.get(A + "/Country", timeout=60).json()]:
        body = {"countries": [c], "cities": [], "pollutants": [f"http://dd.eionet.europa.eu/vocabulary/aq/pollutant/{k}"], "dataset": 2, "source": "API",
                "dateTimeStart": "2024-01-01T00:00:00Z", "dateTimeEnd": "2025-12-31T23:59:59Z", "aggregationType": "hour"}
        for t in range(3):
            try: us = [u for u in requests.post(A + "/ParquetFile/urls", json=body, timeout=300).text.split() if u.startswith("https://")]; break
            except Exception: time.sleep(5); us = []
        for u in us:
            code = match(u)
            if code and ST[code][2].endswith("background") and u not in done: jobs.append((u, nm, code))
print("files to fetch", len(jobs), flush=True)
def o3peak(s):  # s: hourly series indexed by time
    m8 = s.rolling(8, min_periods=6).mean(); dmax = m8.resample("D").max(); mon = dmax.resample("MS").mean()
    if mon.notna().sum() < 10: return np.nan
    return float(mon.rolling(6, min_periods=6).mean().max())
def job(a):
    u, nm, code = a
    for t in range(3):
        try: d = pd.read_parquet(io.BytesIO(requests.get(u, timeout=180).content), columns=["Start", "Value", "Validity", "AggType"]); break
        except Exception: time.sleep(3)
    else: return [(u, nm, code, y, np.nan, 0.0) for y in (2024, 2025)]
    d = d[(d.Validity > 0) & d.Value.notna() & (d.Value >= 0) & (d.Start.dt.year >= 2024)]
    out = []
    for y in (2024, 2025):
        g = d[d.Start.dt.year == y]
        if g.empty: out.append((u, nm, code, y, np.nan, 0.0)); continue
        agg = g.AggType.iloc[0]; n_exp = 366 * 24 if y == 2024 else 365 * 24; n_exp = n_exp if agg == "hour" else n_exp / 24
        cov = len(g) / n_exp; s = g.set_index("Start").Value.astype(float).sort_index()
        v = (o3peak(s) if agg == "hour" else np.nan) if nm == "o3" else float(s.mean())
        out.append((u, nm, code, y, round(v, 2) if np.isfinite(v) else np.nan, round(cov, 3)))
    return out
hdr = not os.path.exists(OUT); n = 0
with ThreadPoolExecutor(32) as ex, open(OUT, "a") as f:
    if hdr: f.write("url,k,code,year,val,cov\n")
    for rows in ex.map(job, jobs):
        for r in rows: f.write(",".join(map(str, r)) + "\n")
        n += 1
        if n % 500 == 0: f.flush(); print(n, flush=True)
print("done", n, flush=True)
