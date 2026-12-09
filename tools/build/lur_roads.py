"""Overture (OpenStreetMap-derived) road segments around each 100 m window -> <dir>/roads_<i>.parquet
    python3 lur_roads.py [europe|north-america]"""
import duckdb,json,math,os,sys
from concurrent.futures import ThreadPoolExecutor
from ov_q import con,REL
from lur_windows import windows,DIRS
REG=sys.argv[1] if len(sys.argv)>1 else 'europe'; C=windows(REG); D=DIRS[REG]
CLS="('motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street')"
def win(c,m=0.0):
    hy=0.125+m; hx=hy/math.cos(math.radians(c['lat'])); return c['lon']-hx,c['lon']+hx,c['lat']-hy,c['lat']+hy
def job(i):
    out=f'{D}/roads_{i}.parquet'
    if os.path.exists(out): return i,'cached'
    x0,x1,y0,y1=win(C[i],0.016); c=con()
    c.execute(f"""COPY (SELECT class, subclass, ST_AsWKB(geometry) g FROM read_parquet('{REL}', hive_partitioning=1)
      WHERE bbox.xmax>{x0} AND bbox.xmin<{x1} AND bbox.ymax>{y0} AND bbox.ymin<{y1} AND subtype='road' AND class IN {CLS}) TO '{out}.tmp' (FORMAT parquet)""")
    os.rename(out+'.tmp',out); return i,'ok'
if __name__=='__main__':
    with ThreadPoolExecutor(int(os.environ.get('JOBS',4))) as ex:
        for r in ex.map(job,__import__("lur_windows").todo(len(C))): print(*r,flush=True)
