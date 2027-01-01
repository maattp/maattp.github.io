#!/usr/bin/env python3
"""Lofts the eight cars from a handful of profile curves and paints their skins.

Units are metres. `s` runs from the front bumper to the tail, `y` is up. A car is
a loft of cross sections (8 points per side); the wheel arches are real holes, and
the skin is projected from the side, the top and both ends. Skins are CI4 with a
fixed palette layout, so the game can respray a car by building a new palette.
"""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from meshlib import Part, Blob

U = 256.0                 # model units per metre
SS = 8                    # paint supersampling
RAMP = [.20, .38, .54, .68, .80, .90, 1.0, 1.14]
FIXED = [(10, 10, 13), (24, 31, 42), (66, 84, 104), (122, 124, 130), (238, 240, 244),
         (206, 18, 22), (246, 146, 20), None]    # None = accent colour
BLACK, GLASS, GLASS2, GREY, WHITE, RED, AMBER, ACC = range(8, 16)
SIDE, TOP, ENDS, WHEEL = range(4)
TOPM = 0.16               # margin beyond the bumpers in the top skin (solid swatches)


def interp(k, x):
    """Monotone cubic through knots k=[(x,y)...]."""
    xs, ys = [p[0] for p in k], [p[1] for p in k]
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    n = len(xs)
    d = [(ys[i+1]-ys[i])/(xs[i+1]-xs[i]) for i in range(n-1)]
    m = [d[0]] + [0 if d[i-1]*d[i] <= 0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1, n-1)] + [d[-1]]
    i = next(i for i in range(n-1) if x <= xs[i+1])
    h = xs[i+1]-xs[i]; t = (x-xs[i])/h
    return ((2*t**3-3*t*t+1)*ys[i] + (t**3-2*t*t+t)*h*m[i] + (3*t*t-2*t**3)*ys[i+1] + (t**3-t*t)*h*m[i+1])


# ---------------------------------------------------------------- car specs
# top: roof line knots; cab: cowl, roof front, roof rear, deck start
CARS = [
 dict(id='pico', L=3.86, W=1.70, wb=2.44, fo=.74, tyre=.295, tw=.19, sill=.20,
      top=[(0,.56),(.10,.70),(.35,.79),(.98,.93),(1.80,1.40),(2.35,1.44),(3.25,1.39),(3.74,.94),(3.86,.86)],
      cab=(.98,1.78,3.22,3.72), roofw=.56, belt=[(0,.54),(.3,.72),(1,.86),(2.4,.90),(3.4,.93),(3.86,.84)],
      plan=[(0,.80),(.12,.92),(.45,.99),(1.9,1.0),(3.4,.98),(3.74,.92),(3.86,.86)],
      pillars=[(2.12,.09),(2.98,.10)], door=(1.18,2.16), rim='star5', head='round', tail='tall', spoiler='roof'),
 dict(id='breeze', L=3.96, W=1.68, wb=2.27, fo=.83, tyre=.29, tw=.19, sill=.18,
      top=[(0,.46),(.10,.58),(.4,.68),(1.32,.84),(1.92,1.20),(2.3,1.235),(2.62,1.20),(3.12,.86),(3.7,.84),(3.96,.74)],
      cab=(1.30,1.92,2.60,3.10), roofw=.52, belt=[(0,.46),(.3,.62),(1.1,.77),(1.9,.76),(3.1,.81),(3.96,.72)],
      plan=[(0,.72),(.12,.86),(.5,.97),(1.9,.97),(3.1,1.0),(3.7,.92),(3.96,.80)],
      pillars=[(2.40,.10)], door=(1.52,2.46), rim='mesh7', head='oval', tail='oval', spoiler=None, roof='soft'),
 dict(id='tsuru', L=4.45, W=1.73, wb=2.52, fo=.87, tyre=.305, tw=.21, sill=.18,
      top=[(0,.52),(.08,.64),(.35,.72),(1.42,.88),(2.12,1.25),(2.55,1.29),(3.05,1.25),(3.80,.93),(4.3,.92),(4.45,.84)],
      cab=(1.40,2.12,3.03,3.78), roofw=.54, belt=[(0,.52),(.3,.68),(1.3,.82),(2.4,.83),(3.7,.87),(4.45,.82)],
      plan=[(0,.80),(.10,.91),(.45,.985),(2,.98),(3.6,1.0),(4.3,.93),(4.45,.88)],
      pillars=[(2.72,.09)], door=(1.62,2.72), rim='twin5', head='slim', tail='bar', spoiler='low'),
 dict(id='boreal', L=4.36, W=1.77, wb=2.51, fo=.90, tyre=.315, tw=.225, sill=.19,
      top=[(0,.56),(.08,.68),(.35,.78),(1.30,.95),(1.92,1.38),(2.5,1.43),(3.10,1.38),(3.62,1.06),(4.22,1.04),(4.36,.94)],
      cab=(1.28,1.92,3.08,3.60), roofw=.57, belt=[(0,.56),(.3,.74),(1.2,.89),(2.4,.91),(3.6,.97),(4.36,.92)],
      plan=[(0,.84),(.10,.94),(.4,1.0),(1.9,.97),(3.4,1.0),(4.2,.95),(4.36,.92)],
      pillars=[(2.28,.09),(3.05,.08)], door=(1.50,2.32), rim='star5', head='sharp', tail='sq', spoiler='gt', scoop=1),
 dict(id='vantor', L=4.86, W=1.90, wb=2.72, fo=.92, tyre=.335, tw=.25, sill=.21,
      top=[(0,.62),(.06,.76),(.35,.85),(1.78,.97),(2.40,1.32),(2.85,1.36),(3.25,1.33),(4.02,1.02),(4.7,1.02),(4.86,.92)],
      cab=(1.76,2.40,3.22,4.00), roofw=.55, belt=[(0,.62),(.2,.78),(1.5,.90),(2.6,.90),(3.3,.97),(4.86,.92)],
      plan=[(0,.90),(.08,.96),(.4,1.0),(2,.97),(3.6,1.0),(4.6,.96),(4.86,.92)],
      pillars=[(3.00,.10)], door=(1.98,3.10), rim='star5', head='quad', tail='wide', spoiler='lip', stripes=1, scoop=1),
 dict(id='raijin', L=4.60, W=1.83, wb=2.66, fo=.90, tyre=.33, tw=.255, sill=.17,
      top=[(0,.54),(.07,.66),(.35,.76),(1.42,.93),(2.08,1.31),(2.6,1.355),(3.12,1.31),(3.88,1.00),(4.45,.99),(4.60,.90)],
      cab=(1.40,2.08,3.10,3.86), roofw=.54, belt=[(0,.54),(.3,.71),(1.3,.86),(2.4,.87),(3.6,.94),(4.60,.89)],
      plan=[(0,.84),(.08,.94),(.4,1.0),(1.9,.965),(3.4,1.0),(4.45,.96),(4.60,.92)],
      pillars=[(2.78,.10)], door=(1.66,2.76), rim='twin5', head='sharp', tail='round4', spoiler='wing', vents=1),
 dict(id='falco', L=4.32, W=1.93, wb=2.55, fo=1.02, tyre=.335, tw=.27, sill=.14,
      top=[(0,.36),(.10,.48),(.4,.58),(1.12,.76),(1.92,1.11),(2.25,1.145),(2.60,1.12),(3.45,.93),(4.18,.90),(4.32,.82)],
      cab=(1.08,1.92,2.58,3.62), roofw=.48, belt=[(0,.36),(.3,.54),(.9,.76),(1.7,.71),(2.7,.78),(3.4,.90),(4.32,.82)],
      plan=[(0,.70),(.10,.84),(.45,.97),(1.7,.93),(3.2,1.0),(4.1,.96),(4.32,.90)],
      pillars=[(2.44,.10)], door=(1.40,2.40), rim='star5', head='wedge', tail='round4', spoiler='lip', intake=1),
 dict(id='apexlm', L=4.72, W=2.00, wb=2.75, fo=1.02, tyre=.345, tw=.31, sill=.09,
      top=[(0,.26),(.12,.40),(.5,.55),(1.22,.70),(1.98,1.02),(2.35,1.055),(2.75,1.03),(3.55,.86),(4.55,.84),(4.72,.78)],
      cab=(1.18,1.98,2.72,3.60), roofw=.44, belt=[(0,.26),(.35,.52),(.95,.78),(1.75,.60),(2.7,.70),(3.5,.87),(4.3,.84),(4.72,.76)],
      plan=[(0,.80),(.10,.90),(.45,.99),(1.8,.93),(3.0,1.0),(4.5,.99),(4.72,.95)],
      pillars=[(2.50,.10)], door=(1.55,2.45), rim='mesh7', head='lm', tail='round4', spoiler='lm', livery=1, intake=1),
]


