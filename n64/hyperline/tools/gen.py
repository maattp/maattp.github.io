#!/usr/bin/env python3
"""Every picture, model and letter in the game: writes src/gen.c, src/gen.h."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(4); np.random.seed(4)
H = ['// Made by tools/gen.py', '#pragma once', '#include <stdint.h>']; C = ['// Made by tools/gen.py', '#include "gen.h"']


def arr(name, data, ty='uint8_t'):
    data = [int(x) for x in data]; H.append(f'extern const {ty} {name}[{len(data)}];')
    C.append(f'const {ty} {name}[{len(data)}] __attribute__((aligned(16))) = {{{",".join(map(str, data))}}};')


def ci4(name, a):
    a = a.reshape(-1); arr(name, a[::2]*16+a[1::2])


# ---------------------------------------------------------------- textures
# Road: half the width, mirrored about the middle. Columns 0-7 kerb and wall panel, 8-11 edge line, the rest tarmac, 61-63 the dashes.
# Palette: 0-3 panel, 4-6 line, 7-14 tarmac dark to light, 15 dash.
def road(n):
    S = 64; f = np.zeros((S, S)); noise = np.random.rand(S, S)
    nb = noise.copy()
    for d in range(1, 5): nb += np.roll(noise, d, 0)                          # streaks along the road
    nb = (nb-nb.min())/(nb.max()-nb.min())
    tar = 8.6+nb*3.6
    x = np.arange(S); tar -= 1.5*np.exp(-((x-36)/7.)**2)                      # where the tyres run
    out = np.clip(np.round(tar), 7, 14).astype(int)
    k = 64//n
    out = np.array([[int(round(out[y*k:y*k+k, q*k:q*k+k].mean())) for q in range(n)] for y in range(n)])
    for y in range(n):
        for q in range(n):
            u, v = (q+.5)*k, (y+.5)*k
            if u < 8: out[y, q] = 0 if v % 32 < 16 else 2
            elif u < 12: out[y, q] = 4
            elif u < 14 and k == 1: out[y, q] = 7
            elif u > 64-max(3, k*.9) and v < 30: out[y, q] = 15
    return out


for i, n in enumerate((64, 32, 16)): ci4(f'tx_road{i}', road(n))
# boost: chevrons, period 32 along the road; palette index 0-15 is a ramp
b = np.zeros((32, 32), int)
for y in range(32):
    for x in range(32):
        d = (y+abs(x-15.5)*.9) % 16
        b[y, x] = 15 if d < 6 else 12 if d < 7 else 3 if d < 14 else 8
ci4('tx_boost', b)
ck = np.array([[13 if (x//4+y//4) % 2 else 1 for x in range(16)] for y in range(16)]); ci4('tx_check', ck)
g = np.random.rand(32, 32); g = sum(np.roll(g, (a, c), (0, 1)) for a in range(2) for c in range(2))/4; g = (g-g.min())/(g.max()-g.min())
g = 7+g*6; g[:16] += 1.6; g[16:] -= 1.4; ci4('tx_ground', np.clip(np.round(g), 0, 15).astype(int))
y, x = np.mgrid[0:32, 0:32]; r = np.hypot(x-15.5, y-15.5)/15.5
ci4('tx_glow', np.clip(np.round(15*np.clip(1-r, 0, 1)**1.4), 0, 15).astype(int))
sx, sy = np.abs(x-15.5)/15.5, np.abs(y-15.5)/15.5; q = np.maximum(sx, sy)*.5+np.hypot(sx, sy)*.5
ci4('tx_shadow', np.clip(np.round(15*np.clip((1-q)*2.4, 0, 1)), 0, 15).astype(int))


# ---------------------------------------------------------------- letters: IA8 pages that each fit texture memory, squeezed for a 16:9 screen
def font(name, px, chars, ol, pw=64, face='BlackItalic', sq=.78):
    S = 4; f = ImageFont.truetype(f'/usr/share/fonts/opentype/inter/InterDisplay-{face}.otf', px*S)
    asc = int(px*1.0)+ol; h = int(px*1.24)+ol*2 if any(c in chars for c in 'Q,') and len(chars) > 20 else int(px*.98)+ol*2
    top = int(px*.18)
    page, X, Y, G = [Image.new('LA', (pw, 4096//pw), 0)], 0, 0, {}
    for c in chars:
        w = f.getlength(c)/S*sq; bw = int(math.ceil(w+px*.16))+ol*2; W = bw*S
        im = Image.new('L', (int(W/sq)+8, h*S), 0); d = ImageDraw.Draw(im); d.text((ol*S/sq+px*S*.04, (ol-top)*S), c, 255, font=f)
        im = im.resize((W, h*S), Image.LANCZOS).crop((0, 0, W, h*S))
        o = im.filter(ImageFilter.MaxFilter(2*ol*S-1)) if ol else im
        im = np.asarray(im.resize((bw, h), Image.BOX), float); o = np.asarray(o.resize((bw, h), Image.BOX), float)
        if X+bw > pw: X = 0; Y += h
        if Y+h > 4096//pw: page.append(Image.new('LA', (pw, 4096//pw), 0)); X = Y = 0
        i = np.where(o > 0, np.clip(im/np.maximum(o, 1)*255, 0, 255), 0)
        page[-1].paste(Image.fromarray(np.dstack([i, o]).astype('uint8'), 'LA'), (X, Y)); G[c] = (len(page)-1, X, Y, bw, max(1, round(w))); X += bw
    raw = b''.join(bytes((np.round(np.asarray(p)[:, :, 0]/17.).astype(int)*16+np.round(np.asarray(p)[:, :, 1]/17.).astype(int)).astype('uint8').tobytes()) for p in page)
    arr(f'fp_{name}', raw)
    tab = [v for k in range(32, 96) for v in G.get(chr(k), (255, 0, 0, 0, round(px*.26)))]; arr(f'fg_{name}', tab)
    H.append(f'enum {{ {name}_H = {h}, {name}_PAGES = {len(page)}, {name}_OL = {ol}, {name}_W = {pw} }};')
    print(name, 'pages', len(page), 'height', h)


CAPS = '0123456789.:,+-/%!?\'()ABCDEFGHIJKLMNOPQRSTUVWXYZ'
font('small', 10, CAPS, 1, face='Bold', sq=.86)
font('med', 15, CAPS, 1)
font('num', 24, '0123456789.:+-', 1)
font('big', 31, '0123456789!ABCDEFGHIJKLMNOPQRSTUVWXYZ', 2)


# ---------------------------------------------------------------- the car: quads with a flat normal each. Front is +z, left is +x (as in the game), metres
Q = []
PAINT, DARK, TRIM, GLASS, LAMP, STEEL = (255, 0, 255), (34, 36, 42), (240, 240, 244), (28, 40, 62), (255, 40, 30), (120, 124, 134)


def quad(a, b, c, d, col, k=1):
    n = np.cross(np.subtract(b, a), np.subtract(d, a)); n = n/(np.linalg.norm(n)+1e-9); Q.append((a, b, c, d, n, tuple(min(255, int(v*k)) for v in col)))


def loft(secs, col, caps=True, floor=False):
    """secs: (z, half width low, y low, half width high, y high[, x centre])"""
    P = []
    for s in secs:
        z, wl, yl, wh, yh = s[:5]; cx = s[5] if len(s) > 5 else 0
        P.append([(cx+wl, yl, z), (cx+wh, yh, z), (cx-wh, yh, z), (cx-wl, yl, z)])
    for i in range(len(P)-1):
        a, b = P[i], P[i+1]; c = col[i] if isinstance(col, list) else col
        for k in range(4 if floor else 3): quad(a[k], a[(k+1) % 4], b[(k+1) % 4], b[k], c)
    if caps:
        c0, c1 = (col[0], col[-1]) if isinstance(col, list) else (col, col)
        a = P[0]; quad(a[3], a[2], a[1], a[0], c0); b = P[-1]; quad(b[0], b[1], b[2], b[3], c1)


def box(x0, x1, y0, y1, z0, z1, col): loft([(z0, (x1-x0)/2, y0, (x1-x0)/2, y1, (x0+x1)/2), (z1, (x1-x0)/2, y0, (x1-x0)/2, y1, (x0+x1)/2)], col, floor=False)


# sections run from the tail forward (+z), which makes the quads face outwards
loft([(-2.0, .42, .30, .30, .62), (-1.2, .52, .20, .40, .86), (.1, .46, .16, .34, .66), (1.3, .26, .16, .16, .44), (2.25, .16, .18, .10, .28)], [PAINT, PAINT, PAINT, TRIM])
loft([(-.95, .30, .74, .16, 1.06), (-.35, .30, .70, .17, 1.02), (.45, .27, .60, .12, .64)], [PAINT, GLASS])
for s in (1, -1): loft([(-1.35, .20, .16, .16, .52, s*.66), (-.2, .26, .14, .22, .56, s*.68), (.55, .22, .14, .18, .42, s*.66)], [PAINT, PAINT])
box(-.95, .95, .12, .20, 1.95, 2.38, PAINT)
for s in (1, -1): box(s*.95-.04, s*.95+.04, .10, .40, 1.85, 2.42, TRIM)
box(-.86, .86, .98, 1.06, -2.35, -1.95, PAINT)
for s in (1, -1): box(s*.86-.04, s*.86+.04, .55, 1.14, -2.42, -1.88, TRIM)
box(-.09, .09, .5, .98, -2.2, -2.02, DARK)
quad((-.22, .36, -2.04), (-.22, .54, -2.04), (.22, .54, -2.04), (.22, .36, -2.04), LAMP)
nb = len(Q)
R, Wd, N = .36, .17, 6                                                    # a wheel turning about x: tread, then the outer face for each side of the car
rim = [(math.cos(2*math.pi*j/N)*R, math.sin(2*math.pi*j/N)*R) for j in range(N)]
for k in range(N): p, q2 = rim[k], rim[(k+1) % N]; quad((-Wd, *p), (-Wd, *q2), (Wd, *q2), (Wd, *p), (40, 41, 46) if k % 3 else (66, 68, 76))
nt = len(Q)
for s in (1, -1):
    for ids in ((0, 1, 2, 3), (0, 3, 4, 5)): pt = [(s*Wd, *rim[j]) for j in ids]; quad(*(pt[::s]), (52, 54, 60))
    pt = [(s*(Wd+.01), math.cos(math.pi*j/2+.2)*R*.56, math.sin(math.pi*j/2+.2)*R*.56) for j in range(4)]; quad(*(pt[::s]), TRIM)
H.append('typedef struct { int16_t p[4][3]; int8_t n[3]; uint8_t c[3]; } CarQuad;      // millimetres; colour 255,0,255 is the paint')
H.append(f'enum {{ CAR_BODY = {nb}, CAR_TREAD = {nt-nb}, CAR_FACE = {(len(Q)-nt)//2} }};\nextern const CarQuad car_quads[{len(Q)}];')
C.append(f'const CarQuad car_quads[{len(Q)}] = {{' + ','.join('{{' + ','.join('{%d,%d,%d}' % tuple(round(v*1000) for v in p) for p in q[:4]) + '},{%d,%d,%d},{%d,%d,%d}}' % (*[round(v*127) for v in q[4]], *q[5]) for q in Q) + '};')
print('car: %d body quads, %d per wheel' % (nb, nt-nb+(len(Q)-nt)//2))
open('src/gen.c', 'w').write('\n'.join(C)+'\n'); open('src/gen.h', 'w').write('\n'.join(H)+'\n')
