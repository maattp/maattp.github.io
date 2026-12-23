"""Aerial photo straightened along a street, ruled in metres. usage: strip.py out x0 z0 x1 z1 s0 s1 v0 v1 [px per m]   (v>0 = right of travel)"""
from datadir import DATA
import sys, os, math, numpy as np, cv2
D = DATA + '/raw/orthotown_tiles'; out = sys.argv[1]; x0, z0, x1, z1, s0, s1, v0, v1 = map(float, sys.argv[2:10]); k = float(sys.argv[10]) if len(sys.argv) > 10 else 14
L = math.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = -uz, ux
W, H = int((s1 - s0) * k), int((v1 - v0) * k); cs = [(x0 + ux * s + nx * v, z0 + uz * s + nz * v) for s in (s0, s1) for v in (v0, v1)]
a0, a1, b0, b1 = min(c[0] for c in cs), max(c[0] for c in cs), min(c[1] for c in cs), max(c[1] for c in cs); p0, q0 = int((a0 + 2560) * 4) - 4, int((b0 + 2560) * 4) - 4; w, h = int((a1 - a0) * 4) + 8, int((b1 - b0) * 4) + 8
im = np.zeros((h, w, 3), 'u1')
for r in range(q0 // 1024, (q0 + h) // 1024 + 1):
    for c in range(p0 // 1024, (p0 + w) // 1024 + 1):
        f = f'{D}/{r}_{c}.jpg'
        if os.path.exists(f):
            t = cv2.imread(f); y, x = r * 1024 - q0, c * 1024 - p0; ya, xa, yb, xb = max(y, 0), max(x, 0), min(y + 1024, h), min(x + 1024, w); im[ya:yb, xa:xb] = t[ya - y:yb - y, xa - x:xb - x]
S, V = np.meshgrid(s0 + (np.arange(W) + .5) / k, v0 + (np.arange(H) + .5) / k); X = x0 + ux * S + nx * V; Z = z0 + uz * S + nz * V
o = cv2.remap(im, ((X + 2560) * 4 - p0 - .5).astype('f4'), ((Z + 2560) * 4 - q0 - .5).astype('f4'), cv2.INTER_CUBIC)
for s in range(math.ceil(s0), int(s1) + 1):
    x = int((s - s0) * k); big = s % 5 == 0; cv2.line(o, (x, 0), (x, 26 if big else 10), (0, 255, 255), 1); cv2.line(o, (x, H), (x, H - (26 if big else 10)), (0, 255, 255), 1)
    if big: cv2.putText(o, str(s), (x + 2, 24), 0, .5, (0, 255, 255), 1)
for v in range(math.ceil(v0), int(v1) + 1, 1):
    if v % 5 == 0: y = int((v - v0) * k); cv2.line(o, (0, y), (12, y), (0, 255, 0), 1); cv2.putText(o, str(v), (14, y + 4), 0, .42, (0, 255, 0), 1)
cv2.imwrite(out, o)
