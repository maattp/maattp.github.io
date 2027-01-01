#!/usr/bin/env python3
"""Every object in the kitchens: food, crockery, stations and chefs.   models.py MESHDIR ICONDIR   (or: models.py sheet OUT.png to look at them all)"""
import math, sys
import numpy as np
from shape import *
W_ = (250, 248, 240); STEEL = (176, 186, 198); DSTEEL = (92, 100, 116); DARK = (52, 54, 66); WOOD = (206, 150, 88); DWOOD = (150, 98, 54)
RED = (232, 62, 44); DRED = (176, 34, 30); GREEN = (116, 200, 62); DGREEN = (58, 140, 48); LEAF = (78, 168, 52); YEL = (255, 206, 66); ORG = (246, 148, 44); BRN = (134, 74, 42); CREAM = (255, 240, 206)
def lerp(a, b, t): return tuple(x+(y-x)*t for x, y in zip(a, b))
T = math.pi*2

# ------------------------------------------------------------------ raw ingredients, about 0.5 of a tile wide, standing on y = 0
def tomato():
    m = M().ball((0, .21, 0), (.25, .21, .25), 9, 4, lambda y: lerp(DRED, RED, y*.5+.6), lo=-60)
    for i in range(5): a = i/5*T; m.face([(0, .425, 0), (math.sin(a-.35)*.07, .425, math.cos(a-.35)*.07), (math.sin(a)*.18, .41, math.cos(a)*.18), (math.sin(a+.35)*.07, .425, math.cos(a+.35)*.07)], LEAF)
    return m.box((-.022, .41, -.022), (.022, .50, .022), DGREEN, skip='y')
def onion():
    m = M().lathe([(.10, .0, (226, 190, 190)), (.24, .12, (168, 70, 134)), (.25, .22, (196, 96, 160)), (.14, .36, (226, 160, 196)), (.045, .43, (214, 190, 150)), (.06, .53, (160, 170, 84)), (0, .54, (160, 170, 84))], 8, smooth=True); return m
def mush():
    m = M().lathe([(.10, 0, CREAM), (.09, .16, (236, 218, 184))], 7, smooth=True); m.lathe([(.12, .15, (150, 60, 50)), (.28, .17, (196, 56, 50)), (.26, .28, (222, 72, 60)), (.15, .39, (236, 92, 74)), (0, .43, (240, 104, 84))], 9, smooth=True)
    for a, r, y in ((.2, .19, .36), (1.7, .2, .355), (3.0, .2, .355), (4.4, .19, .36), (0, 0, .435)): x, z = math.sin(a)*r, math.cos(a)*r; t = .75 if r else 0; m.add(M().face([(math.sin(k)*.055, 0, math.cos(k)*.055) for k in np.arange(6)/6*T], W_), (x, y+.012, z), rot(math.cos(a)*t, 0, -math.sin(a)*t))
    return m
def lettuce():
    m = M().ball((0, .2, 0), (.22, .2, .22), 7, 3, lambda y: lerp(DGREEN, (196, 236, 120), y*.5+.5), lo=-40)
    for i in range(7):
        a = i/7*T+.2; c, s = math.cos(a), math.sin(a); P = lambda r, y, t: (s*r+c*t, y, c*r-s*t)
        m.face([P(.10, .0, 0), P(.27, .10, .13), P(.33, .30, .07), P(.30, .36, -.03), P(.27, .10, -.13)], [DGREEN, LEAF, GREEN, (168, 228, 96), LEAF])
    return m
def meat():
    m = M(); pr = [(-.26, .02), (-.2, .17), (.02, .21), (.22, .16), (.27, -.02), (.12, -.18), (-.14, -.19)]
    lo = [(x, 0, z) for x, z in pr]; hi = [(x*.96, .15, z*.96) for x, z in pr]; n = len(pr)
    for i in range(n): j = (i+1) % n; m.face([lo[j], lo[i], hi[i], hi[j]][::-1], (246, 214, 190))
    m.face(hi, (250, 226, 206)); m.face([(x*.78, .158, z*.74) for x, z in pr], (216, 62, 62)); m.face([(.06+math.sin(a)*.06, .166, math.cos(a)*.05) for a in (0, 1.26, 2.5, 3.8, 5.0)], W_); return m
def bun(y=0., top=True, bottom=True):
    m = M()
    if bottom: m.lathe([(.22, y, (214, 138, 60)), (.25, y+.05, (226, 152, 70)), (.24, y+.09, (250, 214, 150)), (0, y+.09, (252, 222, 164))], 9); y += .09
    if top:
        m.lathe([(.25, y, (236, 176, 100)), (.265, y+.06, (224, 140, 58)), (.20, y+.15, (232, 152, 66)), (.10, y+.20, (240, 166, 80)), (0, y+.215, (244, 176, 90))], 9, smooth=True)
        for x, z in ((0, .06), (.10, .10), (-.11, .07), (.05, -.06), (-.07, -.08), (.14, -.02)): m.face([(x-.02, y+.207-abs(x)*.25, z+.03), (x+.02, y+.207-abs(x)*.25, z+.03), (x+.02, y+.215-abs(x)*.25, z), (x-.02, y+.215-abs(x)*.25, z)], CREAM)
    return m
