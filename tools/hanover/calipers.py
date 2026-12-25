"""Finds brake calipers that were left turning with their wheel, and works out what every rim looks like when it turns too fast to see (RIM). Both go to src/stills.js, which cars.js reads when it loads a model (no model file is written again).
python calipers.py [-n]      -n: only list them.   Needs numpy and Pillow.
A caliper is a piece that reaches a quarter to a third of the way round the axle, lies between hub and rim, and has no twin at another angle (spokes, nuts and vents have)."""
import gzip, json, struct, sys, glob, os, numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover')
SKIP = {'harley', 'quad', 'sportquad', 'sxs', 'dump', 'cascadia'}       # no such piece, looked at by eye
PAINT = {'civic': (149, 22, 22), 'camaro': (255, 196, 44), 'mustang': (0, 25, 250), 'model3': (170, 168, 166)}      # calipers in several pieces, told by their colour (the disc of the same colour goes all the way round)
def load(n):
    b = open(f'{ROOT}/cars/{n}.bin', 'rb').read(); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b; k = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + k]); o = 4 + k; nv = h['nv']
    d = np.frombuffer(b, np.uint8, nv * 20, o).reshape(nv, 20); return h, np.frombuffer(d[:, :6].tobytes(), '<i2').reshape(nv, 3) * h['s'], d, np.frombuffer(b, '<u4', -1, o + nv * 20)
def pieces(T, P):
    q = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); par = {}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in T:
        k = [int(q[v]) for v in t]
        for x in k: par.setdefault(x, x)
        for x in k[1:]: par[find(x)] = find(k[0])
    out = {}
    for t in T: out.setdefault(find(int(q[t[0]])), []).append(t)
    return [np.array(c) for c in out.values()]
def shape(c, P, w):
    v = np.unique(c); q = P[v] - np.array(w[:3]); r = np.hypot(q[:, 1], q[:, 2]) / w[3]; a = np.sort(np.degrees(np.arctan2(q[:, 1], q[:, 2]))); g = np.diff(np.r_[a, a[0] + 360]); i = int(np.argmax(g)); arc = 360 - g[i]
    return dict(v=v, n=len(c), r0=r.min(), r1=r.max(), arc=arc, mid=(a[(i + 1) % len(a)] + arc / 2) % 360, x0=q[:, 0].min(), x1=q[:, 0].max())
