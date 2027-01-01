#!/usr/bin/env python3
"""The other player: an armoured guard on the zombie's skeleton. Legs and upper body are separate animations, put together on the console,
so that it can run one way, aim another and reload meanwhile. Its gun is drawn from the point and direction stored with each frame.
  soldiergen.py OUTDIR OUT.h [preview.png TEXDIR]: soldier_up.zmb (body and head) and soldier_leg.zmb, because frames of one never need the other"""
import math, sys
import numpy as np
from scipy.optimize import least_squares
import zombiegen as z
from zombiegen import REST, Mesh, tube, pose, rot, leg, keys, blend, B_, L_, H_, Z3
sin, cos, pi = math.sin, math.cos, math.pi

def box(m, part, c, h, w, uv, sh=1., skip=''):
    """box with outward faces; uv: (u0, v0, u1, v1) for every face"""
    c = np.array(c, float); u0, v0, u1, v1 = uv
    for ax, s, name in ((0, 1, 'L'), (0, -1, 'R'), (1, 1, 'T'), (1, -1, 'D'), (2, 1, 'F'), (2, -1, 'B')):
        if name in skip: continue
        n = np.zeros(3); n[ax] = s; a = np.zeros(3); a[(ax+1) % 3] = 1; b = np.cross(n, a); q = []
        for i, j, uu, vv in ((-1, -1, u0, v1), (1, -1, u1, v1), (1, 1, u1, v0), (-1, 1, u0, v0)): q.append(m.v(c+(n+a*i+b*j)*np.array(h), w, (uu, vv), sh*(.72 if name == 'D' else 1)))
        m.tri += [(part, q[0], q[1], q[2]), (part, q[0], q[2], q[3])]