def cheese():
    m = M(); a, b, c = (-.26, 0, .16), (.26, 0, .16), (-.06, 0, -.22); H = lambda p: (p[0], .22, p[2]); Y2 = (255, 224, 104)
    m.face([a, b, H(b), H(a)], YEL); m.face([b, c, H(c), H(b)], YEL); m.face([c, a, H(a), H(c)], YEL); m.face([H(a), H(b), H(c)], Y2)
    for x, y, r in ((-.12, .12, .045), (.08, .08, .035), (.13, .16, .03)): m.face([(x+math.cos(t)*r, y+math.sin(t)*r, .164) for t in np.arange(6)/6*T], (214, 150, 30))
    for x, z, r in ((-.08, .05, .05), (.06, .08, .035)): m.face([(x+math.cos(t)*r, .224, z-math.sin(t)*r) for t in np.arange(6)/6*T], (226, 166, 40))
    return m
def potato(): return M().ball((0, .16, 0), (.28, .16, .19), 8, 4, lambda y: lerp((150, 104, 60), (214, 166, 106), y*.5+.5), lo=-60).ball((.12, .29, .05), (.03, .02, .03), 5, 1, (140, 96, 56), lo=0).ball((-.1, .29, -.04), (.03, .02, .03), 5, 1, (140, 96, 56), lo=0)
def fish():
    c = lambda y: lerp((236, 244, 250), (74, 140, 206), min(1, max(0, y+.45))); m = M().ball((.03, .13, 0), (.30, .13, .15), 9, 4, c, lo=-60)
    m.face([(-.20, .14, .0), (-.40, .16, .17), (-.34, .16, 0)], (60, 118, 186)); m.face([(-.20, .14, .0), (-.34, .16, 0), (-.40, .16, -.17)], (60, 118, 186)); m.face([(-.06, .25, -.02), (.10, .25, -.02), (-.08, .33, -.1)], (60, 118, 186))
    for z in (-1, 1): m.ball((.20, .21, z*.075), .035, 5, 1, W_, lo=0).ball((.21, .235, z*.08), .02, 4, 1, DARK, lo=0)
    return m
# ------------------------------------------------------------------ chopped: little piles
def pile(f, pts): m = M(); [m.add(f(i), p, rot(0, r, 0)) for i, (p, r) in enumerate(pts)]; return m
def disc(r, h, side, top, n=8, mid=None):
    m = M().lathe([(r, 0), (r, h)], n, side); m.face([(math.sin(a)*r, h, math.cos(a)*r) for a in np.arange(n)/n*T], top)
    if mid: m.face([(math.sin(a)*r*.62, h+.008, math.cos(a)*r*.62) for a in np.arange(n)/n*T], mid)
    return m
def c_tomato(): return pile(lambda i: disc(.16, .05, RED, (240, 92, 66), 8, (255, 158, 110)), [((-.12, 0, .07), 0), ((.13, 0, .06), 1), ((0, .05, -.07), 2), ((.02, .10, .06), .5)])
def c_onion(): return pile(lambda i: disc(.14, .055, (186, 84, 150), (252, 240, 248), 8, (222, 168, 206)), [((-.13, 0, .06), 0), ((.12, 0, .08), 1), ((.02, .05, -.06), 2), ((0, .10, .07), .5)])
def c_mush():
    def s(i): m = M(); q = [(-.05, 0, .12), (.05, 0, .12), (.05, 0, .0), (.15, 0, -.02), (.10, 0, -.12), (-.10, 0, -.12), (-.15, 0, -.02), (-.05, 0, 0)]; m.face([(x, .05, z) for x, _, z in (q[0], q[1], q[2], q[7])], CREAM); m.face([(x, .05, z) for x, _, z in (q[6], q[3], q[4], q[5])], (214, 74, 62)); [m.face([q[a], q[b], (q[b][0], .05, q[b][2]), (q[a][0], .05, q[a][2])], (160, 60, 52)) for a, b in ((0, 1), (1, 2), (2, 3), (6, 7), (7, 0), (3, 4))]; return m
    return pile(s, [((-.13, 0, .06), .3), ((.13, 0, .04), -.4), ((0, .05, -.06), 1.2), ((.02, .10, .06), 0)])
def c_lettuce():
    m = M(); r = np.random.default_rng(4)
    for i in range(10):
        a = i*2.4; d = .05+.17*(i % 5)/5; y = .03+.10*(1-d/.22)+.02*(i % 3); x, z = math.sin(a)*d, math.cos(a)*d; b = a+r.random()*2; w = .11; c = [GREEN, (156, 222, 84), (196, 240, 128)][i % 3]; u = (math.cos(b)*w, 0, math.sin(b)*w); v = (-math.sin(b)*w, .05, math.cos(b)*w)
        m.face([(x+u[0], y, z+u[2]), (x+v[0], y+.07, z+v[2]), (x-u[0], y+.02, z-u[2]), (x-v[0], y+.05, z-v[2])][::-1], [LEAF, c, LEAF, c])
    return m
