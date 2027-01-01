#!/usr/bin/env python3
"""The kitchens: maps, themes, and the baked geometry made from them.   levels.py MESHDIR HEADER   (levels.py check: rules only)
Map letters
  . floor   1-4 floor, where chefs start   = road   * floor with a flame vent   (space) nothing
  # counter   O counter with a plate   E counter with the fire extinguisher   B chopping board   X bin   W wall
  S stove with a pot   P stove with a pan   F fryer with a basket   K sink   R rack for clean plates, next to the sink
  H serving hatch   D where used plates come back (dirty if the kitchen has a sink)   > < ^ v conveyor belts
  t tomato   n onion   m mushroom   l lettuce   e meat   b bun   c cheese   p potato   f fish"""
import math, sys
import numpy as np
from shape import *
import thin, models as md
CR = dict(t='tomato', n='onion', m='mush', l='lettuce', e='meat', b='bun', c='cheese', p='potato', f='fish')
ST = {'#': 'counter', 'O': 'counter', 'E': 'counter', 'B': 'board', 'S': 'stove', 'P': 'stove', 'F': 'fryer', 'K': 'sink', 'R': 'rack', 'H': 'hatch', 'D': 'ret', 'X': 'trash', 'W': 'wall', '>': 'belt', '<': 'belt', '^': 'belt', 'v': 'belt', **{k: 'crate_'+v for k, v in CR.items()}}
FLOOR = '.1234=*'
class L:
    def __init__(s, name, theme, menu, rows, groups=None, motion=(), fall=0, slip=0, time=180, gap=17, patience=80, cars=(), wall=1, hint='', vs=0):
        s.__dict__.update(name=name, theme=theme, menu=menu, rows=rows, groups=groups, motion=motion, fall=fall, slip=slip, time=time, gap=gap, patience=patience, cars=cars, wall=wall, hint=hint, vs=vs); s.w = len(rows[0]); s.h = len(rows); assert all(len(r) == s.w for r in rows), (name, [len(r) for r in rows]); s.rows = [r.ljust(s.w) for r in rows]; s.groups = [g.ljust(s.w) for g in ((groups or [])+['']*s.h)[:s.h]]
    def at(s, x, z): return s.rows[z][x] if 0 <= x < s.w and 0 <= z < s.h else ' '
    def grp(s, x, z): g = s.groups[z][x] if 0 <= x < s.w and 0 <= z < s.h else ' '; return ord(g)-96 if g.isalpha() else 0
