"""Overture (OpenStreetMap-derived) emission-source outlines around each 100 m window: airport runways, taxiways
and aprons, power plants, piers, and industrial land use. -> <dir>/lu_<i>.parquet (kind, WKB geometry)
    python3 lur_landuse.py <region>"""
import os, sys, math
from concurrent.futures import ThreadPoolExecutor
from ov_q import con
from lur_windows import windows, DIRS, HALF
REG = sys.argv[1]; D = DIRS[REG]; W = windows(REG)
B = 's3://overturemaps-us-west-2/release/2026-11-18.0/theme=base'
def job(i):
    out = f'{D}/lu_{i}.parquet'
    if os.path.exists(out): return i, 'cached'
    c0 = W[i]; hy = HALF + 0.035; hx = hy / math.cos(math.radians(c0['lat'])); x0, x1, y0, y1 = c0['lon'] - hx, c0['lon'] + hx, c0['lat'] - hy, c0['lat'] + hy
    bb = f"bbox.xmax>{x0} AND bbox.xmin<{x1} AND bbox.ymax>{y0} AND bbox.ymin<{y1}"; c = con()
    c.execute(f"""COPY (
      SELECT CASE WHEN subtype='airport' THEN 'airport' WHEN subtype='power' THEN 'power_plant' ELSE 'pier' END kind, ST_AsWKB(geometry) g
        FROM read_parquet('{B}/type=infrastructure/*', hive_partitioning=1)
        WHERE {bb} AND ((subtype='airport' AND class IN ('runway','taxiway','apron')) OR (subtype='power' AND class='plant') OR subtype='pier')
      UNION ALL
      SELECT 'industrial' kind, ST_AsWKB(geometry) g FROM read_parquet('{B}/type=land_use/*', hive_partitioning=1)
        WHERE {bb} AND class='industrial'
    ) TO '{out}.tmp' (FORMAT parquet)""")
    os.rename(out + '.tmp', out); return i, 'ok'
if __name__ == '__main__':
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as ex:
        for r in ex.map(job, __import__("lur_windows").todo(len(W))): print(*r, flush=True)
