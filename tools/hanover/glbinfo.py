"""Summarise GLB models: size, triangles, nodes, materials. usage: glbinfo.py [-v] files"""
import sys, json, struct, os, numpy as np
def load(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[20 + n + 8:]
def mats(g):
    W = {}
    def loc(n):
        if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
        m = np.eye(4); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        m[:3, :3] = R * np.array(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0]); return m
    def go(i, p):
        W[i] = p @ loc(g['nodes'][i])
        for c in g['nodes'][i].get('children', []): go(c, W[i])
    for r in g['scenes'][g.get('scene', 0)]['nodes']: go(r, np.eye(4))
    return W
def box(g, i, W):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9); m = g['nodes'][i].get('mesh')
    for p in g['meshes'][m]['primitives']:
        a = g['accessors'][p['attributes']['POSITION']]; c = np.array([[(a['min'], a['max'])[k >> d & 1][d] for d in range(3)] + [1] for k in range(8)]) @ W[i].T; lo = np.minimum(lo, c[:, :3].min(0)); hi = np.maximum(hi, c[:, :3].max(0))
    return lo, hi
if __name__ == '__main__':
    v = '-v' in sys.argv
    for f in [a for a in sys.argv[1:] if a != '-v']:
        g, _ = load(f); W = mats(g); L, H = np.full(3, 1e9), np.full(3, -1e9); T = 0; rows = []
        for i, n in enumerate(g['nodes']):
            if 'mesh' not in n or i not in W: continue
            lo, hi = box(g, i, W); L = np.minimum(L, lo); H = np.maximum(H, hi); P = g['meshes'][n['mesh']]['primitives']; t = sum((g['accessors'][p['indices']]['count'] if 'indices' in p else g['accessors'][p['attributes']['POSITION']]['count']) // 3 for p in P); T += t
            rows.append((n.get('name', '')[:34], t, np.round((lo + hi) / 2, 2).tolist(), np.round(hi - lo, 2).tolist(), [g['materials'][p['material']].get('name', '')[:18] if 'material' in p else '-' for p in P][:4]))
        print(os.path.basename(f), f'{os.path.getsize(f) / 1e6:.1f}MB', 'tris', T, 'size', np.round(H - L, 2).tolist(), 'ctr', np.round((H + L) / 2, 2).tolist(), 'meshes', len(rows), 'mats', len(g.get('materials', [])), 'img', len(g.get('images', [])))
        if v:
            for r in rows[:60]: print('   ', *r)
