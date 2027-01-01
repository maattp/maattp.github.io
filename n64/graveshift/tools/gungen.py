#!/usr/bin/env python3
"""Twelve guns with first-person arms, built from bevelled extrusions. z forward, y up, x right, metres, origin at the trigger.

  gungen.py OUTDIR OUT.h     OUTDIR gets gunN.msh and iconN.i4.png (side outline, for the wall chalk)"""
import math, os, re, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from meshlib import Part, Blob
U = 1024.0
METAL, MATTE, GLOW = 0, 1, 2
BODY, MAG, SLIDE, RARM, LARM, NGROUP = 0, 1, 2, 3, 4, 5
GUN = (74, 78, 86); DARK = (46, 48, 54); STEEL = (132, 136, 142); WOOD = (146, 88, 46); WOOD2 = (110, 62, 32); TAN = (168, 142, 98); GREEN = (84, 98, 62); GLOVE = (92, 70, 50); SLEEVE = (58, 74, 104); BLACK = (30, 31, 36); BRASS = (206, 160, 74)

class Gun:
    def __init__(s): s.parts = {}; s.sil = []; s.col = []; s.g = BODY; s.m = METAL; s.xf = None
    def P(s): return s.parts.setdefault((s.g, s.m), Part(s.g*4+s.m))
    def vert(s, p, n, c, k=1.):
        p, n = np.array(p, float), np.array(n, float)
        if s.xf: R, t, mir = s.xf; p, n = p*(mir, 1, 1), n*(mir, 1, 1); p, n = R@p+t, R@n
        return s.P().v(p*U*np.array((-1, 1, 1)), (0, 0), [v*k for v in c]+[255], n*np.array((-1, 1, 1)))    # game space is left-handed about x
    def tri(s, a, b, c):
        V = s.P().verts; p = [np.array(V[i][:3], float) for i in (a, b, c)]; n = np.cross(p[1]-p[0], p[2]-p[0]); m = sum(unpack(V[i][9]) for i in (a, b, c))
        if n@m < 0: b, c = c, b                 # the vertex normals say which side is out
        s.P().tri(a, b, c)
    def ext(s, prof, w, col, b=.003, x=0., smooth=50, shade=.72, sil=True):
        """Extrude a side outline [(z, y)...] (counter-clockwise seen from the right, +x) to width w with chamfered edges."""
        q = np.array(prof, float); n = len(q); area = sum(q[i][0]*q[(i+1) % n][1]-q[(i+1) % n][0]*q[i][1] for i in range(n))
        if area < 0: q = q[::-1]
        if sil and s.g not in (RARM, LARM): s.sil.append(q); s.col.append(col)
        e = np.roll(q, -1, 0)-q; e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9); on = np.stack([e[:, 1], -e[:, 0]], 1)
        y0, y1 = q[:, 1].min(), q[:, 1].max(); sh = lambda y: shade+(1-shade)*(y-y0)/max(1e-6, y1-y0)
        ins = np.empty_like(q)
        for i in range(n): a, c = on[i-1], on[i]; k = max(.35, 1+a@c); ins[i] = q[i]-(a+c)/k*b
        if b < .0025: ins = q
        for sx in (-1, 1):
            f = [s.vert((x+sx*w/2, p[1], p[0]), (sx, 0, 0), col, sh(p[1])) for p in ins]
            for t in ears(ins): s.tri(*([f[i] for i in t] if sx < 0 else [f[i] for i in t[::-1]]))
            for i in range(n if b >= .0025 else 0):
                j = (i+1) % n; nn = (0, on[i][1], on[i][0]); r = [s.vert((x+sx*(w/2-b), p[1], p[0]), nn, col, sh(p[1])) for p in (q[i], q[j])]
                a, c, d, g = f[i], f[j], r[1], r[0]
                for t in ((a, c, d), (a, d, g)): s.tri(*(t if sx > 0 else t[::-1]))
        for i in range(n):
            j = (i+1) % n; nn = (0, on[i][1], on[i][0]); v = [s.vert((x+sx*(w/2-(b if b >= .0025 else 0)), p[1], p[0]), nn, col, sh(p[1])) for sx, p in ((-1, q[i]), (1, q[i]), (1, q[j]), (-1, q[j]))]
            s.tri(v[0], v[2], v[1]); s.tri(v[0], v[3], v[2])
    def box(s, z0, z1, y0, y1, w, col, b=.003, x=0., **k): s.ext([(z0, y0), (z1, y0), (z1, y1), (z0, y1)], w, col, b if min(z1-z0, y1-y0, w) > .013 else 0, x, **k)
    def cyl(s, z0, z1, y, r, col, n=8, x=0., r1=None, cap=True, bore=False, sil=True):
        r1 = r if r1 is None else r1
        if sil and s.g not in (RARM, LARM): s.sil.append(np.array([(z0, y-r), (z1, y-r1), (z1, y+r1), (z0, y+r)])); s.col.append(col)
        A = [2*math.pi*(i+.5)/n for i in range(n)]; f = lambda z, rr, k=1.: [s.vert((x+math.cos(a)*rr, y+math.sin(a)*rr, z), (math.cos(a), math.sin(a), 0), col, k*(.8+.2*math.sin(a))) for a in A]
        a, b = f(z0, r), f(z1, r1)
        for i in range(n): j = (i+1) % n; s.tri(a[i], b[j], b[i]) if 0 else (s.tri(a[i], b[j], a[j]), s.tri(a[i], b[i], b[j]))
        if cap:
            for z, rr, d in ((z0, r, -1), (z1, r1, 1)):
                v = [s.vert((x+math.cos(q)*rr, y+math.sin(q)*rr, z), (0, 0, d), col, .3 if bore and d > 0 else .75) for q in A]
                for i in range(1, n-1): s.tri(*((v[0], v[i], v[i+1]) if d < 0 else (v[0], v[i+1], v[i])))
    def arm(s, group, pos, R, mir):
        """A gloved hand round a bar (local y) at the origin, forearm running back."""
        s.g, s.m = group, MATTE; s.xf = (R, np.array(pos), mir); g2 = tuple(v*.82 for v in GLOVE)
        s.box(-.034, .026, -.050, .046, .026, GLOVE, .007, x=.030)
        for k in range(4):
            y = .030-k*.0235; l = (.006, 0, .002, .010)[k]; s.box(.018, .040, y-.0205, y, .060-l, GLOVE, 0, x=.012+l/2); s.box(-.016+l, .038, y-.0205, y, .017, g2, 0, x=-.021+l/3)
        s.ext([(-.030, .030), (-.012, .024), (.030, .046), (.026, .060), (-.024, .056)], .020, g2, 0, x=-.012)
        a, b = np.array((.030, -.012, -.040)), np.array((.105, -.20, -.40)); d = (b-a)/np.linalg.norm(b-a); r = np.cross(d, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, d); prev = None
        for t, rad, col in ((-.06, .030, GLOVE), (.12, .033, GLOVE), (.121, .043, (214, 132, 48)), (.20, .044, (214, 132, 48)), (.201, .044, SLEEVE), (1., .060, SLEEVE)):
            c = a+(b-a)*t; cur = [s.vert(c+(r*math.cos(q)+u*math.sin(q))*rad, r*math.cos(q)+u*math.sin(q), col, .82+.18*math.sin(q)) for q in [2*math.pi*i/6 for i in range(6)]]
            if prev:
                for i in range(6): j = (i+1) % 6; s.tri(prev[i], cur[i], cur[j]); s.tri(prev[i], cur[j], prev[j])
            prev = cur
        s.xf = None; s.g, s.m = BODY, METAL
    def right(s, y=-.045, z=-.018, tilt=-.25): s.arm(RARM, (0, y, z), rx(tilt), 1)
    def left(s, z, y=0., pistol=False):       # under a handguard, or wrapped round the right hand on a pistol
        if pistol: s.arm(LARM, (-.012, y-.012, z+.012), rx(-.25)@ry(-.30), -1)
        else: s.arm(LARM, (0, y, z), rx(-.18)@np.array([[-.40, 0, .9165], [.9165, 0, .40], [0, 1, 0]]), -1)