LEVELS = [
 L('FIRST SERVICE', 'diner', dict(salad=2, tsalad=3), ['##l##tO##', '#.......O', 'B..1.2..H', 'B..3.4..D', '#.......#', '##OO#X###'], gap=15, patience=75, hint='CHOP, PLATE, SERVE'),
 L('SOUP OF THE DAY', 'diner', dict(stom=3, soni=2), ['#n##S#S##t#', '#.........X', 'O..1...2..H', 'O..3...4..D', 'O.........#', '###BB#BB#E#'], gap=22, patience=95, hint='THREE CHOPPED PIECES TO A POT'),
 L('THE GREAT DIVIDE', 'diner', dict(stom=3, soni=3, smus=2), ['#tn#m##S#S#O#', '#....#......E', 'B.1..#..2...H', 'B.3..#..4...D', '#....#......K', '#X####O#O##R#'], gap=23, patience=105, hint='PASS IT OVER, OR THROW IT'),
 L('SEA LEGS', 'ship', dict(burger=3, cburger=2), ['#b##e##P#P#E#', '#...........#', 'B.1.####..2.H', 'B...........D', '#.3.####..4.K', '#...........R', '#c#X#O##O#O##'], ['', '', '    aaaa', '', '    bbbb'], [(2, 0, 4, 2.5, 0), (2, 0, 4, 2.5, 6.5)], gap=21, patience=100, hint='MIND THE ROLLING COUNTERS'),
 L('FISH AND SHIPS', 'ship', dict(chips=2, fchips=3), ['#f#p##F#F#E#', '#...........', 'B.1.......2H', 'B.........4D', '#.3........K', '##X####O#OR#'], ['      aaaaaa']*6, [(2, 0, 9, 1.5, 0)], fall=1, gap=23, patience=105, wall=0, hint='THE BOATS DRIFT APART'),
 L('RUSH HOUR', 'street', dict(burger=2, lburger=3), ['#b#e#===#PEP#', '#...#===#...#', 'B.1..===..2.H', 'B.3..===..4.D', '#...#===#...K', '#l#t#===#OOR#'], gap=25, patience=110, cars=((5.3, 1, 5.5, 0), (6.7, -1, 5.5, 2.75)), hint='LOOK BOTH WAYS'),
 L('BELT UP', 'street', dict(stom=2, smus=2, soni=2), ['#tm#n##S#S#S#', 'B....#......E', 'B.1..>>>..2.H', 'K....#......D', 'R.3..<<<..4.#', '##X#####OOO##'], gap=22, patience=105, hint='THE SINK IS ON THE OTHER SIDE'),
 L('THIN ICE', 'ice', dict(chips=3, fchips=3), ['#f#p##F#F#E#', '#..........#', 'B.1..  ..2.H', 'B.3..  ..4.D', '#..........K', '#X##O#O#O#R#'], fall=1, slip=1, gap=22, patience=105, wall=0, hint='SLIPPERY, AND COLD'),
 L('ICE FLOES', 'ice', dict(soni=3, smus=3), ['#n#m#    #S#S#', '#....    ....E', 'B.1....  ..2.H', 'B.3....  ..4.D', '#....    ....K', '#XBB#    #OOR#'], ['', '', '     aa', '     aa'], [(2, 0, 1.5, 1.7, 0)], fall=1, slip=1, gap=27, patience=125, wall=0, hint='WAIT FOR THE FLOE, OR THROW'),
 L('HOT PLATES', 'lava', dict(burger=2, cburger=2, lburger=2), ['#b#e#   #PEP#', 'O.....  ....#', 'B.1...  ..2.H', 'B.3..  ...4.D', 'X....  .....K', '#l#tc   #O#R#'], ['', '     a', '     a', '       b', '       b'], [(2, 0, 2, 1.8, 0), (-2, 0, 2, 1.8, 0)], fall=1, gap=27, patience=125, wall=0, hint='DO NOT FALL IN'),
 L('MELTDOWN', 'lava', dict(cburger=2, chips=2, lburger=2), ['#b#e#c##F#F#E#', '#............#', 'B.1.*.**.*.2.H', 'B...*.##.*...D', '#.3.*.**.*.4.K', '#............R', '#pltPP##OOO#X#'], gap=23, patience=115, wall=0, hint='THE FLOOR IS HOT WHEN IT GLOWS'),
 L('ZERO STARS', 'space', dict(stom=2, soni=2, burger=2, cburger=1), ['#tnc#   #SES#', 'O...>>>>>...O', 'B.1...  ..2.H', 'B.3...  ..4.D', 'X...<<<<<...K', '#b#e#   #PRP#'], ['', '', '     a', '     a'], [(2, 0, 1.5, 1.6, 0)], fall=1, slip=.5, gap=26, patience=125, wall=0, hint='EVERYTHING AT ONCE'),
 L('FACE OFF', 'diner', dict(salad=2, tsalad=2, stom=2, soni=2), ['#t#l#W#l#t#', 'B...SWS...B', 'B.1.OWO.2.B', '#...OWO...#', 'H.3.XWX.4.H', 'D...EWE...D', '#n#O#W#O#n#'], gap=21, patience=90, vs=1, hint='BEST KITCHEN WINS'),
 L('BURGER BRAWL', 'street', dict(burger=2, cburger=2, lburger=2), ['#b#e#W#e#b#', 'B...PWP...B', 'B.1.OWO.2.B', 'c...OWO...c', 'H.3.XWX.4.H', 'D...EWE...D', '#l#t#W#t#l#'], gap=23, patience=100, vs=1, hint='STACK THEM HIGH'),
 L('COLD WAR', 'ice', dict(salad=1, chips=3, fchips=3), ['#f#p#W#p#f#', 'B...FWF...B', 'B.1.OWO.2.B', '#...OWO...#', 'H.3.XWX.4.H', 'D...EWE...D', '#l#O#W#O#l#'], slip=1, gap=21, patience=95, vs=1, hint='SLIDE TO WIN'),
]
THEMES = dict(
 diner=dict(body=(44, 148, 160), panel=(74, 184, 190), trim=(250, 236, 206), top=(255, 246, 226), kick=(40, 62, 80), wall=(246, 206, 140), walltop=(255, 232, 186), base=(206, 92, 72), clear=(150, 196, 120), edge=(150, 120, 96)),
 ship=dict(body=(52, 86, 160), panel=(78, 118, 196), trim=(240, 214, 160), top=(250, 232, 190), kick=(30, 42, 82), wall=(244, 244, 250), walltop=(255, 255, 255), base=(206, 62, 56), clear=(38, 128, 196), edge=(126, 74, 44)),
 street=dict(body=(206, 74, 58), panel=(234, 108, 84), trim=(246, 236, 222), top=(255, 248, 236), kick=(66, 40, 48), wall=(236, 156, 98), walltop=(252, 196, 138), base=(150, 72, 62), clear=(120, 128, 142), edge=(150, 150, 160)),
 ice=dict(body=(112, 156, 214), panel=(150, 192, 238), trim=(246, 250, 255), top=(255, 255, 255), kick=(64, 90, 146), wall=(206, 228, 250), walltop=(246, 252, 255), base=(110, 150, 206), clear=(30, 92, 150), edge=(150, 200, 236)),
 lava=dict(body=(112, 84, 108), panel=(146, 112, 138), trim=(250, 206, 150), top=(255, 226, 180), kick=(54, 36, 52), wall=(110, 84, 96), walltop=(150, 116, 124), base=(80, 56, 70), clear=(206, 70, 20), edge=(92, 62, 70)),
 space=dict(body=(96, 92, 190), panel=(134, 126, 230), trim=(206, 220, 250), top=(236, 244, 255), kick=(40, 38, 90), wall=(120, 130, 180), walltop=(190, 200, 240), base=(70, 76, 130), clear=(18, 14, 46), edge=(110, 120, 170)))
