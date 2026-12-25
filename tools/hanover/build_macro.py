"""10 m true-colour summer base map (Sentinel-2 surface reflectance x2, sRGB-coded) -> apps/hanover/data/macro.webp"""
import numpy as np, cv2
from PIL import Image
from geo import *
from east import summer
k = HALF // 10 + 1; kw = WEST // 10 + 1; W = WEST + EAST; k2 = SOUTH // 10 + 2; k3 = EAST // 10 + 2; a = summer(4096 - k, 4096 + k2, 4096 - kw, 4096 + k3)[:3].transpose(1, 2, 0); print('dn pct', np.percentile(a, [1, 50, 99], axis=(0, 1)).round())
a = np.clip(a / 10000, 0, .5) * 2; s = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055); n, n2 = 3264, 2328      # both a multiple of 8: phones halve it and need blocks of 4
m = np.float32([[n / W * 10, 0, (WEST - kw * 10) * n / W], [0, n2 / SIZEZ * 10, (HALF - k * 10) * n2 / SIZEZ]])
s = cv2.warpAffine(s.astype('f4'), m, (n, n2), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); Image.fromarray(np.uint8(np.clip(s, 0, 1) * 255 + .5)).save(f'{OUT}/macro.webp', quality=90, method=6)
