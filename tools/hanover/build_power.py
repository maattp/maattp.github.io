"""High-voltage lines -> apps/hanover/data/power.json: python build_power.py
Which towers belong to which line comes from OpenStreetMap; where each one really stands, how tall it is and how far the wires hang comes from the lidar surface (1 m), in which every tower and every wire can be seen. The heads of the towers
(arms, strings) are modelled in src/power.js after what the lidar and the view from the road show.
{ lines: [{ n, kv, sag, t: [x, z, height, kind, sag to the next one, ...] }] }, all in decimetres. kind: 0 the wires hang straight through, 1 they end at the tower (a bend), 2 and 3 one circuit each on a low frame (where a line dives under
another), 4 beyond the edge of the map"""
import json, math, os, numpy as np, rasterio
from rasterio.windows import Window
from scipy.ndimage import map_coordinates, uniform_filter1d
from geo import *
P, W = {}, {}
for d in ('', 'east/', 'south/', 'west/'):
    for e in json.load(open(f'{DATA}/raw/{d}osm.json'))['elements']:
        if e['type'] == 'node':
            if e['id'] not in P or e.get('tags'): P[e['id']] = e
        elif e.get('tags', {}).get('power') == 'line': W[e['id']] = e
xy = lambda n: ll2w(P[n]['lon'], P[n]['lat'])
def inside(x, z, m=0): return -WEST - m <= x <= EAST + m and -HALF - m <= z <= SOUTH + m
RA = {k: [rasterio.open(f'{DATA}/raw/{d}{k}.tif') for d in ('', 'west/', 'east/', 'south/')] for k in ('ndsm', 'dtm')}
def grid(kind, x, z, h):
    """A square of lidar round x, z and the way from the world to its cells; the four pieces of the map are joined."""
    res = RA[kind][0].res[0]; k = int(h / res); e0 = math.floor((x + E0) / res) * res; n0 = math.floor((N0 - z) / res) * res; A = np.zeros((2 * k, 2 * k))
    for r in RA[kind]:
        b = r.bounds; c0 = round((e0 - k * res - b.left) / res); r0 = round((b.top - (n0 + k * res)) / res); c1, c2 = max(c0, 0), min(c0 + 2 * k, r.width); r1, r2 = max(r0, 0), min(r0 + 2 * k, r.height)
        if c1 < c2 and r1 < r2: A[r1 - r0:r2 - r0, c1 - c0:c2 - c0] = r.read(1, window=Window(c1, r1, c2 - c1, r2 - r1)) / 100
    X0 = e0 - k * res - E0; Z0 = N0 - (n0 + k * res); return A, lambda px, pz: [(pz - Z0) / res - .5, (px - X0) / res - .5]
def patch(x, z, ux, uz, s, v, kind='ndsm'):
    S, V = np.meshgrid(s, v, indexing='ij'); A, f = grid(kind, x, z, max(abs(s).max(), abs(v).max()) * 1.45 + 6); return map_coordinates(A, f(x + ux * S - uz * V, z + uz * S + ux * V), order=1)
def way(T, k):
    a, b = T[max(0, k - 1)], T[min(len(T) - 1, k + 1)]; L = math.dist(a[:2], b[:2]); return (b[0] - a[0]) / L, (b[1] - a[1]) / L
def seen(x, z, ux, uz, big):
    """Candidates for the true place of a tower: the middle of its arms, and the middle between its wires a little before and behind it."""
    s, v = np.arange(-14, 14.1, .5), np.arange(-20, 20.1, .5); o = patch(x, z, ux, uz, s, v); w = 10 if big else 6
    m = uniform_filter1d(uniform_filter1d(o, 2 * w + 1, axis=1, mode='constant'), 3, axis=0); m[:, np.abs(v) > (12 if big else 5)] = 0; i, j = np.unravel_index(m.argmax(), m.shape)
    at = lambda q: (x + ux * s[i] - uz * q, z + uz * s[i] + ux * q); h = float(o[max(0, i - 2):i + 3, abs(v - v[j]) < (12 if big else 3)].max()); C = [(*at(v[j]), .5)]
    if big:
        v2 = np.arange(-34, 34.1, .25); q = patch(x, z, ux, uz, s[i] + np.array([-16, -12, -8, 8, 12, 16]), v2); q = np.where(q > 14, q, 0); best = (-1, 0)
        for c in range(-48, 49): k = len(v2) // 2 + c; t = np.minimum(q[:, k - 72:k][:, ::-1], q[:, k + 1:k + 73]).sum(); best = max(best, (t, c * .25))
        if best[0] > 200: C.append((*at(best[1]), 0))
    return C, h
