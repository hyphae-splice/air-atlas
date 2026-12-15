"""Daily forecast layer from the Copernicus Atmosphere Data Store (ADS), hourly, for one region (3 Dec 2026).

Europe: CAMS European air quality forecast, ensemble of 11 models, 0.1 deg (~10 km), hourly, 4 days.
North America and East Asia: CAMS global atmospheric composition forecast, 0.4 deg (~40 km), hourly. Gases come as mass
mixing ratios on the lowest model level and are converted to ug/m3 with the air density from surface pressure and
2 m temperature.

Covers yesterday (North America: the two days before today) and today + 3 days (from the newest run that is out; if today's run is not
published yet, the previous run, which reaches one day less far). Writes into OUT (the region's site folder):
  live.json   days, hourly start, grid, scales, land mask; per city (meta.json order) the hourly index and
              concentrations; Europe also the Sensor.Community PM2.5 sensors (as before)
  live/d_<v>.png   daily fields, one frame per day stacked south to north (index: worst hour; ozone: highest hour;
                   PM2.5, PM10 and NO2: daily mean)
  live/h_<v>_<k>.png   hourly fields for day k, 24 frames stacked (index and NO2 only)
PNG pixels: 0 = no data (sea), else 1 + round(value x scale), capped at 255. Rows run south to north.
Index: Europe, the European Air Quality Index on the EEA breakpoints the page uses for stations (PM as 24-hour running
means, gases hourly), 0-100 for Good..Very poor and above 100 for Extremely poor; North America, the US AQI (EPA, PM2.5
breakpoints of 2024; PM as 24-hour running means, ozone as 8-hour running means, NO2 hourly).
Needs ADS_KEY. Usage: python tools/forecast_cams.py <europe|north-america|east-asia> <out_dir> [work_dir]
East Asia (10 Dec 2026): as North America, area 17-55 N, 72-147 E, US AQI; PM2.5 corrected with China's monitors
(live_stations_ea.py, 11 Dec 2026; Japan, Korea and Taiwan not yet)."""
import base64, datetime as dt, glob, json, math, os, shutil, sys, time, urllib.request, zipfile
import numpy as np, warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)   # all-NaN cells (sea) in the daily means
from PIL import Image