class Car:
    def __init__(s, d):
        s.__dict__.update(dict(roof=None, scoop=0, stripes=0, vents=0, intake=0, livery=0))
        s.__dict__.update(d)
        s.H = max(p[1] for p in s.top)
        s.axF, s.axR = s.fo, s.fo + s.wb
        s.Ra = s.tyre + .045
        s.z0 = s.fo + s.wb / 2

    dep = .17
    def z(s, st): return s.z0 - st
    def hw(s, st): return s.W / 2 * interp(s.plan, st)

    def bottom(s, st):
        b = s.sill
        ends = min(st, s.L - st)
        if st < .55: b = s.sill + .05 * (1 - st / .55)
        if s.L-st < .62: b = s.sill + s.dep * (1 - (s.L-st) / .62)      # the tail lifts to show the tyres
        for a in (s.axF, s.axR):
            d = st - a
            if abs(d) < s.Ra: b = max(b, s.tyre + math.sqrt(s.Ra**2 - d*d))
        return b

    def upper(s, st):
        """Points 4..7: bonnet/boot form, cabin form, and straight glass between them."""
        cow, rf, rr, dk = s.cab
        def deck(t):
            hw, b, top = s.hw(t), interp(s.belt, t), interp(s.top, t)
            top = max(top, b + .004)
            return [(hw*.86, b+(top-b)*.45), (hw*.66, b+(top-b)*.80), (hw*.34, b+(top-b)*.96), (0, top)]
        def cabin(t):
            hw, b, top = s.hw(t), interp(s.belt, t), interp(s.top, t)
            r = s.roofw
            return [(hw*.90, b+.015), (r, top-.055), (r*.55, top-.014), (0, top)]
        def mix(a, b, t, bulge):
            k = 4*t*(1-t)*bulge
            return [(p[0]*(1-t)+q[0]*t + (k*.4 if i < 2 else 0), p[1]*(1-t)+q[1]*t + (k if i else 0)) for i, (p, q) in enumerate(zip(a, b))]
        if st <= cow or st >= dk: return deck(st)
        if st < rf: return mix(deck(cow), cabin(rf), (st-cow)/(rf-cow), .035)
        if st <= rr: return cabin(st)
        return mix(cabin(rr), deck(dk), (st-rr)/(dk-rr), .035)

    def section(s, st):
        hw, bot, b = s.hw(st), s.bottom(st), interp(s.belt, st)
        near = max(0, 1 - min(abs(st-s.axF), abs(st-s.axR)) / (s.Ra*1.5))
        fl = .022 * near
        y1 = max(s.sill + (b-s.sill)*.30, bot + .035)
        y2 = max(s.sill + (b-s.sill)*.70, bot + .075)
        y2 = min(y2, b - .03); y1 = min(y1, y2 - .02)
        return [(hw*.955+fl, min(bot, y1-.015)), (hw*.99+fl, y1), (hw+fl*.6, y2), (hw*.945, b)] + s.upper(st)

    def stations(s, lod):
        a = []
        k = {0: (1, .82, .45, 0, -.45, -.82, -1), 1: (1, .6, -.6, -1), 2: (1.0, -1.0)}[lod]
        for ax in (s.axF, s.axR):
            e = math.sqrt(s.Ra**2 - (s.sill - s.tyre)**2) if lod < 2 else .30
            a += [ax + e*t for t in k]
        cow, rf, rr, dk = s.cab
        a += [0, s.L] + list(s.cab)
        if lod == 0:
            a += [.10, .28, s.L-.12, (rf+rr)/2, (cow+rf)/2, (rr+dk)/2, (s.axF+s.axR)/2]
        elif lod == 1:
            a += [.16, s.L-.14]
        a = sorted(a)
        hard = [0, s.L] + list(s.cab)
        out = []
        gap = {0: .07, 1: .13, 2: .22}[lod]
        for v in a:
            if out and v - out[-1] < gap:
                if v in hard and out[-1] not in hard: out[-1] = v
                elif v in hard: out.append(v)
                continue
            out.append(v)
        return out