TN = list(THEMES); HT = dict(counter=.8, wall=1.15, trash=.74)
PITCH, FOV = math.radians(53), 30.; ASP = 16/9
def height(l, x, z):
    c = l.at(x, z); return 0 if c in FLOOR+' ' else HT.get(ST[c], .66 if ST[c].startswith('crate') else .8)
def solid(l, x, z): return height(l, x, z) > 0

def project(e, a, p):
    f = a-e; f = f/np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); k = 1/math.tan(math.radians(FOV/2)); q = np.array(p, float)-e; d = q@f; return 160+q@r/d*k/ASP*160, 120-q@u/d*k*120
def camera(l):
    mx = [min([0]+[m[0] for m in l.motion]), max([0]+[m[0] for m in l.motion])] if l.fall else [0, 0]; e = lambda d, t: t+np.array((0, math.sin(PITCH), math.cos(PITCH)))*d
    gx = [x+(mx[1] if l.grp(x, z) else 0) for z in range(l.h) for x in range(l.w) if l.at(x, z) != ' ']; x1 = max(gx)+.5; cx = (-.5+x1)/2; P = [(-.5, .8, -.5), (x1, .8, -.5), (-.5, .8, l.h-.5), (x1, .8, l.h-.5), (-.5, 0, l.h-.5), (x1, 0, l.h-.5)]
    def fit(d):
        for cz in np.arange(-2, 9, .1):
            t = np.array((cx, .4, cz)); q = np.array([project(e(d, t), t, p) for p in P])
            if q[:, 0].min() >= 13 and q[:, 0].max() <= 307 and q[:, 1].min() >= 61 and q[:, 1].max() <= 207: return t
    lo, hi = 6., 36.
    while hi-lo > .05: d = (lo+hi)/2; lo, hi = (lo, d) if fit(d) is not None else (d, hi)
    return fit(hi), hi

