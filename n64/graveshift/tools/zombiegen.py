#!/usr/bin/env python3
"""The zombie: a rigged body skinned here, on the PC, and stored as ready-made vertex frames.

The console then only picks a frame, so a crowd costs no CPU time. Faces +z, y up, 256 units per metre.
  zombiegen.py OUT.zmb OUT.h [preview.png]"""
import math, struct, sys
import numpy as np
from meshlib import Part, batches, pack_normal, s16
U = 256.0
BONES = dict(pelvis=(None, (0, .95, 0)), spine=('pelvis', (0, .12, 0)), chest=('spine', (0, .20, 0)), head=('chest', (0, .27, .01)), jaw=('head', (0, .05, .02)))
for s, x in (('L', 1), ('R', -1)):
    BONES |= {'arm'+s: ('chest', (.20*x, .17, 0)), 'fore'+s: ('arm'+s, (.03*x, -.29, 0)), 'hand'+s: ('fore'+s, (0, -.26, 0)), 'thigh'+s: ('pelvis', (.105*x, -.04, 0)), 'shin'+s: ('thigh'+s, (0, -.43, 0)), 'foot'+s: ('shin'+s, (0, -.41, 0))}
NAMES = list(BONES); BI = {n: i for i, n in enumerate(NAMES)}
def rot(x, y, z):
    cx, sx, cy, sy, cz, sz = (f(v) for v in (x, y, z) for f in (math.cos, math.sin))
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])@np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
REST = {}
for n in NAMES: p, o = BONES[n]; REST[n] = np.array(o, float)+(REST[p] if p else 0)

def pose(P, root=(0, 0, 0), ground=True):
    """P: bone -> euler (radians). +x pitches the top of a bone forward, so a hanging limb swings back. -> matrices, positions"""
    R, T = {}, {}
    for n in NAMES:
        p, o = BONES[n]; r = rot(*P.get(n, (0, 0, 0)))
        if p: R[n] = R[p]@r; T[n] = T[p]+R[p]@np.array(o)
        else: R[n] = r; T[n] = np.array(o)+root
    if ground:
        lo = min(min((T['foot'+s]+R['foot'+s]@np.array(v))[1] for v in ((0, -.07, -.07), (0, -.07, .17))) for s in 'LR')
        for n in NAMES: T[n] = T[n]-np.array([0, lo, 0])
    return R, T

# ------------------------------------------------------------------ mesh
class Mesh:
    def __init__(s): s.p, s.w, s.uv, s.c, s.tri = [], [], [], [], []      # tri: (part, a, b, c)
    def v(s, p, w, uv, c=1.): s.p.append(p); s.w.append(w); s.uv.append(uv); s.c.append(c); return len(s.p)-1
B_, L_, H_ = 0, 1, 2      # parts: torso and arms, legs, head

def tube(m, part, rings, n, uvf, closed=True, cap0=None, cap1=None, phase=0.):
    """rings: (centre, right vec, front vec, weights, v, shade); uvf(angle, v) -> uv. Angle 0 = front, grows to the body's left (+x)."""
    prev = None; k = n+1 if closed else n
    for c, rx, rz, w, v, sh in rings:
        cur = []
        for i in range(n+1 if not closed else n):
            a = (i/n*2-1)*math.pi+phase; p = np.array(c)+np.array(rx)*math.sin(a)+np.array(rz)*math.cos(a); cur.append(m.v(p, w, uvf(a, v), sh))
        if prev:
            for i in range(n):
                a, b = i, (i+1) % len(cur); m.tri += [(part, prev[a], prev[b], cur[b]), (part, prev[a], cur[b], cur[a])]
        prev = cur
        if cap0 is not None and cur[0] == min(cur) and rings[0][0] is c:
            q = m.v(np.array(cap0[0]), w, cap0[1], sh); [m.tri.append((part, q, cur[(i+1) % len(cur)], cur[i])) for i in range(n)]
    if cap1 is not None:
        q = m.v(np.array(cap1[0]), rings[-1][3], cap1[1], rings[-1][5]); [m.tri.append((part, q, prev[i], prev[(i+1) % len(prev)])) for i in range(n)]

