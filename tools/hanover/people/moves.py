"""Movements for near misses and tumbles, and small gestures: python moves.py writes data/moves.bin (32 frames each, like the clips of people.bin, which stays as it is).
Slapstick, for all audiences: somebody goes over, sits there dazed, gets up, brushes the dust off and shakes a fist.   python moves.py show out.png [names]: strips to look at"""
import sys, json, struct, numpy as np, clips as C
from clips import E, qa, qm, qr, qc, fk, limb, feet, base, arm, still, idleA, ID, AR, NF, G
J = C.J
def leg(Q, s, fwd=0, knee=0, out=3, foot=0):
    n = ID['thighL' if s > 0 else 'thighR']; Q[n] = qm(qa('z', s * out), qa('x', -fwd)); Q[n + 1] = qa('x', knee); Q[n + 2] = qa('x', foot)
RAD = {'pelvis': .115, 'spine': .10, 'chest': .12, 'foreL': .045, 'foreR': .045, 'handL': .05, 'handR': .05, 'shinL': .06, 'shinR': .06, 'footL': .085, 'footR': .085, 'toeL': .03, 'toeR': .03}
def ground(Q, off, lift=0.):                    # the lowest part of the body touches the ground, or hangs lift above it
    R, P = fk(Q, np.array([off[0], 0, off[2]])); lo = min(P[ID[n]][1] - r for n, r in RAD.items()); hd = P[ID['head']] + qr(R[ID['head']], np.array([0, .11, 0])); lo = min(lo, hd[1] - .12)
    for n in ('handL', 'handR'): lo = min(lo, (P[ID[n]] + qr(R[ID[n]], np.array([0, -.10, 0])))[1] - .02)
    return np.array([off[0], lift - lo, off[2]])
def pose(pel=(0, 0, 0), spine=0, chest=0, neck=0, head=(0, 0, 0), L=(0, 8, 12), R=(0, 8, 12), l=(0, 0), r=(0, 0), x=0, z=0, lift=0, spread=3):      # arms: forward, out, elbow; legs: forward, knee (, foot)
    Q = base(); Q[0] = E(*pel); Q[1] = E(spine); Q[2] = E(chest); Q[3] = E(neck); Q[4] = E(*head); arm(Q, 1, *L); arm(Q, -1, *R); leg(Q, 1, l[0], l[1], spread, *l[2:]); leg(Q, -1, r[0], r[1], spread, *r[2:]); return Q, np.array([x, 0, z]), lift
def slerp(a, b, t):
    if a @ b < 0: b = -b
    q = a + (b - a) * t; return q / np.linalg.norm(q)
def play(K):                                    # K: [time 0 to 1, pose], eased from one to the next
    o = []
    for i in range(NF):
        t = i / (NF - 1); k = max(j for j in range(len(K)) if K[j][0] <= t + 1e-9); k = min(k, len(K) - 2); a, b = K[k], K[k + 1]; u = (t - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u); (qa_, oa, la), (qb, ob, lb) = a[1], b[1]; Q = [slerp(p, q, u) for p, q in zip(qa_, qb)]; o.append((Q, ground(Q, oa + (ob - oa) * u, la + (lb - la) * u)))
    return o, 0
def stand():
    Q, off = idleA(0, 0, 1, 0); return Q, off, 0.
def seated(s=0., c=0.):                         # on the ground, legs out, one hand at the head, the other behind
    Q, o, l = pose((-16, 0, 2), 12, 14, 6, (14 + 5 * c, 10 * s, 9 * s), l=(66, 14, -8), r=(80, 52, 6), z=-.22, spread=9); off = ground(Q, o); limb(Q, off, ID['armL'], np.array([.27, .10, -.46]), np.array([.6, .2, -1.])); Q[ID['handL']] = E(-60, 0, 0)
    R, P = fk(Q, off); h = P[ID['head']] + qr(R[ID['head']], np.array([-.085, .16, .03])); limb(Q, off, ID['armR'], h, np.array([-1, -.4, .3])); Q[ID['handR']] = E(20, 0, 30); return Q, np.array([0, 0, -.22]), 0.