def tree(k=1., c=(70, 150, 74)): return M().lathe([(.10*k, 0), (.08*k, .5*k)], 5, (120, 80, 52)).lathe([(.55*k, .35*k, tuple(v*.75 for v in c)), (.34*k, .95*k, c), (0, 1.7*k, tuple(min(255, v*1.3) for v in c))], 7, smooth=True)
def bush(k=1.): return M().ball((0, .2*k, 0), (.5*k, .42*k, .4*k), 7, 3, lambda y: (60+40*y, 140+50*y, 60+20*y), lo=-10)
def rock(k=1., a=(96, 70, 84), b=(146, 110, 116)): return M().lathe([(.55*k, -.2), (.45*k, .5*k), (.22*k, 1.1*k), (0, 1.25*k)], 6, None, smooth=False).paint(lambda p, c: tuple(a[i]+(b[i]-a[i])*min(1, max(0, p[1]/k)) for i in range(3)))
def lamp(): return M().lathe([(.07, 0), (.05, 2.1)], 6, (70, 76, 96)).ball((0, 2.2, 0), .2, 7, 4, (255, 244, 180))
def barrel(): return M().lathe([(.25, 0, (150, 96, 54)), (.32, .3, (186, 124, 72)), (.25, .6, (160, 104, 58)), (0, .6, (206, 150, 92))], 8, smooth=True)
def planet(): return M().ball((0, 0, 0), .9, 12, 6, lambda y: (250, 170+50*y, 110) if math.sin(y*9) > 0 else (226, 120, 120)).lathe([(1.25, -.02), (1.6, 0)], 16, (255, 226, 150)).lathe([(1.6, 0), (1.25, .02)], 16, (255, 236, 180))
def hydrant(): return M().lathe([(.16, 0), (.13, .4), (.17, .42), (.1, .58), (0, .6)], 7, (226, 60, 50))

