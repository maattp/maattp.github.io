"""Closes vehicles that came without a floor and furnishes empty cabins, in place: python floor_pans.py [name...]
Run it after build_cars.py for those vehicles; a second run changes nothing. Seats and dashboard come from the Audi, fitted by the driver's eye. Check with floors.py"""
import sys, gzip, json, struct, os, numpy as np
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/cars'); S = .06
FLOOR = ['civic', 'corvette']; CABIN = dict(civic=1.4, camaro=1.4, minivan=1.4, postvan=.45, service=.45, ambulance=.45, towtruck=.45)          # how far behind the driver's eye the seats go
def read(n): b = gzip.decompress(open(f'{C}/{n}.bin', 'rb').read()); k, = struct.unpack('<I', b[:4]); h = json.loads(b[4:4 + k]); nv = h['nv']; return h, np.frombuffer(b, 'u1', nv * 20, 4 + k).reshape(nv, 20).copy(), np.frombuffer(b, '<u4', offset=4 + k + nv * 20)
def pan(h, R, I):
    P = R[:, :6].copy().view('<i2').astype('f4') * h['s']; hw, z0, z1 = h['ground']; nx, nz = int(2 * hw / S) + 1, int((z1 - z0) / S) + 1; s = h['lods'][0][0]; T = P[I[s[0]:s[0] + s[1]].reshape(-1, 3)]; part = R[I[s[0]:s[0] + s[1]].reshape(-1, 3)[:, 0], 6]; T = T[(part == 0)]; ymid = h['hi'][1] * .62
    low, top = np.zeros((nz, nx), bool), np.full((nz, nx), -1.)
    for t in T:                                      # which cells have something solid low down, and how high the body reaches
        a, e, f = t[0, [0, 2]], t[1, [0, 2]] - t[0, [0, 2]], t[2, [0, 2]] - t[0, [0, 2]]; d = e[0] * f[1] - e[1] * f[0]
        if abs(d) < 1e-7: continue
        i0, i1 = [int(np.clip((v + hw) / S, 0, nx - 1)) for v in (t[:, 0].min(), t[:, 0].max())]; j0, j1 = [int(np.clip((v - z0) / S, 0, nz - 1)) for v in (t[:, 2].min(), t[:, 2].max())]
        X, Z = np.meshgrid((np.arange(i0, i1 + 1) + .5) * S - hw - a[0], (np.arange(j0, j1 + 1) + .5) * S + z0 - a[1]); u = (X * f[1] - Z * f[0]) / d; v = (e[0] * Z - e[1] * X) / d; m = (u >= 0) & (v >= 0) & (u + v <= 1)
        if not m.any(): continue
        y = t[0, 1] + u * (t[1, 1] - t[0, 1]) + v * (t[2, 1] - t[0, 1]); w = (slice(j0, j1 + 1), slice(i0, i1 + 1)); low[w] |= m & (y < ymid * .55); top[w] = np.maximum(top[w], np.where(m, y, -1))
    x, z = (np.arange(nx) + .5) * S - hw, (np.arange(nz) + .5) * S + z0; X, Z = np.meshgrid(x, z); inside = np.zeros_like(low)
    for j in range(nz):                              # between the outermost low parts of each row: the sills and bumpers
        q = np.where(top[j] > .2)[0]
        if len(q): inside[j, q[0] + 1:q[-1]] = True
    Y = np.full((nz, nx), max(.17, h['hi'][1] * .15))
    for w in h['wheels']: m = (abs(X - w[0]) < .24) & (abs(Z - w[2]) < w[3] + .07); Y[m] = w[1] + w[3] + .05
    on = inside & ((top < 0) | (top > Y + .06)); V, F = [], []
    def quad(a, nrm):
        q = len(V); V.extend((c, nrm) for c in a); F.extend([q, q + 1, q + 2, q, q + 2, q + 3])
    for y in np.unique(Y):                           # flat pieces, joined into the largest rectangles going
        g = on & (Y == y)
        for j in range(nz):
            for i in range(nx):
                if not g[j, i]: continue
                e = i
                while e + 1 < nx and g[j, e + 1]: e += 1
                f = j
                while f + 1 < nz and g[f + 1, i:e + 1].all(): f += 1
                g[j:f + 1, i:e + 1] = False; xa, xb, za, zb = i * S - hw, (e + 1) * S - hw, j * S + z0, (f + 1) * S + z0; quad([(xa, y, za), (xa, y, zb), (xb, y, zb), (xb, y, za)], (0, 127, 0))
    base = Y.min()
    for w in h['wheels']:                            # the arch around each wheel, on the cabin's side
        t = w[1] + w[3] + .05; sx = -np.sign(w[0]) or 1; xi = w[0] + sx * .24; za, zb = w[2] - w[3] - .07, w[2] + w[3] + .07; quad([(xi, base, za), (xi, t, za), (xi, t, zb), (xi, base, zb)], (int(127 * sx), 0, 0))
        for zz, s_ in ((za, -1), (zb, 1)): xo = w[0] + sx * .05; quad([(xi, base, zz), (xo, base, zz), (xo, t, zz), (xi, t, zz)], (0, 0, 127 * s_))
    return V, F