def c_meat(): return M().lathe([(.2, 0, (196, 60, 62)), (.24, .05, (214, 74, 74)), (.21, .11, (226, 92, 90)), (0, .12, (232, 104, 100))], 9)
def c_cheese(): return pile(lambda i: M().box((-.17, 0, -.17), (.17, .03, .17), YEL, (255, 222, 100), skip='y'), [((-.03, 0, .02), .1), ((.02, .035, 0), .6), ((0, .07, 0), .3)])
def stick(c, t): return M().box((-.16, 0, -.03), (.16, .055, .03), c, t, skip='y')
def c_potato(): return pile(lambda i: stick((226, 196, 120), (250, 232, 170)), [((0, 0, .12), .1), ((.02, 0, 0), -.15), ((-.02, 0, -.12), .2), ((-.03, .05, .06), 1.3), ((.06, .05, -.04), 1.0), ((0, .10, .02), .4)])
def c_fish(): return pile(lambda i: M().box((-.17, 0, -.075), (.17, .07, .075), (150, 190, 224), (246, 214, 206), skip='y', inset=.01), [((0, 0, .09), .08), ((.0, 0, -.09), -.1), ((0, .07, .0), .7)])
# ------------------------------------------------------------------ as they lie on a plate; each has a height so they can be stacked
def p_patty(): return M().lathe([(.21, 0, (96, 52, 34)), (.25, .045, (126, 70, 44)), (.22, .09, (146, 84, 54)), (0, .095, (156, 92, 60))], 9)
def p_cheese(): m = M().box((-.2, .0, -.2), (.2, .025, .2), YEL, (255, 218, 90), skip='y'); return m
def p_tomato(): return pile(lambda i: disc(.13, .04, RED, (240, 92, 66), 8, (255, 158, 110)), [((-.11, 0, .07), 0), ((.11, 0, .07), 1), ((0, .012, -.10), 2)])
def p_lettuce():
    m = M(); n = 9
    for i in range(n): a, b = i/n*T, (i+1)/n*T; y = lambda k: .05 if k % 2 else 0.; m.face([(0, .05, 0), (math.sin(a)*.29, y(i), math.cos(a)*.29), (math.sin(b)*.29, y(i+1), math.cos(b)*.29)], [(206, 244, 140), GREEN if i % 2 else LEAF, LEAF if i % 2 else GREEN])
    return m
def p_bunb(): return bun(top=False)
def p_bunt(): return bun(bottom=False)
def p_chips():
    g = lambda i: stick((232, 166, 50), (255, 214, 96)); return pile(g, [((0, 0, .1), .1), ((.01, 0, 0), -.2), ((-.01, 0, -.1), .15), ((-.02, .05, .05), 1.2), ((.05, .05, -.05), 1.7), ((0, .10, .0), .5), ((.02, .14, .03), 2.2)])
def p_fish(): return M().ball((0, .05, 0), (.27, .11, .13), 8, 3, lambda y: lerp((176, 104, 34), (240, 176, 76), y*.5+.5), lo=-20)
def p_soup(c): n = 10; return M().face([(math.sin(a)*.26, .065, math.cos(a)*.26) for a in np.arange(n)/n*T], c).face([(.06+math.sin(a)*.05, .07, .05+math.cos(a)*.05) for a in np.arange(6)/6*T], lerp(c, (255, 255, 255), .55)).face([(-.09+math.sin(a)*.035, .07, -.06+math.cos(a)*.035) for a in np.arange(5)/5*T], lerp(c, (40, 140, 30), .8))
SOUP = dict(tom=(236, 74, 40), oni=(238, 190, 92), mus=(186, 134, 92))
# ------------------------------------------------------------------ crockery and tools
def plate(): return M().lathe([(.20, 0, (196, 204, 220)), (.35, .06, (226, 232, 244)), (.37, .085, W_), (.345, .088, (132, 170, 224)), (.27, .05, (234, 238, 248)), (0, .045, (244, 246, 252))], 12)
def dirty(): return plate().paint(lambda p, c: lerp(c, (190, 168, 130), .35)).face([(.05+math.sin(a)*.15, .055, .03+math.cos(a)*.11) for a in np.arange(7)/7*T], (168, 104, 52)).face([(-.14+math.sin(a)*.07, .056, -.08+math.cos(a)*.07) for a in np.arange(5)/5*T], (150, 120, 50))
def pot():
    m = M().lathe([(.28, 0, (70, 84, 110)), (.315, .05, (98, 118, 150)), (.325, .28, (136, 160, 196)), (.35, .30, (214, 226, 240)), (.35, .325, (236, 242, 250)), (.295, .325, (200, 212, 228)), (.28, .17, (54, 62, 82)), (0, .17, (44, 50, 68))], 11)
    for s in (-1, 1): m.box((s*.385-.055, .21, -.09), (s*.385+.055, .27, .09), (40, 42, 54), (70, 72, 88))
    return m
def potfill(): n = 11; return M().face([(math.sin(a)*.29, .255, math.cos(a)*.29) for a in np.arange(n)/n*T], (255, 255, 255))
def pan():
    m = M().lathe([(.27, .02, (38, 40, 50)), (.325, .11, (62, 66, 80)), (.335, .125, (112, 118, 134)), (.305, .12, (84, 88, 102)), (.265, .05, (48, 50, 62)), (0, .045, (40, 42, 54))], 11); return m.box((-.045, .09, .31), (.045, .145, .68), (52, 30, 26), (200, 62, 48))
def basket():
    m = M(); a, b, c = .24, .29, .26
    for s in (0, 1, 2, 3): R = rot(0, s*T/4, 0); o = M(); o.face([(-a, .03, a), (a, .03, a), (b, c, b), (-b, c, b)], (150, 156, 168)); o.face([(b, c, b), (a, .03, a), (-a, .03, a), (-b, c, b)], (96, 102, 116)); [o.face([(x-.012, .04, a+.008), (x+.012, .04, a+.008), (x*1.15+.012, c, b+.006), (x*1.15-.012, c, b+.006)], (222, 228, 236)) for x in (-.15, 0, .15)]; o.box((-b-.01, c, b-.02), (b+.01, c+.03, b+.015), (224, 230, 238), skip='y'); m.add(o, (0, 0, 0), R)
    m.face([(-a, .035, a), (a, .035, a), (a, .035, -a), (-a, .035, -a)], (110, 92, 60)); return m.box((-.04, .25, .29), (.04, .30, .66), (40, 40, 50), (70, 70, 86))