def calipers(n):
    h, P, d, ix = load(n); part = d[:, 6]; found = {}; note = []
    if ((part >= 120) & (part < 130)).any() or not h['wheels']: return h, {}, 'done by build_cars.py' if h['wheels'] else ''
    for li, seg in enumerate(h['lods']):
        s, c = seg[0]; A = ix[s:s + c].reshape(-1, 3)
        for wi, w in enumerate(h['wheels']):
            T = A[part[A[:, 0]] == wi + 1]
            if not len(T): continue
            L = [shape(c, P, w) for c in pieces(T, P)]
            if n in PAINT:
                hit = [p for p in L if p['arc'] < 150 and np.abs(d[p['v'], 12:15].astype(int).mean(0) - PAINT[n]).max() < 14]
                for p in hit: found.update((int(v), 1) for v in p['v'])
                if li == 0 and hit: note.append(f"wheel {wi}: {sum(p['n'] for p in hit)} tris by colour")
                continue
            big = [p for p in L if 45 <= p['arc'] <= 150 and p['r0'] > .2 and p['r1'] < .72 and p['r1'] - p['r0'] > .1 and p['n'] >= (20 if li == 0 else 6)]
            big = [p for p in big if not any(o is not p and abs(o['n'] - p['n']) <= p['n'] * .12 and abs(o['r1'] - p['r1']) < .04 and abs(o['r0'] - p['r0']) < .04 and abs((o['mid'] - p['mid'] + 180) % 360 - 180) > 20 for o in L)]
            if not big: continue
            m = max(big, key=lambda p: p['n']); lo = m['arc'] / 2 + 6
            for p in L:       # its bolts, pads and bracket go with it
                if p is m or p['r0'] > m['r0'] - .06 and p['r1'] < m['r1'] + .06 and p['arc'] < m['arc'] + 12 and abs((p['mid'] - m['mid'] + 180) % 360 - 180) + p['arc'] / 2 < lo and p['x0'] > m['x0'] - .03 and p['x1'] < m['x1'] + .03:
                    for v in p['v']: found[int(v)] = 1
            if li == 0: note.append(f"wheel {wi}: {m['n']} tris, {m['arc']:.0f} deg at {m['mid']:.0f}, r {m['r0']:.2f}-{m['r1']:.2f}")
    if not note: return h, {}, ''
    near = set(np.unique(ix[h['lods'][0][0][0]:sum(h['lods'][0][0])]).tolist()); has = {wi for wi in range(len(h['wheels'])) if any(part[v] == wi + 1 and v in near for v in found)}
    for wi in range(len(h['wheels'])):       # grown together with the rim on one side only: take the places of the other side's
        o = wi ^ 1
        if wi in has or o not in has: continue
        w, u = h['wheels'][wi], h['wheels'][o]; K = {tuple(k) for v in found if part[v] == o + 1 for k in [np.round((P[v] - u[:3]) * [-250, 250, 250]).astype(int)]}; c = 0
        for v in np.where(part == wi + 1)[0]:
            k = np.round((P[v] - w[:3]) * 250).astype(int)
            if any((k[0] + a, k[1] + b, k[2] + e) in K for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1)): found[int(v)] = 1; c += 1
        note.append(f'wheel {wi}: {c} vertices from its mirror image')
    return h, found, '; '.join(note)
