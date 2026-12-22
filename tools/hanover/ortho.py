"""Straight-on pictures of finished vehicles with a grid in metres, for reading off where things are: python ortho.py out.png rear|front name...   Also gives lamps.py the shape of the body from behind or in front."""
import sys, gzip, json, struct, os, numpy as np
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/cars')
def read(n): b = gzip.decompress(open(f'{C}/{n}.bin', 'rb').read()); k, = struct.unpack('<I', b[:4]); h = json.loads(b[4:4 + k]); nv = h['nv']; return h, np.frombuffer(b, 'u1', nv * 20, 4 + k).reshape(nv, 20).copy(), np.frombuffer(b, '<u4', offset=4 + k + nv * 20)
def cast(h, R, I, end, res=.005, lod=0, skip=()):      # nearest surface seen from behind (end 1) or in front (-1): depth z, triangle number, barycentrics; x to the right of the picture is +x from behind
    P = R[:, :6].copy().view('<i2').astype('f8') * h['s']; W, H = h['hi'][0] + .05, h['hi'][1] + .05; nx, ny = int(2 * W / res), int(H / res); D = np.full((ny, nx), -1e9); J = np.full((ny, nx), -1); B = np.zeros((ny, nx, 3), 'f4'); s = h['lods'][lod]; F = np.concatenate([I[a:a + c] for a, c in (s[0][:2], s[1][:2], s[2][:2])]).reshape(-1, 3); k = R[F[:, 0], 7] % 16; F = F[~((R[F[:, 0], 6] >= 100) & (R[F[:, 0], 6] < 119)) & ~np.isin(k, skip)]
    T = P[F]; X, Y, Z = (T[:, :, 0] + W) / res, (H - T[:, :, 1]) / res, T[:, :, 2] * end
    hit = (np.ceil(X.min(1)) <= X.max(1)) & (np.ceil(Y.min(1)) <= Y.max(1))      # most triangles of a detailed model fall between the samples
    for i in np.where(hit)[0]:
        x, y, z = X[i], Y[i], Z[i]; i0, i1, j0, j1 = max(int(np.ceil(x.min())), 0), min(int(x.max()), nx - 1), max(int(np.ceil(y.min())), 0), min(int(y.max()), ny - 1)
        if i1 < i0 or j1 < j0: continue
        d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1)); u = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / d; v = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / d; m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001); q = z[0] + u * (z[1] - z[0]) + v * (z[2] - z[0]); D_ = D[j0:j1 + 1, i0:i1 + 1]; m &= q > D_
        D_[m] = q[m]; J[j0:j1 + 1, i0:i1 + 1][m] = i; B[j0:j1 + 1, i0:i1 + 1][m] = np.stack([1 - u - v, u, v], 2)[m]
    return D * end, J, B, F, W, H, res
COL = {3: (90, 120, 150), 4: (255, 255, 160), 5: (255, 30, 30), 6: (255, 150, 0), 8: (255, 80, 255), 10: (190, 220, 230), 11: (240, 240, 255), 15: (255, 255, 255)}
if __name__ == '__main__':
    from PIL import Image, ImageDraw
    out, side, *names = sys.argv[1:]; end = 1 if side == 'rear' else -1; ims, HS = [], []; raw = os.environ.get('RAW')
    for n in names:
        h, R, I = read(n); D, J, B, F, W, H, res = cast(h, R, I, end, float(os.environ.get('RES', .004)), int(os.environ.get('LOD', 0)), [int(v) for v in os.environ.get('SKIP', '').split(',') if v]); v = R[F[J]]; c = (v[..., 12:15] * B[..., None]).sum(2); K = R[F[J][..., 0], 7]
        if h['tex']: tx = np.asarray(Image.open(f'{C}/{n}.webp').convert('RGBA')); uv = (v[..., 16:20].copy().view('<u2') * B[..., None]).sum(2) / 65535; t = tx[(uv[..., 1] * (tx.shape[0] - 1)).astype(int).clip(0, tx.shape[0] - 1), (uv[..., 0] * (tx.shape[1] - 1)).astype(int).clip(0, tx.shape[1] - 1)]; g = (K % 32) >= 16; c[g] = t[g][:, :3]
        for k, q in COL.items():
            if not (raw and k in (8,)): c[K % 16 == k] = np.array(q) * .8 + c[K % 16 == k] * .2
        c[(K % 32 == 1)] = 130; nz = np.abs((v[..., 10].astype('i1') * B[..., None][..., 0]).sum(2)) / 127 if False else np.abs((v[..., 8:11].copy().view('i1')[..., 2] * B).sum(2)) / 127; c = c * (.45 + .55 * nz[..., None]); c[J < 0] = 40; im = Image.fromarray(c.clip(0, 255).astype('u1')) if end > 0 else Image.fromarray(c.clip(0, 255).astype('u1')); d = ImageDraw.Draw(im)
        for q in np.arange(-15, 16) / 10:
            x = (q + W) / res
            if 0 <= x < im.width: d.line([x, 0, x, im.height], fill=(0, 255, 255) if round(q * 10) % 5 == 0 else (0, 110, 120)); d.text((x + 2, im.height - 12), f'{q:g}', fill=(255, 255, 0))
        for q in np.arange(0, 45) / 10:
            y = (H - q) / res
            if 0 <= y < im.height: d.line([0, y, im.width, y], fill=(0, 255, 255) if round(q * 10) % 5 == 0 else (0, 110, 120)); d.text((2, y - 11), f'{q:g}', fill=(255, 255, 0))
        d.text((im.width // 2 - 20, 4), n, fill=(255, 255, 255)); ims.append(im); HS.append(H)
    if os.environ.get('CROP'):
        a, b, c, e = map(float, os.environ['CROP'].split(',')); ims = [i.crop((int((a + (i.width * res) / 2) / res), int((H_ - e) / res), int((b + (i.width * res) / 2) / res), int((H_ - c) / res))) for i, H_ in zip(ims, HS)]
    cols = int(os.environ.get('COLS', 3)); w = max(i.width for i in ims); hh = [max(i.height for i in ims[r:r + cols]) for r in range(0, len(ims), cols)]; S = Image.new('RGB', (w * min(cols, len(ims)), sum(hh)))
    for i, im in enumerate(ims): S.paste(im, (i % cols * w, sum(hh[:i // cols])))
    S.save(out)