def build(lod):
    m = Mesh(); near = lod == 0; X = lambda r: (r, 0, 0); Z = lambda r: (0, 0, r)
    if lod == 2:       # twenty pixels tall: the raiders of High Line from up on the catwalk
        tube(m, B_, [((0, y, 0), X(a), Z(b), w, v, sh) for y, a, b, w, v, sh in ((.86, .17, .13, {'pelvis': 1}, 32, .7), (1.33, .23, .17, {'chest': 1}, 10, 1.), (1.52, .07, .07, {'chest': 1}, 1, .8))], 4, lambda a, v: (32+a/pi*31, v))
        for s, x in (('L', 1), ('R', -1)):
            S, E, Hn = REST['arm'+s], REST['fore'+s], REST['hand'+s]; Hp, K, F = REST['thigh'+s], REST['shin'+s], REST['foot'+s]
            tube(m, B_, [(c, X(r), Z(r), w, v, sh) for c, r, w, v, sh in ((Hn+(0, -.06, 0), .05, {'hand'+s: 1}, 62, .95), (E, .066, {'arm'+s: .5, 'fore'+s: .5}, 48, .9), (S+(0, .03, 0), .07, {'arm'+s: .8, 'chest': .2}, 34, .9))], 3, lambda a, v: (10+8.5*sin(a), v))
            tube(m, L_, [(c, X(a), Z(b), w, v, sh) for c, a, b, w, v, sh in ((F+(0, -.07, .03), .06, .10, {'foot'+s: 1}, 60, .85), (K, .078, .088, {'thigh'+s: .5, 'shin'+s: .5}, 48, 1.), (Hp+(0, .06, 0), .10, .115, {'pelvis': .5, 'thigh'+s: .5}, 32, .75))], 3, lambda a, v: (48+14*sin(a), v))
        h = REST['head']; w = {'head': 1}; tube(m, H_, [(h+(0, y, 0), X(a), Z(b), w, v, sh) for y, a, b, v, sh in ((-.04, .075, .09, 60, .7), (.14, .112, .134, 32, 1.))], 4, lambda a, v: (32+a/pi*31.5, v), closed=False, cap1=(h+(0, .31, -.01), (32, 1))); return m
    # torso with a plate carrier over it
    T = [(.86, .158, .115, {'pelvis': 1}, 32, .62), (.98, .164, .122, {'pelvis': .8, 'spine': .2}, 28, .8), (1.08, .150, .112, {'spine': .8, 'pelvis': .2}, 24, .8), (1.13, .190, .150, {'spine': .6, 'chest': .4}, 21, .9), (1.33, .214, .158, {'chest': 1}, 10, 1.), (1.45, .176, .125, {'chest': 1}, 3, .98), (1.525, .070, .070, {'chest': .7, 'head': .3}, 0, .7)]
    if not near: T = [T[0], T[2], T[4], T[6]]
    n = 4 if near else 3
    for side in (0, 1):
        prev = None
        for y, rx, rz, w, v, sh in T:
            cur = [m.v((sin(a)*rx, y, cos(a)*rz*(1 if not side else -1)), w, (16+15*sin(a)*(1 if not side else -1)+32*side, v), sh) for a in [(i/n*2-1)*pi/2 for i in range(n+1)]]
            if prev:
                for i in range(n): q = [(B_, prev[i], prev[i+1], cur[i+1]), (B_, prev[i], cur[i+1], cur[i])]; m.tri += q if not side else [(t[0], t[1], t[3], t[2]) for t in q]
            prev = cur
    if near: box(m, B_, (0, 1.30, -.19), (.105, .13, .055), {'chest': 1}, (34, 4, 62, 22), .95, 'F')
    auv = lambda a, v: (10+8.5*sin(a), v)
    for s, x in (('L', 1), ('R', -1)):
        S, E, Hn = REST['arm'+s], REST['fore'+s], REST['hand'+s]; n = 5 if near else 3
        A = [(S+(0, .045, 0), .062, {'arm'+s: .5, 'chest': .5}, 33, .9), (S+(.012*x, -.05, 0), .070, {'arm'+s: .9, 'chest': .1}, 36, .95), (E+(0, .03, 0), .054, {'arm'+s: .6, 'fore'+s: .4}, 46, .9), (E+(0, -.07, 0), .058, {'fore'+s: 1}, 50, 1.), (Hn+(0, .02, 0), .042, {'fore'+s: .6, 'hand'+s: .4}, 62, .9)]
        if not near: A = [A[0], A[2], A[4]]
        tube(m, B_, [(c, X(r), Z(r), w, v, sh) for c, r, w, v, sh in A[::-1]], n, auv)
        box(m, B_, Hn+(0, -.035, .005), (.036, .055, .045), {'hand'+s: 1}, (22, 47, 30, 62), .95)
        if near: box(m, B_, S+(.045*x, .035, 0), (.055, .065, .082), {'arm'+s: .75, 'chest': .25}, (21, 33, 31, 44), 1.)       # shoulder plate
        Hp, K, F = REST['thigh'+s], REST['shin'+s], REST['foot'+s]; luv = lambda a, v: (48+14*sin(a), v)
        G = [(Hp+(0, .06, 0), .090, .108, {'pelvis': .7, 'thigh'+s: .3}, 32, .6), (Hp+(.008*x, -.09, 0), .090, .102, {'thigh'+s: 1}, 37, .85), (K+(0, .06, .005), .066, .076, {'thigh'+s: .75, 'shin'+s: .25}, 44, 1.), (K+(0, -.07, -.004), .066, .078, {'shin'+s: 1}, 49, .98), (F+(0, .02, 0), .054, .060, {'shin'+s: .8, 'foot'+s: .2}, 56, .85)]
        if not near: G = [G[0], G[2], G[4]]
        tube(m, L_, [(c, X(a), Z(b), w, v, sh) for c, a, b, w, v, sh in G[::-1]], 5 if near else 3, luv)
        w = {'foot'+s: 1}; P = [((-.050, .04, -.065), (34, 58)), ((.050, .04, -.065), (44, 58)), ((.050, .04, .055), (50, 58)), ((-.050, .04, .055), (60, 58)), ((-.052, -.07, -.08), (34, 63)), ((.052, -.07, -.08), (44, 63)), ((.056, -.07, .17), (50, 63)), ((-.056, -.07, .17), (60, 63))]
        q = [m.v(F+np.array(p), w, uv, .9) for p, uv in P]
        for a, b, c, d in ((3, 2, 6, 7), (2, 1, 5, 6), (0, 3, 7, 4), (1, 0, 4, 5), (0, 1, 2, 3)): m.tri += [(L_, q[a], q[d], q[c]), (L_, q[a], q[c], q[b])]
    # helmet: wide at the brow, a visor across the front, a ridge over the top
    h = REST['head']; w = {'head': 1}; huv = lambda a, v: (32+a/pi*31.5, v)
    R = [(-.055, -.005, .058, .058, 63, .6), (.005, .010, .078, .098, 54, .85), (.065, .012, .098, .122, 44, .98), (.135, .004, .106, .128, 33, 1.), (.190, -.002, .106, .126, 24, 1.), (.250, -.008, .088, .106, 13, 1.), (.290, -.012, .050, .064, 5, 1.)]
    if not near: R = [R[0], R[2], R[4], R[6]]
    tube(m, H_, [(h+(0, y, zz), X(a), Z(b), w if y > -.03 else {'head': .5, 'chest': .5}, v, sh) for y, zz, a, b, v, sh in R], 8 if near else 5, huv, closed=False, cap1=(h+(0, .305, -.012), (32, 1)))
    if near: box(m, H_, h+(0, .205, -.01), (.014, .088, .132), w, (2, 2, 8, 20), 1., 'D'); [box(m, H_, h+(x*.108, .11, .0), (.016, .036, .040), w, (2, 24, 8, 34), .9) for x in (1, -1)]
    return m

