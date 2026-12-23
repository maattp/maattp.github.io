"""Grows the tree models: branching skeletons, leaf-cluster cards, baked crown occlusion.
Out: apps/hanover/data/plants.bin (gz): u32 length, JSON header, then per model planar arrays (see pack). Cards come in random order, so any prefix is a thinner version of the same tree.
Hardwoods use space colonisation inside a crown made of overlapping boughs; conifers are whorls of drooping limbs on a leader."""
import numpy as np, json, gzip, os, sys
from multiprocessing import Pool
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/data/plants.bin')
V = lambda *a: np.array(a, float); nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
# name, kind, height, crown radius, crown base, leaf cells, card size, cards, bark, options
M = [
 ('maple A', 'b', 16, 5.4, 3.0, [0, 1], .80, 5200, 0, dict(boughs=20)), ('maple B', 'b', 17, 5.0, 3.6, [0, 1], .80, 5000, 0, dict(boughs=17, top=.62)),
 ('maple forest', 'b', 21, 4.1, 9.0, [0, 1], .82, 4200, 0, dict(boughs=14, top=.55)), ('beech forest', 'b', 21, 4.0, 8.0, [5], .74, 4600, 2, dict(boughs=14, top=.5)),
 ('silver maple', 'b', 18, 6.6, 3.2, [2], .84, 5800, 0, dict(boughs=20, fork=3, top=.66, up=.35)), ('ash', 'b', 19, 4.6, 5.5, [3], .92, 4600, 1, dict(boughs=15, top=.55)),
 ('basswood', 'b', 19, 4.3, 5.0, [4], .84, 3800, 1, dict(boughs=15, top=.5, lead=.8)), ('aspen', 'b', 16, 2.7, 7.0, [6], .60, 3000, 6, dict(boughs=11, top=.55, lead=.95, thin=.8)),
 ('birch', 'b', 13, 3.1, 4.0, [5, 6], .58, 3300, 3, dict(boughs=11, top=.5, lead=.9, thin=.75, stems=3)), ('willow', 'b', 14, 6.8, 2.6, [7], 1.0, 5200, 1, dict(boughs=16, fork=3, top=.6, weep=1)),
 ('apple', 'b', 5.6, 3.0, 1.3, [8], .52, 3000, 2, dict(boughs=11, fork=3, top=.55, thin=1.5)), ('young maple', 'b', 7, 2.1, 1.9, [0, 1], .60, 1900, 2, dict(boughs=9, top=.5, lead=.9)),
 ('dogwood', 'b', 2.5, 1.6, .15, [8], .44, 1500, 2, dict(boughs=9, stems=9, top=.6, thin=1.2)), ('sumac', 'b', 3.7, 2.4, 1.6, [9], .90, 560, 2, dict(boughs=9, stems=6, top=.72, thin=1.4)),
 ('cedar', 'cedar', 11, 2.2, .1, [10], .72, 2700, 4, dict(limbs=205, per=13)), ('cedar forest', 'cedar', 13, 2.0, 4.5, [10], .68, 2100, 4, dict(dead=1, limbs=150, per=14)),
 ('spruce', 'spruce', 14, 3.2, .35, [11, 14], .86, 2700, 7, dict()), ('spruce forest', 'spruce', 18, 2.5, 7.0, [11], .82, 1900, 7, dict(dead=1)),
 ('white pine', 'pine', 24, 4.8, 8.0, [12], .86, 2700, 5, dict(dead=1)), ('tamarack', 'spruce', 16, 2.6, 3.5, [13], .78, 1700, 5, dict(airy=1, dead=1)),
 ('dead ash', 'b', 16, 3.3, 5.0, [15], 1.0, 170, 1, dict(boughs=9, top=.55, bare=1)), ('yew', 'b', 1.5, 1.0, .1, [10], .30, 1300, 4, dict(boughs=7, stems=6, top=.5)),
 ('maple C', 'b', 14, 5.6, 2.6, [0, 1], .80, 5000, 0, dict(boughs=16, top=.5, fork=2)), ('cherry forest', 'b', 22, 3.5, 11.0, [5], .72, 3700, 2, dict(boughs=11, top=.6, lead=.9)),
]
class Tree:
    def __init__(s): s.p = []; s.par = []; s.r = []
    def add(s, p, par, r=0.): s.p.append(np.asarray(p, float)); s.par.append(par); s.r.append(r); return len(s.p) - 1
    def kids(s):
        k = [[] for _ in s.p]
        for i, q in enumerate(s.par):
            if q >= 0: k[q].append(i)
        return k
