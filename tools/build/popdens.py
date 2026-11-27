import ee,json,numpy as np
from concurrent.futures import ThreadPoolExecutor
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
im=ee.ImageCollection('CIESIN/GPWv411/GPW_Population_Density').filter(ee.Filter.eq('system:index','gpw_v4_population_density_rev11_2020_30_sec')).first().unmask(0)
def get(d,w,h,x0,y0):
    g={'dimensions':{'width':w,'height':h},'affineTransform':{'scaleX':d,'shearX':0,'translateX':x0,'shearY':0,'scaleY':-d,'translateY':y0},'crsCode':'EPSG:4326'}
    e=im.reduceResolution(ee.Reducer.mean(),False,1024).reproject(crs='EPSG:4326',crsTransform=[d,0,x0,0,-d,y0]) if d>0.02 else im.reproject(crs='EPSG:4326',crsTransform=[d,0,x0,0,-d,y0])
    return ee.data.computePixels({'expression':e.rename('p').toFloat(),'fileFormat':'NUMPY_NDARRAY','grid':g})['p']
p01=get(0.1,700,360,-25,70)[::-1]  # rows south->north, matching the 0.1 deg fields
A=np.zeros((3600,7000),np.float32)
def tile(rc):
    r,c=rc;A[r:r+900,c:c+1000]=get(0.01,1000,900,-25+c*0.01,70-r*0.01)
with ThreadPoolExecutor(8) as ex: list(ex.map(tile,[(r,c) for r in range(0,3600,900) for c in range(0,7000,1000)]))
np.savez_compressed('/home/claude/dl/popdens.npz',p01=p01.astype(np.float32),p001=A[::-1].astype(np.float32))
print('pop 0.1',p01.shape,np.percentile(p01,[50,90,99]),'1km',np.percentile(A,[50,90,99.9]))
