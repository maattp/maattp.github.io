"""The strip east of the map (x HALF..EAST, z -HALF..HALF + 3072), with Durham: lidar, aerial photo, building outlines, roads, addresses, crops, OpenStreetMap.  python fetch_east.py dem|ortho|town|over|crops|osm|s2
Few, small requests to the provincial server: it stalls under parallel load. Done pieces stay on disk, so a run can be repeated."""
import sys, io, os, time, json, re, requests, numpy as np, rasterio
from PIL import Image
from rasterio.transform import from_origin
from rasterio.windows import Window
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
from geo import *
WIDE = 8192; LONG = 2 * HALF + 3072; D = f'{RAW}/east'; os.makedirs(D, exist_ok=True); what = sys.argv[1]
V = (15200, -5000, 18900, -900)      # the town
opts = lambda x, z, res, w, h, n, t, **k: dict(driver='GTiff', height=h, width=w, count=n, dtype=t, crs=CRS, transform=from_origin(E0 + x, N0 - z, res, res), tiled=True, blockxsize=512, blockysize=512, **k)
if what == 'dem':
    from fetch_dem import U, ENV
    T = 1024
    def tile(kind, r, c):
        for a in range(5):
            try:
                with rasterio.Env(**ENV), rasterio.open(U % kind) as s, WarpedVRT(s, crs=CRS, transform=from_origin(E0 + HALF, N0 + HALF, 1, 1), width=WIDE, height=LONG, resampling=Resampling.bilinear, nodata=-32767) as v: return c, v.read(1, window=((r, r + T), (c, c + T))).astype('f4')
            except Exception as e: err = e; time.sleep(4 + 6 * a)
        raise err
    t0 = time.time(); lo, hi, void = 9e9, -9e9, 0
    with rasterio.open(f'{D}/ndsm.tif.part', 'w', **opts(HALF, -HALF, 1, WIDE, LONG, 1, 'uint16', compress='deflate', predictor=2)) as A, rasterio.open(f'{D}/dtm.tif.part', 'w', **opts(HALF, -HALF, 2, WIDE // 2, LONG // 2, 1, 'uint16', compress='deflate', predictor=2)) as B, ThreadPoolExecutor(10) as p:
        for r in range(0, LONG, T):
            G = {}
            for kind in ('dtm', 'dsm'):
                o = np.empty((T, WIDE), 'f4')
                for c, a in p.map(lambda c: tile(kind, r, c), range(0, WIDE, T)): o[:, c:c + T] = a
                G[kind] = o
            dtm, dsm = G['dtm'], G['dsm']; bad = dtm < -1000; h = np.clip((dsm - dtm) * 100, 0, 65535); h[bad | (dsm < -1000)] = 0; A.write(h.astype('u2'), 1, window=Window(0, r, WIDE, T))
            d, b = (q.reshape(T // 2, 2, WIDE // 2, 2) for q in (dtm, bad)); w = (~b).sum((1, 3)); z = np.where(w > 0, np.round(np.where(b, 0, d).sum((1, 3)) / np.maximum(w, 1) * 100), 65535).astype('u2'); B.write(z, 1, window=Window(0, r // 2, WIDE // 2, T // 2))
            k = z[z < 65535]; lo, hi, void = min(lo, k.min() / 100), max(hi, k.max() / 100), void + bad.mean(); print(r // T, f'{time.time() - t0:.0f}s', flush=True)
    for n in ('ndsm', 'dtm'): os.rename(f'{D}/{n}.tif.part', f'{D}/{n}.tif')
    print('heights', lo, hi, 'void', void * T / LONG)
elif what in ('ortho', 'town'):
    U = 'https://ws.geoservices.lrc.gov.on.ca/arcgis5/rest/services/AerialImagery/GEO_Imagery_Data_Service_2023to2027/ImageServer/exportImage'
    x0, z0, W, H, res = (HALF, -HALF, WIDE, LONG, 1) if what == 'ortho' else (V[0], V[1], 3686.4, 4096, .2); T = 1024; S = requests.Session(); nx, nz = round(W / res), round(H / res); C = f'{D}/{what}_tiles'; os.makedirs(C, exist_ok=True); t0 = time.time()
    def get(j):
        r, c = j; f = f'{C}/{r}_{c}.jpg'
        if os.path.exists(f): return 1
        x, y = E0 + x0 + c * T * res, N0 - z0 - r * T * res
        for a in range(5):
            try:
                q = S.get(U, params=dict(bbox=f'{x},{y - T * res},{x + T * res},{y}', bboxSR=2958, imageSR=2958, size=f'{T},{T}', format='jpg', compressionQuality=88, bandIds='0,1,2', f='image'), timeout=90); Image.open(io.BytesIO(q.content)).load(); open(f + '.part', 'wb').write(q.content); os.rename(f + '.part', f); return 1
            except Exception as e: err = e; time.sleep(3 + 5 * a)
        print('FAILED', j, repr(err)[:120], flush=True); return 0
    J = [(r, c) for r in range(-(-nz // T)) for c in range(-(-nx // T))]
    with ThreadPoolExecutor(2) as p: ok = sum(p.map(get, J))
    if ok < len(J): sys.exit(f'INCOMPLETE {ok} of {len(J)}')
    with rasterio.open(f'{D}/{what}.tif', 'w', **opts(x0, z0, res, nx, nz, 3, 'uint8', compress='jpeg', jpeg_quality=88, photometric='ycbcr')) as o:
        for r in range(-(-nz // T)):
            h = min(T, nz - r * T); a = np.zeros((3, h, nx), 'u1')
            for c in range(-(-nx // T)): m = np.asarray(Image.open(f'{C}/{r}_{c}.jpg').convert('RGB')).transpose(2, 0, 1)[:, :h, :nx - c * T]; a[:, :, c * T:c * T + m.shape[2]] = m
            o.write(a, window=Window(0, r * T, nx, h))
    print(what, len(J), 'tiles', f'{time.time() - t0:.0f}s')
elif what == 'osm':
    p = np.array([w2ll(x, z) for x in (11000, HALF + WIDE + 400) for z in (-11700, 14700)]); b = f'{p[:, 1].min():.5f},{p[:, 0].min():.5f},{p[:, 1].max():.5f},{p[:, 0].max():.5f}'
    node, way, area = 'highway natural power man_made railway barrier amenity'.split(), 'highway waterway natural landuse leisure building amenity railway power barrier man_made'.split(), 'natural landuse leisure building'.split()
    ql = '[out:json][timeout:120];(' + ''.join(f'{t}["{k}"]({b});' for t, l in (('node', node), ('way', way), ('relation', area)) for k in l) + ');out body;>;out skel qt;'
    for t in range(6):
        r = requests.post('https://overpass-api.de/api/interpreter', data=dict(data=ql), headers={'User-Agent': 'map-import/1.0'}, timeout=180); print(r.status_code, len(r.content) // 1024, 'KB', flush=True)
        if r.ok and 'json' in r.headers.get('content-type', '') and not r.json().get('remark'): print(len(r.json()['elements'])); open(f'{D}/osm.json', 'w').write(r.text); break
        time.sleep(30 * (t + 1))
elif what == 's2':      # summer colour and near infrared as in fetch_summer.py: raw/s2.tif ends with its tile, a little past the old edge. The same day if the neighbouring tile has it, or else the day that looks most like it where they overlap
    FX, FZ, W, H = 9000, -11300, 1050, 2570; ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=2, AWS_NO_SIGN_REQUEST='YES'); it = {}; old = rasterio.open(f'{RAW}/s2.tif').read(window=((4096 + FZ // 10, 4096 + FZ // 10 + H), (4096 + FX // 10, 4096 + FX // 10 + 260))).astype('f4')
    for z in (-9000, 12000):      # the strip may itself lie in two tiles
        for y in (2026, 2025, 2024, 2023):
            r = requests.post('https://earth-search.aws.element84.com/v1/search', headers={'User-Agent': 'map-import/1.0'}, json=dict(collections=['sentinel-2-l2a'], intersects=dict(type='Point', coordinates=[float(v) for v in w2ll(15400, z)]), datetime=f'{y}-07-05T00:00:00Z/{y}-08-10T00:00:00Z', limit=60, query={'eo:cloud_cover': {'lt': 12}}), timeout=40).json()['features']
            for f in r: it.setdefault(f['id'].split('_')[2], {})[f['id']] = f
    def band(F, b):
        o = np.zeros((H, W), 'u2')
        for f in F.values():
            with rasterio.Env(**ENV), rasterio.open(f['assets'][b]['href']) as s, WarpedVRT(s, crs=CRS, transform=from_origin(E0 + FX, N0 - FZ, 10, 10), width=W, height=H, resampling=Resampling.bilinear) as v: a = v.read(1); o = np.where(o == 0, a, o)
        return o
    best = None
    for tag, F in sorted(it.items(), key=lambda q: np.mean([f['properties']['eo:cloud_cover'] for f in q[1].values()]))[:12]:
        a = band(F, 'red'); m = (a[:, :260] > 0) & (old[0] > 0); full = (a > 0).mean()
        if full < .999 or m.sum() < 5000: print(tag, 'covers', round(float(full), 3)); continue
        k = np.corrcoef(a[:, :260][m], old[0][m])[0, 1]; print(tag, len(F), 'tiles, like the old picture', round(float(k), 3), 'ratio', round(float(a[:, :260][m].mean() / old[0][m].mean()), 3), flush=True); best = max(best or (-1,), (k, tag))
    F = it[best[1]]
    with ThreadPoolExecutor(3) as p: a = np.stack(list(p.map(lambda b: band(F, b), ['red', 'green', 'blue', 'nir'])))
    with rasterio.open(f'{D}/s2.tif', 'w', driver='GTiff', height=H, width=W, count=4, dtype='uint16', crs=CRS, transform=from_origin(E0 + FX, N0 - FZ, 10, 10), compress='deflate', tiled=True) as d: d.write(a)
    print('s2', best, a.shape, [round(float(np.corrcoef(a[i, :, :260][old[i] > 0], old[i][old[i] > 0])[0, 1]), 3) for i in range(4)])
elif what == 'crops':      # the pixels (22 m) of raw/crops.tif, from 1100 m west of the old edge
    for y in (2025, 2024, 2023):
        q = requests.get(f'https://agriculture.canada.ca/imagery-images/rest/services/annual_crop_inventory/{y}/ImageServer/exportImage', params=dict(bbox=f'{E0 + HALF - 1100},{N0 + HALF - 1188 * 22},{E0 + HALF - 1100 + 424 * 22},{N0 + HALF}', bboxSR=2958, imageSR=2958, size='424,1188', format='tiff', pixelType='U8', interpolation='RSP_NearestNeighbor', f='image'), timeout=60)
        try: a = rasterio.open(io.BytesIO(q.content)).read(1)
        except Exception as e: print(y, repr(e)[:100]); continue
        o = rasterio.open(f'{RAW}/crops.tif').read(1)[:, -50:]; s = (a[:1024, :50] == o).mean(); print(y, a.shape, 'same as the old picture where they overlap:', s.round(3), len(q.content) // 1024, 'KB', flush=True)
        if s > .9:
            with rasterio.open(f'{D}/crops.tif', 'w', driver='GTiff', height=a.shape[0], width=a.shape[1], count=1, dtype='uint8', crs=CRS, transform=from_origin(E0 + HALF - 1100, N0 + HALF, 22, 22), compress='deflate') as d: d.write(a, 1)
            break
elif what == 'over':
    import duckdb
    rel = sorted(re.findall(r'<Prefix>release/([^/]+)/</Prefix>', requests.get('https://overturemaps-us-west-2.s3.amazonaws.com/?prefix=release/&delimiter=/', timeout=30).text))[-1]; print(rel, flush=True); c = duckdb.connect(); c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2';")
    def q(theme, typ, cols, x0, z0, x1, z1):
        P = [w2ll(x, z) for x in (x0, x1) for z in (z0, z1)]; a = [min(p[i] for p in P) for i in (0, 1)]; b = [max(p[i] for p in P) for i in (0, 1)]
        r = c.execute(f"select {cols} from read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme={theme}/type={typ}/*', hive_partitioning=1) where bbox.xmin between {a[0]} and {b[0]} and bbox.ymin between {a[1]} and {b[1]}").fetchall(); print(typ, len(r), flush=True); return r
    B = (V[0], V[1], V[2], V[3])
    json.dump([dict(id=r[0], g=json.loads(r[1]), h=r[2], f=r[3], c=r[4], s=r[5]) for r in q('buildings', 'building', 'id, ST_AsGeoJSON(geometry), height, num_floors, class, sources[1].dataset', HALF - 300, -HALF - 300, HALF + WIDE + 300, HALF + 3372)], open(f'{D}/overture.json', 'w'))
    json.dump([dict(n=r[0], c=r[1], g=json.loads(r[2])) for r in q('transportation', 'segment', 'names.primary, class, ST_AsGeoJSON(geometry)', *B)], open(f'{D}/segments.json', 'w'))
    json.dump([dict(n=r[0], c=r[1], g=json.loads(r[2])) for r in q('places', 'place', 'names.primary, basic_category, ST_AsGeoJSON(geometry)', *B)], open(f'{D}/places.json', 'w'))