def unpack(n): f = lambda v, b: v-(1 << b) if v >> (b-1) else v; return np.array([f(n >> 11, 5)*2, f(n >> 5 & 63, 6), f(n & 31, 5)*2], float)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def ears(q):
    idx = list(range(len(q))); out = []; cr = lambda a, b, c: (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = idx[k-1], idx[k], idx[(k+1) % len(idx)]
            if cr(q[a], q[b], q[c]) > 1e-12 and not any(cr(q[a], q[b], q[p]) >= 0 and cr(q[b], q[c], q[p]) >= 0 and cr(q[c], q[a], q[p]) >= 0 for p in idx if p not in (a, b, c)): out.append((a, b, c)); idx.pop(k); break
        else: break
    return out+[tuple(idx)] if len(idx) == 3 else out

GRIP = [(.012, .0), (-.036, .0), (-.062, -.098), (-.014, -.106)]
def grip(g, col, w=.030, m=MATTE): g.m = m; g.ext(GRIP, w, col, .006); g.m = METAL
def guard(g, z0=.004, z1=.062, y=-.034): g.box(z0, z1, y-.005, y, .012, GUN, .001); g.box(z1-.006, z1, y, .004, .012, GUN, .001); g.box(.022, .029, -.026, .002, .007, STEEL, .001)
def irons(g, zr, zf, y0, h, w=.022):
    for x in (-w/2+.003, w/2-.003): g.box(zr, zr+.010, y0, y0+h, .005, BLACK, .001, x=x)
    g.box(zf, zf+.006, y0, y0+h, .004, BLACK, .001); g.m = GLOW; g.box(zf-.002, zf, y0+h-.007, y0+h-.001, .004, (255, 150, 60), .0004, sil=False); g.m = METAL
def reflex(g, z, y0, h=.040, w=.046):
    g.box(z-.024, z+.024, y0, y0+.009, w*.8, BLACK, .002)
    for x in (-w/2, w/2): g.box(z-.006, z+.012, y0+.006, y0+h+.004, .005, BLACK, .0015, x=x)
    g.box(z-.006, z+.012, y0+h+.002, y0+h+.007, w+.005, BLACK, .0015); return y0+h*.55

def kestrel(g):                                 # .45 pistol
    grip(g, WOOD2); guard(g, 0, .056, -.030); g.box(-.052, .128, -.002, .014, .026, GUN); g.box(-.066, -.044, .006, .018, .016, GUN, .002)
    g.g = SLIDE; g.ext([(-.062, .014), (.134, .014), (.134, .040), (.126, .046), (-.062, .046)], .029, STEEL, .005)
    for k in range(4): g.box(-.054+k*.008, -.050+k*.008, .018, .042, .0305, GUN, .0005, sil=False)
    irons(g, -.056, .122, .046, .010, .018); g.g = BODY; g.cyl(.120, .138, .031, .0085, DARK, 6, bore=True)
    g.g = MAG; g.ext([(.006, -.02), (-.034, -.02), (-.060, -.108), (-.014, -.114)], .020, DARK, .003); g.g = BODY
    g.right(); g.left(-.018, -.050, True); return dict(muzzle=(.145, .031), sight=.0535, eject=(.0, .046))
def viper(g):                                   # .357 revolver
    grip(g, WOOD, .032); guard(g, 0, .058, -.032); g.ext([(-.050, .0), (.074, .0), (.084, .012), (.084, .060), (-.030, .060), (-.056, .040)], .020, STEEL, .004)
    g.g = MAG; g.cyl(.006, .062, .026, .0235, STEEL, 10)
    for k in range(5): a = k*1.257+.3; g.cyl(.004, .063, .026+math.sin(a)*.0215, .0055, GUN, 4, x=math.cos(a)*.0215, cap=False, sil=False)
    g.g = BODY; g.cyl(.080, .235, .046, .0105, STEEL, 8, bore=True); g.box(.080, .228, .018, .040, .014, STEEL, .003); g.box(.080, .235, .055, .062, .010, GUN, .001); irons(g, -.040, .222, .060, .013, .018)
    g.g = SLIDE; g.ext([(-.046, .036), (-.034, .036), (-.040, .070), (-.056, .066)], .009, DARK, .002); g.g = BODY
    g.right(); g.left(-.018, -.050, True); return dict(muzzle=(.24, .046), sight=.069, eject=(.0, .03))
def wasp(g):                                    # 9 mm SMG
    grip(g, BLACK); guard(g); g.ext([(-.095, .002), (.165, .002), (.165, .058), (.150, .066), (-.085, .066), (-.095, .056)], .038, GUN, .006); g.cyl(.165, .275, .040, .010, STEEL, 8, bore=True); g.cyl(.165, .225, .040, .019, DARK, 8)
    g.m = MATTE; g.ext([(.080, -.034), (.160, -.028), (.160, .012), (.080, .012)], .040, BLACK, .006); g.m = METAL
    g.box(-.20, -.095, .034, .046, .010, STEEL, .002, x=.013); g.box(-.20, -.095, .034, .046, .010, STEEL, .002, x=-.013); g.m = MATTE; g.ext([(-.215, .058), (-.20, .058), (-.196, -.050), (-.220, -.060)], .034, BLACK, .005); g.m = METAL
    g.g = MAG; g.ext([(.046, .004), (.082, .004), (.092, -.150), (.054, -.154)], .022, DARK, .003); g.g = SLIDE; g.box(.050, .064, .048, .056, .062, STEEL, .002); g.g = BODY
    irons(g, -.062, .148, .066, .016); g.right(); g.left(.125, -.018); return dict(muzzle=(.28, .040), sight=.079, eject=(.02, .055))
def stag(g):                                    # pump shotgun
    g.m = MATTE; g.ext([(.010, .024), (-.040, .030), (-.33, -.012), (-.34, -.112), (-.30, -.114), (-.070, -.046), (-.020, -.040), (.004, -.012)], .036, WOOD, .008); g.m = METAL
    guard(g, .0, .062, -.030); g.ext([(-.045, .0), (.170, .0), (.170, .050), (.150, .058), (-.030, .058), (-.045, .046)], .036, GUN, .006); g.cyl(.17, .60, .044, .0125, STEEL, 8, bore=True); g.cyl(.17, .54, .016, .0125, GUN, 8)
    g.box(.525, .54, .010, .056, .020, GUN, .002); g.g = SLIDE; g.m = MATTE; g.ext([(.245, -.010), (.405, -.010), (.412, .010), (.405, .034), (.245, .034), (.238, .010)], .040, WOOD, .008); g.m = METAL
    for k in range(5): g.box(.262+k*.028, .270+k*.028, -.0115, .030, .042, WOOD2, .001, sil=False)
    g.g = BODY; g.m = GLOW; g.box(.582, .590, .056, .064, .006, (255, 150, 60), .001); g.m = METAL; g.right(-.040, -.030, -.75); g.left(.325, .006); return dict(muzzle=(.61, .044), sight=.069, eject=(.05, .04))
def brute(g):                                   # sawn-off double barrel
    g.m = MATTE; g.ext([(.010, .020), (-.040, .028), (-.115, -.030), (-.150, -.110), (-.108, -.120), (-.066, -.052), (-.015, -.034), (.004, -.012)], .038, WOOD, .009); g.m = METAL
    guard(g, .0, .060, -.030); g.ext([(-.045, .0), (.065, -.004), (.075, .052), (-.030, .054)], .052, STEEL, .008)
    g.g = SLIDE
    for x in (-.0155, .0155): g.cyl(.070, .340, .034, .0155, GUN, 9, x=x, bore=True)
    g.box(.075, .335, .046, .053, .010, DARK, .001); g.m = MATTE; g.ext([(.085, -.002), (.225, .006), (.235, .028), (.085, .028)], .046, WOOD, .009); g.m = GLOW; g.box(.325, .331, .053, .059, .006, (255, 150, 60), .001); g.m = METAL; g.g = BODY
    g.g = MAG; [g.cyl(.066, .10, .034, .012, BRASS, 6, x=x) for x in (-.0155, .0155)]; g.g = BODY
    g.right(-.040, -.034, -.55); g.left(.155, -.004); return dict(muzzle=(.35, .034), sight=.063, eject=(.05, .04))
def ranger(g):                                  # semi-automatic battle rifle
    g.m = MATTE; g.ext([(.015, .028), (-.050, .034), (-.31, .010), (-.32, -.098), (-.285, -.102), (-.080, -.040), (-.036, -.060), (.0, -.020), (.225, -.012), (.40, .004), (.40, .030)], .040, WOOD, .009); g.m = METAL
    guard(g, .0, .060, -.036); g.box(-.030, .150, .026, .052, .030, GUN, .005); g.cyl(.15, .60, .036, .0095, GUN, 8, bore=True); g.cyl(.40, .53, .016, .0075, GUN, 6); g.m = MATTE; g.box(.150, .390, .028, .050, .034, WOOD, .008); g.m = METAL
    g.g = SLIDE; g.box(.055, .10, .040, .050, .050, STEEL, .003, x=.012); g.g = MAG; g.box(.040, .105, -.040, .0, .024, DARK, .004); g.g = BODY; irons(g, -.026, .560, .050, .020); g.right(-.030, -.040, -.85); g.left(.255, .002); return dict(muzzle=(.61, .036), sight=.067, eject=(.04, .05))
def halberd(g):                                 # modern carbine with a reflex sight
    grip(g, BLACK); guard(g); g.ext([(-.105, .0), (.055, -.006), (.115, -.002), (.170, .010), (.170, .064), (-.105, .064)], .038, GUN, .006); g.m = MATTE; g.ext([(.170, .010), (.375, .014), (.375, .060), (.170, .064)], .044, TAN, .009); g.m = METAL
    for k in range(5): g.box(.195+k*.035, .212+k*.035, .030, .046, .0455, BLACK, .0008, sil=False)
    g.box(-.095, .365, .064, .072, .020, DARK, .002); g.cyl(.375, .485, .040, .0085, GUN, 8); g.cyl(.485, .530, .040, .012, DARK, 8, bore=True); g.cyl(-.20, -.105, .040, .014, DARK, 7); g.m = MATTE; g.ext([(-.145, .058), (-.300, .058), (-.310, -.056), (-.285, -.060), (-.205, .012), (-.145, .018)], .034, TAN, .007); g.m = METAL
    g.g = MAG; g.ext([(.062, .004), (.114, .004), (.122, -.070), (.150, -.150), (.098, -.166), (.072, -.075)], .024, DARK, .004); g.g = SLIDE; g.box(-.090, -.070, .052, .062, .046, STEEL, .002); g.g = BODY
    sy = reflex(g, .02, .072); g.box(.345, .355, .072, .084, .010, BLACK, .001); g.right(); g.left(.275, .012); return dict(muzzle=(.54, .040), sight=sy, eject=(.03, .05), dot=1, dotz=.02)
def volk(g):                                    # AK pattern
    grip(g, WOOD2); guard(g); g.ext([(-.105, .0), (.150, .0), (.150, .050), (-.075, .062), (-.105, .046)], .038, GUN, .006); g.m = MATTE; g.ext([(.150, -.002), (.335, .006), (.335, .034), (.150, .036)], .046, WOOD, .009); g.box(.155, .315, .036, .060, .030, WOOD, .008); g.ext([(-.105, .044), (-.33, .022), (-.34, -.086), (-.31, -.090), (-.105, .004)], .036, WOOD, .008); g.m = METAL
    g.cyl(.335, .56, .030, .0085, GUN, 8, bore=True); g.cyl(.315, .43, .052, .0080, GUN, 6); g.ext([(.540, .034), (.552, .034), (.550, .074), (.542, .074)], .010, GUN, .002)
    g.g = MAG; g.ext([(.060, .004), (.112, .004), (.128, -.070), (.172, -.142), (.124, -.168), (.076, -.080)], .024, (112, 66, 38), .005); g.g = SLIDE; g.box(.02, .034, .036, .046, .062, STEEL, .002, x=.012); g.g = BODY; irons(g, .120, .543, .058, .018); g.right(); g.left(.245, .004); return dict(muzzle=(.57, .030), sight=.073, eject=(.04, .05))
def longbow(g):                                 # .50 rifle with a scope
    grip(g, BLACK); guard(g); g.m = MATTE; g.ext([(-.080, .044), (-.34, .036), (-.35, -.075), (-.30, -.080), (-.24, -.020), (-.080, -.004)], .040, GREEN, .009); g.ext([(-.080, -.004), (.120, -.010), (.345, .002), (.345, .034), (-.080, .044)], .048, GREEN, .009); g.m = METAL
    g.box(-.075, .200, .036, .062, .034, GUN, .005); g.cyl(.200, .70, .046, .0125, GUN, 8); g.box(.70, .755, .030, .062, .038, DARK, .005); g.g = MAG; g.box(.075, .135, -.070, .0, .028, DARK, .004); g.g = SLIDE; g.cyl(-.075, -.035, .050, .011, STEEL, 6); g.box(-.058, -.048, .030, .050, .012, STEEL, .002, x=.030); g.cyl(-.064, -.042, .026, .010, BLACK, 6, x=.036); g.g = BODY
    g.cyl(-.055, .155, .098, .017, BLACK, 10); g.cyl(.155, .215, .098, .017, BLACK, 10, r1=.027, bore=True); g.cyl(-.105, -.055, .098, .023, BLACK, 10, r1=.018); g.box(.0, .02, .060, .084, .014, GUN, .002); g.box(.10, .12, .060, .084, .014, GUN, .002); g.right(); g.left(.255, -.002); return dict(muzzle=(.76, .046), sight=.098, eject=(.02, .06), scope=1)
def hammer(g):                                  # belt-fed LMG
    grip(g, BLACK); guard(g); g.ext([(-.120, -.004), (.175, -.004), (.175, .062), (-.095, .070), (-.120, .054)], .052, GREEN, .008); g.cyl(.175, .53, .034, .0115, GUN, 8, bore=True)
    for k in range(5): g.cyl(.195+k*.052, .225+k*.052, .034, .0195, DARK, 8, sil=k in (0, 4))
    g.m = MATTE; g.ext([(-.120, .050), (-.33, .050), (-.34, -.070), (-.30, -.074), (-.120, .0)], .040, BLACK, .009); g.box(.178, .330, -.014, .012, .048, BLACK, .008); g.m = METAL
    g.g = MAG; g.m = MATTE; g.box(.030, .150, -.130, -.006, .074, (92, 100, 70), .010, x=-.010); g.m = METAL
    for k in range(4): g.cyl(.050+k*.020, .062+k*.020, .040+k*.0, .0065, BRASS, 5, x=-.034, sil=False)
    g.g = SLIDE; g.box(.02, .038, .036, .048, .074, STEEL, .002, x=.008); g.g = BODY; sy = reflex(g, -.015, .070, .038, .050); g.box(.43, .44, .050, .075, .008, GUN, .001); g.right(); g.left(.255, -.010); return dict(muzzle=(.54, .034), sight=sy, eject=(.05, .05), dot=1, dotz=-.015)
def storm(g):                                   # arc gun
    grip(g, BLACK); guard(g); g.ext([(-.130, -.004), (.120, -.010), (.150, .020), (.120, .078), (-.080, .084), (-.140, .050)], .060, (176, 128, 62), .012); g.cyl(.12, .40, .036, .012, STEEL, 8)
    g.m = GLOW; g.cyl(.150, .175, .036, .032, (120, 236, 255), 10); g.cyl(.215, .238, .036, .028, (120, 236, 255), 10); g.cyl(.275, .296, .036, .024, (120, 236, 255), 10); g.cyl(.385, .425, .036, .020, (190, 250, 255), 8, r1=.006); g.g = MAG; g.cyl(-.015, .085, -.030, .020, (120, 236, 255), 8, x=0); g.g = BODY; g.m = METAL
    for x in (-.034, .034): g.box(.12, .355, .030, .042, .008, BRASS, .002, x=x)
    g.box(-.05, .06, .084, .092, .020, BRASS, .002); g.g = SLIDE; g.cyl(-.01, .02, .062, .040, BRASS, 10); g.g = BODY; g.m = MATTE; g.ext([(-.130, .046), (-.26, .044), (-.27, -.060), (-.24, -.062), (-.130, .0)], .040, WOOD, .010); g.m = METAL; g.box(.325, .331, .046, .088, .007, BRASS, 0); irons(g, -.04, .325, .086, .016); g.right(); g.left(.130, -.022); return dict(muzzle=(.43, .036), sight=.099, eject=(0, .05))
def thumper(g):                                 # drum grenade launcher
    grip(g, BLACK); guard(g); g.ext([(-.090, -.004), (.050, -.004), (.050, .072), (-.080, .072), (-.100, .050)], .046, GUN, .008); g.box(.05, .20, .066, .078, .026, GUN, .003); g.g = MAG; g.cyl(.058, .165, .020, .056, DARK, 12)
    for k in range(6): a = k*1.047; g.cyl(.163, .167, .020+math.sin(a)*.036, .013, BRASS, 6, x=math.cos(a)*.036, sil=False)
    g.g = BODY; g.cyl(.165, .345, .052, .026, GUN, 10, bore=True); g.cyl(.325, .350, .052, .031, DARK, 10, bore=True); g.m = MATTE; g.ext([(.18, -.030), (.215, -.034), (.225, .030), (.185, .030)], .028, BLACK, .006); g.ext([(-.095, .062), (-.29, .058), (-.30, -.060), (-.265, -.064), (-.095, .010)], .040, BLACK, .009); g.m = METAL
    g.g = SLIDE; g.box(-.07, -.055, .05, .06, .058, STEEL, .002); g.g = BODY; irons(g, -.02, .335, .078, .020); g.right(); g.left(.203, -.010); return dict(muzzle=(.355, .052), sight=.094, eject=(0, .05))
GUNS = [kestrel, viper, wasp, stag, brute, ranger, halberd, volk, longbow, hammer, storm, thumper]

def seen(g, i, r, spec, exe, tmp):
    """Most pixels (at 640 x 480) each triangle ever fills, in a list for each of the three sets; see gunvis.c"""
    T = [(k, t) for k, p in sorted(g.parts.items()) for t in p.tris]; d = struct.pack('<4i4f', len(T), i, spec[1], r.get('scope', 0), *spec[0], r['sight'])
    for k, t in T: d += struct.pack('<9fi', *[c/U for v in t for c in g.parts[k].verts[v][:3]], k[0])
    a, b = f'{tmp}/in{i}', f'{tmp}/out{i}'; open(a, 'wb').write(d); return T, subprocess.Popen([exe, a, b]), b
def write(g, fn, keep):
    blob = Blob(); tab = []
    for (gr, m), p in sorted(g.parts.items()):
        q = Part(p.mat); q.verts = p.verts; q.tris = [t for t in p.tris if ((gr, m), t) in keep]
        if not q.tris: continue
        p = q; tab.append((gr*4+m,)+blob.part(p)[1:])
    base = 16+8*len(tab); base = (base+15)//16*16; h = struct.pack('>4sIII', b'MSH1', len(tab), base, 0)+b''.join(struct.pack('>HHI', *t) for t in tab)
    open(fn, 'wb').write(h.ljust(base, b'\0')+blob.data); return blob.tris
def far(g):
    """The gun as it looks from across a map: its four largest outlines, flat, seen from either side"""
    area = lambda q: abs(sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q))))/2; h = Gun(); o = sorted(range(len(g.sil)), key=lambda i: -area(g.sil[i]))[:4]
    for i in o:
        q = g.sil[i]; q = q if sum(q[k-1][0]*q[k][1]-q[k][0]*q[k-1][1] for k in range(len(q))) > 0 else q[::-1]
        for s in (-1, 1): f = [h.vert((s*.006, y, z), (s, 0, 0), g.col[i]) for z, y in q]; [h.tri(*(f[k] for k in t)) for t in ears(q)]
    return h