def scenery(l):
    m = M(); w, h = l.w, l.h; t = THEMES[l.theme]; r = np.random.default_rng(len(l.name)); mv = max([0]+[a[0] for a in l.motion]) if l.fall else 0
    def put(o, x, z, y=0, ry=None): m.add(o, (x, y, z), rot(0, r.random()*6 if ry is None else ry, 0))
    if l.wall:                       # a low wall behind the kitchen with windows or shelves
        road = [x for x in range(w) if l.at(x, 0) == '=']
        for a, b in ([(-.5, w-.5)] if not road else [(-.5, road[0]-.5), (road[-1]+.5, w-.5)]):
            m.box((a, 0, -.72), (b, 1.55, -.5), 'wall', 'walltop', skip='yz'); m.box((a, .80, -.505), (b, .96, -.49), 'base', skip='xXyYz'); n = max(1, int((b-a)/2.6))
            for i in range(n):
                x = a+(b-a)*(i+.5)/n; W = .72
                if l.theme == 'ship': m.add(M().face([(math.sin(q)*.2, math.cos(q)*.2, 0) for q in -np.arange(9)/9*math.tau], (236, 190, 90)).face([(math.sin(q)*.15, math.cos(q)*.15, .01) for q in -np.arange(9)/9*math.tau], (126, 206, 246)), (x, 1.24, -.485))
                else: m.face([(x-W, 1.02, -.49), (x+W, 1.02, -.49), (x+W, 1.47, -.49), (x-W, 1.47, -.49)], (255, 250, 236)); m.face([(x-W+.06, 1.07, -.485), (x-.03, 1.07, -.485), (x-.03, 1.42, -.485), (x-W+.06, 1.42, -.485)], [(150, 214, 246)]*2+[(206, 240, 255)]*2); m.face([(x+.03, 1.07, -.485), (x+W-.06, 1.07, -.485), (x+W-.06, 1.42, -.485), (x+.03, 1.42, -.485)], [(150, 214, 246)]*2+[(206, 240, 255)]*2)
    far = -1.6 if l.wall else -1.3
    if l.theme == 'diner': [put(tree(.95+.3*r.random()), x, far-.3-r.random()*.9) for x in np.arange(-.6, w+.5, 2.1)]; [put(bush(), x, h+.35+.2*r.random()) for x in np.arange(-.3, w, 2.)]
    if l.theme == 'street': [put(tree(.8, (96, 160, 80)), x, far-.5) for x in np.arange(.5, w, 3.) if l.at(min(w-1, max(0, int(round(x)))), 0) != '=']; put(hydrant(), -.0, h+.25); [put(lamp(), x, h+.1) for x in (1.5, w-2.5)] if 0 else None; [put(bush(.7), x, h+.3) for x in (1.2, 2.4, w-2.2, w-3.4)]
    if l.theme == 'ship':
        for x in np.arange(-.4, w, 2.6): put(barrel(), x+.5, h-.1+.35) if not l.fall else None
        [put(M().lathe([(.28, -.1, (226, 60, 50)), (.24, .25, W), (.1, .5, (226, 60, 50)), (0, .8, (226, 60, 50))], 7), x, z) for W in ((250, 250, 250),) for x, z in ((1.2, far-.6), (w+mv-1.5, far-1.), (w/2, h+.9))]
    if l.theme == 'ice': [put(tree(.9, (150, 200, 220)), x, far-.5-r.random()) for x in np.arange(0, w+mv, 2.3)]; [put(rock(.7, (150, 200, 236), (250, 254, 255)), x, z) for x, z in ((-.2, h+.5), (w*.4, h+.7), (w-.8, h+.5), (w/2, far-1.))]
    if l.theme == 'lava': [put(rock(.7+.5*r.random()), x, far-.3-r.random()) for x in np.arange(0, w+.5, 2.3)]; [put(rock(.55), x, h+.5) for x in (.3, w*.35, w*.7, w-1)]
    if l.theme == 'space': m.add(planet(), (1.4, -1.5, far-2.2), rot(.5, 0, .3)); m.add(M().ball((0, 0, 0), .6, 9, 5, lambda y: (110+40*y, 200, 220)), (w-2., -1.5, far-1.8)); [m.add(M().lathe([(.05, 0), (.04, .9)], 5, (200, 206, 230)).ball((0, .95, 0), .1, 6, 3, (255, 90, 110)), (x, 0, -.4)) for x in (0, 4, 8, w-1)] if 0 else None
    return m