def ext():
    m = M().lathe([(.13, 0, DRED), (.14, .03, RED), (.14, .36, (240, 70, 52)), (.06, .44, (246, 96, 76)), (.045, .45, DARK), (.045, .5, DARK), (0, .5, DARK)], 9); m.lathe([(.143, .15, W_), (.143, .27, W_)], 9); m.box((-.03, .5, -.05), (.03, .54, .17), DARK, (90, 92, 106)); return m.box((-.03, .28, .15), (.03, .5, .21), (40, 40, 50))
def knife(): return M().box((-.02, -.05, -.02), (.02, .03, .14), DWOOD).face([(0.012, -.05, .14), (0.012, -.05, .42), (0.012, .03, .46), (0.012, .04, .14)][::-1], (220, 228, 238)).face([(-.012, -.05, .14), (-.012, -.05, .42), (-.012, .03, .46), (-.012, .04, .14)], (236, 242, 250)).box((-.012, .03, .14), (.012, .04, .44), W_, skip='y')
def chev(): return M().face([(-.3, 0, .1), (0, 0, -.08), (0, 0, -.2), (-.3, 0, -.02)], YEL).face([(0, 0, -.08), (.3, 0, .1), (.3, 0, -.02), (0, 0, -.2)], YEL)
def coin(): return disc(.2, .05, (214, 150, 30), (255, 214, 80), 10, (240, 180, 50)).add(M(), (0, 0, 0))
def star(h=.16):
    m = M(); P = [(math.sin(i/10*T)*(.5 if i % 2 == 0 else .22), math.cos(i/10*T)*(.5 if i % 2 == 0 else .22)) for i in range(10)]
    for i in range(10): a, b = P[i], P[(i+1) % 10]; m.face([(0, 0, h), (b[0], b[1], 0), (a[0], a[1], 0)], [W_, (255, 236, 180), (255, 236, 180)])
    return m

# ------------------------------------------------------------------ stations: 'body' 'trim' 'top' 'kick' are the theme's colours. Counter top at y = 0.8
H = .8
def counter(top='top', skip=''):
    m = M().box((-.5, 0, -.5), (.5, .10, .5), 'kick', skip='yY'+skip).box((-.5, .10, -.5), (.5, H-.09, .5), 'body', skip='yY'+skip); m.box((-.5, H-.09, -.5), (.5, H, .5), 'trim', top, skip='y'+skip); return m
def door(m, h0=.17, h1=.62):    # panel on the front
    m.face([(-.40, h0, .505), (.40, h0, .505), (.40, h1, .505), (-.40, h1, .505)], 'panel'); return m.face([(-.09, h1-.10, .522), (.09, h1-.10, .522), (.09, h1-.055, .522), (-.09, h1-.055, .522)], W_)
def s_counter(): return door(counter())
def s_board(): m = door(counter()); m.box((-.36, H, -.27), (.36, H+.05, .30), (214, 158, 92), (244, 200, 136), skip='y'); return m.face([(-.30, H+.053, .22), (.30, H+.053, .22), (.30, H+.053, .25), (-.30, H+.053, .25)], (210, 158, 96))
def s_stove():
    m = counter((72, 78, 94)); m.face([(-.38, .17, .505), (.38, .17, .505), (.38, .52, .505), (-.38, .52, .505)], (48, 52, 66)); m.face([(-.28, .24, .51), (.28, .24, .51), (.28, .44, .51), (-.28, .44, .51)], (255, 158, 64)); m.face([(-.34, .535, .522), (.34, .535, .522), (.34, .575, .522), (-.34, .575, .522)], W_)
    for x in (-.28, -.1, .1, .28): m.face([(x-.035, .62, .522), (x+.035, .62, .522), (x+.035, .69, .522), (x-.035, .69, .522)], RED if x < -.2 else W_)
    m.lathe([(.37, H, DARK), (.35, H+.035, (40, 42, 52)), (.25, H+.035, (40, 42, 52)), (.22, H+.01, (34, 34, 42)), (0, H+.01, (150, 62, 40))], 12); return m
def s_fryer():
    m = counter(STEEL); m.face([(-.36, .2, .505), (.36, .2, .505), (.36, .62, .505), (-.36, .62, .505)], (226, 232, 240)); m.face([(-.10, .5, .51), (.1, .5, .51), (.1, .57, .51), (-.1, .57, .51)], (90, 220, 120)); m.face([(-.28, .26, .522), (.28, .26, .522), (.28, .30, .522), (-.28, .30, .522)], DSTEEL)
    o = [(-.38, .38), (.38, .38), (.38, -.38), (-.38, -.38)]; i = [(-.33, .33), (.33, .33), (.33, -.33), (-.33, -.33)]
    for k in range(4): a, b, c, d = o[k], o[(k+1) % 4], i[(k+1) % 4], i[k]; m.face([(a[0], H+.03, a[1]), (b[0], H+.03, b[1]), (c[0], H+.03, c[1]), (d[0], H+.03, d[1])], (232, 238, 246)); m.face([(a[0], H, a[1]), (b[0], H, b[1]), (b[0], H+.03, b[1]), (a[0], H+.03, a[1])], DSTEEL)
    return m.face([(x, H+.006, z) for x, z in i], (226, 160, 40))
