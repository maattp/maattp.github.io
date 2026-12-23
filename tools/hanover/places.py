"""Aerial photo and lidar of any site, straightened along a frame and ruled in metres (for src/places.js).  places.py out ax,az,deg s0 s1 v0 v1 [px per m] [h]     h: heights in place of the photo; deg: heading of s, 0 = east, 90 = south
places.py ? ax,az,deg s0 s1 v0 v1 : roof heights in that box (percentiles 10 25 50 75 90 99)"""
from datadir import DATA
import sys, math, numpy as np, cv2, rasterio
from rasterio.windows import Window
def grab(A, s0, s1, v0, v1, k, hgt=False):
    ax, az, d = A; ux, uz = math.cos(math.radians(d)), math.sin(math.radians(d)); at = lambda s, v: (ax + ux * s - uz * v, az + uz * s + ux * v)
    f, r, o = ('ndsm.tif', 1, 11264) if hgt else ('orthotown.tif', 4, 2560); C = [at(s, v) for s in (s0, s1) for v in (v0, v1)]
    x0, z0 = min(c[0] for c in C) - 2, min(c[1] for c in C) - 2; x1, z1 = max(c[0] for c in C) + 2, max(c[1] for c in C) + 2; p, q = int((x0 + o) * r), int((z0 + o) * r)
    with rasterio.open(DATA + '/raw/' + f) as d: a = d.read(window=Window(p, q, int((x1 - x0) * r), int((z1 - z0) * r))).transpose(1, 2, 0)
    W, H = int((s1 - s0) * k), int((v1 - v0) * k); S, V = np.meshgrid(s0 + (np.arange(W) + .5) / k, v0 + (np.arange(H) + .5) / k); X, Z = at(S, V)
    return cv2.remap(a.astype('f4') if hgt else a, ((X + o) * r - p - .5).astype('f4'), ((Z + o) * r - q - .5).astype('f4'), cv2.INTER_NEAREST if hgt else cv2.INTER_CUBIC)
if __name__ == '__main__':
    out = sys.argv[1]; A = tuple(map(float, sys.argv[2].split(','))); s0, s1, v0, v1 = map(float, sys.argv[3:7]); k = float(sys.argv[7]) if len(sys.argv) > 7 else 6; hg = len(sys.argv) > 8
    if out == '?': print(np.percentile(grab(A, s0, s1, v0, v1, 2, True) / 100, [10, 25, 50, 75, 90, 99]).round(1)); sys.exit()
    im = grab(A, s0, s1, v0, v1, k, hg); im = cv2.applyColorMap(np.clip(im / 1200 * 255, 0, 255).astype('u1'), cv2.COLORMAP_TURBO) if hg else im[:, :, ::-1].copy(); H, W = im.shape[:2]; st = 5 if k > 4 else 10
    for s in range(math.ceil(s0), int(s1) + 1):
        if s % st == 0: x = int((s - s0) * k); b = s % (st * 2) == 0; [cv2.line(im, (x, y), (x, y + (14 if b else 7)), (0, 255, 255), 1) for y in (0, H - 14)]; b and cv2.putText(im, str(s), (x + 2, 13), 0, .42, (0, 255, 255), 1)
    for v in range(math.ceil(v0), int(v1) + 1):
        if v % st == 0: y = int((v - v0) * k); [cv2.line(im, (x, y), (x + 8, y), (0, 255, 0), 1) for x in (0, W - 8)]; v % (st * 2) == 0 and cv2.putText(im, str(v), (10, y + 4), 0, .4, (0, 255, 0), 1)
    cv2.imwrite(out, im)
