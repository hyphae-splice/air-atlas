"""ESA WorldCover 2021 around each 100 m window (python3 lur_wc.py [europe|north-america]) on a 20 m local grid: built-up fraction and green (tree+grass+crop) fraction, uint8 0-100.
Since 15 Dec 2026 read straight from ESA's files on AWS (lur_direct.wc; checked: the 100 m NO2 maps of 40 sample windows
come out the same, work/lur_direct_pred_*.json). LUR_EE=1 uses Earth Engine as before."""
import json,math,os,sys,numpy as np
from lur_windows import windows,DIRS
from concurrent.futures import ThreadPoolExecutor
EE=os.environ.get('LUR_EE')=='1'
if EE:
    import ee; k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
REG=sys.argv[1] if len(sys.argv)>1 else 'europe'; C=windows(REG); D=DIRS[REG]
if EE:
    wc=ee.ImageCollection('ESA/WorldCover/v200').first()
    img=ee.Image.cat(wc.eq(50).rename('b'),wc.eq(10).Or(wc.eq(30)).Or(wc.eq(40)).rename('g')).multiply(100)
def grid(c):
    hy=0.125+0.016; dy=20/111320; dx=dy/math.cos(math.radians(c['lat'])); hx=hy/math.cos(math.radians(c['lat']))
    nx=int(round(2*hx/dx)); ny=int(round(2*hy/dy)); return c['lon']-hx,c['lat']+hy,dx,dy,nx,ny
def job(i):
    out=f'{D}/wc_{i}.npz'
    if os.path.exists(out): return i
    if not EE:
        import lur_direct; b,g,geo=lur_direct.wc(C[i]); np.savez_compressed(out,b=b,g=g,geo=geo); return i
    x0,y0,dx,dy,nx,ny=grid(C[i]); im=img.reduceResolution(ee.Reducer.mean(),False,64).reproject(crs='EPSG:4326',crsTransform=[dx,0,x0,0,-dy,y0]).toUint8()
    B=np.zeros((ny,nx),np.uint8);G=np.zeros((ny,nx),np.uint8);T=800
    for r0 in range(0,ny,T):
        for c0 in range(0,nx,T):
            w=min(T,nx-c0);h=min(T,ny-r0)
            a=ee.data.computePixels({'expression':im,'fileFormat':'NUMPY_NDARRAY','grid':{'dimensions':{'width':w,'height':h},'affineTransform':{'scaleX':dx,'shearX':0,'translateX':x0+c0*dx,'shearY':0,'scaleY':-dy,'translateY':y0-r0*dy},'crsCode':'EPSG:4326'}})
            B[r0:r0+h,c0:c0+w]=a['b'];G[r0:r0+h,c0:c0+w]=a['g']
    np.savez_compressed(out,b=B,g=G,geo=np.array([x0,y0,dx,dy])); return i
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(job,__import__("lur_windows").todo(len(C))): print(r,flush=True)
