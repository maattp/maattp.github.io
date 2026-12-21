import sys, os, numpy as np
from glbinfo import *
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(g, b, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(CT[a['componentType']]); n = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', 0) or t.itemsize * n
    q = np.lib.stride_tricks.as_strided(np.frombuffer(b, 'u1', offset=o, count=s * (a['count'] - 1) + t.itemsize * n), (a['count'], t.itemsize * n), (s, 1)).copy().view(t).reshape(-1, n)
    return q.astype('f4') / np.iinfo(t).max if a.get('normalized') else q
if __name__ == '__main__':
    for f in sys.argv[1:]:
        g, b = load(f); W = mats(g); A = {}
        for i, n in enumerate(g['nodes']):
            if 'mesh' not in n or i not in W: continue
            for p in g['meshes'][n['mesh']]['primitives']:
                if p.get('mode', 4) != 4: continue
                v = acc(g, b, p['attributes']['POSITION']) @ W[i][:3, :3].T; ix = acc(g, b, p['indices']).ravel() if 'indices' in p else np.arange(len(v)); t = v[ix].reshape(-1, 3, 3); a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2; q = A.setdefault(p.get('material', -1), [0, 0]); q[0] += a; q[1] += len(t)
        tot = sum(q[0] for q in A.values()); print('##', os.path.basename(f), g.get('extensionsRequired', ''))
        o = []
        for m, (a, t) in sorted(A.items(), key=lambda q: -q[1][0])[:26]:
            M = g['materials'][m] if m >= 0 else {}; p = M.get('pbrMetallicRoughness', {}); c = p.get('baseColorFactor', [1, 1, 1, 1]); o.append(f"{m}:{M.get('name', '')[:20]} {a / tot * 100:.0f}% {t} {''.join('%x' % min(15, int(x ** .45 * 15.9)) for x in c[:3])}{'' if c[3] > .98 else ' a%.1f' % c[3]}{' T' if 'baseColorTexture' in p else ''}{' ' + M['alphaMode'][:1] if 'alphaMode' in M else ''} m{p.get('metallicFactor', 1):.1f}r{p.get('roughnessFactor', 1):.1f}")
        print(' | '.join(o))
