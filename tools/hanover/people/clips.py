"""Movements. Worked out with the feet pinned to the ground, then stored as bone rotations: 32 frames, each 19 quaternions (x y z w) and the place of the pelvis."""
import numpy as np
from body import Body, BONES, PARENT, ID
b = Body('m'); J = b.J; NF = 32; LEG = float(b.hip[1] - b.ankle[1])
def qa(ax, d): a = np.radians(d) / 2; v = np.zeros(4); v['xyz'.index(ax)] = np.sin(a); v[3] = np.cos(a); return v
def qm(a, c): ax, ay, az, aw = a; bx, by, bz, bw = c; return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])
def qc(a): return a * np.array([-1, -1, -1, 1])
def qr(q, v): t = 2 * np.cross(q[:3], v); return v + q[3] * t + np.cross(q[:3], t)
def E(x=0, y=0, z=0): return qm(qm(qa('y', y), qa('x', x)), qa('z', z))          # yaw, then pitch (+ bends forward), then roll
def between(a, c): a = a / np.linalg.norm(a); c = c / np.linalg.norm(c); v = np.cross(a, c); w = 1 + a @ c; q = np.array([*v, w]); return q / np.linalg.norm(q)
def fk(Q, off):
    R, P = [None] * 19, [None] * 19
    for i in range(19):
        p = PARENT[i]; R[i] = Q[i] if p < 0 else qm(R[p], Q[i]); P[i] = J[0] + off if p < 0 else P[p] + qr(R[p], J[i] - J[p])
    return R, P
def ik(root, mid, end, target, pole, Rp):       # two bones: world rotations of the upper and lower one, so that end reaches target, bending towards pole
    a, c = np.linalg.norm(mid - root), np.linalg.norm(end - mid); return a, c
def limb(Q, off, up, target, pole):
    """turns bones up and up+1 so that joint up+2 stands at target, knee or elbow towards pole"""
    R, P = fk(Q, off); r = P[up]; a, c = np.linalg.norm(J[up + 1] - J[up]), np.linalg.norm(J[up + 2] - J[up + 1]); d = target - r; L = np.clip(np.linalg.norm(d), .15, (a + c) * .9985); u = d / np.linalg.norm(d); x = (a * a - c * c + L * L) / (2 * L); h = np.sqrt(max(a * a - x * x, 0)); n = pole - u * (pole @ u); n /= np.linalg.norm(n); mid = r + u * x + n * h; end = r + u * L
    # keep the twist of the bone by aiming both the bone and the pole
    def aim(rest, now, side0, side1): q = between(rest, now); s = qr(q, side0); ax = now / np.linalg.norm(now); s = s - ax * (s @ ax); t = side1 - ax * (side1 @ ax); an = np.arctan2(np.cross(s, t) @ ax, s @ t); return qm(np.array([*(ax * np.sin(an / 2)), np.cos(an / 2)]), q)
    z = np.array([0, 0, -1. if up < 11 else 1.]); W0 = aim(J[up + 1] - J[up], mid - r, z, n); W1 = aim(J[up + 2] - J[up + 1], end - mid, z, n); p = PARENT[up]; Q[up] = qm(qc(R[p]), W0); Q[up + 1] = qm(qc(W0), W1); return W1
def base(): return [np.array([0, 0, 0, 1.]) for _ in range(19)]
AR = {1: ('armL', 'foreL', 'handL'), -1: ('armR', 'foreR', 'handR')}
def arm(Q, s, fwd=0, out=6, bend=12, twist=0, hand=(0, 0, 0)):
    """fwd: swing forward; out: away from the body; bend: elbow; twist: turns the forearm inwards. s: 1 left, -1 right"""
    a, f, h = (ID[n] for n in AR[s]); Q[a] = qm(qa('x', -fwd), qm(qa('z', -s * (20 - out)), qa('y', -s * twist))); ax = np.array([1, 0, 0.]); d = np.radians(-bend) / 2; Q[f] = np.array([*(ax * np.sin(d)), np.cos(d)]); Q[h] = E(*hand)