def bake(l, li, out):
    th = THEMES[l.theme]; t, d = camera(l); eye = t+np.array((0, math.sin(PITCH), math.cos(PITCH)))*d; res = []; ms = []; ng = len(l.motion)
    Ls = LIGHT; LOD[0] = .65
    def shade(p, g):                 # sunlight reaching a floor point, and how closed in it is
        s = a = 0
        for jx, jz in ((-.12, -.12), (.12, -.12), (-.12, .12), (.12, .12)):
            x, z = p[0]+jx, p[2]+jz; hit = 0
            for h in (.05, .2, .35, .5, .65, .78): q = (int(math.floor(x+Ls[0]/Ls[1]*h+.5)), int(math.floor(z+Ls[2]/Ls[1]*h+.5))); hit |= height(l, *q) > h and l.grp(*q) == g
            s += .25*hit; X, Z = int(math.floor(p[0]+jx*2+.5)), int(math.floor(p[2]+jz*2+.5)); a += .25*(solid(l, X, Z) and l.grp(X, Z) == g)
        return 1-.34*s-.20*a
    pal = lambda c: th[c] if isinstance(c, str) else c
    for g in range(ng+1):
        m = M(); off = [(0, 0)]+([(l.motion[g-1][0], l.motion[g-1][1])] if g else [])
        for z in range(l.h):
            for x in range(l.w):
                c = l.at(x, z)
                if c == ' ' or l.grp(x, z) != g: continue
                if c in FLOOR: continue
                else:
                    f = lambda i, j: l.at(x+i, z+j) in FLOOR; ry = 0 if c in 'W<>^v' or f(0, 1) else math.pi/2 if f(1, 0) else -math.pi/2 if f(-1, 0) else 0
                    if c in '<>^v': ry = {'^': 0, '<': math.pi/2, 'v': math.pi, '>': -math.pi/2}[c]
                    s = M().add(md.STATIONS[ST[c]](), (x, 0, z), rot(0, ry, 0))
                    for p, n, cc, part, uv in s.t:
                        n0 = np.cross(p[1]-p[0], p[2]-p[0]); cen = sum(p)/3; top = max(v[1] for v in p)
                        if not any(n0@(eye+np.array((lx, 0, lz))-cen-np.array((o[0], 0, o[1]))) > 0 for o in off for lx in (-.7, .7) for lz in (-.3, .3)): continue
                        hid = 0
                        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if all((v[0]-x)*i+(v[2]-z)*j > .468 for v in p) and height(l, x+i, z+j) >= top-.005 and l.grp(x+i, z+j) == g: hid = 1
                        if hid: continue
                        K = [np.array(pal(v)[:3], float)*(AMB+DIR*max(0, nn@Ls))*(.70+.30*min(1, v2[1]/.7)) for v, nn, v2 in zip(cc, n, p)]; m.tri(p, n, K, 1, uv)
                if (l.fall) and not any(l.at(x, z+1) != ' ' and l.grp(x, z+1) == g for _ in (0,)):     # the edge of the floor, seen from the front
                    m.face([(x-.5, -.5, z+.5), (x+.5, -.5, z+.5), (x+.5, 0, z+.5), (x-.5, 0, z+.5)], [tuple(v*.45 for v in th['edge'])]*2+[th['edge']]*2, 1)
        for k, cells in ((0, {(x, z) for z in range(l.h) for x in range(l.w) if l.at(x, z) in FLOOR and l.at(x, z) != '=' and l.grp(x, z) == g}), (3, {(x, z) for z in range(l.h) for x in range(l.w) if l.at(x, z) == '=' and l.grp(x, z) == g})):
            for q, b in thin.floor(cells, lambda p, _: shade(p, g), lambda x, z: l.at(x, z) == '*'):
                vent = l.at(int(math.floor((q[0][0]+q[1][0])/2+.5)), int(math.floor((q[0][2]+q[2][2])/2+.5))) == '*'; cc = [(v, v*.62, v*.5) if vent else (v,)*3 for v in b]; uv = [((v[0]+.5)*32, (v[2]+.5)*32) for v in q]
                [m.tri([q[i] for i in T], [(0, 1, 0)]*3, [cc[i] for i in T], k, [uv[i] for i in T]) for T in ((0, 1, 2), (0, 2, 3))]
        if not g:
            for p, n, cc, part, uv in scenery(l).t:
                n0 = np.cross(p[1]-p[0], p[2]-p[0]); cen = sum(p)/3
                if n0@(eye-cen) <= 0 and n0@(eye+np.array((.7, 0, 0))-cen) <= 0 and n0@(eye-np.array((.7, 0, 0))-cen) <= 0: continue
                m.tri(p, n, [np.array(pal(c)[:3], float)*(AMB+DIR*max(0, nn@Ls)) for c, nn in zip(cc, n)], 1, uv)
            y = -.6 if l.fall else -.02; X = [-9+i*(l.w+18)/5 for i in range(6)]; Zs = [-9+i*(l.h+14)/4 for i in range(5)]; k = 12 if l.fall else 16
            for i in range(5):
                for j in range(4):
                    q = [(X[i], y, Zs[j+1]), (X[i+1], y, Zs[j+1]), (X[i+1], y, Zs[j]), (X[i], y, Zs[j])]; f = lambda v: (255*max(.55, 1-max(0, -v[2]-1)*.05),)*3; uv = [(v[0]*k, v[2]*k) for v in q]
                    [m.tri([q[b] for b in T], [(0, 1, 0)]*3, [f(q[b]) for b in T], 2, [uv[b] for b in T]) for T in ((0, 1, 2), (0, 2, 3))]
        flat = [t_ for t_ in m.t if t_[3] != 1]; sol = thin.merge([t_ for t_ in m.t if t_[3] == 1]); ms.append((flat, sol))
    far = lambda g: [(0, 0)] if not g else [(l.motion[g-1][0]*f/3., l.motion[g-1][1]*f/3.) for f in range(4)]
    K = thin.seen([s for _, s in ms], eye, t, FOV, [far(g) for g in range(ng+1)])
    for g, ((flat, sol), k) in enumerate(zip(ms, K)):
        m = M(); m.t = flat+sorted([q for q, y in zip(sol, k) if y], key=lambda a: sum(a[0])[2]); res.append(write(f'{out}/lv{li}_{g}.msh', m, 4))
    return t, d, res

