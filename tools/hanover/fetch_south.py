"""The strip south of the square map (SOUTH metres): lidar, aerial photo, building outlines, roads, addresses, crops, OpenStreetMap.  python fetch_south.py dem|ortho|town|over|crops|osm
Few, small requests to the provincial server: it stalls under parallel load."""
import sys, io, os, time, json, re, requests, numpy as np, rasterio
from PIL import Image
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
from geo import *
SOUTH = 3072; D = f'{RAW}/south'; os.makedirs(D, exist_ok=True); what = sys.argv[1]
def save(name, a, x, z, res, **k):
    with rasterio.open(f'{D}/{name}.tif', 'w', driver='GTiff', height=a.shape[-2], width=a.shape[-1], count=1 if a.ndim == 2 else a.shape[0], dtype=a.dtype, crs=CRS, transform=from_origin(E0 + x, N0 - z, res, res), tiled=True, **k) as d:
        d.write(a, 1) if a.ndim == 2 else d.write(a)
if what == 'dem':
    from fetch_dem import U, ENV
    T = 1024
    def tile(kind, r, c):
        with rasterio.Env(**ENV), rasterio.open(U % kind) as s, WarpedVRT(s, crs=CRS, transform=from_origin(E0 - HALF, N0 - HALF, 1, 1), width=SIZE, height=SOUTH, resampling=Resampling.bilinear, nodata=-32767) as v: return r, c, v.read(1, window=((r, r + T), (c, c + T))).astype('f4')
    def grab(kind):
        o = np.empty((SOUTH, SIZE), 'f4')
        with ThreadPoolExecutor(10) as p:
            for r, c, a in p.map(lambda j: tile(kind, *j), [(r, c) for r in range(0, SOUTH, T) for c in range(0, SIZE, T)]): o[r:r + T, c:c + T] = a
        print(kind, 'void', (o < -1000).mean(), flush=True); return o
    dtm, dsm = grab('dtm'), grab('dsm'); bad = dtm < -1000; h = np.clip((dsm - dtm) * 100, 0, 65535); h[bad | (dsm < -1000)] = 0; save('ndsm', h.astype('u2'), -HALF, HALF, 1, compress='deflate', predictor=2)
    d, b = (q.reshape(SOUTH // 2, 2, SIZE // 2, 2) for q in (dtm, bad)); w = (~b).sum((1, 3)); z = np.where(w > 0, np.round(np.where(b, 0, d).sum((1, 3)) / np.maximum(w, 1) * 100), 65535).astype('u2'); save('dtm', z, -HALF, HALF, 2, compress='deflate', predictor=2); print('heights', z[z < 65535].min() / 100, z[z < 65535].max() / 100)
elif what in ('ortho', 'town'):
    U = 'https://ws.geoservices.lrc.gov.on.ca/arcgis5/rest/services/AerialImagery/GEO_Imagery_Data_Service_2023to2027/ImageServer/exportImage'
    x0, z0, W, H, res = (-HALF, HALF, SIZE, SOUTH, 1) if what == 'ortho' else (-8192, 11264, 2304, 2048, .2); T = 1024; S = requests.Session(); nx, nz = round(W / res), round(H / res); C = f'{D}/{what}_tiles'; os.makedirs(C, exist_ok=True); t0 = time.time()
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
    a = np.zeros((3, nz, nx), 'u1')
    for r, c in J: m = np.asarray(Image.open(f'{C}/{r}_{c}.jpg').convert('RGB')).transpose(2, 0, 1)[:, :nz - r * T, :nx - c * T]; a[:, r * T:r * T + m.shape[1], c * T:c * T + m.shape[2]] = m
    save(what, a, x0, z0, res, compress='jpeg', jpeg_quality=88, photometric='ycbcr'); print(what, len(J), 'tiles', f'{time.time() - t0:.0f}s')
elif what == 'osm':        # raw/osm.json ends at z 12400: the rest of the strip, joined to it by id (osm() in south.py). One request; relations only where they are areas
    p = np.array([w2ll(x, z) for x in (-11600, 11600) for z in (12200, 14700)]); b = f'{p[:, 1].min():.5f},{p[:, 0].min():.5f},{p[:, 1].max():.5f},{p[:, 0].max():.5f}'
    node, way, area = 'highway natural power man_made railway barrier amenity'.split(), 'highway waterway natural landuse leisure building amenity railway power barrier man_made'.split(), 'natural landuse leisure building'.split()
    ql = '[out:json][timeout:120];(' + ''.join(f'{t}["{k}"]({b});' for t, l in (('node', node), ('way', way), ('relation', area)) for k in l) + ');out body;>;out skel qt;'
    for t in range(6):
        r = requests.post('https://overpass-api.de/api/interpreter', data=dict(data=ql), headers={'User-Agent': 'map-import/1.0'}, timeout=180); print(r.status_code, len(r.content) // 1024, 'KB', flush=True)
        if r.ok and 'json' in r.headers.get('content-type', '') and not r.json().get('remark'): print(len(r.json()['elements'])); open(f'{D}/osm.json', 'w').write(r.text); break
        time.sleep(30 * (t + 1))
elif what == 'crops':      # same pixels (22 m) and year as raw/crops.tif, from 1100 m north of the old edge
    for y in (2025, 2024, 2023):
        q = requests.get(f'https://agriculture.canada.ca/imagery-images/rest/services/annual_crop_inventory/{y}/ImageServer/exportImage', params=dict(bbox=f'{E0 - HALF},{N0 - HALF - 3080},{E0 + HALF},{N0 - HALF + 1100}', bboxSR=2958, imageSR=2958, size='1024,190', format='tiff', pixelType='U8', interpolation='RSP_NearestNeighbor', f='image'), timeout=60)
        try: a = rasterio.open(io.BytesIO(q.content)).read(1)
        except Exception as e: print(y, repr(e)[:100]); continue
        o = rasterio.open(f'{RAW}/crops.tif').read(1)[-50:]; print(y, a.shape, 'same as the old picture where they overlap:', (a[:50] == o).mean().round(3), len(q.content) // 1024, 'KB', flush=True)
        if (a[:50] == o).mean() > .9: save('crops', a, -HALF, HALF - 1100, 22, compress='deflate'); break
elif what == 'over':
    import duckdb
    rel = sorted(re.findall(r'<Prefix>release/([^/]+)/</Prefix>', requests.get('https://overturemaps-us-west-2.s3.amazonaws.com/?prefix=release/&delimiter=/', timeout=30).text))[-1]; print(rel, flush=True); c = duckdb.connect(); c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2';")
    def q(theme, typ, cols, x0, z0, x1, z1):
        P = [w2ll(x, z) for x in (x0, x1) for z in (z0, z1)]; a = [min(p[i] for p in P) for i in (0, 1)]; b = [max(p[i] for p in P) for i in (0, 1)]
        r = c.execute(f"select {cols} from read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme={theme}/type={typ}/*', hive_partitioning=1) where bbox.xmin between {a[0]} and {b[0]} and bbox.ymin between {a[1]} and {b[1]}").fetchall(); print(typ, len(r), flush=True); return r
    V = (-8300, 11000, -5800, 13800)      # the village
    if not os.path.exists(f'{D}/segments.json'): json.dump([dict(n=r[0], s=r[1], g=json.loads(r[2])) for r in q('addresses', 'address', 'number, street, ST_AsGeoJSON(geometry)', *V)], open(f'{D}/addr.json', 'w'))
    if not os.path.exists(f'{D}/segments.json'): json.dump([dict(n=r[0], c=r[1], g=json.loads(r[2])) for r in q('transportation', 'segment', 'names.primary, class, ST_AsGeoJSON(geometry)', *V)], open(f'{D}/segments.json', 'w'))
    json.dump([dict(n=r[0], c=r[1], g=json.loads(r[2])) for r in q('places', 'place', 'names.primary, basic_category, ST_AsGeoJSON(geometry)', *V)], open(f'{D}/places.json', 'w'))
    json.dump([dict(id=r[0], g=json.loads(r[1]), h=r[2], f=r[3], c=r[4], s=r[5]) for r in q('buildings', 'building', 'id, ST_AsGeoJSON(geometry), height, num_floors, class, sources[1].dataset', -HALF - 300, HALF - 300, HALF + 300, HALF + SOUTH + 300)], open(f'{D}/overture.json', 'w'))
