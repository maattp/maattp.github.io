# HIGH LINE: a freight yard seen from a catwalk, run by mapgen.py. 60 x 52 m. The catwalk (y 8) runs along the warehouse at z = 0 and has a wing down either side;
# the raiders keep to the ground. The waypoints, cover and ladders in src/line.c belong to this layout: move something here and run `line` with act 9 (tools/shoot.sh).
W_, D_, H_Y = 60., 52., 8.
GRS, GRV, CON = np.array((1.05, 1.02, .9)), np.array((1.12, 1.04, .95)), np.array((1.05, 1., .94)); G_ = 10.; YEL, IRON = np.array((1.5, 1.05, .3)), np.array((.75, 1.0, 1.05))
REDS, BLUS, GRNS, OCH, GREY = np.array((1.5, .55, .38)), np.array((.42, .82, 1.3)), np.array((.62, 1.1, .68)), np.array((1.4, 1.0, .42)), np.array((.95, .95, .98))
# ---- ground: concrete by the warehouse, gravel round the tracks, grass beyond
solid(0, -.3, 0, W_, 0, D_, True)
# nothing lies on top of anything else: from 30 m up the depth buffer cannot tell 3 cm apart, and the tracks flashed
for z0, z1, m, t in ((0, 20, 'concrete', CON), (20, 24.75, 'gravel', GRV), (27.25, 35.95, 'gravel', GRV), (38.45, 41, 'gravel', GRV), (41, 47.05, 'concrete', CON*.96)): surf(0, m, (0, 0, z0), (0, 1, 0), W_, z1-z0, t, grid=G_, scale=(16, 16))
for zc in (26., 37.2):
    for z in (zc-.80, zc+.64): box(0, 0, 0, z, W_, .12, z+.16, 'metal', (1.05, .88, .76), faces='T' if z > zc else 'ST', solid_=False, grid=20)
    for i in range(6): surf(0, 'planks', (i*10, 0, zc-1.25), (0, 1, 0), 10, 2.5, (.62, .54, .48), grid=None, fit=(0, 0, 192, 64))
# ---- walls: the warehouse behind, works buildings either side
surf(0, 'brick', (0, 0, 0), (0, 0, 1), W_, 12.5, SAND, grid=12.5)
for k in (0, 1): surf(0, 'brick', (W_ if k else 0, 0, 0 if k else D_), (-1 if k else 1, 0, 0), D_, 10.5, (RUST, TEAL)[k], grid=10.5)
for a in ((-.4, 0, -.4, 60.4, 13, 0), (-.4, 0, 52, 60.4, 8, 52.4), (-.4, 0, 0, 0, 13, 52), (60, 0, 0, 60.4, 13, 52)): solid(*a)
for x in (9, 19, 41, 51): surf(0, 'window', (x-1.5, 9.3, .03), (0, 0, 1), 3, 1.9, grid=None, fit=(.5, .5, 31.5, 31.5))
for k in (0, 1):
    for z in (30, 38, 46): surf(0, 'window', (W_-.03 if k else .03, 5.2, z-1.6 if k else z+1.6), (-1 if k else 1, 0, 0), 3.2, 2.2, grid=None, fit=(.5, .5, 31.5, 31.5))
surf(0, 'sign', (27.4, 9.5, .03), (0, 0, 1), 5.2, 2.0, grid=None, fit=(.5, .5, 63.5, 31.5))
# ---- the catwalk
def walk(x0, z0, x1, z1): deck(x0, z0, x1, z1, H_Y, 'steel', (1.15, 1.12, 1.05), .25, grid=6)
walk(0, 0, 60, 3.3); walk(0, 3.34, 3.3, 23); walk(56.7, 3.34, 60, 23)
surf(0, 'metal', (60, H_Y-.3, 3.3), (0, 0, 1), 60, .3, YEL, grid=10) if 0 else surf(0, 'metal', (0, H_Y-.3, 3.3), (0, 0, 1), 60, .3, YEL, grid=10)
for k in (0, 1): surf(0, 'metal', (56.7 if k else 3.3, H_Y-.3, 3.3 if k else 23), (-1 if k else 1, 0, 0), 19.7, .3, YEL, grid=10); surf(0, 'metal', (56.7 if k else 0, H_Y-.3, 23), (0, 0, 1), 3.3, .3, YEL, grid=None)
for x in range(6, 60, 8): box(0, x-.12, 0, 2.9, x+.12, H_Y-.3, 3.14, 'metal', IRON, faces='NEW', solid_=False)
for x in (3.0, 56.86):
    for z in (9.5, 16, 22.7): box(0, x-.02, 0, z, x+.2, H_Y-.3, z+.24, 'metal', IRON, faces='NEW', solid_=False)
