"""Little modelling kit: coloured triangles from boxes, lathes and ellipsoids, a software renderer to look at them, and the mesh file writer.
Lengths are tiles (1 tile = one counter). x right, y up, z towards the camera. Models face +z."""
import math, struct
import numpy as np
from meshlib import Part, Blob
LOD = [1.]                                         # below 1: round things get fewer sides (what moves about in the kitchen is a few pixels high)
U = 128.0                                          # vertex units per tile

def rot(x=0, y=0, z=0):
    cx, sx, cy, sy, cz, sz = (f(v) for v in (x, y, z) for f in (math.cos, math.sin))
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])@np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])

class M:
    """t: list of (3 positions, 3 normals, 3 colours, part, 3 uvs). Colours are 0..255 triples or names resolved later by a theme."""
    def __init__(s): s.t = []
    def tri(s, p, n, c, part=0, uv=((0, 0),)*3): s.t.append(([np.array(q, float) for q in p], [np.array(q, float) for q in n], list(c), part, uv)); return s
    def add(s, o, at=(0, 0, 0), R=None, k=1.):
        R = np.eye(3) if R is None else R; k = np.array(k if np.ndim(k) else (k,)*3, float)
        for p, n, c, part, uv in o.t:
            nn = [R@(q/k) for q in n]; s.t.append(([R@(q*k)+np.array(at) for q in p], [q/max(1e-9, np.linalg.norm(q)) for q in nn], c, part, uv))
        return s
    def face(s, q, c, part=0):                     # flat convex polygon, counter-clockwise from outside
        q = [np.array(v, float) for v in q]; n = np.cross(q[1]-q[0], q[2]-q[0]); n = n/max(1e-9, np.linalg.norm(n)); c = c if isinstance(c, list) else [c]*len(q)
        for i in range(1, len(q)-1): s.tri((q[0], q[i], q[i+1]), (n, n, n), (c[0], c[i], c[i+1]), part)
        return s
    def box(s, a, b, c, top=None, skip='', part=0, inset=0.):       # skip: faces left out, of 'xXyYzZ' (capitals: the positive side). inset: how much smaller the top is
        x0, y0, z0 = a; x1, y1, z1 = b; i = inset; L = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]; H = [(x0+i, y1, z0+i), (x1-i, y1, z0+i), (x1-i, y1, z1-i), (x0+i, y1, z1-i)]; top = top or c
        F = {'Y': ([H[3], H[2], H[1], H[0]], top), 'Z': ([L[3], L[2], H[2], H[3]], c), 'z': ([L[1], L[0], H[0], H[1]], c), 'X': ([L[2], L[1], H[1], H[2]], c), 'x': ([L[0], L[3], H[3], H[0]], c), 'y': ([L[0], L[1], L[2], L[3]], c)}
        for k, (q, col) in F.items():
            if k not in skip: s.face(q, col, part)
        return s
    def lathe(s, prof, n, c=None, smooth=False, part=0, phase=0., sx=1., sz=1., arc=None):     # prof: (radius, height[, colour]) from bottom to top, outside facing out
        n = n if arc else min(n, max(4, round(n*LOD[0])))
        A = [phase+2*math.pi*i/n for i in range(n+1)] if arc is None else [arc[0]+(arc[1]-arc[0])*i/n for i in range(n+1)]
        seg = [(prof[i], prof[i+1]) for i in range(len(prof)-1)]; N = []
        for a, b in seg: d = np.array((b[1]-a[1], -(b[0]-a[0]))); N.append(d/max(1e-9, np.linalg.norm(d)))
        for k, (a, b) in enumerate(seg):
            na = nb = N[k]
            if smooth:
                na = N[k] if k == 0 else N[k]+N[k-1]; nb = N[k] if k == len(seg)-1 else N[k]+N[k+1]
            ca = a[2] if len(a) > 2 else c; cb = b[2] if len(b) > 2 else c
            if not smooth and len(b) > 2: ca = cb
            P = lambda r, y, t: (math.sin(t)*r*sx, y, math.cos(t)*r*sz)
            V = lambda m, t: (math.sin(t)*m[0]/sx, m[1], math.cos(t)*m[0]/sz)
            for i in range(n):
                t, u = A[i], A[i+1]; q = [P(a[0], a[1], t), P(a[0], a[1], u), P(b[0], b[1], u), P(b[0], b[1], t)]; m = [V(na, t), V(na, u), V(nb, u), V(nb, t)]; m = [np.array(v)/max(1e-9, np.linalg.norm(v)) for v in m]
                if a[0] > 1e-6: s.tri((q[0], q[1], q[2]), (m[0], m[1], m[2]), (ca, ca, cb), part)
                if b[0] > 1e-6: s.tri((q[0], q[2], q[3]), (m[0], m[2], m[3]), (ca, cb, cb), part)
        return s
    def ball(s, at, r, n, rings, c, part=0, lo=-90, hi=90, R=None):        # ellipsoid; lo..hi: latitudes kept. c may be a function of height -1..1
        r = np.array(r if np.ndim(r) else (r,)*3, float); o = M(); pr = []; rings = min(rings, max(2, round(rings*LOD[0])))
        for i in range(rings+1): a = math.radians(lo+(hi-lo)*i/rings); y = math.sin(a); x = max(0, math.cos(a)) if abs(math.cos(a)) > 1e-6 else 0; pr.append((x, y, c(y) if callable(c) else c))
        o.lathe(pr, n, smooth=True, part=part); return s.add(ellip(o), at, R, r)
    def paint(s, f): s.t = [(p, n, [f(q, cc) for q, cc in zip(p, c)], part, uv) for p, n, c, part, uv in s.t]; return s
    def part(s, k): s.t = [(p, n, c, k, uv) for p, n, c, _, uv in s.t]; return s