# ------------------------------------------------------------------ upper body: the hands go where the gun is
def solve(P, s, want, root=Z3):
    """Turns one arm so that its palm is at want."""
    x = 1 if s == 'L' else -1
    def put(q): return P | {'arm'+s: (q[0], q[1], q[2]), 'fore'+s: (q[3], 0, q[4]), 'hand'+s: (q[3]*.2, 0, 0)}
    def err(q): R, T = pose(put(q), root, False); p = T['hand'+s]+R['hand'+s]@np.array((0, -.04, 0)); return np.concatenate([(p-want)*12, [.10*(q[1]+.2*x), .10*(q[2]-.35*x), .25*q[4], .6*max(0, q[3]+.12), .3*max(0, -2.4-q[3])]])
    r = least_squares(err, (-.9, -.2*x, .3*x, -1.1, 0)); return put(r.x)
GUN = {}
def hold(P, at, pitch, yaw=0., roll=0., left=None, root=Z3):
    """at: where the grip is, in body space; the left hand goes to the fore-end, or to left"""
    d = rot(-pitch, yaw, roll); P = solve(P, 'R', np.array(at)+d@np.array((0, -.045, -.005)), root); P = solve(P, 'L', np.array(at)+d@np.array((.01, -.02, .26)) if left is None else np.array(left), root)
    P['gun'] = (tuple(at), tuple(np.array(at)+d@np.array((0, 0, .5))), tuple(np.array(at)+d@np.array((0, .5, 0)))); return P
def body(pitch=0., lean=.10): return dict(spine=(lean-.16*pitch, -.05, 0), chest=(lean*.6-.28*pitch, -.22, 0), head=(-lean*1.5-.38*pitch, .26, -.06))
def aim(pitch, back=0.):
    s = np.array((-.075, 1.40, .03)); d = rot(-pitch, 0, 0)@np.array((0, -.02, .30-back)); return hold(body(pitch), s+d, pitch)
