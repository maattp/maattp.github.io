"""Lidar DTM (2 m) and height-above-ground (1 m) from NRCan's HRDEM, clipped to the map."""
import sys, numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from concurrent.futures import ThreadPoolExecutor
from geo import *
U = '/vsicurl/https://canelevation-dem.s3.ca-central-1.amazonaws.com/hrdem-lidar/ON-Lake_Huron_2022-1m-%s.tif'
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIRANGE='YES', GDAL_HTTP_MAX_RETRY=5, GDAL_HTTP_RETRY_DELAY=2, GDAL_CACHEMAX=256)
N = SIZE; T = 1024
def tile(kind, r, c):
    with rasterio.Env(**ENV), rasterio.open(U % kind) as s:
        with WarpedVRT(s, crs=CRS, transform=from_origin(BOUNDS[0], BOUNDS[3], 1, 1), width=N, height=N, resampling=Resampling.bilinear, nodata=-32767) as v:
            return r, c, v.read(1, window=((r, r + T), (c, c + T))).astype('f4')
def grab(kind):
    out = np.empty((N, N), 'f4'); jobs = [(r, c) for r in range(0, N, T) for c in range(0, N, T)]
    with ThreadPoolExecutor(12) as p:
        for i, (r, c, a) in enumerate(p.map(lambda j: tile(kind, *j), jobs)):
            out[r:r + T, c:c + T] = a
            if i % 40 == 0: print(kind, i, '/', len(jobs), flush=True)
    return out
def save(name, a, res, **k):
    with rasterio.open(f'{RAW}/{name}.tif', 'w', driver='GTiff', height=a.shape[0], width=a.shape[1], count=1, dtype=a.dtype, crs=CRS,
                       transform=from_origin(BOUNDS[0], BOUNDS[3], res, res), compress='deflate', predictor=2, tiled=True, **k) as d: d.write(a, 1)
if __name__ == '__main__':
    with rasterio.Env(**ENV), rasterio.open(U % 'dtm') as s: print(s.crs, s.res, s.bounds, s.nodata, s.overviews(1), flush=True)
    dtm = grab('dtm'); bad = dtm < -1000; print('dtm void', bad.mean(), flush=True)
    dsm = grab('dsm'); badS = dsm < -1000; print('dsm void', badS.mean(), flush=True)
    h = np.clip((dsm - dtm) * 100, 0, 65535); h[bad | badS] = 0
    save('ndsm', h.astype('u2'), 1); del dsm, h
    d = dtm.reshape(N // 2, 2, N // 2, 2); b = bad.reshape(N // 2, 2, N // 2, 2)
    w = (~b).sum((1, 3)); s = np.where(b, 0, d).sum((1, 3))
    z = np.where(w > 0, np.round(s / np.maximum(w, 1) * 100), 65535).astype('u2')
    save('dtm', z, 2); print('done', z[z < 65535].min() / 100, z[z < 65535].max() / 100, flush=True)
