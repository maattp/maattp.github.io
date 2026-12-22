"""Takes buildings out of the roads, in apps/hanover/data/buildings.json.gz: run after build_buildings.py and the roads. A second run changes nothing. Check with onroad.mjs
Bridge decks stand above the ground in the lidar and came through as buildings: those get gone=1 (kept in the list, other files count by position). A real building whose corner reaches into a public road moves back from it."""
import gzip, json, os, math, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/data/'); B = json.loads(gzip.open(D + 'buildings.json.gz').read()); J = json.loads(gzip.open(D + 'roads.json.gz').read()); S = np.frombuffer(open(D + 'surf.bin', 'rb').read(), 'u1'); seg = {}
WIDE = {0: 7.4, 1: 7.0, 2: 6.8, 3: 6.4}
for e in J['edges']:
    if e[2] > 3 or e[7]: continue
    P = np.cumsum(np.array(e[12]).reshape(-1, 3), 0) / 100
    for a, b in zip(P[:-1], P[1:]):
        s = (a[0], a[2], b[0], b[2], WIDE[e[2]] / 2, e[10], e[3])
        for x in range(int(min(a[0], b[0]) - 9) // 64, int(max(a[0], b[0]) + 9) // 64 + 1):
            for z in range(int(min(a[2], b[2]) - 9) // 64, int(max(a[2], b[2]) + 9) // 64 + 1): seg.setdefault((x, z), []).append(s)
def into(x, z):                                      # how far inside a road, and the way out
    best = (0, 0, 0, 0)
    for x0, z0, x1, z1, h, br, nm in seg.get((math.floor(x / 64), math.floor(z / 64)), ()):
        dx, dz = x1 - x0, z1 - z0; t = min(1, max(0, ((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz or 1))); ox, oz = x - x0 - dx * t, z - z0 - dz * t; d = math.hypot(ox, oz)
        if h - d > best[0]: best = (h - d, ox / (d or 1), oz / (d or 1), nm)
    return best
gone = moved = 0
for i, b in enumerate(B):
    if len(b) > 8 and b[8] and b[8].get('gone'): continue
    for _ in range(4):
        n = 0; far = (0, 0, 0, 0); hit = 0
        for w in b[6]:
            c, s = math.cos(w[4] / 1e4), math.sin(w[4] / 1e4)
            for u in np.linspace(-.5, .5, 9):
                for v in np.linspace(-.5, .5, 9):
                    U, V = u * w[2] / 100, v * w[3] / 100; r = into(w[0] / 100 + U * c - V * s, w[1] / 100 + U * s + V * c); n += 1
                    if r[0] > .3: hit += 1; far = max(far, r)
        if not hit: break
        if hit / n > .14:
            while len(b) < 9: b.append({})
            b[8] = {**(b[8] or {}), 'gone': 1}; gone += 1; print('out  ', i, b[0], J['names'][far[3]] if far[3] >= 0 else '', round(b[6][0][0] / 100), round(b[6][0][1] / 100), f'{hit / n:.0%}'); break
        g = far[0]; cx, cz = b[6][0][0] / 100, b[6][0][1] / 100; m = g + 1.5; dx, dz = far[1] * m * 100, far[2] * m * 100         # toward the side of the road the corner is on
        q = into(cx, cz); k = math.hypot(cx, cz)
        for w in b[6]: w[0] = round(w[0] + dx); w[1] = round(w[1] + dz)
        b[7] = [round(v + (dz if j & 1 else dx)) for j, v in enumerate(b[7])]; moved += 1; print('moved', i, b[0], J['names'][far[3]] if far[3] >= 0 else '', f'{m:.1f} m')
open(D + 'buildings.json.gz', 'wb').write(gzip.compress(json.dumps(B, separators=(',', ':')).encode(), 9, mtime=0)); print(gone, 'taken out,', moved, 'moves')
