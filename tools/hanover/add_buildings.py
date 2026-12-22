"""Buildings the first import missed: lanes/added.json lists them (kind, x, z, length, width, angle in degrees), found in the lidar and the photo by lanes/missing.py and looked at one by one. Heights come from the lidar, colours from the photo.
Adds them to the end of apps/hanover/data/buildings.json.gz and roofs.bin (other files count by position). Run after clear_phantoms.py; a second run adds nothing."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lanes'))
from find import *
A = json.load(open(f'{LANES}/added.json')); B = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read()); roofs = bytearray(open(f'{OUT}/roofs.bin', 'rb').read()); c = lambda v: int(round(v * 100)); n = 0; assert len(roofs) == 4 * len(B)
gone = lambda b: len(b) > 8 and b[8] and b[8].get('gone')
for k, x, z, w, d, an in A:
    if any(abs(b[6][0][0] / 100 - x) + abs(b[6][0][1] / 100 - z) < 4 and not gone(b) for b in B): continue
    t = math.radians(an); 
    if d > w: w, d, t = d, w, t + math.pi / 2
    t = (t + math.pi / 2) % math.pi - math.pi / 2; ux, uz = math.cos(t), math.sin(t); s = int(max(w, d)) + 12; x0, z0 = int(x) - s // 2, int(z) - s // 2; H = ndsm(x0, z0, s, s); G = dtm(x0, z0, s, s); P = photo(x0, z0, s, s); at = lambda M, u, v: M[np.clip((z + uz * u + ux * v - z0).astype(int), 0, s - 1), np.clip((x + ux * u - uz * v - x0).astype(int), 0, s - 1)]
    U, V = np.meshgrid(np.linspace(-.42, .42, 25) * w, np.linspace(-.5, .5, 41) * d); h = np.median(at(H, U, V), 1); mid = float(np.percentile(h, 95)); lo = float(np.median(np.r_[h[3:6], h[-6:-3]])); eave = lo - (mid - lo) * .15 if mid - lo > .5 else mid; eave = max(3.4 if w * d > 500 else 2.4, min(eave, mid)); kind = 1 if mid - eave > .5 else 0
    E = np.array([[su * w / 2, sv * d / 2] for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); R = np.c_[x + ux * E[:, 0] - uz * E[:, 1], z + uz * E[:, 0] + ux * E[:, 1]]; g = [float(at(G, np.array([a * 1.1]), np.array([b * 1.1]))[0]) for a, b in E]; y = float(np.median(g)); p = Point(x, z); q = RL[RT.nearest(p)][2]; r = q.interpolate(q.project(p)); u = max(abs(x), abs(z)) < 2540
    B.append([k, c(y), c(min(g)), c(math.atan2(r.y - z, r.x - x)), c(p.distance(r)), 0 | u << 1, [[c(x), c(z), c(w), c(d), int(round(t * 1e4)), kind, c(eave), c(mid)]], [c(v) for e in R for v in e]])
    m = np.median(at(P, *np.meshgrid(np.linspace(-.38, .38, 21) * w, np.linspace(-.38, .38, 21) * d)).reshape(-1, 3), 0); roofs += bytes([int(m[2]), int(m[1]), int(m[0]), 1]); n += 1; print(k, round(x), round(z), f'{w:.0f} x {d:.0f}, eave {eave:.1f} ridge {mid:.1f}')
m = 0
for x, z, D, H, L in json.load(open(f'{OUT}/silos.json')):              # a round bin that came through as a small square building: farms.js draws the bin
    for b in B:
        w = b[6][0]
        if not gone(b) and len(b[6]) == 1 and math.hypot(w[0] / 100 - x, w[1] / 100 - z) < D * .5 and w[2] * w[3] / 1e4 < 1.7 * D * D: b[8:] = [{**(b[8] if len(b) > 8 and b[8] else {}), 'gone': 1}]; m += 1
print(m, 'boxes that are round bins taken out')
if n or m: open(f'{OUT}/buildings.json.gz', 'wb').write(gzip.compress(json.dumps(B, separators=(',', ':')).encode(), 9, mtime=0)); open(f'{OUT}/roofs.bin', 'wb').write(roofs)
print(n, 'buildings added')
