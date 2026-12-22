"""Look at what the crowns are made of: colour features of the leaf-off photo at each lidar crown."""
from lib import *
from scipy.ndimage import maximum_filter, gaussian_filter
def crowns(h, lo=1.3):
    s = gaussian_filter(h, .8); pk = np.zeros(h.shape, bool)
    for a, b, w in ((lo, 6, 3), (6, 12, 5), (12, 19, 5), (19, 60, 7)): pk |= (s >= a) & (s < b) & (s == maximum_filter(s, footprint=cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (w, w)))) & (h > lo - .1)
    z, x = np.nonzero(pk); HH = maximum_filter(h, 3)[z, x]; R = np.zeros(len(x), 'f4'); hh, ww = h.shape
    for t in np.arange(8) * np.pi / 4:
        al = np.ones(len(x), bool); rr = np.zeros(len(x), 'f4'); prev = s[z, x]
        for d in range(1, 7): q = s[np.clip(z + np.sin(t) * d + .5, 0, hh - 1).astype(int), np.clip(x + np.cos(t) * d + .5, 0, ww - 1).astype(int)]; al &= (q > .55 * HH) & (q <= prev + .35); rr[al] = d; prev = q
        R += rr / 8
    return x, z, HH, np.clip(R + .6, .6, 6)
def features():
    p = photo(res=.5).astype('f4'); q = np.stack([cv2.boxFilter(p[..., i], -1, (3, 3)) for i in range(3)], -1); L = q.mean(-1) + 6
    return ((q[..., 1] - (q[..., 0] + q[..., 2]) / 2) / L), (q[..., 1] - q[..., 0]) / L, L