def carry(t):
    a = t*2*pi; P = dict(spine=(.20, .10*sin(a), 0), chest=(.12, .12*sin(a), 0), head=(-.26, -.16*sin(a), 0)); return hold(P, (-.13+.03*sin(a), 1.13+.025*cos(2*a), .24), .32, .95, -.25)
def reload_(t):
    k = lambda a, b, c, d: 0 if t < a or t > d else z.lerp(0, 1, (t-a)/(b-a)) if t < b else 1 if t < c else 1-(t-c)/(d-c)
    o = k(0, .15, .82, 1); d = k(.15, .35, .5, .68); g = np.array((-.10, 1.30-.02*o, .27)); mag = g+(.02, -.07, .12); belt = np.array((.15, .98, .16))
    return hold(body(.25*o, .12), g, .35*o, .18*o, .45*o, left=mag*(1-d)+belt*d if o > .5 else None)
def melee(t): k = sin(min(1, t/.45)*pi/2) if t < .45 else max(0, 1-(t-.45)/.55); P = body(0, .14); P['chest'] = (.12+.2*k, -.22+.75*k, 0); P['head'] = (-.3, .26-.7*k, 0); return hold(P, (-.06+.10*k, 1.34, .28+.26*k), .0, .9*k, .3*k)
def throw(t):
    k = t/.45 if t < .45 else 1; f = 0 if t < .45 else min(1, (t-.45)/.2); b = max(0, (t-.7)/.3); P = body(.1); P['chest'] = (.05, .15*k-.5*f+.1*b, 0); up = np.array((.30, 1.62, -.12)); fw = np.array((.16, 1.50, .50)); home = np.array((.0, 1.28, .46)); l = home*(1-k)+up*k; l = l*(1-f)+fw*f; l = l*(1-b)+home*b
    return hold(P, (-.14, 1.22, .24), -.25, .25, -.1, left=l)

def climb(t):       # hand over hand: each hand holds its rung while the body goes up past it, then reaches for the next one
    P = dict(spine=(.06, .10*sin(t*2*pi), 0), chest=(.02, .12*sin(t*2*pi), 0), head=(-.45, 0, 0))
    for s, x, q in (('L', 1, 0), ('R', -1, .5)):
        u = (t+q) % 1; y = 1.86-.52*u/.65 if u < .65 else 1.34+.52*(u-.65)/.35; P = solve(P, s, np.array((.20*x, y, .36-(.07*sin((u-.65)/.35*pi) if u > .65 else 0))))
    return P
# ------------------------------------------------------------------ legs
def rungs(t):
    P = {'pelvis': (.05, .08*sin(t*2*pi), 0)}
    for s, x, q in (('L', 1, .5), ('R', -1, 0)): u = (t+q) % 1; h = 1-u/.65 if u < .65 else (u-.65)/.35; P |= {'thigh'+s: (-.30-.95*h, 0, .10*x), 'shin'+s: (.45+1.05*h, 0, 0), 'foot'+s: (-.1, 0, 0)}
    return P
def legs(t, amp, lift, lean, side=0., back=False, splay=0.):
    a = t*2*pi*(-1 if back else 1); P = {'pelvis': (lean, .10*sin(a)*(1-abs(side)), side*.05*cos(a))}
    for s, q, x in (('L', 0, 1), ('R', pi, -1)):
        leg(P, s, amp*sin(a+q)*(1-abs(side))+lift*.18, .22+lift*max(0, cos(a+q))); k = P['thigh'+s]; P['thigh'+s] = (k[0], 0, x*splay+side*.42*sin(a+q))
    return P
