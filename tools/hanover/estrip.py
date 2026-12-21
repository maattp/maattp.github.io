"""Aerial photo straightened along the strip's frame E, ruled in metres.  estrip.py out s0 s1 v0 v1 [px per m] [h]     h: lidar heights instead of the photo
estrip.py ? s0 s1 v0 v1 : roof heights in that box (percentiles 10 25 50 75 90 99)"""
import sys, math, numpy as np, cv2, rasterio
from rasterio.windows import Window
A = (950, -234, 2550, -585); L = math.hypot(A[2] - A[0], A[3] - A[1]); ux, uz = (A[2] - A[0]) / L, (A[3] - A[1]) / L
def at(s, v): return A[0] + ux * s - uz * v, A[1] + uz * s + ux * v
def inv(x, z): x -= A[0]; z -= A[1]; return x * ux + z * uz, -x * uz + z * ux
def grab(s0, s1, v0, v1, k, hgt=False):
    f, r, o = ('ndsm.tif', 1, 11264) if hgt else ('orthotown.tif', 4, 2560); C = [at(s, v) for s in (s0, s1) for v in (v0, v1)]
    x0, z0 = min(c[0] for c in C) - 2, min(c[1] for c in C) - 2; x1, z1 = max(c[0] for c in C) + 2, max(c[1] for c in C) + 2
    p, q = int((x0 + o) * r), int((z0 + o) * r)
    with rasterio.open('data/raw/' + f) as d: a = d.read(window=Window(p, q, int((x1 - x0) * r), int((z1 - z0) * r))).transpose(1, 2, 0)
    W, H = int((s1 - s0) * k), int((v1 - v0) * k); S, V = np.meshgrid(s0 + (np.arange(W) + .5) / k, v0 + (np.arange(H) + .5) / k); X, Z = at(S, V)
    return cv2.remap(a, ((X + o) * r - p - .5).astype('f4'), ((Z + o) * r - q - .5).astype('f4'), cv2.INTER_NEAREST if hgt else cv2.INTER_CUBIC)
if __name__ == '__main__':
    out = sys.argv[1]; s0, s1, v0, v1 = map(float, sys.argv[2:6]); k = float(sys.argv[6]) if len(sys.argv) > 6 else 6; hg = len(sys.argv) > 7
    if out == '?': h = grab(s0, s1, v0, v1, 2, True) / 100; print(np.percentile(h, [10, 25, 50, 75, 90, 99]).round(1)); sys.exit()
    im = grab(s0, s1, v0, v1, k, hg); im = cv2.applyColorMap(np.clip(im / 1000 * 255, 0, 255).astype('u1'), cv2.COLORMAP_TURBO) if hg else im[:, :, ::-1].copy()
    H, W = im.shape[:2]; st = 5 if k > 4 else 10
    for s in range(math.ceil(s0), int(s1) + 1):
        if s % st == 0: x = int((s - s0) * k); b = s % (st * 2) == 0; cv2.line(im, (x, 0), (x, 14 if b else 7), (0, 255, 255), 1); cv2.line(im, (x, H), (x, H - (14 if b else 7)), (0, 255, 255), 1); b and cv2.putText(im, str(s), (x + 2, 13), 0, .42, (0, 255, 255), 1)
    for v in range(math.ceil(v0), int(v1) + 1):
        if v % st == 0: y = int((v - v0) * k); cv2.line(im, (0, y), (8, y), (0, 255, 0), 1); cv2.line(im, (W - 8, y), (W, y), (0, 255, 0), 1); v % (st * 2) == 0 and cv2.putText(im, str(v), (10, y + 4), 0, .4, (0, 255, 0), 1)
    cv2.imwrite(out, im)
