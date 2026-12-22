"""strip of poses: pose.py out clip pieces [yaw]"""
import sys, cv2
from show import *; import clips
def posed(names, a, fr, lv, base):
    b = B[base]; clips.J = b.J; o = []; n = 0; PO = pieces.c if hasattr(pieces, 'c') else pieces.__dict__.setdefault('c', pieces()); R, Pj = clips.fk([q for q in a[fr, :19].astype(float)], a[fr, 19, :3] * b.k); M = np.array([[clips.qr(r, e) for e in np.eye(3)] for r in R])
    for q in names:
        for part in PO[q]:
            nm, f, bb, h, tr, mat, w = part[:7]; key = (q, nm, lv)
            if key not in CA: p, t = simplify(*mesh(f, *bb, h), tr[lv]); CA[key] = (p, t, grad(f, p, h * .6), *w(p))
            p, t, g, A, B_, W = CA[key]; W = W[:, None]; P2 = 0; N2_ = 0
            for I, w_ in ((A, 1 - W), (B_, W)): P2 = P2 + w_ * (np.einsum('ni,nij->nj', p - b.J[I], M[I]) + np.array(Pj)[I]); N2_ = N2_ + w_ * np.einsum('ni,nij->nj', g, M[I])
            o.append((P2, N2_ / np.linalg.norm(N2_, axis=1, keepdims=True), np.zeros_like(p) + np.array(COL.get(mat, (.52, .30, .20)), F), t + n)); n += len(p)
    return map(np.concatenate, zip(*o))
CA = {}
if __name__ == '__main__':
    out, names, ps, yaw, lv = sys.argv[1:6]; AL = clips.all_clips(); I = []; ps = ps.split(',')
    for name in names.split(','):
        a, st = AL[name]; r = []
        for fr in (range(0, 32, 4) if st else (0, 8, 16)): r.append(raster(*posed(ps, a, fr, int(lv), ps[0][0]), rot('y', float(yaw)), (0, .88, 0), 300, 250 if st else 300, 580))
        I.append(np.concatenate(r, 1))
    w = max(i.shape[1] for i in I); cv2.imwrite(f'../shots-people/{out}.png', (np.concatenate([np.pad(i, ((0, 0), (0, w - i.shape[1]), (0, 0)), constant_values=.7) for i in I], 0)[..., ::-1] * 255).astype(np.uint8))
