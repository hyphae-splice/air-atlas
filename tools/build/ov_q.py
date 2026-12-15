import duckdb,time,sys
def con():
    c=duckdb.connect();c.execute("INSTALL httpfs; INSTALL spatial; LOAD httpfs; LOAD spatial; SET threads=16;")   # INSTALL: a fresh machine (GitHub Actions)
    c.execute("CREATE SECRET ov (TYPE s3, KEY_ID '', SECRET '', REGION 'us-west-2')");return c
REL='s3://overturemaps-us-west-2/release/2026-11-18.0/theme=transportation/type=segment/*'
if __name__=='__main__':
    c=con();t=time.time()
    q=f"""SELECT class, count(*) n FROM read_parquet('{REL}', hive_partitioning=1)
    WHERE bbox.xmin>9.05 AND bbox.xmax<9.35 AND bbox.ymin>45.38 AND bbox.ymax<45.56 AND subtype='road' GROUP BY 1 ORDER BY 2 DESC"""
    print(c.execute(q).fetchall());print(round(time.time()-t,1),'s')
