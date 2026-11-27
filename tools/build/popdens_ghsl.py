"""Population density from JRC GHSL GHS-POP 2020 (100 m counts): mean count per 100 m cell / 0.01 km2 -> people per km2 on the
0.01 deg grid; 0.1 deg = area-weighted block mean. Replaces GPW (which has artefacts over parts of Romania)."""
import ee,json,numpy as np
from concurrent.futures import ThreadPoolExecutor
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
im0=ee.Image('JRC/GHSL/P2023A/GHS_POP/2020');im=im0.updateMask(im0.gte(0)).unmask(0);proj=im.projection()
dens=im.reduceResolution(ee.Reducer.mean(),False,1024).reproject(crs='EPSG:4326',crsTransform=[0.01,0,-25,0,-0.01,70]).divide(0.01).rename('p').toFloat()
A=np.zeros((3600,7000),np.float32)
def tile(rc):
    r,c=rc;g={'dimensions':{'width':500,'height':450},'affineTransform':{'scaleX':0.01,'shearX':0,'translateX':-25+c*0.01,'shearY':0,'scaleY':-0.01,'translateY':70-r*0.01},'crsCode':'EPSG:4326'}
    A[r:r+450,c:c+500]=ee.data.computePixels({'expression':dens,'fileFormat':'NUMPY_NDARRAY','grid':g})['p']
with ThreadPoolExecutor(8) as ex: list(ex.map(tile,[(r,c) for r in range(0,3600,450) for c in range(0,7000,500)]))
A=A[::-1]  # rows south->north
w=np.cos(np.radians(34.005+0.01*np.arange(3600)))[:,None]
p01=(A*w).reshape(360,10,700,10).sum((1,3))/w.reshape(360,10).sum(1)[:,None]/10
np.savez_compressed('/home/claude/dl/popdens.npz',p01=p01.astype(np.float32),p001=A.astype(np.float32))
print('done',np.percentile(p01,[50,99]).round(1),A.max().round(0))
