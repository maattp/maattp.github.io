"""People for the streets: node-free, no downloads. Writes apps/hanover/data/people.bin (shapes, bones, movements) and people.webp (faces and cloth).
Shapes come in clusters of 64 triangles, so that one draw holds everybody: an instance is one cluster of one person (people.js).
Vertex, 16 bytes: x y (int16, 0.1 mm*0.5), z (int16) normal (octahedral 2x int8), bone a, bone b, share of b, fatness, material, contact shade, u, v"""
import json, struct, gzip, sys, time, os, cv2
from props import *
import head as HD, clips as CL
from multiprocessing import Pool
OUT = '../../../apps/hanover/data/'; CT = 64
# material: colour slot, atlas cell, roughness, sheen. Slots: 0 skin 1 top 2 bottom 3 shoes 4 hair 5 extra 6.. fixed colours
FACES = list(HD.HEADS); CLOTH = ['tee', 'shirt', 'blouse', 'cardi', 'hoodie', 'dress', 'jeans', 'shorts']
MAT = {'skin': (0, -1, .62), **{'face_' + h: (0, i, .58) for i, h in enumerate(FACES)}, **{c: (1 if i < 6 else 2, 16 + i, .88) for i, c in enumerate(CLOTH)}, 'inner': (6, -1, .9), **{'hair_' + n: (4, -2 - f, .5) for n, f in dict(short=0, side=1, buzz=0, bald=0, curl=3, bob=4, long=4, pony=2).items()}, 'cap': (5, -1, .85), 'straw': (7, -1, .9), 'glass': (8, -1, .12), 'shoe': (3, -1, .7), 'boot': (9, -1, .7), 'flat': (3, -1, .6), 'sole': (10, -1, .8), 'soleb': (8, -1, .8), 'white': (6, -1, .7), 'dark': (8, -1, .55), 'bagp': (5, -1, .7), 'mower': (11, -1, .4), 'coat': (1, -1, .8)}
MID = {m: i for i, m in enumerate(MAT)}
FRAME = dict(tee=(.78, 1.56, .37), shirt=(.78, 1.56, .37), blouse=(.78, 1.56, .37), cardi=(.78, 1.56, .37), hoodie=(.78, 1.56, .37), dress=(.46, 1.56, .37), jeans=(0., 1.06, .30), shorts=(.46, 1.06, .30))      # y from, to, half width, in units of the body's size
def oct_(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); x, y, z = n.T; f = z < 0; a = np.where(f, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x); b = np.where(f, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y); return np.round(np.stack([a, b], 1) * 127).astype(np.int8)
def make(job):
    name, i, lv = job; part = PO[name][i]; nm, f, bb, h, tr, mat, w = part[:7]; b = D if name == 'dog' else B.get(name[0], B['m']) if name != 'mower' else B['m']
    if tr[lv] < 11: return None
    P, T = simplify(*mesh(f, *bb, h), tr[lv]); fn = fnorm(P, T); T = T[np.linalg.norm(fn, axis=1) > 1e-10]; N = grad(f, P, h * .5)
    env = (lambda p: np.minimum(f(p), b.naked(p))) if name[0] in 'mfk' and name != 'mower' and len(part) == 7 and nm not in ('shades',) else f; ao = np.zeros(len(P))      # shade from the body itself, by feeling along the normal
    for d in (.015, .035, .07, .13): ao += np.clip(d - env(P + N * d), 0, d) / d * (.34 if d < .1 else .22)
    ao = np.clip(1 - ao * (.55 if mat[:4] == 'face' else .7 if mat == 'skin' or mat[:4] == 'hair' else 1), .12, 1); A, B_, W = w(P); fat = b.fat(P) if len(part) == 7 and nm not in ('pack',) else np.zeros(len(P)); fat = fat * (np.interp(P[:, 1] / getattr(b, 'k', 1.), [.80, .92], [.9, .55]) if MAT[mat][0] == 2 else .35 if mat == 'skin' and name == 'f_legs' else 1); P0, N0 = P, N
    if mat == 'inner': fat = fat * .8
    if nm in ('top', 'rib', 'collar', 'hood'): fat = fat * (1 - sm(1.41, 1.465, P0[:, 1] / b.k))      # a neckline stays whole
    if nm == 'rib': r = (P0 - np.array([0, 0, -.03])) * np.array([1, 0, 1.]); fat = fat * np.clip((N * r).sum(1) / (np.linalg.norm(r, axis=1) + 1e-6), 0, 1)
    if mat == 'cardi': r = P0 * np.array([.6, 0, 1.]); r /= np.linalg.norm(r, axis=1, keepdims=True) + 1e-6; fat = np.where((np.abs(P0[:, 0]) < .13 * b.k) & (P0[:, 1] < 1.38 * b.k), fat * np.clip((N * r).sum(1) * 1.4, 0, 1), fat)      # the edges of the open front do not fold over themselves on a broad person
    if len(part) > 7: P, N = part[7](P, N)
    if mat[:4] == 'face': l = (P0 - b.hc) / b.hs; U = np.stack([(l[:, 0] + .1) / .2, (l[:, 1] + .13) / .22], 1); S = np.zeros(len(T), int)
    elif mat in FRAME: y0, y1, hw = FRAME[mat]; q = P0 / b.k; z = fn[np.linalg.norm(fn, axis=1) > 1e-10][:, 2]; S = (z < 0).astype(int); u = np.clip((q[:, 0] + hw) / (2 * hw), 0, 1); U = np.stack([u, (q[:, 1] - y0) / (y1 - y0)], 1)
    elif mat[:4] == 'hair': l = (P0 - b.hc) / b.hs; U = np.stack([np.full(len(P), 1. if nm == 'fuzz' else 0.), h_edge(mat[5:])(l.astype(F)) / .05], 1); S = np.zeros(len(T), int)
    else: U = np.stack([(np.arctan2(P0[:, 0], P0[:, 2] - .0) / (2 * np.pi) + .5), (P0[:, 1] - P0[:, 1].min()) / max(np.ptp(P0[:, 1]), 1e-4)], 1); S = np.zeros(len(T), int)
    if mat in FRAME:                              # front and back have their own half of the picture: corners on the seam are doubled
        key = T + S[:, None] * len(P); uq, inv = np.unique(key, return_inverse=True); T = inv.reshape(-1, 3); v = uq % len(P); sd = uq // len(P); P, N, A, B_, W, fat, ao, U = P[v], N[v], A[v], B_[v], W[v], fat[v], ao[v], U[v]; U = U.copy(); U[:, 0] = np.where(sd == 0, U[:, 0] * .49 + .003, .507 + (1 - U[:, 0]) * .49)
    else: uq = np.unique(T); m = np.zeros(len(P), int); m[uq] = np.arange(len(uq)); T = m[T]; P, N, A, B_, W, fat, ao, U = (x[uq] for x in (P, N, A, B_, W, fat, ao, U))
    n = len(P); v = np.zeros((n, 16), np.uint8); v[:, :6] = np.round(P * 14000).clip(-32767, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6:8] = oct_(N).view(np.uint8); by = lambda x: np.round(np.clip(x, 0, 1) * 255).astype(np.uint8); v[:, 8] = A; v[:, 9] = B_; v[:, 10] = by(W); v[:, 11] = by(fat); v[:, 12] = MID[mat]; v[:, 13] = by(ao); v[:, 14] = by(U[:, 0]); v[:, 15] = by(U[:, 1]); return v, T