# ---------------------------------------------------------------- geometry
def build(car, lod, blob):
    parts = {m: Part(lod*8+m) for m in (SIDE, TOP, ENDS)}
    W2 = car.W/2 + .03
    keep = {0: range(8), 1: [0, 2, 3, 4, 5, 7], 2: [0, 3, 5, 7]}[lod]
    st = car.stations(lod)
    P = []
    for s_ in st:
        sec = car.section(s_)
        if lod == 2: sec[0] = (sec[0][0], car.sill)
        P.append([(sec[i][0], sec[i][1], car.z(s_)) for i in keep])
    P = np.array(P)                                    # stations x points x 3 (left side, +x)
    ns, np_ = P.shape[:2]
    # smooth normals over the grid (mirrored across the centre line)
    N = np.zeros_like(P)
    Q = np.concatenate([P, P[:, -2::-1] * [-1, 1, 1]], 1)
    NQ = np.zeros_like(Q)
    for i in range(ns-1):
        for j in range(Q.shape[1]-1):
            a, b, c, d = Q[i, j], Q[i, j+1], Q[i+1, j+1], Q[i+1, j]
            n = np.cross(c-a, b-d)                      # points outward all round: the grid runs front to back and bottom to top
            for ii, jj in ((i, j), (i, j+1), (i+1, j+1), (i+1, j)):
                NQ[ii, jj] += n
    capn = [np.array([0, .12, 1.]), np.array([0, .12, -1.])]
    for j in range(Q.shape[1]):
        for i, cn in ((0, capn[0]), (ns-1, capn[1])):
            v = NQ[i, j]; NQ[i, j] = v/(np.linalg.norm(v)+1e-9) + cn*.9
    NQ /= np.linalg.norm(NQ, axis=2, keepdims=True) + 1e-9
    N = NQ[:, :np_]

    def uv(mat, p):
        s_ = car.z0 - p[2]
        if mat == SIDE: return s_/car.L*128, (1 - p[1]/(car.H+.02))*32
        if mat == TOP: return (s_+TOPM)/(car.L+2*TOPM)*128, abs(p[0])/W2*32
        front = p[2] > 0
        return abs(p[0])/W2*64, (0 if front else 32) + min(1, max(0, 1-(p[1]-.05)/1.05))*31 + .5

    def color(p, mat, refl):
        ao = min(1, .50 + .62*max(0, p[1]-.10)/.55)
        c = 255*ao
        return (c, c, c, refl*255)

    def emit(mat, pts, nrm, refl, out):
        """pts are for the +x side; also emits the mirror image."""
        for sx in (1, -1):
            q = [np.array(p)*[sx, 1, 1] for p in pts]
            nn = [np.array(n)*[sx, 1, 1] for n in nrm]
            o = np.array(out)*[sx, 1, 1]
            idx = [parts[mat].v(p*U, uv(mat, p), color(p, mat, refl), n) for p, n in zip(q, nn)]
            fn = np.cross(q[1]-q[0], q[2]-q[0])
            if np.linalg.norm(fn) < 1e-9 and len(q) > 3: fn = np.cross(q[2]-q[0], q[3]-q[0])
            if np.dot(fn, o) < 0: idx = idx[::-1]
            (parts[mat].quad if len(idx) == 4 else parts[mat].tri)(*idx)

    cow, rf, rr, dk = car.cab
    for j in range(np_-1):
        for i in range(ns-1):
            a, b, c, d = P[i, j], P[i, j+1], P[i+1, j+1], P[i+1, j]
            n = np.cross(c-a, b-d); n = n/(np.linalg.norm(n)+1e-9)
            ctr = (a+b+c+d)/4
            mid = car.z0 - ctr[2]
            if abs(n[2]) > .72 and (mid < .5 or mid > car.L-.5): mat = ENDS
            elif n[1] > .62: mat = TOP
            else: mat = SIDE
            glass = cow < mid < dk and keep[j] >= 4
            refl = .80 if glass else .55
            if keep[j] == 0: refl = .22
            emit(mat, [a, b, c, d], [N[i, j], N[i, j+1], N[i+1, j+1], N[i+1, j]], refl, n)
    # end caps
    for i, dz in ((0, 1), (ns-1, -1)):
        for j in range(np_-1):
            a, b = P[i, j], P[i, j+1]
            ca, cb = a*[0, 1, 1], b*[0, 1, 1]
            pts = [a, b, cb, ca]
            nn = [N[i, j], N[i, j+1], [0, .1, dz], [0, .1, dz]]
            if j == np_-2: pts, nn = pts[:2]+[ca], nn[:2]+[nn[3]]
            emit(ENDS, pts, nn, .35, [0, 0, dz])

    # ---- solid extras, textured from the swatches at both ends of the top skin
    def solid(pts, col, black, n, refl=0., both=True, twosided=False):
        for sx in ((1, -1) if both else (1,)):
            q = [np.array(p, float)*[sx, 1, 1] for p in pts]
            o = np.array(n, float)*[sx, 1, 1]
            uvs = (125.5, 16) if black else (1.5, 16)
            for flip in ((0, 1) if twosided else (0,)):
                on = -o if flip else o
                idx = [parts[TOP].v(p*U, uvs, (col*255,)*3+(refl*255,), on) for p in q]
                if np.dot(np.cross(q[1]-q[0], q[2]-q[0]), on) < 0: idx = idx[::-1]
                parts[TOP].quad(*idx)

    zf, zr = car.z(.12), car.z(car.L-.12)
    w = car.W/2 - .03
    ub = car.sill + .015
    if lod < 2:
        iw = car.W/2 - .30
        solid([(0, ub, zf), (w*.9, ub, zf), (w*.9, ub, zr), (0, ub, zr)], .25, 1, (0, -1, 0))
        for ax in (car.axF, car.axR):                  # wheel wells
            zc = car.z(ax); r = car.Ra
            top = car.tyre + r
            solid([(iw, ub, zc+r), (iw, top, zc+r), (iw, top, zc-r), (iw, ub, zc-r)], .5, 1, (1, 0, 0))
            hw = car.hw(ax)*.95
            if lod == 0:
                ang = [0, 38, 75, 105, 142, 180]
                ring = [(zc+r*math.cos(math.radians(t)), car.tyre+r*math.sin(math.radians(t))) for t in ang]
                for (za, ya), (zb, yb) in zip(ring, ring[1:]):
                    solid([(hw, ya, za), (hw, yb, zb), (iw, yb, zb), (iw, ya, za)], .55, 1,
                          (0, car.tyre-(ya+yb)/2, zc-(za+zb)/2))
            else:
                solid([(hw, top, zc+r*.6), (hw, top, zc-r*.6), (iw, top, zc-r*.6), (iw, top, zc+r*.6)], .5, 1, (0, -1, 0))
    if lod < 2:                                       # mirrors
        s_ = cow + .30
        mx = car.hw(s_)*.93; my = interp(car.belt, s_)+.05; mz = car.z(s_)
        box = lambda x0, x1, y0, y1, z0, z1, blk=0: [
            solid([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], .85, blk, (1,0,0), .3),
            solid([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], 1, blk, (0,1,0), .3),
            solid([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)], .9, blk, (0,0,1), .3),
            solid([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], .4, 1, (0,0,-1), .3)]
        if car.id != 'apexlm':
            box(mx, mx+.17, my, my+.105, mz+.05, mz-.05)
    # wings
    parts[TOP].late = len(parts[TOP].tris)
    sp = car.spoiler
    if sp:
        zt = car.z(car.L)
        ty = interp(car.top, car.L-.15)
        def wing(h, chord, half, zc, th=.035, ends_=0, legs=1, tilt=.03):
            y = ty+h
            solid([(0,y+tilt*0,zc+chord),(half,y,zc+chord),(half,y+tilt,zc),(0,y+tilt,zc)], 1, 0, (0,1,.1), .5)
            solid([(0,y-th,zc+chord),(half,y-th,zc+chord),(half,y+tilt-th,zc),(0,y+tilt-th,zc)], .45, 0, (0,-1,0))
            solid([(0,y+tilt,zc),(half,y+tilt,zc),(half,y+tilt-th,zc),(0,y+tilt-th,zc)], .7, 0, (0,0,-1))
            solid([(0,y,zc+chord),(half,y,zc+chord),(half,y-th,zc+chord),(0,y-th,zc+chord)], .9, 0, (0,0,1))
            if ends_:
                solid([(half,y-ends_,zc+chord),(half,y+.06,zc+chord),(half,y+tilt+.06,zc-.02),(half,y-ends_,zc-.02)], .85, 0, (1,0,0), .3, twosided=True)
            else:
                solid([(half,y-th,zc+chord),(half,y,zc+chord),(half,y+tilt,zc),(half,y+tilt-th,zc)], .8, 0, (1,0,0))
            if legs and h > .05:
                lx = half*.72
                solid([(lx,ty-.05,zc+chord*.8),(lx,y,zc+chord*.8),(lx,y,zc+chord*.25),(lx,ty-.05,zc+chord*.25)], .5, legs == 2, (1,0,0), twosided=True)
        if sp == 'roof':
            y = interp(car.top, rr); z = car.z(rr)
            r = car.roofw*.93
            solid([(0,y,z+.02),(r,y-.05,z+.02),(r,y-.055,z-.20),(0,y-.005,z-.20)], 1, 0, (0,1,0), .4)
            solid([(0,y-.045,z-.20),(r,y-.09,z-.20),(r,y-.055,z-.20),(0,y-.005,z-.20)], .55, 0, (0,0,-1))
            solid([(0,y-.045,z-.20),(r,y-.09,z-.20),(r,y-.09,z),(0,y-.045,z)], .4, 0, (0,-1,0))
        elif sp == 'low': wing(.10, .20, car.W*.40, zt+.02)
        elif sp == 'lip': wing(.022, .16, car.W*.43, zt+.0, legs=0, tilt=.035)
        elif sp == 'wing': wing(.20, .24, car.W*.44, zt+.02, ends_=.12)
        elif sp == 'gt': wing(.24, .27, car.W*.43, zt+.02, ends_=.20)
        elif sp == 'lm': wing(.24, .36, car.W*.485, zt-.06, ends_=.30, legs=2, tilt=.05)
    if car.scoop and lod == 0:
        s0, s1 = (cow-.55, cow-.18)
        y0, y1 = interp(car.top, s0), interp(car.top, s1)
        solid([(0,y0+.065,car.z(s0)),(.24,y0+.06,car.z(s0)),(.26,y1+.012,car.z(s1)),(0,y1+.018,car.z(s1))], 1, 0, (0,1,0), .5)
        solid([(0,y0-.01,car.z(s0)),(.24,y0-.015,car.z(s0)),(.24,y0+.06,car.z(s0)),(0,y0+.065,car.z(s0))], .6, 1, (0,0,1))
        solid([(.24,y0-.015,car.z(s0)),(.24,y0+.06,car.z(s0)),(.26,y1+.012,car.z(s1)),(.26,y1,car.z(s1))], .8, 0, (1,0,0), .3)
    return [g for p in parts.values() if p.tris for g in facing(p, blob)]


