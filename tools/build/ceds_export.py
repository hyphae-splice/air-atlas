"""Write a region's ceds.json: yearly emissions by country and sector, 1990-2022, from CEDS v2024_07_08.

    python3 tools/build/ceds_export.py europe site/europe/ceds.json
    python3 tools/build/ceds_export.py north_america site/north-america/ceds.json
    python3 tools/build/ceds_export.py east_asia site/east-asia/ceds.json

Reads the CEDS "emissions_by_country_sector" CSVs (kt per year) from dl/ceds/
(download: doi:10.5281/zenodo.12803197). CEDS's ~60 sectors are grouped into the
seven the side panel shows. International shipping and aviation are not counted
(CEDS reports them globally, not by country).
"""
import json
import os
import sys

import pandas as pd

DL = os.environ.get("DL", "/home/claude/dl")
YEARS = list(range(1990, 2023))
SECTORS = ["Power & heat", "Industry", "Road transport", "Ships, rail & planes",
           "Homes & offices", "Farming", "Other"]
SPECIES = {"nox": "NOx", "so2": "SO2", "nh3": "NH3", "bc": "BC"}
REGIONS = {
    "europe": "AL AT BA BE BG BY CH CY CZ DE DK EE ES FI FR GB GR HR HU IE IS IT LT LU LV MD ME MK MT NL NO PL PT RO RS RU SE SI SK TR UA".split(),
    "north_america": "US CA MX".split(),
    "east_asia": "CN HK MO TW JP KR KP MN".split(),
}
# ISO-2 (site) to ISO-3 (CEDS); only the codes the regions use
ISO3 = {"CN": "chn", "HK": "hkg", "MO": "mac", "TW": "twn", "JP": "jpn", "KR": "kor", "KP": "prk", "MN": "mng", "AL": "alb", "AT": "aut", "BA": "bih", "BE": "bel", "BG": "bgr", "BY": "blr", "CH": "che", "CY": "cyp",
        "CZ": "cze", "DE": "deu", "DK": "dnk", "EE": "est", "ES": "esp", "FI": "fin", "FR": "fra", "GB": "gbr",
        "GR": "grc", "HR": "hrv", "HU": "hun", "IE": "irl", "IS": "isl", "IT": "ita", "LT": "ltu", "LU": "lux",
        "LV": "lva", "MD": "mda", "ME": "mne", "MK": "mkd", "MT": "mlt", "NL": "nld", "NO": "nor", "PL": "pol",
        "PT": "prt", "RO": "rou", "RS": "srb", "RU": "rus", "SE": "swe", "SI": "svn", "SK": "svk", "TR": "tur",
        "UA": "ukr", "US": "usa", "CA": "can", "MX": "mex"}


def group(sector):
    """CEDS sector code -> index into SECTORS (None = not counted)."""
    if sector.startswith(("1A3ai", "1A3di_International")):
        return None                       # international aviation and shipping
    if sector.startswith("1A1"):
        return 0                          # power plants, heat plants, refineries
    if sector.startswith(("1A2", "2")):
        return 1                          # industrial fuel use and processes
    if sector.startswith("1A3b"):
        return 2
    if sector.startswith("1A3"):
        return 3                          # rail, domestic shipping and aviation, other transport
    if sector.startswith(("1A4a", "1A4b")):
        return 4                          # commercial and residential buildings
    if sector.startswith(("1A4c", "3")):
        return 5                          # farm machinery, manure, soils, crops
    return 6                              # fugitive, waste, other


def r(v):
    return round(float(v), 1 if v >= 10 else 2)


def main(region, out):
    codes = REGIONS[region]
    res = {c: {} for c in codes}
    for sp, name in SPECIES.items():
        d = pd.read_csv(f"{DL}/ceds/{name}_CEDS_emissions_by_country_sector_v2024_07_08.csv")
        d = d[d.country.isin([ISO3[c] for c in codes])].copy()
        d["g"] = d.sector.map(group)
        d = d.dropna(subset=["g"])
        g = d.groupby(["country", "g"])[[f"X{y}" for y in YEARS]].sum()
        for c in codes:
            res[c][sp] = [[r(g.loc[(ISO3[c], k)].get(f"X{y}", 0)) if (ISO3[c], k) in g.index else 0 for y in YEARS]
                          for k in range(len(SECTORS))]
    json.dump({"years": YEARS, "sectors": SECTORS, "units": "kt per year", "c": res}, open(out, "w"), separators=(",", ":"))
    print(out, len(codes), "countries")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
