#!/usr/bin/env python3
"""Floors, grounds, effect sprites, the logo and the fonts.   texgen.py OUTDIR"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__))
LILITA = HERE+'/LilitaOne-Regular.ttf'; INTER = next(p for p in ('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', '/usr/share/fonts/truetype/inter/Inter-SemiBold.ttf', HERE+'/Inter-SemiBold.otf') if os.path.exists(p))

def noise(n, cells, seed=0, octaves=3):          # tileable, 0..1
    r = np.random.default_rng(seed); out = np.zeros((n, n)); a = 1; tot = 0
    for _ in range(octaves):
        g = r.random((cells, cells)); x = np.arange(n)/n*cells; i = x.astype(int); f = x-i; f = f*f*(3-2*f); j = (i+1) % cells
        h = g[:, i]*(1-f)+g[:, j]*f; out += a*(h[i]*(1-f[:, None])+h[j]*f[:, None]); tot += a; a *= .5; cells = min(cells*2, n)
    return out/tot
C = lambda *c: np.array(c, float)
mix = lambda a, b, k: a+(b-a)*np.clip(k, 0, 1)[..., None]
save = lambda n, a, m: Image.fromarray(np.uint8(np.clip(a, 0, 255)), m).save(f'{OUT}/{n}.png')
def ci4(name, rgb, dither=5):
    im = np.clip(rgb, 0, 255); p = Image.fromarray(np.uint8(im), 'RGB').quantize(16, Image.MEDIANCUT, kmeans=3); p = np.array(p.getpalette()[:48], float); p = np.pad(p, (0, 48-len(p))).reshape(-1, 3)
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16-.47; h, w = im.shape[:2]; a = im+np.tile(b, (h//4, w//4))[:, :, None]*dither; save(name+'.ci4', p[((a[:, :, None]-p[None, None])**2).sum(3).argmin(2)], 'RGB')
def ia(name, i, a): save(name, np.dstack([i, a]), 'LA')

N = 64; Y, X = np.mgrid[0:N, 0:N]; S = 4; BY, BX = (np.mgrid[0:N*S, 0:N*S]+.5)/S       # big versions are shrunk for smooth edges
down = lambda a: a.reshape(N, S, N, S, -1).mean((1, 3))
def tiles(a, b, grout, seed, edge=.05, shine=14, grain=10):        # two by two checker of bevelled tiles
    u, v = BX/32 % 1, BY/32 % 1; k = ((BX//32+BY//32) % 2); c = mix(a, b, k); d = np.minimum(np.minimum(u, 1-u), np.minimum(v, 1-v))
    c = c+((u < edge*2.4)+(v < edge*2.4)*1.)[..., None]*shine-((u > 1-edge*2.4)+(v > 1-edge*2.4)*1.)[..., None]*shine; c = np.where((d < edge*.7)[..., None], grout, c); return down(c)+((noise(N, 8, seed)-.5)*grain)[..., None]

ci4('floor0', tiles(C(250, 232, 204), C(232, 158, 128), C(206, 150, 122), 1))                                       # diner: cream and terracotta
pl = np.zeros((N, N, 3)); r = np.random.default_rng(3)
for i in range(4):
    off = (0, 37, 18, 50)[i]; b = C(212, 152, 94)*(.93+.05*(i % 3)); g = noise(N, 4, 20+i); row = np.stack([b+(np.sin(X[0]*.35+g[j % 16]*9)*5+(g[j]-.5)*26)[:, None] for j in range(16)]); row[0] = C(140, 88, 56); row[1] += 14; row[15] -= 18
    row[:, off] = C(140, 88, 56); row[:, (off+1) % N] += 10; row[7:9, (off+4) % N] = row[7:9, (off-4) % N] = C(120, 76, 50); pl[i*16:i*16+16] = row
ci4('floor1', pl)                                                                                                    # ship: planks
ci4('floor2', tiles(C(224, 228, 236), C(166, 186, 214), C(136, 150, 178), 5))                                        # street
ice = tiles(C(224, 244, 255), C(192, 226, 250), C(160, 206, 240), 7, shine=8, grain=16)
im = Image.fromarray(np.uint8(np.clip(ice, 0, 255))); d = ImageDraw.Draw(im); [d.line(l, (250, 255, 255), 1) for l in ([(8, 20), (15, 14), (18, 6)], [(15, 14), (22, 17)], [(42, 52), (49, 46), (58, 47)], [(49, 46), (47, 38)], [(38, 10), (46, 15)], [(6, 50), (12, 55)])]; ci4('floor3', np.array(im, float))
ci4('floor4', tiles(C(136, 104, 116), C(112, 84, 100), C(64, 44, 58), 9, shine=16, grain=26))                         # lava rock
sp = tiles(C(214, 220, 240), C(190, 198, 226), C(112, 120, 164), 11, edge=.04, shine=12, grain=4); sp[(X % 32-5.5)**2+(Y % 32-5.5)**2 < 3] = C(130, 138, 180); sp[(X % 32-26.5)**2+(Y % 32-26.5)**2 < 3] = C(130, 138, 180); ci4('floor5', sp)

def blades(n, seed, a, b, c):
    r = np.random.default_rng(seed); g = mix(a, b, noise(n, 5, seed)*1.6-.3)
    for _ in range(90): x, y = r.integers(0, n, 2); k = r.integers(2, 5); g[(y-np.arange(k)) % n, x] = c if r.random() < .55 else a-14
    for _ in range(5): x, y = r.integers(0, n, 2); col = C(255, 250, 240) if r.random() < .6 else C(255, 214, 120); [g.__setitem__(((y+j) % n, (x+i) % n), col) for i, j in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1))]; g[y, x] = C(250, 190, 60)
    return g
def waves(seed, deep, mid, foam, k=.60):        # cartoon water: cells with bright edges
    r = np.random.default_rng(seed); P = r.random((13, 2))*N; D = []
    for p in P: dx = np.abs(X-p[0]); dy = np.abs(Y-p[1])*1.5; D.append(np.minimum(dx, N-dx)**2+np.minimum(dy, N*1.5-dy)**2)
    D = np.sqrt(np.sort(np.array(D), 0)); e = D[1]-D[0]; return mix(mix(mid, deep, e/13), foam, (2.4-e)/2.2*k)
ci4('ground0', blades(N, 2, C(108, 180, 84), C(132, 200, 96), C(160, 220, 116)))
ci4('ground1', waves(4, C(36, 130, 196), C(56, 158, 216), C(190, 236, 250), .75))
gr = np.ones((N, N, 3))*C(176, 176, 188)+((noise(N, 8, 4)-.5)*20)[..., None]; gr[(X % 32 == 0) | (Y % 32 == 0)] = C(140, 140, 156); gr[(X % 32 == 1) | (Y % 32 == 1)] += 12; ci4('ground2', gr)          # pavement
ci4('ground3', waves(8, C(40, 110, 172), C(62, 142, 200), C(222, 244, 255), .8))
ci4('ground4', waves(6, C(232, 74, 24), C(250, 128, 30), C(255, 226, 96), 1.))
st = mix(C(26, 18, 60), C(70, 36, 104), noise(N, 3, 5)*1.8-.5); r = np.random.default_rng(8)
for _ in range(46): x, y = r.integers(0, N, 2); st[y, x] = C(255, 255, 255)*(.5+.5*r.random())
for _ in range(5): x, y = r.integers(0, N, 2); [st.__setitem__(((y+j) % N, (x+i) % N), C(190, 210, 255)) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))]; st[y, x] = 255
ci4('ground5', st)
rd = np.ones((N, N, 3))*C(92, 94, 108)+((noise(N, 16, 6, 2)-.5)*26)[..., None]; rd[:, :3] = rd[:, 61:] = C(236, 232, 220); rd[14:46, 30:34] = C(250, 214, 90); ci4('road', rd)

# ------------------------------------------------------------------ effects. I8: shape only, tinted by the vertex; IA8: shaded
y, x = (np.mgrid[0:32, 0:32]-15.5)/15.5; R = np.hypot(x, y)
save('glow.i8', 255*np.clip(1-R, 0, 1)**1.5, 'L'); save('shadow.i4', 255*np.clip((1-R)*2.6, 0, 1)*.9, 'L'); n32 = noise(32, 5, 2)
a = np.zeros((32, 32))
for cx, cy, q in ((-.34, .1, .5), (.34, .12, .5), (0, -.3, .52), (0, .3, .48), (.05, .0, .6)): a = np.maximum(a, np.clip((q-np.hypot(x-cx, y-cy))*9, 0, 1))
ia('puff.ia8', np.clip(255-60*np.clip(y+.2, 0, 1)-24*(n32 > .5), 0, 255), a*255)
fl = np.clip((1-np.abs(x)*1.25/np.clip((.98-y)*.0+np.sqrt(np.clip(1.05-(y*.95)**2, 0, 1))*np.clip(.12+(y+1)*.62, 0, 1), .05, 2))*3.5, 0, 1)*(y < .96); core = np.clip((1-np.hypot(x*1.9, (y-.42)*1.35))*2.2, 0, 1); ia('flame.ia8', 120+135*core, fl*255)
y2, x2 = (np.mgrid[0:16, 0:16]-7.5)/7.5; save('spark.i4', 255*np.clip((1-np.abs(x2)**.55-np.abs(y2)**.55)*3.4, 0, 1), 'L'); dr = np.hypot(x2, y2); ia('drop.ia8', 200+55*((x2+.3)**2+(y2+.3)**2 < .08), 255*np.clip((.8-dr)*6, 0, 1))
m = np.maximum(np.abs(x), np.abs(y)); q = np.hypot(np.maximum(np.abs(x)-.62, 0), np.maximum(np.abs(y)-.62, 0))+np.minimum(np.maximum(np.abs(x), np.abs(y))-.62, 0); gap = (np.abs(x) > .30) & (np.abs(y) > .30); ia('sel.ia8', 255*np.ones((32, 32)), 255*np.clip((.14-np.abs(q-.22))*14, 0, 1)*gap)       # four rounded corners round the thing you would use
ia('ring.ia8', 255*np.ones((32, 32)), 255*np.clip((.11-np.abs(R-.86))*14, 0, 1)); ia('arrow.ia8', 255*np.ones((16, 16)), 255*np.clip(((y2+.75)/1.5*-1+1-np.abs(x2))*5, 0, 1)*(y2 > -.75))

# ------------------------------------------------------------------ logo: each letter tilted, thick outline, steam and a lid
def logo():
    W, H, s = 224, 76, 4; aw = W*4/3; im = Image.new('RGBA', (int(aw*s), H*s)); big = Image.new('RGBA', im.size); f = ImageFont.truetype(LILITA, 54*s); cols = [(240, 74, 62), (250, 150, 44), (252, 200, 52), (96, 200, 96), (70, 170, 240), (240, 74, 62), (250, 150, 44), (252, 200, 52)]; word = 'BOILOVER'; ws = [f.getlength(c) for c in word]; gap = 1.5*s; T = sum(ws)+gap*7; px = (im.width-T)/2; L = []
    for i, c in enumerate(word):
        g = Image.new('L', (int(ws[i]+40*s), 90*s)); ImageDraw.Draw(g).text((20*s, 66*s), c, font=f, fill=255, anchor='ls'); a = (-7, 5, -4, 6, -6, 5, -4, 7)[i]; g = g.rotate(a, Image.BICUBIC, center=(g.width/2, 46*s)); dy = -(1-((i-3.5)/3.5)**2)*6*s+(i % 2)*2*s; L.append((g, int(px-20*s), int(dy-2*s), cols[i])); px += ws[i]+gap
    al = Image.new('L', im.size)
    for g, a, b, _ in L: al.paste(255, (a, b), g)
    def grow(m, r): return m.filter(ImageFilter.GaussianBlur(r*.6)).point(lambda v: 255 if v > 24 else 0) if 0 else Image.fromarray(np.uint8(np.clip((ring(np.asarray(m), r)), 0, 255)))
    def ring(m, r):
        o = np.zeros(m.shape, float)
        for t in np.linspace(0, math.tau, 28, endpoint=False):
            for q in (r, r*.5): o = np.maximum(o, np.roll(m, (int(math.sin(t)*q), int(math.cos(t)*q)), (0, 1)))
        return np.maximum(o, m)
    o2 = grow(al, 6*s); sh = Image.fromarray(np.maximum(np.asarray(o2), np.roll(np.asarray(o2), 3*s, 0))); big.paste((66, 34, 58, 255), (0, 0), sh); big.paste((255, 250, 238, 255), (0, 0), grow(al, 3*s))
    for g, a, b, c in L:
        G = np.zeros((g.height, g.width, 3)); v = np.linspace(0, 1, g.height)[:, None, None]; G[:] = np.clip(C(*c)*(1.18-.42*v)+20*(1-v), 0, 255); big.paste(Image.fromarray(np.uint8(G)), (a, b), g); hi = Image.fromarray(np.uint8(np.clip(np.asarray(g, float)-np.roll(np.asarray(g, float), (2*s, 2*s), (0, 1)), 0, 255)*.5)); big.paste((255, 255, 255), (a, b), hi)
    a = np.asarray(big.resize((W, H), Image.LANCZOS), float).copy(); a[..., 3] = np.where(a[..., 3] > 120, 255, 0); save('logo.rgba16', a, 'RGBA'); print('logo', a.shape)
logo()

def font(name, path, px, chars, pw, ph, out, squeeze=.75, line=1.):
    s = 8; f = ImageFont.truetype(path, px*s); gl = []; page = []; asc = int(px*.74)+2; gh = asc+max(2, int(px*.2)); cur = np.zeros((ph, pw, 2)); gx = gy = 0
    for c in chars:
        adv = f.getlength(c)/s*squeeze; w = max(1, math.ceil(adv))+2; im = Image.new('L', (int(w/squeeze*s)+1, gh*s), 0); ImageDraw.Draw(im).text((1/squeeze*s, (asc-1)*s), c, font=f, fill=255, anchor='ls')
        a = np.asarray(im.resize((w, gh), Image.LANCZOS), float); o = np.pad(a, 1); o = np.maximum.reduce([o[1+dy:1+dy+gh, 1+dx:1+dx+w] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
        if gx+w > pw: gx = 0; gy += gh+(px > 14)
        if gy+gh > ph: page.append(cur); cur = np.zeros((ph, pw, 2)); gx = gy = 0
        cur[gy:gy+gh, gx:gx+w, 0] = a; cur[gy:gy+gh, gx:gx+w, 1] = np.where(o > 84, 255, 0); gl.append((ord(c), len(page), gx, gy, w, round((adv+(.9 if px < 14 else .5))*16))); gx += w+1
    page.append(cur); [ia(f'{name}{k}.ia4', p[..., 0], p[..., 1]) for k, p in enumerate(page)]; print(name, len(page), 'pages', gh, 'high')
    out.append(f'static const Glyph {name}_g[] = {{'+','.join('{%d,%d,%d,%d,%d,%d}' % g for g in gl)+'};\n'+f'#define {name.upper()}_PAGES {len(page)}\n#define {name.upper()}_H {gh}\n#define {name.upper()}_ASC {asc-1}\n')
out = ['// generated by texgen.py\n']; caps = ''.join(chr(c) for c in range(33, 96) if chr(c) not in '@\\^`<>[]_"#$;')
font('fsmall', INTER, 11, caps+'<>', 128, 64, out); font('fmed', LILITA, 17, caps+'<>', 128, 64, out); font('fbig', LILITA, 32, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!:+-<>', 128, 64, out)
open(OUT+'/font_gen.h', 'w').write(''.join(out))
