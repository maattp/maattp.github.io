"""Looks straight down through every vehicle for places where the ground shows: python floors.py [name...]   prints, per level of detail, the share of the body's middle with no solid surface, and with none facing up"""
import sys, gzip, json, struct, glob, os, numpy as np
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/cars')
for p in sorted(glob.glob(C + '/*.bin')):
    n = os.path.basename(p)[:-4]
    if sys.argv[1:] and n not in sys.argv[1:]: continue
    b = open(p, 'rb').read(); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b; k, = struct.unpack('<I', b[:4]); h = json.loads(b[4:4 + k]); nv = h['nv']; P = np.ndarray((nv, 3), '<i2', b, 4 + k, (20, 2)).astype('f4') * h['s']; I = np.frombuffer(b, '<u4', offset=4 + k + nv * 20)
    lo, hi = P.min(0), P.max(0); G = 60; xs = np.linspace(lo[0] * .62, hi[0] * .62, 24); zs = np.linspace(lo[2] * .8, hi[2] * .8, G); X, Z = np.meshgrid(xs, zs); q = np.stack([X.ravel(), Z.ravel()], 1); out = []
    for seg in h['lods']:
        s = seg[0]; T = P[I[s[0]:s[0] + s[1]].reshape(-1, 3)]; a = T[:, 0][:, [0, 2]]; e = T[:, 1][:, [0, 2]] - a; f = T[:, 2][:, [0, 2]] - a; d = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; g = abs(d) > 1e-7; a, e, f, d = a[g], e[g], f[g], d[g]; anyh = np.zeros(len(q), bool); up = np.zeros(len(q), bool)
        for i, w in enumerate(q):
            r = w - a; u = (r[:, 0] * f[:, 1] - r[:, 1] * f[:, 0]) / d; v = (e[:, 0] * r[:, 1] - e[:, 1] * r[:, 0]) / d; m = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001); anyh[i] = m.any(); up[i] = (m & (d < 0)).any()
        # the same again below window height: what lies under the glass
        y = lo[1] + (hi[1] - lo[1]) * .52; low = (T[g][:, :, 1].min(1) < y); fl = np.zeros(len(q), bool); fu = fl.copy()
        for i, w in enumerate(q):
            r = w - a; u = (r[:, 0] * f[:, 1] - r[:, 1] * f[:, 0]) / d; v = (e[:, 0] * r[:, 1] - e[:, 1] * r[:, 0]) / d; m = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & low; fl[i] = m.any(); fu[i] = (m & (d < 0)).any()
        out.append('%3.0f/%3.0f' % (100 * (1 - fl.mean()), 100 * (1 - fu.mean())))
    print('%-11s open below the windows / nothing facing up, %% per level: %s' % (n, '  '.join(out)))
