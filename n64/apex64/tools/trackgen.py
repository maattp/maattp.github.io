#!/usr/bin/env python3
"""Builds the circuits: ribbon, scenery, baked light, racing line, TV cameras.

The lap is resampled every ~4 m. `d` is the signed distance to the right of the
centre line. Twelve samples make one chunk, stored at two levels of detail.
"""
import math, os, struct, sys
import numpy as np
from meshlib import Part, Blob

U = 32.0            # vertex units per metre
STEP = 4.0
CH = 12             # samples per chunk
(ROAD, CURB, GRASS, DIRT, WALL, RAIL, ROCK, WATER, CROWD, BLDG0, BLDG1, SOLID, CHECKER, CHEVRON,
 AD0, AD1, AD2, AD3, AD4, AD5, GARAGE, LINE, TREE, GLOW, START) = range(25)
# Trees are cut to the shape of their texture, as empty pixels cost as much as full ones: for each level of detail (top, bottom, left and
# right at the top, left and right at the bottom) in texels, with room for the smaller copies of the texture used far off.
CONIFER = [[(1, 63, 28, 37, 7, 58)], [(.5, 63, 26, 39, 7, 58)], [(.5, 63, 21, 49, 5, 58)]]
TREE_CUT = {k: CONIFER for k in ('alp', 'lake', 'sound', 'beach')}
TREE_CUT['coast'] = [[(15, 42, 16, 50, 15, 64), (42, 63, 27, 35, 27, 35)], [(14, 42, 14, 58, 14, 60), (42, 63, 26, 47, 26, 36)], [(12, 63, 4, 64, 20, 56)]]
TREE_FULL = [[(.5, 63, 0, 64, 0, 64)]]*3
F_CURBL, F_CURBR, F_TUNNEL, F_GRAVELL, F_GRAVELR = 1, 2, 4, 8, 16

TRACKS = [
 dict(id='hartfield', theme='park', w=6.5, sun=(.45, .72, -.52), sunc=(1.02, .98, .88), amb=(.44, .50, .60),
      pts=[(0,450,40),(170,490,45),(215,310,90),(350,350,50),(540,260,30),(480,130,20),(310,180,34),(250,50,28),(430,-30,60),(480,-230,38),(270,-270,17),(225,-130,20),(95,-150,30),(65,-300,24),(0,-285,20)],
      hgt=[(0,6),(.12,6),(.25,13),(.40,17),(.52,9),(.65,3),(.80,1),(.92,4)], wall=9, hills=16),
 dict(id='pineridge', theme='alp', w=5.6, sun=(-.60, .62, .50), sunc=(1.04, .97, .84), amb=(.40, .47, .60),
      pts=[(0,260,70),(-70,430,55),(90,570,45),(215,430,15),(120,310,34),(230,190,30),(320,430,70),(470,580,35),(620,480,14),(480,350,40),(570,190,60),(710,90,24),(570,-50,17),(430,60,40),(290,-70,45),(150,-10,30),(120,-230,32),(0,-215,28)],
      hgt=[(0,20),(.10,24),(.22,42),(.34,50),(.45,46),(.55,58),(.64,44),(.76,24),(.88,14)], wall=5, hills=60),
 dict(id='solara', theme='coast', w=5.8, sun=(.62, .34, .71), sunc=(1.12, .76, .50), amb=(.50, .42, .54),
      pts=[(0,330,130),(90,520,80),(60,680,42),(230,740,60),(390,650,28),(330,510,24),(470,430,35),(530,240,45),(390,200,17),(310,310,20),(190,190,40),(260,30,60),(410,-60,21),(300,-210,40),(110,-160,60),(0,-200,26)],
      hgt=[(0,9),(.12,9),(.24,20),(.38,34),(.48,38),(.60,30),(.72,24),(.84,14),(.94,9)], wall=3.2, hills=34, tunnel=[(.255,.325)]),
 dict(id='neonbay', theme='city', w=6.4, sun=(.2, .9, .3), sunc=(.10, .11, .18), amb=(.30, .31, .44),
      pts=[(0,520,24),(190,520,22),(190,370,20),(380,370,24),(400,530,55),(630,500,50),(670,230,100),(520,110,20),(420,190,20),(320,60,30),(360,-170,35),(180,-230,55),(0,-210,25)],
      hgt=[(0,8),(.15,8),(.30,14),(.42,8),(.55,8),(.68,16),(.80,12),(.92,8)], wall=1.4, hills=0, tunnel=[(.555,.625)]),
 # the lap goes round the lake: `lake` is its shore, `water` the rectangle of it the game draws
 dict(id='louise', theme='lake', w=5.9, sun=(-.50, .62, -.42), sunc=(1.04, .98, .86), amb=(.42, .49, .62),
      pts=[(0,0,300),(-12,290,160),(30,560,110),(85,745,48),(215,760,48),(285,610,30),(440,655,19),(465,470,50),(345,365,36),(365,165,60),(500,65,22),(440,-145,42),(255,-110,26),(200,-285,40),(0,-275,36)],
      hgt=[(0,4.5),(.12,4.5),(.22,7),(.30,13),(.38,25),(.48,41),(.57,47),(.66,38),(.76,24),(.87,11),(.95,5)], wall=4.6, hills=52, tunnel=[(.600,.645)],
      lake=[(22,100),(14,290),(50,550),(100,690),(185,700),(240,590),(275,400),(285,200),(250,120),(130,78)], water=(12,300,60,730)),
 # up the waterfront with the bay on the left, round the Space Needle, back through downtown and down under the city
 dict(id='seattle', theme='sound', w=6.0, sun=(.70, .46, -.24), sunc=(1.10, .94, .74), amb=(.42, .47, .58),
      pts=[(0,0,300),(-8,250,200),(50,470,120),(55,650,24),(-120,665,26),(-150,800,24),(-330,790,34),(-350,590,60),(-215,500,24),(-225,270,17),(-400,260,19),(-410,-30,45),(-290,-150,40),(-250,-330,36),(0,-330,34)],
      hgt=[(0,4),(.19,4),(.24,8),(.32,25),(.44,29),(.54,27),(.62,30),(.72,30),(.80,20),(.86,9),(.92,4.5)], wall=1.9, hills=0, tunnel=[(.835,.875)],
      shore=.20, low=(.20,.50), water=(6,1000,-1000,1000)),
 # north along the sand with Lake Huron on the left, in under the town sign, home through the pines
 dict(id='sauble', theme='beach', w=6.2, sun=(.60, .58, .34), sunc=(1.08, .99, .82), amb=(.45, .49, .58),
      pts=[(0,0,300),(16,330,300),(-8,690,46),(-215,660,30),(-235,820,40),(-430,800,55),(-520,620,60),(-385,480,48),(-470,310,36),(-300,200,30),(-330,20,70),(-480,-120,38),(-380,-320,55),(-180,-250,30),(-125,-385,32),(0,-365,34)],
      hgt=[(0,5.4),(.19,5.4),(.26,7),(.36,9),(.46,17),(.55,11),(.65,15),(.78,8),(.90,5.4)], wall=4.4, hills=20, shore=.185, water=(34,1000,-1000,1000)),
]

THEME = dict(
 park=dict(g0=(96,128,52), g1=(132,150,66), far=(92,122,58), road=(206,204,200), dirt=(206,182,136), rock=(150,140,122), rail='rail'),
 alp=dict(g0=(84,112,52), g1=(116,132,66), far=(66,92,56), road=(190,190,194), dirt=(176,160,130), rock=(158,156,156), rail='rail'),
 coast=dict(g0=(150,134,78), g1=(176,150,88), far=(140,122,78), road=(206,194,184), dirt=(214,180,130), rock=(214,176,136), rail='wall'),
 city=dict(g0=(92,92,100), g1=(100,100,110), far=(58,58,72), road=(168,168,184), dirt=(120,120,128), rock=(90,90,100), rail='wall'),
 lake=dict(g0=(86,112,54), g1=(120,134,70), far=(66,92,56), road=(192,192,198), dirt=(180,168,142), rock=(166,164,166), rail='rail'),
 sound=dict(g0=(142,142,146), g1=(150,150,152), far=(128,132,136), road=(184,186,194), dirt=(120,120,128), rock=(130,128,126), rail='wall'),
 beach=dict(g0=(112,132,62), g1=(160,158,92), far=(84,112,58), road=(208,204,196), dirt=(236,212,166), rock=(196,178,144), rail='rail'))


def path(V, start, res=.5):
    """Closed polyline with filleted corners (x, z, radius), eased a little so steering builds up."""
    n = len(V); P = [np.array(v[:2], float) for v in V]; tl = []; ar = []
    for i in range(n):
        a, b = P[i-1]-P[i], P[(i+1) % n]-P[i]; a /= np.linalg.norm(a); b /= np.linalg.norm(b)
        half = math.acos(np.clip(a@b, -1, 1))/2; tl.append(V[i][2]/math.tan(half)); ar.append((a, b, half))
    out = []
    for i in range(n):
        j = (i+1) % n; k = np.linalg.norm(P[j]-P[i])
        assert tl[i]+tl[j] < k+1e-6, f'corner {i}-{j}: tangents {tl[i]:.0f}+{tl[j]:.0f} > {k:.0f}'
    for i in range(n):
        a, b, half = ar[i]; r = V[i][2]; t0, t1 = P[i]+a*tl[i], P[i]+b*tl[i]
        c = P[i]+(a+b)/np.linalg.norm(a+b)*r/math.sin(half)
        a0 = math.atan2(*(t0-c)[::-1]); da = (math.atan2(*(t1-c)[::-1])-a0+math.pi) % (2*math.pi)-math.pi
        for q in np.arange(0, abs(da)*r, res): an = a0+da*q/(abs(da)*r); out.append(c+r*np.array([math.cos(an), math.sin(an)]))
        t2 = P[(i+1) % n]+ar[(i+1) % n][0]*tl[(i+1) % n]; L = np.linalg.norm(t2-t1)
        for q in np.arange(0, L, res): out.append(t1+(t2-t1)*q/L)
    O = np.array(out)
    for c in (0, 1): O[:, c] = smooth(O[:, c], 14, 2)
    return np.roll(O, -np.hypot(O[:, 0]-start[0], O[:, 1]-start[1]).argmin(), 0)


def smooth(a, k, it=1):
    ker = np.ones(2*k+1)/(2*k+1)
    for _ in range(it): a = np.convolve(np.concatenate([a[-k:], a, a[:k]]), ker, 'valid')
    return a


class Noise2:
    def __init__(s, seed): s.g = np.random.default_rng(seed).random((64, 64))
    def __call__(s, x, z, scale, octv=4):
        o = 0; a = 1; t = 0
        for _ in range(octv):
            X, Z = np.asarray(x)/scale, np.asarray(z)/scale
            i, j = np.floor(X).astype(int), np.floor(Z).astype(int); f, g = X-i, Z-j
            f, g = f*f*(3-2*f), g*g*(3-2*g); G = s.g
            v = (G[j%64, i%64]*(1-f)+G[j%64, (i+1)%64]*f)*(1-g)+(G[(j+1)%64, i%64]*(1-f)+G[(j+1)%64, (i+1)%64]*f)*g
            o = o+a*v; t += a; a *= .5; scale *= .5
        return o/t


LAP = 14                                   # metres the ground may run on under its neighbour
SKIRT = 14                                 # and how far down its cut edge hangs