def build(lod):
    m = Mesh(); X = lambda r: (r, 0, 0); Z = lambda r: (0, 0, r); near, far = lod == 0, lod == 2       # a triangle costs the console as much as 180 pixels, so none may be small
    # torso: front and back share the ring but not the texture
    T = [(.86, .150, .105, {'pelvis': 1}, 32, .62), (.98, .158, .112, {'pelvis': .8, 'spine': .2}, 29, .78), (1.10, .142, .102, {'spine': .8, 'pelvis': .2}, 24, .86), (1.24, .168, .118, {'spine': .4, 'chest': .6}, 16, .94), (1.38, .196, .122, {'chest': 1}, 8, 1.), (1.475, .165, .095, {'chest': 1}, 2, .96), (1.525, .062, .062, {'chest': .7, 'head': .3}, 0, .7)]
    T = [T[0], T[2], T[3], T[4], T[5], T[6]] if near else [T[0], T[4], T[6]] if far else [T[0], T[2], T[4], T[6]]
    n = 4 if near else 2 if far else 3
    for side in (0, 1):
        prev = None
        for y, rx, rz, w, v, sh in T:
            hunch = .035*max(0, (y-1.1)/.4)*(-1 if side else 0)
            cur = [m.v((math.sin(a)*rx, y, math.cos(a)*rz*(1 if not side else -1)+hunch), w, ((16+15*math.sin(a)*(1 if not side else -1)+32*side), v), sh) for a in [(i/n*2-1)*math.pi/2 for i in range(n+1)]]
            if prev:
                for i in range(n):
                    q = [(B_, prev[i], prev[i+1], cur[i+1]), (B_, prev[i], cur[i+1], cur[i])]; m.tri += q if not side else [(t[0], t[1], t[3], t[2]) for t in q]
            prev = cur
    # arms hang down; a claw of three wedges for the hand
    auv = lambda a, v: (10+8.5*math.sin(a), v)
    for s, x in (('L', 1), ('R', -1)):
        S = REST['arm'+s]; E = REST['fore'+s]; Hn = REST['hand'+s]; n = 5 if near else 3
        A = [(S+(0, .045, 0), .058, {'arm'+s: .5, 'chest': .5}, 33, .95), (S+(.012*x, -.05, 0), .066, {'arm'+s: .9, 'chest': .1}, 36, .95), (E+(0, .03, 0), .050, {'arm'+s: .6, 'fore'+s: .4}, 46, .9), (E+(0, -.07, 0), .050, {'fore'+s: 1}, 51, .95), (Hn+(0, .02, 0), .034, {'fore'+s: .6, 'hand'+s: .4}, 62, .9)]
        A = [A[0], A[2], A[3], A[4]] if near else [A[0], A[2], A[4]]
        if far: A[2] = (Hn+(0, -.11, 0), .030, {'hand'+s: 1}, 60, .9)
        tube(m, B_, [(c, X(r), Z(r), w, v, sh) for c, r, w, v, sh in A[::-1]], n, auv)
        w = {'hand'+s: 1}
        if near:
            r0 = [m.v(Hn+np.array(p), w, uv, .9) for p, uv in (((-.018, .03, .042), (21, 46)), ((-.018, .03, -.042), (31, 46)), ((.018, .03, -.042), (31, 46)), ((.018, .03, .042), (21, 46)))]
            r1 = [m.v(Hn+np.array(p), w, uv, 1.) for p, uv in (((-.022, -.08, .05), (21, 53)), ((-.022, -.08, -.05), (31, 53)), ((.022, -.08, -.05), (31, 53)), ((.022, -.08, .05), (21, 53)))]
            for i in range(4): j = (i+1) % 4; m.tri += [(B_, r0[i], r1[j], r1[i]), (B_, r0[i], r0[j], r1[j])]
            for z in (-.028, .028):
                a = [m.v(Hn+np.array(p), w, uv, .85) for p, uv in (((-.018, -.075, z-.022), (22, 54)), ((-.018, -.075, z+.022), (30, 54)), ((.02, -.075, z), (26, 54)), ((-.045*x, -.175, z*1.5), (26, 63)))]; m.tri += [(B_, a[0], a[1], a[3]), (B_, a[1], a[2], a[3]), (B_, a[2], a[0], a[3])]
        elif not far:
            a = [m.v(Hn+np.array(p), w, uv, .9) for p, uv in (((0, .02, .05), (21, 46)), ((.02, .02, -.05), (31, 46)), ((-.02, .02, -.05), (31, 50)), ((0, -.16, 0), (26, 62)))]; m.tri += [(B_, a[0], a[1], a[3]), (B_, a[1], a[2], a[3]), (B_, a[2], a[0], a[3])]
        # legs and shoes
        Hp, K, F = REST['thigh'+s], REST['shin'+s], REST['foot'+s]; luv = lambda a, v: (48+14*math.sin(a), v)
        G = [(Hp+(0, .06, 0), .082, .100, {'pelvis': .7, 'thigh'+s: .3}, 32, .6), (Hp+(.008*x, -.09, 0), .084, .095, {'thigh'+s: 1}, 37, .85), (K+(0, .06, .005), .060, .066, {'thigh'+s: .75, 'shin'+s: .25}, 44, .9), (K+(0, -.07, -.008), .058, .066, {'shin'+s: 1}, 49, .95), (F+(0, .02, 0), .050, .054, {'shin'+s: .8, 'foot'+s: .2}, 56, .85)]
        G = [G[0], G[2], G[3], G[4]] if near else [G[0], G[2], G[4]]
        tube(m, L_, [(c, X(a), Z(b), w, v, sh) for c, a, b, w, v, sh in G[::-1]], 5 if near else 3, luv)
        w = {'foot'+s: 1}; P = [((-.044, .03, -.06), (34, 58)), ((.044, .03, -.06), (44, 58)), ((.044, .03, .05), (50, 58)), ((-.044, .03, .05), (60, 58)), ((-.046, -.07, -.075), (34, 63)), ((.046, -.07, -.075), (44, 63)), ((.05, -.07, .17), (50, 63)), ((-.05, -.07, .17), (60, 63))]
        q = [m.v(F+np.array(p), w, uv, .9) for p, uv in P]
        for a, b, c, d in ((3, 2, 6, 7), (2, 1, 5, 6), (0, 3, 7, 4), (1, 0, 4, 5), (0, 1, 2, 3))[:3 if far else 5 if near else 4]: m.tri += [(L_, q[a], q[d], q[c]), (L_, q[a], q[c], q[b])]
    # head: chin to crown
    h = REST['head']; w = {'head': 1}; huv = lambda a, v: (32+a/math.pi*31.5, v)
    R = [(-.055, -.01, .050, .050, 63, .6), (.005, .012, .056, .070, 53, .8), (.055, .018, .070, .088, 44, .95), (.115, .010, .080, .096, 34, .95), (.165, .008, .082, .098, 27, 1.), (.225, -.004, .076, .090, 16, 1.), (.265, -.012, .048, .060, 6, 1.)]
    R = [R[0], R[1], R[2], R[3], R[5], R[6]] if near else [R[0], R[3], R[6]] if far else [R[0], R[2], R[4], R[6]]
    tube(m, H_, [(h+(0, y, z), X(a), Z(b), w if y > -.03 else {'head': .5, 'chest': .5}, v, sh) for y, z, a, b, v, sh in R], 7 if near else 4 if far else 5, huv, closed=False, cap1=(h+(0, .282, -.012), (32, 1)))
    if near:       # brow, nose
        q = [m.v(h+np.array(p), w, uv, 1.) for p, uv in (((-.016, .078, .098), (30, 37)), ((.016, .078, .098), (34, 37)), ((0, .072, .122), (32, 36)), ((0, .125, .102), (32, 30)))]; m.tri += [(H_, q[0], q[2], q[3]), (H_, q[2], q[1], q[3]), (H_, q[0], q[1], q[2])]
    return m

