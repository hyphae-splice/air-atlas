"""Fill 2023-2025 station gaps from EEA verified measurements (E1a, API dataset 2) for countries whose files the
first fetch could not use: Turkey (2023), Austria and Ireland (file names use sampling-point IDs that are not in our
station lookup), and the unmatched part of Spain.

Each file holds the sampling point's whole record (2013 on). A file is assigned to a station
  1. by name, as in fetch_e1a.py, or
  2. by fingerprint: its yearly means for 2013-2022 are compared with every station of that pollutant inside the
     country; accepted when the median relative difference over >= 3 common years is under 2 % and the next-best
     station is at least 3x worse. (The same monitor gives the same yearly mean in both sources.)
Yearly means need >= 75 % time coverage. Output: dl/e1a_fill.csv (station index in st/<k>.json, k, year, value)."""
import requests, io, json, re, os, sys, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
A = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"; OUT = "/home/claude/dl/e1a_fill.csv"
LK = json.load(open("/home/claude/work/st_lookup.json")); ST, NAT, SPM = LK["st"], LK["nat"], LK["sp"]
POL = {6001: "pm", 5: "pm10", 8: "no2", 1: "so2"}
BOX = {"TR": (35.8, 42.2, 25.6, 44.9), "AT": (46.3, 49.1, 9.5, 17.2), "IE": (51.3, 55.5, -10.7, -5.9), "ES": (27.5, 44.0, -18.3, 4.4)}
def match(u):
    cc, n = u.split("/")[-2], u.split("/")[-1][:-8]
    if n in SPM: return SPM[n]
    for t in re.split(r"[._\-]", n):
        if t in ST: return t
        if f"{cc}:{t}" in NAT: return NAT[f"{cc}:{t}"]
    return None
st = {k: json.load(open(f"/home/claude/dl/st_pre_openaq/{k}.json")) for k in POL.values()}
code2i = {k: {} for k in st}          # station code -> index, via coordinates of the lookup entry
for k, d in st.items():
    pos = {(round(s[0], 3), round(s[1], 3)): i for i, s in enumerate(d["s"])}
    for c, v in ST.items():
        i = pos.get((round(v[0], 3), round(v[1], 3)))
        if i is not None: code2i[k][c] = i
vals = {k: {} for k in st}            # index -> {year: value}
for k, d in st.items():
    for y, L in d["v"].items():
        for i, v in L: vals[k].setdefault(i, {})[int(y)] = v
def yearly(d):
    d = d[(d.Validity > 0) & d.Value.notna()].copy(); d["Value"] = d.Value.astype(float); d = d[d.Value >= 0]
    out = {}
    for y, g in d.groupby(d.Start.dt.year):
        agg = g.AggType.iloc[0]; n = (366 if y % 4 == 0 else 365) * (24 if agg == "hour" else 1)
        if len(g) / n >= 0.75: out[int(y)] = float(g.Value.mean())
    return out
def fingerprint(k, cc, yv):
    la0, la1, lo0, lo1 = BOX[cc]; best = []
    for i, s in enumerate(st[k]["s"]):
        if not (la0 < s[0] < la1 and lo0 < s[1] < lo1): continue
        h = vals[k].get(i, {}); com = [y for y in yv if y <= 2022 and y in h and h[y] > 0]
        if len(com) < 3: continue
        best.append((float(np.median([abs(yv[y] / h[y] - 1) for y in com])), i))
    best.sort()
    if best and best[0][0] < 0.02 and (len(best) == 1 or best[1][0] > 3 * best[0][0] + 1e-9): return best[0][1]
    return None
jobs = []
for cc in BOX:
    for p, k in POL.items():
        body = {"countries": [cc], "cities": [], "pollutants": [f"http://dd.eionet.europa.eu/vocabulary/aq/pollutant/{p}"], "dataset": 2, "source": "API",
                "dateTimeStart": "2023-01-01T00:00:00Z", "dateTimeEnd": "2025-12-31T23:59:59Z", "aggregationType": "hour"}
        us = [u for u in requests.post(A + "/ParquetFile/urls", json=body, timeout=300).text.split() if u.startswith("https://")]
        for u in us:
            c = match(u)
            if cc == "ES" and c: continue     # Spain: only files the first fetch could not place
            jobs.append((u, k, cc, c))
print("files", len(jobs), flush=True)
def job(a):
    u, k, cc, c = a
    for t in range(3):
        try: d = pd.read_parquet(io.BytesIO(requests.get(u, timeout=180).content), columns=["Start", "Value", "Validity", "AggType"]); break
        except Exception: time.sleep(3)
    else: return []
    yv = yearly(d); i = code2i[k].get(c) if c else None; how = "name"
    if i is None: i = fingerprint(k, cc, yv); how = "fingerprint"
    if i is None: return [(cc, k, -1, y, round(v, 2), "unplaced") for y, v in yv.items() if y >= 2023]
    return [(cc, k, i, y, round(v, 2), how) for y, v in yv.items() if y >= 2023]
rows = []
with ThreadPoolExecutor(24) as ex:
    for n, r in enumerate(ex.map(job, jobs)):
        rows += r
        if n % 200 == 0: print(n, flush=True)
pd.DataFrame(rows, columns=["cc", "k", "i", "year", "val", "how"]).to_csv(OUT, index=False); print("done", len(rows), flush=True)