# Which way round the car can each triangle be seen from? The camera's place in the car's own frame is put in one of 32
# directions and 4 distances; a group of triangles that all face away from there is not sent to the graphics chip at all.
RINGS = ((2.2, 3, 4), (4, 5.2, 7), (7, 10, 14), (14, 40, 250))
RISE = (0, .12, .28, .45, .65)


# Each quarter turn has 8 steps, finest (1.4 degrees) dead ahead and dead behind, where the driving camera sits.
def eyes():
    out = []
    for ring in RINGS:
        for k in range(32):
            sx, sz, i = -1 if k & 8 else 1, -1 if k & 16 else 1, k & 7; f0, f1 = (90*(q/8)**2 for q in (i, i+1))
            fs = [math.radians(f) for f in (f0-.5, (f0+f1)/2, min(90.5, f1+.5))]
            out.append([(sx*math.sin(f)*d, max(.15, d*e), sz*math.cos(f)*d) for d in ring for e in RISE for f in fs])
    return np.array(out)                                # 128 x samples x 3


EYES = eyes()


def facing(p, blob):
    """Splits a part by facing -> [(mat, batches, offset, masks[4], shiny)]"""
    V = np.array([v[:3] for v in p.verts], float)/U; al = np.array([v[8] for v in p.verts])
    T = np.array(p.tris); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b-a, c-a); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9
    vis = np.zeros((128, len(T)), bool)
    for k in range(128): vis[k] = (np.einsum('ij,kj->ik', EYES[k], n)-(n*a).sum(1) > -.01).any(0)
    shiny = al[T].max(1) > 0
    # merge triangles seen from the same places, as long as sending a few too many costs less than one more group
    w = np.array([(2., 3, 2, 1)[k//32]*(5 if k & 16 and k & 7 < 4 else 1) for k in range(128)]); w /= w.sum()
    G = {}
    late = getattr(p, 'late', len(T))                   # wings go after the body behind them, or their smoothed edges get lost
    for t in range(len(T)): G.setdefault(((t >= late, bool(shiny[t])), vis[:, t].tobytes()), []).append(t)
    G = [[sh, np.frombuffer(m, bool), ts] for (sh, m), ts in sorted(G.items())]
    cost = lambda m, k: float(w @ m)*(k+6)
    while True:
        best = (1e-9, None)
        for i in range(len(G)):
            for j in range(i):
                if G[i][0] != G[j][0]: continue
                gain = cost(G[i][1], len(G[i][2]))+cost(G[j][1], len(G[j][2]))-cost(G[i][1] | G[j][1], len(G[i][2])+len(G[j][2]))
                if gain > best[0]: best = (gain, (i, j))
        if best[1] is None: break
        i, j = best[1]; G[j] = [G[j][0], G[j][1] | G[i][1], G[j][2]+G[i][2]]; del G[i]
    out = []
    for sh, _, ts in sorted(G, key=lambda g: (g[0][0], np.median(g[2]))):
        q = Part(p.mat); m = {}; ts = sorted(ts)
        for t in ts:
            for i in p.tris[t]:
                if i not in m: m[i] = len(q.verts); q.verts.append(p.verts[i])
            q.tris.append(tuple(m[i] for i in p.tris[t]))
        v = vis[:, ts].any(1)
        out.append((*blob.part(q), [sum(1 << k for k in range(32) if v[r_*32+k]) for r_ in range(4)], any(sh)))        # wings join the reflection pass, though they reflect nothing: without it their edges come out ragged
    return out


def build_wheel(car, lod, blob):
    p = Part(lod*8+WHEEL)
    n = {0: 12, 1: 8, 2: 6}[lod]
    r, w = car.tyre, car.tw
    ring = [(math.sin(2*math.pi*(i+.5)/n), math.cos(2*math.pi*(i+.5)/n)) for i in range(n)]
    r2 = r/math.cos(math.pi/n)**.5
    face = [p.v((w/2*U, y*r2*U, z*r2*U), (16+y*15.4, 16+z*15.4), (255, 255, 255, 0), (1, .15*y, .15*z)) for y, z in ring]
    c = p.v(((w/2-.035)*U, 0, 0), (16, 16), (255, 255, 255, 0), (1, 0, 0))
    for i in range(n):
        p.tri(c, face[i], face[(i+1) % n])
    if lod < 2:
        a = [p.v((w/2*U, y*r2*U, z*r2*U), (16, .7), (200, 200, 200, 0), (0, y, z)) for y, z in ring]
        b = [p.v((-w/2*U, y*r2*U, z*r2*U), (16, .7), (120, 120, 120, 0), (0, y, z)) for y, z in ring]
        for i in range(n):
            k = (i+1) % n
            p.quad(a[i], b[i], b[k], a[k])
    # enforce outward winding
    fixed = []
    for t in p.tris:
        q = [np.array(p.verts[i][:3], float) for i in t]
        nr = np.cross(q[1]-q[0], q[2]-q[0]); ctr = sum(q)/3
        out = np.array([1, 0, 0]) if all(v[0] > 0 for v in q) else ctr*[0, 1, 1]
        fixed.append(t if np.dot(nr, out) > 0 else t[::-1])
    p.tris = fixed
    return (*blob.part(p), [0xFFFFFFFF]*4, False)


# ---------------------------------------------------------------- skins
class Canvas:
    """Supersampled painter that keeps 'how much paint, how bright' apart from fixed colours."""

    def __init__(s, w, h, x0, x1, y0, y1):
        s.w, s.h, s.x0, s.x1, s.y0, s.y1 = w, h, x0, x1, y0, y1
        s.rgb = Image.new('RGB', (w*SS, h*SS), (0, 0, 0))
        s.mask = Image.new('L', (w*SS, h*SS), 255)
        s.bri = Image.new('L', (w*SS, h*SS), 200)
        s.acc = Image.new('L', (w*SS, h*SS), 0)
        s.d = [ImageDraw.Draw(i) for i in (s.rgb, s.mask, s.bri, s.acc)]

    def pt(s, p):
        return ((p[0]-s.x0)/(s.x1-s.x0)*s.w*SS, (p[1]-s.y0)/(s.y1-s.y0)*s.h*SS)

    def poly(s, pts, c):
        """c: palette index (fixed colour) or float brightness of paint."""
        q = [s.pt(p) for p in pts]
        if isinstance(c, float):
            s.d[2].polygon(q, fill=int(c*200)); s.d[1].polygon(q, fill=255); s.d[3].polygon(q, fill=0)
        else:
            s.d[1].polygon(q, fill=0); s.d[3].polygon(q, fill=255 if c == ACC else 0)
            s.d[0].polygon(q, fill=FIXED[c-8] or (128, 128, 128))

    def shade(s, pts, c):
        s.d[2].polygon([s.pt(p) for p in pts], fill=int(c*200))

    def rect(s, x0, y0, x1, y1, c): s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)

    def ell(s, cx, cy, rx, ry, c):
        s.poly([(cx+rx*math.cos(t*math.pi/16), cy+ry*math.sin(t*math.pi/16)) for t in range(32)], c)

    def line(s, pts, w, c):
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0]-a[0], b[1]-a[1]; l = math.hypot(dx, dy) or 1
            nx, ny = -dy/l*w/2, dx/l*w/2
            s.poly([(a[0]+nx, a[1]+ny), (b[0]+nx, b[1]+ny), (b[0]-nx, b[1]-ny), (a[0]-nx, a[1]-ny)], c)

    def text(s, cx, cy, size, t, c, font='/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'):
        """Centred text; size in metres of cap height, respecting the canvas aspect."""
        f = ImageFont.truetype(font, 200)
        bb = f.getbbox(t)
        im = Image.new('L', (bb[2]-bb[0], bb[3]-bb[1]), 0)
        ImageDraw.Draw(im).text((-bb[0], -bb[1]), t, font=f, fill=255)
        hpx = abs(size/(s.y1-s.y0)*s.h*SS); wpx = size*im.width/im.height/abs(s.x1-s.x0)*s.w*SS
        im = im.resize((max(1, int(wpx)), max(1, int(hpx))))
        x, y = s.pt((cx, cy)); at = (int(x-im.width/2), int(y-im.height/2))
        s.rgb.paste(FIXED[c-8] or (128, 128, 128), at, im)
        s.mask.paste(0, at, im); s.acc.paste(255 if c == ACC else 0, at, im)

    def index(s):
        box = lambda im: np.asarray(im.resize((s.w, s.h), Image.BOX), float)
        rgb, m, b, a = box(s.rgb), box(s.mask)/255, box(s.bri)/200, box(s.acc)/255
        out = np.zeros((s.h, s.w), np.uint8)
        ramp = np.array(RAMP)
        pal = np.array([c or (999, 999, 999) for c in FIXED], float)
        for y in range(s.h):
            for x in range(s.w):
                mm = m[y, x]
                if mm > .5:
                    lum = rgb[y, x].mean()/255 if mm < 1 else 0
                    v = b[y, x]*mm + lum
                    out[y, x] = np.argmin(abs(ramp - v))
                elif a[y, x] > .5: out[y, x] = ACC
                else:
                    c = rgb[y, x]/max(1e-3, 1-mm)*(1-mm*.8)
                    out[y, x] = 8 + np.argmin(((pal - c)**2).sum(1))
        return out


def skin_side(car):
    H = car.H+.02
    c = Canvas(128, 32, 0, car.L, H, 0)
    bl = lambda s_: interp(car.belt, s_)
    ss = np.linspace(0, car.L, 60)
    # light rolls off towards the sill; the crease catches it
    for k in range(24):
        y0, y1 = H*k/24, H*(k+1)/24
        t = min(1, max(0, (y0-car.sill)/(.85-car.sill)))
        c.shade([(0, y0), (car.L, y0), (car.L, y1), (0, y1)], .60 + .42*t)
    sec = lambda s_, i: car.section(s_)[i][1]
    c.line([(s_, car.sill+(bl(s_)-car.sill)*.70) for s_ in ss], .045, 1.14)
    c.line([(s_, car.sill+(bl(s_)-car.sill)*.62) for s_ in ss], .04, .78)
    if car.livery:
        c.poly([(0, .42), (1.5, .52), (3.0, .60), (car.L, .74), (car.L, .60), (2.6, .30), (.9, .24), (0, .28)], ACC)
        c.poly([(0, .27), (.9, .22), (2.6, .27), (car.L, .57), (car.L, .52), (2.6, .22), (.9, .17), (0, .22)], WHITE)
    # sills and bumpers
    c.rect(0, 0, car.L, car.sill+.05, BLACK)
    c.line([(car.axF+car.Ra, car.sill+.085), (car.axR-car.Ra, car.sill+.085)], .04, .54)
    # doors
    d0, d1 = car.door
    lw = .034
    for dd in ([car.door] if len(car.pillars) < 2 or car.id == 'pico' else [car.door, (d1, car.pillars[1][0]+.12)]):
        a, b = dd
        c.line([(a, bl(a)), (a+.02, car.sill+.10)], lw, .38)
        c.line([(b, bl(b)), (b-.02, car.sill+.10)], lw, .38)
        c.line([(a, car.sill+.10), (b, car.sill+.10)], lw, .38)
        c.rect(b-.24, bl(b)-.10, b-.07, bl(b)-.055, BLACK if car.id != 'vantor' else WHITE)
    # bumper joints, marker lights
    c.line([(.44, car.sill+.05), (.42, bl(.42)-.06)], lw, .54)
    c.line([(car.L-.42, car.sill+.05), (car.L-.44, bl(car.L-.4)-.08)], lw, .54)
    c.rect(.16, .43, .30, .49, AMBER)
    c.rect(car.L-.30, .45, car.L-.16, .51, RED)
    # arch lips
    for ax in (car.axF, car.axR):
        c.line([(ax+(car.Ra+.02)*math.cos(t), car.tyre+(car.Ra+.02)*math.sin(t)) for t in np.linspace(0, math.pi, 14)], .035, .60)
    if car.intake:
        s_ = car.door[1]+.14
        c.poly([(s_, bl(s_)-.12), (s_+.36, bl(s_)-.05), (s_+.30, .40), (s_+.12, .38)], BLACK)
        c.line([(s_-.03, bl(s_)-.12), (s_+.10, .37)], .04, 1.1)
    if car.vents:
        c.poly([(1.42, .62), (1.58, .64), (1.58, .46), (1.45, .46)], BLACK)
    if car.id == 'vantor':
        c.line([(.2, .50), (car.L-.2, .50)], .045, ACC)
    if car.id == 'boreal':
        c.line([(.2, .40), (car.L-.2, .40)], .05, .54)
    # side glass
    cow, rf, rr, dk = car.cab
    P4 = lambda s_: car.section(s_)[4][1]
    P5 = lambda s_: car.section(s_)[5][1]
    g = np.linspace(cow+.04, dk-.04, 60)
    c.poly([(s_, P4(s_)-.012) for s_ in g]+[(s_, max(P4(s_), P5(s_)-.012)) for s_ in g[::-1]], BLACK)
    inn = [s_ for s_ in g if P5(s_)-P4(s_) > .095]
    soft = car.roof == 'soft'
    if soft: inn = [s_ for s_ in inn if s_ < car.pillars[0][0]]
    lo = [(s_, P4(s_)+.028) for s_ in inn]; hi = [(s_, P5(s_)-.052) for s_ in inn[::-1]]
    c.poly(lo+hi, GLASS)
    mid = lambda s_, k: P4(s_)+.028+(P5(s_)-.08-P4(s_))*k
    c.poly([(s_, mid(s_, .52)) for s_ in inn]+hi, GLASS2)
    for pz, pw in car.pillars:
        lean = .10
        if inn[0] < pz < inn[-1]:
            c.poly([(pz-pw/2+lean*.4, P4(pz)), (pz+pw/2+lean*.4, P4(pz)), (pz+pw/2-lean*.3, P5(pz)-.03), (pz-pw/2-lean*.3, P5(pz)-.03)],
                   BLACK if len(car.pillars) > 1 and pz == car.pillars[0][0] else .80)
    if car.livery:
        c.ell(car.door[0]+.45, .53, .24, .19, WHITE)
        c.text(car.door[0]+.45, .53, .24, '8', BLACK)
        c.text(3.36, .50, .10, 'OXO', WHITE)
    im = c.index()
    return im


def skin_top(car):
    W2 = car.W/2+.03
    c = Canvas(128, 32, -TOPM, car.L+TOPM, 0, W2)
    ss = np.linspace(0, car.L, 60)
    cow, rf, rr, dk = car.cab
    c.shade([(-TOPM, 0), (car.L+TOPM, 0), (car.L+TOPM, W2), (-TOPM, W2)], 1.0)
    for s_ in ss:                                        # soft edge towards the flanks
        hw = car.hw(s_)
        c.shade([(s_-.05, hw*.80), (s_+.05, hw*.80), (s_+.05, W2), (s_-.05, W2)], .90)
    if car.stripes:
        c.rect(0, .10, car.L, .32, ACC)
        c.rect(0, .36, car.L, .39, ACC)
    if car.livery:
        c.poly([(0, 0), (cow, 0), (cow, .16), (0, .45)], ACC)
        c.poly([(0, .47), (cow, .18), (cow, .25), (0, .56)], WHITE)
        c.rect(rr, 0, car.L, .30, ACC)
        c.rect(rr, .30, car.L, .37, WHITE)
        c.ell(.62, 0, .24, .26, WHITE); c.text(.62, .0, .2, '8', BLACK)
    # bonnet shut lines, centre creases
    hw = lambda s_: car.hw(s_)
    if car.id not in ('falco', 'apexlm'):
        c.line([(.17, 0), (.18, hw(.3)*.70)], .035, .54)
        c.line([(.18, hw(.3)*.72), (cow-.02, hw(cow)*.80)], .035, .54)
        c.line([(.30, hw(.4)*.40), (cow-.05, hw(cow)*.46)], .04, 1.14)
        c.line([(.30, hw(.4)*.35), (cow-.05, hw(cow)*.41)], .04, .80)
        c.line([(dk+.05, hw(dk)*.74), (car.L-.10, hw(dk)*.74)], .03, .54)
        c.line([(car.L-.08, 0), (car.L-.08, hw(dk)*.74)], .035, .54)
    else:
        for k in range(5):                               # louvred engine cover
            s_ = rr+.36+k*.13
            c.rect(s_, 0, s_+.07, .42, BLACK)
        c.poly([(.55, .30), (.95, .36), (.95, .62), (.60, .58)], BLACK)
    if car.vents or car.id == 'vantor':
        c.poly([(.75, .30), (1.05, .30), (1.0, .52), (.80, .52)], BLACK)
    if car.scoop:
        c.rect(cow-.56, 0, cow-.50, .22, BLACK)
    c.rect(cow-.05, 0, cow+.03, hw(cow)*.82, BLACK)       # wipers' tray
    # windscreen and rear window
    def glass(a, b, top, inset):
        q = np.linspace(a, b, 12)
        xe = [car.section(s_)[5][0] for s_ in q]
        c.poly([(q[0], 0)]+[(s_, x-.015) for s_, x in zip(q, xe)]+[(q[-1], 0)], BLACK)
        q2 = np.linspace(a+.05, b-.05, 12)
        xe = [car.section(s_)[5][0] for s_ in q2]
        c.poly([(q2[0], 0)]+[(s_, x-.075) for s_, x in zip(q2, xe)]+[(q2[-1], 0)], GLASS)
        m0, m1 = (a+(b-a)*.55, b-.05) if top else (a+.05, a+(b-a)*.45)
        q3 = np.linspace(m0, m1, 8)
        c.poly([(q3[0], 0)]+[(s_, car.section(s_)[5][0]-.075) for s_ in q3]+[(q3[-1], 0)], GLASS2)
    if car.roof == 'soft':
        c.rect(rf-.04, 0, dk+.02, W2, BLACK)
        c.rect(rf+.0, 0, dk-.05, car.roofw-.02, GLASS)
        for k in (.18, .45): c.rect(rf+k, 0, rf+k+.035, car.roofw, BLACK)
        glass(cow+.01, rf-.01, 1, 0)
        c.rect(rr+.10, 0, dk-.12, .36, GLASS2)
    else:
        glass(cow+.01, rf-.01, 1, 0)
        glass(rr+.02, (dk-.04) if not car.intake else rr+.34, 0, 0)
    if car.id in ('raijin', 'pico'):
        c.rect(rf+.18, 0, rf+.62, .32, .38); c.rect(rf+.21, 0, rf+.59, .29, GLASS)
    # swatches
    c.rect(-TOPM, 0, -.02, W2, .95)
    c.rect(car.L+.02, 0, car.L+TOPM, W2, BLACK)
    return c.index()


def skin_ends(car):
    W2 = car.W/2+.03
    f = Canvas(64, 32, 0, W2, 1.10, .05)
    r = Canvas(64, 32, 0, W2, 1.10, .05)
    w = car.W/2
    for cv in (f, r):
        for k in range(16):
            y0 = .05+1.05*k/16
            cv.shade([(0, y0), (W2, y0), (W2, y0+.07), (0, y0+.07)], .62+.42*min(1, k/11))
    t0 = interp(car.top, .05); b0 = interp(car.belt, .05)
    nose = interp(car.top, 0)
    def lamp(pts, inner=None):
        f.poly(pts, BLACK)
        cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
        f.poly([(cx+(x-cx)*.84, cy+(y-cy)*.74) for x, y in pts], WHITE)
        if inner: f.ell(cx, cy, inner, inner, GREY); f.ell(cx, cy, inner*.55, inner*.55, WHITE)
    h = car.head
    n = nose
    if h == 'round':
        f.ell(w*.70, n-.02, .13, .125, BLACK); f.ell(w*.70, n-.02, .108, .10, WHITE); f.ell(w*.70, n-.02, .05, .045, GREY)
        f.poly([(0, n-.02), (w*.50, n-.02), (w*.50, n-.12), (0, n-.12)], BLACK); f.rect(0, n-.075, w*.5, n-.06, GREY)
        f.rect(w*.88, n-.06, w*.96, n+.0, AMBER)
    elif h == 'oval':
        f.ell(w*.66, n+.02, .155, .072, BLACK); f.ell(w*.66, n+.02, .135, .055, WHITE); f.ell(w*.62, n+.02, .05, .04, GREY)
        f.ell(0, .36, w*.42, .075, BLACK)
        f.ell(w*.72, .34, .06, .045, WHITE)
    elif h == 'slim':
        lamp([(w*.40, n-.03), (w*.93, n+.01), (w*.92, n-.10), (w*.42, n-.11)])
        f.rect(w*.62, n-.10, w*.65, n+.0, GREY)
        f.rect(0, n-.10, w*.36, n-.035, BLACK); f.rect(w*.94, n-.09, w, n-.01, AMBER)
    elif h == 'sharp':
        lamp([(w*.46, n-.09), (w*.95, n+.05), (w*.96, n-.05), (w*.52, n-.14)], .045)
        f.poly([(0, n-.02), (w*.38, n-.03), (w*.34, n-.13), (0, n-.14)], BLACK)
        f.rect(0, n-.085, w*.36, n-.07, GREY)
        f.ell(w*.74, .30, .07, .055, WHITE)
    elif h == 'quad':
        f.rect(0, n-.18, w*.95, n+.05, BLACK)
        for x in (.60, .82): f.ell(w*x, n-.065, .085, .080, WHITE); f.ell(w*x, n-.065, .04, .036, GREY)
        for k in range(4): f.rect(0, n-.16+k*.05, w*.48, n-.147+k*.05, GREY)
        f.rect(0, n-.24, w, n-.20, GREY)
    elif h == 'wedge':
        lamp([(w*.52, n+.04), (w*.90, n+.17), (w*.95, n+.10), (w*.62, n-.0)], .04)
        f.poly([(w*.30, .32), (w*.84, .34), (w*.80, .20), (w*.36, .19)], BLACK)
        f.poly([(0, .24), (w*.24, .24), (w*.24, .17), (0, .17)], BLACK)
        f.ell(0, n-.03, .05, .035, AMBER)
    elif h == 'lm':
        lamp([(w*.60, n+.10), (w*.92, n+.24), (w*.96, n+.10), (w*.68, n+.02)], .05)
        f.rect(0, .14, w*.90, .25, BLACK); f.rect(0, .19, w*.9, .20, GREY)
        f.rect(w*.50, .28, w*.62, .33, AMBER)
    if h not in ('wedge', 'lm'):
        f.poly([(0, .40), (w*.55, .39), (w*.62, .25), (0, .24)], BLACK)      # lower intake
        f.rect(0, .315, w*.58, .33, GREY)
        f.rect(0, .05, W2, .21, BLACK)
        f.rect(0, .41, .24, .52, WHITE); f.rect(.04, .445, .20, .485, GLASS2)
        if h == 'round' : f.ell(w*.74, .36, .06, .05, WHITE)
    else:
        f.rect(0, .05, W2, .15, BLACK)
    if car.stripes: f.rect(.10, n-.0, .32, 1.1, ACC)
    # ---- rear
    n = interp(car.top, car.L)
    b = interp(car.belt, car.L)
    r.rect(0, .05, W2, .24, BLACK)
    r.line([(0, .46), (w, .46)], .03, .54)
    tl = car.tail
    def light(x0, y0, x1, y1, c=RED):
        r.rect(x0-.018, y0-.018, x1+.018, y1+.018, BLACK); r.rect(x0, y0, x1, y1, c)
    if tl == 'tall':
        light(w*.78, n-.28, w*.95, n+.02); r.rect(w*.78, n-.14, w*.95, n-.07, AMBER); r.rect(w*.78, n-.20, w*.95, n-.145, WHITE)
    elif tl == 'oval':
        r.ell(w*.70, n-.10, .19, .085, BLACK); r.ell(w*.70, n-.10, .17, .065, RED); r.ell(w*.60, n-.10, .05, .04, WHITE); r.ell(w*.82, n-.10, .05, .04, AMBER)
    elif tl == 'bar':
        r.rect(0, n-.17, w*.95, n-.03, BLACK); light(w*.44, n-.155, w*.92, n-.05); r.rect(w*.44, n-.09, w*.62, n-.05, AMBER); r.rect(0, n-.13, w*.40, n-.07, RED)
    elif tl == 'sq':
        light(w*.64, n-.20, w*.95, n-.03); r.rect(w*.64, n-.11, w*.80, n-.03, AMBER); r.rect(w*.64, n-.20, w*.74, n-.12, WHITE)
        r.rect(0, n-.20, w*.55, n-.17, .54)
    elif tl == 'wide':
        r.rect(0, n-.20, w*.96, n-.03, BLACK)
        for k in range(3): r.rect(w*(.45+k*.165), n-.18, w*(.59+k*.165), n-.05, RED)
    elif tl == 'round4':
        if car.id != 'raijin': r.rect(0, n-.22, w*.96, n-.03, BLACK)
        for x, rr_ in ((.80, .082), (.55, .072)):
            r.ell(w*x, n-.125, rr_+.018, rr_+.016, BLACK); r.ell(w*x, n-.125, rr_, rr_*.95, RED); r.ell(w*x, n-.125, rr_*.35, rr_*.35, WHITE if x < .6 else AMBER)
    r.rect(0, .49, .25, .60, WHITE); r.rect(.04, .525, .21, .565, GLASS2)
    if car.id in ('apexlm', 'falco'):
        for k in range(5): r.rect(w*(.16+k*.16), .10, w*(.18+k*.16), .30, GREY)
        r.ell(.0, .40, .16, .055, BLACK); r.ell(.10, .40, .05, .04, GREY)
    else:
        r.ell(w*.62, .235, .06, .05, GREY); r.ell(w*.62, .235, .042, .034, BLACK)
        if car.id in ('raijin', 'vantor'): r.ell(w*.46, .235, .06, .05, GREY); r.ell(w*.46, .235, .042, .034, BLACK)
    if car.stripes: r.rect(.10, .62, .32, 1.1, ACC)
    if car.id == 'pico':
        r.line([(0, .47), (w*.74, .47)], .025, .54)
    return np.concatenate([f.index(), r.index()])


def skin_wheel(car):
    """Left: rim at rest, right: the same rim smeared by rotation."""
    im = np.zeros((32, 64), np.uint8)
    n = 32*SS
    yy, xx = np.mgrid[0:n, 0:n]
    x, y = (xx+.5)/n*2-1, (yy+.5)/n*2-1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rim = .70
    lum = np.full((n, n), 18.)
    lum[(r > .80) & (r < .84)] = 40
    face = np.full((n, n), 30.)
    k, style = 5, car.rim
    if style == 'star5': sp = np.cos(a*5) > (.35 - .35*(r/rim))
    elif style == 'twin5': sp = (np.abs(np.abs(((a/(2*np.pi)*5) % 1)-.5)-.17) * r < .055+.02*(rim-r))
    else: sp = np.cos(a*7) > .15
    metal = 150 + 70*(-y*.7 - x*.4)/rim
    face = np.where(sp, metal, face)
    face = np.where(r > rim*.88, metal*1.1, face)
    face = np.where(r < .17, metal*1.05, face)
    face = np.where(r < .07, 40, face)
    lum = np.where(r < rim, face, lum)
    prof = np.array([lum[(r >= q/64) & (r < (q+1)/64)].mean() for q in range(91)])
    blur = prof[np.minimum(90, (r*64).astype(int))]
    blur = np.where((r < rim) & (r > .17), blur*.9+metal*.10, blur)
    for k, l in enumerate((lum, blur)):
        s_ = np.asarray(Image.fromarray(np.uint8(np.clip(l, 0, 255))).resize((32, 32), Image.BOX), float)
        im[:, k*32:k*32+32] = np.clip(np.round(s_/255*15), 0, 15)
    return im


def ci4(a):
    a = a.astype(np.uint8)
    return ((a[:, 0::2] << 4) | a[:, 1::2]).tobytes()


def main(out, hdr):
    os.makedirs(out, exist_ok=True)
    h = ['/* generated by tools/cargen.py */', '#pragma once',
         'typedef struct { float len, wid, hgt, wb, fo, tyre, tw, headx, heady, tailx, taily; } CarGeo;',
         'static const CarGeo CAR_GEO[] = {']
    prev = []
    for d in CARS:
        car = Car(d)
        blob = Blob()
        tab = []
        for lod in range(3):
            t0 = blob.tris
            tab += build(car, lod, blob)
            tab.append(build_wheel(car, lod, blob))
            print(car.id, 'lod', lod, 'tris', blob.tris-t0)
        sk = [skin_side(car), skin_top(car), skin_ends(car), skin_wheel(car)]
        off = [blob.add(ci4(k), 16) for k in sk]
        # header: magic, nparts, 4 skin offsets, then the part table
        head = 8 + 16 + 28*len(tab)                      # part table, then who sees what
        head = (head+15) & ~15
        b = struct.pack('>4sI4I', b'ACAR', len(tab), *[o+head for o in off])
        for m, n, o, _, _ in tab: b += struct.pack('>HHI', m, n, o)
        for *_, v, sh in tab: b += struct.pack('>5I', *v, sh)
        b = b.ljust(head, b'\0')
        open(f'{out}/{car.id}.car', 'wb').write(b + struct.pack('>I', head)[:0] + bytes(blob.data))
        n0, n1 = interp(car.top, 0), interp(car.top, car.L)
        h.append('  {%.3ff,%.3ff,%.3ff,%.3ff,%.3ff,%.3ff,%.3ff, %.3ff,%.3ff,%.3ff,%.3ff}, /* %s */' % (
            car.L, car.W, car.H, car.wb, car.fo, car.tyre, car.tw, car.W/2*.72, n0+(.1 if car.head in ('wedge', 'lm') else -.03), car.W/2*.75, n1-.11, car.id))
        pal = [tuple(min(255, int(v*q)) for v in (200, 30, 34)) for q in RAMP] + [c or (240, 240, 240) for c in FIXED]
        P = np.array(pal, np.uint8)
        im = np.concatenate([P[k] if k.shape[1] == 128 else np.concatenate([P[k], np.zeros_like(P[k])], 1) for k in sk[:3]])
        prev.append(im)
    h.append('};')
    open(hdr, 'w').write('\n'.join(h)+'\n')
    if len(sys.argv) > 3:
        rows = [np.concatenate(prev[i:i+4], 1) for i in (0, 4)]
        Image.fromarray(np.concatenate(rows)).resize((512*3, 256*3), Image.NEAREST).save(sys.argv[3])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
