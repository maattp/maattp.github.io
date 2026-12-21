"""July/August Sentinel-2 colour + NIR (10 m) and AAFC crop inventory (30 m), on a wider box for the horizon."""
import sys, requests, numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from concurrent.futures import ThreadPoolExecutor
from geo import *
FAR = 40960; ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=2, AWS_NO_SIGN_REQUEST='YES')
def write(n, a, res, half):
    with rasterio.open(f'{RAW}/{n}.tif', 'w', driver='GTiff', height=a.shape[1], width=a.shape[2], count=a.shape[0], dtype=a.dtype, crs=CRS, transform=from_origin(E0 - half, N0 + half, res, res), compress='deflate', tiled=True) as d: d.write(a)
def warp(u, res, half, rs):
    with rasterio.Env(**ENV), rasterio.open(u) as s, WarpedVRT(s, crs=CRS, transform=from_origin(E0 - half, N0 + half, res, res), width=2 * half // res, height=2 * half // res, resampling=rs) as v: return v.read(1)
def s2():
    it = []
    for y in (2026, 2025, 2024, 2023):
        r = requests.post('https://earth-search.aws.element84.com/v1/search', json=dict(collections=['sentinel-2-l2a'], intersects=dict(type='Point', coordinates=[LON0, LAT0]), datetime=f'{y}-07-05T00:00:00Z/{y}-08-10T00:00:00Z', limit=60, query={'eo:cloud_cover': {'lt': 12}}), timeout=40).json()['features']; it += r
    it.sort(key=lambda f: f['properties']['eo:cloud_cover'])
    for f in it[:8]: print(f['id'], f['properties']['eo:cloud_cover'], flush=True)
    best = it[0]; tag = best['id'].split('_')[2]; same = [f for f in it if f['id'].split('_')[2] == tag]
    def band(b):
        o = None
        for f in same:
            a = warp(f['assets'][b]['href'], 10, FAR, Resampling.bilinear); o = a if o is None else np.where(o == 0, a, o)
        return o
    with ThreadPoolExecutor(4) as p: a = np.stack(list(p.map(band, ['red', 'green', 'blue', 'nir'])))
    write('s2', a, 10, FAR); print('s2', a.shape, (a[0] == 0).mean(), np.percentile(a[0], [2, 50, 98]), flush=True)
def crops():
    for y in (2025, 2024, 2023):
        u = f'https://agriculture.canada.ca/imagery-images/rest/services/annual_crop_inventory/{y}/ImageServer/exportImage'
        try:
            r = requests.get(u, params=dict(bbox=f'{BOUNDS[0]},{BOUNDS[1]},{BOUNDS[2]},{BOUNDS[3]}', bboxSR=2958, imageSR=2958, size='1024,1024', format='tiff', pixelType='U8', interpolation='RSP_NearestNeighbor', f='image'), timeout=50)
            open(f'{RAW}/crops.tif', 'wb').write(r.content)
            with rasterio.open(f'{RAW}/crops.tif') as d: a = d.read(); print('crops', y, a.shape, dict(zip(*[v.tolist() for v in np.unique(a[0], return_counts=True)])), flush=True)
            return
        except Exception as e: print('crops', y, repr(e)[:120], r.content[:160] if 'r' in dir() else '', flush=True)
if __name__ == '__main__':
    with ThreadPoolExecutor(2) as p: [f.result() for f in (p.submit(s2), p.submit(crops))]
