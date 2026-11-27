"""Overture (OpenStreetMap-derived) road segments around each of the 88 cities -> /home/claude/dl/lur/roads_<i>.parquet"""
import duckdb,json,math,os,sys
from concurrent.futures import ThreadPoolExecutor
from ov_q import con,REL
C=json.load(open('/home/claude/site5/meta.json'))['cities']
CLS="('motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street')"
def win(c,m=0.0):
    hy=0.125+m; hx=hy/math.cos(math.radians(c['lat'])); return c['lon']-hx,c['lon']+hx,c['lat']-hy,c['lat']+hy
def job(i):
    out=f'/home/claude/dl/lur/roads_{i}.parquet'
    if os.path.exists(out): return i,'cached'
    x0,x1,y0,y1=win(C[i],0.016); c=con()
    c.execute(f"""COPY (SELECT class, subclass, ST_AsWKB(geometry) g FROM read_parquet('{REL}', hive_partitioning=1)
      WHERE bbox.xmax>{x0} AND bbox.xmin<{x1} AND bbox.ymax>{y0} AND bbox.ymin<{y1} AND subtype='road' AND class IN {CLS}) TO '{out}.tmp' (FORMAT parquet)""")
    os.rename(out+'.tmp',out); return i,'ok'
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(job,range(len(C))): print(*r,flush=True)