G = 2 * np.pi; ss = lambda a, c, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
def track(t, K): X = np.array([k[0] for k in K] + [K[0][0] + 1]); Y = np.array([k[1] for k in K] + [K[0][1]]); X = np.concatenate([X[-3:-1] - 1, X, X[1:3] + 1]); Y = np.concatenate([Y[-3:-1], Y, Y[1:3]]); m = np.gradient(Y, X); i = np.clip(np.searchsorted(X, t) - 1, 0, len(X) - 2); h = X[i + 1] - X[i]; u = (t - X[i]) / h; return (2 * u ** 3 - 3 * u * u + 1) * Y[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (-2 * u ** 3 + 3 * u * u) * Y[i + 1] + (u ** 3 - u * u) * h * m[i + 1]
A0, HEEL, BALL = b.ankle, np.array([.101, 0, -.075]), np.array([.106, 0, .118])
def walk(stride=1.42, st=.61, lift=.055, swing=19, width=.055, bob=.018, sway=.022, lean=3, stoop=0, hipz=4, chest=6, elbow=12, out=7, hs=20, to=52, crouch=.0, armf=0, run=False):
    F = []
    for i in range(NF):
        t = i / NF; Q = base(); T = []
        for s, ph in ((1, t), (-1, (t + .5) % 1)):
            zc = stride * (st / 2 - ph)                                      # where a point under the body at mid-stance is now
            def foot(ph, ref):                                               # stance: the heel, the sole, then the ball stays put
                z = stride * (st / 2 - ph); pit = -hs * (1 - ss(0, .13, ph)) + to * ss(.36, st, ph) ** 1.35; r = qa('x', pit); c = HEEL if pit < 0 else BALL; p = c + qr(r, A0 - c) + np.array([0, 0, z]); return pit, p
            if ph < st: pit, an = foot(ph, 0); toe = -max(pit, 0) * .92
            else:
                u = (ph - st) / (1 - st); p0, a0 = foot(st - 1e-6, 0); p1, a1 = foot(0, 0); e = 1e-3; v0 = (a0 - foot(st - e, 0)[1]) / e * (1 - st); v1 = (foot(e, 0)[1] - a1) / e * (1 - st); H = lambda A, B, m0, m1: (2 * u ** 3 - 3 * u * u + 1) * A + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * B + (u ** 3 - u * u) * m1
                an = H(a0, a1, v0 * np.array([1, .35, 1]), v1 * np.array([1, .2, 1])); an[1] += lift * np.sin(np.pi * u) ** 2 * (1 - .55 * u); pit = p0 + (p1 - p0) * ss(0, .92, u); toe = -max(pit, 0) * .92 * (1 - ss(0, .35, u))
            an = an.copy(); an[0] = width; T.append((s, an * np.array([s, 1, 1]), pit, toe))
        c = np.cos(G * t); y = -bob * np.cos(2 * G * (t - .055)) * (-1 if run else 1) - .022 - crouch; dx = sway * np.sin(G * (t - .0)) ; off = np.array([dx, y, 0]); yaw = hipz * 1.1 * c
        Q[0] = E(lean * .4, -yaw, hipz * .75 * np.sin(G * (t - .02))); Q[1] = E(lean * .3 + stoop * .5, yaw * .7 + chest * .35 * c, -hipz * .4 * np.sin(G * t)); Q[2] = E(lean * .3 + stoop * .5, yaw * .3 + chest * .65 * c, -hipz * .35 * np.sin(G * t)); Q[3] = E(-stoop * .35, -chest * .5 * c); Q[4] = E(-lean - stoop * .45, -chest * .5 * c)
        for s, an, pit, toe in T:
            up = ID['thighL' if s > 0 else 'thighR']; W = limb(Q, off, up, an, np.array([s * .10, 0, 1.])); Q[up + 2] = qm(qc(W), qm(qa('x', pit), qa('y', s * 3))); Q[up + 3] = qa('x', toe)
        for s in (1, -1): k = -s * np.cos(G * (t - .03)); arm(Q, s, swing * k + armf, out, elbow + (elbow * .55 + 5) * max(-.4, k) , 12, (0, 0, 0))
        F.append((Q, off))
    return F, stride
def feet(Q, off, L, Rf, tl=0, tr=0, kn=(.22, -.22)):    # both feet flat where they are told: x, z, turned out by degrees
    for s, (x, z), n, tw in ((1, L, 'thighL', tl), (-1, Rf, 'thighR', tr)): up = ID[n]; W = limb(Q, off, up, np.array([x, A0[1], z + A0[2]]), np.array([kn[0] if s > 0 else kn[1], 0, 1.])); Q[up + 2] = qm(qc(W), qa('y', tw)); Q[up + 3] = np.array([0, 0, 0, 1.])
def still(fn): return [fn(i / NF, np.sin(G * i / NF), np.cos(G * i / NF), np.sin(2 * G * i / NF + 1)) for i in range(NF)], 0
def idleA(t, s, c, s2):                         # weight on the right leg, arms down
    Q = base(); off = np.array([-.045 + .008 * s, -.022 + .002 * c, .0]); Q[0] = E(0, -4, -3.5 - s * .5); Q[1] = E(1, 2, 3 + .5 * s); Q[2] = E(1.5 + .5 * s2, 1, 1.5); Q[3] = E(1, 2); Q[4] = E(-2, 4 * s, 1); feet(Q, off, (.17, .05), (-.085, -.01), 22, -6); arm(Q, 1, 2 + s, 7, 16, 18); arm(Q, -1, -1 + s, 6, 13, 16); return Q, off
def idleB(t, s, c, s2):                         # arms folded
    Q = base(); off = np.array([.03 + .006 * s, -.018, -.01]); Q[0] = E(0, 3, 2.4); Q[1] = E(-1, -1, -2); Q[2] = E(2 + .5 * s2, -1, -1); Q[4] = E(1, 6 * s + 3 * c); feet(Q, off, (.10, .0), (-.155, .06), 6, -20); R, P = fk(Q, off)
    for sd, tg in ((1, (-.100, 1.225, .155)), (-1, (.095, 1.190, .190))): up = ID[AR[sd][0]]; limb(Q, off, up, np.array(tg), np.array([sd * .8, -.6, -.35])); Q[up + 2] = E(0, sd * -52, sd * 6)
    return Q, off
def idleH(t, s, c, s2):                         # one hand on the hip
    Q = base(); off = np.array([.045 + .006 * s, -.022, .0]); Q[0] = E(0, 5, 4); Q[1] = E(0, -2, -3); Q[2] = E(1, -2, -2); Q[4] = E(-1, 7 * s, -1); feet(Q, off, (.09, -.01), (-.17, .06), 6, -24); limb(Q, off, ID['armR'], np.array([-.185, 1.035, .055]), np.array([-1, 0, -.45])); Q[ID['handR']] = E(0, 20, 30); arm(Q, 1, 3 + s, 7, 15, 15); return Q, off
def talk(t, s, c, s2):                          # explaining with both hands
    Q = base(); off = np.array([-.035 + .012 * s, -.02, 0]); Q[0] = E(0, -3 + 2 * s, -2.5); Q[1] = E(1, 2, 2); Q[2] = E(2 + s2, 3 * s, 1); Q[3] = E(1); Q[4] = E(-1 + 3 * s2, 5 * s, 2 * c); feet(Q, off, (.155, .04), (-.09, .0), 18, -8); a = np.sin(3 * G * t) * (.5 + .5 * s); arm(Q, 1, 16 + 9 * a, 10, 74 + 14 * a, 12, (0, 20, 0)); arm(Q, -1, 10 + 7 * np.sin(2 * G * t + 1), 9, 62 + 16 * np.sin(2 * G * t + 2), 8, (0, -15, 0)); return Q, off
def sit(t, s, c, s2, lean=0, wide=.12):         # on a bench, seat .45 m up; the place is that of the feet
    Q = base(); off = np.array([0, .515 - J[0][1], -.40]); Q[0] = E(-9 + lean); Q[1] = E(4 + lean * .4, 2 * s, 0); Q[2] = E(6 + .5 * s2 + lean * .4, 2 * s); Q[3] = E(1); Q[4] = E(-2 - lean, 9 * s, 0); feet(Q, off, (wide, .04), (-wide * .95, -.02), 12, -10, (.12, -.12))
    for sd in (1, -1): limb(Q, off, ID[AR[sd][0]], np.array([sd * .10, .64, -.115 + .02 * sd]), np.array([sd * .9, -.3, -.6])); Q[ID[AR[sd][2]]] = E(16, 0, sd * 14)
    return Q, off
EYE = np.array([0, .097, .092])                 # from the joint of the head to between the eyes
def seat(turn=0., drive=True, s=0., s2=0.):     # in a vehicle, the heels at 0; turn: the steering wheel, degrees to the left
    Q = base(); off = np.array([0, .36 - J[0][1], 0]); Q[0] = E(-17); Q[1] = E(3 + .4 * s, -turn * .03, 0); Q[2] = E(6 + .5 * s, -turn * .03, 0); Q[3] = E(5); Q[4] = E(1 + .5 * s2, 0, 0)
    for sd, n, x, z, tilt in ((1, 'thighL', .17, .70, -28), (-1, 'thighR', -.10, .76, -34)):
        up = ID[n]; W = limb(Q, off, up, np.array([x, .10, z]), np.array([sd * .16, 1, .25])); Q[up + 2] = qm(qc(W), E(tilt, sd * 6)); Q[up + 3] = np.array([0, 0, 0, 1.])
    R, P = fk(Q, off); eye = P[4] + qr(R[4], EYE)
    if drive:
        hub = eye + np.array([0, -.345, .50]); t = np.radians(24)
        for sd in (1, -1):
            a = np.radians(14 + turn * sd * -1); r = np.array([sd * np.cos(a), np.sin(a) * np.cos(t), np.sin(a) * np.sin(t)]) * .185; limb(Q, off, ID[AR[sd][0]], hub + r + np.array([sd * .012, -.02, -.085]), np.array([sd * .8, -1, -.35])); Q[ID[AR[sd][2]]] = E(-8, 0, sd * (6 + 0 * a))
    else:
        for sd in (1, -1): limb(Q, off, ID[AR[sd][0]], np.array([sd * .10, .50 + .003 * s, .30 + .03 * sd]), np.array([sd * .9, -.5, -.6])); Q[ID[AR[sd][2]]] = E(14, 0, sd * 12)
    return Q, off
def seateye(): Q, off = seat(); R, P = fk(Q, off); return (P[4] + qr(R[4], EYE)).tolist()
def mow(F):                                     # pushing: both hands on the bar
    for Q, off in F:
        for sd in (1, -1): limb(Q, off, ID[AR[sd][0]], np.array([sd * .215, 1.00, .42]), np.array([sd * .5, -.8, -.5])); Q[ID[AR[sd][2]]] = E(-45, 0, 0)
    return F
def garden(t, s, c, s2):                        # kneeling on one knee, working the soil
    Q = base(); off = np.array([0, -.49, -.12]); Q[0] = E(26 + 2 * s); Q[1] = E(16); Q[2] = E(14 + 2 * s2, 6 * s); Q[3] = E(-6); Q[4] = E(-8, 8 * s); feet(Q, off, (.13, .22), (-.10, -.30), 8, 0); up = ID['thighR']; W = limb(Q, off, up, np.array([-.11, .10, -.62]), np.array([-.05, -1, .55])); Q[up + 2] = qm(qc(W), qa('x', 62)); Q[up + 3] = qa('x', -58)
    for sd, tg in ((1, (.10 + .03 * s, .13 + .03 * c, .56 + .04 * s)), (-1, (-.09, .10 + .06 * max(0, np.sin(2 * G * t)), .52 + .09 * np.cos(2 * G * t)))): limb(Q, off, ID[AR[sd][0]], np.array(tg), np.array([sd * .9, .1, -.6])); Q[ID[AR[sd][2]]] = E(20)
    return Q, off
def dodge(t, s, c, s2):                         # startled: knees soft, arms up a little
    Q = base(); off = np.array([0, -.065, -.03]); Q[0] = E(6); Q[1] = E(8); Q[2] = E(6); Q[4] = E(-12); feet(Q, off, (.16, .10), (-.15, -.10), 12, -14); arm(Q, 1, 34, 30, 72, 10); arm(Q, -1, 30, 32, 78, 10); return Q, off
# arms on their own, laid over any of the above: only one side is taken from these
def hold(fl, fr):
    def g(t, s, c, s2): Q = base(); fl(Q, s); fr(Q, s); return Q, np.zeros(3)
    return still(g)
def reach(sd, tg, pole, hand): return lambda Q, s: (limb(Q, np.zeros(3), ID[AR[sd][0]], np.array(tg) + np.array([0, .004 * s, 0]), np.array(pole)), Q.__setitem__(ID[AR[sd][2]], E(*hand)))
SEATED = dict(drive=lambda: ([seat(-60 + 120 * i / (NF - 1)) for i in range(NF)], 0), ride=lambda: still(lambda t, s, c, s2: seat(0, False, s, s2)))      # drive: the frame is how far the wheel is turned, 0 right, 31 left
CLIPS = dict(
    walk=lambda: walk(), walkf=lambda: walk(1.40, swing=18, width=.030, hipz=6.5, sway=.018, elbow=15, out=9, lean=2, bob=.017), old=lambda: walk(.92, st=.68, lift=.03, swing=10, width=.07, sway=.026, stoop=11, lean=5, hipz=3, chest=3, elbow=24, hs=9, to=30, bob=.008, crouch=.02),
    jog=lambda: walk(1.95, st=.42, lift=.16, swing=34, width=.04, lean=9, bob=.030, elbow=78, hs=8, to=58, crouch=.045, run=True, chest=9), idle=lambda: still(idleA), fold=lambda: still(idleB), hip=lambda: still(idleH), talk=lambda: still(talk), sit=lambda: still(sit), sitl=lambda: still(lambda *a: sit(*a, lean=14, wide=.16)), mow=lambda: (lambda w: (mow(w[0]), w[1]))(walk(1.05, st=.66, swing=0, lean=13, sway=.02, hs=12, to=40)), garden=lambda: still(garden), dodge=lambda: still(dodge),
    phone=lambda: hold(reach(1, (.075, 1.20, .29), (.8, -.7, -.3), (0, 10, 30)), reach(-1, (-.06, 1.22, .30), (-.8, -.7, -.3), (0, -10, -30))), cup=lambda: hold(reach(1, (.20, 1.11, .27), (.7, -.8, -.4), (0, 0, 0)), reach(-1, (-.20, 1.11, .27), (-.7, -.8, -.4), (0, 0, 0))), bag=lambda: hold(lambda Q, s: arm(Q, 1, 1 + s * 2, 8, 5, 4), lambda Q, s: arm(Q, -1, 1 - s * 2, 8, 5, 4)),
    brolly=lambda: hold(reach(1, (.13, 1.20, .24), (.8, -.8, -.3), (0, 0, 0)), reach(-1, (-.13, 1.20, .24), (-.8, -.8, -.3), (0, 0, 0))), pocket=lambda: hold(reach(1, (.205, .985, .035), (1, 0, -.6), (0, 0, 14)), reach(-1, (-.205, .985, .035), (-1, 0, -.6), (0, 0, -14))), lead=lambda: hold(reach(1, (.24, 1.02, .30), (.6, -.8, -.5), (0, 0, 0)), reach(-1, (-.24, 1.02, .30), (-.6, -.8, -.5), (0, 0, 0))), call=lambda: hold(reach(1, (.115, 1.585, .055), (.75, -.65, .1), (0, -30, 0)), reach(-1, (-.115, 1.585, .055), (-.75, -.65, .1), (0, 30, 0))))
def all_clips():
    o = {}
    for n, f in {**CLIPS, **SEATED}.items():
        F, st = f(); a = np.array([[*Q, [*off, 1]] for Q, off in F], np.float32)
        for i in range(19):
            for t in range(1, NF):
                if a[t, i] @ a[t - 1, i] < 0: a[t, i] *= -1
        o[n] = (a, st)
    return o