REG, OUT = sys.argv[1], sys.argv[2]
WORK = sys.argv[3] if len(sys.argv) > 3 else '/tmp/fc_' + REG
EU = REG == 'europe'
os.makedirs(WORK, exist_ok=True); os.makedirs(os.path.join(OUT, 'live'), exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = {'eaqi': 1 if EU else 0.5, 'pm': 2, 'pm10': 1, 'no2': 1, 'o3': 1}   # index: 1/LQ, so an hourly frame's bytes are the page's colour codes
HOURLY = ('eaqi', 'no2')

def client():
    import cdsapi
    return cdsapi.Client(url='https://ads.atmosphere.copernicus.eu/api', key=os.environ['ADS_KEY'], quiet=True, progress=False)

def unzip(z, d):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    if zipfile.is_zipfile(z):
        with zipfile.ZipFile(z) as f: f.extractall(d)
    else: shutil.copy(z, os.path.join(d, 'data.nc'))
    return sorted(glob.glob(os.path.join(d, '*.nc')))

# ---------------- download ----------------
EUVARS = {'nitrogen_dioxide': 'no2', 'ozone': 'o3', 'particulate_matter_2.5um': 'pm', 'particulate_matter_10um': 'pm10', 'sulphur_dioxide': 'so2'}

def get_eu(c, run, leads, tag):
    z = os.path.join(WORK, f'{tag}.zip')
    c.retrieve('cams-europe-air-quality-forecasts', {'variable': list(EUVARS), 'model': ['ensemble'], 'level': ['0'], 'type': ['forecast'],
               'date': [f'{run}/{run}'], 'time': ['00:00'], 'leadtime_hour': [str(h) for h in leads], 'data_format': 'netcdf_zip'}, z)
    import xarray as xr
    out = {}
    for f in unzip(z, os.path.join(WORK, tag)):
        d = xr.open_dataset(f)
        for v in d.data_vars:
            name = {'no2_conc': 'no2', 'o3_conc': 'o3', 'pm2p5_conc': 'pm', 'pm10_conc': 'pm10', 'so2_conc': 'so2'}.get(v)
            if name is None: continue
            a = d[v]; x = np.asarray(a.values, np.float32).reshape(len(leads), a.shape[-2], a.shape[-1])
            lat = d.latitude.values; lon = d.longitude.values
            if lat[0] > lat[-1]: x = x[:, ::-1]; lat = lat[::-1]                       # south-up
            lon = np.where(lon > 180, lon - 360, lon); o = np.argsort(lon); x = x[:, :, o]; lon = lon[o]
            x[x < -900] = np.nan; out[name] = np.ascontiguousarray(x); out['_lat'], out['_lon'] = lat, lon
        d.close()
    os.remove(z); return out

def get_glob(c, run, rtime, leads, tag):
    import xarray as xr
    area = {'east-asia': [55, 72, 17, 147]}.get(REG, [60, -130, 15, -60]); out = {}
    for kind, req in (('sl', {'variable': ['particulate_matter_2.5um', 'particulate_matter_10um', 'surface_pressure', '2m_temperature']}),
                      ('ml', {'variable': ['nitrogen_dioxide', 'ozone', 'sulphur_dioxide'], 'model_level': ['137']})):
        z = os.path.join(WORK, f'{tag}_{kind}.zip')
        c.retrieve('cams-global-atmospheric-composition-forecasts', dict(req, date=[f'{run}/{run}'], time=[rtime], type=['forecast'],
                   leadtime_hour=[str(h) for h in leads], area=area, data_format='netcdf_zip'), z)
        for f in unzip(z, os.path.join(WORK, f'{tag}_{kind}')):
            d = xr.open_dataset(f)
            for v in d.data_vars:
                a = np.asarray(d[v].values, np.float32); a = a.reshape(len(leads), a.shape[-2], a.shape[-1])
                lat = d.latitude.values; lon = d.longitude.values
                if lat[0] > lat[-1]: a = a[:, ::-1]; lat = lat[::-1]
                lon = np.where(lon > 180, lon - 360, lon); o = np.argsort(lon); a = a[:, :, o]; lon = lon[o]
                out[v] = a; out['_lat'], out['_lon'] = lat, lon
            d.close()
        os.remove(z)
    rho = out['sp'] / (287.05 * out['t2m'])                                            # kg/m3
    return {'pm': out['pm2p5'] * 1e9, 'pm10': out['pm10'] * 1e9, 'no2': out['no2'] * rho * 1e9, 'o3': out['go3'] * rho * 1e9,
            'so2': out['so2'] * rho * 1e9, '_lat': out['_lat'], '_lon': out['_lon']}

def fetch():
    """-> dict var -> (hours, ny, nx) from yesterday 00 UTC, days list, run used"""
    c = client(); T = dt.datetime.now(dt.timezone.utc).date(); err = None
    if EU:
        for back in (0, 1, 2):
            run = T - dt.timedelta(days=back)
            try: new = get_eu(c, run.isoformat(), range(0, 96), 'new'); break
            except Exception as e: err = e; print('run', run, 'not available:', str(e)[:150], flush=True)
        else: raise RuntimeError(err)
        y = run - dt.timedelta(days=1)
        try: old = get_eu(c, y.isoformat(), range(0, 24), 'old')
        except Exception as e: print('previous run not available', str(e)[:150]); old = None
        rtxt = f'{run}T00Z'
    else:
        tries = [(T, '00:00'), (T - dt.timedelta(days=1), '12:00'), (T - dt.timedelta(days=1), '00:00')]
        for run, rt in tries:
            off = 12 if rt == '12:00' else 0                     # hours from the run's start to the next midnight
            try: new = get_glob(c, run.isoformat(), rt, range((24 - off) % 24, (24 - off) % 24 + 96), 'new'); break
            except Exception as e: err = e; print('run', run, rt, 'not available:', str(e)[:150], flush=True)
        else: raise RuntimeError(err)
        rtxt = f'{run}T{rt[:2]}Z'
        if rt == '12:00': run = run + dt.timedelta(days=1)       # its first full day
        y = run - dt.timedelta(days=1)
        # two days back (3 Dec 2026): for a visitor in the Americas in the evening, UTC's yesterday is their today,
        # so the day before is their yesterday. Both days from the run two days before yesterday, 12 UTC.
        try: old = get_glob(c, (y - dt.timedelta(days=2)).isoformat(), '12:00', range(12, 60), 'old')
        except Exception as e:
            print('previous runs not available', str(e)[:150], flush=True)
            try: old = get_glob(c, (y - dt.timedelta(days=1)).isoformat(), '00:00', range(0, 48), 'old')
            except Exception as e2: print('nor the one after', str(e2)[:150]); old = None
    V = {}
    for k in ('pm', 'pm10', 'no2', 'o3', 'so2'):
        a = new[k]
        if old is not None: a = np.concatenate([old[k], a])
        V[k] = a
    d0 = run - dt.timedelta(days=old['pm'].shape[0] // 24) if old is not None else run
    days = [(d0 + dt.timedelta(days=i)).isoformat() for i in range(V['pm'].shape[0] // 24)]
    return V, new['_lat'], new['_lon'], days, rtxt

# ---------------- index ----------------
def running(a, n):
    """running mean over the last n hours (fewer at the start)"""
    c = np.nancumsum(np.concatenate([np.zeros((1,) + a.shape[1:], np.float32), a]), 0)
    k = np.arange(1, len(a) + 1); lo = np.maximum(0, k - n)
    return (c[k] - c[lo]) / (k - lo)[:, None, None]

def piece(v, B, I):
    out = np.full(v.shape, np.nan, np.float32)
    for i in range(1, len(B)):
        m = (v >= B[i - 1]) & (v <= B[i]) & np.isnan(out)
        out[m] = I[i - 1] + (v[m] - B[i - 1]) / (B[i] - B[i - 1]) * (I[i] - I[i - 1])
    out[v > B[-1]] = I[-1]; return out

def index(V):
    if EU:
        I = [0, 20, 40, 60, 80, 100, 500]
        subs = [piece(running(V['pm'], 24), [0, 10, 20, 25, 50, 75, 800], I), piece(running(V['pm10'], 24), [0, 20, 40, 50, 100, 150, 1200], I),
                piece(V['no2'], [0, 40, 90, 120, 230, 340, 1000], I), piece(V['o3'], [0, 50, 100, 130, 240, 380, 800], I),
                piece(V['so2'], [0, 100, 200, 350, 500, 750, 1250], I)]
    else:
        I = [0, 50, 100, 150, 200, 300, 500]
        o3ppb = running(V['o3'] / 1.96, 8); no2ppb = V['no2'] / 1.88
        subs = [piece(running(V['pm'], 24), [0, 9.0, 35.4, 55.4, 125.4, 225.4, 325.4], I), piece(running(V['pm10'], 24), [0, 54, 154, 254, 354, 424, 604], I),
                piece(o3ppb, [0, 54, 70, 85, 105, 200, 604], I), piece(no2ppb, [0, 53, 100, 360, 649, 1249, 2049], I)]
    with np.errstate(all='ignore'): return np.nanmax(np.stack(subs), 0)

# ---------------- land mask ----------------
MASKF = os.path.join(HERE, 'regions', f'forecast_mask_{REG}.json')

def make_mask(lat, lon):
    """land cells: any land among 3 x 3 sample points (Natural Earth 1:50m countries), so the coast is filled.
    Made once (python tools/forecast_cams.py <region> --mask) and kept in tools/regions/."""
    if os.path.exists(MASKF):
        j = json.load(open(MASKF))
        if j['ny'] == len(lat) and j['nx'] == len(lon):
            return np.unpackbits(np.frombuffer(base64.b64decode(j['bits']), np.uint8))[:j['ny'] * j['nx']].reshape(j['ny'], j['nx']).astype(bool)
        print('mask file is for another grid; no land mask', flush=True)
        return np.ones((len(lat), len(lon)), bool)
    import shapely
    from shapely.geometry import shape
    G = json.load(open('/home/claude/dl/ne_50m_admin0.geojson')); U = shapely.union_all([shape(f['geometry']) for f in G['features']]); shapely.prepare(U)
    d = float(lat[1] - lat[0]); M = np.zeros((len(lat), len(lon)), bool)
    for a in (-d / 3, 0, d / 3):
        for b in (-d / 3, 0, d / 3):
            X, Y = np.meshgrid(lon + b, lat + a); M |= shapely.contains_xy(U, X, Y)
    json.dump({'ny': len(lat), 'nx': len(lon), 'bits': base64.b64encode(np.packbits(M.ravel()).tobytes()).decode()}, open(MASKF, 'w'))
    return M

# ---------------- write ----------------
def png(frames, v, path):
    s = SCALE[v]; a = np.where(np.isfinite(frames), np.clip(np.round(frames * s), 0, 254) + 1, 0).astype(np.uint8)
    Image.fromarray(a.reshape(-1, a.shape[-1])).save(path, optimize=True)

def bilinear(f, lat, lon, la, lo):
    gy = (la - lat[0]) / (lat[1] - lat[0]); gx = (lo - lon[0]) / (lon[1] - lon[0]); r = int(math.floor(gy)); c = int(math.floor(gx))
    s = np.zeros(f.shape[0]); w = np.zeros(f.shape[0])
    for dr in (0, 1):
        for dc in (0, 1):
            rr, cc = r + dr, c + dc
            if 0 <= rr < f.shape[1] and 0 <= cc < f.shape[2]:
                x = f[:, rr, cc]; wt = (gy - r if dr else 1 - (gy - r)) * (gx - c if dc else 1 - (gx - c)); ok = np.isfinite(x)
                s[ok] += x[ok] * wt; w[ok] += wt
    with np.errstate(all='ignore'): return np.where(w > 0.05, s / w, np.nan)

def sensors():
    out = []
    try:
        req = urllib.request.Request('https://data.sensor.community/static/v2/data.24h.json', headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc)'})
        for s in json.loads(urllib.request.urlopen(req, timeout=300).read()):
            loc = s.get('location', {})
            try: la, lo = float(loc['latitude']), float(loc['longitude'])
            except Exception: continue
            if loc.get('indoor') == 1 or not (34 < la < 70 and -25 < lo < 45): continue
            vals = {x['value_type']: x['value'] for x in s.get('sensordatavalues', [])}
            try: p2 = float(vals['P2'])
            except Exception: continue
            if 0 <= p2 < 300: out.append([round(la, 3), round(lo, 3), round(p2, 1)])
    except Exception as e: print('sensors failed', e)
    return out

def pm_correct(V, lat, lon, days, key='pm', col=3, label='PM2.5'):
    """North America (3 Dec 2026): scale the PM2.5 forecast by how it compared with the AirNow monitors over their last
    24 hours (stations_now.json, written first by live_stations_na.py). Per monitor r = ln((obs + 1) / (forecast + 1)),
    capped at +/-1.5; smoothed into a field with a Gaussian of 75 km, shrunk towards no change where monitors are few
    (C = sum w r / (sum w + 2)); every hour's PM2.5 becomes (pm + 1) e^C - 1. Tested on 27 Nov - 3 Dec 2026
    (tools/build/pm_corr_check_na.py): RMSE at the monitors 5.3 -> 4.1 ug/m3 one day ahead, 5.4 -> 4.8 two days,
    4.9 -> 4.2 three days; bias +1.3 -> +0.1.
    East Asia (15 Dec 2026) also corrects PM10 the same way (key='pm10', col=4): CAMS's desert dust there runs far above
    China's monitors (Beijing: PM10 forecast 178 against PM2.5 47, monitors' PM10 much nearer their PM2.5)."""
    f = os.path.join(OUT, 'stations_now.json')
    if not os.path.exists(f): print(f'no monitor file: {label} not corrected'); return None
    S = json.load(open(f))['stations']; t0 = dt.datetime.fromisoformat(days[0] + 'T00:00:00+00:00'); H = V[key].shape[0]
    la, lo, r = [], [], []
    for st in S:
        if st[col] is None or st[2] == 'traffic': continue   # roadside sites read above the area around them (Hong Kong, Taiwan)
        te = dt.datetime.strptime(st[7], '%Y-%m-%dT%H:%MZ').replace(tzinfo=dt.timezone.utc); h1 = int((te - t0).total_seconds() // 3600) + 1; h0 = h1 - 24
        if h0 < 0 or h1 > H: continue
        fv = bilinear(V[key][h0:h1], lat, lon, st[0], st[1])
        if not np.isfinite(fv).all(): continue
        la.append(st[0]); lo.append(st[1]); r.append(float(np.clip(np.log((st[col] + 1) / (fv.mean() + 1)), -1.5, 1.5)))
    if len(r) < 50: print(f'too few monitors in the window: {label} not corrected', len(r)); return None
    Y, X = np.meshgrid(lat, lon, indexing='ij'); num = np.zeros(Y.shape); den = np.zeros(Y.shape)
    for a, b, v in zip(la, lo, r):
        w = np.exp(-(((Y - a) * 111) ** 2 + ((X - b) * 111 * math.cos(math.radians(a))) ** 2) / (2 * 75.0 ** 2)); num += w * v; den += w
    C = (num / (den + 2)).astype(np.float32)
    V[key] = np.maximum((V[key] + 1) * np.exp(C)[None] - 1, 0)
    print(f'{label} corrected with {len(r)} monitors; median monitor ratio {math.exp(np.median(r)):.2f}', flush=True)
    return {'monitors': len(r), 'median_ratio': round(math.exp(float(np.median(r))), 2)}

def main():
    t0 = time.time(); V, lat, lon, days, run = fetch(); print('downloaded', run, days, f'{time.time() - t0:.0f}s', flush=True)
    corr = None if EU else pm_correct(V, lat, lon, days)
    corr10 = pm_correct(V, lat, lon, days, 'pm10', 4, 'PM10') if REG == 'east-asia' else None
    M = make_mask(lat, lon); V['eaqi'] = index(V)
    for k in V: V[k][:, ~M] = np.nan
    nd = len(days); H = nd * 24
    for k in V: V[k] = V[k][:H]
    daily = {}
    for k in ('eaqi', 'pm', 'pm10', 'no2', 'o3'):
        a = V[k].reshape(nd, 24, *V[k].shape[1:])
        with np.errstate(all='ignore'): daily[k] = np.nanmax(a, 1) if k in ('eaqi', 'o3') else np.nanmean(a, 1)
        png(daily[k], k, os.path.join(OUT, 'live', f'd_{k}.png'))
    for k in HOURLY:
        for di in range(nd): png(V[k][di * 24:(di + 1) * 24], k, os.path.join(OUT, 'live', f'h_{k}_{di}.png'))
    for f in glob.glob(os.path.join(OUT, 'live', 'h_*_*.png')):                     # drop days no longer covered
        if int(f.rsplit('_', 1)[1][:-4]) >= nd: os.remove(f)
    meta = os.path.join(HERE, '..', 'site', REG, 'meta.json')
    if EU and os.path.exists('/home/claude/site5/meta.json'): meta = '/home/claude/site5/meta.json'
    cities = json.load(open(meta))['cities']
    C = {k: [] for k in ('eaqi', 'pm', 'pm10', 'no2', 'o3')}
    for ci in cities:
        for k in C:
            x = bilinear(V[k], lat, lon, ci['lat'], ci['lon']); C[k].append([None if not np.isfinite(v) else int(round(float(v))) for v in x])   # whole numbers, as shown
    mb = np.packbits(M.ravel()).tobytes()
    J = {'v': 2, 'fetched': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), 'run': run, 'days': days, 'hours': H, 'index': 'eu' if EU else 'us',
         'source': 'CAMS European air quality forecast (ensemble)' if EU else 'CAMS global atmospheric composition forecast',
         'grid': {'lat0': round(float(lat[0]), 4), 'lon0': round(float(lon[0]), 4), 'd': round(float(lat[1] - lat[0]), 4), 'dx': round(float(lon[1] - lon[0]), 4), 'ny': int(len(lat)), 'nx': int(len(lon))},
         'scale': SCALE, 'hourly': list(HOURLY), 'mask': base64.b64encode(mb).decode(), 'pm_corr': corr, 'pm10_corr': corr10, 'cities': C, 'sensors': sensors() if EU else []}
    json.dump(J, open(os.path.join(OUT, 'live.json'), 'w'), separators=(',', ':'))
    print('done', run, days[0], 'to', days[-1], int(M.sum()), 'land cells', len(J['sensors']), 'sensors', f'{time.time() - t0:.0f}s')

if __name__ == '__main__': main()
