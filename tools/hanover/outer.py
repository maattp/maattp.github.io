"""Which materials make the outside of a model: share of pixels by material seen from the side, top and front.  outer.py name..."""
import sys, numpy as np
from build_cars import load, mats, acc, G, C
for name in sys.argv[1:]:
    c = C[name]; g, b = load(f"{G}/{c.get('f', name)}.glb"); W = mats(g); P, M = [], []
    for i, nd in enumerate(g['nodes']):
        if 'mesh' not in nd or i not in W: continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            if p.get('mode', 4) != 4: continue
            v = acc(g, b, p['attributes']['POSITION']).astype('f8') @ W[i][:3, :3].T + W[i][:3, 3]; t = v[acc(g, b, p['indices']).ravel() if 'indices' in p else np.arange(len(v))].reshape(-1, 3, 3); P.append(t); M.append(np.full(len(t), p.get('material', -1)))
    P, M = np.concatenate(P), np.concatenate(M); P -= P.min((0, 1)); L = P.max(); ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; k = np.clip((ar / L ** 2 * 60000).astype(int) + 2, 2, 5000); ti = np.repeat(np.arange(len(P)), k); r = np.random.default_rng(1).random((2, len(ti))); f = r.sum(0) > 1; r[:, f] = 1 - r[:, f]
    S = P[ti, 0] + (P[ti, 1] - P[ti, 0]) * r[0][:, None] + (P[ti, 2] - P[ti, 0]) * r[1][:, None]
    for nm, ax, sg in (('+x', 0, 1), ('-x', 0, -1), ('top', 1, 1), ('+z', 2, 1), ('-z', 2, -1)):
        u, v = [S[:, a] for a in range(3) if a != ax]; i = (u / L * 299).astype(int) * 300 + (v / L * 299).astype(int); h = S[:, ax] * sg; o = np.argsort(h); W2 = np.full(90000, -9); W2[i[o]] = M[ti[o]]; q, n = np.unique(W2[W2 > -9], return_counts=True); o = np.argsort(-n)[:7]
        print(name, nm, ' '.join(f"{q[j]}:{g['materials'][q[j]].get('name', '')[:18]}={n[j] / n.sum() * 100:.0f}%" for j in o))