def s_sink():
    m = door(counter()); o = [(-.42, .36), (.42, .36), (.42, -.34), (-.42, -.34)]; i = [(-.34, .28), (.34, .28), (.34, -.26), (-.34, -.26)]
    for k in range(4): a, b, c, d = o[k], o[(k+1) % 4], i[(k+1) % 4], i[k]; m.face([(a[0], H+.04, a[1]), (b[0], H+.04, b[1]), (c[0], H+.04, c[1]), (d[0], H+.04, d[1])], (226, 234, 244)); m.face([(a[0], H, a[1]), (b[0], H, b[1]), (b[0], H+.04, b[1]), (a[0], H+.04, a[1])], STEEL)
    m.face([(x, H+.008, z) for x, z in i], (96, 190, 236)); m.face([(math.sin(a)*.12-.1, H+.012, math.cos(a)*.1+.05) for a in np.arange(7)/7*T], (226, 246, 255)); m.face([(math.sin(a)*.07+.17, H+.012, math.cos(a)*.07-.08) for a in np.arange(6)/6*T], (226, 246, 255))
    return m.box((-.03, H, -.44), (.03, H+.30, -.38), STEEL, W_, skip='y').box((-.03, H+.25, -.38), (.03, H+.31, -.14), STEEL, W_)
def s_rack():
    m = door(counter()); m.box((-.40, H, -.36), (.40, H+.03, .36), (120, 200, 196), (176, 232, 226), skip='y')
    for x in (-.36, .36): m.box((x-.03, H+.03, -.36), (x+.03, H+.09, .36), (96, 176, 176), (210, 246, 240), skip='y')
    return m
def s_hatch():
    m = counter((54, 60, 78), skip=''); m.face([(-.42, .16, .505), (.42, .16, .505), (.42, .64, .505), (-.42, .64, .505)], (250, 196, 60))
    for k in range(3): z = .36-k*.27; m.face([(-.30, H+.005, z), (0, H+.005, z-.16), (.30, H+.005, z), (.30, H+.005, z-.09), (0, H+.005, z-.25), (-.30, H+.005, z-.09)][::1][0:2]+[(0, H+.005, z-.25), (-.30, H+.005, z-.09)], YEL); m.face([(0, H+.005, z-.16), (.30, H+.005, z), (.30, H+.005, z-.09), (0, H+.005, z-.25)], YEL)
    for x in (-.45, .45): m.box((x-.05, H, -.5), (x+.05, H+.06, .5), YEL, (255, 228, 120), skip='y')
    return m
def s_return():
    m = door(counter((110, 120, 142))); m.face([(-.38, H+.005, .38), (.38, H+.005, .38), (.38, H+.005, -.38), (-.38, H+.005, -.38)], (84, 92, 112))
    for s in range(4): m.add(M().box((-.42, H, .38), (.42, H+.05, .44), (120, 200, 250), (176, 226, 255), skip='y'), (0, 0, 0), rot(0, s*T/4, 0))
    return m
def s_trash():
    m = M().box((-.44, 0, -.44), (.44, .70, .44), (88, 150, 96), skip='yY', inset=-.03); o = .47; i = .33; y = .74
    for s in range(4): m.add(M().face([(-o, y, o), (o, y, o), (i, y, i), (-i, y, i)], (150, 206, 150)).face([(-o, .66, o), (o, .66, o), (o, y, o), (-o, y, o)], (112, 176, 118)).face([(i, y, i), (i, y-.10, i), (-i, y-.10, i), (-i, y, i)], (60, 106, 70)), (0, 0, 0), rot(0, s*T/4, 0))
    m.face([(-i, y-.10, i), (i, y-.10, i), (i, y-.10, -i), (-i, y-.10, -i)], (34, 44, 42)); m.face([(-.16, .2, .46), (.16, .2, .46), (0, .46, .467)], (214, 244, 214)); return m
def M_low(what):     # three in a crate, half hidden: tops only, few sides
    k = LOD[0]; LOD[0] = min(k, .5); m = bun(bottom=False) if what is RAW['bun'] else what(); LOD[0] = k; m.t = [t for t in m.t if sum(q[1] for q in t[1]) > -.9]; return m
def s_crate(what):
    m = M(); m.box((-.47, 0, -.47), (.47, .62, .47), WOOD, skip='yY')
    for y in (.17, .38): m.face([(-.47, y, .476), (.47, y, .476), (.47, y+.035, .476), (-.47, y+.035, .476)], DWOOD)
    for x in (-.41, .41): m.box((x-.07, 0, .47), (x+.07, .66, .5), (226, 172, 106), skip='yz')
    for s in range(4): m.add(M().face([(-.5, .66, .5), (.5, .66, .5), (.38, .66, .38), (-.38, .66, .38)], (240, 190, 122)).face([(-.5, .58, .5), (.5, .58, .5), (.5, .66, .5), (-.5, .66, .5)], (214, 158, 94)).face([(.38, .66, .38), (.38, .5, .38), (-.38, .5, .38), (-.38, .66, .38)], (120, 78, 44)), (0, 0, 0), rot(0, s*T/4, 0))
    m.face([(-.38, .5, .38), (.38, .5, .38), (.38, .5, -.38), (-.38, .5, -.38)], (96, 62, 38)); k = .74
    for x, z, r in ((-.17, .15, .3), (.18, .12, 2.0), (-.02, -.18, 4.)): m.add(M_low(what), (x, .5, z), rot(0, r, 0), k)
    return m