class Track:
    def __init__(s, d, seed):
        s.__dict__.update(d); s.tun = d.get('tunnel', []); s.urban = s.theme in ('city', 'sound'); s.clear = (3, 4); s.wild = s.theme in ('park', 'alp', 'lake', 'beach')
        s.T = THEME[s.theme]; s.rng = np.random.default_rng(seed); s.nz = Noise2(seed)
        P = path(s.pts, (0, 0))
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(P, -1, 0)-P, axis=1))])
        n = int(round(L[-1]/STEP/CH))*CH; s.n = n; s.len = L[-1]; s.ds = L[-1]/n
        q = np.arange(n)*s.ds; Pc = np.concatenate([P, P[:1]])
        s.x, s.zz = np.interp(q, L, Pc[:, 0]), np.interp(q, L, Pc[:, 1])
        c = (s.x.min()+s.x.max())/2, (s.zz.min()+s.zz.max())/2; s.x -= c[0]; s.zz -= c[1]; s.c0 = np.array(c)
        # height by smoothing piecewise-linear knots
        k = s.hgt+[(1+s.hgt[0][0], s.hgt[0][1])]
        s.y = smooth(np.interp(np.arange(n)/n, [a for a, _ in k], [b for _, b in k]), 14, 3)
        C = np.stack([s.x, s.zz], 1); s.C = C
        f = np.roll(C, -1, 0)-np.roll(C, 1, 0); f /= np.linalg.norm(f, axis=1, keepdims=True); s.f = f
        s.R = np.stack([-f[:, 1], f[:, 0]], 1)                  # right of travel, (x,z)
        hd = np.unwrap(np.arctan2(f[:, 0], f[:, 1])); hd2 = np.concatenate([hd[-2:]-(hd[-1]+(hd[-1]-hd[-2])-hd[0]), hd])
        dh = np.roll(hd, -1)-np.roll(hd, 1); dh = (dh+np.pi) % (2*np.pi)-np.pi
        s.k = smooth(dh/(2*s.ds), 2)                             # + = turning left (heading grows towards +x = left)
        s.bank = np.clip(smooth(s.k, 5, 2)*2.2, -.075, .075)     # inside edge lower
        s.w = np.full(n, float(s.w))
        s.line()
        s.flags = np.zeros(n, int)
        tight = np.abs(smooth(s.k, 3))
        for i in range(n):
            if tight[i] > 1/170:
                inner = F_CURBL if s.k[i] > 0 else F_CURBR
                s.flags[i] |= inner
            j = np.abs(s.k[(i+np.arange(-9, 5)) % n]).max()
            jj = (i+np.arange(-9, 5)) % n; kk = s.k[jj][np.abs(s.k[jj]).argmax()]
            if j > 1/120: s.flags[i] |= F_CURBR if kk > 0 else F_CURBL
            if s.wild and j > 1/110: s.flags[i] |= F_GRAVELR if kk > 0 else F_GRAVELL
        for a, b in s.tun: s.flags[int(a*n):int(b*n)] |= F_TUNNEL
        # barrier distance: wider on the outside of corners, never into another part of the lap
        s.wall_ = [None, None]
        for sd, sg in enumerate((-1, 1)):
            out = np.clip(sg*np.array([s.k[(i+np.arange(-12, 6)) % n].mean() for i in range(n)])*220, 0, 1)
            base = s.w+s.wall+out*(8 if s.theme == 'park' else 4 if s.theme in ('alp', 'lake', 'beach') else 0)
            base = np.where(s.flags & F_TUNNEL, s.w+1.2, base)
            for i in range(n):
                r = 1/max(1e-6, -sg*s.k[i]) if -sg*s.k[i] > 0 else 1e9
                base[i] = min(base[i], max(s.w[i]+1.0, r*.72))
                while base[i] > s.w[i]+1 and s.near(s.at(i, sg*base[i]))[0] < base[i]*.93: base[i] -= .5
            m = np.array([base[(i+np.arange(-4, 5)) % n].min() for i in range(n)])
            s.wall_[sd] = smooth(m, 3)
        s.light = np.ones(n)
        for i in range(n):
            if s.flags[i] & F_TUNNEL: s.light[i] = .55+.2*math.cos(i*math.pi/2)

    def at(s, i, d): return s.C[i % s.n]+s.R[i % s.n]*d

    def near(s, p):
        d = np.hypot(s.C[:, 0]-p[0], s.C[:, 1]-p[1]); j = d.argmin(); return d[j], j

    def ground(s, i, d):
        """Height of the drivable surface; the game uses the same formula."""
        i %= s.n; w = s.w[i]
        return s.y[i]-s.bank[i]*-1*np.clip(d, -w, w)*1.0-.035*max(0, abs(d)-w)

    def line(s):
        n = s.n; lim = s.w-1.25; o = np.zeros(n)
        for step in (16, 8, 4, 2, 1, 1):
            for _ in range(400 if step > 1 else 150):
                P = s.C+s.R*o[:, None]
                g = (np.roll(P, step, 0)+np.roll(P, -step, 0))/2-P
                o = np.clip(o+(g*s.R).sum(1)*.55, -lim, lim)
            o = np.clip(smooth(o, max(1, step//2)), -lim, lim)
        s.o = smooth(o, 2, 2)
        P = s.C+s.R*s.o[:, None]; a, b = P-np.roll(P, 2, 0), np.roll(P, -2, 0)-P
        c = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]
        s.lk = smooth(-c/(np.linalg.norm(a, axis=1)*np.linalg.norm(b, axis=1)*np.linalg.norm(np.roll(P, -2, 0)-np.roll(P, 2, 0), axis=1)/2+1e-6), 1)

    # -------------------------------------------------------------- terrain
    def H(s, p):
        d2 = (s.C[:, 0]-p[0])**2+(s.C[:, 1]-p[1])**2; w = 1/(d2+60)**2
        base = (w*s.y).sum()/w.sum(); dm = math.sqrt(d2.min())
        t = np.clip((dm-14)/90, 0, 1); t = t*t*(3-2*t)
        h = s.nz(p[0], p[1], 190)
        if s.theme == 'coast':
            sea = s.sea(p, dm)
            y = base+(h*1.5-.35)*s.hills*t
            return y*(1-sea)+(-3)*sea
        if s.theme == 'lake':
            L = s.inlake(p); t *= np.clip(-L/5-.15, 0, 1); q = np.clip(-L/4.5, 0, 1); q = q*q*(3-2*q); base = base*(1-(1-q)*np.clip((dm-9)/22, 0, 1)); sea = max(0., L)*float(np.clip((dm-s.w[0]-5)/12, 0, 1))
            return max(1.2, base+(h*1.35-.22)*s.hills*t)*(1-sea)-3*sea
        if s.theme == 'beach':
            if not s.sea(p, dm): return max(1.5, base+(h*1.6-.62)*s.hills*t)
            u = np.clip((dm-24)/44, 0, 1); return (base-.7+.5*np.clip(1-abs(dm-20)/7, 0, 1)*(h*2-.6))*(1-u)-1.7*u       # a broad beach at the height of the road, then down into the water
        if s.theme == 'sound':
            sea = s.sea(p, dm); return base*(1-sea)-3*sea
        if s.theme == 'city': return base*(1-t)+(-.0)*t
        return base+(h*1.6-.62)*s.hills*t

    def sandy(s, i): i %= s.n; return i < s.n*s.shore-3 or i > s.n*.965+3
    def homes(s, i): i %= s.n; return i < s.n*.27 or i > s.n*.90

    def inlake(s, p):
        """Distance into the lake in units of fourteen metres, at most 1; less than 0 on land."""
        P = np.array(s.lake, float)-s.c0; q = np.array(p); Q = np.roll(P, -1, 0); e = Q-P
        u = np.clip(((q-P)*e).sum(1)/(e*e).sum(1), 0, 1); dist = np.hypot(*(P+e*u[:, None]-q).T).min()
        cr = ((P[:, 1] > q[1]) != (Q[:, 1] > q[1])) & (q[0] < P[:, 0]+(q[1]-P[:, 1])/np.where(e[:, 1] == 0, 1e-9, e[:, 1])*e[:, 0])
        return min(1., dist/14) if cr.sum() % 2 else -dist/14

    def sea(s, p, dm):
        """1 on the seaward side (west of the lap)."""
        j = ((s.C[:, 0]-p[0])**2+(s.C[:, 1]-p[1])**2).argmin()
        right = ((np.array(p)-s.C[j])*s.R[j]).sum() > 0
        if s.theme == 'beach': return 0. if right or s.n*s.shore < j < s.n*.965 else 1.
        if s.theme == 'sound': return float(np.clip((dm-s.w[0]-3.5)/8, 0, 1)) if not right and (j < s.n*s.shore or j > s.n*.97) else 0.
        if j > s.n*.345 and j < s.n*.90 : return 0.
        # travelling north with the sea on the left hand (+x) or right: pick the outside of the lap
        return float(np.clip((dm-s.w[0]-4)/16, 0, 1)) if right != s.inside_right else 0.

    # -------------------------------------------------------------- meshes
    def build(s, blob):
        n = s.n; T = s.T
        area = .5*np.sum(s.C[:, 0]*np.roll(s.C[:, 1], -1)-np.roll(s.C[:, 0], -1)*s.C[:, 1])
        j = 0; ctr_right = area > 0
        s.inside_right = ctr_right
        sun = np.array(s.sun)/np.linalg.norm(s.sun); sc, am = np.array(s.sunc), np.array(s.amb)
        s.sunv = sun
        lit = lambda c, nrm, k=1.: np.array(c)*(am+sc*max(0, float(np.dot(nrm, sun))))*k
        night = s.theme == 'city'; urban = s.urban
        # rings beyond the barrier, clipped where another part of the lap is closer
        rings0 = [2.5, 9, 24, 60, 130] if not urban else [3, 14, 60]
        s.ring = {}
        for sd, sg in enumerate((-1, 1)):
            for i in range(n):
                wd = s.wall_[sd][i]; r = 1/max(1e-6, -sg*s.k[i]) if -sg*s.k[i] > 0 else 1e9
                L = []; last = wd
                for q in rings0:
                    d = min(wd+q, r*.90 if r < 400 else 1e9); d = max(d, last+.05)
                    while d > last+.3 and s.near(s.at(i, sg*d))[0] < d*.92: d = max(last+.05, d-(1 if d < 40 else 4))
                    L.append(d); last = d
                s.ring[sd, i] = L
        sm = {}
        for sd in (0, 1):
            A = np.array([s.ring[sd, i] for i in range(n)])
            for c in range(A.shape[1]): 
                m = np.array([A[(i+np.arange(-2, 3)) % n, c].min() for i in range(n)]); A[:, c] = smooth(m, 1)
            sm[sd] = A
        s.ring = sm
        # The ground itself goes on past the line half-way to the other road, so that the two sheets overlap: they follow the same
        # heights, and stopping at the line left slits up to 15 m wide through which you saw the sky.
        s.land = {}
        for sd, sg in enumerate((-1, 1)):
            A = sm[sd].copy()
            for i in range(n):
                wd = s.wall_[sd][i]; kk = -sg*s.k[i]; cap = .93/kk if kk > 1/400 else 1e9
                for c, q in enumerate(rings0):
                    d = A[i, c]; top = min(wd+q, d+LAP, cap)
                    while d+1 <= top:
                        m = s.near(s.at(i, sg*(d+1)))[0]
                        if m < .55*(d+1) or m < 15 and m < .92*(d+1): break
                        d += 1
                    A[i, c] = max(d, A[i, c-1]+.01 if c else 0)
            for c in range(len(rings0)-1): A[:, c] = np.where((A[:, -1]-A[:, c] < 5) & (A[:, c]-s.wall_[sd] > 3), A[:, -1], A[:, c])      # no slivers at the edge
            s.land[sd] = A
        if s.theme == 'coast':
            pass
        hcache = {}
        def th(i, sd, c):
            i %= n; key = (i, sd, c)
            if key not in hcache:
                sg = (-1, 1)[sd]; d = s.land[sd][i, c]; h = s.H(s.at(i, sg*d)); gw = s.ground(i, sg*s.wall_[sd][i])
                t = min(1, (d-s.wall_[sd][i])/26)
                y = gw*(1-t)+h*t
                if s.flags[i] & F_TUNNEL: y = max(y, s.y[i]+8.6)
                hcache[key] = y
            return hcache[key]
        def ring_pt(i, sd, c):
            sg = (-1, 1)[sd]; p = s.at(i, sg*s.land[sd][i % n, c]); return np.array([p[0], th(i, sd, c), p[1]])
        def pt(i, d, dy=0.):
            p = s.at(i, d); return np.array([p[0], s.ground(i, d)+dy, p[1]])
        def nrm(a, b, c, up=True):
            m = np.cross(b-a, c-a); m = m/(np.linalg.norm(m)+1e-9)
            return -m if up and m[1] < 0 else m
        lamps = {}                                        # sample -> signed distance of the lamp
        if urban or s.theme == 'coast':
            for i in range(0, n, 8):
                if not s.flags[i] & F_TUNNEL and (night or i % 16 == 0):
                    sd = (i//8) % 2; lamps[i] = (sd, (-1, 1)[sd]*(s.wall_[sd][i]+.25))
        lp = [(np.array([*(s.at(i, d*.62))]), i) for i, (sd, d) in lamps.items()] if night else []
        LC = np.array([(1.0, .74, .42), (.70, .82, 1.0)])
        def light(p, i, k=1.):
            """Extra light from lamps at night and tunnel fittings."""
            i %= n
            if s.flags[i] & F_TUNNEL:
                t = .50+.62*(math.cos(i*math.pi/2)*.5+.5)
                return None, np.array((1.0, .80, .52))*t
            e = np.zeros(3)
            for q, li in lp:
                dd = (q[0]-p[0])**2+(q[1]-p[2])**2
                if dd < 900: e += LC[(li//96) % 2]*1.05/(1+dd/42)
            return True, e
        def shade(c, N, p, i, k=1.):
            a, e = light(p, i)
            c = np.array(c, float)
            return c*e*k if a is None else c*(am+sc*max(0, float(np.dot(N, sun)))+e)*k
        vn = lambda p: .86+.28*s.nz(p[0]+500, p[2]+900, 23, 3)
        chunks = []; s.tris = []                              # everything solid up close, for placing the cameras
        allp = {}
        for ci in range(n//CH):
            i0 = ci*CH; lods = []
            for lod in (0, 1, 2):                          # up close, from ~55 m, from ~170 m
                P = {}
                def part(m): return P.setdefault(m, Part(m))
                def quad(m, pts, uvs, cols, face=None, two=False, land=False):
                    cols = [tuple(c)+(255,) if len(c) == 3 else tuple(c) for c in cols]
                    ids = [part(m).v(p*U, uv, c) for p, uv, c in zip(pts, uvs, cols)]
                    if land:
                        # Stretched over a bend a patch may twist or cross itself seen from above: split it along the diagonal that
                        # leaves both halves the same way up, and turn each half to face the sky by itself.
                        up_ = lambda a, b, c: (pts[b]-pts[a])[2]*(pts[c]-pts[a])[0]-(pts[b]-pts[a])[0]*(pts[c]-pts[a])[2]
                        A, B = ((0, 1, 2), (0, 2, 3)), ((1, 2, 3), (1, 3, 0))
                        if up_(*A[0])*up_(*A[1]) < 0 and up_(*B[0])*up_(*B[1]) > 0: A = B
                        for q in A:
                            z = up_(*q)
                            if abs(z) > 1e-3: part(m).tri(*[ids[v] for v in (q if z > 0 else q[::-1])])
                        return
                    N = np.cross(pts[1]-pts[0], pts[2]-pts[0])
                    if np.linalg.norm(N) < 1e-6: N = np.cross(pts[2]-pts[0], pts[3]-pts[0])
                    if face is not None and np.dot(N, face) < 0: ids = ids[::-1]
                    part(m).quad(*ids)
                    if two: part(m).quad(*ids[::-1])
                kmax = np.abs(s.k[(i0+np.arange(CH)) % n]).max(); curvy = kmax > 1/110; tightc = kmax > 1/45
                st = ((1 if tightc else 2 if kmax > 1/300 else 3), 3 if curvy else 6, 6 if curvy else 12)[lod]
                seq = list(range(i0, i0+CH, st))
                up = np.array([0, 1, 0])
                fl = lambda i, f: bool(s.flags[i % n] & f)
                tunnel = lambda i: fl(i, F_TUNNEL)
                V = lambda i: (i-i0)*(512/CH)
                tight = np.abs(s.k[(i0+np.arange(CH)) % n]).max()
                # --- road, darker where tyres have been
                cols_ = [-1, -.5, 0, .5, 1] if lod == 0 else [-1, 0, 1]
                def road_c(i, q):
                    d = q*s.w[i % n]; p = pt(i, d)
                    g = math.exp(-((d-s.o[i % n])/1.9)**2)*(.10+min(.16, abs(s.lk[i % n])*9))
                    f = s.f[i % n]; sl = (s.y[(i+1) % n]-s.y[i-1 if i else n-1])/(2*s.ds)
                    N = np.array([-f[0]*sl, 1, -f[1]*sl]); N /= np.linalg.norm(N)
                    return shade(T['road'], N, p, i, (1-g)*(.94+.12*s.nz(p[0], p[2], 31, 2)))
                for i in seq:
                    k = i+st
                    for a, b in zip(cols_, cols_[1:]):
                        q = [(i, a), (i, b), (k, b), (k, a)]
                        quad(ROAD, [pt(t, d*s.w[t % n]) for t, d in q], [(abs(d)*63.5, V(t)) for t, d in q], [road_c(t, d) for t, d in q], up)
                    for sd, sg in enumerate((-1, 1)):
                        w0, w1 = s.w[i % n], s.w[k % n]; wa, wb = s.wall_[sd][i % n], s.wall_[sd][k % n]
                        cu = fl(i, (F_CURBL, F_CURBR)[sd]); cw = 1.05
                        gr = fl(i, (F_GRAVELL, F_GRAVELR)[sd])
                        nW = np.array([-sg*s.R[i % n][0], 0, -sg*s.R[i % n][1]])
                        if cu and lod < 2:
                            pp = [pt(i, sg*w0, .0), pt(i, sg*(w0+cw), .05), pt(k, sg*(w1+cw), .05), pt(k, sg*w1, .0)]
                            quad(CURB, pp, [(1, V(i)*.75), (31, V(i)*.75), (31, V(k)*.75), (1, V(k)*.75)], [shade((255,)*3, up, p, i) for p in pp], up)
                        # verge
                        e = [(0. if not (cu and lod < 2) else cw-.03), None]
                        inner = lambda t: s.w[t % n]+e[0]
                        mid = lambda t: s.w[t % n]+min(2.6, (s.wall_[sd][t % n]-s.w[t % n])*.5) if not (urban or s.theme == 'coast') else s.wall_[sd][t % n]
                        strips = [(inner, mid, 0)] if urban or s.theme == 'coast' else [(inner, mid, 0), (mid, lambda t: s.wall_[sd][t % n], 1)]
                        if lod and not (gr and lod == 1): strips = [(inner, lambda t: s.wall_[sd][t % n], 1)]
                        for fa, fb, z in strips:
                            m = GRASS; bc = T['g0']
                            if urban or tunnel(i): m, bc = WALL, (150, 150, 160) if s.theme != 'sound' else (176, 174, 170)
                            elif s.theme == 'coast': m, bc = WALL, (212, 196, 176)
                            elif gr and z: m, bc = DIRT, T['dirt']
                            q = [(i, fa(i)), (i, fb(i)), (k, fb(k)), (k, fa(k))]
                            pp = [pt(t, sg*d, -.012 if d <= s.w[t % n]+.01 else (.10 if m == WALL and d > s.w[t % n]+1.03 else 0)) for t, d in q]      # a pavement starts under the kerb's edge (.05), not above it: you could see through the step
                            cc = [shade(bc if m != GRASS else np.array(T['g0'])*(1-vn(p)+.36)+np.array(T['g1'])*(vn(p)-.36), up, p, t, vn(p)) for p, (t, d) in zip(pp, q)]
                            ts = 10. if m != WALL else 16.
                            quad(m, pp, [(d*ts, V(t)*(1.5 if m != WALL else 1.)) for t, d in q], cc, up)
                        # barrier
                        hw = 5.4 if tunnel(i) else (1.05 if not urban else 1.15)
                        bs = [pt(i, sg*wa, -.15), pt(k, sg*wb, -.15)]; tp = [b+[0, hw+.15, 0] for b in bs]
                        if tunnel(i):
                            hs = [0, 1.5, 5.4] if lod == 0 else [0, 5.4]
                            for h0, h1 in zip(hs, hs[1:]):
                                top_ = .15 if h1 < 2 else .65              # up past the ceiling, which hangs at 5.6
                                pp = [bs[0]+[0, h0, 0], bs[1]+[0, h0, 0], bs[1]+[0, h1+top_, 0], bs[0]+[0, h1+top_, 0]]
                                kk = [.75 if h0 == 0 else 1.0, .75 if h0 == 0 else 1.0, 1.05 if h1 < 2 else .62, 1.05 if h1 < 2 else .62]
                                quad(WALL, pp, [(V(i), 60-h0*11), (V(k), 60-h0*11), (V(k), 60-h1*11), (V(i), 60-h1*11)],
                                     [shade((206, 196, 180), nW, p, t, q) for p, t, q in zip(pp, (i, k, k, i), kk)], nW)
                        elif T['rail'] == 'rail':
                            pp = [bs[0], bs[1], tp[1], tp[0]]
                            quad(RAIL, pp, [(V(i)*1.5, 31.5), (V(k)*1.5, 31.5), (V(k)*1.5, 0), (V(i)*1.5, 0)], [shade((240,)*3, nW*.6+up*.4, p, i, 1.0) for p in pp], nW)
                        else:
                            pp = [bs[0], bs[1], tp[1], tp[0]]
                            c0 = (236, 224, 206) if s.theme == 'coast' else ((214, 60, 50) if (i//6) % 2 and tight > 1/110 else (206, 206, 214))
                            quad(WALL, pp, [(V(i), 62), (V(k), 62), (V(k), 2), (V(i), 2)], [shade(c0, nW*.7+up*.3, p, t, q) for p, t, q in zip(pp, (i, k, k, i), (.72, .72, 1., 1.))], nW)
                            o = np.array([sg*s.R[i % n][0], 0, sg*s.R[i % n][1]])*.35
                            pp = [tp[0], tp[1], tp[1]+o, tp[0]+o]
                            quad(WALL, pp, [(V(i), 2), (V(k), 2), (V(k), 6), (V(i), 6)], [shade(c0, up, p, i, 1.05) for p in pp], up)
                # --- terrain
                st2 = (3 if tightc else 6, 6 if curvy else 12, 6 if curvy else 12)[lod]
                rc = (list(range(len(rings0)))[1 if not urban else 0:], [3, 4] if not urban else [2], [3, 4] if not urban else [2])[lod]
                for sd, sg in enumerate((-1, 1)):
                    # A ring may only go where that hardly moves the ground at either end of the section: the neighbour may be
                    # drawn with all of them, and through the step between the two you could see the sky.
                    rc_ = list(rc); tol = (0, .35, 1.)[lod]
                    while lod:
                        worst = (tol, None)
                        for t in (i0, i0+CH):
                            D = [s.wall_[sd][t % n]]+[s.land[sd][t % n, c] for c in range(len(rings0))]; Y = [pt(t, sg*D[0])[1]]+[th(t, sd, c) for c in range(len(rings0))]
                            kept = [0]+[c+1 for c in rc_]; f = np.interp(D, [D[c] for c in kept], [Y[c] for c in kept])
                            for c in range(len(rings0)):
                                if c not in rc_ and abs(f[c+1]-Y[c+1]) > worst[0]: worst = (abs(f[c+1]-Y[c+1]), c)
                        if worst[1] is None: break
                        rc_ = sorted(rc_+[worst[1]])
                    for i in range(i0, i0+CH, st2):
                        k = i+st2; prevc = None
                        for c in rc_:
                            def inner_pt(t):
                                if prevc is None:
                                    b = pt(t, sg*s.wall_[sd][t % n], -.12)
                                    if tunnel(t) or tunnel(t-1): b[1] = max(b[1], s.y[t % n]+(8.2 if tunnel(i) else 0))
                                    return b
                                return ring_pt(t, sd, prevc)
                            pp = [inner_pt(i), ring_pt(i, sd, c), ring_pt(k, sd, c), inner_pt(k)]
                            prevc = c
                            wdt = max(np.linalg.norm(pp[1]-pp[0]), np.linalg.norm(pp[2]-pp[3]))
                            if wdt < .35: continue
                            N = nrm(pp[0], pp[1], pp[2])
                            steep = s.theme != 'beach' and N[1] < (.74 if s.theme != 'lake' or min(p[1] for p in pp) < 2 else .58)
                            if s.theme in ('coast', 'lake', 'sound', 'beach') and max(p[1] for p in pp) < -1.2: continue
                            m = ROCK if steep else GRASS
                            if urban: m = WALL
                            sand = s.theme == 'beach' and sd == 0 and s.sandy(i) and s.sandy(i+st2)
                            if sand: m = DIRT; steep = False
                            def tc(p, t):
                                v = vn(p); a = np.clip((np.linalg.norm(p[[0, 2]]-s.C[t % n])-20)/90, 0, 1)
                                base = np.array(T['g0'])*(1-a)+np.array(T['far'])*a
                                if steep: base = np.array(T['rock'])
                                if s.theme in ('coast', 'lake') and p[1] < 1.4: base = np.array((226, 198, 150))
                                if sand: base = np.array((238, 216, 172)) if p[1] > .45 else np.array((196, 172, 130))      # wet at the edge
                                return shade(base, N*.6+up*.4 if not steep else N, p, -1 if tunnel(t) else t, v) if not tunnel(t) else base*(am+sc*max(0, float(np.dot(N, sun))))*v
                            sc_ = 6. if m == GRASS else 5.
                            quad(m, pp, [((p[0]) % 256*sc_*.5 if 0 else (q*sc_), r) for p, q, r in zip(pp,
                                 (0, wdt, wdt, 0), (V(i), V(i), V(k), V(k)))], [tc(p, t) for p, t in zip(pp, (i, i, k, k))], up, land=True)
                    for i in range(i0, i0+CH, st2) if not urban else ():      # a skirt under an edge cut short by the other road: on a slope the two sheets do not quite meet
                        k = i+st2; c = len(rings0)-1; R2 = [s.land[sd][t % n, c]-s.wall_[sd][t % n] for t in (i, k)]
                        if min(R2) > rings0[-1]-1 or max(R2) < 5 or tunnel(i) or tunnel(k): continue
                        a, b = ring_pt(i, sd, c), ring_pt(k, sd, c)
                        if max(a[1], b[1]) < 0 or np.linalg.norm(a-b) < .5: continue
                        ys = [a[1], b[1]]+[float(s.H(s.at(t, sg*max(s.wall_[sd][t % n], s.land[sd][t % n, c]-q)))) for t in (i, k) for q in (9, 18, 27)]
                        if max(ys)-min(ys) < 2.5: continue                     # on the level they do
                        o = np.array([s.R[i % n][0], 0, s.R[i % n][1]])*sg; N = np.cross(b-a, up); N = N/(np.linalg.norm(N)+1e-9); N = N if N @ o > 0 else -N
                        sk = np.array([0, SKIRT, 0]); cc = [shade(np.array(T['far']), up, q, t, vn(q)) for q, t in ((a, i), (b, k))]
                        quad(GRASS, [a, b, b-sk, a-sk], [(0, V(i)), (0, V(k)), (40, V(k)), (40, V(i))], [cc[0], cc[1], cc[1], cc[0]], N)
                    if s.theme == 'beach' and sd == 0:                # surf, where the sand meets the water
                        for i in range(i0, i0+CH, st2):
                            k = i+st2
                            if not (s.sandy(i) and s.sandy(k)): continue
                            def edge_(t, y):
                                a, b = ring_pt(t, 0, 2), ring_pt(t, 0, 3); f = np.clip((a[1]-y)/max(.01, a[1]-b[1]), 0, 1); q = a+(b-a)*f; q[1] = .07; return q
                            quad(SOLID, [edge_(i, -.06-.05*(i % 4)), edge_(i, .08), edge_(k, .08), edge_(k, -.06-.05*(k % 4))], [(0, 0)]*4, [(240, 250, 250)]*4, up)
                    if s.wild:                                     # treeline ribbon
                        c = 3
                        for i in range(i0, i0+CH, st2):
                            k = i+st2; r0 = s.ring[sd][i % n, c]; r1 = s.ring[sd][k % n, c]
                            if r0-s.wall_[sd][i % n] < 16 or r1-s.wall_[sd][k % n] < 16: continue
                            if s.theme == 'beach' and sd == 0 and (s.sandy(i) or s.sandy(k)): continue
                            if s.theme == 'lake' and max(s.inlake(s.at(t, sg*s.ring[sd][t % n, 3])) for t in (i, k)) > -6: continue
                            edge = lambda t: np.clip((s.ring[sd][t % n, 3]-s.wall_[sd][t % n]-16)/34, .04, 1)      # sinks into the ground where the forest narrows to a point inside a bend
                            hh = lambda t: (13+7*s.nz(t % n*3.1, sd*90, 11))*edge(t)
                            a, b = ring_pt(i, sd, c), ring_pt(k, sd, c)
                            a[1] -= 2; b[1] -= 2
                            pp = [a, b, b+[0, hh(k)+1, 0], a+[0, hh(i)+1, 0]]
                            nW = np.array([-sg*s.R[i % n][0], 0, -sg*s.R[i % n][1]])
                            cc = shade((255,)*3, nW*.4+up*.72, a, i, .92)
                            quad(LINE, pp, [(V(i)*.95, 63), (V(k)*.95, 63), (V(k)*.95, .5), (V(i)*.95, .5)], [cc*.72, cc*.72, cc, cc], nW)
                # --- tunnel roof and portals
                for i in seq:
                    if tunnel(i):
                        k = i+st; a0, a1 = -s.wall_[0][i % n], s.wall_[1][i % n]; b0, b1 = -s.wall_[0][k % n], s.wall_[1][k % n]
                        for u0, u1 in ((0, .5), (.5, 1)):
                            q = [(i, a0+(a1-a0)*u0), (i, a0+(a1-a0)*u1), (k, b0+(b1-b0)*u1), (k, b0+(b1-b0)*u0)]
                            pp = [np.array([*s.at(t, d)[:1], s.y[t % n]+5.6, s.at(t, d)[1]]) for t, d in q]
                            quad(WALL, pp, [(d*8, V(t)) for t, d in q], [shade((160, 150, 138), up, p, t, .7) for p, (t, d) in zip(pp, q)], -up)
                        if lod == 0 and i % 4 < st:
                            f = s.f[i % n]
                            for d in (-2.2, 2.2):
                                a = s.at(i, d-.5); b = s.at(i, d+.5); y = s.y[i % n]+5.5
                                pp = [np.array([a[0], y, a[1]]), np.array([b[0], y, b[1]]), np.array([b[0]+f[0]*1.6, y, b[1]+f[1]*1.6]), np.array([a[0]+f[0]*1.6, y, a[1]+f[1]*1.6])]
                                quad(SOLID, pp, [(0, 0)]*4, [(255, 232, 176)]*4, -up)
                        pp = [np.array([*s.at(t, d)[:1], s.y[t % n]+8.3, s.at(t, d)[1]]) for t, d in ((i, a0), (i, a1), (k, b1), (k, b0))]
                        quad(GRASS if not urban else WALL, pp, [(0, V(i)), (80, V(i)), (80, V(k)), (0, V(k))], [lit(T['g0'], up)]*4, up)
                    for edge, sgn in ((tunnel(i) and not tunnel(i-1), -1), (not tunnel(i+st) and tunnel(i) and not tunnel(i+st), 1)):
                        if edge:
                            t = i if sgn < 0 else i+st; f = s.f[t % n]*sgn; F = np.array([f[0], 0, f[1]])
                            g = lambda d, y: np.array([s.at(t, d)[0]+f[0]*.1, s.y[t % n]+y, s.at(t, d)[1]+f[1]*.1])
                            wl, wr = -s.wall_[0][t % n], s.wall_[1][t % n]
                            cc = [shade((222, 208, 188) if not night else (120, 120, 140), F*.7+up*.3, g(0, 0), i-1 if sgn < 0 else i+st+1, 1.0)]*4
                            for x0, x1, y0, y1 in ((wl-5, wl, -1, 9.4), (wr, wr+5, -1, 9.4), (wl, wr, 5.4, 9.4)):
                                quad(WALL, [g(x0, y0), g(x1, y0), g(x1, y1), g(x0, y1)], [(0, 60), (abs(x1-x0)*12, 60), (abs(x1-x0)*12, 60-(y1-y0)*12), (0, 60-(y1-y0)*12)], cc, F)
                s.scenery(ci, i0, lod, quad, pt, shade, lamps, ring_pt, th)
                lods.append(P)
            for m, q in lods[0].items():
                if m not in (LINE, GLOW, START): s.tris.append(np.array([v[:3] for v in q.verts], float)[np.array(q.tris)]/U)
            pts = np.array([v[:3] for P in lods for q in P.values() for v in q.verts])/U
            lo, hi = pts.min(0), pts.max(0); c = (lo+hi)/2; r = np.linalg.norm(pts-c, axis=1).max()
            ent = []
            for P in lods:
                tab = [blob.part(P[m]) for m in sorted(P)]
                t = b''.join(struct.pack('>HHI', *x) for x in tab); ent.append((len(tab), blob.add(t, 8)))
            chunks.append((*c, r, *(e[0] for e in ent), *(e[1] for e in ent), s.y[i0]))
        for name, fn in s.landmarks(): chunks.append(s.solid(blob, fn, lambda c, N, p: shade(c, N, p, s.n//2 if s.flags[0] & F_TUNNEL else 0)))
        return chunks

    # -------------------------------------------------------------- landmarks
    def solid(s, blob, fn, shade):
        """One freestanding object as a chunk of its own, drawn like the others."""
        lods = []; up = np.array([0, 1, 0])
        for lod in (0, 1, 2):
            P = {}
            def quad(m, pts, col, uvs=None, face=None, two=False, k=(1, 1, 1, 1), lit=True):
                pts = [np.array(p, float) for p in pts]; N = np.cross(pts[1]-pts[0], pts[2]-pts[0])
                if np.linalg.norm(N) < 1e-6: N = np.cross(pts[2]-pts[0], pts[3]-pts[0])
                N /= np.linalg.norm(N); flip = face is not None and np.dot(N, face) < 0; N = -N if flip else N
                pm = P.setdefault(m, Part(m)); c = shade(col, N*.85+up*.25, pts[0]) if lit else np.array(col)*1.
                ids = [pm.v(p*U, uv, (*(c*q), 255)) for p, uv, q in zip(pts, uvs or [(0, 0)]*4, k)]
                if flip: ids = ids[::-1]
                pm.quad(*ids)
                if two: pm.quad(*ids[::-1])
            fn(quad, lod); lods.append(P)
        for m, q in lods[0].items(): s.tris.append(np.array([v[:3] for v in q.verts], float)[np.array(q.tris)]/U)
        pts = np.array([v[:3] for P in lods for q in P.values() for v in q.verts])/U
        lo, hi = pts.min(0), pts.max(0); c = (lo+hi)/2; r = np.linalg.norm(pts-c, axis=1).max(); ent = []
        for P in lods:
            tab = [blob.part(P[m]) for m in sorted(P)]; ent.append((len(tab), blob.add(b''.join(struct.pack('>HHI', *x) for x in tab), 8)))
        return (*c, r, *(e[0] for e in ent), *(e[1] for e in ent), lo[1])

    def landmarks(s):
        up = np.array([0., 1, 0]); O = lambda x, z, y=0.: np.array([x-s.c0[0], y, z-s.c0[1]])
        def box(quad, c, R, w, dp, h, col, m=SOLID, ts=(0, 0), roof=None, y=0.):
            """c: centre of the foot; R: unit vector along the width."""
            F = np.array([-R[2], 0, R[0]]); q = [c+up*y+R*a*w/2+F*b*dp/2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for i, (nn, L) in enumerate(((-F, w), (R, dp), (F, w), (-R, dp))):
                a, b = q[i], q[(i+1) % 4]; u = max(64, round(L*ts[0]/64)*64) if ts[0] else 0; v = h*ts[1]
                quad(m, [a, b, b+up*h, a+up*h], col, [(0, v), (u, v), (u, 0), (0, 0)], nn, k=(.84, .84, 1, 1))
            if roof is not None: quad(SOLID, [p+up*h for p in q], roof, None, up)
        def gable(quad, c, R, w, dp, y, h, col, hip=0.):
            F = np.array([-R[2], 0, R[0]]); q = [c+up*y+R*a*w/2+F*b*dp/2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; e = [c+up*(y+h)-R*(w/2-hip), c+up*(y+h)+R*(w/2-hip)]
            quad(SOLID, [q[0], q[1], e[1], e[0]], col, None, -F+up); quad(SOLID, [q[2], q[3], e[0], e[1]], col, None, F+up)
            quad(SOLID, [q[1], q[2], e[1], e[1]+up*.02], col, None, R+up*.1); quad(SOLID, [q[3], q[0], e[0], e[0]+up*.02], col, None, -R+up*.1)
        X, Z = np.array([1., 0, 0]), np.array([0., 0, 1])
        L = []
        if s.theme == 'lake':
            green, cream = (92, 128, 122), (255, 250, 236)
            def chateau(quad, lod):
                c = O(97, 24, 2.); R = X; t = (3.1, 3.2)
                for dx, w, dp, h, rf in ((0, 44, 17, 31, 10), (-41, 42, 15, 23, 7), (40, 40, 15, 20, 7)):
                    box(quad, c+R*dx, R, w, dp, h, cream, BLDG0, t); gable(quad, c+R*dx, R, w+1, dp+1.6, h, rf, green, 3)
                if lod < 2:
                    for dx, h in ((-20, 30), (20, 30), (-61, 23), (59, 20)):
                        box(quad, c+R*dx+Z*6, R, 8, 10, h+1, cream, BLDG0, t); gable(quad, c+R*dx+Z*6, R, 9, 11, h+1, 9, green, 4.2)
                    box(quad, c+Z*15, R, 60, 14, 4.5, (236, 230, 214), BLDG0, t, (200, 204, 200))
            def boats(quad, lod):
                c = O(34, 128); R = np.array([.10, 0, .995])
                box(quad, c, R, 13, 8, 3.6, (255, 240, 220), BLDG1, (5, 8), None, 1.1); gable(quad, c, R, 15, 10, 4.7, 3.2, (188, 48, 38))
                box(quad, c+X*4, R, 26, 7, 1.0, (150, 120, 86), SOLID, (0, 0), (176, 146, 108), .1)
                for i in range(6 if lod < 2 else 3):
                    a = 2.1*i+.4; p = O(58+13*(i % 3)+5*math.sin(a*3), 92+19*i, .05); f = np.array([math.sin(a), 0, math.cos(a)]); g = np.array([f[2], 0, -f[0]])
                    for q in (-1, 1): quad(SOLID, [p-f*2.6+up*.55, p+f*2.6+up*.55, p+f*1.9+g*.75*q, p-f*1.9+g*.75*q], (222, 40, 30), None, g*q+up, two=True)
            L = [('chateau', chateau), ('boats', boats)]
        if s.theme == 'beach':
            def sign(quad, lod):
                """The town's sign, over the beach road instead of the way down to the sand."""
                i = 60; c = np.array([s.x[i], s.y[i]-.3, s.zz[i]]); F = np.array([s.f[i][0], 0, s.f[i][1]]); R = np.array([-F[2], 0, F[0]]); hw = max(s.wall_[0][i], s.wall_[1][i])+.7; white = (246, 246, 244); n = 6 if lod < 2 else 4
                def post(p, r0, h, col=white, k=n):
                    a = [np.array([math.sin(2*math.pi*j/k), 0, math.cos(2*math.pi*j/k)]) for j in range(k)]
                    for j in range(k): u, v = a[j], a[(j+1) % k]; quad(SOLID, [p+u*r0, p+v*r0, p+v*r0+up*h, p+u*r0+up*h], col, None, u+v)
                post(c-R*(hw+.45)-up, .5, 14.4); post(c+R*(hw+.45)-up, .5, 13.8)
                g = lambda x, y: c+R*hw*x+up*(5.7+6.9*y)
                for m, x0, x1 in ((ROCK, -1, 0), (AD5, 0, 1)): quad(m, [g(x0, 0), g(x1, 0), g(x1, 1), g(x0, 1)], (255,)*3, [(0, 63.5), (64, 63.5), (64, .5), (0, .5)], -F, two=True, lit=False)
                for q in (-1, 1):                                            # the stays
                    a, b = c+R*q*(hw+.6)+up*4.6, c+R*q*(hw+4.2)-F*1.5; quad(SOLID, [a-up*.12, b-up*.12, b+up*.12, a+up*.12], (40, 40, 44), None, -F, two=True)
                f = c-R*(hw+3.2)-up; post(f, .13, 16.4, k=4 if lod < 2 else 3); w = R*-1
                for x0, x1, col in ((0, .25, (216, 24, 36)), (.25, .75, (250, 250, 250)), (.75, 1, (216, 24, 36))):
                    quad(SOLID, [f+w*3.4*x0+up*(13.6+.5*x0), f+w*3.4*x1+up*(13.6+.5*x1), f+w*3.4*x1+up*(15.5+.5*x1), f+w*3.4*x0+up*(15.5+.5*x0)], col, None, -F, two=True)
                if lod < 2:
                    m = f+w*1.7+up*14.8-F*.05; quad(SOLID, [m-up*.55, m+w*.55, m+up*.6, m-w*.55], (216, 24, 36), None, -F)
                    for x, z, l in [(q*(hw+2.0+1.1*j), -3.2*j, 2.9) for q in (-1, 1) for j in range(4)]: box(quad, c+R*x+F*z-up*.6, F, l, 1.4, 1.75, (206, 198, 180), roof=(224, 218, 202))
            def boats(quad, lod):
                for x, z, h, a, cl in ((190, 250, 11, .5, (250, 250, 250)), (260, 420, 12, 1.1, (236, 70, 60)), (330, 120, 12, .2, (250, 250, 250)), (230, 620, 10, .9, (70, 130, 210)), (300, -60, 11, .6, (250, 210, 70))):
                    p = O(x, z); d = np.array([math.sin(a), 0, math.cos(a)]); g = np.array([d[2], 0, -d[0]])
                    for q in (-1, 1): quad(SOLID, [p-d*3+up*.9, p+d*3.4+up*.9, p+d*2.4+g*.9*q, p-d*2.6+g*.9*q], (244, 244, 240), None, g*q+up*.3, two=True)
                    quad(SOLID, [p-d*2.8+up*1.5, p+d*.2+up*1.5, p+d*.2+up*h, p+d*.2+up*(h-.02)], cl, None, None, two=True); quad(SOLID, [p+d*.5+up*1.5, p+d*3+up*1.5, p+d*.5+up*h*.8, p+d*.5+up*(h*.8-.02)], (250, 250, 250), None, None, two=True)
            def guard(quad, lod):
                for z in (110, 300, 500):
                    i = int(s.near(O(8, z)[[0, 2]])[1]); p = s.at(i, -(s.wall_[0][i]+19)); c = np.array([p[0], 1.4, p[1]]); box(quad, c, X, 2.4, 2.4, 1.9, (236, 236, 230), roof=(200, 190, 170)); box(quad, c, X, 2, 2, 2, (216, 50, 40), y=1.9); gable(quad, c, X, 3, 3, 3.9, 1.1, (250, 250, 246), 1.4)
            L = [('sign', sign), ('sails', boats), ('guard', guard)]
        if s.theme == 'sound':
            white = (240, 240, 236)
            def needle(quad, lod):
                i = s.near(O(-240, 655)[[0, 2]])[1]; c = O(-240, 655, s.y[i]-3); H = 74.; K = .74; n = (12, 10, 7)[lod]
                ring = lambda r, y, k=n, o=0.: [c+np.array([math.sin(2*math.pi*(j+o)/k)*r*K, y*H, math.cos(2*math.pi*(j+o)/k)*r*K]) for j in range(k)]
                def band(r0, y0, r1, y1, col, face=None):
                    a, b = ring(r0, y0), ring(r1, y1)
                    for j in range(n):
                        k = (j+1) % n; m = (a[j]+a[k]-2*c)*[1, 0, 1]; m = m/np.linalg.norm(m); quad(SOLID, [a[j], a[k], b[k], b[j]], col, None, m if face is None else m*.3+up*face)
                prof = ((8.6, 0), (4.9, .30), (2.7, .60), (4.2, .835)) if lod < 2 else ((8.6, 0), (3.1, .52), (4.2, .835))
                for j in range(3):
                    an = 2*math.pi*j/3; d = np.array([math.sin(an), 0, math.cos(an)]); e = np.array([d[2], 0, -d[0]])
                    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
                        for o, w in ((1.5, 1.0),):
                            a, b = c+d*r0*K+up*y0*H, c+d*r1*K+up*y1*H; w0, w1 = 1.8-y0*.6, 1.8-y1*.6
                            quad(SOLID, [a-e*w0, a+e*w0, b+e*w1, b-e*w1], white, None, d, two=True)
                            quad(SOLID, [a-d*w0*.8, a+d*.2, b+d*.2, b-d*w1*.8], (206, 208, 210), None, e, two=True)
                box(quad, c, X, 1.9, 1.9, .84*H, (196, 198, 202)); box(quad, c, X, 20, 20, 7, (210, 214, 216), BLDG0, (4, 5), (190, 192, 194))
                band(4.5, .825, 12.2, .862, (206, 206, 204), -1); band(12.2, .862, 13.4, .872, white); band(11.2, .872, 11.2, .893, (70, 92, 108)); band(13.6, .893, 12.6, .900, (236, 150, 60)); band(12.6, .900, 4.2, .922, (226, 224, 218), 1)
                if lod < 2: band(4.2, .922, 3.6, .94, white)
                for e in (X, Z): quad(SOLID, [c+e*-.8+up*.92*H, c+e*.8+up*.92*H, c+e*.12+up*1.06*H, c-e*.12+up*1.06*H], white, None, None, two=True)
            def wheel(quad, lod):
                c = O(42, 168, 29.); R = 24.; an = .55; u = np.array([math.cos(an), 0, math.sin(an)]); ax = np.array([-u[2], 0, u[0]]); n = (20, 16, 10)[lod]
                P = lambda j, r, k=n: c+u*math.sin(2*math.pi*j/k)*r+up*math.cos(2*math.pi*j/k)*r
                for j in range(n): quad(SOLID, [P(j, R-.55), P(j+1, R-.55), P(j+1, R+.55), P(j, R+.55)], white, None, None, two=True)
                for j in range(4 if lod == 2 else 8):
                    a = math.pi*j/(4 if lod == 2 else 8); d = u*math.sin(a)+up*math.cos(a); e = (u*math.cos(a)-up*math.sin(a))*.2; quad(SOLID, [c-d*R-e, c-d*R+e, c+d*R+e, c+d*R-e], (226, 230, 236), None, None, two=True)
                if lod < 2:
                    for j in range(n): p = P(j+.5, R+1.6); quad(SOLID, [p-u*1.1-up*1.3, p+u*1.1-up*1.3, p+u*1.1+up*1.1, p-u*1.1+up*1.1], (70, 130, 190) if j % 2 else (236, 240, 244), None, None, two=True)
                for q in (-1, 1):
                    for z in (-1, 1): f = c+ax*3.2*q; g = c+ax*5*q+u*11*z-up*26.5; quad(SOLID, [g-u*.7, g+u*.7, f+u*.5, f-u*.5], (214, 218, 224), None, None, two=True)
                box(quad, O(38, 168), X, 44, 24, 2.6, (150, 138, 120), roof=(176, 166, 150)); box(quad, O(30, 184, 2.6), X, 40, 13, 7.5, (230, 226, 214), BLDG1, (4, 5), (150, 70, 56))
            def ferry(quad, lod):
                c = O(330, 300); R = np.array([.35, 0, .937]); W_ = (244, 246, 244)
                box(quad, c, R, 84, 17, 4, (40, 96, 76), roof=W_); box(quad, c, R, 78, 16, 5, W_, y=4, roof=W_); box(quad, c, R, 60, 14, 3.4, (210, 218, 220), y=9, roof=W_)
                for q in (-1, 1): box(quad, c+R*26*q, R, 7, 12, 3.2, W_, y=12.4, roof=(40, 96, 76))
                box(quad, c, R, 6, 5, 7, (40, 96, 76), y=12.4, roof=(30, 40, 40))
            def towers(quad, lod):
                for x, z, w, dp, h, m, col in ((-318, 150, 30, 30, 128, BLDG0, (92, 104, 120)), (-312, 70, 26, 34, 96, BLDG0, (255,)*3), (-305, 205, 24, 24, 84, BLDG1, (255, 236, 214)), (-120, 130, 34, 26, 104, BLDG0, (190, 226, 240)), (-112, 60, 30, 30, 78, BLDG0, (250, 244, 226)), (-118, 210, 26, 26, 66, BLDG1, (255, 226, 200))):
                    i = s.near(O(x, z)[[0, 2]])[1]; c = O(x, z, s.y[i]-6); box(quad, c, X, w, dp, h, col, m, (3.2, 3.2), (110, 114, 120))
                    if h > 120 and lod < 2: box(quad, c, X, w*.6, dp*.6, 9, col, SOLID, y=h, roof=(70, 76, 84))
            def smith(quad, lod):
                c = O(-130, -30, s.y[s.near(O(-130, -30)[[0, 2]])[1]]-6); box(quad, c, X, 30, 30, 52, (255, 250, 238), BLDG1, (3.2, 3.2), (200, 196, 186)); box(quad, c, X, 15, 15, 34, (255, 250, 238), BLDG1, (4, 3.2), y=52); gable(quad, c, X, 16, 16, 86, 20, (226, 224, 214), 7.9)
            L = [('needle', needle), ('wheel', wheel), ('ferry', ferry), ('towers', towers), ('smith', smith)]
        return L

    # -------------------------------------------------------------- props
    def scenery(s, ci, i0, lod, quad, pt, shade, lamps, ring_pt, th):
        n = s.n; r = np.random.default_rng(ci*7+1); up = np.array([0., 1, 0]); W = 255
        night = s.theme == 'city'
        fw = lambda i: np.array([s.f[i % n][0], 0, s.f[i % n][1]]); rt = lambda i: np.array([s.R[i % n][0], 0, s.R[i % n][1]])
        tun = lambda i: s.flags[i % n] & F_TUNNEL
        def board(m, i, d0, d1, y0, y1, uv=(0, 0, 64, 32), k=1., off=0., glow=False):
            """Rectangle across the track direction, facing the oncoming driver."""
            F = fw(i); a = pt(i, 0); a[1] = s.ground(i, 0)
            g = lambda d, y: np.array([s.at(i, d)[0], a[1]+y, s.at(i, d)[1]])+F*off
            pp = [g(d0, y0), g(d1, y0), g(d1, y1), g(d0, y1)]
            c = np.array((235,)*3) if glow else shade((W,)*3, -F*.75+up*.45, pp[0], i, k)
            quad(m, pp, [(uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1]), (uv[0], uv[1])], [c]*4, -F)
        def box(m, c, R, F, w, dp, y0, y1, ts=(8, 8), col=(W,)*3, roof=(120, 112, 108), i=0, glow=False, faces='lrfb', top=True):
            """Box centred on c (x,z in metres); w along R, dp along F."""
            C = np.array([c[0], 0, c[1]])
            cor = [C-R*w/2-F*dp/2, C+R*w/2-F*dp/2, C+R*w/2+F*dp/2, C-R*w/2+F*dp/2]
            for q, (a, b, nn, L, t) in enumerate(((0, 1, -F, w, 'f'), (1, 2, R, dp, 'r'), (2, 3, F, w, 'b'), (3, 0, -R, dp, 'l'))):
                if t not in faces: continue
                A, B = cor[a], cor[b]
                pp = [A+up*y0, B+up*y0, B+up*y1, A+up*y1]
                cc = np.array(col)*1.0 if glow else shade(col, nn*.85+up*.25, pp[0], i)
                u = max(8, round(L*ts[0]/64)*64) if ts[0] else 64; v = (y1-y0)*ts[1] if ts[1] else 64
                quad(m, pp, [(0, v), (u, v), (u, 0), (0, 0)], [cc*.82, cc*.82, cc, cc], nn)
            if top and lod == 0: quad(SOLID, [p+up*y1 for p in cor], [(0, 0)]*4, [shade(roof, up, cor[0], i, .8)]*4, up)
        # start line, gantry, pits, grandstands
        if ci == 0:
            i = 0; w = s.w[0]
            pp = [pt(0, -w, .02), pt(0, w, .02), pt(0, w, .02)+fw(0)*1.4, pt(0, -w, .02)+fw(0)*1.4]
            quad(START, pp, [(0, 0), (128, 0), (128, 16), (0, 16)], [shade((W,)*3, up, p, 0) for p in pp], up)
            L, R_ = -s.wall_[0][0]-.6, s.wall_[1][0]+.6
            for d in (L, R_): box(SOLID, s.at(0, d), rt(0), fw(0), .6, .6, s.y[0]-1, s.y[0]+7.4, col=(190, 194, 204), i=0, top=False)
            q = (R_-L)/4
            for j, m in enumerate((AD4, CHECKER, CHECKER, AD0)): board(m, 0, L+q*j, L+q*(j+1), 5.4, 7.4, (0, 0, 64, 32) if m != CHECKER else (0, 0, 64, 16), glow=night, off=-.35)
            box(SOLID, (s.at(0, L)+s.at(0, R_))/2, rt(0), fw(0), R_-L, .5, s.y[0]+5.3, s.y[0]+7.5, col=(60, 62, 70), i=0, faces='rbl')
        start = min(ci, n//CH-ci)
        straight = np.abs(s.k[(i0+np.arange(CH)) % n]).max() < 1/300
        for sd, sg in enumerate((-1, 1)):
            wd = lambda i: s.wall_[sd][i % n]
            room = min(s.ring[sd][(i0+t) % n, 2]-wd(i0+t) for t in range(0, CH+1, 3))
            y0 = s.ground(i0+6, sg*wd(i0+6))
            busy = False
            if start <= 2 and straight and not tun(i0) and room > 12:
                if sd == 1:                 # grandstand
                    busy = True
                    for a in ((i0, i0+CH),) if lod else ((i0, i0+6), (i0+6, i0+CH)):
                        i, k = a; o0, o1 = wd(i)+3.0, wd(k)+3.0; dp, hh = 11, 7.2
                        g = lambda t, d, y: np.array([s.at(t, sg*d)[0], s.ground(t, sg*wd(t))+y, s.at(t, sg*d)[1]])
                        nn = (-sg*rt(i)*.5+up*.8)
                        pp = [g(i, o0, 1.4), g(k, o1, 1.4), g(k, o1+dp, 1.4+hh), g(i, o0+dp, 1.4+hh)]
                        u = (k-i)*s.ds*4.5
                        cc = shade((W,)*3, nn, pp[0], i)
                        quad(CROWD, pp, [(0, 63), (u, 63), (u, 0), (0, 0)], [cc, cc, cc*.72, cc*.72], nn)
                        pp = [g(i, o0, -1), g(k, o1, -1), g(k, o1, 1.4), g(i, o0, 1.4)]
                        u = 64*round((k-i)*s.ds/8)
                        quad((AD2, AD1, AD5 if s.theme != 'beach' else AD3)[ci % 3], pp, [(0 if sg < 0 else u, 32), (u if sg < 0 else 0, 32), (u if sg < 0 else 0, 0), (0 if sg < 0 else u, 0)], [shade((W,)*3, -sg*rt(i), pp[0], i)]*4, -sg*rt(i))
                        rf = [g(i, o0+2, hh+5.2), g(k, o1+2, hh+5.2), g(k, o1+dp+1, hh+4.2), g(i, o0+dp+1, hh+4.2)]
                        quad(SOLID, rf, [(0, 0)]*4, [shade((226, 230, 236), up, rf[0], i)]*4, up)
                        if lod < 2: quad(SOLID, [p-up*.25 for p in rf], [(0, 0)]*4, [shade((120, 124, 134), up, rf[0], i, .6)]*4, -up)
                        ed = [rf[0]-up*.7, rf[1]-up*.7, rf[1], rf[0]]
                        quad(SOLID, ed, [(0, 0)]*4, [shade((206, 40, 40), -sg*rt(i)+up*.4, rf[0], i)]*4, -sg*rt(i))
                        bk = [g(i, o0+dp, -1), g(k, o1+dp, -1), g(k, o1+dp, hh+4.2), g(i, o0+dp, hh+4.2)]
                        quad(SOLID, bk, [(0, 0)]*4, [shade((150, 154, 166), up, bk[0], i, .7)]*4, -sg*rt(i))
                        for t in (i, k) if lod < 2 else ():
                            e_ = [g(t, o0, 0), g(t, o0+dp, 0), g(t, o0+dp, hh+1.4), g(t, o0, 1.4)]
                            quad(SOLID, e_, [(0, 0)]*4, [shade((168, 172, 182), up, e_[0], i, .75)]*4, fw(t), two=True)
                elif sd == 0 and ci in ((0, 1, n//CH-1) if s.theme not in ('lake', 'beach') else (n//CH-1,)):                      # pit building
                    busy = True
                    for i in (i0+1, i0+5, i0+9):
                        c = s.at(i, sg*(wd(i)+9)); g0 = s.ground(i, sg*wd(i))
                        box(GARAGE, c, rt(i), fw(i), 9, 4*s.ds*1.02, g0-1, g0+4.4, (0, 0), i=i, faces='lr' if lod else 'lrfb')
                        box(SOLID, c-s.R[i % n]*sg*0, rt(i), fw(i), 10, 4*s.ds*1.02, g0+4.4, g0+5.2, col=(228, 232, 238), roof=(200, 204, 212), i=i)
                        box(BLDG0 if not night else BLDG1, c+s.R[i % n]*sg*1.5, rt(i), fw(i), 6, 4*s.ds*1.02, g0+5.2, g0+8.2, (4, 21), i=i, faces='lr' if lod else 'lrfb', glow=night)
            # chevrons outside tight corners
            kk = s.k[(i0+np.arange(CH)) % n]
            if np.abs(kk).max() > 1/75 and (kk[np.abs(kk).argmax()] > 0) == (sd == 1) and not tun(i0):
                for i in (i0+2, i0+6, i0+10):
                    F, R_ = fw(i), rt(i); c = pt(i, sg*(wd(i)+.5)); nn = -sg*R_*.85-F*.5; nn /= np.linalg.norm(nn)
                    tdir = np.cross(up, nn); q0, q1 = c-tdir*2.4+up*.9, c+tdir*2.4+up*.9
                    u0, u1 = (0, 64) if sd == 0 else (64, 0)
                    cc = shade((W,)*3, nn*.7+up*.5, c, i)
                    quad(CHEVRON, [q0, q1, q1+up*1.5, q0+up*1.5], [(u0, 32), (u1, 32), (u1, 0), (u0, 0)], [cc]*4, nn)
            # advertising
            r = np.random.default_rng((ci, sd, 98))
            if not busy and not tun(i0+4) and ci % 2 == sd and room > 5 and (straight or r.random() < .5):
                i = i0+4; m = AD0+(ci*5+sd) % (6 if s.theme != 'beach' else 5)             # at the beach AD5 and ROCK are the two halves of the town sign
                h0 = 1.4 if not s.urban else 5
                cx = sg*(wd(i)+4.2); board(m, i, cx-3.2, cx+3.2, h0, h0+3.2, glow=night, k=1.05)
                if lod == 0:
                    for q in (-2.6, 2.6): board(SOLID, i, cx+q-.12, cx+q+.12, -1.5, h0, k=.4, off=.05)
            # trees
            if s.theme != 'city' and not tun(i0) and not tun(i0+CH-1) and not (s.theme == 'sound' and th(i0+6, sd, 1) < 3):
                cnt = {'park': 6, 'alp': 8, 'coast': 5, 'lake': 8, 'sound': 5, 'beach': 7}[s.theme]
                for q in range(cnt):
                    r = np.random.default_rng((ci, sd, q))                      # its own dice: the same tree at every level of detail
                    t = i0+int(r.integers(CH)); u = r.random(); sz = .8+.5*r.random(); fl = r.random() < .5
                    if s.theme in ('coast', 'sound'):
                        if q >= 3: continue
                        t = i0+q*4+1; d = wd(t)+1.6; hh = 7.4*sz; ww = hh*.85
                        if s.theme == 'sound': hh *= 1.15; ww = hh*.6
                    else:
                        far = s.ring[sd][t % n, 3]
                        d = wd(t)+4.5+u*max(0, min(34, far-wd(t)-9)); hh = (8.5 if s.theme == 'park' else 13 if s.theme != 'beach' else 10.5)*sz; ww = hh*(1 if s.theme == 'park' else .62)
                    if busy and d < wd(t)+20: continue
                    if s.theme == 'beach' and (sd == 0 and s.sandy(t) or sd == 1 and q > 2 and s.homes(t)): continue
                    if s.theme == 'lake' and q > 1 and s.inlake(s.at(t, sg*(wd(t)+30))) > -5: continue      # leaves the view over the lake open
                    if d > s.ring[sd][t % n, -1]-1 or room < 6: continue
                    p = s.at(t, sg*d)
                    ds_ = s.land[sd][t % n]; c_ = int(np.searchsorted(ds_, d))
                    a, ya = (wd(t), s.ground(t, sg*wd(t))) if c_ == 0 else (ds_[c_-1], th(t, sd, c_-1)); b, yb = ds_[min(len(ds_)-1, c_)], th(t, sd, min(len(ds_)-1, c_))
                    y = ya+(yb-ya)*np.clip((d-a)/max(.1, b-a), 0, 1)-.35
                    if s.theme in ('coast', 'lake') and y < 1: continue
                    c = np.array([p[0], y, p[1]]); F, R_ = fw(t), rt(t)
                    cs = shade((W,)*3, up*.7-F*.2, c, t, .82+.3*r.random())
                    ax = R_*.93+F*.36*sg
                    for v in (ax,):
                        for v0, v1, a0, b0, a1, b1 in TREE_CUT.get(s.theme, TREE_FULL)[lod]:
                            at_ = lambda u_, v_: c+v*ww*(u_-32)/64*(-1 if fl else 1)+up*hh*(63-v_)/62.5
                            lit_ = lambda v_: cs*(.8+.2*(63-v_)/62.5)
                            quad(TREE, [at_(a1, v1), at_(b1, v1), at_(b0, v0), at_(a0, v0)], [(a1, v1), (b1, v1), (b0, v0), (a0, v0)], [lit_(v1), lit_(v1), lit_(v0), lit_(v0)], -F)
            if s.theme == 'beach' and sd == 0 and s.sandy(i0) and s.sandy(i0+CH) and lod < 2:      # umbrellas and towels
                r = np.random.default_rng((ci, 77))
                for q in range(6):
                    t = i0+2*q; u = r.random(); cl = ((230, 50, 50), (250, 200, 50), (40, 120, 210), (250, 250, 250), (250, 120, 40), (60, 180, 130))[r.integers(6)]; skip = r.random() < .2
                    k_ = q % 2; a, b = ring_pt(t, 0, 1+k_), ring_pt(t, 0, 2+k_); f = (.25+.7*u, .06+.3*u)[k_]; p = a+(b-a)*f
                    if skip or p[1] < .5 or start == 0 and ci: continue
                    R_, F = rt(t), fw(t); tp = p+up*3.2; e = [p+up*2.3+v*1.9 for v in (-F-R_, -F+R_, F+R_, F-R_)]
                    for z in range(4):
                        A, B = e[z], e[(z+1) % 4]; nn = (A+B)/2-p; nn[1] = 1.2; nn /= np.linalg.norm(nn); quad(SOLID, [A, B, tp, tp+up*.01], [(0, 0)]*4, [shade(cl if z % 2 else (250, 250, 246), nn, p, t)]*4, nn)
                    if lod == 0:
                        quad(SOLID, [p-F*.06, p+F*.06, p+F*.06+up*3.1, p-F*.06+up*3.1], [(0, 0)]*4, [(230, 230, 226)]*4, R_, two=True)
                        w0 = p+F*2.4+up*.1; quad(SOLID, [w0, w0+F*1.1, w0+F*1.1+R_*2, w0+R_*2], [(0, 0)]*4, [shade(cl, up, p, t)]*4, up)
            # buildings
            r = np.random.default_rng((ci, sd, 99))
            if (s.urban or s.theme == 'coast' or s.theme == 'beach' and s.homes(i0) and not (sd == 0 and s.sandy(i0))) and not tun(i0) and not tun(i0+CH-1) and not busy:
                slots = (i0+2, i0+6, i0+10) if s.theme in ('coast', 'beach') else (i0+3, i0+9)
                for i in slots:
                    if s.theme == 'coast' and (r.random() < .35 or th(i, sd, 1) < 3): continue
                    wet = s.theme == 'sound' and th(i, sd, 1) < 2; low = s.theme == 'sound' and s.low[0] < i/n < s.low[1]
                    if wet and (r.random() < .66 or ci in s.clear): continue
                    if low and r.random() < .45: continue
                    if s.theme == 'beach':                                  # cottages
                        if r.random() < .25 or room < 14: continue
                        dep, w_, off, hh = 8+2*r.random(), 9+3*r.random(), 7+5*r.random(), 3.3+.5*r.random()
                        c = s.at(i, sg*(wd(i)+off+dep/2)); g0 = min(th(i, sd, 1), th(i, sd, 2), s.ground(i, sg*wd(i)))
                        cw = ((255, 255, 250), (206, 226, 240), (250, 232, 190), (214, 236, 214), (246, 206, 190))[r.integers(5)]; rf = ((176, 70, 56), (92, 104, 116), (120, 92, 70))[r.integers(3)]
                        box(BLDG0+int(r.random() < .25), c, rt(i), fw(i), dep, w_, g0-3, g0+hh, (7, 64/6.4), cw, rf, i, faces='f'+('l' if sd == 1 else 'r')+('b' if lod < 2 else ''), top=False)
                        C = np.array([c[0], 0, c[1]]); R_, F = rt(i), fw(i); a, b = dep/2+.7, w_/2+.7; y1 = g0+hh
                        cor = [C-R_*a-F*b+up*y1, C+R_*a-F*b+up*y1, C+R_*a+F*b+up*y1, C-R_*a+F*b+up*y1]; e0, e1 = C-R_*a*.96+up*(y1+2.6), C+R_*a*.96+up*(y1+2.6)
                        for P4, nn in (((cor[0], cor[1], e1, e0), -F+up), ((cor[2], cor[3], e0, e1), F+up), ((cor[3], cor[0], e0, e0+up*.01), -R_), ((cor[1], cor[2], e1, e1+up*.01), R_)):
                            col = rf if abs(nn[1]) > .5 else cw; quad(SOLID, list(P4), [(0, 0)]*4, [shade(col, nn*.6+up*.5, P4[0], i)]*4, nn)
                        continue
                    lim = min(s.ring[sd][(i+t) % n, len(s.ring[sd][0])-1] for t in (-3, 0, 3))-wd(i)
                    dep = min(lim-(6 if s.theme == 'coast' else 3), 11 if s.theme == 'coast' else 22)
                    if dep < 5: continue
                    w_ = (11+4*r.random()) if s.theme == 'coast' else 19+4*r.random()
                    if 1/max(1e-6, abs(s.k[i % n])) < 60: w_ *= .7
                    off = (5+4*r.random()) if s.theme == 'coast' else 2.4
                    if wet: off = 1.2; w_ *= 1.1
                    c = s.at(i, sg*(wd(i)+off+dep/2)); g0 = s.ground(i, sg*wd(i))
                    if s.theme == 'coast': g0 = min(th(i, sd, 1), th(i, sd, 2))
                    hh = (8+int(r.integers(3))*3.2) if s.theme == 'coast' else (14+44*r.random()**1.6)
                    if s.theme == 'sound': hh = 4.2+2.2*r.random() if wet else 9+9*r.random() if low else 16+48*r.random()**1.4
                    m = BLDG0+int(r.integers(2)) if not wet else BLDG1; cw = (W,)*3 if s.urban else [(255, 250, 240), (255, 236, 220), (250, 226, 200)][r.integers(3)]
                    fs = 'f'+('l' if sd == 1 else 'r')+('b' if lod < 2 else '')
                    box(m, c, rt(i), fw(i), dep, w_, g0-4, g0+hh, (4.6, 5) if s.theme == 'coast' else (3.2, 3.2), cw, (178, 92, 62) if s.theme == 'coast' else (30, 30, 44) if s.theme == 'city' else (120, 124, 126), i, glow=night, faces=fs)
                    if wet: box(SOLID, c, rt(i), fw(i), dep+3, w_+2, -1, g0+.25, (0, 0), (150, 138, 120), (170, 160, 142), i, faces='lrfb')
                    if s.theme == 'coast' or wet:                             # hipped tile roof
                        C = np.array([c[0], 0, c[1]]); R_, F = rt(i), fw(i); a, b = dep/2+.5, w_/2+.5
                        cor = [C-R_*a-F*b, C+R_*a-F*b, C+R_*a+F*b, C-R_*a+F*b]; tp = C+up*(g0+hh+2.4)
                        for q, nn in enumerate((-F, R_, F, -R_)):
                            if lod == 2 and q != 0 and q != (3 if sd == 1 else 1): continue
                            A, B = cor[q]+up*(g0+hh), cor[(q+1) % 4]+up*(g0+hh)
                            cc = shade((206, 104, 70) if not wet else (150, 62, 50) if i % 24 < 12 else (88, 112, 116), nn*.6+up*.7, A, i); quad(SOLID, [A, B, tp, tp+up*.01+nn*.01], [(0, 0)]*4, [cc]*4, nn+up)
                    if night and r.random() < .6:                            # neon
                        a_ = c-s.R[i % n]*sg*(dep/2+.7); y1 = g0+min(hh-3, 9+6*r.random()); F = fw(i); A = np.array([a_[0], 0, a_[1]])
                        cc = np.array(((255, 60, 150), (60, 220, 255), (255, 190, 60), (140, 110, 255))[r.integers(4)])
                        nn = -sg*rt(i)
                        if r.random() < .5:
                            q0, q1 = A-F*4*sg, A+F*4*sg; quad(AD0+int(r.integers(6)), [q0+up*y1, q1+up*y1, q1+up*(y1+3.6), q0+up*(y1+3.6)], [(64, 32), (0, 32), (0, 0), (64, 0)], [(255,)*3]*4, nn)
                        else:
                            for q in (-w_*.42, w_*.42): quad(SOLID, [A+F*(q-.25)+up*(g0+4), A+F*(q+.25)+up*(g0+4), A+F*(q+.25)+up*(g0+hh*.9), A+F*(q-.25)+up*(g0+hh*.9)], [(0, 0)]*4, [cc]*4, nn)
        # lamps
        for i in range(i0, i0+CH):
            if i in lamps and i:
                sd, d = lamps[i]; sg = (-1, 1)[sd]; R_, F = rt(i), fw(i); b = pt(i, d); h = 7.6
                pc = shade((130, 134, 144), up, b, i, .8)
                a = b+up*h; e = a-sg*R_*2.6+up*.35
                if lod < 2:
                    quad(SOLID, [b-R_*.09, b+R_*.09, b+R_*.07+up*h, b-R_*.07+up*h], [(0, 0)]*4, [pc]*4, -F, two=lod == 0)
                    quad(SOLID, [a, e, e+up*.14, a+up*.14], [(0, 0)]*4, [pc]*4, -F, two=lod == 0)
                if night:
                    cc = np.array(((255, 206, 130), (190, 220, 255))[(i//96) % 2])
                    if lod == 0: quad(SOLID, [e-R_*.5-F*.2-up*.02, e+R_*.5-F*.2-up*.02, e+R_*.5+F*.2-up*.02, e-R_*.5+F*.2-up*.02], [(0, 0)]*4, [cc]*4, -up)
                    g = 1.9; quad(GLOW, [e-R_*g-up*g, e+R_*g-up*g, e+R_*g+up*g, e-R_*g+up*g], [(0, 32), (32, 32), (32, 0), (0, 0)], [cc*.9]*4, -F)
        # overhead sign bridge once per long straight
        if straight and 3 < ci < n//CH-3 and ci % 9 == 5 and not tun(i0) and s.theme != 'coast' and not (s.theme == 'beach' and ci < 9):
            i = i0+6; L, R_ = -s.wall_[0][i % n]-.5, s.wall_[1][i % n]+.5
            for d in (L, R_): box(SOLID, s.at(i, d), rt(i), fw(i), .8, .8, s.y[i % n]-1.5, s.y[i % n]+6, col=(150, 154, 164), i=i, top=False)
            box(SOLID, (s.at(i, L)+s.at(i, R_))/2, rt(i), fw(i), R_-L, 2.2, s.y[i % n]+5.6, s.y[i % n]+8.2, col=(224, 226, 232), i=i, faces='rbl')
            for d0, d1 in ((L, -7.5), (7.5, R_)):
                if d1 > d0: board(SOLID, i, d0, d1, 5.6, 8.2, k=.9, off=-1.1)
            q = 5.0
            for j, m in enumerate((AD1+(ci % 3), AD4, AD0+(ci % 2))): board(m, i, -7.5+q*j+.1, -7.5+q*(j+1)-.1, 5.6, 8.2, off=-1.1, glow=night)

    def samples(s):
        o = b''
        for i in range(s.n):
            o += struct.pack('>3f3hBB2HhhH2x', s.x[i], s.y[i], s.zz[i], int(s.R[i][0]*32767), int(s.R[i][1]*32767), int(s.bank[i]*16384),
                             int(s.w[i]*10), int(s.light[i]*200), int(s.wall_[0][i]*100), int(s.wall_[1][i]*100), int(s.o[i]*100),
                             int(np.clip(s.lk[i], -.3, .3)*100000), s.flags[i])
        return o

    def cameras(s):
        """Trackside TV cameras: on the barrier, with ground below them and as clear a view of the road as there is."""
        T = np.concatenate(s.tris); A, E1, E2 = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; N = np.cross(E1, E2)
        def hits(o, d):
            """Which triangles the way from o to o+d meets, seen from the front, and how far along."""
            h = np.cross(d, E2); de = (E1*h).sum(1); de = np.where(abs(de) < 1e-9, 1e-9, de); q = o-A
            u = (q*h).sum(1)/de; k = np.cross(q, E1); v = (k @ d)/de; f = (E2*k).sum(1)/de
            return f[(u >= 0) & (v >= 0) & (u+v <= 1) & (f > 0) & (f < 1)], ((N @ d) < 0)[(u >= 0) & (v >= 0) & (u+v <= 1) & (f > 0) & (f < 1)]
        cams = []; i = 6; r = np.random.default_rng(3); q = 0
        while i < s.n-8:
            k = s.k[(i+np.arange(0, 14)) % s.n].mean(); sd = 1 if k > .001 else 0 if k < -.001 else q % 2
            j = (i+7) % s.n; tun = bool(s.flags[j] & F_TUNNEL); h = (2.4, 6.5, 1.3, 4.0)[q % 4] if not tun else 3.6; best = None
            for bad, z, off, hh in [(0, sd, .1, h), (.1, 1-sd, .1, h), (.12, sd, -.7, h), (.14, 1-sd, -.7, h), (.16, sd, .1, 4.), (.18, 1-sd, .1, 4.), (.2, sd, -.7, 2.4), (.22, 1-sd, -.7, 2.4), (.24, sd, .1, 6.5), (.26, 1-sd, .1, 6.5)]:
                if tun: off, hh = -.7, h
                d = (-1, 1)[z]*(s.wall_[z][j]+off); p = s.at(j, d); o = np.array([p[0], s.ground(j, d)+hh, p[1]])
                f, up = hits(o, np.array([0, -30., 0]))
                if not len(f) or not up[f.argmin()]: bad += 1                    # no ground, or ground seen from below
                f, up = hits(o, np.array([0, 60., 0]))
                if len(f) and not up[f.argmin()]: bad += 1                       # inside a hill
                for g in range(-20, 5, 2):                                       # the stretch this camera covers
                    e = s.at(j+g, 0); w = np.array([e[0], s.ground(j+g, 0)+.9, e[1]])-o; f, _ = hits(o, w); bad += (len(f) > 0)/13
                if best is None or bad < best[0]: best = (bad, o)
                if bad < .1 or tun: break
            o = best[1]; cams.append(struct.pack('>3fHH', *o, i, 0)); q += 1; i += int(22+r.integers(12))
            if os.environ.get('CAMS'): print(s.name if hasattr(s, 'name') else '', len(cams)-1, 'at', i, 'cost %.2f' % best[0])
        return cams


def maps(hdr):
    """Outline of each lap for the menus: 72 points in -100..100."""
    h = '/* generated by tools/trackgen.py */\nstatic const signed char MAPS[][72][2] = {\n'
    for d in TRACKS:
        P = path(d['pts'], (0, 0)); P = P-(P.max(0)+P.min(0))/2; P *= 100/np.abs(P).max(); P = P[np.linspace(0, len(P), 72, endpoint=False).astype(int)]
        h += '  {'+','.join('{%d,%d}' % (-x, -z) for x, z in P)+'},\n'
    open(hdr, 'w').write(h+'};\n')


def main(out, only=None):
    prev = []
    for t, d in enumerate(TRACKS):
        if only is not None and str(t) not in only: continue
        s = Track(d, 100+t); blob = Blob()
        ch = s.build(blob)
        smp = blob.add(s.samples(), 16); cam = s.cameras(); co = blob.add(b''.join(cam), 8)
        head = 64+len(ch)*48
        b = struct.pack('>4sHHff4I', b'ATRK', s.n, len(ch), s.ds, s.len, smp+head, co+head, len(cam), 0)[:-4]
        W = d.get('water'); W = (W[0]-s.c0[0], W[1]-s.c0[0], W[2]-s.c0[1], W[3]-s.c0[1]) if W else (0,)*4
        b += struct.pack('>7f', W[0], *s.sunv, *W[1:])
        b = b.ljust(64, b'\0')
        for x, y, z, r, n0, n1, n2, o0, o1, o2, g in ch: b += struct.pack('>4f4H3If2I', x, y, z, r, n0, n1, n2, 0, o0+head, o1+head, o2+head, g, 0, 0)
        assert len(b) == head
        open(f'{out}/{s.id}.trk', 'wb').write(b+bytes(blob.data))
        rmin = 1/np.abs(s.k).max()
        print(f'{s.id}: {s.len:.0f} m, {len(ch)} chunks, {blob.tris} tris, {len(b)+len(blob.data)} bytes, min radius {rmin:.0f} m, max grade {np.abs(np.gradient(s.y)/s.ds).max()*100:.0f}%, cams {len(cam)}')


if __name__ == '__main__':
    maps(sys.argv[2]) if sys.argv[1] == '--maps' else main(sys.argv[1], sys.argv[2:] or None)
