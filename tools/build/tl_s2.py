"""Sentinel-2 cloud-free summer composites (Apr-Sep median, Cloud Score+ >= 0.6) for years after the Timelapse record,
colour-matched to Timelapse 2022 so years blend. Same tile layout as tl_detail.py."""
import ee,json,io,os,sys,time,numpy as np
from PIL import Image
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
def comp(y):
    s2=ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(f'{y}-05-01',f'{y}-09-15').filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE',20))
    cs=ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
    s2=s2.linkCollection(cs,['cs_cdf']).map(lambda i:i.updateMask(i.select('cs_cdf').gte(0.6)))
    return s2.select(['B4','B3','B2']).median().visualize(min=0,max=2600,gamma=1.25)
def cp(im,w,h,dx,dy,x0,y0):
    err=None
    for t in range(4):
        try:
            b=ee.data.computePixels({'expression':im,'fileFormat':'PNG','grid':{'dimensions':{'width':w,'height':h},'affineTransform':{'scaleX':dx,'shearX':0,'translateX':x0,'shearY':0,'scaleY':-dy,'translateY':y0},'crsCode':'EPSG:4326'}})
            return Image.open(io.BytesIO(b)).convert('RGBA')
        except Exception as e: err=e; time.sleep(5)
    raise err
def match(src,ref,valid):
    """per-channel histogram matching of src to ref over valid pixels"""
    out=src.copy()
    for c in range(3):
        s=src[...,c][valid];r=ref[...,c][valid]
        if s.size<100: continue
        sq=np.percentile(s,np.linspace(0,100,101));rq=np.percentile(r,np.linspace(0,100,101))
        out[...,c]=np.interp(src[...,c],sq,rq)
    return out

def base_year(y):
    """2820 x 1320 base photo (lon -32..62, lat 30..74). S2 inside lon -25..47; Timelapse 2022 elsewhere and where S2 has no data."""
    out=f'/home/claude/dl/ee/tl2/tl_{y}.webp'
    if os.path.exists(out): return
    ref=np.asarray(Image.open('/home/claude/dl/ee/tl2/tl_2022.webp').convert('RGB')).astype(float)
    im=comp(y);d=94/2820;A=np.zeros((1320,2820,4))
    from concurrent.futures import ThreadPoolExecutor
    def tile(ij):
        i,j=ij;x0=-32+470*j*d;y0=74-440*i*d
        A[440*i:440*(i+1),470*j:470*(j+1)]=np.asarray(cp(im,470,440,d,d,x0,y0)).astype(float);print(y,'tile',i,j,flush=True)
    with ThreadPoolExecutor(5) as ex: list(ex.map(tile,[(i,j) for i in range(3) for j in range(5)]))
    rgb=A[...,:3];val=(A[...,3]>0)&(rgb.sum(-1)>30)
    lon=-32+(np.arange(2820)+.5)*d;val&=((lon>-25)&(lon<47))[None,:]
    m=match(rgb,ref,val);res=ref.copy();res[val]=m[val]
    Image.fromarray(np.clip(res,0,255).astype(np.uint8)).save(out,'WEBP',quality=72,method=6);print('base',y,'S2 share',round(val.mean(),2),flush=True)
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: list(ex.map(base_year,[int(a) for a in sys.argv[1:]]))