def s_belt(): m = counter((64, 68, 84)); [m.box((x-.05, H, -.5), (x+.05, H+.05, .5), (196, 204, 216), W_, skip='yzZ') for x in (-.45, .45)]; return m
def s_wall(): return M().box((-.5, 0, -.5), (.5, 1.15, .5), 'wall', 'walltop', skip='y')
def car():
    m = M(); m.box((-.72, .16, -1.25), (.72, .58, 1.25), (255, 255, 255), skip='y', part=1, inset=.05); m.box((-.60, .56, -.75), (.60, .98, .45), (120, 190, 226), skip='y', inset=.12); m.box((-.5, .95, -.63), (.5, 1.02, .33), (255, 255, 255), skip='y', part=1)
    for x in (-.5, .5): m.box((x-.14, .34, 1.2), (x+.14, .48, 1.27), (255, 250, 200), skip='z')
    for x in (-.66, .66):
        for z in (-.75, .75): m.box((x-.10, 0, z-.22), (x+.10, .36, z+.22), (36, 38, 48), skip='y', inset=.03)
    return m.box((-.74, .16, 1.2), (.74, .28, 1.3), (210, 216, 226)).box((-.3, 1.02, -.3), (.3, 1.2, 0), YEL, (255, 236, 150), skip='y')
# ------------------------------------------------------------------ chefs: head and body in one, hands and feet apart. Part 1 is painted in the player's colour
BLACK = (34, 30, 40)
def chef(k):
    sk, sk2, ears, nose = [((238, 186, 146), (226, 160, 120), 'hair1', 'nose'), ((142, 88, 60), (122, 72, 48), 'hair2', 'nose'), ((246, 158, 62), (255, 236, 206), 'cat', 'snout'), ((250, 250, 250), (250, 250, 250), 'panda', 'snout'), ((112, 200, 84), (206, 240, 150), 'frog', 'none'), ((176, 190, 210), (120, 134, 160), 'robot', 'none'), ((140, 142, 156), (236, 236, 240), 'coon', 'snout'), ((54, 64, 92), (250, 250, 250), 'penguin', 'beak')][k]
    m = M(); J = (246, 246, 250)
    m.lathe([(.19, .06, (150, 150, 160)), (.28, .17, (222, 222, 226)), (.28, .32, W_), (.20, .46, W_), (.12, .50, W_)], 10, smooth=True, part=1)           # jacket
    for y in (.22, .33) if LOD[0] == 1 else (): [m.ball((x, y, .272 if y < .3 else .262), (.026, .026, .012), 4, 1, (255, 255, 255), R=None, lo=-90, hi=90) for x in (-.06, .06)]
    m.lathe([(.17, .44, W_), (.235, .475, W_), (.16, .53, W_)], 9); m.face([(-.05, .46, .22), (0, .35, .285), (.07, .38, .28), (.05, .47, .22)], W_)   # neckerchief
    hy = .74; hr = (.285, .255, .265); face_y = lambda y: sk if y > -.5 else lerp(sk, (0, 0, 0), .12); robot = ears == 'robot'
    if robot: m.box((-.25, .55, -.22), (.25, .95, .23), sk, lerp(sk, W_, .4), inset=.02); m.face([(-.19, .63, .235), (.19, .63, .235), (.19, .86, .228), (-.19, .86, .228)], (30, 40, 62)); [m.face([(x-.045, .71, .243), (x+.045, .71, .243), (x+.045, .81, .24), (x-.045, .81, .24)], (110, 240, 255)) for x in (-.09, .09)]; m.face([(-.07, .655, .243), (.07, .655, .243), (.07, .675, .243), (-.07, .675, .243)], (110, 240, 255)); [m.box((s*.28-.035, .68, -.05), (s*.28+.035, .82, .07), (250, 120, 60)) for s in (-1, 1)]
    else:
        m.ball((0, hy, 0), hr, 12, 6, face_y)
        ex, ey, ez = .105, .775, .245; big = ears == 'frog'
        if ears == 'panda': [m.ball((s*.11, .765, .215), (.075, .085, .05), 7, 3, BLACK) for s in (-1, 1)]
        if ears == 'coon': m.box((-.235, .735, .12), (.235, .82, .252), (58, 58, 72))
        if ears == 'penguin': m.ball((0, .72, .05), (.225, .20, .235), 9, 4, W_)
        if big: [m.ball((s*.15, .97, .08), (.095, .095, .09), 7, 4, sk).ball((s*.15, .985, .125), (.072, .072, .06), 7, 3, W_).ball((s*.145, .985, .17), (.036, .048, .025), 6, 2, BLACK) for s in (-1, 1)]; m.box((-.12, .665, .235), (.12, .682, .262), (40, 90, 40))
        else:
            white = ears in ('coon', 'panda'); [m.ball((s*ex, ey, ez), (.036, .052, .028), 6, 3, W_ if white else BLACK) for s in (-1, 1)]
            if white: [m.ball((s*(ex-.008), ey, ez+.02), (.02, .03, .018), 5, 2, BLACK if ears == 'coon' else BLACK) for s in (-1, 1)]
            else: [m.face([(s*ex+.004, ey+.008, ez+.032), (s*ex+.022, ey+.008, ez+.032), (s*ex+.022, ey+.030, ez+.029), (s*ex+.004, ey+.030, ez+.029)], W_) for s in (-1, 1)]
        if nose == 'nose': m.ball((0, .715, .265), (.045, .04, .045), 6, 3, sk2)
        if nose == 'snout': m.ball((0, .685, .215), (.105, .075, .085), 8, 4, sk2 if ears != 'panda' else W_).ball((0, .722, .295), (.036, .026, .022), 6, 2, BLACK)
        if nose == 'beak': m.add(M().lathe([(.085, 0, ORG), (0, .15, YEL)], 6, sz=.55), (0, .705, .24), rot(math.pi/2, 0, 0))
        if ears == 'hair1': m.ball((0, .76, -.045), (.30, .25, .255), 9, 4, (104, 58, 34), lo=-25, hi=70); [m.ball((s*.055, .672, .262), (.065, .022, .025), 6, 2, (104, 58, 34)) for s in (-1, 1)]; [m.ball((s*.285, .73, .02), (.04, .055, .04), 5, 2, sk2) for s in (-1, 1)]
        if ears == 'hair2': m.ball((0, .765, -.05), (.305, .26, .26), 9, 4, (40, 28, 34), lo=-40, hi=70); [m.ball((s*.27, .88, -.10), .10, 6, 3, (40, 28, 34)) for s in (-1, 1)]; m.face([(-.05, .655, .255), (0, .64, .262), (.05, .655, .255), (0, .665, .262)], (226, 90, 90))
        if ears == 'cat': [m.face([(s*.25, .86, .03), (s*.07, .97, .03), (s*.21, 1.11, .0)][::s], sk).face([(s*.07, .97, -.0), (s*.25, .86, -.0), (s*.21, 1.11, .0)][::s], lerp(sk, (0, 0, 0), .2)).face([(s*.22, .90, .035), (s*.11, .97, .035), (s*.20, 1.06, .01)][::s], (255, 176, 160)) for s in (-1, 1)]
        if ears in ('panda', 'coon'): c = BLACK if ears == 'panda' else (92, 94, 108); [m.ball((s*.21, .95, -.02), (.085, .085, .05), 7, 3, c) for s in (-1, 1)]
    # a soft hat, pushed back so the face can be seen from above
    h = M().lathe([(.165, 0), (.172, .085)], 9, W_, part=1); h.lathe([(.172, .085, (226, 230, 242)), (.225, .15, W_), (.235, .215, W_), (.15, .29, (252, 252, 255)), (0, .31, (255, 255, 255))], 9, smooth=True); return m.add(h, (0, .935 if not robot else .945, -.085), rot(-.30, 0, .07))
