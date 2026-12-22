"""Farm lanes, yards, field entrances and tracks of the whole map, traced from the aerial photo. Run after build_surfaces.py (roads must lie where the photo has them), align_roads.py and clear_phantoms.py.
maps.py makes the probability maps first (line.npz and surface.npz, trained by train.py and train2.py). Hand edits in edits.json. Out: apps/hanover/data/lanes.json.gz
python build_lanes.py        solve all, then write      python build_lanes.py w     only finish and write again (after an edit)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fin import *
from concurrent.futures import ProcessPoolExecutor
def sv(g): cv2.setNumThreads(1); r = solve(g); return r and {**r, 'p': None}
def tr(a): cv2.setNumThreads(1); return tracks(*a)
def en(a): cv2.setNumThreads(1); return entr(a[0], [LS(p) for p in a[1]])
def near(T, L, x0, z0, x1, z1): return [L[i] for i in T.query(Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]))]
def osm(L):                                   # lanes OpenStreetMap knows and the finder did not see
    T = STRtree([LS(l['P']) for l in L]); o = []
    for i, e, l in L4:
        X = np.asarray(l.coords)
        if e[7] or np.abs(X).max() < 2540 or np.abs(X).max() > HALF - 40 or l.length < 12: continue
        P, q, _ = resample(X, 3.); lo = np.floor(P.min(0)).astype(int) - 8; w, h = map(int, np.ceil(P.max(0)).astype(int) + 9 - lo); p, s = probs(*map(int, lo), w, h); d = np.array([T.geometries[T.nearest(Point(a))].distance(Point(a)) for a in P]); far = d > 9
        for a, b in (lambda k: zip(k[::2], k[1::2]))(np.flatnonzero(np.diff(np.r_[0, far.astype(int), 0]))):
            if (b - a) * 3 < 24: continue
            Q = P[max(0, a - 1):b + 1]; k = Q - lo - .5; v = map_coordinates(cv2.GaussianBlur(p, (0, 0), 2), [k[:, 1], k[:, 0]], order=1); f = float((v > .15).mean())
            if e[2] == 5 and f < .3: continue            # an overgrown track nobody can see
            o.append(dict(P=Q, w=float(np.clip(e[4] / 100, 2.4, 5)), f=f, root=a == 0, b=-1 if e[2] == 4 else -2, L=float(LS(Q).length)))
    return o
if __name__ == '__main__':
    F = f'{WORK}/all.pkl'; t = time.time()
    if 'w' not in sys.argv:
        G = clusters(); print(len(G), 'groups of buildings', flush=True)
        with ProcessPoolExecutor(2) as ex:
            R = [r for r in ex.map(sv, G, chunksize=4) if r and r['lanes']]; print(len(R), 'with lanes', round(time.time() - t), 's', flush=True); R = merge(R); A = [l for r in R for l in r['lanes']]; o = osm(A); A += o; print(len(o), 'from OSM', flush=True); T = STRtree([LS(l['P']) for l in A])
            J = [(x, z, 700, 700, [dict(P=l['P']) for l in near(T, A, x - 20, z - 20, x + 720, z + 720)]) for x in range(-HALF + 20, HALF - 650, 600) for z in range(-HALF + 20, HALF - 650, 600) if not (abs(x + 350) < 1500 and abs(z + 350) < 1300)]
            K = [l for q in ex.map(tr, J, chunksize=2) for l in q]; K = [l for r in merge([dict(g=[], lanes=[l]) for l in sorted(K, key=lambda l: -l['L'])]) for l in r['lanes']]; print(len(K), 'tracks', round(time.time() - t), 's', flush=True)
            B = A + K; T = STRtree([LS(l['P']) for l in B]); E = [q for q in ex.map(en, [(j, [l['P'] for l in near(T, B, *(lambda b: (b[0] - 60, b[1] - 60, b[2] + 60, b[3] + 60))(ls.bounds))]) for j, (i, e, ls) in enumerate(RL)], chunksize=8) for q in q]
        E = [q for q in E if q['f'] > .6 or q['bump'] > .3]; print(len(E), 'entrances', round(time.time() - t), 's', flush=True)
        for r in R:
            for l in r['lanes']: l.pop('ls', None)
        for l in K: l.pop('ls', None)
        pickle.dump((R, K + o, E), open(F, 'wb'))
    R, K, E = pickle.load(open(F, 'rb')); O, Y = finish(R, K, E); pack(O, Y, f'{OUT}/lanes.json.gz'); pickle.dump((O, Y), open(f'{WORK}/fin.pkl', 'wb'))
