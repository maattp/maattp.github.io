"""Where the gravestones of the cemeteries stand: small bright or dark specks on open lawn in the aerial photo, inside the outlines of OpenStreetMap. Writes data/graves.bin.
Rows are pulled straight (a speck in a photo of 1 m a pixel is only good to half a metre). No names, no numbers: only places. Cemeteries that are woods or houses today are left out, Formosa has its own (formosa-church.js).
  python build_graves.py [picture.jpg]      needs the survey folder (data.path)"""
import json, os, sys, struct, numpy as np, rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds
from scipy import ndimage as nd
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); R = open(HERE + '/data.path').read().strip() + '/raw/' if os.path.exists(HERE + '/data.path') else HERE + '/data/raw/'
OUT = HERE + '/../../apps/hanover/data/graves.bin'; E0, N0 = 497713, 4888721; T = Transformer.from_crs(4326, 2958, always_xy=True)
SKIP = {71554628, 116020539, 116024435, 116024709, 116632337, 116020983, 69278979, 228159197}
PHOTO = [R + f for f in ('orthotown.tif', 'east/town.tif', 'ortho1.tif', 'south/ortho.tif', 'east/ortho.tif', 'west/ortho.tif')]
def crop(fs, b, n):
    for f in fs:
        if not os.path.exists(f): continue
        d = rasterio.open(f); B = d.bounds
        if b[0] < B.left or b[2] > B.right or b[1] < B.bottom or b[3] > B.top: continue
        a = d.read(window=from_bounds(*b, d.transform), out_shape=(d.count, n, n), resampling=rasterio.enums.Resampling.bilinear).astype(float)
        if a.max() > 5: return a, d.res[0]
    return None, 1
seen, out, tiles = set(), [], []
for r in ('', 'east/', 'south/', 'west/'):
    e = json.load(open(R + r + 'osm.json')); e = e['elements'] if isinstance(e, dict) else e; N = {i['id']: i for i in e if i['type'] == 'node'}
    for w in e:
        t = w.get('tags', {})
        if w['id'] in seen or w['type'] != 'way' or (t.get('landuse') != 'cemetery' and t.get('amenity') != 'grave_yard'): continue
        seen.add(w['id'])
        if w['id'] in SKIP: continue
        q = np.array([T.transform(N[i]['lon'], N[i]['lat']) for i in w['nodes'] if i in N]) - [E0, N0]; q[:, 1] *= -1
        c = (q.min(0) + q.max(0)) / 2; h = (q.max(0) - q.min(0)).max() / 2 + 8; k = 4; n = int(2 * h * k); b = (E0 + c[0] - h, N0 - c[1] - h, E0 + c[0] + h, N0 - c[1] + h)
        a, res = crop(PHOTO, b, n); g = a[:3].mean(0); tall, _ = crop([R + s + 'ndsm.tif' for s in ('', 'south/', 'east/', 'west/')], b, n); tall = tall[0] / 100 if tall is not None else np.zeros((n, n))
        m = Image.new('L', (n, n)); ImageDraw.Draw(m).polygon([tuple((p - c + h) * k) for p in q], fill=1); m = nd.binary_erosion(np.array(m) > 0, iterations=int(3.2 * k)); lawn = m & ~nd.binary_dilation(tall > 2.2, iterations=int(1.2 * k))
        s = nd.gaussian_filter(g, .3 * k if res < .5 else .45 * k); base = nd.median_filter(s[::2, ::2], size=int(3.5 * k) | 1); base = np.kron(base, np.ones((2, 2)))[:n, :n]; base = np.pad(base, ((0, n - base.shape[0]), (0, n - base.shape[1])), 'edge'); d = s - base
        # drives are pale bands wider than a stone, the shade of trees is a dark patch: neither has stones
        big = nd.gaussian_filter(g, .9 * k); far = np.kron(nd.median_filter(big[::4, ::4], size=15), np.ones((4, 4))); far = np.pad(far, ((0, max(0, n - far.shape[0])), (0, max(0, n - far.shape[1]))), 'edge')[:n, :n]; e = big - far; lab, _ = nd.label(e > 13); size = np.bincount(lab.ravel()); size[0] = 0; dim, _ = nd.label(e < -16); ds = np.bincount(dim.ravel()); ds[0] = 0
        lawn &= ~nd.binary_dilation((size[lab] > 26 * k * k) | (ds[dim] > 14 * k * k), iterations=k)
        wide = nd.gaussian_filter(np.abs(d) * 1., 5 * k)       # drives and wood edges: a lot of contrast all round
        lim = 13 if res < .5 else 11; v = np.where(d > 0, d, -d * .8); peak = (v == nd.maximum_filter(v, size=int((1.5 if res < .5 else 2) * k) | 1)) & (v > np.maximum(lim, wide * 2.2)) & lawn
        z, x = np.nonzero(peak); P = np.stack([x / k - h, z / k - h], 1); bright = d[z, x] > 0
        # the way of the rows: the side of the plot that runs nearest north and south
        S = np.diff(np.vstack([q, q[:1]]), axis=0); A = np.arctan2(S[:, 0], S[:, 1]); A = (A + np.pi / 2) % np.pi - np.pi / 2; L = np.hypot(*S.T); near = np.abs(A) < .9; ang = A[near][np.argmax(L[near])] if near.any() else 0; u = np.array([np.cos(ang), -np.sin(ang)]); o = np.array([np.sin(ang), np.cos(ang)])
        U, V = P @ u, P @ o
        for _ in range(4):
            W = [U[(np.abs(U - U[i]) < 1.1) & (np.abs(V - V[i]) < 14)].mean() for i in range(len(U))]; U = np.array(W) if len(U) else U
        P = c + np.outer(U, u) + np.outer(V, o); keep = []
        for i in np.argsort(-v[z, x]):
            if all(np.hypot(*(P[i] - P[j])) > 1.25 for j in keep): keep.append(i)
        out.append((c, ang, [(P[i], bool(bright[i])) for i in keep])); print(w['id'], np.round(c), 'res', round(res, 2), 'angle', round(np.degrees(ang), 1), 'stones', len(keep))
        im = Image.fromarray(np.clip(np.moveaxis(a[:3], 0, 2), 0, 255).astype('u1')); D = ImageDraw.Draw(im)
        for i in keep: X, Z = (P[i] - c + h) * k; D.ellipse([X - 2, Z - 2, X + 2, Z + 2], outline=(255, 60, 60) if bright[i] else (60, 160, 255))
        im = im.resize((440, 440)); ImageDraw.Draw(im).text((4, 4), f'{w["id"]} {len(keep)}', fill=(255, 255, 0)); tiles.append(im)
# per cemetery: x, z (int32, cm), angle (int16, 1/10000), count (uint16); then the stones as int16 pairs in cm*2 from its middle, the lowest bit of x tells a pale stone
with open(OUT, 'wb') as f:
    f.write(struct.pack('<I', len(out)))
    for c, ang, L in out: f.write(struct.pack('<iihH', round(c[0] * 100), round(c[1] * 100), round(ang * 1e4), len(L)))
    for c, ang, L in out:
        for p, w in L: x, z = np.round((p - c) * 50).astype(int); f.write(struct.pack('<hh', x // 2 * 2 + int(w), z))
print(sum(len(o[2]) for o in out), 'stones', os.path.getsize(OUT), 'bytes')
if len(sys.argv) > 1:
    im = Image.new('RGB', (440 * 5, 440 * -(-len(tiles) // 5))); [im.paste(t, (i % 5 * 440, i // 5 * 440)) for i, t in enumerate(tiles)]; im.save(sys.argv[1], quality=88)
