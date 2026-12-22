import sys, cv2, time
from parts import *
import head as HD
COL = dict(skin=(.52, .30, .20), tee=(.32, .07, .06), shirt=(.12, .22, .34), hoodie=(.16, .17, .19), blouse=(.60, .52, .30), dress=(.07, .20, .28), cardi=(.35, .33, .30), inner=(.7, .7, .68), jeans=(.045, .075, .15), shorts=(.36, .28, .18), hair=(.07, .04, .022), cap=(.04, .08, .05), straw=(.6, .48, .28), glass=(.01, .01, .01), shoe=(.10, .10, .11), boot=(.18, .10, .05), flat=(.05, .04, .04), sole=(.6, .6, .58), soleb=(.05, .04, .03))
def build(names, lv=0, cache={}):
    P, N, C, T, n = [], [], [], [], 0; PO = pieces.c if hasattr(pieces, 'c') else pieces.__dict__.setdefault('c', pieces())
    for q in names:
        for part in PO[q]:
            nm, f, bb, h, tr, mat, w = part[:7]; key = q + nm
            if key not in cache: cache[key] = mesh(f, *bb, h)
            p, t = simplify(*cache[key], tr[lv]); g = grad(f, p, h * .6); c = np.zeros_like(p) + np.array(COL.get(mat.split("_")[0], (.52, .30, .20)), F)
            if mat[:4] == 'face': b = B[q[0]]; l = (p - b.hc) / b.hs; h = HD.HEADS[mat[5:]]; c = HD.tint(h, l[:, 0], l[:, 1]); r = (sm(.1, .4, g[:, 2]) * sm(0, .02, l[:, 2]))[:, None]; c = c * r + np.array((.50, .29, .19)) * (1 - r)
            P.append(p); N.append(g); C.append(c); T.append(t + n); n += len(p); print(q, nm, len(cache[key][1]), len(t), end=' | ')
    print(); return map(np.concatenate, (P, N, C, T))
if __name__ == '__main__':
    out, lv, *sets = sys.argv[1:]; I = []
    for s in sets:
        P, N, C, T = build(s.split(','), int(lv)); H = P[:, 1].max()
        I.append(np.concatenate([raster(P, N, C, T, rot('y', y), (0, .92, 0), 460, 440, 900) for y in (0, 40, 180)], 1))
    cv2.imwrite(f'../shots-people/{out}.png', (np.concatenate(I, 1 if len(I) < 3 else 0)[..., ::-1] * 255).astype(np.uint8))
