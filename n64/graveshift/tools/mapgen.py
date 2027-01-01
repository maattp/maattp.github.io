#!/usr/bin/env python3
"""Harlow Junction: geometry with baked light, solids, portals, spawn points and the zombies' walking grid.

  mapgen.py OUTDIR OUT.h [plan.png]     metres here, 64 units per metre in the vertex data. x east, y up, z north."""
import math, struct, sys
import os, subprocess
import numpy as np
from meshlib import Part, Blob, pack_normal
U = 64.0; GRID = 2.6; T = .4
MATS = 'brick plaster tile floorhall floorcafe concrete planks panel corrug gravel grass steel ceil metal hedge train trainin crate window posters sign perk0 perk1 perk2 perk3 perk4 charger mystery shutter solid glowmat shaft icon'.split()
M = {n: i for i, n in enumerate(MATS)}; NOMIP = {'train', 'trainin', 'window', 'posters', 'charger', 'shutter', 'sign', 'mystery', 'crate', 'perk0', 'perk1', 'perk2', 'perk3', 'perk4'}
CELLS = [('HALL', 0, 0, 0, 16, 7, 14, 0), ('PLATFORM', 0, 0, 14.4, 34, 12, 25, 1), ('SHED', 34.4, 0, 6, 56, 8, 25, 0), ('YARD', 34.4, 0, -12, 56, 12, 5.6, 1), ('CAFE', 16.4, 0, 0, 34, 3.6, 14, 0), ('OFFICE', 16.4, 4, 0, 34, 7.4, 14, 0),
         ('EXTW', -7, 0, 0, -T, 12, 25.4, 1), ('EXTS', -7, 0, -8, 34, 12, -T, 1), ('EXTE', 56.4, 0, -12, 63, 12, 25, 1), ('EXTN', 40, 0, 25.4, 56, 12, 32, 1), ('EXTSE', 36, 0, -19, 56, 12, -12.4, 1)]
HALL, PLAT, SHED, YARD, CAFE, OFFICE, EXTW, EXTS, EXTE, EXTN, EXTSE = range(11)
SUN = np.array((-.70, .52, -.40)); SUN = SUN/np.linalg.norm(SUN); SUNC = np.array((1.02, .74, .46))
SKYC = np.array((.62, .56, .64)); INAMB = {HALL: (.62, .56, .50), CAFE: (.66, .60, .52), OFFICE: (.62, .58, .54), SHED: (.52, .54, .56)}
solids, portals, doors, windows, lamps, verts, tris, ramps, wallbuys, perks, boxes, spawns, glows = [], [], [], [], [], [], [], [], [], [], [], [], []
W1 = np.array((1., 1, 1))

def solid(x0, y0, z0, x1, y1, z1, walk=False, door=-1): solids.append((x0, y0, z0, x1, y1, z1, walk, door))
def lines(a, b, step, extra=()):
    e = {round(a, 4), round(b, 4)}; k = math.ceil(a/step+1e-6)
    while k*step < b-1e-6: e.add(round(k*step, 4)); k += 1
    e |= {round(v, 4) for v in extra if a < v < b}; e = sorted(e); out = [e[0]]
    for v in e[1:]:
        if v-out[-1] > .02: out.append(v)
    out[-1] = e[-1]; return out

def surf(cell, mat, o, n, ul, vl, tint=W1, holes=(), grid=GRID, scale=None, uv0=(0, 0), fit=None, emis=False, v=None):
    """A rectangle seen from the side n points to. o = its lower left corner as seen from there. holes = (u0, u1, v0, v1)."""
    n = np.array(n, float); o = np.array(o, float); up = np.array(v if v is not None else ((0, 1, 0) if abs(n[1]) < .9 else (0, 0, 1)), float); up = up/np.linalg.norm(up); r = np.cross(up, n)
    if abs(n[1]) > .9 and v is None: o = o-r*ul; holes = [(ul-h[1], ul-h[0], h[2], h[3]) for h in holes]      # floors and ceilings name their corner the other way round
    ax = int(np.argmax(np.abs(r))); bx = int(np.argmax(np.abs(up))); g = grid or 1e9
    def ln(L, axis, d, ex):       # cut lines at whole multiples of the grid in world space, so neighbours share corners
        w0, w1 = o[axis], o[axis]+d[axis]*L
        return [0, L] if abs(d[axis]) < .98 and grid is None else sorted({round(abs(q-w0)/abs(d[axis]), 4) for q in lines(min(w0, w1), max(w0, w1), g, [w0+d[axis]*e for e in ex])})
    us = ln(ul, ax, r, [h[k] for h in holes for k in (0, 1)]); vs = ln(vl, bx, up, [h[k] for h in holes for k in (2, 3)])
    s = scale or (32., 32.); idx = {}
    ub, vb = (0, 0) if fit else (math.floor((o@r)*s[0]/64)*64, math.floor((o@up)*s[1]/64)*64)
    def vv(i, j):
        if (i, j) not in idx:
            p = o+r*us[i]+up*vs[j]; uv = (fit[0]+us[i]/ul*(fit[2]-fit[0]), fit[3]-vs[j]/vl*(fit[3]-fit[1])) if fit else ((p@r)*s[0]-ub+uv0[0], -(p@up)*s[1]+vb+uv0[1])
            idx[i, j] = len(verts); verts.append([cell, p, n, uv, np.array(tint, float), emis, 255])
        return idx[i, j]
    for i in range(len(us)-1):
        for j in range(len(vs)-1):
            cu, cv = (us[i]+us[i+1])/2, (vs[j]+vs[j+1])/2
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in holes): continue
            a, b, c, d = vv(i, j), vv(i+1, j), vv(i+1, j+1), vv(i, j+1)
            tris.extend([(M[mat], a, b, c), (M[mat], a, c, d)] if (i+j) % 2 else [(M[mat], a, b, d), (M[mat], b, c, d)])

def box(cell, x0, y0, z0, x1, y1, z1, mat, tint=W1, top=None, faces='NSEWT', solid_=True, grid=None, fit=None, scale=None, front=None, emis=False):
    """front = (face letter, material, fit) overrides one side"""
    F = dict(E=((x1, y0, z1), (1, 0, 0), z1-z0, y1-y0), W=((x0, y0, z0), (-1, 0, 0), z1-z0, y1-y0), N=((x0, y0, z1), (0, 0, 1), x1-x0, y1-y0), S=((x1, y0, z0), (0, 0, -1), x1-x0, y1-y0), T=((x1, y1, z0), (0, 1, 0), x1-x0, z1-z0), B=((x0, y0, z0), (0, -1, 0), x1-x0, z1-z0))
    for f in faces:
        o, n, a, b = F[f]
        if f == 'T': o = (x0, y1, z0)
        if f == 'B': o = (x1, y0, z0)
        m, ft = (top or mat, fit) if f in 'TB' else (mat, fit)
        if front and front[0] == f: m, ft = front[1], front[2]
        surf(cell, m, o, n, a, b, tint, grid=grid, fit=ft, scale=scale, emis=emis)
    if solid_: solid(x0, y0, z0, x1, y1, z1)

def cyl(cell, x, z, y0, y1, r, mat, tint=W1, n=8, cap=True, solid_=True, r1=None, scale=(32, 32)):
    r1 = r1 or r; ring = []
    for y, rr, v in ((y0, r, (y1-y0)*scale[1]), (y1, r1, 0)):
        ring.append([]); 
        for i in range(n+1): a = i/n*2*math.pi; ring[-1].append(len(verts)); verts.append([cell, np.array((x+math.cos(a)*rr, y, z+math.sin(a)*rr)), np.array((math.cos(a), 0, math.sin(a))), (i/n*max(1, round(2*math.pi*r*scale[0]/32))*32, v), np.array(tint, float), False, 255])
    for i in range(n): a, b, c, d = ring[0][i], ring[0][i+1], ring[1][i+1], ring[1][i]; tris.extend([(M[mat], a, b, c), (M[mat], a, c, d)])
    if cap:
        k = len(verts)
        for i in range(n): a = i/n*2*math.pi; verts.append([cell, np.array((x+math.cos(a)*r1, y1, z+math.sin(a)*r1)), np.array((0, 1., 0)), (16+14*math.cos(a), 16+14*math.sin(a)), np.array(tint, float), False, 255])
        tris.extend((M[mat], k, k+i, k+i+1) for i in range(1, n-1))
    if solid_: solid(x-r*.88, y0, z-r*.88, x+r*.88, y1, z+r*.88)

def wall(axis, p0, p1, a0, a1, y0, y1, holes=(), lo=None, hi=None, jamb=('plaster', W1), jc=CAFE):
    """axis 'x': a wall whose thickness runs from x=p0 to x=p1, spanning z. lo/hi = (cell, [(top, mat, tint)], [y0, y1]) for the face towards smaller/larger x.
    holes: (a0, a1, y0, y1)"""
    X = axis == 'x'; B = lambda a, b, c, d: solid(p0, c, a, p1, d, b) if X else solid(a, c, p0, b, d, p1)
    cur = a0
    for h in sorted(holes):
        if h[0] > cur: B(cur, h[0], y0, y1)
        if h[2] > y0: B(h[0], h[1], y0, h[2])
        if h[3] < y1: B(h[0], h[1], h[3], y1)
        cur = h[1]
    if cur < a1: B(cur, a1, y0, y1)
    for side, f in ((0, lo), (1, hi)):
        if not f: continue
        cell, bands = f[0], f[1]; b0, b1 = f[2] if len(f) > 2 else (a0, a1); yb = f[3] if len(f) > 3 else y0; flip = (side == 0) == X      # flip: u runs along +a
        n = ((1 if side else -1), 0, 0) if X else (0, 0, (1 if side else -1)); p = p1 if side else p0
        for top, mat, tint in bands:
            if top <= yb: continue
            ua = (lambda a: a-b0) if flip else (lambda a: b1-a); start = b0 if flip else b1; o = (p, yb, start) if X else (start, yb, p); hs = [(min(ua(h[0]), ua(h[1])), max(ua(h[0]), ua(h[1])), h[2]-yb, h[3]-yb) for h in holes]
            surf(cell, mat, o, n, b1-b0, top-yb, tint, hs); yb = top
    c = jc if not (lo or hi) else (lo or hi)[0] if (lo or hi)[0] < EXTW else (hi or lo)[0]
    c0 = c
    for h in holes:
        w = p1-p0; hh = h[3]-h[2]; m, t = jamb; c = OFFICE if c0 == CAFE and h[2] > 3 else c0      # an upstairs doorway belongs upstairs, or it is missing when seen from there
        if X:
            surf(c, m, (p1, h[2], h[0]), (0, 0, 1), w, hh, t, grid=None, scale=(32, 32)) if 0 else None
            surf(c, m, (p0, h[2], h[0]), (0, 0, 1), w, hh, t, grid=None); surf(c, m, (p1, h[2], h[1]), (0, 0, -1), w, hh, t, grid=None)
            surf(c, m, (p1, h[3], h[0]), (0, -1, 0), w, h[1]-h[0], t, grid=None)
            if h[2] > y0+.1: surf(c, m, (p0, h[2], h[0]), (0, 1, 0), w, h[1]-h[0], t, grid=None)
        else:
            surf(c, m, (h[0], h[2], p1), (1, 0, 0), w, hh, t, grid=None); surf(c, m, (h[1], h[2], p0), (-1, 0, 0), w, hh, t, grid=None)
            surf(c, m, (h[1], h[3], p0), (0, -1, 0), h[1]-h[0], w, t, grid=None)
            if h[2] > y0+.1: surf(c, m, (h[0], h[2], p0), (0, 1, 0), h[1]-h[0], w, t, grid=None)

def floor(cell, mat, x0, z0, x1, z1, y, tint=W1, grid=GRID, holes=(), under=None, thick=.3, e=.05):
    surf(cell, mat, (x0-e, y, z0-e), (0, 1, 0), x1-x0+2*e, z1-z0+2*e, tint, grid=grid, holes=holes); solid(x0-.2, y-thick, z0-.2, x1+.2, y, z1+.2, True)
