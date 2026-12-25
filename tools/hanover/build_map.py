"""The land under the big map (apps/hanover/src/bigmap.js): fields, woods, water, paving and hill shade, 5.5 m to a pixel, drawn from the game's own data. Out: apps/hanover/data/map.webp
Roads, houses and names are drawn on top by the game, sharp at any zoom."""
from datadir import DATA
import gzip, os, numpy as np, rasterio
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
H = os.path.dirname(os.path.abspath(__file__)); D = f'{H}/../../apps/hanover/data'; RAW = f'{DATA}/raw'; G = 8960; GZ = 6400; N = 6528; GW = 1280      # GW: columns of the strip in the west, the first ones
kl = np.frombuffer(gzip.open(f'{D}/klass.bin').read(), 'u1')[:G * GZ].reshape(GZ, G) & 15
#        grass          wood          water          marsh          corn           beans          wheat          pasture        meadow         town           bare           lawn           stream         yard           scrub
P = [[196, 205, 160], [138, 166, 116], [120, 168, 196], [160, 184, 158], [186, 203, 138], [201, 212, 150], [228, 214, 160], [203, 214, 162], [208, 214, 170], [226, 222, 212], [218, 210, 192], [205, 216, 172], [120, 168, 196], [222, 216, 200], [172, 188, 138]]
pal = np.full((16, 3), 205, 'f4'); pal[:15] = P; im = pal[kl]
def rd(n):
    o = []
    for f, g, w in ((n, 5632, 5632), ('south/' + n, GZ - 5632, 5632), ('east/' + n, GZ, G - GW - 5632), ('west/' + n, GZ, GW)):
        with rasterio.open(f'{RAW}/{f}.tif') as d: o.append(d.read(1, out_shape=(g, w), resampling=rasterio.enums.Resampling.average).astype('f4'))
    return np.concatenate([o[3], np.concatenate(o[:2]), o[2]], 1)
h, n = rd('dtm'), rd('ndsm')
if n.max() > 200: n /= 100
if np.median(h) > 2000: h /= 100
h = np.where(np.isfinite(h) & (h > 0), h, np.median(h)); h = gaussian_filter(h, 1.2); gz, gx = np.gradient(h, 4)
wet = (kl == 2) | (kl == 12); tree = gaussian_filter(np.clip((n - 2) / 6, 0, 1) * ~wet, .7); im = im * (1 - .72 * tree[..., None]) + np.array([128, 158, 108], 'f4') * .72 * tree[..., None]
canopy = gaussian_filter(np.clip(n, 0, 25), 1.0) * (tree > .2); cz, cx = np.gradient(canopy, 4)
shade = 1 + np.clip((-gx - gz) * 1.5, -.16, .13) + np.clip((-cx - cz) * .05, -.10, .08); im *= np.where(wet, 1, shade)[..., None]
cov = np.frombuffer(gzip.open(f'{D}/cover.bin.gz').read(), 'u1')[:5120 * 5120].reshape(5120, 5120).astype('f4'); c = np.clip((cov - 120) / 16, 0, 1).reshape(1280, 4, 1280, 4).mean((1, 3)); a = (11264 - 2560) // 4
b = im[a:a + 1280, GW + a:GW + a + 1280]; b[:] = b * (1 - c[..., None] * .8) + np.array([224, 221, 213], 'f4') * c[..., None] * .8
o = Image.fromarray(np.clip(im, 0, 255).astype('u1')).resize((N, 4656), Image.LANCZOS); o.save(f'{D}/map.webp', quality=78, method=6); o.resize((N // 2, 2328), Image.LANCZOS).save(f'{D}/map_s.webp', quality=82, method=6); print(os.path.getsize(f'{D}/map.webp') >> 10, 'KB')
os.makedirs(f'{H}/shots-map', exist_ok=True); o.resize((1500, 1071), Image.LANCZOS).save(f'{H}/shots-map/m0.jpg'); o.crop((1500, 1700, 2600, 2800)).save(f'{H}/shots-map/m1.jpg')