# ------------------------------------------------------------------ animation
sin, cos, pi = math.sin, math.cos, math.pi
def lerp(a, b, t): return a+(b-a)*t
def blend(A, B, t): return {k: tuple(lerp(x, y, t) for x, y in zip(A.get(k, (0, 0, 0)), B.get(k, (0, 0, 0)))) for k in {*A, *B}}
def keys(K, n):
    """K: list of (time 0..1, pose, root) smoothly blended into n frames"""
    out = []
    for i in range(n):
        t = i/(n-1); j = max(0, max((k for k in range(len(K)-1) if K[k][0] <= t), default=0)); a, b = K[j], K[j+1]; u = min(1, max(0, (t-a[0])/(b[0]-a[0]))); u = u*u*(3-2*u)
        out.append((blend(a[1], b[1], u), tuple(lerp(x, y, u) for x, y in zip(a[2], b[2]))))
    return out
def leg(P, s, a, k, f=None): P['thigh'+s] = (-a, 0, 0); P['shin'+s] = (k, 0, 0); P['foot'+s] = ((a-k)*.8 if f is None else f, 0, 0)
def walkA(t):     # classic shamble, both arms out, one lagging
    a = t*2*pi; P = {}
    leg(P, 'L', .42*sin(a)+.06, .28+.42*max(0, cos(a))); leg(P, 'R', .30*sin(a+pi)+.05, .18+.24*max(0, cos(a+pi)))
    P |= {'pelvis': (.08, .12*sin(a), .07*cos(a)), 'spine': (.14, -.1*sin(a), -.06*cos(a)), 'chest': (.16+.03*sin(2*a), -.10*sin(a), .06*cos(a)), 'head': (-.14, .14*sin(a+.6), .22+.10*sin(a))}
    P |= {'armL': (-1.28+.10*sin(a), .1, .05), 'foreL': (-.32+.10*sin(a+1), 0, 0), 'handL': (.5, 0, 0), 'armR': (-.92+.14*sin(a+2), -.1, -.10), 'foreR': (-.70+.12*sin(a+3), 0, 0), 'handR': (.7, 0, 0)}
    return P