PRONE = pose((82, 0, 0), -14, -16, -10, (-18, 0, 0), (120, 26, 82), (112, 30, 88), (2, 6, 40), (0, 14, 40), z=-.1, spread=7)
FALL = [[0, pose((-6, 0, 0), 4, 4, 0, (-8, 0, 0), (46, 40, 60), (38, 46, 70), (14, 20), (4, 12))],
        [.16, pose((-34, 8, 6), 6, 6, 4, (10, 0, 0), (60, 95, 30), (30, 105, 36), (58, 30), (38, 54), z=-.05, lift=.30)],
        [.36, pose((-74, 6, 4), 14, 14, 10, (18, 0, 0), (40, 100, 20), (20, 100, 24), (72, 24), (50, 40), z=-.25, lift=.05)],
        [.52, pose((-96, 0, 0), 16, 16, 12, (20, 0, 0), (30, 104, 16), (20, 104, 16), (92, 34), (70, 62), z=-.40, spread=12)],
        [.68, pose((-84, 0, 0), 18, 18, 12, (20, 0, 0), (40, 80, 30), (36, 80, 30), (104, 50), (86, 70), z=-.34, spread=12)],
        [.86, pose((-40, 0, 0), 20, 18, 8, (14, 0, 0), (30, 40, 40), (50, 40, 60), (74, 24), (84, 54), z=-.25, spread=10)], [1, seated()]]
DIVE = [[0, pose((16, 0, 0), 10, 8, 0, (-20, 0, 0), (50, 20, 60), (40, 20, 60), (50, 66), (10, 40))],
        [.16, pose((46, 0, 0), 4, 2, 0, (-34, 0, 0), (140, 18, 20), (130, 18, 24), (30, 50), (-22, 20, 40), lift=.16)],
        [.36, pose((82, 0, 0), -8, -6, -8, (-26, 0, 0), (168, 16, 8), (160, 18, 10), (-6, 16, 46), (-16, 26, 46), lift=.34)],
        [.54, pose((88, 0, 0), -14, -14, -10, (-20, 0, 0), (165, 20, 14), (155, 24, 20), (-14, 30, 46), (-8, 44, 46), z=-.05)],
        [.74, pose((84, 0, 0), -10, -10, -6, (-10, 0, 0), (150, 24, 40), (140, 28, 46), (0, 34, 46), (-2, 10, 46), z=-.1)], [1, PRONE]]
UP = [[0, seated()], [.26, pose((8, 0, 0), 22, 16, 4, (-10, 0, 0), (40, 18, 30), (46, 18, 30), (96, 118, 6), (100, 104, 0), z=-.16, spread=9)], [.50, pose((40, 0, 0), 20, 14, 0, (-26, 0, 0), (52, 14, 40), (54, 14, 40), (128, 112, -10), (96, 124, 24), z=-.04, spread=7)],
      [.74, pose((36, 0, 0), 14, 10, 0, (-24, 0, 0), (36, 12, 30), (36, 12, 30), (66, 52, -16), (42, 54, 0), spread=5)], [1, stand()]]
UPP = [[0, PRONE], [.26, pose((72, 0, 0), 2, 0, -8, (-30, 0, 0), (84, 10, 12), (84, 10, 12), (62, 84, 40), (58, 84, 40), z=-.1, spread=6)], [.50, pose((52, 0, 0), 10, 6, -6, (-30, 0, 0), (60, 14, 30), (54, 14, 26), (110, 96, -6), (36, 92, 46), spread=6)],
       [.74, pose((38, 0, 0), 14, 10, 0, (-26, 0, 0), (34, 12, 34), (34, 12, 34), (70, 56, -14), (36, 58, 12), spread=5)], [1, stand()]]
def dust(t, s, c, s2):                          # brushing the trousers, one hand after the other
    Q = base(); off = np.array([.01 * s, -.05, -.07]); Q[0] = E(20, 0, 1.5 * s); Q[1] = E(16); Q[2] = E(12, 5 * s); Q[4] = E(4, 6 * s); feet(Q, off, (.14, .06), (-.13, -.05), 12, -12)
    for sd in (1, -1): a = np.sin(3 * G * t + (0 if sd > 0 else 2.2)); limb(Q, off, ID[AR[sd][0]], np.array([sd * (.235 + .015 * a), .62 + .12 * a, .13 - .02 * a]), np.array([sd * 1., .3, -.5])); Q[ID[AR[sd][2]]] = E(-10 + 14 * a, 0, sd * 8)
    return Q, off
def fist(t, s, c, s2):                          # the fist goes up and down, the other hand on the hip
    Q = base(); a = np.sin(4 * G * t); off = np.array([.035, -.022, 0]); Q[0] = E(3, 6, 3); Q[1] = E(3, -2, -2); Q[2] = E(4 + a, -4, -2); Q[4] = E(-6 + 2 * a, 5 * s); feet(Q, off, (.13, .10), (-.13, -.03), 14, -18); limb(Q, off, ID['armL'], np.array([.205, 1.035, .045]), np.array([1, 0, -.45])); Q[ID['handL']] = E(0, -20, -30)
    limb(Q, off, ID['armR'], np.array([-.30, 1.66 + .055 * a, .27 + .05 * a]), np.array([-.9, -.7, -.1])); Q[ID['handR']] = E(16 * a - 8, 0, 0); return Q, off