def ceil(cell, mat, x0, z0, x1, z1, y, tint=W1, grid=GRID, holes=(), scale=None, e=.05): surf(cell, mat, (x1+e, y, z0-e), (0, -1, 0), x1-x0+2*e, z1-z0+2*e, tint, grid=grid, holes=holes, scale=scale)
def lamp(x, y, z, col, r, shade=None): lamps.append((x, y, z, np.array(col, float), r)); glows.append((x, y-.06, z, col))
def portal(a, b, axis, p, a0, a1, y0, y1, door=-1, win=-1): portals.append((a, b, axis, p, a0, a1, y0, y1, door, win))
def door(a, b, axis, p, a0, a1, y0, y1, price):
    k = len(doors); doors.append((a, b, axis, p, a0, a1, y0, y1, price)); portal(a, b, axis, p, a0, a1, y0, y1, door=k)
    solid(*((p-.12, y0, a0, p+.12, y1, a1) if axis == 'x' else (a0, y0, p-.12, a1, y1, p+.12)), door=k)
WY = (.75, 2.35)
def window(inside, out, axis, p, a0, sign):      # sign: +1 when outside lies towards larger coordinates
    k = len(windows); windows.append((inside, out, axis, p, a0, sign)); portal(inside, out, axis, p, a0, a0+1.7, *WY, win=k)
