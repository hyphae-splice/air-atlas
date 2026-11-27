import ee,json,datetime as dt,collections
k=json.load(open('/home/claude/secrets/ee.json'));ee.Initialize(ee.ServiceAccountCredentials(k['client_email'],'/home/claude/secrets/ee.json'),project=k['project_id'])
reg=ee.Geometry.Rectangle([-25,34,45,70],None,False)
c=ee.ImageCollection('NASA/LANCE/NOAA20_VIIRS/C2').sort('system:time_start',False).limit(2)
days=c.aggregate_array('system:index').getInfo();pts=collections.Counter()
for d in days:
    fc=ee.Image(c.filter(ee.Filter.eq('system:index',d)).first()).select('frp').sample(region=reg,scale=375,geometries=True,dropNulls=True,tileScale=4)
    for f in fc.getInfo()['features']:
        lo,la=f['geometry']['coordinates'];pts[(round(la/0.05-0.5)*0.05+0.025,round(lo/0.05-0.5)*0.05+0.025)]+=1
p=[]
for (la,lo),n in pts.items(): p+=[round(la,3),round(lo,3),n]
json.dump({'fetched':dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),'days':days,'src':'NASA FIRMS VIIRS NOAA-20 (LANCE) via Earth Engine','p':p},open('/home/claude/dl/fires/recent.json','w'),separators=(',',':'))
print('days',days,'cells',len(pts),'detections',sum(pts.values()))