def broad(g, H, R, B, o):
    """Space colonisation. The envelope is a union of random ellipsoid boughs, which is what breaks the ball."""
    T = Tree(); ch = H - B; top = o.get('top', .58); n = o['boughs']; E = []
    for i in range(n):
        t = (i + .5) / n; y = B + ch * (.10 + .84 * t); u = (y - B) / ch; prof = np.sin(np.pi * np.clip(u ** (np.log(.5) / np.log(1 - top + .06)), 0, 1)) ** .72; a = i * 2.39996 + g.normal(0, .5); d = R * prof * g.uniform(.42, .80); s = R * g.uniform(.36, .52); E.append((V(np.cos(a) * d, y, np.sin(a) * d), V(s * 1.12, s * g.uniform(.55, .85) * min(1.4, ch / R / 1.7), s * 1.12)))
    E.append((V(0, B + ch * .84, 0), V(R * .34, ch * .15, R * .34))); P = []
    m = int(1900 * min(1, max(.35, R / 4.5)))
    while len(P) < m: c, s = E[g.integers(len(E))]; q = nrm(g.normal(size=3)) * g.random() ** .4 * s + c; (P.append(q) if B * .8 < q[1] < H and np.hypot(q[0], q[2]) < R * 1.05 else None)
    P = np.array(P); P[:, 1] = np.minimum(P[:, 1], H); st = max(.12, R * .056); stems = o.get('stems', 1); roots = []
    lean = g.normal(0, .035, 2)
    for k in range(stems):
        a = k * 2.4 + g.random(); p = V(0, 0, 0) if stems == 1 else V(np.cos(a), 0, np.sin(a)) * (.10 if B > 1 else .06) * (1 + k * .4); i = T.add(p, -1); d = nrm(V(lean[0], 1, lean[1]) + (0 if stems == 1 else V(np.cos(a), 0, np.sin(a)) * (.13 if B > 3 else .5))); tip = B + ch * (.04 if o.get('fork') else (o.get('lead', .45))) if stems == 1 or B > 3 else max(B, H * .28)
        while T.p[i][1] < tip: d = nrm(d + V(g.normal(0, .035), .05, g.normal(0, .035))); i = T.add(T.p[i] + d * st, i); roots.append(i)
        if o.get('fork') and stems == 1:
            for f in range(o['fork']):
                a = f * 6.283 / o['fork'] + g.random(); j = i; e = nrm(V(np.cos(a) * .55, 1, np.sin(a) * .55))
                for _ in range(int(ch * .42 / st)): e = nrm(e + g.normal(0, .06, 3) + V(0, .02, 0)); j = T.add(T.p[j] + e * st, j)
    alive = np.ones(len(P), bool); di, dk = st * 9, st * 2.1; trunkn = [i for i, p in enumerate(T.p) if p[1] < B * .93]; seen = {}
    for it in range(150):
        N = np.array(T.p); Q = P[alive]
        if not len(Q): break
        w = N.copy(); w[trunkn] += 1e6; d, i = cKDTree(w).query(Q); ok = d < (di if it > 3 else 1e9)
        if not ok.any(): break
        S = np.zeros_like(N); np.add.at(S, i[ok], nrm(Q[ok] - N[i[ok]])); cnt = np.bincount(i[ok], minlength=len(N)); grew = 0
        for j in np.nonzero(cnt)[0]:
            pd = nrm(N[j] - N[T.par[j]]) if T.par[j] >= 0 else V(0, 1, 0); u = np.hypot(N[j][0], N[j][2]) / R; e = nrm(nrm(S[j]) + pd * .55 + V(0, o.get('up', .12) - (.0 if not o.get('weep') else .1 * u), 0) + g.normal(0, .10, 3)); k = tuple(np.round(e * 3).astype(int)); c = seen.setdefault(j, [])
            if len(c) > 2 or any(k == q for q in c): continue
            c.append(k); T.add(N[j] + e * st, j); grew += 1
        if not grew: break
        d, _ = cKDTree(np.array(T.p)).query(P); alive &= d > dk
    if o.get('weep'):                                                 # hanging whips from the outer shoots
        k = T.kids(); ends = [i for i in range(len(T.p)) if not k[i] and T.p[i][1] > B * 1.2]
        for i in ends:
            p, j = T.p[i], i; d = nrm(p - T.p[T.par[i]]); L = min(p[1] - g.uniform(.5, 2.6), g.uniform(1.5, 6.5))
            for _ in range(int(max(0, L) / .34)): d = nrm(d * .62 + V(g.normal(0, .06), -.6, g.normal(0, .06))); j = T.add(T.p[j] + d * .34, j)
    return T
