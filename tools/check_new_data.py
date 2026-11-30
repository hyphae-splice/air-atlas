"""Monthly check for newer source data. Prints what is new; the workflow opens a GitHub issue if anything is found."""
import json, urllib.request, datetime as dt, re, sys
found = []
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "air-atlas/1.0 (https://airatlas.cc)"}), timeout=60).read().decode("utf-8", "ignore")
    except Exception as e: return ""
y = dt.date.today().year
# EMEP MSC-W model runs: a new reporting year appears each autumn
cat = get("https://thredds.met.no/thredds/catalog/data/EMEP/catalog.html")
reps = sorted({int(x) for x in re.findall(r"rep(20\d\d)", cat)})
if reps and reps[-1] > 2026: found.append(f"EMEP has a newer reporting run: rep{reps[-1]} (site uses rep2026)")
# ACAG satellite PM2.5 / NO2 versions
s3 = get("https://satpmdata.s3.amazonaws.com/?list-type=2&delimiter=/&prefix=")
for v in sorted(set(re.findall(r"<Prefix>([^<]+)/</Prefix>", s3))):
    if v not in ("V6.GL.03",) and v.startswith("V6") and v > "V6.GL.03": found.append(f"ACAG satellite PM2.5 has a newer version: {v}")
print("\n".join(found) if found else "nothing new")
open("new_data.txt", "w").write("\n".join(found))
