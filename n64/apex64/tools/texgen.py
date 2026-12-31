#!/usr/bin/env python3
"""Paints every world, sky and HUD texture. Output: PNGs whose suffix is the RDP format."""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FI = '/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf'
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(64)


def tnoise(w, h, cells, seed=0, octaves=4, p=.5, ch=None):
    """Tileable value noise in 0..1."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w)); a, tot = 1, 0
    cx, cy = cells, ch or max(1, round(cells*h/w))
    for _ in range(octaves):
        g = r.random((cy, cx))
        x = np.arange(w)/w*cx; y = np.arange(h)/h*cy
        x0, y0 = x.astype(int), y.astype(int)
        fx, fy = x-x0, y-y0
        fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
        g0 = g[y0 % cy][:, x0 % cx]*(1-fx)+g[y0 % cy][:, (x0+1) % cx]*fx
        g1 = g[(y0+1) % cy][:, x0 % cx]*(1-fx)+g[(y0+1) % cy][:, (x0+1) % cx]*fx
        out += a*(g0*(1-fy[:, None])+g1*fy[:, None]); tot += a
        a *= p; cx = min(cx*2, w); cy = min(cy*2, h)
    return out/tot


def save(name, a, mode='L'):
    a = np.uint8(np.clip(np.round(a), 0, 255))
    Image.fromarray(a, mode).save(f'{OUT}/{name}.png')


def gray(name, a):            # I4: written as RGB grey, mksprite takes the intensity
    save(name, a, 'L')


def quant(rgb, alpha, n=16, dither=True):
    """Palette image; a transparent entry is reserved when alpha is given."""
    im = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), 'RGB')
    k = n-1 if alpha is not None else n
    if alpha is not None:       # ignore hidden pixels when choosing colours
        m = alpha > 127
        px = np.asarray(im)[m]
        src = Image.fromarray(px.reshape(1, -1, 3), 'RGB')
        pal = src.quantize(k, Image.MEDIANCUT, kmeans=3)
    else:
        pal = im.quantize(k, Image.MEDIANCUT, kmeans=3)
    p = np.array(pal.getpalette()[:k*3], float).reshape(-1, 3)
    a = np.asarray(im, float).copy()
    if dither:                  # ordered dither: stays stable under filtering
        b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16-.47
        a += np.tile(b, (a.shape[0]//4+1, a.shape[1]//4+1))[:a.shape[0], :a.shape[1], None]*10
    idx = ((a[:, :, None]-p[None, None])**2).sum(3).argmin(2)
    return idx, p


def ci4(name, rgb, alpha=None, dither=True):
    idx, p = quant(rgb, alpha, 16, dither)
    out = np.zeros(rgb.shape[:2]+(4,), np.uint8)
    out[..., :3] = np.round(p[idx]); out[..., 3] = 255
    if alpha is not None:
        out[alpha <= 127] = [*[int(v) for v in p.mean(0)], 0]
    Image.fromarray(out, 'RGBA').save(f'{OUT}/{name}.ci4.png')


def col(a, c0, c1):
    return np.array(c0)+(np.array(c1)-np.array(c0))*a[..., None]


# ------------------------------------------------------------------ ground (I4, tinted by vertex colour)
n = tnoise(64, 64, 32, 1, 2)*.6+rng.random((64, 64))*.4
road = 122+(n-.5)*52
road[:, 0:1] -= 10                                      # paving seam on the centre line
yy, xx = np.mgrid[0:64, 0:64]
road = np.where((xx >= 60) & (xx <= 61), 250, road)     # edge line; u=64 is the road edge
road = np.where(xx > 61, 112+(n-.5)*40, road)
for y0, x0, l in ((5, 14, 22), (40, 33, 17)):           # patched cracks
    for k in range(l): road[(y0+k) % 64, int(x0+3*math.sin(k*.5)) % 64] -= 34
gray('road.i4', road)
city = 120+(n-.5)*40
city = np.where((xx >= 60) & (xx <= 61), 250, city)
city = np.where((xx <= 1) & (yy < 26), 235, city)       # dashed centre
city[(yy % 32) == 31] -= 22
gray('roadcity.i4', city)
g = tnoise(64, 64, 8, 3, 4, .75)
blades = rng.random((64, 64)); blades = (blades+np.roll(blades, 1, 0)+np.roll(blades, 2, 0))/3
gray('grass.i4', 168+(g-.5)*150+(blades-.5)*120)
gray('dirt.i4', 176+(tnoise(64, 64, 16, 4, 3, .8)-.5)*130+(rng.random((64, 64))-.5)*36)
c = 190+(tnoise(64, 64, 6, 5, 4, .6)-.5)*70
c[:, (0, 1)] -= 60; c[60:] -= 34; c[0:3] += 26
gray('wall.i4', c)
r = tnoise(64, 64, 5, 6, 5, .62); rd = r-np.roll(np.roll(r, 2, 0), 1, 1)
gray('rock.i4', 165+(r-.5)*110+rd*420)
w = tnoise(64, 64, 6, 8, 3, .6, 14)
gray('water.i4', 120+(np.abs(w-.5)*-2+.42)*330)

# ------------------------------------------------------------------ trackside
k = np.zeros((32, 32, 3)); y2, x2 = np.mgrid[0:32, 0:32]
k[:] = (222, 222, 218); k[y2 < 16] = (196, 26, 22)
k *= (.86+.14*tnoise(32, 32, 8, 9, 3)[..., None]); k[:, 28:] *= .82; k[:, :3] *= .75
ci4('curb', k)

rail = np.zeros((32, 64, 3)); al = np.zeros((32, 64))
prof = [90, 170, 225, 235, 200, 130, 95, 130, 200, 235, 225, 170, 90]
for q, v in enumerate(prof):
    rail[4+q] = v; al[4+q] = 255
rail[:, 28:36] = np.where(al[:, 28:36, None] > 0, rail[:, 28:36]*.86, 96); al[4:, 29:35] = 255
rail[17:, 29:35] = 92; rail[17:, 33:35] = 60
rail[8:12, 62:64] = 255, 120, 20
ci4('rail', rail*[.97, .98, 1.02], al, False)


def blob_tree(w, h, blobs, trunk, dark, mid, light, seed, thresh=.5):
    y, x = np.mgrid[0:h, 0:w]
    d = np.full((h, w), -9.); shade = np.zeros((h, w))
    for bx, by, br in blobs:
        q = 1-np.hypot(x-bx, y-by)/br
        s = .5+(-(x-bx)*.35-(y-by)*.75)/br*.55
        m = q > d
        d = np.where(m, q, d); shade = np.where(m, s, shade)
    nz = tnoise(w, h, w//3, seed, 3, .7)
    a = (d+(nz-.5)*.7) > 0
    s = np.clip(shade+(nz-.5)*1.1, 0, 1)
    c = np.where(s[..., None] < .5, col(s*2, dark, mid), col(s*2-1, mid, light))
    al = a*255.
    if trunk:
        tx, tw, ty = trunk
        m = (np.abs(x-tx) < tw*(1+.6*(y-ty)/h)) & (y > ty) & ~a
        c[m] = np.array((70, 52, 38))*(1.15-.6*((x[m]-tx)/tw*.5+.5))[..., None]; al[m] = 255
    return c, al


def pine(w, h, cx, base, top, half, seed, dark=(12, 34, 26), light=(74, 112, 62), tip=1.7):          # tip: half width at the top; needles thinner than this break up into dots far away
    y, x = np.mgrid[0:h, 0:w]
    r = np.random.default_rng(seed)
    t = (y-top)/(base-top)
    lay = (t*7) % 1
    edge = half*np.clip(t, 0, 1)*(.52+.48*lay)+tip
    jit = r.random((h, w))*2.4-1.0
    a = (t > 0) & (t < 1) & (np.abs(x-cx) < edge+jit*np.clip(t*2, 0, 1))
    s = np.clip(.62-(x-cx)/np.maximum(edge, 1)*.33-(1-lay)*.42+(r.random((h, w))-.5)*.35, 0, 1)
    c = col(s, dark, light)
    m = (np.abs(x-cx) < 1.5) & (y >= base-1) & (y < base+6)
    c[m] = (58, 42, 32)
    return c, (a | m)*255.


c, a = blob_tree(64, 64, [(32, 22, 19), (19, 30, 15), (45, 31, 15), (30, 37, 17), (24, 17, 12), (41, 19, 12)], (32, 2.6, 42),
                 (20, 44, 18), (58, 98, 34), (142, 168, 70), 11)
ci4('tree0', c, a)
c, a = pine(64, 64, 32, 58, 1, 20, 12); ci4('tree1', c, a)
# palm
y, x = np.mgrid[0:64, 0:64]; c = np.zeros((64, 64, 3)); a = np.zeros((64, 64))
im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for q in range(60):
    t = q/60; d.ellipse([244+t*t*26-10+t*4, 500-t*340-8, 264+t*t*26-t*4, 500-t*340+8], fill=(int(120-44*(q % 3 == 0)), 92, 62, 255))
for q in range(13):
    an = math.pi*2*q/13+.2; L = 185+20*math.sin(q*5)
    for s in range(26):
        t = s/26; px = 280+math.cos(an)*L*t; py = 165+math.sin(an)*L*t*.55+150*t*t-40*t
        wd = 26*math.sin(math.pi*min(1, t+.12))+3
        g_ = .55+.45*(math.sin(an) < 0)
        d.polygon([(px-6, py), (px+6, py), (px+math.cos(an)*8+4, py+wd), (px-6, py+wd*.8)], fill=(int(70*g_+30*t), int(112*g_+16*t), int(44*g_), 255))
im = im.resize((64, 64), Image.BOX); q = np.asarray(im, float)
ci4('tree2', q[..., :3]/np.maximum(q[..., 3:]/255, .01), np.where(q[..., 3] > 110, 255, 0))


def row(fn, w=64, h=64):
    c = np.zeros((h, w, 3)); a = np.zeros((h, w))
    for cc, aa, dx in fn:
        cc, aa = np.roll(cc, dx, 1), np.roll(aa, dx, 1)
        m = aa > 127; c[m] = cc[m]; a[m] = 255
    return c, a


lay = [pine(64, 64, 32, 63, t, h_, s, dk, lt, 3.2)+(dx,) for t, h_, s, dx, dk, lt in
       [(6, 13, 21, 0, (10, 26, 26), (40, 70, 56)), (2, 14, 22, 22, (10, 26, 26), (42, 74, 58)), (9, 13, 23, 43, (10, 26, 26), (38, 66, 54)),
        (18, 14, 24, 11, (12, 34, 26), (62, 98, 58)), (14, 14, 25, 33, (12, 34, 26), (70, 106, 60)), (20, 14, 26, 54, (12, 34, 26), (60, 96, 56))]]
c, a = row(lay); a[34:] = 255; m = c.sum(2) == 0; c[m & (a > 0)] = (12, 30, 24); ci4('line1', c, a)
bl = []
for q in range(11):
    X = q*6+2; Y = 20+8*math.sin(q*2.3)
    for o in (-64, 0, 64): bl.append((X+o, Y, 11+3*math.sin(q*1.7)))
for q in range(8):
    for o in (-64, 0, 64): bl.append((q*8+o, 42+4*math.sin(q*3), 13))
c, a = blob_tree(64, 64, bl, None, (16, 38, 18), (48, 86, 32), (122, 150, 62), 31); a[40:] = 255
ci4('line0', c, a)

# crowd
cr = np.zeros((64, 64, 3)); r = np.random.default_rng(5)
pal = [(214, 60, 48), (240, 240, 236), (52, 90, 180), (238, 196, 60), (60, 60, 70), (120, 160, 90), (230, 130, 60), (150, 150, 160)]
for yy_ in range(16):
    cr[yy_*4:yy_*4+4] = (74, 76, 84)
    for xx_ in range(21):
        if r.random() < .86:
            X = xx_*3+(yy_ % 2); cr[yy_*4+1:yy_*4+4, X:X+2] = np.array(pal[r.integers(8)])*(.75+.25*r.random())
            cr[yy_*4:yy_*4+1, X:X+2] = np.array((226, 178, 146))*(.7+.3*r.random())
ci4('crowd', cr, dither=False)


def sign(name, bg, fg, txt, sub=None, font=FI, stripe=None):
    S = 8; im = Image.new('RGB', (64*S, 32*S), bg); d = ImageDraw.Draw(im)
    if stripe: d.polygon([(0, 256), (0, 170), (512, 60), (512, 256)], fill=stripe)
    f = ImageFont.truetype(font, 400); b = f.getbbox(txt)
    m = Image.new('L', (b[2]-b[0], b[3]-b[1])); ImageDraw.Draw(m).text((-b[0], -b[1]), txt, font=f, fill=255)
    H = 128 if sub else 168; m = m.resize((452, H)); im.paste(fg, (30, 26 if sub else 44), m)
    if sub:
        f = ImageFont.truetype(FB, 60); w = d.textlength(sub, font=f); d.text((256-w/2, 168), sub, font=f, fill=fg)
    d.rectangle([0, 0, 511, 255], outline=tuple(int(v*.6) for v in bg), width=8)
    ci4(name, np.asarray(im.resize((64, 32), Image.BOX), float), dither=False)


sign('ad0', (236, 236, 232), (196, 24, 28), 'OKTANE', 'RACING FUEL')
sign('ad1', (18, 40, 110), (250, 210, 40), 'KAITO', 'TIRES')
sign('ad2', (206, 26, 28), (250, 250, 250), 'VELOX')
sign('ad3', (16, 18, 22), (80, 220, 230), 'NEURA', stripe=(28, 44, 64))
sign('ad4', (246, 196, 24), (20, 20, 24), 'APEX64')
sign('ad5', (14, 96, 66), (244, 244, 236), 'POLKA', 'OIL')
# corner chevrons and checkers
im = Image.new('RGB', (512, 256), (235, 235, 235)); d = ImageDraw.Draw(im)
for q in range(-1, 3):
    X = q*171+40; d.polygon([(X, 0), (X+90, 0), (X+180, 128), (X+90, 256), (X, 256), (X+90, 128)], fill=(200, 24, 24))
ci4('chevron', np.asarray(im.resize((64, 32), Image.BOX), float), dither=False)
ck = (((x2//8)+(y2//8)) % 2)[..., None]*np.array([226, 226, 226.])+18
ci4('checker', ck, dither=False)


# facades --------------------------------------------------------------------
def facade(name, wall, win, lit, cols, rows, seed, trim=None, night=False, shutters=None):
    r = np.random.default_rng(seed); S = 8
    im = Image.new('RGB', (512, 512), wall); d = ImageDraw.Draw(im)
    cw, rh = 512/cols, 512/rows
    for j in range(rows):
        if trim: d.rectangle([0, j*rh, 512, j*rh+rh*.13], fill=trim)
        for i in range(cols):
            x0, y0 = i*cw+cw*.24, j*rh+rh*.28
            f = win
            if r.random() < (.5 if night else .25):
                f = lit[r.integers(len(lit))]
            if shutters: d.rectangle([x0-cw*.13, y0, x0+cw*.65, y0+rh*.52], fill=shutters)
            d.rectangle([x0, y0, x0+cw*.52, y0+rh*.52], fill=f)
    a = np.asarray(im.resize((64, 64), Image.BOX), float)
    if not night: a = a*(.92+.12*tnoise(64, 64, 6, seed)[..., None])
    ci4(name, a, dither=False)


facade('bldg0', (232, 214, 184), (62, 78, 92), [(96, 116, 130), (44, 56, 68)], 4, 4, 2, (246, 234, 212), shutters=(74, 124, 128))
facade('bldg1', (214, 142, 104), (56, 62, 74), [(98, 108, 118), (250, 214, 140)], 4, 4, 3, (240, 210, 176), shutters=(240, 226, 200))
facade('bldg2', (20, 24, 40), (30, 38, 62), [(250, 214, 130), (255, 236, 176), (150, 200, 244), (226, 160, 80)], 8, 8, 4, night=True)
facade('bldg3', (36, 26, 44), (26, 28, 48), [(120, 220, 246), (244, 250, 255), (90, 140, 230), (250, 190, 110)], 6, 10, 5, (16, 14, 26), night=True)
gar = np.zeros((64, 64, 3)); gar[:] = (206, 208, 212)
gar[22:60, 5:59] = 58; gar[24:60:4, 7:57] = 78; gar[0:9] = (190, 30, 30); gar[9:12] = 240; gar[60:] = 120
ci4('garage', gar, dither=False)


# ------------------------------------------------------------------ effects (IA / I)
def save_ia(name, i, a):
    q = np.stack([i, i, i, a], -1); Image.fromarray(np.uint8(np.clip(q, 0, 255)), 'RGBA').save(f'{OUT}/{name}.png')


y, x = np.mgrid[0:32, 0:32]; rr = np.hypot(x-15.5, y-15.5)/15.5
nz = tnoise(32, 32, 5, 40, 3, .6)
save_ia('smoke.ia8', 150+nz*105, np.clip(1.15-rr-(nz-.5)*.9, 0, 1)*210)
save_ia('glow.ia8', np.full((32, 32), 255), np.clip(1-rr, 0, 1)**2.0*255)
fl = np.clip(1-rr, 0, 1)**2.4*200+np.clip(1-np.abs(x-15.5)/1.6, 0, 1)*np.clip(1-rr, 0, 1)*150+np.clip(1-np.abs(y-15.5)/1.6, 0, 1)*np.clip(1-rr, 0, 1)*150
save_ia('flare.ia8', np.full((32, 32), 255), fl)
ring = np.exp(-((rr-.78)/.12)**2)*190+np.clip(.75-rr, 0, 1)*70
save_ia('ghost.ia8', np.full((32, 32), 255), ring*(rr < 1))
Y, X = np.mgrid[0:64, 0:32]; X = (X-15.5)/15.5; Y = (Y-31.5)/31.5
sh = np.clip((1-np.maximum(np.abs(X)**3, np.abs(Y)**4))*2.1, 0, 1)
gray('shadow.i4', sh*255)
# headlight pool: v=0 near the bumper
Y, X = np.mgrid[0:64, 0:32]; t = Y/63; wd = .28+.72*t**.7
b = np.clip(1-np.abs((X-15.5)/15.5)/wd, 0, 1)**.8*np.clip(t*5, 0, 1)*np.clip((1-t)*1.4, 0, 1)
gray('beam.i4', b*255)

# environment maps for the paintwork: sky, bright horizon, ground
def env(name, zen, hor, line, gnd, gnd2, sun, extra=None):
    n = 64; y, x = np.mgrid[0:n, 0:n]; v = y/(n-1)
    c = np.zeros((n, n, 3))
    up = np.clip(v/.5, 0, 1); dn = np.clip((v-.5)/.5, 0, 1)
    c = np.where(v[..., None] < .5, col(up**1.6, zen, hor), col(dn**.6, gnd, gnd2))
    band = np.exp(-((v-.47)/.035)**2)[..., None]; c = c*(1-band)+np.array(line)*band
    ridge = .50-.05*tnoise(n, n, 6, 70)[0][None, :]
    c = np.where(((v > ridge) & (v < .53))[..., None], np.array(gnd)*.55, c)
    if sun:
        d = np.hypot(x-sun[0]*n, y-sun[1]*n)/n
        c += (np.clip(1-d/.10, 0, 1)**.6*255+np.clip(1-d/.34, 0, 1)**2*110)[..., None]*np.array(sun[2])
    if extra is not None: c = extra(c, x/n, v)
    im = np.asarray(Image.fromarray(np.uint8(np.clip(c, 0, 255)), 'RGB').resize((32, 32), Image.BOX), float)
    l = im.max(2)*.6+im.mean(2)*.4                      # IA16: intensity picks the tint, alpha the strength
    save_ia(name+'.ia16', l, np.clip(26+l**1.5/255**.5*.92, 0, 255))


env('env0', (52, 98, 178), (196, 220, 240), (255, 255, 255), (72, 76, 70), (30, 32, 30), (.34, .20, (1, .97, .88)))
env('env1', (62, 104, 172), (214, 226, 236), (255, 255, 255), (52, 66, 52), (22, 28, 24), (.66, .22, (1, .95, .84)))
env('env2', (66, 62, 122), (250, 158, 88), (255, 226, 160), (72, 48, 42), (30, 22, 26), (.62, .38, (1, .74, .40)))


def night(c, x, v):
    for i, (px, cc) in enumerate(((.18, (255, 190, 90)), (.42, (110, 220, 255)), (.63, (255, 90, 160)), (.86, (255, 230, 170)))):
        c += (np.exp(-((x-px)/.035)**2)*np.exp(-((v-.40)/.09)**2)*240)[..., None]*np.array(cc)/255
    for px in (.25, .5, .75):
        c += (np.exp(-((x-px)/.05)**2)*np.exp(-((v-.10)/.045)**2)*230)[..., None]*np.array((1, .86, .6))
    return c


env('env3', (10, 12, 30), (36, 40, 78), (120, 110, 150), (22, 22, 32), (8, 8, 12), None, night)


def studio(c, x, v):
    for y0, y1 in ((.06, .15), (.22, .30)):
        m = (v > y0) & (v < y1) & (x > .12) & (x < .88)
        c[m] = 255
    return c


env('env4', (34, 38, 46), (112, 118, 128), (190, 196, 204), (52, 52, 56), (18, 18, 20), None, studio)

# clouds: intensity = coverage
cl = tnoise(128, 64, 5, 50, 5, .55); yv = np.linspace(0, 1, 64)[:, None]
cl = np.clip((cl-.40-.16*np.abs(yv-.62)*2)*3.0, 0, 1)*np.clip(yv*4, 0, 1)*np.clip((1-yv)*5, 0, 1)
gray('clouds.i4', cl*255)
st = np.zeros((64, 64)); r = np.random.default_rng(9)
for _ in range(34): st[r.integers(64), r.integers(64)] = 90+r.random()*165
gray('stars.i4', st)


# ------------------------------------------------------------------ panoramas: 2048x64, 32 tiles, own palettes
def ridge(seed, cells, octv=6, p=.52):
    a = np.zeros(2048); amp, tot, c = 1, 0, cells
    r = np.random.default_rng(seed)
    for _ in range(octv):
        g = r.random(c); x = np.arange(2048)/2048*c; i = x.astype(int); f = x-i
        if amp < .9: f = f
        a += amp*(g[i % c]*(1-f)+g[(i+1) % c]*f); tot += amp; amp *= p; c *= 2
    return a/tot


def panorama(name, layers, haze, seed, extra=None):
    """layers: (ridge height array px, lit colour, shade colour, haze 0..1, snow line px or None)."""
    c = np.zeros((64, 2048, 3)); a = np.zeros((64, 2048))
    y, x = np.mgrid[0:64, 0:2048]; up = 63-y
    for (h, lit, shd, hz, snow, nseed) in layers:
        m = up < h[None, :]
        slope = np.convolve(np.pad(np.gradient(h), 4, 'wrap'), np.ones(5)/5, 'same')[4:-4]
        n = tnoise(2048, 64, 160, nseed, 4, .7, 5)
        s = np.clip(.5-slope[None, :]*.55+(n-.5)*1.5, 0, 1)
        q = col(s, shd, lit)
        if snow is not None:
            sn = up > snow+(n-.5)*26
            q = np.where(sn[..., None], col(s, (150, 168, 204), (252, 252, 255)), q)
        depth = np.clip(1-up/np.maximum(h[None, :], 1), 0, 1)
        f = np.clip(hz+(1-hz)*depth*.25, 0, 1)[..., None]
        q = q*(1-f)+np.array(haze)*f
        c = np.where(m[..., None], q, c); a = np.where(m, 255, a)
    if extra: c, a = extra(c, a)
    a[62:] = np.where(a[62:] == 0, 0, a[62:])
    out = bytearray()
    prev = np.zeros((64, 2048, 3), np.uint8)
    for t in range(32):
        s = slice(t*64, t*64+64)
        if (a[:, s] > 127).sum() < 20:
            out += bytes(32+2048); continue
        idx, p = quant(c[:, s], a[:, s], 16)
        idx = np.where(a[:, s] > 127, idx+1, 0)
        pal = [0]+[(int(v[0]) >> 3) << 11 | (int(v[1]) >> 3) << 6 | (int(v[2]) >> 3) << 1 | 1 for v in np.clip(np.round(p), 0, 255)]
        pal += [0]*(16-len(pal))
        out += struct.pack('>16H', *pal)+(np.uint8(idx[:, 0::2] << 4) | np.uint8(idx[:, 1::2])).tobytes()
        prev[:, s] = np.where(a[:, s, None] > 127, c[:, s], (120, 160, 210)).clip(0, 255)
    open(f'{OUT}/{name}.pan', 'wb').write(out)
    Image.fromarray(prev).save(f'{OUT}/_{name}_preview.jpg')


e = lambda *a: ridge(*a)
panorama('pan0', [(8+22*e(1, 9), (120, 142, 160), (92, 116, 140), .55, None, 1), (3+15*e(2, 20), (96, 124, 74), (52, 80, 56), .30, None, 2), (1+8*e(3, 70, 4, .7), (64, 92, 44), (34, 56, 34), .12, None, 3)], (186, 208, 226), 1)
panorama('pan1', [(10+50*np.clip(e(4, 13)*1.5-.35, 0, 1)**1.1, (150, 150, 158), (70, 84, 116), .22, 24, 4), (4+20*e(5, 24), (78, 104, 82), (40, 62, 62), .30, None, 5), (2+9*e(6, 110, 4, .8), (44, 74, 50), (20, 40, 34), .10, None, 6)], (196, 212, 228), 2)
x = np.arange(2048)/2048
land = np.clip(np.cos((x-.25)*2*np.pi)*2.2+.6, 0, 1)
panorama('pan2', [((4+34*e(7, 11))*land, (196, 116, 98), (104, 70, 104), .30, None, 7), ((2+16*e(8, 30))*np.clip(land*1.4-.3, 0, 1), (150, 92, 70), (70, 48, 70), .16, None, 8)], (250, 176, 120), 3)


def skyline(c, a):
    r = np.random.default_rng(21)
    for lay, (n, hmax, base, plit) in enumerate(((90, 56, (26, 28, 58), .20), (110, 34, (16, 18, 38), .34))):
        for i in range(n):
            w = r.integers(12, 34); x0 = r.integers(2048); h = int(10+hmax*r.random()**1.7)
            xs = (np.arange(x0, x0+w)) % 2048
            f = np.array(base)*(.8+.4*r.random())
            for y in range(63-h, 64):
                c[y, xs] = f; a[y, xs] = 255
            lc = [(255, 220, 140), (190, 226, 255), (255, 190, 110)][r.integers(3)]
            for wy in range(63-h+2, 62, 3):
                for wx in range(1, w-1, 2):
                    if r.random() < plit: c[wy, xs[wx]] = np.array(lc)*(.5+.5*r.random())
            if h > 40: c[63-h, xs[w//2]] = (255, 40, 40)
    return c, a


panorama('pan3', [(3+10*e(9, 24), (30, 30, 60), (18, 18, 40), .2, None, 9)], (52, 48, 96), 4, skyline)

# ------------------------------------------------------------------ HUD
S = 8; W = 80
def dial(name, red_from, mx):
    im = Image.new('RGBA', (W*S, W*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c0 = W*S/2
    d.ellipse([4, 4, W*S-4, W*S-4], fill=(12, 12, 16, 170))
    ang = lambda v: math.radians(135+v/mx*250)
    R = c0-10
    d.arc([14, 14, W*S-14, W*S-14], 135, 135+250, fill=(235, 235, 240, 255), width=9)
    d.arc([14, 14, W*S-14, W*S-14], 135+red_from/mx*250, 135+250, fill=(235, 40, 30, 255), width=26)
    f = ImageFont.truetype(FB, 66)
    for k in range(mx*2+1):
        a = ang(k/2); m = k % 2 == 0; r1 = R-(58 if m else 32)
        cl = (240, 60, 40, 255) if k/2 >= red_from else (245, 245, 250, 255)
        d.line([(c0+math.cos(a)*(R-4), c0+math.sin(a)*(R-4)), (c0+math.cos(a)*r1, c0+math.sin(a)*r1)], fill=cl, width=11 if m else 7)
        if m:
            d.text((c0+math.cos(a)*(R-100), c0+math.sin(a)*(R-100)), str(k//2), font=f, fill=cl, anchor='mm')
    im.resize((W, W), Image.BOX).save(f'{OUT}/{name}.rgba16.png') if 0 else None
    q = np.asarray(im.resize((W, W), Image.BOX), float)
    Image.fromarray(np.uint8(q), 'RGBA').save(f'{OUT}/{name}.rgba32.png')
    Image.fromarray(np.uint8(np.asarray(im.resize((W*3//4, W), Image.BOX), float)), 'RGBA').save(f'{OUT}/w{name}.rgba32.png')      # squeezed for 16:9


dial('tach8', 7, 8); dial('tach9', 8, 9); dial('tach10', 9, 10)

# logo --------------------------------------------------------------
im = Image.new('RGBA', (2400, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
f = ImageFont.truetype(FI, 470)
for dx, c in ((16, (0, 0, 0, 255)), (0, (250, 250, 252, 255))):
    d.text((60+dx, 20+dx), 'APEX', font=f, fill=c)
w_ = d.textlength('APEX', font=f)
d.text((60+w_+26, 36), '64', font=f, fill=(0, 0, 0, 255)); d.text((60+w_+10, 20), '64', font=f, fill=(222, 28, 30, 255))
d.polygon([(40, 520), (60+w_+d.textlength('64', font=f)-10, 520), (60+w_+d.textlength('64', font=f)-28, 556), (22, 556)], fill=(222, 28, 30, 255))
bb = im.getbbox(); im = im.crop(bb); im = im.resize((224, int(224*im.height/im.width)), Image.BOX)
q = np.asarray(im, float).copy(); q[..., :3] = q[..., :3]
Image.fromarray(np.uint8(q), 'RGBA').save(f'{OUT}/logo.rgba32.png')
print('textures ok')