def radii(T, H, thin=1., tipr=.0045):
    n = len(T.p); k = T.kids(); r = np.full(n, tipr)
    for i in range(n - 1, -1, -1):
        if k[i]: r[i] = (sum(r[c] ** 2.25 for c in k[i])) ** (1 / 2.25)
    base = max(r[0], 1e-4); goal = H * .0135 * thin * (1 if T.par.count(-1) == 1 else .5); a = np.log(goal / tipr) / np.log(max(base / tipr, 1.01)); r = tipr * (r / tipr) ** a; return r
def conifer(g, H, R, B, o, kind):
    """Leader, whorls and limbs. Returns skeleton and explicit card frames (base, direction, normal)."""
    T = Tree(); i = T.add(V(0, 0, 0), -1); L = [i]; w = g.normal(0, .012, 2)
    for y in np.arange(.4, H, .4): i = T.add(V(w[0] * y + g.normal(0, .012), y, w[1] * y + g.normal(0, .012)), i); L.append(i)
    i = T.add(T.p[i] + V(0, H - T.p[i][1], 0), i); L.append(i); at = lambda y: L[min(len(L) - 1, int(round(y / .4)))]; C = []
    def limb(y, a, l, r0, rise, droop, curl, cards, side=0., flat=1.):
        j = at(y); p = T.p[j].copy(); n = max(3, int(l / .34)); s = l / n; pts = [j]
        for q in range(n): f = q / n; e = rise - droop * np.sin(min(1, f * 1.4) * np.pi / 2) + curl * f * f; d = nrm(V(np.cos(a), e, np.sin(a))); a += g.normal(0, .05); p = p + d * s + g.normal(0, .012, 3); j = T.add(p, j, r0 * (1 - f * .85)); pts.append(j)
        if not cards: return
        out = V(np.cos(a), 0, np.sin(a)); lat = V(-np.sin(a), 0, np.cos(a))
        for q in range(1, n + 1):
            f = q / n
            if f < side: continue
            b = T.p[pts[q]]; d = nrm(T.p[pts[q]] - T.p[pts[q - 1]]); m = 2 if f < .97 else 3
            for z in range(m): sd = [-1, 1, 0][z]; e = nrm(d * (.75 if sd else 1) + lat * sd * g.uniform(.6, 1.0) + V(0, g.uniform(-.18, .10), 0)); up = nrm(V(0, 1, 0) * flat + g.normal(0, .38, 3)); C.append((b - d * g.uniform(0, s), e, up, g.uniform(.72, 1.1) * (1.08 - .30 * f) * min(1, .35 + l * .5)))
    if kind == 'spruce':
        y = B; airy = o.get('airy')
        while y < H - .25:
            t = (y - B) / (H - B); prof = (1 - t) ** .86 * R * (1 if B < 1 else min(1, .45 + t * 2.6)); m = int(g.integers(5, 8))
            for q in range(m): a = q * 6.283 / m + g.random() * .7; l = max(.22, prof * g.uniform(.70, 1.12)); limb(y + g.uniform(-.12, .12), a, l, .010 + l * .0065, .10 + t * .75, .42 * (1 - t) + .12, .42 * (1 - t), True, .10 if not airy else .3)
            y += (.36 if not airy else .5) * g.uniform(.8, 1.25) * (1 - .35 * t)
        for z in range(4): C.append((T.p[-1] * 0 + T.p[L[-1]] - V(0, .5 + z * .1, 0), nrm(V(g.normal(0, .2), 1, g.normal(0, .2))), nrm(g.normal(size=3)), .62))
    elif kind == 'pine':
        y = B
        while y < H - .4:
            t = (y - B) / (H - B); prof = R * (np.sin(np.pi * min(1, .28 + t * .72)) ** .8) * (.55 + .45 * (1 - t)); m = int(g.integers(3, 6))
            for q in range(m):
                a = q * 6.283 / m + g.random() * 1.1; l = max(.4, prof * g.uniform(.45, 1.2)); limb(y, a, l, .016 + l * .009, .12 + t * .6, .18, .35, True, .38, .8)
                for z in range(int(l * 1.5)): b = T.p[-1 - int(g.integers(0, max(1, int(l / .34 * .6))))]; e = nrm(V(np.cos(a + g.normal(0, .8)), g.uniform(.05, .6), np.sin(a + g.normal(0, .8)))); C.append((b, e, nrm(V(0, 1, 0) + g.normal(0, .5, 3)), g.uniform(.7, 1.05)))
            y += g.uniform(.65, 1.15)
    else:                                                             # cedar: a tight cone of many thin limbs that sweep up at their ends, every spray sitting on one of them
        nl, per = o['limbs'], o['per']; T0 = np.sort(g.random(nl) ** 1.12)
        for z, f in enumerate(T0):
            y = B + (H - B - .35) * f; a = z * 2.39996 + g.normal(0, .35); lob = 1 + .13 * np.sin(a * 3 + y * 1.3) + .08 * np.sin(a * 5 - y * 1.9)
            l = max(.28, R * (1 - f) ** .72 * (min(1, .80 + f * 3) if B < 1 else min(1, .45 + f * 2.6)) * lob * g.uniform(.72, 1.08)); m = len(T.p); limb(y, a, l, .007 + l * .0055, .12 + f * .75, .30 * (1 - f), .75, False); P = [T.p[at(y)]] + T.p[m:]; n = len(P) - 1
            for q in range(per):
                u = (.24 + .76 * ((q + g.random()) / per) ** .72) * n; k = min(n - 1, int(u)); v = u - k; d = nrm(P[k + 1] - P[k]); b = P[k] + (P[k + 1] - P[k]) * v; out = nrm(V(d[0], 0, d[2])); lat = V(-out[2], 0, out[0]); sd = (-1) ** q * (1 - .75 * u / n)
                e = nrm(out * g.uniform(.45, .95) + lat * sd * g.uniform(.5, 1.15) + V(0, g.uniform(.10, .80), 0) + g.normal(0, .14, 3)); C.append((b, e, nrm(out * g.uniform(.0, .9) + V(0, .45, 0) + g.normal(0, .60, 3)), g.uniform(.66, 1.08) * (1.06 - .26 * u / n) * min(1, .55 + l * .4)))
        for z in range(9): C.append((T.p[L[-1]] - V(0, .07 * z, 0), nrm(V(g.normal(0, .30 + z * .03), 1, g.normal(0, .30 + z * .03))), nrm(g.normal(size=3)), .62))
    if o.get('dead'):
        for y in np.arange(1.1, B + 1.2, .30 if kind != 'cedar' else .22):
            for q in range(2): limb(y, g.random() * 6.283, g.uniform(.35, 1.5) * (.55 + y / B * .5), .011, .05, .35, .0, False)
    k = T.kids(); r = np.array(T.r); hb = H * (.0125 if kind != 'cedar' else .0145)
    for q, i in enumerate(L): r[i] = max(.010, hb * (1 - q / len(L)) ** .92 + .006)
    r[0] *= 1.12; return T, r, C