ground = lambda x, z: float(patch(x, z, 1, 0, np.array([0.]), np.array([0.]), 'dtm')[0, 0])
LINES = [('Bruce to Milton', 500, .62, [33297740]), ('Bruce to Milton', 500, .48, [205175829]), ('Bruce to Hanover', 230, .88, [227873531, 227888483, 227981639, 551465900, 275155354, 69778255]),
         ('Hanover to Orangeville', 230, .60, [275147681, 60723700]), ('Hanover south', 115, .8, [60834066]), ('Hanover north', 115, .8, [60850689])]
# towers the map lacks: on the lidar for the big lines; the wooden frames are too thin for it and are set at even steps
MISSING = [((3191.5, -2124.6), [210, 389]), ((-15038.3, -9045.2), [336]), ((-14391.6, -8832.8), [305]), ((2168.9, 1334.8), [159, 318]), ((7030.7, 10473.9), [152, 304, 456]), ((7228.9, 11277), [152, 304, 456, 607, 759, 911]), ((7839.4, 14110.6), [188, 376]), ((-174.8, -9051.6), [163, 325])]
# the game's farm tracks are a little wider than the real ones: two towers step aside
ASIDE = {(7625, -966): (-2.7, -1.3), (7845, -861): (-.8, -3)}
# where the 230 kV line dives under the 500 kV one: a low frame for each circuit, off the lidar. The first belongs to the circuit on the left of the way the line runs
LOW = [((-7096, -6466), (-6929, -6426), (-6956, -6408)), ((7255, -1176), (7390, -1134), (7390, -1101))]
SIZES = {500: (46, 62, 12.5), 230: (32, 52, 8.3), 115: (12.5, 16, 7)}      # lowest and highest tower believed, clearance of the wires that is kept
LOWEST = {500: (25.9, 13), 230: (17.7, 7.6), 115: (2.7, 3.9)}              # how far below the top the lowest wires hang (or the frame's), and how far out
# Wooden frames made a little taller: a wire hung 10 cm too low over a field as the game has it, and close over a roof
RAISE = [((7118, 10815), .4), ((995, -964), .5)]
def build():
    out = []; notes = []
    for name, kv, sag, ways in LINES:
        N = []
        for w in ways:
            for n in W[w]['nodes']:
                if n in P and (not N or n != N[-1]): N.append(n)
        T = [xy(n) for n in N if inside(*xy(n), 3000)]; T = [t for i, t in enumerate(T) if not i or math.dist(t, T[i - 1]) > 20]; first = lambda p: min(range(len(T)), key=lambda i: math.dist(T[i], p))
        if ways[0] == 60850689: T = T[1:]      # its first point is the bar in the yard
        for p, ds in MISSING:
            i = first(p)
            if math.dist(T[i], p) < 5 and i + 1 < len(T): L = math.dist(T[i], T[i + 1]); T[i + 1:i + 1] = [(T[i][0] + (T[i + 1][0] - T[i][0]) * d / L, T[i][1] + (T[i + 1][1] - T[i][1]) * d / L) for d in ds]; notes.append(f'{name}: {len(ds)} towers added at {p}')
        low = {}
        if kv == 230:
            for a, l, r in LOW:
                i = first(a)
                if math.dist(T[i], a) < 25:
                    while math.dist(T[i + 1], l) < 40: T.pop(i + 1)
                    T[i + 1:i + 1] = [l, r]; low[i + 1] = 2; low[i + 2] = 3
        big = kv > 115; C, H = [], []
        for k, t in enumerate(T):
            if k in low or not inside(*t, -20): C.append([(*t, 0)]); H.append(0); continue
            c, h = seen(*t, *way(T, k), big); a, b = T[max(0, k - 1)], T[min(len(T) - 1, k + 1)]; L = math.dist(a, b); q = ((t[0] - a[0]) * (b[0] - a[0]) + (t[1] - a[1]) * (b[1] - a[1])) / L ** 2
            C.append(c + [(*t, .8)] ); H.append(h)
        # of the candidates take those that bend the line as the map bends it: straight stretches are straight
        off = lambda a, t, b: ((b[0] - a[0]) * (t[1] - a[1]) - (b[1] - a[1]) * (t[0] - a[0])) / math.dist(a[:2], b[:2]); Q = [c[1] if len(c) == 3 else c[0] for c in C]
        for _ in range(8):
            for k in range(1, len(T) - 1):
                if k in low: continue
                want = off(T[k - 1], T[k], T[k + 1]); want = 0 if abs(want) < 1.5 else want; a, b = Q[k - 1], Q[k + 1]; e = off(a, Q[k], b); L = math.dist(a[:2], b[:2]); nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L; q = C[k][1] if len(C[k]) == 3 else C[k][0]
                free = [(q[0] + nx * (want - off(a, q, b)), q[1] + nz * (want - off(a, q, b)), 1.6)] if not want else []
                def cost(c): return sum(abs(off(Q[j - 1] if j - 1 != k else c, c if j == k else Q[j], Q[j + 1] if j + 1 != k else c) - w) * f for j, w, f in ((k, want, 1),)) + c[2]
                Q[k] = min(C[k] + free, key=cost)
        Q = [next(((q[0] + d[0], q[1] + d[1], 0) for p, d in ASIDE.items() if kv == 500 and math.dist(p, q[:2]) < 2), q) for q in Q]; lo, hi, clear = SIZES[kv]; G = [ground(q[0], q[1]) if inside(q[0], q[1]) else 0 for q in Q]; kinds, hs = [], []
        for k, q in enumerate(Q):
            if k in low: kinds.append(low[k]); hs.append(17); continue
            if not H[k]: kinds.append(4); hs.append(0); continue
            i, j = k - 1, k + 1
            while i in low: i -= 1
            while j in low: j += 1
            bend = 0
            if i >= 0 and j < len(Q): a = math.atan2(q[1] - Q[i][1], q[0] - Q[i][0]); b = math.atan2(Q[j][1] - q[1], Q[j][0] - q[0]); bend = abs((b - a + math.pi) % (2 * math.pi) - math.pi) * 57.3
            kinds.append(1 if bend > (5 if big else 7) or i < 0 or j >= len(Q) or i in low or (k - 1) in low or (k + 1) in low else 0); hs.append(min(hi, max(lo, H[k] + (1 if big else 1.4))))
        for k, q in enumerate(Q):
            if kinds[k] == 4: hs[k] = float(np.median([h for h, c in zip(hs, kinds) if c < 2]))
        for p, up in RAISE:      # the span nearest to p, on the line of wooden frames it belongs to
            if kv != 115: continue
            def away(k): a, b = Q[k], Q[k + 1]; dx, dz = b[0] - a[0], b[1] - a[1]; u = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz))); return math.dist(p, (a[0] + dx * u, a[1] + dz * u))
            k = min(range(len(Q) - 1), key=away)
            if away(k) < 4: hs[k] += up; hs[k + 1] += up; notes.append(f'{name}: span at {p} raised by {up} m')
        S = []; short = 0
        def spans():
            for k in range(len(Q) - 1):
                if kinds[k] == 4 and kinds[k + 1] == 4: continue
                for j in ((k + 1, k + 2) if k + 2 < len(Q) and kinds[k + 1] == 2 else (k + 2,) if kinds[k] == 2 and k + 2 < len(Q) else (k + 1,)): yield k, j
        under, out_ = LOWEST[kv]
        def least(k, j, sg):
            a, b = Q[k], Q[j]; L = math.dist(a[:2], b[:2]); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            if not (inside(*a[:2], -5) and inside(*b[:2], -5)): return 99
            s = np.linspace(-L / 2 + 6, L / 2 - 6, 25); g = patch((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, *u, s, np.array([-out_, 0, out_]), 'dtm').max(1); t = (s + L / 2) / L; ya, yb = G[k] + hs[k] - (3.7 if kinds[k] in (2, 3) else under), G[j] + hs[j] - (3.7 if kinds[j] in (2, 3) else under); return float((ya + (yb - ya) * t - 4 * sg * t * (1 - t) - g).min())
        sags = {}
        for k, j in spans():
            L = math.dist(Q[k][:2], Q[j][:2]); sg = sag * (L / 100) ** 2 * (.7 if kinds[k] in (2, 3) or kinds[j] in (2, 3) else 1); need = clear if not (kinds[k] in (2, 3) or kinds[j] in (2, 3)) else min(clear, 7)
            while least(k, j, sg) < need and sg > .55 * sag * (L / 100) ** 2: sg *= .95
            for _ in range(30):
                if least(k, j, sg) >= need: break
                short += _ == 0
                for i in (k, j):
                    if kinds[i] in (0, 1) and hs[i] < hi + 4: hs[i] += .4
            sags[k] = max(sags.get(k, 0), sg) if kinds[k] != 2 else sg
        sg = [sags.get(k, sags.get(k - 1, 0)) for k in range(len(Q))]; t = [round(v * 10) for k, q in enumerate(Q) for v in (q[0], q[1], hs[k], kinds[k], sg[k])]
        out.append(dict(n=name, kv=kv, t=t)); on = [h for h, c in zip(hs, kinds) if c < 2]; mv = [math.dist(q[:2], t) for q, t, c in zip(Q, T, kinds) if c < 2]
        notes.append(f"{name} {kv} kV: {len(on)} towers on the map ({kinds.count(1)} at bends, {kinds.count(2) * 2} low frames), {kinds.count(4)} beyond it; height {min(on):.0f} to {max(on):.0f} m, middle {np.median(on):.1f}; moved {np.median(mv):.1f} m from the map's place in the middle, {max(mv):.1f} at most; raised for clearance at {short} spans")
    return out, notes
# The substation where the 230 kV line ends and the 115 kV ones begin. Beams on posts, read off the lidar; their heights are measured. Buses: six or three wires from beam to beam
BEAMS = [(-349, -1855.6, -320.6, -1861.4), (-309, -1863, -279, -1869), (-339, -1809.4, -311, -1814), (-299, -1816.6, -270.4, -1822), (-271, -1754.8, -242.4, -1760.6), (-336, -1792, -307.6, -1797), (-356.6, -1833, -355, -1820), (-275, -1848, -272, -1828),
         (-386, -1717, -344.4, -1725), (-378, -1676, -337, -1684), (-386, -1717, -378, -1676), (-344.4, -1725, -337, -1684), (-365, -1721, -357.6, -1680), (-382, -1696.5, -340.7, -1704.5)]
def yard():
    B = [[round(v * 10) for v in b] + [round(10 * float(np.quantile(patch((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / (L := math.dist(b[:2], b[2:])), (b[3] - b[1]) / L, np.linspace(-L / 2, L / 2, 40), np.arange(-1.5, 1.6, .5)).max(1), .6)))] for b in BEAMS]
    mast = (-212, -1751); h = float(patch(*mast, 1, 0, np.arange(-4, 5.), np.arange(-4, 5.)).max()); f = next([xy(n) for n in e['nodes']] for d in ('',) for e in json.load(open(f'{DATA}/raw/{d}osm.json'))['elements'] if e['id'] == 116024641)
    return dict(beams=B, mast=[mast[0] * 10, mast[1] * 10, round(h * 10)], fence=[round(v * 10) for p in f for v in p])
if __name__ == '__main__':
    out, notes = build(); Y = yard(); print('beams', [b[4] / 10 for b in Y['beams']], 'mast', Y['mast'][2] / 10); f = os.path.join(OUT, 'power.json')
    for l in out:      # 1/10 m whole numbers; heights and sags too
        l['t'] = [v if i % 5 != 3 else v // 10 for i, v in enumerate(l['t'])]
    open(f, 'w').write(json.dumps({'lines': out, 'yard': Y}, separators=(',', ':'))); print('\n'.join(notes)); print(os.path.getsize(f), 'bytes')