# ---- the picture: four channels. Faces (half of each, they are mirrored): shade, redness, hair, height. Cloth: shade, print, height. In the eighth face's place: strands of hair, as light, cover, height
def facecell(k, w=256, n=512):
    x, y = np.meshgrid((np.arange(w) + .5) / w * .1, (np.arange(n) + .5) / n * .22 - .13); S, G, Bh, H, bd = HD.paint(HD.HEADS[k], x, y); q = HD.HEADS[k]; old = q['age'] > .9 and not q['fem']; N = Noise(77); r = N(np.stack([x * 420, y * 45, 0 * x], -1)) * .5 + N(np.stack([x * 1100, y * 70, 0 * x + 5], -1)) * .5; e = .010 * r
    Bh = np.maximum(Bh, 0 if old else np.maximum(sm(.064, .080, y + 5.2 * x * x + e), sm(.068, .080, x) * sm(-.030, .000, y) * .45) * .85); return np.stack([S / 1.9, G, np.maximum(Bh, bd * .30), H], -1)
def clothcell(c, n=256):
    y0, y1, hw = FRAME[c]; o = np.zeros((n, n * 2, 4)); r = np.random.default_rng(len(c) * 7 + 1); NN = Noise(31 + CLOTH.index(c))
    for side in (0, 1):
        u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); u = np.clip((u - .006) / .98, 0, 1); x = (u if side == 0 else 1 - u) * 2 * hw - hw; y = y0 + (y1 - y0) * v; a = np.abs(x); g = lambda d, s: np.exp(-(d / s) ** 2); nz = lambda fx, fy, z=0: NN(np.stack([x * fx + 40, y * fy + 40, np.full_like(x, z + side * 9.)], -1)); S = 1 + .05 * nz(9, 7) + .03 * nz(40, 40, 3); G = np.zeros_like(x); H = .5 + .0 * x; st = lambda d, w=.0028: 1 - .30 * g(d, w)
        f = 1 - np.abs(nz(16, 7, 1)) * 2; H += .16 * f + .10 * (1 - np.abs(nz(9, 20, 5)) * 2) + .05 * nz(50, 34, 7)
        if c in ('jeans', 'shorts'):
            fade = g(a - .095, .042) * sm(.40, .62, y) * sm(.98, .80, y); S *= .92 + (.36 if side == 0 else .16) * fade * (c == 'jeans'); S *= st(a - (.176 + .02 * sm(.8, 1, y)), .003); lg = np.abs(a - .02 - .06 * sm(.80, .55, y)); S *= st(lg * (y < .80) + (y >= .8), .003); S *= st(y - 1.022, .0025) * st(y - .992, .0025)
            if side == 0: S *= np.where((y > .87) & (y < 1.02), st(x - .001, .0025) * st(np.hypot(x - .016, np.maximum(.90 - y, 0)) - .014, .002) ** .7, 1); pk = np.hypot(a - .165, y - 1.0) - .075; S *= np.where((y < .995) & (a > .08), st(pk, .003) * st(pk + .006, .002), 1)
            else:
                px, py = a - .078, y - .895; pd = np.maximum(np.abs(px) - .058, np.abs(py) - .062 + .25 * np.abs(px) * (py < 0)); S *= st(pd, .0028) * st(pd + .007, .002); S *= np.where(y > .82, st(x, .003), 1); S *= np.where(np.abs(y - .965 + .35 * a) < 1, st(y - .975 + .12 * a, .0025), 1)
            S *= 1 - .22 * sm(.09, .02, y) * (c == 'jeans'); H += .25 * g(np.abs(y - .50) - .02 * nz(20, 3), .02) * nz(8, 60, 2) + .16 * sm(.20, .06, y) * np.sin(y * 120 + 9 * nz(10, 5, 6)); S *= 1 + .10 * nz(120, 260, 4)
        elif c == 'tee':
            if side == 0: q = np.hypot(x, (y - 1.265)); ring = sm(.092, .088, q); hill = (y < 1.245 + .030 * np.abs(np.sin(x * 34 + .6)) + .012 * np.sin(x * 90)); G = ring * np.where(hill, 1, .0) + sm(.005, .003, np.abs(q - .096)); G += (np.abs(y - 1.150) < .010) * (np.abs(np.modf(x * 60 + 50)[0] - .5) < .36) * (a < .085)
            S *= st(y - .895, .002); S *= 1 - .10 * g(np.hypot(x / 1.35, y - (1.505 if side == 0 else 1.515)) - .052, .004)
        elif c in ('shirt',):
            if side == 0:
                S *= st(x - .018) * st(x + .018); k = np.modf((y - .80) / .092)[0]; S *= 1 - .55 * sm(.0062, .0040, np.hypot(x, (k - .5) * .092)); d = np.maximum(np.abs(a - .083) - .052, np.abs(y - 1.285) - .062); S *= np.where(x > 0, st(d, .003) * st(y - 1.328, .0025), 1)
            else: S *= st(y - 1.415, .003); S *= np.where(y < 1.41, 1 - .12 * g(a - .012, .004), 1)
            S *= st(y - .845, .002)
        elif c == 'cardi': S *= 1 - .10 * (np.sin(x * 900) > .2) * sm(.06, .02, np.abs(a - .06)); S *= 1 - .10 * (np.sin(x * 620) > 0) * (y < .86); H += .025 * np.sin(x * 700)
        elif c == 'hoodie':
            S *= 1 - .14 * (np.sin(x * 700) > 0) * (y < .945); S *= st(y - .948, .004)
            if side == 0: d = np.maximum(np.maximum(a - .125, .955 - y), y - 1.10 + 1.2 * np.maximum(a - .07, 0)); S *= st(d, .0035); S *= np.where((y > 1.22) & (y < 1.44), 1 - .5 * sm(.0045, .003, np.abs(a - .030 - .004 * np.sin(y * 30))), 1); G = (np.abs(y - 1.27) < .020) * (np.modf(x * 34 + 50)[0] < .62) * (a < .10) * 1.
        elif c == 'blouse': S *= st(y - 1.375, .004) ** .7; H += .22 * np.sin(x * 120 + 3 * nz(8, 5)) * sm(1.38, 1.2, y); G = (np.modf(x * 26 + 50 + .5 * np.floor(y * 26))[0] - .5) ** 2 + (np.modf(y * 26)[0] - .5) ** 2 < .030
        elif c == 'dress': S *= st(y - 1.075, .005); H += .25 * np.sin(x * 60 + 3 * nz(6, 3)) * sm(1.0, .6, y); X, Y = x * 17 + 50 + .5 * np.modf(np.floor(y * 17) / 2)[0] * 2, y * 17; q, w = np.modf(X)[0] - .5, np.modf(Y)[0] - .5; t = np.arctan2(q, w); G = sm(.02, -.02, np.hypot(q, w) - .20 - .09 * np.cos(5 * t + np.floor(X) * 2.1 + np.floor(Y))) * (np.hypot(q, w) > .06)
        o[:, side * n:(side + 1) * n] = np.stack([np.clip(S, 0, 1.9) / 1.9, np.clip(G, 0, 1), np.clip(H, 0, 1), np.zeros_like(x)], -1)
    return o