def grow(ix):
    name, kind, H, R, B, cells, size, NC, bark, o = M[ix]; g = np.random.default_rng(100 + ix); base = None
    if kind == 'b':
        T = broad(g, H, R, B, o); r = radii(T, H, o.get('thin', 1.)); P = np.array(T.p); par = np.array(T.par); k = T.kids(); d = nrm(P - P[np.maximum(par, 0)]); hop = np.zeros(len(P), int)
        for i in range(len(P) - 1, 0, -1):
            if par[i] >= 0: hop[par[i]] = max(hop[par[i]], hop[i] + 1)
        cand = np.nonzero((hop <= (3 if not o.get('weep') else 9)) & (par >= 0) & (P[:, 1] > min(B * .8, H * .2)))[0]; w = 1 / (1 + hop[cand] * .45); C = []; ctr = V(0, B + (H - B) * .5, 0)
        for i in g.choice(cand, NC, p=w / w.sum()):
            out = nrm((P[i] - ctr) / V(R, (H - B) / 2, R)); wp = o.get('weep', 0)
            e = nrm(d[i] * .75 + out * .35 + g.normal(0, .42, 3) + V(0, .10, 0)) if not wp else nrm(d[i] + g.normal(0, .22, 3) + V(0, -.35, 0)); up = nrm(V(0, 1, 0) * (.75 if not wp else .1) + out * .45 + g.normal(0, .45, 3)); C.append((P[i] - d[i] * g.uniform(0, .25) * size, e, up, g.uniform(.75, 1.15)))
        for i in np.nonzero(par == -1)[0]: r[i] *= 1.32
    else: T, r, C = conifer(g, H, R, B, o, kind); P = np.array(T.p); par = np.array(T.par)
    if len(C) > NC * 1.15: C = [C[i] for i in g.choice(len(C), NC, replace=False)]
    C = [C[i] for i in g.permutation(len(C))]; b = np.array([c[0] for c in C]); e = np.array([c[1] for c in C]); up = np.array([c[2] for c in C]); s = np.array([c[3] for c in C]) * size
    low = b[:, 1] + np.minimum(0, e[:, 1]) * s < .03; b[low, 1] += .15; side = nrm(np.cross(e, up)); n = nrm(np.cross(side, e)); mid = b + e * (s * .55)[:, None]
    vx = .42 if H > 4 else .16; lo = P.min(0) - 2; shape = np.ceil((P.max(0) + 2 - lo) / vx).astype(int); rho = np.zeros(shape); q = ((mid - lo) / vx).astype(int).clip(0, shape - 1); np.add.at(rho, tuple(q.T), s * s * .30 / vx ** 3); rho = gaussian_filter(rho, .8)
    D = nrm(np.array([[np.cos(a) * np.cos(t), np.sin(t), np.sin(a) * np.cos(t)] for t, m in ((-.35, 5), (.15, 6), (.6, 5), (1.1, 3), (1.57, 1)) for a in np.arange(m) * 6.283 / m + t])); W = np.maximum(D[:, 1] + .45, .1); W /= W.sum(); far = max(R * 1.6, 1.)
    def ao(p):
        o2 = np.zeros(len(p))
        for d2, w2 in zip(D, W):
            t = np.linspace(vx * .8, far, 14); x = (p[:, None] + d2 * t[None, :, None] - lo) / vx - .5; o2 += w2 * np.exp(-.62 * map_coordinates(rho, x.reshape(-1, 3).T, order=1).reshape(len(p), -1).sum(1) * (t[1] - t[0]))
        return o2
    A0, A1 = ao(b), ao(b + e * (s * .95)[:, None]); G = np.stack(np.gradient(gaussian_filter(rho, 2.2)), -1); gn = -nrm(np.stack([map_coordinates(G[..., i], ((mid - lo) / vx - .5).T, order=1) for i in range(3)], 1)); c0 = V(0, B + (H - B) * .42, 0); rad = nrm((mid - c0) / V(R, (H - B) * .6, R)); cn = nrm(gn * .55 + rad * .6 + V(0, .12, 0))
    if kind in ('spruce', 'cedar'): cn = nrm(nrm(V(1, 0, 1) * mid) + V(0, .42, 0) + gn * .25)
    cell = np.array(cells)[g.integers(0, len(cells), len(b))]
    # wood: one tapering polyline per limb, following the thickest child
    k = T.kids(); chains = []; stack = list(np.nonzero(par == -1)[0]); AO = ao(P) if len(P) else []
    while stack:
        i = stack.pop(); c = [par[i], i] if par[i] >= 0 else [i]
        while k[i]: ks = sorted(k[i], key=lambda z: -r[z]); stack += ks[1:]; i = ks[0]; c.append(i)
        rr = r[c].copy()
        if par[c[0]] >= 0 or par[c[min(1, len(c) - 1)]] == c[0] and len(c) > 1 and par[c[0]] != -1: rr[0] = min(rr[0], rr[1] * 1.15)
        keep = [0]                                                    # drop points a straight taper explains
        for q in range(1, len(c) - 1):
            a, z = P[c[keep[-1]]], P[c[q + 1]]; m = P[c[q]]; u = z - a; dev = np.linalg.norm(np.cross(u, m - a)) / max(np.linalg.norm(u), 1e-6)
            if dev > max(.012, rr[q] * .28) or np.linalg.norm(m - a) > max(1.1, H * .09): keep.append(q)
        keep.append(len(c) - 1); c = [c[q] for q in keep]; rr = rr[keep]
        if len(c) > 1: chains.append((c, rr))
    # a side limb starts on its parent's axis; order thick to thin so a prefix is the main structure
    chains.sort(key=lambda c: -c[1][:2].max()); return ix, b, e, n, s, cell, cn, A0, A1, [(P[c], rr, AO[c]) for c, rr in chains]