def hand(): return M().ball((0, 0, 0), (.088, .08, .088), 6, 3, (255, 255, 255))
def foot(): return M().ball((0, .05, .03), (.085, .065, .125), 6, 3, (62, 58, 76), lo=-20)
HANDS = [(238, 186, 146), (142, 88, 60), (246, 158, 62), (60, 56, 66), (112, 200, 84), (150, 164, 190), (92, 94, 108), (54, 64, 92)]
CHEFS = ['PIP', 'OLIVE', 'MANGO', 'BAO', 'DILL', 'TIN', 'BANDIT', 'WADDLE']

RAW = dict(tomato=tomato, onion=onion, mush=mush, lettuce=lettuce, meat=meat, bun=bun, cheese=cheese, potato=potato, fish=fish)
CHOP = dict(tomato=c_tomato, onion=c_onion, mush=c_mush, lettuce=c_lettuce, meat=c_meat, bun=bun, cheese=c_cheese, potato=c_potato, fish=c_fish)
PLATED = dict(lettuce=p_lettuce, tomato=p_tomato, cheese=p_cheese, bunb=p_bunb, bunt=p_bunt, patty=p_patty, chips=p_chips, ffish=p_fish, stom=lambda: p_soup(SOUP['tom']), soni=lambda: p_soup(SOUP['oni']), smus=lambda: p_soup(SOUP['mus']))
TOOLS = dict(plate=plate, dirty=dirty, pot=pot, potfill=potfill, pan=pan, basket=basket, ext=ext, knife=knife, star=star, chev=chev, hand=hand, foot=foot, car=car)
STATIONS = dict(counter=s_counter, board=s_board, stove=s_stove, fryer=s_fryer, sink=s_sink, rack=s_rack, hatch=s_hatch, ret=s_return, trash=s_trash, belt=s_belt, wall=s_wall, **{'crate_'+k: (lambda f: lambda: s_crate(f))(f) for k, f in RAW.items()})
# What lies on a plate, bottom first, with the height of each layer: the same table is in draw.c
STACK = [('bunb', .09), ('patty', .085), ('cheese', .03), ('lettuce', .05), ('tomato', .045), ('bunt', .2)]
def dish(comps):
    m = M().add(plate()); y = .05; side = 'chips' in comps and 'ffish' in comps
    for n, h in STACK:
        if (n in comps) or (n in ('bunb', 'bunt') and 'bun' in comps): m.add(PLATED[n](), (0, y, 0)); y += h
    for n in ('chips', 'ffish'):
        if n in comps: m.add(PLATED[n](), ((-.1 if n == 'chips' else .1) if side else 0, .05, (.08 if n == 'ffish' else -.08) if side else 0), rot(0, .5 if n == 'ffish' else 0, 0))
    for n in ('stom', 'soni', 'smus'):
        if n in comps: m.add(PLATED[n](), (0, 0, 0))
    return m
DISHES = dict(salad=('lettuce',), tsalad=('lettuce', 'tomato'), csalad=('lettuce', 'tomato', 'cheese'), stom=('stom',), soni=('soni',), smus=('smus',), burger=('bun', 'patty'), cburger=('bun', 'patty', 'cheese'), lburger=('bun', 'patty', 'lettuce', 'tomato'), chips=('chips',), fchips=('chips', 'ffish'))