# panels to hide behind, railings between them. Nobody falls off: the low kerb stops the feet and nothing else.
def panel(x0, z0, x1, z1, t): box(0, x0, H_Y, z0, x1, H_Y+2.05, z1, 'panel', t, faces='NSEWT')
FR = [(7, 9.6), (14, 17), (21, 23.6), (28.4, 31.6), (36.4, 39), (43, 46), (50.4, 53)]; SI = [(5.4, 7.6), (11, 13.6), (17, 19.4)]
def bars(ax, p, a0, a1):
    n = max(1, round((a1-a0)/2.4))
    for i in range(1, n): a = a0+(a1-a0)*i/n; q = (p-.03, H_Y, a-.03, p+.03, H_Y+1, a+.03) if ax == 'x' else (a-.03, H_Y, p-.03, a+.03, H_Y+1, p+.03); box(0, *q, 'metal', YEL, faces='NSEW' if ax == 'z' else 'EWN', solid_=False)
    for h in (.5, .96): q = (p-.03, H_Y+h, a0, p+.03, H_Y+h+.05, a1) if ax == 'x' else (a0, H_Y+h, p-.03, a1, H_Y+h+.05, p+.03); box(0, *q, 'metal', YEL, faces=(('EW' if ax == 'x' else 'NS')+'T') if h > .9 else ('N' if ax == 'z' else 'E' if p < 30 else 'W'), solid_=False)
cur = 3.3
for a, b in FR+[(56.7, 56.7)]:
    bars('z', 3.24, cur, a); cur = b
    if b > a: panel(a, 3.12, b, 3.3, (1.1, .95, .8))
solid(3.3, H_Y, 3.2, 56.7, H_Y+.5, 3.4)
for k in (0, 1):
    cur = 3.3; X = 56.76 if k else 3.24
    for a, b in SI+[(23, 23)]:
        bars('x', X, cur, a); cur = b
        if b > a: panel(*((56.7, a, 56.88, b) if k else (3.12, a, 3.3, b)), (.85, 1., 1.1) if k else (1.15, .85, .7))
    solid(*((56.6, H_Y, 3.3, 56.8, H_Y+.5, 23.1) if k else (3.2, H_Y, 3.3, 3.4, H_Y+.5, 23.1))); x0 = 56.7 if k else 0; bars('z', 22.94, x0, x0+3.3); solid(x0, H_Y, 22.9, x0+3.3, H_Y+.5, 23.1)
    box(0, x0-.1, H_Y+2.9, -.02, x0+3.5, H_Y+3.05, 5.2, 'corrug', (REDS, BLUS)[1-k], faces='NEWTB', solid_=False, grid=None)       # a roof over each corner
    for z in (19.9,): box(0, x0+(.3 if not k else 2.0), H_Y, 20.9, x0+(1.3 if not k else 3.0), H_Y+.75, 21.7, 'crate', GRNS*1.1, faces='NSEWT', fit=(.5, .5, 31.5, 31.5))
    box(0, 57.5 if k else 1.3, H_Y, .1, 58.7 if k else 2.5, H_Y+.75, .9, 'crate', GRNS*1.1, faces='NEWT', fit=(.5, .5, 31.5, 31.5))
# ladders, one in each of four gaps
LAD = np.array((1.0, .74, .16))
def ladder(x, z, n):
    X = n[0] != 0
    for s in (-.34, .34): box(0, x+s-.06, 0, z-.06, x+s+.06, H_Y+1.25, z+.06, 'solid', LAD, faces='NSEW', solid_=False, grid=30)        # seen from above and behind as well as from the yard
    box(0, x-.40, H_Y+1.25, z-.06, x+.40, H_Y+1.37, z+.06, 'solid', LAD, faces='NSTB', solid_=False)
    for i in range(12): y = .45+i*.62; [surf(0, 'solid', (x-.28*d, y, z+.03*d), (0, 0, d), .56, .10, LAD*.9, grid=None) for d in (1, -1)]