def pack(res):
    head = []; blob = b''
    for ix, b, e, n, s, cell, cn, A0, A1, ch in res:
        name, kind, H, R, B, cells, size, NC, bark, o = M[ix]; q = 1 / 1000. if H < 30 else 1 / 900.; i16 = lambda v: np.clip(np.round(v / q), -32767, 32767).astype('<i2').tobytes(); i8 = lambda v: np.clip(np.round(v * 127), -127, 127).astype('i1').tobytes(); u8 = lambda v: np.clip(np.round(v * 255), 0, 255).astype('u1').tobytes()
        reach = float(np.percentile(np.hypot(b[:, 0] + e[:, 0] * s, b[:, 2] + e[:, 2] * s), 96)); pts = np.concatenate([c[0] for c in ch]); rr = np.concatenate([c[1] for c in ch]); ao = np.concatenate([c[2] for c in ch]); ln = np.array([len(c[0]) for c in ch], '<u2'); top = float(max(pts[:, 1].max(), (b[:, 1] + np.maximum(0, e[:, 1]) * s).max()))
        head.append(dict(name=name, H=round(top, 3), R=round(reach, 3), B=B, bark=bark, n=len(b), size=size, chains=len(ln), pts=len(pts), con=int(kind != 'b'), at=len(blob)))
        z = i16(b) + i8(e) + i8(n) + i8(cn) + i16(s) + cell.astype('u1').tobytes() + u8(A0) + u8(A1); z += b'\0' * (-len(z) % 2) + ln.tobytes() + i16(pts) + np.clip(rr * 10000, 1, 65535).astype('<u2').tobytes() + u8(ao); blob += z + b'\0' * (-len(z) % 4)
    j = json.dumps(head, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); raw = np.uint32(len(j)).tobytes() + j + blob; z = gzip.compress(raw, 9, mtime=0); open(OUT, 'wb').write(z); print(round(len(raw) / 1e6, 2), 'MB raw', round(len(z) / 1e6, 2), 'MB')
    for h, r in zip(head, res): print(h['name'].ljust(14), 'H', h['H'], 'R', h['R'], 'cards', h['n'], 'chains', h['chains'], 'pts', h['pts'], 'ao', r[7].mean().round(2), np.percentile(r[8], [5, 50, 95]).round(2))
if __name__ == '__main__':
    with Pool(6) as p: pack(p.map(grow, range(len(M)), chunksize=1))
