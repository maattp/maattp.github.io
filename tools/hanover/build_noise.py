# Tileable 128^3 cloud volume (R: billowy shape, G: fine worley erosion) and the packed river/pond surface.
from datadir import DATA
import numpy as np, gzip
from scipy.spatial import cKDTree
N = 128; r = np.random.default_rng(7); g = (np.mgrid[0:N, 0:N, 0:N].reshape(3, -1).T + .5) / N
def worley(c):
    q = (np.stack(np.mgrid[0:c, 0:c, 0:c], -1).reshape(-1, 3) + r.random((c ** 3, 3))) / c
    d, _ = cKDTree(q % 1, boxsize=1).query(g, workers=-1); return 1 - np.clip(d * c / 1.05, 0, 1).reshape(N, N, N)
f = np.fft.fftfreq(N) * N; k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2)
def grad(lo, p): n = np.fft.ifftn(np.fft.fftn(r.standard_normal((N, N, N))) * np.where(k >= lo, np.maximum(k, 1) ** -p, 0) * np.exp(-(k / 40) ** 2)).real; return n / n.std()
w = [worley(c) for c in (4, 8, 16, 32)]; base = w[0] * .55 + w[1] * .28 + w[2] * .17; R = base * .62 + (.5 + grad(2, 2.6) * .17) * .38; R = (R - R.mean()) / R.std() * .17 + .5
G = w[1] * .30 + w[2] * .42 + w[3] * .28; G = (G - G.min()) / (G.max() - G.min())
u = lambda a: np.round(np.clip(a, 0, 1) * 255).astype('u1'); b = gzip.compress(np.stack([u(R), u(G)], -1).tobytes(), 9, mtime=0); open('../../apps/hanover/data/cloud.bin', 'wb').write(b); print('cloud', round(len(b) / 1e6, 2), 'MB')
v = np.load(DATA + '/mid/wl.npy'); b = gzip.compress(np.concatenate([(v & 255).astype('u1').ravel(), (v >> 8).astype('u1').ravel()]).tobytes(), 9, mtime=0); open('../../apps/hanover/data/water.bin', 'wb').write(b); print('water', round(len(b) / 1e6, 2), 'MB', int((v > 0).sum()), 'cells')
