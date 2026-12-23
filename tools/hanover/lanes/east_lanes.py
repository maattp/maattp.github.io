"""Farm lanes, yards, entrances and tracks of the strip in the east: build_lanes.py on the moved square (FRAME=east), only for what lies beyond the old edge, added behind the old lanes, which stay as they are. The same as south_lanes.py, sideways.
Hand edits in true coordinates in edits_east.json, same words as edits.json. python east_lanes.py [w]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from datadir import DATA
import sys, os; os.environ['FRAME'] = 'east'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lanes import *
import fin
MX, MZ = MOVE; X0 = 11264 - MX; NEW = json.load(open(f'{MID}/new.json'))['first']; APPOUT = os.path.join(APP, 'data'); BASE = os.path.join(HERE, DATA + '/east/base')
if __name__ == '__main__':
    F = f'{WORK}/all.pkl'; t = time.time()
    if 'w' not in sys.argv:
        G = [g for g in clusters() if max(BC[i][0] for i in g) > X0 - 45]; print(len(G), 'groups of buildings', flush=True)
        with ProcessPoolExecutor(3) as ex:
            R = [r for r in ex.map(sv, G, chunksize=4) if r and r['lanes']]; print(len(R), 'with lanes', round(time.time() - t), 's', flush=True); R = merge(R); A = [l for r in R for l in r['lanes']]; o = [l for l in osm(A) if l['P'][:, 0].max() > X0]; A += o; print(len(o), 'from OSM', flush=True); T = STRtree([LS(l['P']) for l in A])
            J = [(x, z, 700, 700, [dict(P=l['P']) for l in near(T, A, x - 20, z - 20, x + 720, z + 720)]) for z in range(-HALF + 20, HALF - 650, 600) for x in [*range(X0 - 120, HALF - 750, 600), HALF - 720]]
            K = [l for q in ex.map(tr, J, chunksize=2) for l in q]; K = [l for r in merge([dict(g=[], lanes=[l]) for l in sorted(K, key=lambda l: -l['L'])]) for l in r['lanes']]; print(len(K), 'tracks', round(time.time() - t), 's', flush=True)
            B = A + K; T = STRtree([LS(l['P']) for l in B]); E = [q for q in ex.map(en, [(j, [l['P'] for l in near(T, B, *(lambda b: (b[0] - 60, b[1] - 60, b[2] + 60, b[3] + 60))(ls.bounds))]) for j, (i, e, ls) in enumerate(RL) if i >= NEW], chunksize=8) for q in q]
        E = [q for q in E if q['f'] > .6 or q['bump'] > .3]; print(len(E), 'entrances', round(time.time() - t), 's', flush=True)
        for r in R:
            for l in r['lanes']: l.pop('ls', None)
        for l in K: l.pop('ls', None)
        pickle.dump((R, K + o, E), open(F, 'wb'))
    f = f'{LANES}/edits_east.json'; mv = lambda v: [v[0] - MX, v[1] - MZ] if not isinstance(v[0], list) else [mv(q) for q in v]
    fin.EDITS[:] = [[q[0], mv(q[1]), *q[2:]] if q[0] in ('add', 'wipe') else [q[0], q[1] - MX, q[2] - MZ, *q[3:]] for q in (json.load(open(f)) if os.path.exists(f) else [])]
    R, K, E = pickle.load(open(F, 'rb')); O, Y = finish(R, K, E)
    # only the strip: what an old lane already draws is left to it, and a lane keeps no part far inside the old map unless it starts at a new road there
    old = json.loads(gzip.open(f'{BASE}/lanes.json.gz').read()); q = lambda a: np.array(a, float).reshape(-1, 2).cumsum(0) / 10 - [MX, MZ]; OL = STRtree([LS(q(l[4:])) for l in old['lanes'] if len(l) > 7]); out = []; cut = 0
    for l in O:
        P = resample(np.asarray(l['S'], float), 2.)[0]; k = np.array([p[0] > X0 - 30 and not (p[0] < X0 + 60 and len(OL.query(Point(p), predicate='dwithin', distance=6))) for p in P])
        if k.all(): out.append(l); continue
        cut += 1
        for a, b in runs(k):
            if (b - a) * 2 >= 10: out.append({**l, 'S': np.asarray(LS(P[max(0, a - 1):b + 1]).simplify(.2).coords) if b - a > 1 else P[a:b]})
    Y = [y for y in Y if y[1][:, 0].mean() > X0]; print('lanes', len(O), '->', len(out), 'cut at the old edge', cut, 'yards', len(Y)); f = f'{WORK}/strip.json.gz'; pack(out, Y, f); N = json.loads(gzip.open(f).read())
    for l in N['lanes']: l[4] += MX * 10; l[5] += MZ * 10
    for y in N['yards']: y[1] += MX * 10; y[2] += MZ * 10
    old['lanes'] += N['lanes']; old['yards'] += N['yards']; open(f'{APPOUT}/lanes.json.gz', 'wb').write(gzip.compress(json.dumps(old, separators=(',', ':')).encode(), 9, mtime=0)); pickle.dump((out, Y), open(f'{WORK}/fin.pkl', 'wb')); print('lanes.json.gz', os.path.getsize(f'{APPOUT}/lanes.json.gz') >> 10, 'KB,', len(old['lanes']), 'lanes')