def walkB(t):     # limp: dragging leg, one arm hanging
    a = t*2*pi; P = {}
    leg(P, 'R', .46*sin(a)+.10, .20+.55*max(0, cos(a))); leg(P, 'L', .20*sin(a+pi)-.10, .10, .25)
    P |= {'pelvis': (.05, .10*sin(a), -.12+.08*cos(a)), 'spine': (.20, 0, .16), 'chest': (.22, .16*sin(a), .10), 'head': (-.10, -.2+.1*sin(a), -.35+.08*sin(2*a))}
    P |= {'armL': (.10+.12*sin(a), 0, .10), 'foreL': (-.22, 0, 0), 'handL': (0, 0, 0), 'armR': (-1.15+.12*sin(a+1), -.2, -.1), 'foreR': (-.45+.12*sin(a+2), 0, 0), 'handR': (.6, 0, 0)}
    return P
def run(t):
    a = t*2*pi; P = {}
    for s, q in (('L', 0), ('R', pi)): leg(P, s, .72*sin(a+q)+.18, .35+.95*max(0, cos(a+q)))
    P |= {'pelvis': (.16, .18*sin(a), 0), 'spine': (.20, -.18*sin(a), 0), 'chest': (.20, -.22*sin(a), .05*cos(a)), 'head': (-.42, .24*sin(a), .12*cos(a))}
    P |= {'armL': (-1.10-.45*sin(a), .15, .12), 'foreL': (-.75+.2*cos(a), 0, 0), 'handL': (.5, 0, 0), 'armR': (-1.10+.45*sin(a), -.15, -.12), 'foreR': (-.75-.2*cos(a), 0, 0), 'handR': (.5, 0, 0)}
    return P
