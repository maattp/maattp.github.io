"""Fails when a road vehicle lacks a working lamp: python lampcheck.py [name...]   What is seen from straight behind and in front, per side and level of detail, in cm2: tail and brake, signal, reverse, head"""
import sys, glob, os, numpy as np
from PIL import Image
from ortho import read, cast, C
NEED = dict(tail=30, signal=8, reverse=10, head=30, front=8); ONE = dict(harley=('tail', 'head'), quad=('tail',), sportquad=('tail',))      # lamps these have only one of; they have no reverse lamps
SMALL = dict(harley=dict(signal=2, front=0)); SKIP = {'harley': ('reverse',), 'quad': ('reverse', 'signal', 'front'), 'sportquad': ('reverse', 'signal', 'front'), 'sxs': ('reverse', 'signal', 'front')}; all_ = sorted(os.path.basename(p)[:-4] for p in glob.glob(C + '/*.bin'))
def check(n):
    bad = 0
    h, R, I = read(n)
    if h.get('prop'): return 0, ''
    row = []; tx = h['tex'] and np.asarray(Image.open(f'{C}/{n}.webp').convert('RGB'), 'f4') / 255
    for l in range(3):
        got = {}
        for end in (1, -1):
            D, J, B, F, W, H, res = cast(h, R, I, end, .006, l, (10,)); on = J >= 0; v = R[F[J[on]]]; b = B[on][..., None]; a = res * res * 1e4; k = v[:, 0, 7] % 32; pic = k >= 16; k = k % 16; x = np.nonzero(on)[1] * res - W; col = v[:, 0, 12:15] / 255.; mz = (h['lo'][2] + h['hi'][2]) / 2; z = D[on]
            if tx is not None and pic.any(): uv = (v[..., 16:20].copy().view('<u2') * b).sum(1) / 65535; hh, ww = tx.shape[:2]; col[pic] = tx[(uv[pic, 1] * (hh - 1)).astype(int).clip(0, hh - 1), (uv[pic, 0] * (ww - 1)).astype(int).clip(0, ww - 1)]
            c = col ** 2.2; r, g, bl = c.T; mx = c.max(1); red = (g < r * .3) & (r > .02); amb = (bl < r * .42) & (r > .05) & ~red; wh = ~red & ~amb & (mx > .1); there = (z - mz) * end > 0; o = k == 8; rb = (k == 6) & ~pic & (g < r * .12)
            q = dict(tail=(k == 5) & (~pic | (r > .03)) & ~((v[:, 0, 11] > 230)) | rb | o & red, signal=(k == 6) & (~pic | (mx > .03)) | o & amb, reverse=(k == 15) | o & wh, high=(k == 5) & (v[:, 0, 11] > 230)) if end > 0 else dict(head=(k == 4) | o & wh, front=(k == 6) | o & amb)
            if end < 0: L = cast(h, R, I, end, .006, l); m = L[1] >= 0; w = np.zeros(J.shape, bool); w[m] = R[L[3][L[1][m]][:, 0], 7] % 16 == 10; q['head'] = q['head'] | w[on]
            for t, s in q.items(): s = s if t in ('front', 'high') or t == 'signal' and n != 'harley' else s & there; got[t] = [round((s & (x < 0)).sum() * a), round((s & (x > 0)).sum() * a)] if t != 'high' and t not in ONE.get(n, ()) else [round(s.sum() * a)]
        f = [t for t, w in NEED.items() if t not in SKIP.get(n, ()) and min(got[t]) < SMALL.get(n, {}).get(t, w)]; bad += len(f); row.append(' '.join(f'{t} ' + '/'.join(map(str, v)) for t, v in got.items()) + (f'   MISSING {", ".join(f)}' if f else ''))
    return bad, '\n'.join([n, *[f'   {l} {q}' for l, q in enumerate(row)]])
if __name__ == '__main__':
    from multiprocessing import Pool
    L = sorted(sys.argv[1:] or all_, key=lambda n: -os.path.getsize(f'{C}/{n}.bin'))      # the slow ones first
    with Pool(min(2, len(L))) as p: out = dict(zip(L, p.map(check, L, 1)))
    bad = sum(b for b, _ in out.values()); print('\n'.join(t for n in sorted(out) if (t := out[n][1]))); print('lamps missing:', bad); sys.exit(bad > 0)