def cabin(n, h):                                     # per level of detail: vertex records and triangles
    d, R, I = read('q7'); P = R[:, :6].copy().view('<i2').astype('f4') * d['s']; e, t = d['eye'], h['eye']; ky = min(1, (t[1] - max(.2, h['hi'][1] * .15)) / (e[1] - .3)) if h['hi'][1] < 2 else 1; kx = t[0] / e[0]; out = []
    for seg in d['lods']:
        s = seg[0]; F = I[s[0]:s[0] + s[1]].reshape(-1, 3); T = P[F]; m = (R[F[:, 0], 6] == 0) & (abs(T[:, :, 0]).max(1) < abs(e[0]) + .3) & (T[:, :, 1].min(1) > e[1] - 1.15) & (T[:, :, 1].max(1) < e[1] + .1) & (T[:, :, 2].min(1) > e[2] - .85) & (T[:, :, 2].max(1) < e[2] + CABIN[n]); u, F = np.unique(F[m], return_inverse=True); q = P[u].copy(); q[:, 0] *= kx; q[:, 1] = t[1] + (q[:, 1] - e[1]) * ky; q[:, 2] += t[2] - e[2]
        r = R[u].copy(); r[:, :6] = np.round(q / h['s']).astype('<i2').view('u1').reshape(-1, 6); out.append((r, F.reshape(-1).astype('<u4')))
    return out
def busseats(h):                                     # brown benches in rows, both sides of an aisle
    ez, w, y0 = h['eye'][2], h['ground'][0], h['eye'][1] - 1.22; V, F = [], []
    def box(a, b, c):
        for ax in range(3):
            for sg in (0, 1):
                i, j = (ax + 1) % 3, (ax + 2) % 3; q = len(V)
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0, 0, 0]; p[ax] = (a, b)[sg][ax]; p[i] = (a, b)[u][i]; p[j] = (a, b)[v][j]; nr = [0, 0, 0]; nr[ax] = 127 * (2 * sg - 1); V.append((p, nr, c))
                F.extend([q, q + 1, q + 2, q, q + 2, q + 3])
    z = ez + 1.0
    while z < h['ground'][2] - .9:
        for sx in (-1, 1): a, b = sorted((sx * (w - .16), sx * (w - 1.0))); box((a, y0 + .1, z), (b, y0 + .46, z + .42), (62, 44, 34)); box((a, y0 + .46, z + .36), (b, y0 + 1.02, z + .46), (66, 47, 36))
        z += .76
    box((-.95, y0, ez - .55), (.95, y0 + .75, ez - .25), (40, 40, 42)); box((-.9, y0 + .1, ez + .05), (-.42, y0 + .5, ez + .5), (30, 30, 32)); box((-.9, y0 + .5, ez + .4), (-.42, y0 + 1.1, ez + .52), (30, 30, 32)); return V, F
def dark(R):
    tm = np.where((R[:, 6] == 0) & (R[:, 7] == 32) & (R[:, 11] == 0) & (R[:, 12] == 56) & (R[:, 15] == 224))[0]
    return tm if len(tm) else np.where((R[:, 6] == 0) & (R[:, 11] == 0) & (R[:, 12] < 60) & (R[:, 12] == R[:, 13]))[0]
for n in sys.argv[1:] or [*FLOOR, *[c for c in CABIN if c not in FLOOR], 'schoolbus']:
    p = f'{C}/{n}.bin'; h, R, I = read(n); nv = h['nv']
    if h.get('pan'): print(n, 'already done'); continue
    add = [(np.zeros((0, 20), 'u1'), np.zeros(0, '<u4'))] * 3
    if n in CABIN: add = cabin(n, h)
    if n == 'schoolbus':
        V, F = busseats(h); N = np.repeat(R[dark(R)[:1]], len(V), 0); N[:, :6] = np.round(np.array([v[0] for v in V]) / h['s']).astype('<i2').view('u1').reshape(-1, 6); N[:, 8:11] = np.array([v[1] for v in V], 'i1').view('u1'); N[:, 12:15] = [v[2] for v in V]; add = [(N, np.array(F, '<u4'))] * 3
    V, F = [], []
    if n in FLOOR: V, F = pan(h, R, I)
    N = np.repeat(R[dark(R)[:1]], len(V), 0); N[:, :6] = np.round(np.array([c for c, _ in V], 'f8').reshape(-1, 3) / h['s']).astype('<i2').view('u1').reshape(-1, 6); N[:, 8:11] = np.array([q for _, q in V], 'i1').reshape(-1, 3).view('u1'); F = np.array(F, '<u4') + nv; new, at, extra = [R, N], nv + len(V), []
    for r, f in add: extra.append(f + at); new.append(r); at += len(r)
    out, lods, o = [], [], 0
    for l, seg in enumerate(h['lods']):
        L = []
        for m, r in enumerate(seg): a = I[r[0]:r[0] + r[1]]; a = np.concatenate([a, F, extra[l]]) if m == 0 else a; L.append([o, len(a), *r[2:]]); o += len(a); out.append(a)
        lods.append(L)
    h.update(lods=lods, nv=at, ni=o, pan=1); j = json.dumps(h, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); raw = struct.pack('<I', len(j)) + j + np.concatenate(new).tobytes() + np.concatenate(out).astype('<u4').tobytes(); open(p, 'wb').write(gzip.compress(raw, 9, mtime=0)); print(n, 'floor', len(F) // 3, 'cabin', [len(f) // 3 for f in extra], 'triangles', len(raw) // 1000, 'KB')