def sprint(t):
    a = t*2*pi; P = {}
    for s, q in (('L', 0), ('R', pi)): leg(P, s, .98*sin(a+q)+.30, .40+1.35*max(0, cos(a+q)))
    P |= {'pelvis': (.28, .24*sin(a), 0), 'spine': (.22, -.2*sin(a), 0), 'chest': (.18, -.26*sin(a), 0), 'head': (-.58, .2*sin(a), .1*cos(a))}
    P |= {'armL': (.15-1.25*sin(a), 0, .12), 'foreL': (-1.25, 0, 0), 'handL': (.2, 0, 0), 'armR': (.15+1.25*sin(a), 0, -.12), 'foreR': (-1.25, 0, 0), 'handR': (.2, 0, 0)}
    return P
def prone(t, legs=True):
    a = t*2*pi; P = {'pelvis': (1.36, .16*sin(a), .05*cos(a)), 'spine': (-.06, 0, .1*sin(a)), 'chest': (-.22, .2*sin(a), 0), 'head': (-.95, .15*sin(a), .15)}
    P |= {'armL': (-2.35+.55*sin(a), 0, .35), 'foreL': (-.55-.5*cos(a), 0, 0), 'handL': (.4, 0, 0), 'armR': (-2.35-.55*sin(a), 0, -.35), 'foreR': (-.55+.5*cos(a), 0, 0), 'handR': (.4, 0, 0)}
    leg(P, 'L', -.1+.2*sin(a), .25, .5); leg(P, 'R', -.1-.2*sin(a), .25, .5); return P
def gallop(t):    # on all fours
    a = t*2*pi; b = sin(a); P = {'pelvis': (1.22+.22*b, 0, .05*cos(a)), 'spine': (.10-.25*b, 0, 0), 'chest': (.05-.2*b, 0, 0), 'head': (-1.35+.1*b, .1*cos(a), .12*b)}
    for s, x, q in (('L', 1, 0), ('R', -1, .7)): P['arm'+s] = (-1.55-.75*sin(a+q), 0, .10*x); P['fore'+s] = (-.35-.45*max(0, cos(a+q)), 0, 0); P['hand'+s] = (-.5, 0, 0); leg(P, s, 1.45-.70*sin(a+q), .85+.6*max(0, -cos(a+q)), -.4)
    return P
