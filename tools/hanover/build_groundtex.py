"""Extra ground scans (CC0, Poly Haven) and a drawn crack map.
apps/hanover/tex/g{i}c.webp colour, g{i}n.webp normal xy + height, gmeans.json (linear means); crack.webp: R hairline and block cracks, G tar-sealed cracks, B ravelled pits. One crack tile is 9 m."""
import io, json, numpy as np, requests, cv2
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from geo import APP
L = 'gravel_floor_02 ganges_river_pebbles withered_grass grass_ground aerial_asphalt_01 brown_mud raked_dirt sparse_grass'.split(); D = f'{APP}/tex'
def one(i):
    n = L[i]; f = requests.get(f'https://api.polyhaven.com/files/{n}', timeout=40).json(); g = lambda k: Image.open(io.BytesIO(requests.get(f[k]['1k']['jpg']['url'], timeout=60).content))
    c = g('Diffuse').convert('RGB').resize((1024, 1024)); no = np.asarray(g('nor_gl').convert('RGB').resize((1024, 1024))); h = np.asarray(g('Displacement').convert('L').resize((1024, 1024))).astype('f4'); lo, hi = np.percentile(h, [1, 99]); h = np.clip((h - lo) / max(hi - lo, 1), 0, 1) * 255
    c.save(f'{D}/g{i}c.webp', quality=82, method=6); Image.fromarray(np.dstack([no[..., 0], no[..., 1], h.astype('u1')])).save(f'{D}/g{i}n.webp', quality=84, method=6); a = np.asarray(c) / 255.
    return [round(float(v), 4) for v in np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).mean((0, 1))]
def cracks(N=2048, S=2):
    r = np.random.default_rng(5); n = N * S; K = n / 9.                                          # px per metre
    def blank(): return np.zeros((n, n), 'u1')
    def pl(im, P, w):
        q = np.round(np.array(P) * K * 16).astype('i4')
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): cv2.polylines(im, [q + [dx * n * 16, dy * n * 16]], 0, 255, max(1, int(round(w * K))), cv2.LINE_AA, 4)
    def walk(p, a, L, st=.05, wob=.28, pull=.08):
        a0 = a; P = [p]
        for _ in range(int(L / st)): a += r.normal(0, wob) + (a0 - a) * pull; p = p + st * np.array([np.cos(a), np.sin(a)]); P.append(p)
        return np.array(P)
    A, B = blank(), blank()
    for _ in range(16):                                     # wandering cracks with side branches
        P = walk(r.random(2) * 9, r.random() * 6.28, r.uniform(1.5, 6)); w = r.uniform(.004, .011); pl(A, P, w)
        for _ in range(r.integers(1, 5)): q = P[r.integers(len(P))]; pl(A, walk(q, r.random() * 6.28, r.uniform(.3, 1.4)), w * .6)
    pts = r.random((420, 2)) * 9; al = np.concatenate([pts + [i * 9, j * 9] for i in (-1, 0, 1) for j in (-1, 0, 1)]); from scipy.spatial import Voronoi, cKDTree     # alligator patches
    V = Voronoi(al); cen = r.random((9, 2)) * 9; rad = r.uniform(.5, 1.25, 9)
    for a, b in V.ridge_vertices:
        if a < 0 or b < 0: continue
        p, q = V.vertices[a], V.vertices[b]; m = (p + q) / 2
        if (m < -.5).any() or (m > 9.5).any(): continue
        d = np.abs(m - cen); d = np.minimum(d, 9 - d); f = (np.hypot(*d.T) / rad).min()
        if f > 1 or r.random() < f ** 3: continue
        t = np.linspace(0, 1, 7)[:, None]; n2 = np.array([-(q - p)[1], (q - p)[0]]); pl(A, p + (q - p) * t + n2 * np.r_[0, r.normal(0, .06, 5), 0][:, None], .007)
    for _ in range(9): pl(B, walk(r.random(2) * 9, r.choice([0, 1.57]) + r.normal(0, .25), r.uniform(2.5, 8), .06, .20, .10), r.uniform(.035, .06))
    B = cv2.GaussianBlur(B, (0, 0), 3, borderType=cv2.BORDER_WRAP) if False else B; w = np.random.default_rng(3).standard_normal((N, N)); f = np.fft.fftfreq(N) * N; k = np.hypot(f[:, None], f[None]); band = lambda a, b: (lambda q: q / q.std())(np.fft.ifft2(np.fft.fft2(w) * np.exp(-(k / b) ** 2) * (1 - np.exp(-(k / a) ** 2))).real)
    pit = np.clip((band(60, 260) + .7 * band(4, 14) - 2.0) * .8, 0, 1); dn = lambda a: cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
    B2 = dn(B).astype('f4') * np.clip(.9 + .12 * band(90, 500), .3, 1); Image.fromarray(np.dstack([dn(A), np.clip(B2, 0, 255).astype('u1'), (pit * 255).astype('u1')])).save(f'{D}/crack.webp', quality=88, method=6)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as p: json.dump(dict(names=L, mean=list(p.map(one, range(len(L))))), open(f'{D}/gmeans.json', 'w'))
    cracks()
