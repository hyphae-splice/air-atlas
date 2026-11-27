import ee,json,numpy as np,os
from concurrent.futures import ThreadPoolExecutor
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
D=0.1;NX,NY=700,360;os.makedirs('/home/claude/dl/fires/t',exist_ok=True)
def tile(a):
    y,r0,c0=a;out=f'/home/claude/dl/fires/t/{y}_{r0}_{c0}.npy'
    if os.path.exists(out) or os.path.exists(f'/home/claude/dl/fires/fire_{y}.npy'):return
    c=ee.ImageCollection('FIRMS').filterDate(f'{y}-01-01',f'{y+1}-01-01').select('T21');proj=c.first().projection()
    im=c.count().unmask(0).reproject(proj).reduceResolution(ee.Reducer.mean(),False,1024).reproject(crs='EPSG:4326',crsTransform=[D,0,-25,0,-D,70]).multiply(144).round().toInt16().rename('n')  # mean x 144 native 1/120-deg pixels per 0.1-deg cell
    for t in range(3):
        try:
            g={'dimensions':{'width':350,'height':180},'affineTransform':{'scaleX':D,'shearX':0,'translateX':-25+c0*D,'shearY':0,'scaleY':-D,'translateY':70-r0*D},'crsCode':'EPSG:4326'}
            np.save(out,ee.data.computePixels({'expression':im,'fileFormat':'NUMPY_NDARRAY','grid':g})['n']);return
        except Exception as e: print('retry',a,str(e)[:80],flush=True)
jobs=[(y,r,c) for y in range(2001,2025) for r in range(0,NY,180) for c in range(0,NX,350)]
with ThreadPoolExecutor(10) as ex: list(ex.map(tile,jobs))
for y in range(2001,2025):
    if os.path.exists(f'/home/claude/dl/fires/fire_{y}.npy'):continue
    A=np.zeros((NY,NX),np.float32)
    for r in range(0,NY,180):
        for c in range(0,NX,350):A[r:r+180,c:c+350]=np.load(f'/home/claude/dl/fires/t/{y}_{r}_{c}.npy')
    np.save(f'/home/claude/dl/fires/fire_{y}.npy',A)
print('done',flush=True)