def check(l):
    txt = ''.join(l.rows); e = []
    for c, n in (('H', 1), ('D', 1), ('1', 1), ('2', 1), ('3', 1), ('4', 1)): e += [f'needs {c}'] if txt.count(c) < n else []
    need = {k for d in l.menu for k in md.DISHES[d]}; N = dict(lettuce='lB', tomato='tB', cheese='cB', bun='b', patty='eBP', chips='pBF', ffish='fBF', stom='tBS', soni='nBS', smus='mBS')
    e += [f'{k} needs {c}' for k in need for c in N[k] if c not in txt]; e += ['K without R'] if ('K' in txt) != ('R' in txt) else []; e += ['no extinguisher'] if any(c in txt for c in 'SPF') and 'E' not in txt else []
    for z, r in enumerate(l.rows):
        for x, c in enumerate(r):
            if c not in ' .1234=*#W<>^v' and not any(0 <= z+b < len(l.rows) and 0 <= x+a < len(r) and l.rows[z+b][x+a] in '.1234=*' for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): e.append(f'nobody can reach {c} at {x},{z}')
    if e: print(l.name+': '+', '.join(e)); return False
if __name__ == '__main__':
    if [l for l in LEVELS if check(l) is False]: raise SystemExit(1)
    if sys.argv[1] == 'check': raise SystemExit
    import os; from multiprocessing import Pool
    out, hdr = sys.argv[1:3]; os.makedirs(out, exist_ok=True); DN = list(md.DISHES); s = ['// generated by tools/levels.py', '#pragma once', f'#define NLEVEL {len(LEVELS)}', f'#define NCOOP {sum(not l.vs for l in LEVELS)}', 'static const LevelDef LEVEL[NLEVEL] = {']
    with Pool(4) as p: R = p.starmap(bake, [(l, i, out) for i, l in enumerate(LEVELS)])
    for l, (t, d, n) in zip(LEVELS, R):
        v = [(x, z) for z in range(l.h) for x in range(l.w) if l.at(x, z) == '*']; f = lambda a: '{'+', '.join(map(str, a))+'}'; q = lambda r: '"'+r+'"'
        s.append(f'  {{ "{l.name}", "{l.hint}", {l.w}, {l.h}, {TN.index(l.theme)}, {int(l.fall)}, {float(l.slip)}f, {l.time}, {l.gap}, {l.patience}, {l.vs}, {f([l.menu.get(k, 0) for k in DN])},\n    {f([q(r) for r in l.rows])}, {f([q(g) for g in l.groups])},\n    {len(l.motion)}, {f([f([f"{float(a)}f" for a in m]) for m in l.motion] or ["{0}"])}, {len(l.cars)}, {f([f([f"{float(a)}f" for a in c]) for c in l.cars] or ["{0}"])}, {{ {t[0]:.2f}f, {t[1]:.2f}f, {t[2]:.2f}f, {d:.2f}f }} }},'); print(f'{l.name:18s} {l.w}x{l.h} camera {d:.1f} triangles {n}')
    s.append('};'); c = THEMES; s.append('static const uint8_t THEME_CLEAR[][3] = {'+', '.join('{%d, %d, %d}' % c[k]['clear'] for k in TN)+'};'); open(hdr, 'w').write('\n'.join(s)+'\n')