for a in ((18.9, 3.5, (0, 1)), (41.1, 3.5, (0, 1)), (1.65, 23.2, (0, 1)), (58.35, 23.2, (0, 1))): ladder(*a)
# ---- the yard
def cont(x0, z0, x1, z1, t, h=2.6): box(0, x0, 0, z0, x1, h, z1, 'corrug', t, faces='NSEWT', grid=13)
def low(x0, z0, x1, z1, h=1.2, t=W1): box(0, x0, 0, z0, x1, h, z1, 'brick', t, faces='NSEWT')
def cr(x, z, s, y=0, t=W1): box(0, x, y, z, x+s, y+s, z+s, 'crate', t, faces='NSEWT', fit=(.5, .5, 31.5, 31.5))
for c in ((8, 12, 14, 14.5, REDS), (22, 17, 28, 19.5, BLUS), (34, 9.5, 36.5, 15.5, GRNS), (45, 15, 51, 17.5, OCH), (26, 43, 32, 45.5, REDS), (52.5, 30.5, 55, 36.5, GREY), (4, 29.5, 6.5, 35.5, BLUS)): cont(*c)
for w in ((17, 9.2, 20, 9.6), (29.5, 12, 32.5, 12.4), (39.5, 20, 43, 20.4), (53, 10.6, 55.6, 11), (14, 31, 17.5, 31.4), (41, 31.4, 44.5, 31.8), (28, 30, 31.5, 30.4)): low(*w)
for c in ((6, 19.2, 1.2), (7.2, 19.4, 1.0), (31.2, 20.6, 1.25), (53, 21.2, 1.25), (51.9, 21.3, 1.), (16, 20.8, 1.25), (20.5, 43, 1.3), (40, 42.4, 1.3), (41.3, 42.6, 1.)): cr(*c)
def wag(x0, x1, t):
    z0, z1 = 35.9, 38.5; box(0, x0, .6, z0, x1, 3.0, z1, 'corrug', t, faces='NSEWT', grid=7.5, solid_=False); solid(x0, 0, z0, x1, 3.0, z1)
    box(0, x0-.15, .35, z0+.2, x1+.15, .6, z1-.2, 'solid', (.3, .28, .28), faces='SEW', solid_=False)
    for x in (x0+1, x1-1): box(0, x-.4, .05, z0+.05, x+.4, .7, z0+.1, 'solid', (.45, .2, .16), faces='SEW', solid_=False)
wag(10, 17, GRNS); wag(18, 25, REDS); wag(35.5, 42.5, OCH); wag(43.5, 48.5, BLUS)
cyl(0, 30, 39.6, 3.6, 7.2, 1.7, 'metal', (1.1, .95, .85), 9, True, False); solid(28.6, 3.6, 38.2, 31.4, 7.2, 41)
for x, z in ((28.9, 38.5), (31.1, 38.5), (28.9, 40.7), (31.1, 40.7)): box(0, x-.1, 0, z-.1, x+.1, 3.6, z+.1, 'metal', IRON, faces='SEW', solid_=False)
# ---- sheds along the far side, open in front and dark inside, where the raiders come from
DK = np.array((.30, .27, .27))
def shed(x0, x1, h, d0, d1, mat, t, dh=3.2):
    Z = 47.; surf(0, mat, (x1, 0, Z), (0, 0, -1), x1-x0, h, t, grid=11, holes=((x1-d1, x1-d0, 0, dh),)); solid(x0, 0, Z, d0, h, Z+.4); solid(d1, 0, Z, x1, h, Z+.4); solid(d0, dh, Z, d1, h, Z+.4)
    surf(0, 'corrug', (x0, h, Z), (0, 1, 0), x1-x0, D_-Z, t*.9, grid=10); solid(x0, h-.3, Z, x1, h, D_, True); surf(0, 'solid', (x1, 0, D_-.2), (0, 0, -1), x1-x0, dh+.6, DK*.55, grid=None)
    surf(0, 'solid', (x0, 0, Z+.05), (0, 1, 0), x1-x0, D_-Z, DK, grid=None)
    for x, n in ((x0+.02, 1), (x1-.02, -1)): surf(0, 'solid', (x, 0, D_ if n > 0 else Z), (n, 0, 0), D_-Z, dh+.6, DK*.7, grid=None)
    box(0, d0-.2, 0, Z-.06, d0, dh+.2, Z, 'metal', YEL, faces='SEW', solid_=False); box(0, d1, 0, Z-.06, d1+.2, dh+.2, Z, 'metal', YEL, faces='SEW', solid_=False)
shed(0, 22, 5.6, 9.5, 13, 'corrug', np.array((.95, 1.05, .9))); shed(22, 38, 4.6, 28.2, 31.8, 'brick', W1); shed(38, 60, 5.6, 47, 50.5, 'corrug', np.array((1.15, .95, .8)))
# what the marksmen on the roofs keep behind (VENT in src/line.c)
for x, h, t in ((4, 5.6, GREY), (11, 5.6, GREY), (18, 5.6, GREY), (26, 4.6, IRON), (34, 4.6, IRON), (42, 5.6, GREY), (49, 5.6, GREY), (56, 5.6, GREY)): box(0, x-.8, h, 48.7, x+.8, h+1.55, 49.6, 'metal', t, faces='NSEWT', grid=None); box(0, x-.9, h+1.55, 48.6, x+.9, h+1.65, 49.7, 'solid', t*.45, faces='SEW', solid_=False)
for x, z in ((20.5, 24.2), (39.5, 28.6)): box(0, x-.09, 0, z-.09, x+.09, 6.4, z+.09, 'metal', IRON, faces='NSEW', solid_=False); lamp(x, 6.3, z-.5, (1., .74, .44), 9); cyl(0, x, z-.5, 6.25, 6.45, .3, 'solid', (.35, .42, .36), 8, True, False, .1)
