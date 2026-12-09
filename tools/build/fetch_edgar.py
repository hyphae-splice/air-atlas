"""EDGAR v8.1 air pollutant emissions (JRC, 1970-2022, 0.1 deg, CC BY 4.0), cropped to a region's 0.1 deg grid.

    python3 fetch_edgar.py <pollutant> <first_year> <last_year> [sector] [region]
        pollutant: NOx, PM25, SO2, NH3, BC, CO, ...   sector: TOTALS (default), TRO (road), ENE (power), ...
        region: east_asia (default: lat 18.05.., lon 73.05.., 360 x 730 cells, the East Asia map grid)
Writes /home/claude/dl/edgar/<region>_<pollutant>_<sector>.npz with e<year> = tonnes per cell per year (float32).
Each year's zip (~16 MB) is downloaded, cropped and deleted, so the disk only holds the crops.
Source: https://edgar.jrc.ec.europa.eu/ (Crippa et al., EDGAR v8.1 air pollutants), © European Union, CC BY 4.0.
"""
import io, os, sys, zipfile, urllib.request
import numpy as np
import netCDF4

POL, Y0, Y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SEC = sys.argv[4] if len(sys.argv) > 4 else 'TOTALS'
REG = sys.argv[5] if len(sys.argv) > 5 else 'east_asia'
GRID = {'east_asia': (18.05, 73.05, 360, 730)}
LA0, LO0, NY, NX = GRID[REG]
I0, J0 = round((LA0 + 89.95) / 0.1), round((LO0 + 179.95) / 0.1)
B = f'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/v81_FT2022_AP_new/{POL}/{SEC}/emi_nc'
OUT = f'/home/claude/dl/edgar/{REG}_{POL}_{SEC}.npz'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
have = dict(np.load(OUT)) if os.path.exists(OUT) else {}
for y in range(Y0, Y1 + 1):
    if f'e{y}' in have: continue
    name = f'v8.1_FT2022_AP_{POL}_{y}_{SEC}_emi_nc.zip'
    raw = urllib.request.urlopen(urllib.request.Request(f'{B}/{name}', headers={'User-Agent': 'airatlas.cc build'}), timeout=600).read()
    z = zipfile.ZipFile(io.BytesIO(raw)); nc = [n for n in z.namelist() if n.endswith('.nc')][0]
    d = netCDF4.Dataset('mem', memory=z.read(nc))
    lat = d['lat'][:]; assert abs(lat[I0] - LA0) < 1e-3 and abs(d['lon'][J0] - LO0) < 1e-3
    a = d['emissions'][I0:I0 + NY, J0:J0 + NX]
    have[f'e{y}'] = np.ma.filled(a, 0).astype(np.float32)
    d.close(); del raw
    np.savez_compressed(OUT, **have); print(POL, SEC, y, 'total %.0f kt' % (have[f'e{y}'].sum() / 1e3), flush=True)
