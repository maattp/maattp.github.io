"""Do the feet stay put? Plays each moving clip from people.bin with the ground passing at one stride per cycle and prints how far (mm) the planted foot drifts between frames and in all."""
import gzip, json, struct, numpy as np
b = gzip.open('../../../apps/hanover/data/people.bin').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); C = np.frombuffer(b[-len(h['clips']) * 32 * 20 * 4 * 2:], '<i2').reshape(-1, 32, 20, 4) / 32000
PAR = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 13, 0, 15, 16, 17]
rot = lambda q, v: v + 2 * np.cross(q[:3], np.cross(q[:3], v) + q[3] * v); mul = lambda a, b: np.array([*(b[:3] * a[3] + a[:3] * b[3] + np.cross(a[:3], b[:3])), a[3] * b[3] - a[:3] @ b[:3]])
def pose(c, f, k):
    J = np.array(h['joints'][k]); R, P = [], []
    for i in range(19):
        q = C[c, f, i] / np.linalg.norm(C[c, f, i]); p = PAR[i]
        if p < 0: P.append(J[0] + C[c, f, 19, :3] * h['size'][k]); R.append(q)
        else: P.append(P[p] + rot(R[p], J[i] - J[p])); R.append(mul(R[p], q))
    return R, P, J
for name, (c, s) in h['clips'].items():
    if not s or name[0] == 'd': continue
    for k in 'mf' if name != 'mow' else 'm':
        tot = [];
        for side, t in ((14, .0), (18, .0)):
            Y = []
            for f in range(33): R, P, J = pose(c, f % 32, k); w = P[side] + rot(R[side], np.array([0, -J[side][1] + .0, 0])); Y.append(w + [0, 0, f / 32 * s * h['size'][k]])
            Y = np.array(Y); lo = Y[:, 1] < Y[:, 1].min() + .012; lo &= np.roll(lo, 2) & np.roll(lo, -2); d = np.linalg.norm(np.diff(Y[:, [0, 2]], axis=0), axis=1)[lo[1:] & lo[:-1]]; tot += [(lo.sum(), round(d.max() * 1000, 1), round(d.sum() * 1000, 1), round(Y[:, 1].min() * 1000))]
        print(name, k, 'planted frames, worst step mm, whole drift mm, sole height mm:', *tot)