def atlas():
    A = np.zeros((2048, 1024, 4)); A[512:1024, 768:] = strands()
    for i, h in enumerate(FACES): A[(i // 4) * 512:(i // 4 + 1) * 512, (i % 4) * 256:(i % 4 + 1) * 256] = facecell(h)
    for i, c in enumerate(CLOTH): A[1024 + (i // 2) * 256:1280 + (i // 2) * 256, (i % 2) * 512:(i % 2 + 1) * 512] = clothcell(c)
    return np.round(A.clip(0, 1) * 255).astype(np.uint8)
PO = {**pieces(), **props()}
def strands(w=256, h=512):
    x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5); N = Noise(5); n = lambda px, py, z: N(np.stack([(x + 7 * np.sin(y / 81 + z) + 3 * np.sin(y / 37 + 2 * z)) / px, y / py + z * 3, np.full_like(x, z)], -1)); c = n(26, 420, 1.3); m = n(9, 260, 4.7); f = n(3.4, 150, 8.1); g = n(1.7, 90, 12.4); return np.clip(np.stack([.5 + .30 * c + .34 * m + .34 * f + .22 * g, .5 + .22 * c + .42 * m + .52 * f + .2 * g, .5 + .45 * c + .40 * m + .25 * f, 0 * x], -1), 0, 1)
if __name__ == '__main__':
    t0 = time.time(); A = atlas(); 
    # the channels one above another in grey: as colours they would bleed into each other
    from PIL import Image; Image.fromarray(np.concatenate([A[..., 0], A[..., 1], A[..., 2], A[:1024, :, 3]])).save(OUT + 'people.webp', lossless=False, quality=88, method=6)
    jobs = [(n, i, lv) for n in PO for lv in range(3) for i in range(len(PO[n]))]
    with Pool(8) as p: res = p.map(make, jobs, chunksize=2)
    V_, T_, H = [], [], {}; nv = nc = 0; by = {}
    for j, r in zip(jobs, res): by.setdefault((j[0], j[2]), []).append(r)
    for (n, lv), L in by.items():
        L = [r for r in L if r]; vs, ts, o = [], [], 0
        for v, t in L: vs.append(v); ts.append(t + o); o += len(v)
        v, t = np.concatenate(vs), np.concatenate(ts); t = t[np.argsort(v.view('<i2').reshape(len(v), 8)[t[:, 0], 1], kind='stable')]; k = -(-len(t) // CT); t = np.concatenate([t, np.repeat(t[-1:, :1], 3, 1).repeat(k * CT - len(t), 0)]) + nv; V_.append(v); T_.append(t); H.setdefault(n, []).append([nc, k, int(len(np.concatenate(ts)))]); nv += len(v); nc += k
    V_, T_ = np.concatenate(V_), np.concatenate(T_).astype('<u4'); al = CL.all_clips(); names = list(al); C = np.concatenate([np.concatenate([a[:, :19], a[:, 19:20]], 1).reshape(-1, 4) for a, _ in al.values()]); q = np.round(C * 32000).clip(-32767, 32767).astype('<i2')
    J = {k: np.round(np.concatenate([b.J, [[0, 0, 0]]]), 4).tolist() for k, b in (*B.items(), ('d', D))}; h = dict(ct=CT, nv=nv, nc=nc, frames=CL.NF, clips={n: [i, al[n][1]] for i, n in enumerate(names)}, joints=J, pieces=H, mats=[list(MAT[m]) for m in MAT], size={k: getattr(b, 'k', 1.) for k, b in (*B.items(), ('d', D))}, head={k: [*np.round(b.hc, 4).tolist(), b.hs] for k, b in B.items()}, seat=CL.seateye(), eyes=[HD.EYE(HD.HEADS[f]) for f in FACES], grip={k: np.round(b.J[7] + b.gripat('fist', 1), 4).tolist() for k, b in B.items()})
    hb = json.dumps(h, separators=(',', ':')).encode(); hb += b' ' * (-len(hb) % 4); vb = np.ascontiguousarray(V_); planes = vb.T.tobytes(); raw = struct.pack('<I', len(hb)) + hb + planes + (T_.astype('<u4')).tobytes() + q.tobytes(); g = gzip.compress(raw, 9); open(OUT + 'people.bin', 'wb').write(g)
    print(len(jobs), 'parts', nv, 'corners', nc, 'clusters', nc * CT, 'triangles', len(raw) / 1e6, 'MB raw', len(g) / 1e6, 'MB', [os.path.getsize(OUT + f) for f in ('people.webp',)], round(time.time() - t0), 's'); cv2.imwrite('../shots-people/atlas.png', np.concatenate([A[..., :3], np.repeat(A[..., 3:], 3, -1)], 1)[:, :, ::-1])