def hw(a): return (a, a+1.7, *WY)
def poster(cell, k, p, n, w=1.0): q = (k % 2*32, k//2*32); o = np.array(p, float)+np.array(n)*.02; r = np.cross((0, 1, 0), n); surf(cell, 'posters', o-r*w/2, n, w, w*1.25, grid=None, fit=(q[0]+.5, q[1]+.5, q[0]+31.5, q[1]+31.5))
def bench(cell, x, z, w, d, back=None):
    box(cell, x, .40, z, x+w, .48, z+d, 'planks', (1.1, .95, .8), faces='NSEWTB', solid_=False)
    for q in ((x+.1, z+.05), (x+w-.2, z+.05)) if w > d else ((x+.05, z+.1), (x+.05, z+d-.2)): box(cell, q[0], 0, q[1], q[0]+(.1 if w > d else d*.0+w-.1), .40, q[1]+(d-.1 if w > d else .1), 'metal', (.8, .8, .8), faces='NSEW', solid_=False)
    solid(x, 0, z, x+w, .48, z+d)
def crate(cell, x, y, z, s, tint=W1): box(cell, x, y, z, x+s, y+s, z+s, 'crate', tint, fit=(.5, .5, 31.5, 31.5))
def barrel(cell, x, z, col): cyl(cell, x, z, 0, .92, .31, 'metal', col, 8)
def stairs(cell, x0, z0, x1, z1, y0, y1, axis, up, mat, side, n=12, tint=W1):
    """visible steps plus one smooth ramp for walking. up = +1: rises towards larger coordinate"""
    L = (x1-x0) if axis == 'x' else (z1-z0); d = L/n; h = (y1-y0)/n
    for i in range(n):
        k = i if up > 0 else n-1-i; a = (x0 if axis == 'x' else z0)+i*d; y = y0+(k+1)*h
        if axis == 'x':
            surf(cell, mat, (x0+i*d, y, z0), (0, 1, 0), d, z1-z0, tint, grid=None); s = a if up > 0 else a+d
            surf(cell, mat, (s, y-h, z0) if up > 0 else (s, y-h, z1), (-up, 0, 0), z1-z0, h, tint*np.array(.8), grid=None)
            for zz, nz in ((z0, -1), (z1, 1)):
                if nz in side: surf(cell, 'metal', (a+d if nz < 0 else a, max(y0, y-h*2.2), zz), (0, 0, nz), d, min(y-y0, h*2.2), tint, grid=None)
        else:
            surf(cell, mat, (x0, y, a), (0, 1, 0), x1-x0, d, tint, grid=None); s = a if up > 0 else a+d
            surf(cell, mat, (x1, y-h, s) if up > 0 else (x0, y-h, s), (0, 0, -up), x1-x0, h, tint*np.array(.8), grid=None)
            for xx, nx in ((x0, -1), (x1, 1)):
                if nx in side: surf(cell, 'panel' if mat == 'planks' else 'metal', (xx, y0 if mat == 'planks' else max(y0, y-h*2.2), a if nx < 0 else a+d), (nx, 0, 0), d, y-y0 if mat == 'planks' else min(y-y0, h*2.2), tint, grid=None)
    ramps.append((x0, z0, x1, z1, y0, y1, axis, up))
    for i in range(6):       # blocks what is under the stairs, stays below the ramp
        k = i if up > 0 else 5-i; q = L/6; yy = y0+(y1-y0)*k/6-.05; lo = y0 if mat == 'planks' else yy-.35
        if yy > y0+.3: solid(*((x0+i*q, max(y0, lo), z0, x0+(i+1)*q, yy, z1) if axis == 'x' else (x0, max(y0, lo), z0+i*q, x1, yy, z0+(i+1)*q)))
def rail(cell, axis, p, a0, a1, y, col=(1.1, .8, .5), mat='metal'):
    n = max(1, round((a1-a0)/1.6))
    for i in range(n+1): a = a0+(a1-a0)*i/n; q = (p-.03, y, a-.03, p+.03, y+1.0, a+.03) if axis == 'x' else (a-.03, y, p-.03, a+.03, y+1., p+.03); box(cell, *q, mat, col, faces='NSEW', solid_=False)
    for h in (.5, .98): q = (p-.03, y+h, a0, p+.03, y+h+.07, a1) if axis == 'x' else (a0, y+h, p-.03, a1, y+h+.07, p+.03); box(cell, *q, mat, col, faces='NSEWTB' if h > .9 else ('EW' if axis == 'x' else 'NS'), solid_=False)
    solid(*((p-.05, y, a0, p+.05, y+1.05, a1) if axis == 'x' else (a0, y, p-.05, a1, y+1.05, p+.05)))
def wallbuy(gun, price, cell, p, n): wallbuys.append((gun, price, cell, p, n))
def perk(k, cell, x, z, n):
    hx, hz = (.36, .5) if n[0] else (.5, .36); f = {(1, 0): 'E', (-1, 0): 'W', (0, 1): 'N', (0, -1): 'S'}[(n[0], n[2])]; col = np.array([(1.5, .35, .3), (.35, 1.2, .55), (1.5, 1.0, .25), (.35, .8, 1.5), (1.1, .45, 1.3)][k])
    box(cell, x-hx, 0, z-hz, x+hx, 2.1, z+hz, 'metal', col, front=(f, f'perk{k}', (.5, .5, 31.5, 63.5))); box(cell, x-hx-.03, 2.1, z-hz-.03, x+hx+.03, 2.24, z+hz+.03, 'solid', col*.55, faces='NSEWT'); perks.append((k, cell, x+n[0]*.75, z+n[2]*.75, x+n[0]*.38, z+n[2]*.38, n))
def mbox(cell, x, z, y, n): boxes.append((cell, x, y, z, n)); solid(*((x-.35, y, z-.85, x+.35, y+.75, z+.85) if n[0] else (x-.85, y, z-.35, x+.85, y+.75, z+.35)))

CREAM, WHITE, WARM, COOL = np.array((1.05, 1.0, .92)), W1, np.array((1.12, .98, .82)), np.array((.9, 1.0, 1.08))
# ================================================================== HALL
hallb = [(1.4, 'tile', WHITE), (7, 'plaster', CREAM)]; ext = [(7.8, 'brick', WHITE)]
floor(HALL, 'floorhall', 0, 0, 16, 14, 0); ceil(HALL, 'planks', 0, 0, 16, 14, 7, (.95, .85, .75))
wall('z', -T, 0, -T, 16.2, 0, 7.8, [hw(4.6), hw(10.4)], lo=(EXTS, ext), hi=(HALL, hallb, (0, 16)), jamb=('panel', WARM)); window(HALL, EXTS, 'z', -T/2, 4.6, -1); window(HALL, EXTS, 'z', -T/2, 10.4, -1)
wall('x', -T, 0, -T, 14.4, 0, 7.8, [hw(1.0)], lo=(EXTW, ext, (0, 14.4)), hi=(HALL, hallb, (0, 14)), jamb=('panel', WARM)); window(HALL, EXTW, 'x', -T/2, 1.0, -1)
wall('x', 16, 16.4, 0, 14.4, 0, 7.8, [(3, 5.4, 0, 2.7), (11, 13, 4, 6.5)], lo=(HALL, hallb, (0, 14)), jamb=('panel', WARM))
door(HALL, CAFE, 'x', 16.2, 3, 5.4, 0, 2.7, 750); door(HALL, OFFICE, 'x', 16.2, 11, 13, 4, 6.5, 1000)
# balcony with stairs up the west wall
floor(HALL, 'planks', 0, 10.4, 16, 14, 4, WARM); ceil(HALL, 'panel', 0, 10.4, 16, 14, 3.7, (1.25, 1.1, 1.)); surf(HALL, 'panel', (16, 3.7, 10.4), (0, 0, -1), 16, .3, (1.4, 1.2, 1.)); stairs(HALL, 0, 3.4, 2.2, 10.4, 0, 4, 'z', 1, 'planks', (1,), 14, WARM)
rail(HALL, 'z', 10.45, 2.3, 16, 4, (1.3, .95, .6)); rail(HALL, 'x', 2.2, 7.4, 10.4, 2.5) if 0 else None
for x in (5.4, 10.7): box(HALL, x-.2, 0, 10.4, x+.2, 3.7, 10.8, 'panel', WARM, faces='NSEW')
box(HALL, 2.6, 0, 12.4, 7.6, 1.1, 13.0, 'panel', (1.3, 1.1, .95), top='planks', faces='SEWT'); [box(HALL, x, 1.1, 12.6, x+.12, 2.6, 12.72, 'panel', WARM, faces='NSEW', solid_=False) for x in (2.6, 4.2, 5.8, 7.48)]; box(HALL, 2.6, 2.6, 12.5, 7.6, 3.0, 12.82, 'panel', (1.5, 1.3, 1.1), faces='SEWTB', solid_=False)
surf(HALL, 'sign', (6.3, 2.62, 12.48), (0, 0, -1), 2.4, .36, grid=None, fit=(1, 2, 63, 30))
bench(HALL, 6.2, 3.6, 3.2, .55); bench(HALL, 6.2, 6.6, 3.2, .55); bench(HALL, 11.6, 6.6, 2.8, .55); crate(HALL, 13.9, 0, 8.7, 1.0); crate(HALL, 14.9, 0, 9.0, .8); crate(HALL, 14.1, 1.0, 8.9, .65)
for k, p, n in ((1, (0, 1.6, 12.6), (1, 0, 0)), (0, (2.9, 1.6, 0), (0, 0, 1)), (2, (8.35, 5.0, 13.99), (0, 0, -1)), (0, (12.4, 5.0, 13.99), (0, 0, -1)), (3, (16, 1.7, 1.7), (-1, 0, 0))): poster(HALL, k, p, n, 1.1)
for x in (3.2, 7.1, 13.6): surf(HALL, 'window', (x-1.1, 3.2, .05), (0, 0, 1), 2.2, 2.9, grid=None, fit=(0, 0, 64, 64), emis=True); glows.append((x, 4.6, .3, None))
for z in (4.0, 8.2): surf(HALL, 'window', (.02, 4.6, z+1.1), (1, 0, 0), 2.2, 2.0, grid=None, fit=(0, 0, 64, 64), emis=True)
for x, z in ((4, 4.5), (11, 4.5), (4.2, 8.2), (12, 8.2)): lamp(x, 5.6, z, (1.0, .80, .52), 8); cyl(HALL, x, z, 5.6, 7, .02, 'solid', (.3, .25, .2), 3, False, False); cyl(HALL, x, z, 5.55, 5.8, .34, 'solid', (.35, .42, .36), 8, True, False, .08)
for x in (4, 12.6): lamp(x, 3.5, 12.2, (.9, .72, .46), 5)
wallbuy(5, 500, HALL, (8.4, 1.75, 0), (0, 0, 1)); wallbuy(4, 500, HALL, (16, 1.75, 7.2), (-1, 0, 0)); perk(3, HALL, 14.6, 13.6, (0, 0, -1))
# ================================================================== CAFE below, OFFICE above
cafeb = [(1.2, 'tile', (1.25, .72, .62)), (3.6, 'plaster', (1.0, 1.06, .98))]; offb = [(5.2, 'panel', (1.3, 1.15, 1.)), (7.4, 'plaster', (.92, 1.02, 1.0))]
floor(CAFE, 'floorcafe', 16.4, 0, 34, 14, 0); ceil(CAFE, 'ceil', 16.4, 0, 34, 14, 3.6); floor(OFFICE, 'planks', 16.4, 0, 34, 14, 4, (1.1, 1., .9), thick=.4); ceil(OFFICE, 'ceil', 16.4, 0, 34, 14, 7.4)
wall('z', -T, 0, 16.2, 34.4, 0, 7.8, [hw(20), hw(27.6)], lo=(EXTS, ext, (16.2, 34.4)), hi=(CAFE, cafeb, (16.4, 34)), jamb=('panel', WARM)); window(CAFE, EXTS, 'z', -T/2, 20, -1); window(CAFE, EXTS, 'z', -T/2, 27.6, -1)
surf(OFFICE, 'panel', (16.4, 4, 0), (0, 0, 1), 17.6, 1.2, offb[0][2]); surf(OFFICE, 'plaster', (16.4, 5.2, 0), (0, 0, 1), 17.6, 2.2, offb[1][2])
for c, y0, bb, hs in ((CAFE, 0, cafeb, [(3, 5.4, 0, 2.7)]), (OFFICE, 4, offb, [(11, 13, 4, 6.5)])):
    yb = y0
    for top, m, t in bb: surf(c, m, (16.4, yb, 14), (1, 0, 0), 14, top-yb, t, [(14-h[1], 14-h[0], h[2]-yb, h[3]-yb) for h in hs]); yb = top
wall('x', 34, 34.4, 0, 14.4, 0, 8.3, [(1, 3.2, 0, 2.7), (6.5, 8.3, 4, 6.4)], jamb=('panel', WARM))
for c, y0, bb, hs in ((CAFE, 0, cafeb, [(1, 3.2, 0, 2.7)]), (OFFICE, 4, offb, [(6.5, 8.3, 4, 6.4)])):
    yb = y0
    for top, m, t in bb: surf(c, m, (34, yb, 0), (-1, 0, 0), 14, top-yb, t, [(h[0], h[1], h[2]-yb, h[3]-yb) for h in hs]); yb = top
door(CAFE, YARD, 'x', 34.2, 1, 3.2, 0, 2.7, 1000); door(OFFICE, SHED, 'x', 34.2, 6.5, 8.3, 4, 6.4, 1000)
box(CAFE, 19, 0, 9.2, 29.4, 1.08, 9.95, 'tile', (1.15, .8, .7), top='planks', faces='NSEW'); surf(CAFE, 'planks', (18.95, 1.08, 9.1), (0, 1, 0), 10.5, .9, (1.2, 1.05, .9))
for x in (20.5, 22.5, 24.5, 26.5, 28.5): cyl(CAFE, x, 8.5, 0, .62, .05, 'solid', (.6, .6, .62), 4, False, False); cyl(CAFE, x, 8.5, .62, .74, .21, 'solid', (.80, .18, .15), 8, True, False); solid(x-.17, 0, 8.33, x+.17, .74, 8.67)
box(CAFE, 19, 0, 13.45, 24.4, 2.4, 14, 'panel', WARM, faces='SEWT'); [box(CAFE, 19.2+k*.85, .95+j*.7, 13.3, 19.7+k*.85, 1.3+j*.7, 13.5, 'solid', [(.75, .3, .2), (.3, .55, .4), (.85, .65, .25)][(k+j) % 3], faces='SEWT', solid_=False) for k in range(6) for j in range(2)]
for x, z in ((19.6, 3.2), (24.4, 2.6), (30.6, 5.6)): cyl(CAFE, x, z, 0, .74, .07, 'metal', WHITE, 5, False, False); cyl(CAFE, x, z, .74, .80, .56, 'planks', (1.3, 1.1, .95), 10, True, False); solid(x-.45, 0, z-.45, x+.45, .8, z+.45); [box(CAFE, x+dx-.2, .42, z+dz-.2, x+dx+.2, .48, z+dz+.2, 'solid', (.62, .16, .13), faces='NSEWT', solid_=False) or box(CAFE, x+dx-.16, 0, z+dz-.16, x+dx+.16, .42, z+dz+.16, 'metal', (.7, .7, .7), faces='NSEW', solid_=False) for dx, dz in ((.9, 0), (-.9, 0))]
for x, z in ((20, 5), (25.2, 5), (30.4, 5), (22, 11.6), (30, 11.6)): lamp(x, 3.0, z, (1., .86, .62), 6.2); cyl(CAFE, x, z, 2.95, 3.2, .3, 'solid', (.75, .2, .16), 8, True, False, .08); cyl(CAFE, x, z, 3.2, 3.6, .02, 'solid', (.2, .2, .2), 3, False, False)
poster(CAFE, 0, (34, 1.6, 11.6), (-1, 0, 0), 1.1); poster(CAFE, 2, (16.4, 1.6, 7.4), (1, 0, 0), 1.1); perk(1, CAFE, 33.5, 8.4, (-1, 0, 0)); wallbuy(3, 1000, CAFE, (24.6, 1.8, 0), (0, 0, 1)); surf(CAFE, 'sign', (30.9, 1.6, 13.98), (0, 0, -1), 1.9, .95, grid=None, fit=(1, 1, 63, 31)) if 0 else None
for x in (18.6, 24, 29.4): surf(OFFICE, 'window', (x, 5.25, .02), (0, 0, 1), 2.8, 1.7, grid=None, fit=(0, 0, 64, 64), emis=True)
for x in (20, 26.4): surf(OFFICE, 'window', (x+2.8, 5.25, 13.98), (0, 0, -1), 2.8, 1.7, grid=None, fit=(0, 0, 64, 64), emis=True)
box(OFFICE, 19, 4, 12.7, 29.2, 4.95, 13.6, 'metal', (.75, 1.05, .9), top='steel'); [box(OFFICE, 19.6+k*.75, 4.95, 13.0+.1*(k*3 % 4), 19.68+k*.75, 5.75, 13.08+.1*(k*3 % 4), 'solid', [(.85, .2, .15), (.2, .4, .75), (.85, .75, .25), (.8, .8, .78)][k % 4], faces='NSEWT', solid_=False) for k in range(13)]
box(OFFICE, 20.4, 4, 4.4, 23.4, 4.82, 6.0, 'panel', (1.3, 1.1, 1.), top='planks'); box(OFFICE, 27.6, 4, 4.0, 30.8, 4.82, 5.5, 'panel', (1.3, 1.1, 1.), top='planks'); box(OFFICE, 21.4, 4.82, 4.9, 22.2, 5.35, 5.5, 'solid', (.42, .46, .44), faces='NSEWT', solid_=False)
for z in (1.0, 1.85, 2.7): box(OFFICE, 16.4, 4, z-.4, 17.0, 6.0, z+.4, 'metal', (.7, .95, .85))
for x, z in ((20.5, 7.2), (25.4, 7.2), (30.6, 7.2), (25.4, 2.6)): lamp(x, 7.1, z, (.86, .92, .86), 6.6); box(OFFICE, x-.8, 7.22, z-.14, x+.8, 7.4, z+.14, 'solid', (1., 1., .95), faces='NSEWB', solid_=False, emis=True)
poster(OFFICE, 2, (16.4, 5.5, 5.2), (1, 0, 0), 1.2); poster(OFFICE, 3, (34, 5.5, 4.6), (-1, 0, 0), 1.0); wallbuy(1, 900, OFFICE, (16.4, 5.65, 8.6), (1, 0, 0)); mbox(OFFICE, 33.4, 11.6, 4, (-1, 0, 0))
perkoff = (OFFICE, 32.0, 13.6)
# ================================================================== PLATFORM with the stranded train
fac = [(1.2, 'tile', (.8, .95, .9)), (7.8, 'brick', W1)]
wall('z', 14, 14.4, 0, 34.4, 0, 7.8, [(9, 12, 0, 2.8), (26, 28.4, 0, 2.7)], hi=(PLAT, fac, (0, 34)), jamb=('panel', WARM))
for c, x0, x1, bb, hs, yb in ((HALL, 0, 16, hallb, [(9, 12, 0, 2.8)], 0), (CAFE, 16.4, 34, cafeb, [(26, 28.4, 0, 2.7)], 0), (OFFICE, 16.4, 34, offb, [], 4)):
    for top, m, t in bb: surf(c, m, (x1, yb, 14), (0, 0, -1), x1-x0, top-yb, t, [(x1-h[1], x1-h[0], h[2]-yb, h[3]-yb) for h in hs]); yb = top
door(HALL, PLAT, 'z', 14.2, 9, 12, 0, 2.8, 750); door(CAFE, PLAT, 'z', 14.2, 26, 28.4, 0, 2.7, 750)
floor(PLAT, 'concrete', 0, 14.4, 34, 19.6, 0, (1.08, 1.04, 1.), holes=[(-1, 99, 4.95, 5.17)]); floor(PLAT, 'gravel', 0, 19.6, 34, 25, 0); surf(PLAT, 'solid', (-.05, 0, 19.3), (0, 1, 0), 34.1, .22, (.95, .75, .22))
for z in (20.9, 22.7): box(PLAT, 0, 0, z, 34, .09, z+.09, 'metal', (1.3, 1.1, .95), faces='NST', solid_=False, grid=8)
fence = [(3.4, 'brick', (1.0, .95, .9))]
wall('x', -T, 0, 14.4, 25.4, 0, 3.4, [hw(16.6)], lo=(EXTW, fence, (14.4, 25.4)), hi=(PLAT, fence, (14.4, 25)), jamb=('brick', W1)); window(PLAT, EXTW, 'x', -T/2, 16.6, -1)
wall('z', 25, 25.4, 0, 40, 0, 3.4, lo=(PLAT, fence, (0, 34)))
box(PLAT, 0, 4.15, 14.4, 34, 4.4, 18.9, 'corrug', (.95, .85, .75), faces='T', solid_=True, grid=GRID); ceil(PLAT, 'planks', 0, 14.4, 34, 18.9, 4.15, (1.15, 1.05, .95), e=0); surf(PLAT, 'panel', (0, 3.9, 18.92), (0, 0, 1), 34, .55, (1.5, 1.35, 1.1), grid=4, scale=(32, 58))
for x in (3, 9.8, 16.6, 23.4, 30.2): cyl(PLAT, x, 18.5, 0, 4.15, .14, 'metal', (.75, 1.1, 1.0), 6, False); box(PLAT, x-.22, 0, 18.28, x+.22, .35, 18.72, 'metal', (.75, 1.1, 1.), faces='NSEWT', solid_=False)
for x in (6.4, 20): surf(PLAT, 'sign', (x-1.5, 5.0, 14.42), (0, 0, 1), 3, 1.5, grid=None, fit=(.5, .5, 63.5, 31.5))
for x in (4.8, 21.8, 30.6): lamp(x, 4.0, 16.4, (.9, .7, .44), 5)
bench(PLAT, 13.4, 14.9, 2.8, .55); bench(PLAT, 21.5, 14.9, 2.8, .55); crate(PLAT, 1.0, 0, 20.4, 1.1); crate(PLAT, 1.3, 0, 21.8, .9); crate(PLAT, 31.4, 0, 23.2, 1.2); crate(PLAT, 32.6, 0, 22.4, .9); [barrel(PLAT, x, z, c) for x, z, c in ((30.6, 23.9, (1.4, .6, .35)), (.7, 24.3, (.5, .9, 1.1)))]
for k, x in ((0, 13.2), (1, 18.0), (3, 24.4)): poster(PLAT, k, (x, 1.75, 14.4), (0, 0, 1), 1.0)
# carriage: x 5..27, doors in the middle and one open end
cx0, cx1, cz0, cz1 = 5, 27, 20.2, 23.2; dr = [(14.6, 17.0), (22.6, 24.4)]
for z, nz in ((cz0, -1), (cz1, 1)):
    seg = [(cx0, dr[0][0]), (dr[0][1], dr[1][0]), (dr[1][1], cx1)]
    for a, b in seg:
        o = (b, .0, z) if nz < 0 else (a, .0, z); k = max(1, round((b-a)/2.4)); w = (b-a)/k
        for q in range(k):
            xa = a+q*w; surf(PLAT, 'train', (xa+w, .12, z) if nz < 0 else (xa, .12, z), (0, 0, nz), w, 2.75, grid=None, fit=(0, 0, 64, 64)); surf(PLAT, 'trainin', (xa, .12, z-nz*.1) if nz < 0 else (xa+w, .12, z-nz*.1), (0, 0, -nz), w, 2.45, (1.1, 1.05, 1.), grid=None, fit=(0, 0, 64, 64))
        for e, nx in ((a, -1), (b, 1)): zz = min(z, z-nz*.1); surf(PLAT, 'solid', (e, .12, zz if nx < 0 else zz+.1), (nx, 0, 0), .1, 2.6, (.8, .7, .45), grid=None)
        solid(a, 0, min(z, z-nz*.1), b, 2.9, max(z, z-nz*.1))
    for a, b in dr: surf(PLAT, 'train', (b, 2.45, z) if nz < 0 else (a, 2.45, z), (0, 0, nz), b-a, .42, grid=None, fit=(0, 0, 64, 9)); surf(PLAT, 'solid', (a, 2.45, z-nz*.1) if nz < 0 else (b, 2.45, z-nz*.1), (0, 0, -nz), b-a, .2, (.5, .35, .2), grid=None); solid(a, 2.45, min(z, z-nz*.1), b, 2.9, max(z, z-nz*.1))
for x, nx in ((cx0, -1), (cx1, 1)): surf(PLAT, 'train', (x, .12, cz0 if nx < 0 else cz1), (nx, 0, 0), 3, 2.75, grid=None, fit=(0, 0, 64, 64)); surf(PLAT, 'trainin', (x-nx*.1, .12, cz1 if nx < 0 else cz0), (-nx, 0, 0), 3, 2.45, grid=None, fit=(0, 0, 64, 64)); solid(min(x, x-nx*.1), 0, cz0, max(x, x-nx*.1), 2.9, cz1)
surf(PLAT, 'planks', (cx0, .1, cz0), (0, 1, 0), 22, 3, (1., .85, .75)); solid(cx0, 0, cz0, cx1, .1, cz1, True)
surf(PLAT, 'panel', (cx1, 2.57, cz0), (0, -1, 0), 22, 3, (1.6, 1.5, 1.35)); box(PLAT, cx0-.1, 2.86, cz0-.12, cx1+.1, 2.98, cz1+.12, 'metal', (1.1, 1., .95), faces='NSEWTB', grid=4); box(PLAT, cx0+.4, 2.98, cz0+.5, cx1-.4, 3.2, cz1-.5, 'metal', (1.25, 1.15, 1.05), faces='NSEWT', grid=4)
for x in (7, 9.6, 12.2, 18.6, 21): box(PLAT, x, .1, 22.35, x+1.1, .55, 23.05, 'solid', (.30, .42, .32), faces='SEWT'); box(PLAT, x, .55, 22.9, x+1.1, 1.15, 23.08, 'solid', (.34, .48, .36), faces='SEWT', solid_=False)
for x in (9, 16, 22.5): lamp(x, 2.45, 21.7, (1., .82, .55), 4)
wallbuy(2, 1000, PLAT, (12.0, 1.7, cz0+.1), (0, 0, 1)); perk(4, PLAT, 7.4, 14.78, (0, 0, 1)); mbox(PLAT, 32.0, 14.85, 0, (0, 0, 1))
# ================================================================== SHED with the locomotive
shb = [(1.6, 'brick', (1., .95, .9)), (8, 'corrug', (1.05, 1.02, .98))]
floor(SHED, 'concrete', 34.4, 6, 56, 25, 0); ceil(SHED, 'corrug', 34.4, 6, 56, 25, 8, (.85, .85, .85)); solid(34, 8, 5.6, 56.4, 8.3, 25.4)
wall('x', 34, 34.4, 14.4, 25.4, 0, 8.3, [(15.4, 18.8, 0, 3.2)], lo=(PLAT, [(3.4, 'brick', W1), (8.3, 'corrug', W1)], (14.4, 25)), jamb=('metal', (1.2, .8, .4)))
yb = 0
for top, m, t in shb: surf(SHED, m, (34.4, yb, 25), (1, 0, 0), 19, top-yb, t, [(25-18.8, 25-15.4, -yb, 3.2-yb), (25-8.3, 25-6.5, 4-yb, 6.4-yb)]); yb = top
door(PLAT, SHED, 'x', 34.2, 15.4, 18.8, 0, 3.2, 1250)
wall('z', 25, 25.4, 34, 56.4, 0, 8.3, [hw(47)], lo=(SHED, shb, (34.4, 56)), hi=(EXTN, [(8.3, 'corrug', W1)], (40, 56)), jamb=('metal', W1)); window(SHED, EXTN, 'z', 25.2, 47, 1)
wall('x', 56, 56.4, 5.6, 25.4, 0, 8.3, [hw(10.6), hw(19)], lo=(SHED, shb, (6, 25)), hi=(EXTE, [(8.3, 'corrug', W1)], (5.6, 25)), jamb=('metal', W1)); window(SHED, EXTE, 'x', 56.2, 10.6, 1); window(SHED, EXTE, 'x', 56.2, 19, 1)
wall('z', 5.6, 6, 34, 56.4, 0, 8.3, [(38, 41, 0, 2.8)], lo=(YARD, [(3.4, 'brick', W1), (8.3, 'corrug', W1)], (34.4, 56)), hi=(SHED, shb, (34.4, 56)), jamb=('metal', (1.2, .8, .4))); door(YARD, SHED, 'z', 5.8, 38, 41, 0, 2.8, 1000)
floor(SHED, 'steel', 34.4, 6, 49, 8.6, 4, thick=.15, e=0); floor(SHED, 'steel', 34.4, 8.6, 37, 14, 4, thick=.15, e=0); ceil(SHED, 'steel', 34.4, 6, 49, 8.6, 3.85, (.7, .7, .7), e=0); ceil(SHED, 'steel', 34.4, 8.6, 37, 14, 3.85, (.7, .7, .7), e=0)
for a in (((37, 49), 'z', 8.6), ((8.6, 14), 'x', 37), ((34.4, 37), 'z', 14)): (p0, p1), ax, p = a; (surf(SHED, 'metal', (p0, 3.85, p), (0, 0, 1), p1-p0, .15, (1.3, 1., .5)) if ax == 'z' else surf(SHED, 'metal', (p, 3.85, p1), (1, 0, 0), p1-p0, .15, (1.3, 1., .5))); rail(SHED, ax, p-(.05), p0, p1, 4, (1.6, 1.2, .4))
for x, z in ((37, 8.4), (43, 8.4), (48.8, 8.4), (36.8, 13.8)): box(SHED, x-.1, 0, z-.1, x+.1, 3.85, z+.1, 'metal', (1.2, .9, .4), faces='NSEW')
stairs(SHED, 49, 6, 55, 8.2, 0, 4, 'x', -1, 'steel', (1,), 13); rail(SHED, 'x', 48.95, 8.2, 8.6, 4, (1.6, 1.2, .4))
# locomotive x 40..51
lz = 16.2; box(SHED, 40.4, .55, lz-1.2, 51.4, .95, lz+1.2, 'solid', (.62, .13, .10), faces='NSEWTB', grid=None); cyl_ = []
def hcyl(cell, x0, x1, y, z, r, mat, tint, n=10):
    a = [i/n*2*math.pi for i in range(n+1)]; R = []
    for x, u in ((x0, 0), (x1, (x1-x0)*24)):
        R.append([]); 
        for i, q in enumerate(a): R[-1].append(len(verts)); verts.append([cell, np.array((x, y+math.sin(q)*r, z+math.cos(q)*r)), np.array((0, math.sin(q), math.cos(q))), (u, i/n*128), np.array(tint, float), False, 255])
    for i in range(n): tris.extend([(M[mat], R[0][i], R[1][i], R[1][i+1]), (M[mat], R[0][i], R[1][i+1], R[0][i+1])])
    for x, nx in ((x0, -1), (x1, 1)):
        k = len(verts); [verts.append([cell, np.array((x, y+math.sin(q)*r, z+math.cos(q)*r)), np.array((nx, 0, 0)), (16+15*math.cos(q), 16+15*math.sin(q)), np.array(tint)*.8, False, 255]) for q in a[:-1]]; tris.extend((M[mat], k, k+i, k+i+1) for i in range(1, n-1))
hcyl(SHED, 40.6, 47.6, 2.05, lz, 1.02, 'metal', (.75, 1.15, .85), 12); hcyl(SHED, 40.3, 40.62, 2.05, lz, .92, 'solid', (.22, .24, .24), 12)
box(SHED, 47.6, .95, lz-1.3, 51.2, 3.5, lz+1.3, 'metal', (.75, 1.15, .85), faces='NSEW', solid_=False, grid=None); box(SHED, 47.4, 3.5, lz-1.45, 51.5, 3.65, lz+1.45, 'solid', (.2, .22, .22), faces='NSEWTB', solid_=False)
for zz, nz in ((lz-1.31, -1), (lz+1.31, 1)): surf(SHED, 'window', (50.2, 2.3, zz) if nz < 0 else (48.6, 2.3, zz), (0, 0, nz), 1.6, .9, (.8, .75, .7), grid=None, fit=(0, 0, 42, 21), emis=True)
cyl(SHED, 41.5, lz, 2.95, 3.95, .24, 'solid', (.2, .22, .22), 8, True, False, .30); cyl(SHED, 44, lz, 2.95, 3.4, .36, 'solid', (.80, .60, .24), 8, True, False, .22); cyl(SHED, 46, lz, 2.95, 3.35, .30, 'solid', (.80, .60, .24), 8, True, False, .2)
for zz, nz in ((lz-1.15, -1), (lz+1.15, 1)):
    for x, r in ((42, .42), (43.6, .62), (45.2, .62), (46.8, .62), (49.6, .42)):
        k = len(verts); [verts.append([SHED, np.array((x+math.cos(i/9*6.283)*r, r+math.sin(i/9*6.283)*r, zz+nz*.12)), np.array((0, 0, nz)), (0, 0), np.array((.72, .15, .12) if i % 2 else (.5, .1, .08)), False, 255]) for i in range(9)]; tris.extend((M['solid'], k, k+i, k+i+1) for i in range(1, 8))
    box(SHED, 43.4, .58, zz+(nz*.13 if nz > 0 else -.2), 47., .70, zz+(.2 if nz > 0 else -.13), 'solid', (.75, .74, .70), faces='NSTB', solid_=False)
solid(40.2, 0, lz-1.3, 51.5, 3.65, lz+1.3); lamps.append((39.6, 2.2, lz, np.array((1., .85, .5)), 6)); glows.append((40.2, 2.75, lz, (1., .85, .5))); cyl(SHED, 40.25, lz, 2.6, 2.95, .16, 'solid', (.85, .7, .3), 6, True, False)
for z in (lz-.75, lz+.68): box(SHED, 34.4, 0, z, 56, .07, z+.08, 'metal', (1.3, 1.1, .95), faces='NST', solid_=False, grid=8)
box(SHED, 40, 0, 23.6, 45.4, .95, 24.9, 'panel', (1.2, 1., .9), top='planks', faces='SEWT'); [box(SHED, 40.4+k*1.0, .95, 24.2, 40.9+k*1.0, 1.25+.12*(k % 3), 24.6, 'solid', [(.7, .2, .15), (.35, .4, .45), (.7, .55, .2)][k % 3], faces='SEWT', solid_=False) for k in range(5)]
crate(SHED, 53.6, 0, 15.4, 1.3); crate(SHED, 53.9, 1.3, 15.6, .9); crate(SHED, 35.0, 0, 21.2, 1.2); crate(SHED, 35.0, 0, 22.6, 1.0); [barrel(SHED, x, z, c) for x, z, c in ((36.8, 24.3, (.5, .9, 1.1)), (37.6, 24.4, (1.4, .6, .35)), (52.8, 9.4, (1.4, .6, .35)), (35, 11.5, (.6, 1.1, .6)), (54.9, 24.3, (.5, .9, 1.1)))]
box(SHED, 51.2, 0, 23.7, 53.4, 2.2, 25, 'metal', (.7, .8, 1.), faces='SEWT', front=('S', 'charger', (0, 0, 64, 64))); 
for x, z in ((40, 11.6), (47, 11.6), (53, 12.5), (40, 20.8), (47, 20.8), (53, 21)): lamp(x, 6.4, z, (.92, .88, .74), 9.5); cyl(SHED, x, z, 6.4, 8, .02, 'solid', (.2, .2, .2), 3, False, False); cyl(SHED, x, z, 6.35, 6.7, .42, 'solid', (.3, .36, .4), 8, True, False, .1)
for x in (39, 45, 51): surf(SHED, 'window', (x+1.6, 7.98, 13.4), (0, -1, 0), 3.2, 5.6, grid=None, fit=(0, 0, 64, 64), emis=True)
wallbuy(6, 1800, SHED, (52.0, 1.8, 6.0) if 0 else (44.2, 1.8, 6.0), (0, 0, 1)); poster(SHED, 3, (56, 1.7, 15), (-1, 0, 0), 1.1); poster(SHED, 3, (34.4, 5.4, 10), (1, 0, 0), 1.0)
box(SHED, 34.4, 4.9, 12.5, 34.62, 6.1, 13.5, 'metal', (1.5, .5, .35), faces='NSETB', solid_=False); POWER = (34.62, 5.5, 13.0)
# ================================================================== YARD
floor(YARD, 'gravel', 34.4, -12, 56, 5.6, 0, (1.05, 1., .95))
wall('z', -12.4, -12, 34, 56.4, 0, 3.4, [hw(43.6)], lo=(EXTSE, fence, (36, 56)), hi=(YARD, fence, (34.4, 56)), jamb=('brick', W1)); window(YARD, EXTSE, 'z', -12.2, 43.6, -1)
wall('x', 56, 56.4, -12.4, 5.6, 0, 3.4, [hw(-6)], lo=(YARD, fence, (-12, 5.6)), hi=(EXTE, fence, (-12, 5.6)), jamb=('brick', W1)); window(YARD, EXTE, 'x', 56.2, -6, 1)
wall('x', 34, 34.4, -12.4, 0, 0, 3.4, hi=(YARD, fence, (-12, 0))); yb = 0
for top, m, t in ((1.2, 'tile', (.8, .95, .9)), (8.3, 'brick', W1)): surf(YARD, m, (34.4, yb, 5.6), (1, 0, 0), 5.6, top-yb, t, [(5.6-3.2, 5.6-1, -yb, 2.7-yb)]); yb = top
box(YARD, 44.4, 0, -5.4, 50.4, 2.6, -2.9, 'corrug', (1.5, .62, .42), top='corrug', faces='NSEWT', grid=GRID); crate(YARD, 42.8, 0, -4.6, 1.2); crate(YARD, 35.1, 0, -11.2, 1.3); crate(YARD, 36.5, 0, -11.4, 1.0); crate(YARD, 35.3, 1.3, -11.0, .9); crate(YARD, 54.2, 0, 3.9, 1.2)
cyl(YARD, 52.6, -9.6, 1.6, 5.2, 1.5, 'metal', (1.0, .95, .9), 10, True, False); [box(YARD, x-.12, 0, z-.12, x+.12, 1.6, z+.12, 'metal', (.8, .8, .8), faces='NSEW') for x in (51.6, 53.6) for z in (-10.6, -8.6)]; solid(51.1, 1.6, -11.1, 54.1, 5.2, -8.1)
box(YARD, 36, 0, -3.6, 38.6, 1.4, -2.2, 'metal', (1.5, 1.1, .4), faces='NSEWT'); cyl(YARD, 37.9, -2.9, 1.4, 2.3, .1, 'solid', (.25, .25, .25), 6, True, False); [barrel(YARD, x, z, c) for x, z, c in ((39.1, -3.4, (1.4, .6, .35)), (39.3, -2.6, (1.4, .6, .35)), (55.2, -11.3, (.5, .9, 1.1)), (51.2, -3.2, (.6, 1.1, .6)))]
for x, z in ((41, -9.8), (52.4, 1.0)): cyl(YARD, x, z, 0, 4.6, .08, 'metal', (.6, .7, .7), 5, False); box(YARD, x-.25, 4.5, z-.25, x+.25, 4.75, z+.25, 'solid', (1., .95, .8), solid_=False, faces='NSEWTB', emis=True); lamp(x, 4.45, z, (1., .82, .5), 8)
surf(YARD, 'sign', (52, 4.6, 5.58), (0, 0, -1), 4, 2, grid=None, fit=(.5, .5, 63.5, 31.5)); perk(0, YARD, 47.6, 5.2, (0, 0, -1)); mbox(YARD, 47.2, -11.5, 0, (0, 0, 1)); poster(YARD, 3, (36.6, 1.7, 5.6), (0, 0, -1), 1.0)
kx = (32.0, 13.62)       # Twin Tap upstairs
def perkup():
    x, z = kx; box(OFFICE, x-.5, 4, z-.36, x+.5, 6.1, z+.36, 'metal', (1.5, 1.0, .25), front=('S', 'perk2', (.5, .5, 31.5, 63.5))); perks.append((2, OFFICE, x, z-.75, x, z-.38, (0, 0, -1)))
perkup()
# ================================================================== outside: only ever seen through the boarded gaps
HB = [(3.6, 'hedge', (1.25, 1.2, 1.1))]
for c, g in ((EXTW, 'grass'), (EXTS, 'gravel'), (EXTE, 'gravel'), (EXTN, 'grass'), (EXTSE, 'grass')):
    n_, x0, y0, z0, x1, y1, z1, _ = CELLS[c]; floor(c, g, x0, z0, x1, z1, 0, grid=4, e=0)
    for f, (o, n, l) in dict(W=((x0, 0, z1), (1, 0, 0), z1-z0), E=((x1, 0, z0), (-1, 0, 0), z1-z0), S=((x0, 0, z0), (0, 0, 1), x1-x0), N=((x1, 0, z1), (0, 0, -1), x1-x0)).items():
        if f in {EXTW: 'WNS', EXTS: 'WSE', EXTE: 'ENS', EXTN: 'WEN', EXTSE: 'WES'}[c]:
            surf(c, 'hedge', o, n, l, 3.8, (1.3, 1.22, 1.1), grid=4, scale=(16, 8.3)); solid(*{'W': (x0-.3, 0, z0, x0, 4, z1), 'E': (x1, 0, z0, x1+.3, 4, z1), 'S': (x0, 0, z0-.3, x1, 4, z0), 'N': (x0, 0, z1, x1, 4, z1+.3)}[f])
box(EXTS, 12.4, .25, -6.6, 16.4, .95, -4.9, 'solid', (.35, .5, .55), faces='NSEWT'); box(EXTS, 13.3, .95, -6.5, 15.4, 1.5, -5.0, 'solid', (.22, .26, .3), faces='NSEWT', solid_=False)
crate(EXTE, 61, 0, 13, 1.3); crate(EXTE, 60.6, 0, -8, 1.2); cyl(EXTS, 3, -6.4, 0, 5, .09, 'metal', (.6, .6, .6), 5, False)
risers = [(PLAT, 29, 21.4), (PLAT, 2.2, 23.6), (PLAT, 20, 24.2), (YARD, 40.6, -7.2), (YARD, 53, -1.2), (YARD, 47.2, -.6), (SHED, 38.4, 19.8), (YARD, 41.4, 2.2), (PLAT, 32, 20.4)]

# ------------------------------------------------------------------ light
S_ = np.array([s[:6] for s in solids if s[7] < 0]); LO, HI = S_[:, :3], S_[:, 3:]
def blocked(P, D, L):
    """segments from P along unit D of length L, against every solid; ignores a solid the point sits on"""
    out = np.zeros(len(P), bool)
    for s in range(0, len(P), 4000):
        p, d, l = P[s:s+4000], D[s:s+4000], L[s:s+4000]; inv = 1/np.where(np.abs(d) < 1e-6, 1e-6, d); t0 = (LO[None]-p[:, None])*inv[:, None]; t1 = (HI[None]-p[:, None])*inv[:, None]
        a = np.minimum(t0, t1).max(2); b = np.maximum(t0, t1).min(2); out[s:s+4000] = ((b > np.maximum(a, 0)+1e-4) & (a < l[:, None])).any(1)
    return out
def light(P, N, C, soft=True):
    """P, N (n,3); C cell -> rgb"""
    n = len(P); P = P+N*.06; col = np.zeros((n, 3)); rng = np.random.default_rng(1); sky = np.array([CELLS[c][7] for c in C], bool)
    g = [(math.sqrt(1-((i+.5)/20)**2)*math.cos(i*2.39996), (i+.5)/20, math.sqrt(1-((i+.5)/20)**2)*math.sin(i*2.39996)) for i in range(20)]; vis = np.zeros(n); wsum = np.zeros(n); near = np.zeros(n)
    for q in g:          # hemisphere: how open it is
        d = np.array(q); d = np.where((N@d)[:, None] < 0, -d, d) if False else np.tile(d, (n, 1)); d = d-2*np.minimum(0, (d*N).sum(1))[:, None]*N; w = (d*N).sum(1)+.15; L = np.where(sky, 30., 2.6); b = blocked(P, d, L); vis += w*~b*np.where(sky, np.clip(d[:, 1]*1.4+.25, .15, 1), 1); wsum += w
    vis /= wsum; amb = np.array([INAMB.get(c, SKYC) for c in C]); col = amb*(.42+.72*vis)[:, None]
    k = 5 if soft else 1
    for j in range(k):
        o = rng.uniform(-.45, .45, (n, 3))*(j > 0); o -= (o*N).sum(1)[:, None]*N; d = np.tile(SUN, (n, 1)); lit = ~blocked(P+o+N*.02, d, np.full(n, 60.)); ndl = np.clip(N@SUN*1.15+.08, 0, 1); 
        ins = np.array([c < EXTW and not CELLS[c][7] for c in C]); col += SUNC*(ndl*lit*np.where(ins, .9, 1.)/k)[:, None]
    for x, y, z, c, r in lamps:
        v = np.array((x, y-.1, z))-P; dist = np.linalg.norm(v, axis=1); near = dist < r
        if not near.any(): continue
        i = np.where(near)[0]; d = v[i]/dist[i, None]; ndl = np.clip((d*N[i]).sum(1)*.8+.2, 0, 1); i2 = i; b = blocked(P[i], d, dist[i]-.35); col[i2] += c*(ndl*(1-dist[i]/r)**1.25*~b*.95)[:, None]
    return col
V = verts; P = np.array([v[1] for v in V]); N = np.array([v[2] for v in V]); C = np.array([v[0] for v in V]); col = light(P, N, C); tint = np.array([v[4] for v in V]); em = np.array([v[5] for v in V])
rgb = np.where(em[:, None], np.minimum(tint, 1), 1-np.exp(-1.55*col*tint))       # soft shoulder instead of clipping
rgb = np.clip(rgb*np.where(em, 1, 1.06)[:, None], 0, 1)

# ------------------------------------------------------------------ mesh: cell -> chunk -> material and facing
# Flat parts that all face one way are kept apart with the plane nearest their front, so the game can skip those it sees the back of.
CX, CZ = 5.8, 5.0
def facing(q):
    q = q/np.linalg.norm(q); i = int(np.argmax(abs(q))); return i*2+(q[i] < 0) if abs(q[i]) > .999 else 6
chunks = {}
for m, a, b, c in tris:
    p = [P[i] for i in (a, b, c)]; q = np.cross(p[1]-p[0], p[2]-p[0])
    if np.linalg.norm(q) < 1e-7: continue
    if q@(N[a]+N[b]+N[c]) < 0: b, c = c, b
    cell = V[a][0]; ce = (p[0]+p[1]+p[2])/3; X = CELLS[cell]; key = (cell, int((ce[0]-X[1])//CX), int((ce[2]-X[3])//CZ)); pt = chunks.setdefault(key, {}).setdefault((m, 6 if m == M['solid'] else facing(np.cross(P[b]-P[a], P[c]-P[a]))), Part(m)); smooth = m == M['solid']
    pt.tri(*[pt.v(P[i]*U, V[i][3], [*(rgb[i]*255), 255], (0, 1, 0)) for i in (a, b, c)])
blob = Blob(); ct, pt_, pf = [], [], []
for key in sorted(chunks):
    allv = np.array([v[:3] for p in chunks[key].values() for v in p.verts]); first = len(pt_)
    for m in sorted(chunks[key]):
        pt_.append(blob.part(chunks[key][m])); f = m[1]; w = [v[f//2] for v in chunks[key][m].verts] if f < 6 else [0]; pf.append((f, round(max(w) if f & 1 else min(w))))
    ct.append((key[0], first, len(pt_)-first, *allv.min(0), *allv.max(0)))

# ------------------------------------------------------------------ walking grid, half a metre
FL = [(s, None) for s in solids if s[6]]; NS = .5; nodes = {}; SA = np.array([s[:6] for s in solids if not s[6] and s[7] < 0]); SW = np.array([s[:6] for s in solids if s[6]]); DS = [(i, s) for i, s in enumerate(solids) if s[7] >= 0]
def ramp_y(r, x, z): x0, z0, x1, z1, y0, y1, ax, up = r; t = (x-x0)/(x1-x0) if ax == 'x' else (z-z0)/(z1-z0); return y0+(y1-y0)*(t if up > 0 else 1-t)
def cell_at(x, y, z):
    best, bd = -1, 9
    for i, (nm, x0, y0, z0, x1, y1, z1, sk) in enumerate(CELLS):
        d = max(x0-x, x-x1, z0-z, z-z1, y0-.5-y, y-y1, 0)
        if d < bd: best, bd = i, d
    return best if bd < .3 else -1
for ix in range(int(-7/NS), int(63/NS)+1):
    for iz in range(int(-19/NS), int(32/NS)+1):
        x, z = ix*NS+.25, iz*NS+.25; ys = set()
        for s, _ in FL:
            if s[0] < x < s[3] and s[2] < z < s[5]: ys.add(round(s[4], 3))
        for r in ramps:
            if r[0] < x < r[2] and r[1] < z < r[3]: ys.add(round(ramp_y(r, x, z), 3))
        for y in sorted(ys):
            R = .27; hit = (SA[:, 0]-R < x) & (SA[:, 3]+R > x) & (SA[:, 2]-R < z) & (SA[:, 5]+R > z) & (SA[:, 1] < y+1.65) & (SA[:, 4] > y+.36)
            h2 = (SW[:, 0] < x) & (SW[:, 3] > x) & (SW[:, 2] < z) & (SW[:, 5] > z) & (SW[:, 1] < y+1.65) & (SW[:, 4] > y+.36); c = cell_at(x, y, z)
            if hit.any() or h2.any() or c < 0 or any(y+.02 < q < y+1.6 for q in ys): continue
            dn = 0
            for i, s in DS:
                if s[0]-.3 < x < s[3]+.3 and s[2]-.3 < z < s[5]+.3 and s[1] < y+1 and s[4] > y+.3: dn = s[7]+1
            nodes[(ix, iz, y)] = [c, dn]
keys = sorted(nodes); idx = {k: i for i, k in enumerate(keys)}; col_ = {}
for k in keys: col_.setdefault(k[:2], []).append(k)
def link(k, dx, dz):
    o = [q for q in col_.get((k[0]+dx, k[1]+dz), []) if abs(q[2]-k[2]) < .42]; return idx[min(o, key=lambda q: abs(q[2]-k[2]))] if o else -1
nb = [[link(k, dx, dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))] for k in keys]
def nearest(x, y, z, cell=None): return min((i for i, k in enumerate(keys) if cell is None or nodes[k][0] == cell), key=lambda i: (keys[i][0]*NS+.25-x)**2+(keys[i][1]*NS+.25-z)**2+4*(keys[i][2]-y)**2)
wn = []
for ins, out, ax, p, a, sg in windows:
    m = a+.85; f = lambda o: (p+o, 0, m) if ax == 'x' else (m, 0, p+o); wn.append((nearest(*f(-sg*.75), ins), nearest(*f(sg*.75), out)))
lp = np.array([(k[0]*NS+.25, k[2]+1.0, k[1]*NS+.25) for k in keys]); lc = np.array([max(0, nodes[k][0]) for k in keys]); L1 = light(lp, np.tile((0, 1., 0), (len(keys), 1)), lc, False)*.6+light(lp, np.tile(-SUN*(1, 0, 1)/np.linalg.norm(SUN*(1, 0, 1)), (len(keys), 1)), lc, False)*.25+light(lp, np.tile(SUN*(1, 0, 1)/np.linalg.norm(SUN*(1, 0, 1)), (len(keys), 1)), lc, False)*.35; L1 = np.clip(1-np.exp(-1.6*L1), .3, 1)
# everything must be reachable from the start with all doors open
seen = {nearest(8, 0, 9)}; st = list(seen); wl = {a: b for a, b in wn}
while st:
    i = st.pop()
    for j in nb[i]+[wl.get(i, -1)]:
        if j >= 0 and j not in seen: seen.add(j); st.append(j)
cnt = {}
for i, k in enumerate(keys): c = nodes[k][0]; a = cnt.setdefault(c, [0, 0]); a[0] += 1; a[1] += i in seen
print('nodes', len(keys), 'reached per cell', {CELLS[c][0]: '%d/%d' % (b, a) for c, (a, b) in sorted(cnt.items())}); bad = [i for i, w in enumerate(wn) if w[1] not in seen]; assert not bad, bad

# ------------------------------------------------------------------ what can be seen from each square (tools/vis.c): walls hide more than half of what the doorways let through
# Every half-metre square the player's eye can be over, including the strip along a wall that has no walking node. Doors count as open.
spots = {}
for (ix, iz, y), (c, _) in nodes.items():
    if c >= EXTW: continue
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1): spots.setdefault((ix+dx, iz+dz), {}).setdefault(round(y*4), []).append((ix, iz, y))
ES = np.array([s[:6] for s in solids if s[7] < 0]); eyes, squares, cand, ray = [], [], [], []
for (ix, iz), lev in sorted(spots.items()):
    near = [k for q in lev.values() for k in q]; todo = sorted({k[2] for k in near if k[:2] == (ix, iz)}) or sorted({k[2] for k in near})
    for y in todo:
        if any(s[0] == ix and s[1] == iz and abs(s[2]-y) < .1 for s in squares[-4:]): continue
        src = [k for k in near if abs(k[2]-y) < .45]; row = len(squares); squares.append((ix, iz, y))
        for a in range(3):
            for b, hh in [(b, hh) for b in range(3) for hh in sorted({1.62, (1.44, 1.62, 1.80)[(a+2*b) % 3]})]:
                e = np.array((ix*NS+a*.25, y+hh, iz*NS+b*.25))
                if ((ES[:, 0]-.2 < e[0]) & (ES[:, 3]+.2 > e[0]) & (ES[:, 2]-.2 < e[2]) & (ES[:, 5]+.2 > e[2]) & (ES[:, 1] < y+1.4) & (ES[:, 4] > y+.5)).any(): continue
                ray += [(len(cand), k[0]*NS+.25, k[2]+1.62, k[1]*NS+.25) for k in src]; cand.append((*e, row))
ray = np.array(ray); i = ray[:, 0].astype(int); d = np.array(cand)[i, :3]-ray[:, 1:]; L = np.linalg.norm(d, axis=1)+1e-6; ok = np.zeros(len(cand), bool); ok[i[~blocked(ray[:, 1:], d/L[:, None], L)]] = True; eyes = [e for e, q in zip(cand, ok) if q]       # in the same room as a place to stand
vt = []; n = 0
for key in sorted(chunks):
    for m in sorted(chunks[key]): p = chunks[key][m]; vt += [(*[v/U for i in t for v in p.verts[i][:3]], n, int(MATS[m[0]] in ('window', 'posters', 'sign'))) for t in p.tris]; n += 1
here = os.path.dirname(os.path.abspath(__file__)); tmp = sys.argv[1]; exe = tmp+'/../vis'
subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', here+'/vis.c', '-o', exe, '-lm'], check=True)
with open(exe+'.in', 'wb') as f: f.write(struct.pack('<4i', len(vt), n, len(eyes), len(squares))); f.write(b''.join(struct.pack('<9f2i', *t) for t in vt)); f.write(b''.join(struct.pack('<3fi', *map(float, e[:3]), e[3]) for e in eyes))
subprocess.run([exe, exe+'.in', exe+'.out'], check=True); rb = (n+31)//32*4; vb = open(exe+'.out', 'rb').read(); rows, rid = {}, []
for i in range(len(squares)): rid.append(rows.setdefault(vb[i*rb:i*rb+rb], len(rows)))
assert len(rows) < 65536; nt = np.array([0]*n); [nt.__setitem__(t[9], nt[t[9]]+1) for t in vt]; bits = np.unpackbits(np.frombuffer(vb, np.uint8).reshape(-1, rb), axis=1, bitorder='little')[:, :n]
print('seen from', len(squares), 'squares,', len(eyes), 'eyes,', len(rows), 'different views, tris in all directions: mean %d max %d of %d' % ((bits*nt).sum(1).mean(), (bits*nt).sum(1).max(), nt.sum()))
out = sys.argv[1]; al = lambda b, n=16: b+b'\0'*(-len(b) % n)
sec = [al(b''.join(struct.pack('>HHH6h2x', *map(int, c)) for c in ct)), al(b''.join(struct.pack('>HHI', *p) for p in pt_)), al(b''.join(struct.pack('>3h4hbB4B', round((k[0]*NS+.25)*32), round(k[2]*32), round((k[1]*NS+.25)*32), *nb[i], nodes[k][0], nodes[k][1], *[int(v*255) for v in L1[i]], 0) for i, k in enumerate(keys))), bytes(blob.data), al(b''.join(struct.pack('>4h', s[0], s[1], round(s[2]*32), r) for s, r in zip(squares, rid))), al(b''.join(rows))]
off = 48; hd = struct.pack('>4s3I', b'MAP1', len(ct), len(pt_), len(keys))
for s in sec: hd += struct.pack('>I', off); off += len(s)
hd += struct.pack('>II', len(squares), rb)
open(out+'/station.map', 'wb').write(hd.ljust(48, b'\0')+b''.join(sec))
tc = {}; 
for k in chunks: tc[k[0]] = tc.get(k[0], 0)+sum(len(p.tris) for p in chunks[k].values())
print('tris', blob.tris, {CELLS[c][0]: t for c, t in tc.items()}, 'solids', len(solids), 'bytes', off)
f1 = lambda v: '%.3gf' % v if '.' in '%.3g' % v or 'e' in '%.3g' % v else '%d' % v
F = lambda *a: '{'+','.join(('%.3ff' % v) if isinstance(v, (float, np.floating)) else str(int(v)) for v in a)+'}'
H = ['// generated by mapgen.py\n', 'enum { '+', '.join('M_'+m.upper() for m in MATS)+', M_COUNT };\n', 'static const char *const MATNAME[] = { '+', '.join('"%s"' % m for m in MATS)+' };\n', '#define MAT_NOMIP { '+', '.join(str(int(m in NOMIP)) for m in MATS)+' }\n',
     'enum { '+', '.join('C_'+c[0] for c in CELLS)+', NCELL };\n', '#define FIRST_EXT %d\n' % EXTW,
     'static const Cell CELL[] = { '+', '.join('{"%s",%s}' % (c[0], F(*[float(v) for v in c[1:7]], c[7])[1:-1]) for c in CELLS)+' };\n',
     'static const struct { int16_t face, at; } PARTF[] = { '+', '.join('{%d,%d}' % f for f in pf)+' };      // which way each part of the map faces: 0-5 = +x -x +y -y +z -z, 6 = mixed\n',
     'static const Solid SOLID[] = {\n  '+',\n  '.join(F(*[float(v) for v in s[:6]], s[7]) for s in solids)+' };\n', '#define NSOLID %d\n' % len(solids),
     'static const Ramp RAMP[] = { '+', '.join(F(*[float(v) for v in r[:6]], r[6] == 'x', r[7]) for r in ramps)+' };\n#define NRAMP %d\n' % len(ramps),
     'static const Portal PORTAL[] = { '+', '.join(F(p[0], p[1], p[2] == 'x', *[float(v) for v in p[3:8]], p[8], p[9]) for p in portals)+' };\n#define NPORTAL %d\n' % len(portals),
     'static const Door DOOR[] = { '+', '.join(F(d[0], d[1], d[2] == 'x', *[float(v) for v in d[3:8]], d[8]) for d in doors)+' };\n#define NDOOR %d\n' % len(doors),
     'static const Window WIN[] = { '+', '.join(F(w[0], w[1], w[2] == 'x', float(w[3]), float(w[4]+.85), w[5], *wn[i]) for i, w in enumerate(windows))+' };\n#define NWIN %d\n' % len(windows),
     'static const WallBuy WALLBUY[] = { '+', '.join(F(w[0], w[1], w[2], *[float(v) for v in w[3]], w[4][0], w[4][2]) for w in wallbuys)+' };\n#define NWALLBUY %d\n' % len(wallbuys),
     'static const PerkSpot PERKSPOT[] = { '+', '.join(F(p[0], p[1], *[float(v) for v in p[2:6]], 4. if p[1] == OFFICE else 0., p[6][0], p[6][2]) for p in sorted(perks))+' };\n#define NPERK %d\n' % len(perks),
     'static const BoxSpot BOXSPOT[] = { '+', '.join(F(b[0], *[float(v) for v in b[1:4]], b[4][0], b[4][2]) for b in boxes)+' };\n#define NBOXSPOT %d\n' % len(boxes),
     'static const Riser RISER[] = { '+', '.join(F(r[0], float(r[1]), float(r[2])) for r in risers)+' };\n#define NRISER %d\n' % len(risers),
     'static const Glow GLOW[] = { '+', '.join(F(cell_at(g[0], max(0, g[1]-.4), g[2]), float(g[0]), float(g[1]), float(g[2]), *[int(255*min(1, v)) for v in g[3]]) for g in glows if g[3] is not None)+' };\n#define NGLOW %d\n' % sum(g[3] is not None for g in glows),
     '#define POWER_POS {{%.2ff, %.2ff, %.2ff}}\n#define CHARGER_POS {{52.3f, 0, 23.2f}}\n#define START_POS {{8.0f, 0, 9.2f}}\n' % POWER, 'static const float SUNDIR[3] = {%.3ff, %.3ff, %.3ff};\n' % tuple(SUN)]
open(sys.argv[2], 'w').writelines(H)

# ------------------------------------------------------------------ loose props, lit at run time
def prop(name, build):
    global verts, tris; verts, tris = [], []; build(); part = {}
    for m, a, b, c in tris:
        p = [verts[i][1] for i in (a, b, c)]; n = verts[a][2]
        if np.cross(p[1]-p[0], p[2]-p[0])@n < 0: b, c = c, b
        q = part.setdefault(m, Part(m)); q.tri(*[q.v(verts[i][1]*256, verts[i][3], [*np.clip(verts[i][4]*255, 0, 255), 255], verts[i][2]) for i in (a, b, c)])
    bl = Blob(); tab = [bl.part(part[m]) for m in sorted(part)]; base = (16+8*len(tab)+15)//16*16; open(f'{out}/{name}.msh', 'wb').write((struct.pack('>4sIII', b'MSH1', len(tab), base, 0)+b''.join(struct.pack('>HHI', *t) for t in tab)).ljust(base, b'\0')+bl.data)
prop('plank', lambda: box(0, -1.0, -.11, -.03, 1.0, .11, .03, 'planks', solid_=False, faces='NSEWTB', scale=(32, 32)))
prop('shutter', lambda: box(0, -.5, 0, -.5, .5, 1, .5, 'shutter', solid_=False, faces='NS', fit=(0, 0, 64, 64)))
def bx(): box(0, -.85, 0, -.35, .85, .62, .35, 'mystery', solid_=False, faces='NSEW', fit=(.5, .5, 63.5, 31.5)); surf(0, 'glowmat', (-.8, .5, -.3), (0, 1, 0), 1.6, .6, (.5, .85, 1.), grid=None)
prop('boxbase', bx); prop('boxlid', lambda: box(0, -.88, 0, 0, .88, .13, .74, 'mystery', (1.1, 1.1, 1.1), solid_=False, faces='NSEWTB', fit=(.5, 8, 63.5, 24)))
def gr(): cyl(0, 0, 0, -.05, .05, .042, 'solid', (.35, .46, .28), 6, True, False, .034); box(0, -.012, .05, -.012, .012, .085, .012, 'solid', (.75, .72, .6), solid_=False)
prop('grenade', gr); prop('lever', lambda: (box(0, -.03, -.03, 0, .03, .03, .32, 'solid', (.8, .78, .74), solid_=False, faces='EWTBN'), box(0, -.12, -.04, .30, .12, .04, .38, 'solid', (.95, .2, .12), solid_=False, faces='EWTBNS')))
def gib(): cyl(0, 0, 0, -.05, .05, .05, 'solid', (.62, .12, .10), 5, True, False, .03)
prop('gib', gib)
# targets for the shooting range: flat plates facing +z, their stands behind them
def flat(pts, z, tint, back=None):
    for s, t in ((1, tint), (-1, back)):
        if t is None: continue
        k = len(verts); [verts.append([0, np.array((x, y, z)), np.array((0, 0, s)), (0, 0), np.array(t, float), False, 255]) for x, y in pts]; tris.extend((M['solid'], k, k+i, k+i+1) for i in range(1, len(pts)-1))
def circ(r, y, n=12, sx=1.): return [(math.cos((i+.5)/n*2*math.pi)*r*sx, y+math.sin((i+.5)/n*2*math.pi)*r) for i in range(n)]
WHT, RED, DRK = (.98, .95, .88), (.95, .16, .10), (.34, .30, .28)
def stand(h): box(0, -.04, 0, -.10, .04, h, -.04, 'solid', (.30, .31, .34), solid_=False, faces='NSEW'); box(0, -.28, 0, -.22, .28, .05, .10, 'solid', (.30, .31, .34), solid_=False, faces='NSEWT')
def disc(): flat(circ(.44, 1.25), 0, RED, DRK); flat(circ(.32, 1.25), .03, WHT); flat(circ(.17, 1.25, 10), .06, RED); stand(.95)
def clay(a, b): return lambda: (flat(circ(.34, 0, 10), 0, a, a), flat(circ(.19, 0, 8), .03, b), flat(circ(.19, 0, 8), -.03, a, b))
def board():
    S, D = (.42, .56, .36), (.27, .27, .36); flat([(-.24, 0), (.24, 0), (.28, .85), (-.28, .85)], 0, D, DRK); flat([(-.28, .85), (.28, .85), (.36, 1.42), (-.36, 1.42)], 0, (.46, .34, .28), DRK)
    for s in (-1, 1): q = [(s*.34, 1.40), (s*.36, 1.18), (s*.66, 1.50), (s*.58, 1.66)]; flat(q if s < 0 else q[::-1], 0, S, DRK)
    flat(circ(.20, 1.63, 10, .9), .02, S, DRK); [flat([(s*.085+x, y) for x, y in circ(.045, 1.67, 6)], .05, (1., .78, .12)) for s in (-1, 1)]; flat([(-.09, 1.52), (.09, 1.52), (.09, 1.56), (-.09, 1.56)], .05, (.25, .08, .08)); flat(circ(.17, 1.12, 10), .03, WHT); flat(circ(.085, 1.12, 8), .06, RED); stand(.4)
def staff():
    B, K = (.16, .42, .95), (.95, .74, .58); flat([(-.22, 0), (.22, 0), (.25, .80), (-.25, .80)], 0, (.14, .18, .36), DRK); flat([(-.25, .80), (.25, .80), (.34, 1.42), (-.34, 1.42)], 0, B, DRK)
    for s in (-1, 1): q = [(s*.34, 1.42), (s*.30, 1.24), (s*.52, 1.50), (s*.50, 1.88), (s*.38, 1.88), (s*.38, 1.52)]; flat([q[0], q[1], q[2], q[5]] if s < 0 else [q[0], q[1], q[2], q[5]][::-1], 0, B, DRK); flat([q[5], q[2], q[3], q[4]] if s < 0 else [q[5], q[2], q[3], q[4]][::-1], 0, K, DRK)
    flat(circ(.19, 1.63, 10, .9), .02, K, DRK); flat([(-.20, 1.70), (.20, 1.70), (.16, 1.86), (-.16, 1.86)], .05, (.10, .24, .62)); flat([(-.20, 1.06), (.20, 1.06), (.20, 1.18), (-.20, 1.18)], .03, WHT); flat([(-.06, .92), (.06, .92), (.06, 1.32), (-.06, 1.32)], .045, WHT); stand(.4)
prop('tdisc', disc); prop('tclay', clay((1., .46, .10), (1., .80, .40))); prop('tgold', clay((1., .84, .14), (1., 1., .72))); prop('tboard', board); prop('tstaff', staff)
def bench(): box(0, -3.5, .80, -.26, 3.5, .88, .26, 'planks', (1.1, 1., .9), solid_=False, faces='NSEWT', grid=1.8); [box(0, x-.05, 0, -.2, x+.05, .8, .2, 'solid', (.4, .3, .22), solid_=False, faces='NSEW') for x in (-3.3, -1.1, 1.1, 3.3)]; [box(0, x, .88, -.12, x+.3, 1.02, .08, 'solid', c, solid_=False, faces='NSEWT') for x, c in ((-2.9, (.30, .42, .26)), (2.5, (.30, .42, .26)), (2.1, (.62, .50, .24)))]
prop('tbench', bench)
# ------------------------------------------------------------------ the night express: twenty-metre stretches of line (z 0..20), the wagon and the coach ahead of it
def cone(x, z, y0, y1, r, mat, tint, n=6):
    a = [i/n*2*math.pi for i in range(n+1)]; k = len(verts)
    for i, q in enumerate(a): N_ = np.array((math.sin(q), .5, math.cos(q)))/1.12; verts.append([0, np.array((x+math.sin(q)*r, y0, z+math.cos(q)*r)), N_, (i/n*64, 0), np.array(tint, float)*.75, False, 255]); verts.append([0, np.array((x, y1, z)), N_, ((i+.5)/n*64, (y1-y0)*16), np.array(tint, float), False, 255])
    for i in range(n): tris.append((M[mat], k+2*i, k+2*i+2, k+2*i+1))
def rtrack():
    for x0, x1, m, t in ((-30, -3, 'grass', (1., .95, .85)), (3, 30, 'grass', (1., .95, .85)), (-3, 3, 'gravel', (.95, .9, .86))): surf(0, m, (x0, .0 if m == 'grass' else .03, 0), (0, 1, 0), x1-x0, 20, t, grid=6.7 if m == 'grass' else 5, scale=(16, 16))
    for i in range(20): z = .25+i; surf(0, 'planks', (-1.25, .09, z), (0, 1, 0), 2.5, .30, (.55, .47, .42), grid=None, fit=(0, 0, 64, 12))
    for x in (-.75, .75): [surf(0, 'solid', (x-.04, .20, z), (0, 1, 0), .08, 10, (.62, .62, .68), grid=None) for z in (0, 10)]; [surf(0, 'solid', (x+s*.04, .05, 10*k if s < 0 else 10*k+10), (s, 0, 0), 10, .15, (.34, .24, .20), grid=None) for s in (-1, 1) for k in (0, 1)]
def tree(x, z, h, t=1.): box(0, x-.16, 0, z-.16, x+.16, h*.3, z+.16, 'solid', (.36, .25, .18), solid_=False, faces='NSEW'); cone(x, z, h*.22, h*.72, h*.26, 'hedge', (1.2*t, 1.25*t, .95*t)); cone(x, z, h*.50, h, h*.19, 'hedge', (1.4*t, 1.4*t, 1.05*t))
def pole(x, z): box(0, x-.09, 0, z-.09, x+.09, 6.2, z+.09, 'solid', (.38, .28, .22), solid_=False, faces='NSEW'); box(0, x-.8, 5.5, z-.06, x+.8, 5.65, z+.06, 'solid', (.38, .28, .22), solid_=False, faces='NSTB')
def rwood(): [tree(*q) for q in ((-7, 2, 6.5), (-11, 7, 8, .9), (-6.5, 11.5, 5.5), (-10, 16, 7.5), (7.5, 4, 7), (12, 9, 8.5, .9), (7, 14, 6), (11, 18.5, 7))]
def fence(x, t): [box(0, x-.05, 0, z, x+.05, 1.15, z+.1, 'solid', t, solid_=False, faces='NSEW') for z in np.arange(0, 20, 2.5)]; [(surf(0, 'solid', (x+s*.02, y, 0 if s < 0 else 20), (s, 0, 0), 20, .09, t, grid=None)) for y in (.45, .9) for s in (-1, 1)]
def rfield(): fence(-5.5, (.62, .50, .38)); fence(5.5, (.62, .50, .38)); pole(-4.6, 6); [cyl(0, x, z, 0, 1.3, .8, 'solid', (.92, .70, .34), 8, True, False) for x, z in ((-12, 5), (-15, 14), (11, 9), (16, 16))]; tree(14, 3, 6)
def house(x, z, s, t):
    w, d, h = 5, 6, 3.4; box(0, x-w/2, 0, z-d/2, x+w/2, h, z+d/2, 'brick', t, solid_=False, faces='NSEW', grid=6); k = len(verts); R = (.42, .24, .22)
    for q in (-1, 1): flatq([(x-w/2-.3, h-.1, z+q*(d/2+.3)), (x+w/2+.3, h-.1, z+q*(d/2+.3)), (x+w/2+.3, h+2.1, z), (x-w/2-.3, h+2.1, z)], (0, .7, q*.7), R)
    for q in (-1, 1): flatq([(x+q*w/2, h, z-d/2), (x+q*w/2, h, z+d/2), (x+q*w/2, h+1.9, z)], (q, 0, 0), (.80, .40, .28))
    for zz in (z-1.6, z+1.6): surf(0, 'solid', (x-s*(w/2+.04), 1.1, zz-.5*(1 if s > 0 else -1)), (-s, 0, 0), 1, 1.2, (1., .80, .42), grid=None, emis=True)
def flatq(p, n, t): k = len(verts); verts.extend([0, np.array(q, float), np.array(n, float), (0, 0), np.array(t, float), False, 255] for q in p); tris.extend((M['solid'], k, k+i, k+i+1) for i in range(1, len(p)-1))
def rhouse(): house(-10, 6, -1, (1.1, 1., .95)); house(11, 13, 1, (1., 1., 1.05)); pole(-4.6, 15); tree(-8, 15, 6); tree(8, 4, 5.5); fence(5.5, (.85, .82, .76))
def rhedge(): [box(0, s*5.2-.5, 0, 0, s*5.2+.5, 1.5, 20, 'hedge', (1.3, 1.25, 1.05), solid_=False, faces='EWT', grid=7, scale=(16, 16)) for s in (-1, 1)]; pole(-4.3, 10); tree(-9, 4, 7); tree(10, 13, 7.5); tree(13, 5, 6)
def rtun():
    A = [(-4, 0), (-4, 3.4), (-2.6, 5.4), (2.6, 5.4), (4, 3.4), (4, 0)]
    for (x0, y0), (x1, y1) in zip(A, A[1:]):
        n = np.array((y1-y0, -(x1-x0), 0.)); n = n/np.linalg.norm(n); L = math.hypot(x1-x0, y1-y0)
        for z in (0, 5, 10, 15): k = len(verts); verts.extend([0, np.array(p, float), n, uv, np.array((1.1, 1., .95)), False, 255] for p, uv in (((x0, y0, z), (0, 0)), ((x0, y0, z+5), (160, 0)), ((x1, y1, z+5), (160, L*32)), ((x1, y1, z), (0, L*32)))); tris.extend([(M['brick'], k, k+1, k+2), (M['brick'], k, k+2, k+3)])
    for z in (4, 14): [surf(0, 'solid', (s*3.94, 2.9, z if s > 0 else z+.9), (-s, 0, 0), .9, .28, (1., .90, .58), grid=None, emis=True) for s in (-1, 1)]
def rport(): [surf(0, 'brick', (x, y, 0), (0, 0, 1), w, h, (1., .92, .88), grid=6) for x, y, w, h in ((-16, 0, 12, 9), (4, 0, 12, 9), (-4, 5.4, 8, 3.6))]
def rplat():
    surf(0, 'concrete', (2.75, 1, 0), (0, 1, 0), 4.5, 20, (1.1, 1.05, 1.), grid=5); surf(0, 'solid', (2.7, 1.01, 0), (0, 1, 0), .18, 20, (.98, .95, .85), grid=None); surf(0, 'brick', (2.7, 0, 0), (-1, 0, 0), 20, 1, (.9, .8, .75), grid=10); surf(0, 'brick', (7.2, 1, 0), (-1, 0, 0), 20, 3, (1.1, 1., .95), grid=6.7); box(0, 4.6, 3.9, 0, 7.4, 4.05, 20, 'corrug', (1., 1., .95), solid_=False, faces='WBT', grid=10)
    for z in (3, 10, 17): box(0, 4.75, 1, z-.08, 4.91, 3.9, z+.08, 'solid', (.20, .42, .36), solid_=False, faces='NSEW'); surf(0, 'solid', (4.6, 3.6, z-.5), (-1, 0, 0), 1, .25, (1., .92, .62), grid=None, emis=True)
    surf(0, 'posters', (7.15, 1.7, 5), (-1, 0, 0), 2, 1.5, grid=None, fit=(0, 0, 32, 32)); tree(-9, 5, 7); tree(-7, 14, 6)
def rwagon():
    Y = 1.25; surf(0, 'planks', (-1.5, Y, -4.5), (0, 1, 0), 3, 9, (1.05, .95, .85), grid=3); box(0, -1.5, Y-.28, -4.5, 1.5, Y, 4.5, 'solid', (.30, .18, .15), solid_=False, faces='NSEW')
    for s in (-1, 1): box(0, s*1.5-.05, Y, -4.5, s*1.5+.05, Y+.38, 4.5, 'solid', (.52, .20, .15), solid_=False, faces='EWTNS'); [box(0, s*1.5-.08, Y, z-.06, s*1.5+.08, Y+.5, z+.06, 'solid', (.26, .26, .30), solid_=False, faces='NSEWT') for z in (-4.44, -1.5, 1.5, 4.44)]; cyl(0, s*.9, -4.7, .95, 1.10, .20, 'solid', (.30, .30, .34), 6, True, False)
    for x0, x1 in ((-1.5, -.45), (.45, 1.5)): box(0, x0, Y, -4.55, x1, Y+.38, -4.45, 'solid', (.52, .20, .15), solid_=False, faces='NST')
    for x, z, h in ((-1.05, 4.0, .8), (1.0, 4.05, .7)): box(0, x-.4, Y, z-.4, x+.4, Y+h, z+.4, 'crate', (1.1, 1., .9), top='crate', solid_=False, faces='NSEWT', grid=None, fit=(0, 0, 64, 64))
    box(0, -.2, .75, 4.5, .2, .95, 5.5, 'solid', (.25, .25, .28), solid_=False, faces='EWTB')
def rcoach():
    for z in range(6): [surf(0, 'train', (s*1.5, .9, 5.4+z*3 if s < 0 else 8.4+z*3), (s, 0, 0), 3, 2.9, grid=None, fit=(0, 0, 64, 64)) for s in (-1, 1)]
    surf(0, 'train', (1.5, .9, 5.4), (0, 0, -1), 3, 2.9, grid=None, fit=(0, 0, 64, 64)); surf(0, 'metal', (-1.55, 3.8, 5.3), (0, 1, 0), 3.1, 18, (.9, .9, .95), grid=6); box(0, -1.1, 3.8, 5.6, 1.1, 4.1, 23, 'metal', (1.05, 1., 1.), solid_=False, faces='SEWT', grid=6); box(0, -1.45, .5, 5.5, 1.45, .9, 23, 'solid', (.20, .20, .24), solid_=False, faces='SEW')
def rdrum(): cyl(0, 0, 0, 0, .92, .32, 'solid', (.92, .16, .10), 8, True, False); [cyl(0, 0, 0, y, y+.14, .335, 'solid', (1., .82, .16), 8, False, False) for y in (.40,)]
def rbag(): box(0, -.05, 0, -.05, .05, 3.3, .05, 'solid', (.32, .32, .36), solid_=False, faces='NSEW'); box(0, -.05, 3.2, -.05, .05, 3.3, .6, 'solid', (.32, .32, .36), solid_=False, faces='NSEWTB'); cyl(0, 0, .38, 2.1, 2.85, .34, 'solid', (.96, .90, .74), 8, True, False, .22); cyl(0, 0, .38, 2.36, 2.56, .35, 'solid', (.16, .46, .92), 8, False, False); cyl(0, 0, .38, 2.85, 3.2, .05, 'solid', (.5, .4, .3), 5, False, False)
for n, f in dict(rtrack=rtrack, rwood=rwood, rfield=rfield, rhouse=rhouse, rhedge=rhedge, rtun=rtun, rport=rport, rplat=rplat, rwagon=rwagon, rcoach=rcoach, rdrum=rdrum, rbag=rbag).items(): prop(n, f)
if len(sys.argv) > 3:
    from PIL import Image, ImageDraw
    k = 14; im = Image.new('RGB', (70*k*2, 51*k), (30, 30, 36)); d = ImageDraw.Draw(im)
    for i, q in enumerate(keys): x, z, y = q[0]*NS, q[1]*NS, q[2]; o = 0 if y < 2 else 70*k; c = tuple(int(v*255) for v in L1[i]); c = c if i in seen else (255, 0, 255); c = (90, 90, 255) if nodes[q][1] else c; d.rectangle(((x+7)*k+o, (32-z-.5)*k, (x+7.5)*k+o-1, (32-z)*k-1), fill=c)
    im.save(sys.argv[3])