def shot(m, w, h, ss=4, dist=3.0, aim=.22, pitch=42, yaw=18, asp=None, fov=18, tint=(255, 255, 255), bg=None):
    a, b = math.radians(pitch), math.radians(yaw); e = (math.sin(b)*math.cos(a)*dist, aim+math.sin(a)*dist, math.cos(b)*math.cos(a)*dist); return render([(m, (0, 0, 0), None, 1.)], w, h, e, (0, aim, 0), fov, ss, asp, tint=tint, bg=bg)
THEME0 = dict(body=(92, 150, 176), trim=(236, 226, 206), top=(250, 240, 220), kick=(50, 60, 80), panel=(120, 178, 200), wall=(200, 120, 90), walltop=(230, 160, 120))
if __name__ == '__main__':
    from PIL import Image
    if sys.argv[1] == 'sheet':
        res = lambda m: m.paint(lambda p, c: THEME0[c] if isinstance(c, str) else c); L = []
        for g, d in ((RAW, 2.5), (CHOP, 2.5), (PLATED, 2.5), (TOOLS, 3.4), (STATIONS, 5)): L += [(k, f(), d, .2 if d < 5 else .45) for k, f in g.items()]
        L += [(k, dish(v), 3., .15) for k, v in DISHES.items()]; n = 10; S = 128; im = Image.new('RGB', (n*S, (len(L)+n-1)//n*S+2*S*2), (110, 120, 130))
        for i, (k, m, d, a) in enumerate(L): im.paste(Image.fromarray(np.uint8(shot(res(m), S, S, 2, d, a, bg=(110, 120, 130))[..., :3])), (i % n*S, i//n*S)); print(k, len(m.t), end='  ')
        y = (len(L)+n-1)//n*S; C = [(232, 64, 56), (66, 132, 240), (250, 190, 40), (80, 196, 92)]
        for k in range(8):
            m = chef(k); print(CHEFS[k], len(m.t), end='  '); [m.add(M().add(hand()).paint(lambda p, c: HANDS[k]), (s*.33, .3, .1)).add(foot(), (s*.11, 0, 0)) for s in (-1, 1)]
            im.paste(Image.fromarray(np.uint8(shot(m, 160, 256, 2, 5.4, .55, 46, (k % 3-1)*30, tint=C[k % 4], bg=(110, 120, 130), fov=18)[..., :3])), (k*160, y)); im.paste(Image.fromarray(np.uint8(shot(m, 160, 256, 2, 5.4, .55, 12, 12, tint=C[k % 4], bg=(90, 100, 110))[..., :3])).resize((120, 192)), (k*160+20, y+256))
        im.save(sys.argv[2]); print()
    else:
        import os
        out, ico = sys.argv[1:3]; os.makedirs(out, exist_ok=True); os.makedirs(ico, exist_ok=True); tot = 0
        for k in range(8): tot += write(f'{out}/hchef{k}.msh', chef(k), 2)        # all sides, for the lobby
        light = lambda m: (setattr(m, 't', [t for t in m.t if t[1][0][1]+t[1][1][1]+t[1][2][1] > -2.3]), m)[1]      # the camera looks down at 53 degrees: undersides never show
        LOD[0] = .65
        for pre, g in (('r_', RAW), ('c_', CHOP), ('p_', PLATED), ('', TOOLS)):
            for k, f in g.items(): tot += write(f'{out}/{pre}{k}.msh', light(f()), 2)
        LOD[0] = .55
        for k in range(8): tot += write(f'{out}/chef{k}.msh', light(chef(k)), 2)
        LOD[0] = .65
        LOD[0] = 1.
        def icon(n, m, w, h, **kw):      # pixels are 4/3 as wide as high on a 16:9 screen. Dark outline so icons read on any background
            a = shot(m, w-2, h-2, 6, asp=(w-2)*4/3/(h-2), **kw); a = np.pad(a, ((1, 1), (1, 1), (0, 0))); s = a[..., 3] > 110; o = np.zeros_like(s)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1): o |= np.roll(s, (dy, dx), (0, 1))
            r = np.zeros((h, w, 4)); r[o] = (52, 36, 44, 255); r[s, :3] = np.clip(a[s][:, :3]*1.12+6, 0, 255); Image.fromarray(np.uint8(r), 'RGBA').save(f'{ico}/{n}.rgba16.png')
        for k, f in RAW.items(): icon('i_'+k, f(), 14, 17, dist=2.35, aim=.21)
        for k, v in DISHES.items(): icon('d_'+k, dish(v), 26, 24, dist=2.75, aim=.14)
        for k, f, d, a in (('plate', plate, 2.9, .05), ('pot', pot, 3.2, .14), ('pan', pan, 4., .1), ('basket', basket, 3.6, .14), ('knife', lambda: M().add(knife(), (-.1, .2, -.1), rot(.2, 1.4, 0), 1.4), 2.6, .2), ('ext', ext, 2.8, .27), ('dirty', dirty, 2.9, .05)): icon('i_'+k, f(), 14, 17, dist=d, aim=a)
        for k in range(8): icon(f'face{k}', chef(k), 22, 26, dist=2.9, aim=.80, pitch=14, yaw=14, tint=(210, 210, 220))
        icon('i_star', star(), 20, 20, dist=3.9, aim=0, pitch=0, yaw=0); icon('i_coin', M().add(coin(), (0, 0, 0), rot(1.35, 0, 0)), 14, 17, dist=1.7, aim=0, pitch=0, yaw=10); print('models:', tot, 'triangles')
