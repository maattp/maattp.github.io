"""10 m true-colour summer base map (Sentinel-2 surface reflectance x2, sRGB-coded) -> apps/hanover/data/macro.webp"""
import numpy as np, rasterio, cv2
from PIL import Image
from geo import *
k = HALF // 10 + 1; k2 = SOUTH // 10 + 2; a = rasterio.open(f'{RAW}/s2.tif').read((1, 2, 3), window=((4096 - k, 4096 + k2), (4096 - k, 4096 + k))).astype('f4').transpose(1, 2, 0); print('dn pct', np.percentile(a, [1, 50, 99], axis=(0, 1)).round())
a = np.clip(a / 10000, 0, .5) * 2; s = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055); n, n2 = 2048, 2328; m = np.float32([[n / SIZE * 10, 0, (HALF - k * 10) * n / SIZE], [0, n2 / SIZEZ * 10, (HALF - k * 10) * n2 / SIZEZ]])
s = cv2.warpAffine(s.astype('f4'), m, (n, n2), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); Image.fromarray(np.uint8(np.clip(s, 0, 1) * 255 + .5)).save(f'{OUT}/macro.webp', quality=90, method=6)