def icon(g, fn):
    q = np.concatenate(g.sil); z0, z1, y0, y1 = q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(); s = 8; k = min(60*s/(z1-z0), 28*s/(y1-y0)); im = Image.new('L', (64*s, 32*s), 0); d = ImageDraw.Draw(im)
    for p in g.sil: d.polygon([(32*s-(z-(z0+z1)/2)*k, 16*s-(y-(y0+y1)/2)*k) for z, y in p], fill=255)
    inner = im.filter(ImageFilter.MinFilter(9)); a = np.asarray(im, float)-np.asarray(inner, float)*.72; Image.fromarray(np.uint8(np.asarray(Image.fromarray(np.uint8(a)).resize((64, 32), Image.LANCZOS)))).save(fn)
if __name__ == '__main__':
    out = sys.argv[1]; H = ['// generated by gungen.py: muzzle (z, y), sight height, ejection port (z, y), reflex dot and its z, scope\n', 'typedef struct { float mz, my, sight, ez, ey, dotz; bool dot, scope; } GunGeo;\nstatic const GunGeo GUNGEO[] = {\n']
    tmp = tempfile.mkdtemp(); here = os.path.dirname(os.path.abspath(__file__)); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-o', tmp+'/gunvis', here+'/gunvis.c', '-lm'], check=True)
    spec = [(tuple(float(v.strip().rstrip('f')) for v in m[2].split(',')), int(m[1])) for m in re.finditer(r'^    \{ "[^"]+", "[^"]+",.* (\d), \d, \{([^}]+)\} \},$', open(here+'/../src/weapon.c').read(), re.M)]; assert len(spec) == len(GUNS)
    made = []
    for i, f in enumerate(GUNS): g = Gun(); r = f(g); made.append((g, r, seen(g, i, r, spec[i], tmp+'/gunvis', tmp)))
    for i, (g, r, (T, job, fn)) in enumerate(made):
        f = GUNS[i]; assert job.wait() == 0; best = np.fromfile(fn, '<i4').reshape(3, -1); icon(g, f'{out}/icon{i}.i4.png'); n = [write(g, f'{out}/gun{i}{s}.msh', {t for t, b in zip(T, best[k]) if b >= least}) for k, (s, least) in enumerate((('', 3), ('a', 3), ('w', 8)))]; print(f.__name__, len(T), '->', *n, end='; ')
        h = far(g); print('far', write(h, f'{out}/gun{i}f.msh', {(k, t) for k, p in h.parts.items() for t in p.tris}), end='; ')
        H.append('  { %.4ff, %.4ff, %.4ff, %.4ff, %.4ff, %.3ff, %d, %d },   // %s\n' % (*r['muzzle'], r['sight'], *r['eject'], r.get('dotz', 0), r.get('dot', 0), r.get('scope', 0), f.__name__))
    print(); open(sys.argv[2], 'w').writelines(H+['};\n'])