idle = dict(pelvis=(.04, 0, .04), spine=(.14, 0, .04), chest=(.20, 0, .04), head=(.12, .1, .24), armL=(-.05, 0, .10), foreL=(-.25, 0, 0), armR=(.03, 0, -.10), foreR=(-.18, 0, 0), thighL=(-.06, 0, .05), shinL=(.1, 0, 0), thighR=(.04, 0, -.05), shinR=(.06, 0, 0))
W0 = walkA(.1)
up1 = W0 | dict(chest=(-.12, .45, 0), spine=(-.05, .2, 0), armR=(-2.7, -.2, -.2), foreR=(-.7, 0, 0), armL=(-1.2, .1, .1), head=(-.1, -.3, .1))
dn1 = W0 | dict(chest=(.50, -.55, 0), spine=(.30, -.2, 0), armR=(-.75, .4, .1), foreR=(-.25, 0, 0), armL=(-.9, .1, .1), head=(-.45, .3, .1))
up2 = W0 | dict(chest=(-.20, 0, 0), spine=(-.05, 0, 0), armR=(-2.5, .1, -.35), foreR=(-.8, 0, 0), armL=(-2.5, -.1, .35), foreL=(-.8, 0, 0), head=(-.3, 0, 0))
dn2 = W0 | dict(chest=(.55, 0, 0), spine=(.32, 0, 0), armR=(-.95, .3, .1), foreR=(-.2, 0, 0), armL=(-.95, -.3, -.1), foreL=(-.2, 0, 0), head=(-.65, 0, 0))
Z3 = (0, 0, 0)
attackA = [(0, W0, Z3), (.38, up1, Z3), (.62, dn1, (0, 0, .08)), (1, W0, Z3)]
attackB = [(0, W0, Z3), (.40, up2, Z3), (.62, dn2, (0, 0, .10)), (1, W0, Z3)]
fall0 = W0 | dict(chest=(-.35, .3, 0), head=(-.5, .2, .2), armL=(-1.9, .3, .6), armR=(-1.6, -.3, -.8), thighL=(-.3, 0, 0), shinL=(.5, 0, 0), thighR=(.2, 0, 0), shinR=(.4, 0, 0))
back = dict(pelvis=(-1.50, .12, 0), spine=(-.05, 0, 0), chest=(-.02, 0, .05), head=(.12, .5, .1), armL=(-.5, 0, 1.25), foreL=(-.5, 0, 0), armR=(-.2, 0, -1.0), foreR=(-.9, 0, 0), thighL=(-.35, 0, .15), shinL=(.55, 0, 0), thighR=(.0, 0, -.2), shinR=(.15, 0, 0))
backb = back | dict(armL=(-.9, 0, 1.5), thighL=(-.9, 0, .2), shinL=(1., 0, 0))
deathA = [(0, W0, Z3), (.18, fall0, (0, -.05, -.1)), (.62, backb, (0, -.80, -.55)), (.74, back, (0, -.76, -.6)), (1, back, (0, -.82, -.6))]
knees = dict(pelvis=(.10, 0, 0), spine=(.25, 0, .1), chest=(.35, 0, .1), head=(.6, .1, .2), armL=(.1, 0, .15), armR=(.05, 0, -.15), foreL=(-.2, 0, 0), foreR=(-.2, 0, 0), thighL=(-.45, 0, .1), shinL=(1.95, 0, 0), thighR=(-.35, 0, -.1), shinR=(1.85, 0, 0), footL=(.7, 0, 0), footR=(.7, 0, 0))
face = dict(pelvis=(1.52, .1, 0), spine=(.03, 0, 0), chest=(0, 0, .05), head=(-.1, .9, 0), armL=(-2.6, 0, .5), foreL=(-.4, 0, 0), armR=(-.3, 0, -.45), foreR=(-.5, 0, 0), thighL=(.05, 0, .15), shinL=(.1, 0, 0), thighR=(.0, 0, -.15), shinR=(.3, 0, 0), footL=(.9, 0, 0), footR=(.8, 0, 0))
deathB = [(0, W0, Z3), (.30, knees, (0, -.42, 0)), (.45, knees, (0, -.46, .02)), (.80, face, (0, -.82, .40)), (1, face, (0, -.83, .42))]
under = face | dict(armL=(-2.9, 0, .2), armR=(-2.9, 0, -.2), pelvis=(.25, 0, 0), head=(-.3, 0, 0))
half = dict(pelvis=(.35, 0, 0), spine=(.35, 0, 0), chest=(.3, 0, 0), head=(-.6, 0, .2), armL=(-1.2, 0, .5), foreL=(-.3, 0, 0), armR=(-1.2, 0, -.5), foreR=(-.3, 0, 0))
rise = [(0, under, (0, -2.0, 0)), (.30, under, (0, -1.25, 0)), (.58, half, (0, -.80, 0)), (.80, knees, (0, -.42, 0)), (1, W0, (0, 0, 0))]
c1 = dict(pelvis=(.5, 0, 0), spine=(.3, 0, 0), chest=(.3, 0, 0), head=(-.8, 0, 0), armL=(-1.9, 0, .1), armR=(-1.9, 0, -.1), foreL=(-.5, 0, 0), foreR=(-.5, 0, 0), thighL=(-1.5, 0, .2), shinL=(1.7, 0, 0), thighR=(-.1, 0, 0), shinR=(.6, 0, 0))
c2 = dict(pelvis=(1.05, 0, 0), spine=(.2, 0, 0), chest=(.1, 0, 0), head=(-.9, 0, 0), armL=(-1.7, 0, .1), armR=(-1.5, 0, -.1), foreL=(-.3, 0, 0), foreR=(-.6, 0, 0), thighL=(-1.6, 0, .2), shinL=(1.9, 0, 0), thighR=(-1.0, 0, -.2), shinR=(1.7, 0, 0))
climb = [(0, W0, Z3), (.3, c1, (0, .18, 0)), (.62, c2, (0, .62, 0)), (.85, knees | dict(armL=(-1., 0, 0), armR=(-1., 0, 0)), (0, -.25, 0)), (1, W0, Z3)]
def loop(f, n): return [(f(i/n), Z3) for i in range(n)]
ANIMS = [('WALKA', loop(walkA, 30), 1, 1), ('WALKB', loop(walkB, 30), 1, 1), ('RUN', loop(run, 18), 1, 1), ('SPRINT', loop(sprint, 14), 1, 1), ('CRAWL', [(p, (0, -.80, 0)) for p, _ in loop(prone, 24)], 1, 0), ('GALLOP', [(p, (0, -.22+.10*cos(i/12*2*pi), 0)) for i, (p, _) in enumerate(loop(gallop, 12))], 1, 0),
         ('ATTACKA', keys(attackA, 16), 0, 1), ('ATTACKB', keys(attackB, 16), 0, 1), ('DEATHA', keys(deathA, 18), 0, 0), ('DEATHB', keys(deathB, 20), 0, 0), ('RISE', keys(rise, 28), 0, 0), ('CLIMB', keys(climb, 22), 0, 0), ('IDLE', [(blend(idle, idle | dict(chest=(.26, 0, .02), head=(.05, -.1, .1)), .5-.5*cos(i/20*2*pi)), Z3) for i in range(20)], 1, 1)]