def ellip(o):      # a unit sphere's normals are its positions
    o.t = [(p, [q/max(1e-9, np.linalg.norm(q)) for q in p], c, part, uv) for p, n, c, part, uv in o.t]; return o

def col(c, k=1.): return tuple(min(255., max(0., v*k)) for v in c[:3])
def hexc(h): return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def write(path, m, nparts=None):
    """File for mesh_load(): parts in order, normals kept for the lights, colours in the vertices."""
    n = nparts or max(t[3] for t in m.t)+1; parts = [Part(i) for i in range(n)]
    for p, nn, c, k, uv in m.t: P = parts[k]; P.tri(*[P.v(q*U, uu, (*cc[:3], cc[3] if len(cc) > 3 else 255), nv) for q, nv, cc, uu in zip(p, nn, c, uv)])
    b = Blob(); tab = [b.part(p) for p in parts]; h = 16+8*n; h += -h % 16
    d = struct.pack('>4sIII', b'MSH1', n, h, sum(len(p.tris) for p in parts))+b''.join(struct.pack('>HHI', *t) for t in tab)
    open(path, 'wb').write(d.ljust(h, b'\0')+bytes(b.data)); return b.tris

LIGHT = np.array((-.42, .80, .43)); LIGHT = LIGHT/np.linalg.norm(LIGHT); AMB, DIR = .56, .52
def render(ms, w, h, eye, at, fov, ss=3, asp=None, bg=None, outline=0, lit=True, tint=(255, 255, 255)):
    """Software picture of [(M, position, rotation, scale)] -> RGBA array h x w. fov: vertical, degrees"""
    W, H = w*ss, h*ss; eye, at = np.array(eye, float), np.array(at, float); f = at-eye; f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); k = 1/math.tan(math.radians(fov/2)); asp = asp or w/h
    Z = np.full((H, W), 1e9); C = np.zeros((H, W, 4))
    if bg is not None: C[:] = (*bg, 255)
    for m, pos, R, sc in ms:
        o = M().add(m, pos, R, sc)
        for p, n, c, part, _ in o.t:
            q = [v-eye for v in p]; z = np.array([v@f for v in q])
            if z.min() < .05: continue
            x = np.array([(v@r)/d*k/asp*.5+.5 for v, d in zip(q, z)])*W; y = np.array([.5-(v@u)/d*k*.5 for v, d in zip(q, z)])*H
            A = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
            if A >= -1e-6: continue
            x0, x1, y0, y1 = max(0, int(x.min())), min(W, int(x.max())+2), max(0, int(y.min())), min(H, int(y.max())+2)
            if x0 >= x1 or y0 >= y1: continue
            X, Y = np.meshgrid(np.arange(x0, x1)+.5, np.arange(y0, y1)+.5); b1 = ((X-x[0])*(y[2]-y[0])-(x[2]-x[0])*(Y-y[0]))/A; b2 = ((x[1]-x[0])*(Y-y[0])-(X-x[0])*(y[1]-y[0]))/A; b0 = 1-b1-b2
            zz = b0*z[0]+b1*z[1]+b2*z[2]; ok = (b0 >= 0) & (b1 >= 0) & (b2 >= 0) & (zz < Z[y0:y1, x0:x1])
            if not ok.any(): continue
            cc = [np.array(ci[:3], float)*(min(1.3, AMB+DIR*max(0, nn@LIGHT)) if lit else 1)*(np.array(tint)/255 if part == 1 else 1) for ci, nn in zip(c, n)]; px = b0[..., None]*cc[0]+b1[..., None]*cc[1]+b2[..., None]*cc[2]
            Z[y0:y1, x0:x1][ok] = zz[ok]; S = C[y0:y1, x0:x1]; S[ok] = np.concatenate([np.clip(px[ok], 0, 255), np.full((ok.sum(), 1), 255)], 1)
    a = C[..., 3:]/255; P = (C[..., :3]*a).reshape(h, ss, w, ss, 3).sum((1, 3)); A = a.reshape(h, ss, w, ss, 1).sum((1, 3)); out = np.concatenate([P/np.maximum(A, 1e-6), A/ss/ss*255], 2)
    return out
