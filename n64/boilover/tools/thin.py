"""Fewer triangles for the same picture. The camera never moves, so what it can never see is left out of the kitchen for good, and flat things side by side become one.
Only merged along x: with this camera such seams are exactly level on screen, so a long edge against short ones leaves no cracks."""
import math
import numpy as np

def quads(t):           # two triangles in a row that came from one flat four-sided face
    out = []; i = 0
    while i < len(t):
        if i+1 < len(t):
            a, b = t[i], t[i+1]
            if a[3] == b[3] and all(np.allclose(x, y) for x, y in ((a[0][0], b[0][0]), (a[0][2], b[0][1]), (a[2][0], b[2][0]), (a[2][2], b[2][1]))) and abs(np.cross(a[0][1]-a[0][0], a[0][2]-a[0][0])@(b[0][2]-b[0][0])) < 1e-6:
                out.append(([a[0][0], a[0][1], a[0][2], b[0][2]], a[1][:1]*4, [np.array(c, float)[:3] for c in (a[2][0], a[2][1], a[2][2], b[2][2])], a[3], [*a[4], b[4][2]])); i += 2; continue
        out.append(t[i]); i += 1
    return out
def split(q):
    out = []
    for p, n, c, k, uv in q:
        if len(p) == 3: out.append((p, n, c, k, uv))
        else: out += [([p[i] for i in T], [n[i] for i in T], [c[i] for i in T], k, [uv[i] for i in T]) for T in ((0, 1, 2), (0, 2, 3))]
    return out

def merge(t, longest=7.):       # quads that are rectangles with two edges along x, same colours left and right
    Q = quads(t); rest = []; G = {}
    for q in Q:
        ok = False
        if len(q[0]) == 4:
            for r in range(4):
                p = [q[0][(i+r) % 4] for i in range(4)]; c = [q[2][(i+r) % 4] for i in range(4)]
                if p[1][0] > p[0][0]+1e-6 and abs(p[0][1]-p[1][1])+abs(p[0][2]-p[1][2])+abs(p[3][1]-p[2][1])+abs(p[3][2]-p[2][2])+abs(p[3][0]-p[0][0])+abs(p[2][0]-p[1][0]) < 1e-6 and abs(c[0]-c[1]).max() < 2 and abs(c[2]-c[3]).max() < 2:
                    key = (q[3], *(round(float(v), 4) for v in (*p[0][1:], *p[3][1:])), *(int(round(float(v)/3)) for v in (*c[0], *c[3]))); G.setdefault(key, []).append((float(p[0][0]), float(p[1][0]), p, c, q)); ok = True; break
        if not ok: rest.append(q)
    for k, L in G.items():
        L.sort(key=lambda a: a[0]); i = 0
        while i < len(L):
            j = i
            while j+1 < len(L) and abs(L[j+1][0]-L[j][1]) < 1e-4 and L[j+1][1]-L[i][0] < longest: j += 1
            a, b = L[i], L[j]; rest.append(([a[2][0], b[2][1], b[2][2], a[2][3]], [a[4][1][0]]*4, [a[3][0], b[3][1], b[3][2], a[3][3]], a[4][3], a[4][4])); i = j+1
    return split(rest)

def floor(cells, shade, tint):       # cells: {(x, z)}. -> quads (4 points, 4 brightnesses). Rows are cut in two where a shadow runs through them
    out = []; zs = sorted({z for _, z in cells})
    for z in zs:
        xs = sorted(x for x, zz in cells if zz == z); i = 0
        while i < len(xs):
            j = i
            while j+1 < len(xs) and xs[j+1] == xs[j]+1 and tint(xs[j+1], z) == tint(xs[i], z): j += 1
            X = [xs[i]-.5+.5*k for k in range((j-i+1)*2+1)]; S = [[255*shade((x, 0, zz), 0) for x in X] for zz in (z-.5, z, z+.5)]
            rows = [0, 2] if max(abs(S[1][k]-(S[0][k]+S[2][k])/2) for k in range(len(X))) < 9 else [0, 1, 2]
            def bad(a, b): return any(abs(S[r][k]-(S[r][a]+(S[r][b]-S[r][a])*(k-a)/(b-a))) > 7 for r in rows for k in range(a+1, b))
            a = 0
            while a < len(X)-1:
                b = a+1
                while b+1 < len(X) and not bad(a, b+1) and b+1-a <= 12: b += 1
                for r, s in zip(rows, rows[1:]): out.append(([(X[a], 0, z-.5+s*.5), (X[b], 0, z-.5+s*.5), (X[b], 0, z-.5+r*.5), (X[a], 0, z-.5+r*.5)], [S[s][a], S[s][b], S[r][b], S[r][a]]))
                a = b
            i = j+1
    return out

def seen(groups, eye, at, fov, moves, W=1280, H=960):
    """groups: triangle lists. moves: for every group the (x, z) offsets to try, the same number for all. -> for every group, which triangles show at least one sample"""
    eye, at = np.array(eye, float), np.array(at, float); f = at-eye; f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); k = 1/math.tan(math.radians(fov/2)); asp = 16/9; keep = [np.zeros(len(g), bool) for g in groups]
    for m in range(max(len(v) for v in moves)):
        Z = np.full((H, W), 1e9); I = np.full((H, W), -1, int); base = 0; ids = []
        for gi, g in enumerate(groups):
            o = np.array((moves[gi][m % len(moves[gi])][0], 0, moves[gi][m % len(moves[gi])][1])); ids.append(base)
            for ti, (p, *_) in enumerate(g):
                q = [v+o-eye for v in map(np.asarray, p)]; z = np.array([v@f for v in q]); x = np.array([(v@r)/d*k/asp*.5+.5 for v, d in zip(q, z)])*W; y = np.array([.5-(v@u)/d*k*.5 for v, d in zip(q, z)])*H
                A = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
                if A >= -1e-6: continue
                x0, x1, y0, y1 = max(0, int(x.min())), min(W, int(x.max())+2), max(0, int(y.min())), min(H, int(y.max())+2)
                if x0 >= x1 or y0 >= y1: continue
                X, Y = np.meshgrid(np.arange(x0, x1)+.5, np.arange(y0, y1)+.5); b1 = ((X-x[0])*(y[2]-y[0])-(x[2]-x[0])*(Y-y[0]))/A; b2 = ((x[1]-x[0])*(Y-y[0])-(X-x[0])*(y[1]-y[0]))/A; b0 = 1-b1-b2
                iz = b0/z[0]+b1/z[1]+b2/z[2]; zz = 1/np.maximum(iz, 1e-9); ok = (b0 >= -.001) & (b1 >= -.001) & (b2 >= -.001) & (zz < Z[y0:y1, x0:x1]-1e-4); Z[y0:y1, x0:x1][ok] = zz[ok]; I[y0:y1, x0:x1][ok] = base+ti
            base += len(g)
        n = np.bincount(I[I >= 0], minlength=base)
        for gi, g in enumerate(groups): keep[gi] |= n[ids[gi]:ids[gi]+len(g)] > 0
    return keep