def skin(m, R, T):
    P = np.array(m.p, float); out = np.zeros_like(P)
    for n in NAMES:
        w = np.array([q.get(n, 0) for q in m.w])
        if w.any(): out += w[:, None]*((P-REST[n])@R[n].T+T[n])
    return out
def normals(P, tri, merge):
    f = np.cross(P[tri[:, 1]]-P[tri[:, 0]], P[tri[:, 2]]-P[tri[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, merge[tri[:, k]], f)
    N = N[merge]; return N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

def zpoints(R, T): return [T['head']+R['head']@np.array((0, .12, .01)), T['chest']+R['chest']@np.array((0, .12, 0)), T['pelvis'], (T['footL']+T['shinL'])/2, (T['footR']+T['shinR'])/2]
def main(out, hdr, prev=None, ANIMS=ANIMS, build=build, pre='Z', points=zpoints, tex='zbody0 zhead0', nlod=3):
    frames = []; table = []; pts = []
    for name, fr, lp, gr in ANIMS:
        table.append((name, len(frames), len(fr), lp))
        for P, root in fr:
            R, T = pose(P, root, bool(gr)); frames.append((R, T))
            pts.append(points(R, T))
    lods = []; blob = bytearray(); info = []
    for lod in range(nlod):
        m = build(lod); tri = np.array([t[1:] for t in m.tri]); P0 = np.array(m.p); key = {}; merge = np.array([key.setdefault(tuple(np.round(p, 4)), i) for i, p in enumerate(P0)])
        parts = []; order = []       # vertex order after batching
        for pi_ in range(3):
            part = Part(pi_); part.verts = list(range(len(m.p))); part.tris = [tuple(t[1:]) for t in m.tri if t[0] == pi_]; bl = []
            for verts, bufs in batches(part): vs = list(verts)+([verts[-1]] if len(verts) & 1 else []); bl.append((len(order), len(vs), bufs)); order += vs
            parts.append((bl, len(part.tris)))
        vf = bytearray(); col = [int(np.clip(c, 0, 1)*255) for c in m.c]; order = np.array(order)
        for R, T in frames:
            P = skin(m, R, T); N = normals(P, tri, merge); q = np.clip(np.round(P*U), -32768, 32767).astype(int); nn = [pack_normal(N[i]) for i in range(len(P))]
            for a, b in zip(order[::2], order[1::2]):
                vf += struct.pack('>3hH3hH4B4B2h2h', *q[a], nn[a], *q[b], nn[b], *[col[a]]*3, 255, *[col[b]]*3, 255, *[s16(v*32) for v in m.uv[a]], *[s16(v*32) for v in m.uv[b]])
        lods.append((parts, vf, len(order)*16)); print(f'lod{lod}: {len(m.tri)} tris, {len(order)} verts, {len(vf)//1024} KB in {len(frames)} frames', [p[1] for p in parts])
    # file: header, points, index buffers, batch table, frames
    head = 16+2*16+2*3*4; bt = []; ib = bytearray(); hdr_parts = []
    for parts, vf, stride in lods:
        for bl, _ in parts:
            s = len(bt); 
            for vo, nv, bufs in bl:
                for k, b in enumerate(bufs):
                    while len(ib) % 8: ib += b'\0'
                    bt.append((vo*16, len(ib), nv if k == 0 else 0, int(k == len(bufs)-1), len(b))); ib += struct.pack('>%dH' % len(b), *b)
            hdr_parts.append((s, len(bt)-s))
    body = bytearray(); off = lambda: 128+len(body)
    def al(n=16):
        while len(body) % n: body.append(0)
    opts = off(); 
    for p in pts: body += b''.join(struct.pack('>h', s16(v*U)) for q in p for v in q)
    al(); obt = off(); 
    for b in bt: body += struct.pack('>IIBBH', *b)
    al(); oib = off(); body += ib; al(); of = []
    for parts, vf, stride in lods: of.append((off(), stride)); body += vf; al()
    h = struct.pack('>4sIIII', b'ZMB1', len(frames), opts, obt, oib)+b''.join(struct.pack('>II', *o) for o in of)+b''.join(struct.pack('>HH', *p) for p in hdr_parts); h += struct.pack('>I', len(ib)); h = h.ljust(128, b'\0')
    open(out, 'wb').write(h+body)
    with open(hdr, 'w') as f:
        f.write('// generated by %sgen.py\nenum { ' % ('zombie' if pre == 'Z' else 'soldier')+', '.join(pre+'A_'+t[0] for t in table)+', '+pre+'A_COUNT };\nstatic const struct { uint16_t first, n; bool loop; } '+pre+'ANIM['+pre+'A_COUNT] = { '+', '.join('{%d,%d,%d}' % t[1:] for t in table)+' };\n')
    if prev: preview(prev, frames, table, build, tex, nlod)

def preview(fn, frames, table, build, tex, nlod):
    from PIL import Image, ImageDraw
    d = sys.argv[4]; tb, th = tex.split(); tb = np.asarray(Image.open(d+'/'+tb+'.ci4.png').convert('RGB'), float); th = np.asarray(Image.open(d+'/'+th+'.ci4.png').convert('RGB'), float); W, H = 200, 240; ims = []
    M = [build(k) for k in range(nlod)]
    def shot(m, R, T, yaw):
        P = skin(m, R, T); c, s = math.cos(yaw), math.sin(yaw); Q = np.stack([P[:, 0]*c+P[:, 2]*s, P[:, 1], -P[:, 0]*s+P[:, 2]*c], 1); im = Image.new('RGB', (W, H), (90, 90, 100)); dr = ImageDraw.Draw(im); z = []
        for t in m.tri:
            a, b, e = Q[t[1]], Q[t[2]], Q[t[3]]; n = np.cross(b-a, e-a)
            if n[2] > 0: uv = np.mean([m.uv[i] for i in t[1:]], 0); tx = th if t[0] == 2 else tb; n = n/np.linalg.norm(n); z.append(((a+b+e)[2], [(W/2+p[0]*105, H-25-p[1]*105) for p in (a, b, e)], tx[int(uv[1]) % 64, int(uv[0]) % 64]*(.45+.55*max(0, n@np.array((.4, .6, .69))))))
        for _, p, cc in sorted(z, key=lambda q: q[0]): dr.polygon(p, fill=tuple(int(v) for v in cc))
        return im
    for name, first, n, lp in table:
        for k in range(5): R, T = frames[first+int(k*(n-1)/4)]; ims.append(shot(M[0], R, T, .75))
    for y in (0, .8, 1.57, 3.1): ims.append(shot(M[0], *frames[0], y))
    ims += [shot(q, *frames[f], y) for q in M for f, y in ((0, .5), (0, 1.9), (70, .6))]; cols = 15; sheet = Image.new('RGB', (W*cols, H*((len(ims)+cols-1)//cols)))
    for i, im in enumerate(ims): sheet.paste(im, (i % cols*W, i//cols*H))
    sheet.save(fn)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
