"""The farm block: 2560 x 2048 m of true fields, hedges, bush, ponds and yards in place of what the satellite saw. Writes apps/hanover/data/block.bin (gz):
u32 length + JSON head {box, planes}, then: land 1280 x 1024 (2 m; class | crop << 4), field 320 x 256 x 4 (8 m, as field.bin), water levels (u16, 4 m), height changes, and the trees of its 80 cells of 256 m
(u32 counts, planar x, z, h, r, type, seed as in trees.bin; type also holds the kind: model + 1 in bits 2..6, tint in bit 7)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from datadir import DATA
import re
from species import *
from fields import *
from water import WATER
from yards import LAWN, SPRUCE, KEEP, GRAVEL, OPEN, MARSH, PLANT
import zlib
rng = np.random.default_rng(3); q8 = lambda v: np.clip(np.round(v), 0, 255).astype('u1')
h = lidar('ndsm'); h[h > 34] = 0; R = roads(); BL = [(i, p) for i, p in houses() if X0 < p[:, 0].mean() < X1 and Z0 < p[:, 1].mean() < Z1]; LN, YD = lanes()
rd = np.zeros((H, W), 'u1'); rdw = rd.copy()
for i, c, w0, p in R:
    if c < 5: w0 = max(w0, 6); lines([p], w0 + 1, out=rd); lines([p], w0 + 19, out=rdw)
bl = np.zeros((H, W), 'u1')
for i, p in BL: poly(p, out=bl)
bl = cv2.dilate(bl, np.ones((3, 3), 'u1')); ln = np.zeros((H, W), 'u1')
for t, m, w0, p in LN: lines([p], w0 + 1.2, out=ln)
yd = np.zeros((H, W), 'u1')
for m, p in YD: poly(p, out=yd)
wat = np.zeros((H, W), 'u1')
lv0 = lidar('dtm'); WATER = [(p, y or 200 + float(np.percentile(lv0[cv2.erode(poly(p), np.ones((3, 3), 'u1')) > 0], 12)) - 200, d) for p, y, d in WATER]; print('pond levels', [round(y, 2) for _, y, _ in WATER])
for p, *_ in WATER: poly(p, out=wat)
s = gaussian_filter(np.clip(h, 0, 9), .9); inside = np.zeros((H, W), 'u1')
for n, c, k, a, p in F: poly(p, out=inside)
corn = (h < 3.4) & (inside > 0); corn = cv2.morphologyEx(corn.astype('u1'), cv2.MORPH_OPEN, np.ones((9, 9), 'u1')) > 0      # the lidar flew over standing corn
tree = (s > .9) & ~corn & (bl == 0); tree |= (h > 3.6) & (bl == 0); tree = cv2.morphologyEx(tree.astype('u1'), cv2.MORPH_OPEN, np.ones((2, 2), 'u1')) > 0
# ---- land
D = cv2.boxFilter(tree.astype('f4'), -1, (41, 41)); land = np.zeros((H, W), 'u1'); land[tree & (D > .58)] = 1; land[tree & (D <= .58)] = 14
land[(D > .75) & (cv2.dilate(tree.astype('u1'), np.ones((9, 9), 'u1')) > 0)] = 1
g, gr, L = features(); g = cv2.resize(cv2.blur(g, (15, 15)), (W, H), interpolation=cv2.INTER_AREA); near = np.zeros((H, W), 'u1')
hs = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read())
for i, p in BL:
    if hs[i][0] == 'house': cv2.circle(near, (int(p[:, 0].mean() - X0), int(p[:, 1].mean() - Z0)), 46, 1, -1)
land[(near > 0) & ~tree & (g > .05)] = 11
for p in LAWN: m = poly(p) > 0; land[m & (~tree | (D < .6))] = 11; land[m & tree & (D >= .6)] = 14
for p in MARSH: land[(poly(p) > 0) & (land != 1)] = 3
fence = cv2.dilate(tree.astype('u1'), np.ones((3, 3), 'u1')) > 0; cut = fence | (rdw > 0) | (cv2.dilate(ln, np.ones((3, 3), 'u1')) > 0) | (yd > 0) | (cv2.dilate(bl, np.ones((3, 3), 'u1')) > 0) | (cv2.dilate(wat, np.ones((7, 7), 'u1')) > 0)
for p in ROUGH: cut |= poly(p) > 0
crop = np.zeros((H, W), 'u1'); num = np.zeros((H, W), 'u1'); ang = np.zeros((H, W), 'f4'); ang[:] = -1; dist = np.zeros((H, W), 'f4')
for j, (n, c, k, a, p) in enumerate(F, 1):
    m = (poly(p) > 0) & ~cut; m = cv2.morphologyEx(m.astype('u1'), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    land[m] = k; crop[m] = c; num[m] = j * 37 % 255 + 1; dist = np.maximum(dist, cv2.distanceTransform(m.astype('u1'), cv2.DIST_L2, 5)); ang[poly(p) > 0] = (a or 0) % 180
    print(f'{n:20s} {m.sum() / 1e4:5.1f} ha')
for p in LAWN: m = (poly(p) > 0) & (~tree | (D < .6)); land[m] = 11; crop[m] = 0; num[m] = 0; ang[m] = -1; dist[m] = 0
v = (rdw > 0) & (land == 1); land[v] = 0                                    # a gravel road has a grassy shoulder even in the bush
for p in GRAVEL: land[(poly(p) > 0) & ~tree] = 10
land[(cv2.dilate(ln, np.ones((3, 3), 'u1')) > 0) & np.isin(land, (1, 14))] = 0; land[wat > 0] = 2
nk = np.frombuffer(gzip.open(f'{OUT}/klass.bin').read(), 'u1').reshape(SIZE // 4, -1) if not os.path.exists(f'{DATA}/mid/klass.npy') else np.load(f'{DATA}/mid/klass.npy'); wb = np.frombuffer(gzip.open(f'{OUT}/water.bin').read(), 'u1').reshape(2, -1, SIZE // 4); cut4 = lambda a: a[(Z0 + HALF) // 4:(Z1 + HALF) // 4, (X0 + HALF) // 4:(X1 + HALF) // 4]
lev = cv2.resize(cut4(wb[0]).astype('f4') + 256. * cut4(wb[1]), (W, H), interpolation=cv2.INTER_NEAREST) / 100 + 200; river = (lev > 201) & (lv0 < lev + .12); land[river] = 12; near_r = cv2.dilate(river.astype('u1'), np.ones((9, 9), 'u1')) > 0; land[near_r & (land == 0)] = 3; print('river ha', river.sum() / 1e4)
f2 = (land | crop << 4)[1::2, 1::2]
# ---- the 8 m planes: row direction, metres to the edge, field number, wetness (kept)
raw = np.cumsum(np.frombuffer(gzip.open(f'{OUT}/field.bin').read(), 'u1').reshape(4, -1, SIZE // 8), axis=2, dtype='u1')[:, (Z0 + HALF) // 8:(Z1 + HALF) // 8, (X0 + HALF) // 8:(X1 + HALF) // 8].copy()
A = ang[4::8, 4::8]; on = A >= 0; raw[0][on] = q8(A[on] / 180 * 255); dd = cv2.resize(dist, (W // 8, H // 8), interpolation=cv2.INTER_AREA); raw[1] = q8(dd); nn = num[4::8, 4::8]; raw[2] = np.where(nn > 0, nn, cv2.dilate(nn, np.ones((3, 3), 'u1')))
# ---- trees
src = open(f'{HERE}/../../apps/hanover/src/farmblock.js').read(); num_ = r'(-?[\d.]+)'; own = np.zeros((H, W), 'u1')      # the hand-made buildings: no tree inside one
for q in re.findall(rf'at: \[{num_}, {num_}\], s: \[{num_}, {num_}\], a: {num_}', src): qx, qz, qw, qd, qa = map(float, q); own |= poly(cv2.boxPoints(((qx, qz), (qw + 1.4, qd + 1.4), qa)))
for qx, qz, qr in re.findall(rf'silo\({num_}, {num_}, {num_}', src): cv2.circle(own, (int(float(qx) - X0), int(float(qz) - Z0)), int(float(qr) + 1.5), 1, -1)
print('own buildings', own.sum(), 'm2')
x, z, HH, RR = crowns(np.where((bl > 0) | corn, 0, h), 1.25); ok = tree[z, x] & (cv2.dilate(rd, np.ones((3, 3), 'u1'))[z, x] == 0) & (cv2.dilate(ln, np.ones((2, 2), 'u1'))[z, x] == 0) & (yd[z, x] == 0) & (wat[z, x] == 0) & (own[z, x] == 0) & ((HH > 2.1) | (D[z, x] < .5) & (rng.random(len(x)) < .6)); x, z, HH, RR = x[ok], z[ok], HH[ok], RR[ok]
g, gr, L = features(); Gm, GR, LL = (cv2.blur(v, (5, 5)) for v in (g, gr, L)); green = cv2.resize((cv2.blur(gr, (5, 5)) > -.03).astype('u1'), (W, H), interpolation=cv2.INTER_NEAREST) > 0
# a dense evergreen hedge is more trunks than the lidar has peaks: fill it up, two rows deep, along roads, fields and lawns
occ = np.ones((H, W), 'u1'); occ[z, x] = 0; gap = cv2.distanceTransform(occ, cv2.DIST_L2, 5); rim = cv2.dilate(((land != 1) & ~tree).astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
cand = green & tree & rim & (h > 2.2) & (gap > 1.9) & (cv2.dilate(rd, np.ones((3, 3), 'u1')) == 0) & (cv2.dilate(ln, np.ones((3, 3), 'u1')) == 0) & (yd == 0) & (wat == 0) & (own == 0); zz, xx = np.nonzero(cand); o = rng.permutation(len(zz)); fx, fz = [], []
for i in o:
    if occ[max(0, zz[i] - 2):zz[i] + 3, max(0, xx[i] - 2):xx[i] + 3].min(): occ[zz[i], xx[i]] = 0; fx.append(xx[i]); fz.append(zz[i])
fx, fz = np.array(fx), np.array(fz); print('trees', len(x), 'hedge infill', len(fx)); x, z = np.r_[x, fx], np.r_[z, fz]; HH = np.r_[HH, np.maximum(cv2.dilate(h, np.ones((3, 3), 'u1'))[fz, fx] * rng.uniform(.86, 1, len(fx)), 2.2)]; RR = np.r_[RR, np.full(len(fx), 1.3)]
# in the bush a closed canopy hides the smaller trees: put one wherever the crowns found so far leave the canopy open
cvr = np.zeros((H, W), 'u1')
for a_, b_, r_ in zip(x, z, RR): cv2.circle(cvr, (int(a_), int(b_)), max(1, int(round(r_ * .85))), 1, -1)
occ = np.ones((H, W), 'u1'); occ[z, x] = 0; cand = tree & (h > 3.2) & (cvr == 0) & (cv2.dilate(rd, np.ones((3, 3), 'u1')) == 0) & (cv2.dilate(ln, np.ones((3, 3), 'u1')) == 0) & (yd == 0) & (wat == 0) & (own == 0); zz, xx = np.nonzero(cand); fx, fz = [], []; print('open canopy', len(zz) / 1e4, 'ha of', (tree & (h > 3.2)).sum() / 1e4)
for i in rng.permutation(len(zz)):
    q = 3 if green[zz[i], xx[i]] else 4
    if occ[max(0, zz[i] - q):zz[i] + q + 1, max(0, xx[i] - q):xx[i] + q + 1].min(): occ[zz[i], xx[i]] = 0; fx.append(xx[i]); fz.append(zz[i])
fx, fz = np.array(fx), np.array(fz); print('bush infill', len(fx)); x, z = np.r_[x, fx], np.r_[z, fz]; HH = np.r_[HH, np.maximum(cv2.dilate(h, np.ones((3, 3), 'u1'))[fz, fx] * rng.uniform(.8, .97, len(fx)), 2.4)]; RR = np.r_[RR, np.where(green[fz, fx], 2., 2.7)]
# along the roads the edge of the bush is a wall of leaves down to the ground, not a row of bare trunks
dr = cv2.distanceTransform((rd == 0).astype('u1'), cv2.DIST_L2, 5); occ = np.ones((H, W), 'u1'); occ[z[HH < 6], x[HH < 6]] = 0; cand = (dr > 2) & (dr < 6.5) & (cv2.boxFilter(tree.astype('f4'), -1, (9, 9)) > .35) & (D > .4) & (cv2.dilate(ln, np.ones((5, 5), 'u1')) == 0) & (yd == 0) & (wat == 0) & (own == 0) & (h > 1.5); zz, xx = np.nonzero(cand); fx, fz = [], []
for i in rng.permutation(len(zz)):
    if occ[max(0, zz[i] - 2):zz[i] + 3, max(0, xx[i] - 2):xx[i] + 3].min(): occ[zz[i], xx[i]] = 0; fx.append(xx[i]); fz.append(zz[i])
fx, fz = np.array(fx), np.array(fz); print('roadside brush', len(fx)); x, z = np.r_[x, fx], np.r_[z, fz]; BR = np.r_[np.zeros(len(HH), bool), np.ones(len(fx), bool)]; HH = np.r_[HH, rng.uniform(1.8, 4.4, len(fx))]; RR = np.r_[RR, rng.uniform(1.2, 1.9, len(fx))]
i = (z * 2 + 1, x * 2 + 1); con = GR[i] > -.032; lum = LL[i]; dens = D[z, x]; hou = near[z, x] > 0; spr = np.zeros((H, W), 'u1')
for p in SPRUCE: poly(p, out=spr)
u = rng.random(len(x)); patch = gaussian_filter(rng.normal(size=(H // 8 + 1, W // 8 + 1)), 5); patch = (patch / patch.std())[z // 8, x // 8]; wet = cv2.dilate(((land == 3) | (wat > 0)).astype('u1'), np.ones((31, 31), 'u1'))[z, x] > 0
pick = lambda t: np.array([m for m, _ in t])[np.minimum(np.searchsorted(np.cumsum([w for _, w in t]), u * sum(w for _, w in t)), len(t) - 1)]
wood = dens > .62; m = np.where(wood, pick([(2, 30), (3, 14), (23, 10), (6, 12), (5, 20), (20, 3), (8, 6), (7, 5)]), pick([(5, 30), (0, 18), (22, 14), (6, 16), (1, 8), (20, 6), (23, 8)]))
m = np.where(wood & (patch > .9), pick([(7, 60), (8, 20), (5, 20)]), m); m = np.where((lum > 88) & (HH > 8), pick([(7, 55), (4, 35), (20, 10)]), m); m = np.where(wet & (HH > 6), pick([(9, 35), (4, 30), (5, 20), (20, 5), (8, 10)]), m)
m = np.where((HH < 9.5) & ~con, np.where(wood, pick([(11, 60), (8, 18), (7, 12), (5, 10)]), pick([(11, 45), (10, 22), (8, 12), (5, 12), (22, 9)])), m); m = np.where((HH < 4.6) & ~con, np.where(wet, pick([(12, 85), (9, 15)]), pick([(12, 48), (13, 14), (10, 18), (11, 20)])), m)
c = np.where(wood, pick([(15, 94), (19, 3), (18, 3)]), pick([(14, 95), (16, 5)])); c = np.where(HH > 17.5, pick([(15, 45), (18, 40), (17, 15)]), c)      # nearly all of it is eastern white cedar
c = np.where((HH < 7) & (dens < .75), 14, c); c = np.where(~wood & (HH > 10) & (HH <= 17.5), pick([(14, 92), (16, 8)]), c)
c = np.where((c == 15) & (rim[z, x] | ~wood), 14, c); c = np.where(hou & (HH > 5) & ~wood, pick([(16, 78), (14, 12), (18, 10)]), c); c = np.where(spr[z, x] > 0, np.where((dens > .75) & (HH > 8), 17, 16), c); m = np.where(con, c, m); m = np.where(BR, np.where(con & (u < .8), 14, pick([(12, 34), (11, 40), (13, 8), (10, 18)])), m); con = np.where(BR, m == 14, con); RR = np.where(con & (dens > .55) & ~BR, RR * 1.3, RR); tint = (con & hou & (m == 16) & (u * 97 % 1 < .22)) | False
for (px, pz, pr, mm, tt) in PLANT: k = np.hypot(x + X0 - px, z + Z0 - pz) < pr; m[k] = mm; tint[k] = tt; con[k] = 14 <= mm <= 19
k = np.ones(len(x), bool)
for p in OPEN: k &= poly(p)[z, x] == 0
EX = np.array([(a - X0, b - Z0, c, d, e, f) for a, b, c, d, e, f in KEEP], 'f8').reshape(-1, 6); X = np.r_[x[k] + rng.random(k.sum()) * .98, EX[:, 0]]; Z = np.r_[z[k] + rng.random(k.sum()) * .98, EX[:, 1]]; HH = np.r_[HH[k], EX[:, 2]]; RR = np.r_[RR[k], EX[:, 3]]; m = np.r_[m[k], EX[:, 4].astype(int)]; tint = np.r_[tint[k], EX[:, 5] > 0]; con = (m >= 14) & (m <= 19); wood = np.r_[wood[k], np.zeros(len(EX), bool)]
cell = (Z // 256).astype(int) * 10 + (X // 256).astype(int); o = np.argsort(cell, kind='stable'); fr = lambda v: ((v % 1) * 16).astype(int); sd = fr(X) | fr(Z) << 4; ty = con.astype(int) | wood.astype(int) << 1 | (m.astype(int) + 1) << 2 | tint.astype(int) << 7
T = np.bincount(cell, minlength=80).astype('<u4').tobytes() + b''.join(q8(v[o]).tobytes() for v in ((X % 256).astype(int), (Z % 256).astype(int), HH * 5, RR * 20, ty, sd)); print('trees in all', len(o), 'most in a cell', np.bincount(cell).max())
# ---- water: a level everywhere the surface is seen, and the ground pushed down under it
wl = np.zeros((H // 4, W // 4), '<u2'); dig = np.zeros((H // 4, W // 4), 'f4'); dtm = lidar('dtm', res=4) + 0
for (p, y, dep) in WATER:
    m1 = poly(p); m4 = cv2.dilate(cv2.resize(m1, (W // 4, H // 4), interpolation=cv2.INTER_AREA), np.ones((3, 3), 'u1')) if False else cv2.dilate((cv2.resize(m1.astype('f4'), (W // 4, H // 4), interpolation=cv2.INTER_AREA) > .02).astype('u1'), np.ones((3, 3), 'u1'))
    wl[m4 > 0] = round((y - 200) * 100); e = cv2.resize(cv2.distanceTransform(m1, cv2.DIST_L2, 5), (W // 4, H // 4), interpolation=cv2.INTER_AREA); dig = np.maximum(dig, np.where(e > 0, np.minimum(e * .28 + .12, dep), 0))
yy, xx = np.nonzero(dig > 0); lv = np.array([wl[a, b] for a, b in zip(yy, xx)], 'i4'); hc = np.clip(lv - dig[yy, xx] * 100, 0, 65535).astype('<u2'); HT = np.uint32(len(yy)).tobytes() + yy.astype('<u2').tobytes() + xx.astype('<u2').tobytes() + hc.tobytes()
# ---- round bales: dropped along the windrows of a few cut fields
BALE = []; rb = np.random.default_rng(12)
for nm, da, dr in (('meadow', 34, 19), ('Grey 3 hay', 46, 25), ('N3', 52, 26), ('S6', 44, 24)):
    j = [q[0] for q in F].index(nm); p = np.array(F[j][4]); a = np.radians(F[j][3]); u = np.array([np.cos(a), np.sin(a)]); v = np.array([-u[1], u[0]]); c0 = p.mean(0); core = cv2.erode(((num == (j + 1) * 37 % 255 + 1) & (crop == 6)).astype('u1'), np.ones((13, 13), 'u1'))
    for r in np.arange(-400, 400, dr):
        s0_ = rb.uniform(0, da)
        for t in np.arange(-500, 500, da): q = c0 + u * (t + s0_ + rb.uniform(-6, 6)) + v * (r + rb.uniform(-.8, .8)); X_, Z_ = int(q[0] - X0), int(q[1] - Z0); BALE += [[round(float(q[0]), 1), round(float(q[1]), 1), round(float(a + rb.uniform(-.35, .35)), 2)]] if 0 <= X_ < W and 0 <= Z_ < H and core[Z_, X_] else []
print('bales', len(BALE)); head = json.dumps(dict(box=[X0, Z0, X1, Z1], n=len(o), nh=len(yy), bales=BALE)).encode(); head += b' ' * (-len(head) % 4); body = np.uint32(len(head)).tobytes() + head + f2.tobytes() + raw.tobytes() + wl.tobytes() + HT + (b'\0' * (-len(HT) % 4)) + T; b = gzip.compress(body, 9, mtime=0); open(f'{OUT}/block.bin', 'wb').write(b); print('block.bin', len(b) // 1024, 'KB of', len(body) // 1024)
np.savez_compressed(f'{HERE}/shots-block/built.npz', land=land, crop=crop, X=X + X0, Z=Z + Z0, H=HH, R=RR, m=m, tree=tree)
