# For the battle maps, which look the same from either end: everything is placed twice, the second time turned half a circle round the middle of W_ x D_ metres.
RUST, TEAL, SAND = np.array((1.25, .86, .66)), np.array((.72, 1.02, 1.08)), np.array((1.12, 1.02, .88)); OP = dict(N='S', S='N', E='W', W='E', T='T', B='B')
def both(f):
    for k in (0, 1): f(k)
def R4(k, x0, z0, x1, z1): return (W_-x1, D_-z1, W_-x0, D_-z0) if k else (x0, z0, x1, z1)
def bx2(x0, y0, z0, x1, y1, z1, mat, tint=W1, tint2=None, faces='NSEWT', **kw):
    for k in (0, 1): a, b, c, d = R4(k, x0, z0, x1, z1); box(0, a, y0, b, c, y1, d, mat, tint2 if k and tint2 is not None else tint, faces=''.join(OP[f] for f in faces) if k else faces, **kw)
def face2(mat, o, n, ul, vl, tint=W1, tint2=None, **kw):
    for k in (0, 1): surf(0, mat, (W_-o[0], o[1], D_-o[2]) if k else o, (-n[0], n[1], -n[2]) if k else n, ul, vl, tint2 if k and tint2 is not None else tint, **kw)
def deck(x0, z0, x1, z1, y, mat, tint=W1, thick=.3, under=None, utint=W1, grid=GRID):
    surf(0, mat, (x0-.02, y, z0-.02), (0, 1, 0), x1-x0+.04, z1-z0+.04, tint, grid=grid); solid(x0-.01, y-thick, z0-.01, x1+.01, y, z1+.01, True)
    if under: surf(0, under, (x1, y-thick, z0), (0, -1, 0), x1-x0, z1-z0, utint, grid=grid)
def deck2(x0, z0, x1, z1, *a, tint2=None, **kw):
    for k in (0, 1): r = R4(k, x0, z0, x1, z1); kk = dict(kw); kk['tint'] = tint2 if k and tint2 is not None else kw.get('tint', W1); deck(*r, *a, **kk)
def stairs2(x0, z0, x1, z1, y0, y1, axis, up, side, n, mat='planks', tint=W1):
    for k in (0, 1): stairs(0, *R4(k, x0, z0, x1, z1), y0, y1, axis, -up if k else up, mat, tuple(-s for s in side) if k else side, n, tint)
def rail2(axis, p, a0, a1, y, col=(1.5, 1.1, .4)):
    for k in (0, 1): L = D_ if axis == 'z' else W_; M_ = W_ if axis == 'z' else D_; rail(0, axis, L-p if k else p, M_-a1 if k else a0, M_-a0 if k else a1, y, col, step=3.2)
def lamp2(x, y, z, c, r, c2=None):
    for k in (0, 1): X, Z = (W_-x, D_-z) if k else (x, z); lamp(X, y, Z, c2 if k and c2 else c, r); cyl(0, X, Z, y-.05, y+.16, .26, 'solid', (.35, .42, .36), 8, True, False, .08)
def cyl2(x, z, *a, **kw):
    for k in (0, 1): cyl(0, *((W_-x, D_-z) if k else (x, z)), *a, **kw)
