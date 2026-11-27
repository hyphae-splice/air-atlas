"""Sharper Timelapse imagery. Europe tiles: 10x10 deg at 0.01 deg (1000x1000 px) -> /home/claude/dl/tlx/<y>/<r>_<c>.webp
(row r from the north, lat 74-10r .. 64-10r; col c lon -25+10c ..). City windows (2022): same windows as the street-level NO2, ~33 m."""
import ee,json,io,os,sys,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
ic=ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
def vis(y): return ic.filter(ee.Filter.eq('year',y)).first().visualize(bands=['red','green','blue'],min=0,max=200,gamma=1.1)
def cp(im,w,h,dx,dy,x0,y0):
    for t in range(4):
        try:
            b=ee.data.computePixels({'expression':im,'fileFormat':'PNG','grid':{'dimensions':{'width':w,'height':h},'affineTransform':{'scaleX':dx,'shearX':0,'translateX':x0,'shearY':0,'scaleY':-dy,'translateY':y0},'crsCode':'EPSG:4326'}})
            return Image.open(io.BytesIO(b)).convert('RGB')
        except Exception as e: err=e
    raise err
# land tiles from the 0.2 deg base grid (lon -25..45, lat 34..70, rows south->north)
base=np.asarray(Image.open('/home/claude/site5/b/aqi.png'))[:180]; base=base if base.ndim==2 else base[...,0]
def land(r,c):
    la1=74-10*r; la0=la1-10; lo0=-25+10*c
    rows=slice(max(0,int((la0-34)/.2)),max(0,min(180,int((la1-34)/.2)))); cols=slice(int((lo0+25)/.2),int((lo0+35)/.2))
    sub=base[rows,cols]; return sub.size>0 and (sub>0).mean()>0.005
TILES=[(r,c) for r in range(4) for c in range(7) if land(r,c)]
def europe(y):
    os.makedirs(f'/home/claude/dl/tlx/{y}',exist_ok=True); im=vis(y)
    def one(rc):
        r,c=rc;f=f'/home/claude/dl/tlx/{y}/{r}_{c}.webp'
        if os.path.exists(f): return
        cp(im,1000,1000,.01,.01,-25+10*c,74-10*r).save(f,'WEBP',quality=70,method=6)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one,TILES))
    print('europe',y,len(TILES),'tiles',flush=True)
def cities(y=2022):
    os.makedirs(f'/home/claude/dl/tlc',exist_ok=True); im=vis(y); C=json.load(open('/home/claude/site5/meta.json'))['cities']
    def one(i):
        f=f'/home/claude/dl/tlc/{i}.webp'
        if os.path.exists(f): return
        g=json.load(open(f'/home/claude/dl/lur/out_{i}.json')); n=g['shape'][0]*3; m=g['shape'][1]*3
        cp(im,m,n,g['dlon']/3,g['dlat']/3,g['lon0'],g['lat0']).save(f,'WEBP',quality=72,method=6)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one,range(len(C))))
    print('cities done',flush=True)
if __name__=='__main__':
    print('land tiles',len(TILES),TILES,flush=True)
    for a in sys.argv[1:]:
        cities() if a=='cities' else europe(int(a))