stand = {'pelvis': (0, -.10, 0), 'thighL': (-.22, 0, .10), 'shinL': (.26, 0, 0), 'footL': (-.04, .1, -.06), 'thighR': (.16, -.2, -.10), 'shinR': (.16, 0, 0), 'footR': (-.30, -.3, .08)}
kneel = {'pelvis': (.05, 0, 0), 'thighL': (-1.45, 0, .12), 'shinL': (1.50, 0, 0), 'footL': (0, 0, 0), 'thighR': (-.05, 0, -.08), 'shinR': (1.62, 0, 0), 'footR': (.5, 0, 0)}
loop = z.loop; A0 = aim(0)
def dead(K, gun0):       # the gun goes down with them, then is gone
    return [(blend({k: v for k, v in A0.items() if k != 'gun'} | stand, p, min(1, i/3)), r) for i, (p, r) in enumerate(K)]
ANIMS = [('AIM', [(aim(-1.0+i*.25), Z3) for i in range(9)], 0, 1), ('KICK', [(aim(-1.0+i*.5, .035), Z3) for i in range(5)], 0, 1), ('CARRY', loop(carry, 12), 1, 1), ('RELOAD', [(reload_(i/15), Z3) for i in range(16)], 0, 1), ('MELEE', [(melee(i/9), Z3) for i in range(10)], 0, 1), ('THROW', [(throw(i/11), Z3) for i in range(12)], 0, 1),
         ('CLIMB', loop(climb, 10), 1, 1), ('STAND', [(stand, Z3)], 1, 1), ('RUN', loop(lambda t: legs(t, .74, 1.15, .06), 14), 1, 1), ('JOG', loop(lambda t: legs(t, .50, .80, .03), 14), 1, 1), ('BACK', loop(lambda t: legs(t, .42, .70, -.02, back=True), 14), 1, 1), ('LEFT', loop(lambda t: legs(t, .4, .55, 0, .85, splay=.10), 14), 1, 1), ('RIGHT', loop(lambda t: legs(t, .4, .55, 0, -.85, splay=.10), 14), 1, 1), ('KNEEL', [(kneel, Z3)], 1, 1), ('RUNGS', loop(rungs, 10), 1, 1),
         ('DEATHA', dead(keys(z.deathA, 11), 1), 0, 0), ('DEATHB', dead(keys(z.deathB, 12), 1), 0, 0)]
GUNS = {}
for _, fr, _, _ in ANIMS:
    for P, _ in fr: g = P.pop('gun', None); GUNS[id(P)] = g
# the points of a frame: head, chest, pelvis, shins, then grip, a point half a metre along the barrel, and one above it
def write(name, pre, anims, parts, hdr, *prev):
    it = iter([P for _, fr, _, _ in anims for P, _ in fr])
    def points(R, T):
        P = next(it); g = GUNS[id(P)] or ((0, 1, 0), (0, 1, .5), (0, 1.5, 0)); dy = T['pelvis'][1]-.95      # pose() may have moved the body to put its feet on the ground
        return z.zpoints(R, T)+[np.array(q)+(0, dy, 0) for q in g]
    def part(lod): m = build(lod); m.tri = [t for t in m.tri if t[0] in parts]; return m
    z.main(name, hdr, *(prev or (None,)), anims, build if prev else part, pre, points, 'sbody0 shead0', 3)
if __name__ == '__main__':
    out, hdr = sys.argv[1:3]; A = {a[0]: a for a in ANIMS}; D = ['DEATHA', 'DEATHB']; U = ['AIM', 'KICK', 'CARRY', 'RELOAD', 'MELEE', 'THROW', 'CLIMB']; L = [a for a in A if a not in U+D]
    if len(sys.argv) > 3: write('/dev/null', 'S', ANIMS, (B_, L_, H_), '/dev/null', sys.argv[3])
    write(out+'/soldier_up.zmb', 'U', [A[a] for a in U+D], (B_, H_), hdr+'.u'); write(out+'/soldier_leg.zmb', 'L', [A[a] for a in L+D], (L_,), hdr+'.l')
    open(hdr, 'w').write(open(hdr+'.u').read()+open(hdr+'.l').read())
