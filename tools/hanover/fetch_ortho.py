"""Aerial photo mosaics, resumable. usage: fetch_ortho.py name res half_m [cx cz]
Few, small requests on purpose: the provincial server stalls under parallel load."""
import sys, io, os, time, requests, numpy as np, rasterio
from PIL import Image
from rasterio.transform import from_origin
from concurrent.futures import ThreadPoolExecutor
from geo import *
U = 'https://ws.geoservices.lrc.gov.on.ca/arcgis5/rest/services/AerialImagery/GEO_Imagery_Data_Service_2023to2027/ImageServer/exportImage'
name, res, half = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
cx, cz = (float(a) for a in sys.argv[4:6]) if len(sys.argv) > 5 else (0, 0)
T = 1024; n = int(round(2 * half / res)); k = -(-n // T); L = E0 + cx - half; TOP = N0 - cz + half
D = f'{RAW}/{name}_tiles'; os.makedirs(D, exist_ok=True); S = requests.Session(); t0 = time.time()
def get(j):
    r, c = j; f = f'{D}/{r}_{c}.jpg'
    if os.path.exists(f): return True
    x, y = L + c * T * res, TOP - r * T * res; err = None
    p = dict(bbox=f'{x},{y - T * res},{x + T * res},{y}', bboxSR=2958, imageSR=2958, size=f'{T},{T}', format='jpg', compressionQuality=88, bandIds='0,1,2', f='image')
    for a in range(5):
        try:
            q = S.get(U, params=p, timeout=90); Image.open(io.BytesIO(q.content)).load()
            open(f + '.part', 'wb').write(q.content); os.rename(f + '.part', f); return True
        except Exception as e: err = e; time.sleep(3 + 5 * a)
    print('FAILED', j, repr(err)[:120], flush=True); return False
jobs = sorted(((r, c) for r in range(k) for c in range(k)), key=lambda j: (j[0] - k / 2) ** 2 + (j[1] - k / 2) ** 2)
with ThreadPoolExecutor(2) as p:
    ok = 0
    for i, v in enumerate(p.map(get, jobs)):
        ok += v
        if i % 20 == 0: print(name, i, '/', len(jobs), f'{time.time() - t0:.0f}s', flush=True)
if ok < len(jobs): print('INCOMPLETE', ok, len(jobs)); sys.exit(1)
with rasterio.open(f'{RAW}/{name}.tif', 'w', driver='GTiff', height=n, width=n, count=3, dtype='uint8', crs=CRS, transform=from_origin(L, TOP, res, res),
                   compress='jpeg', jpeg_quality=88, photometric='ycbcr', tiled=True, blockxsize=512, blockysize=512) as d:
    for r, c in jobs:
        im = np.asarray(Image.open(f'{D}/{r}_{c}.jpg').convert('RGB')); h, w = min(T, n - r * T), min(T, n - c * T)
        d.write(im[:h, :w].transpose(2, 0, 1), window=((r * T, r * T + h), (c * T, c * T + w)))
import shutil; shutil.rmtree(D); print('done', flush=True)
