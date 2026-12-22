from props import *; import cv2; from pose import *; import pose, show
pieces.c = props(); B['d'] = D; al = CL.all_clips(); show.COL['coat'] = (.35, .2, .08); show.COL['dark'] = (.03, .03, .03); show.COL['mower'] = (.5, .03, .02); show.COL['bagp'] = (.6, .6, .55); I = []
CL.J = D.J
a = al['dwalk'][0]; I.append(np.concatenate([raster(*posed(['dog'], a, f, 0, 'd'), rot('y', 60), (0, .4, 0), 330, 440, 360) for f in range(0, 32, 6)], 1))
r = []
for n in ('mower', 'm_brollyl', 'm_bagl', 'm_pack', 'm_cupl', 'dog'):
    P, N, C, T = [], [], [], []
    parts = pieces.c[n]; k = 0
    for q in parts: p, t = simplify(*mesh(q[1], *q[2], q[3]), q[4][0]); g = grad(q[1], p); P.append(p); N.append(g); T.append(t + k); k += len(p); C.append(np.zeros_like(p) + np.array(show.COL.get(q[5], (.4, .1, .1)), F))
    P = np.concatenate(P); c = (P.max(0) + P.min(0)) / 2; r.append(raster(P, *map(np.concatenate, (N, C, T)), rot('x', 15) @ rot('y', 35), c, 380 / np.ptp(P, 0).max(), 440, 420))
I.append(np.concatenate(r, 1)); cv2.imwrite('../shots-people/dog.png', (np.concatenate(I, 0)[..., ::-1] * 255).astype(np.uint8))