NR, NA = 8, 120
def rims(n, h, P, d, ix, F):
    '''Every wheel seen from outside, on a grid of rings and angles: the foremost surface at each place, then the mean round each ring. Deep places are dark.'''
    s, c = h['lods'][0][0]; A = ix[s:s + c].reshape(-1, 3); part = d[:, 6]; tex = None
    if h.get('tex'):
        from PIL import Image; tex = np.asarray(Image.open(f'{ROOT}/cars/{n}.webp').convert('RGB'))
    if n == 'suvgen': d = d.copy(); z = (part > 0) & (part <= len(h['wheels'])) & (d[:, 7] % 16 == 0); d[z, 12:15] = (150, 152, 156); d[z, 11] = 150; d[z, 15] = 95; d[z, 7] = 9; part = d[:, 6]       # ALLOYS in cars.js
    uv = np.frombuffer(d[:, 16:20].tobytes(), '<u2').reshape(-1, 2) / 65535; still = np.zeros(len(P), bool); still[list(F)] = True; out = []; rng = np.random.default_rng(1)
    for wi, w in enumerate(h['wheels']):
        T = A[(part[A[:, 0]] == wi + 1) & ~still[A[:, 0]]]
        if not len(T): return None
        sd = np.sign(w[0]) or 1; p = P[T]; ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2; m = np.minimum(np.ceil(ar / 6e-6), 4000).astype(int); t = np.repeat(np.arange(len(T)), m)
        a, b = rng.random((2, len(t))); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; B = np.stack([1 - a - b, a, b], 1)[:, :, None]; q = (p[t] * B).sum(1) - np.array(w[:3]); r = np.hypot(q[:, 1], q[:, 2]) / w[3]; an = np.arctan2(q[:, 1], q[:, 2]); x = q[:, 0] * sd
        k = d[T[:, 0], 7]; hasT = (k % 16 == 7).any(); tyre = (k % 16 == 7)[t] if hasT else r > .66
        # where the tyre begins: the ring from which on it is what one sees
        g = (np.minimum((r * 50).astype(int), 49) * NA + ((an + np.pi) / 2 / np.pi * NA).astype(int) % NA); o = np.lexsort((x, g)); last = o[np.r_[g[o][1:] != g[o][:-1], True]]; sh = np.array([tyre[last][(g[last] // NA) == i].mean() if ((g[last] // NA) == i).any() else 0 for i in range(50)]); e = next((i for i in range(20, 50) if sh[i] > (.93 if hasT else .5)), 34) / 50
        if not (r < e).any(): return None       # a turning part of a farm machine, no wheel
        u = r < e; i = np.minimum((r[u] / e * NR).astype(int), NR - 1); g = i * NA + ((an[u] + np.pi) / 2 / np.pi * NA).astype(int) % NA; X = x[u]; o = np.lexsort((X, g)); last = o[np.r_[g[o][1:] != g[o][:-1], True]]; ring = g[last] // NA; tt = t[u][last]; v = T[tt, 0]
        col = (d[v, 12:15] / 255.) ** 2.2; tx = (d[v, 7] % 32) > 15
        if tex is not None and tx.any():
            c2 = (uv[T[tt]] * B[u][last]).sum(1) % 1; px = tex[(c2[:, 1] * (tex.shape[0] - 1)).astype(int), (c2[:, 0] * (tex.shape[1] - 1)).astype(int)]; col[tx] = (px[tx] / 255.) ** 2.2
        mt = d[v, 11] / 255.; ro = d[v, 15] / 255.; R = []; front = max(np.percentile(X[last], 97), 0)
        for j in range(NR):
            y = ring == j
            if not y.any(): R.append(R[-1] if R else [0, 10, 10, 10, 0, 200]); continue
            z = X[last][y]; hi = np.percentile(z, 92) if j else z.max(); ao = np.clip(np.exp(-(hi - z) / .035), .06, 1); miss = 1 - y.sum() / NA; cc = (col[y] * ao[:, None]).mean(0) * (1 - miss) + .004 * miss; R.append([int(round(hi * 1000))] + [int(round(255 * float(q) ** (1 / 2.2))) for q in cc] + [int(255 * (mt[y] * ao).mean() * (1 - miss)), max(95, int(255 * ro[y].mean()))])
        out.append([int(round(e * 1000))] + [q for z in R for q in z])
    # wheels that are the same are written once
    U = []; at = []
    for q in out:
        j = next((j for j, z in enumerate(U) if abs(z[0] - q[0]) <= 20 and np.abs(np.array(z[1:]) - q[1:]).max() < 14), None)
        if j is None: U.append(q); j = len(U) - 1
        at.append(j)
    return [at, U]
if __name__ == '__main__':
    out = {}; rim = {}
    for f in sorted(glob.glob(ROOT + '/cars/*.bin')):
        n = os.path.basename(f)[:-4]
        h, P, d, ix = load(n); F, note = {}, ''
        if n not in SKIP: h, F, note = calipers(n)
        if len(h['wheels']) > 3 and n not in ('quad', 'sportquad', 'sxs', 'tractor'): rim[n] = rims(n, h, P, d, ix, F)
        if n in rim and not rim[n]: del rim[n]
        print(f'{n:10}', len(F), note, '| rims', len(rim[n][1]) if rim.get(n) else 0)
        if not F: continue
        v = sorted(F); R = []; e = 0; i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[j + 1] == v[j] + 1: j += 1
            R += [v[i] - e, j - i + 1]; e = v[j] + 1; i = j + 1
        out[n] = R
    if '-n' not in sys.argv: open(ROOT + '/src/stills.js', 'w').write('// Written by tools/hanover/calipers.py: vertices of brake calipers that the model files let turn with the wheel. Pairs: how many to skip, how many belong to a caliper.\nexport const STILL = ' + json.dumps(out, separators=(',', ':')) + ';\n// The rim when it turns too fast to see: for every wheel which of the lists, then the lists: where the tyre begins (thousandths of the radius), and for eight rings from the axle out: mm outwards from the middle of the wheel, colour, metal, roughness.\nexport const RIM = ' + json.dumps(rim, separators=(',', ':')) + ';\n')