def huh(t, s, c, s2):                           # what was that: both hands out
    Q = base(); a = .5 + .5 * np.sin(2 * G * t); off = np.array([0, -.03, -.01]); Q[0] = E(2, 2 * s); Q[1] = E(1); Q[2] = E(1 - 2 * a); Q[4] = E(-3, 10 * np.sin(G * t), 5 * np.sin(2 * G * t + .5)); feet(Q, off, (.15, .05), (-.14, -.02), 14, -14)
    for sd in (1, -1): limb(Q, off, ID[AR[sd][0]], np.array([sd * (.40 + .05 * a), 1.08 + .09 * a, .24]), np.array([sd * .5, -1, -.5])); Q[ID[AR[sd][2]]] = E(-20, sd * -70, sd * 40)
    return Q, off
def wave(t, s, c, s2):                          # a thank you to the driver
    Q, off = idleA(t, s, c, s2); a = np.sin(3 * G * t); limb(Q, off, ID['armR'], np.array([-.34 + .055 * a, 1.70, .15]), np.array([-1, -.8, -.1])); Q[ID['handR']] = E(0, 0, 12 * a); return Q, off
def peer(t, s, c, s2):                          # into a shop window, a hand against the light
    Q = base(); off = np.array([.02 * s, -.03, -.06]); Q[0] = E(9); Q[1] = E(8); Q[2] = E(6, 4 * s); Q[4] = E(-6, 8 * s); feet(Q, off, (.12, .05), (-.11, -.03), 10, -10); arm(Q, 1, 4 + s, 8, 18, 14); R, P = fk(Q, off); limb(Q, off, ID['armR'], P[ID['head']] + qr(R[ID['head']], np.array([-.085, .165, .125])), np.array([-1, -.5, .2])); Q[ID['handR']] = E(0, 0, 70); return Q, off
def gasp(t, s, c, s2):                          # both hands to the mouth
    Q = base(); off = np.array([0, -.03, -.03]); Q[0] = E(-3); Q[1] = E(3); Q[2] = E(5 + s2); Q[4] = E(4, 3 * s); feet(Q, off, (.11, .03), (-.11, -.05), 10, -12); R, P = fk(Q, off)
    for sd in (1, -1): limb(Q, off, ID[AR[sd][0]], P[ID['head']] + qr(R[ID['head']], np.array([sd * .085, -.075, .125])), np.array([sd * .7, -1, .1])); Q[ID[AR[sd][2]]] = E(-10, sd * 10, sd * 30)
    return Q, off
def daze(t, s, c, s2): Q, o, l = seated(s, c); return Q, ground(Q, o)
MOVES = dict(fall=lambda: play(FALL), dive=lambda: play(DIVE), up=lambda: play(UP), upp=lambda: play(UPP), daze=lambda: still(daze), dust=lambda: still(dust), fist=lambda: still(fist), huh=lambda: still(huh), wave=lambda: still(wave), peer=lambda: still(peer), gasp=lambda: still(gasp))
def table():
    o = {}
    for n, f in MOVES.items():
        F, st = f(); a = np.array([[*Q, [*off, 1]] for Q, off in F], np.float32)
        for i in range(19):
            for t in range(1, NF):
                if a[t, i] @ a[t - 1, i] < 0: a[t, i] *= -1
        o[n] = (a, st)
    return o
if __name__ == '__main__':
    T = table()
    if sys.argv[1:2] == ['show']:
        import cv2; from pose import posed; from show import raster, rot; ps = 'm_head0,m_short,m_tee,m_jeans,m_hrl,m_hrr'.split(','); I = []
        for n in (sys.argv[3].split(',') if len(sys.argv) > 3 else T):
            r = [raster(*posed(ps, T[n][0], k, 1, 'm'), rot('y', float(sys.argv[4]) if len(sys.argv) > 4 else 55), (0, .80, 0), 300, 330, 500) for k in ((0, 4, 8, 12, 16, 20, 25, 31) if n in ('fall', 'dive', 'up', 'upp') else (0, 3, 6, 9, 12, 16, 20, 26))]; I.append(np.concatenate(r, 1))
        cv2.imwrite(sys.argv[2], (np.concatenate(I, 0)[..., ::-1] * 255).astype(np.uint8))
    else:
        h = json.dumps(list(T)).encode(); h += b' ' * (-(len(h) + 4) % 4); q = np.round(np.concatenate([a.reshape(-1, 4) for a, _ in T.values()]) * 32000).clip(-32767, 32767).astype('<i2'); open('../../../apps/hanover/data/moves.bin', 'wb').write(struct.pack('<I', len(h)) + h + q.tobytes()); print(list(T), len(h) + q.nbytes + 4, 'bytes')
