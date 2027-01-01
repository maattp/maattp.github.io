# SIGNAL HILL: 60 x 24 m of railway cutting for long shots, run by mapgen.py. The same seen from either end, like the Roundhouse (whose helpers it borrows).
# Each end has a signal tower (y 4.4) and a bank (y 2.2). Wagons, walls and two trenches (y -2) cover the way across, a gantry (y 4.4) crosses the middle.
W_, D_, TW, BK, TR = 60., 24., 4.4, 2.2, -2.
GRS, ROCK, G_ = np.array((1.05, 1.02, .9)), np.array((1.1, .95, .82)), 3.6
CR = dict(fit=(.5, .5, 31.5, 31.5)); REDS, BLUS = np.array((1.5, .62, .42)), np.array((.45, .85, 1.3))
# ---- ground, cut for the trenches (x 16..44, and 4 m of steps at either end)
deck2(0, 0, 60, 2, 0, 'grass', tint=GRS, grid=G_); deck2(0, 2, 12, 4, 0, 'grass', tint=GRS, grid=G_); deck2(48, 2, 60, 4, 0, 'grass', tint=GRS, grid=G_); deck2(0, 4, 60, 8, 0, 'grass', tint=GRS, grid=G_); deck(0, 8, 60, 16, 0, 'gravel', (1.08, 1.02, .95), grid=G_)
for z in (9.0, 10.4, 13.5, 14.9): box(0, 0, 0, z, 60, .09, z+.09, 'metal', (1.3, 1.1, .95), faces='NST', solid_=False, grid=10)
# ---- the edges
for k in (0, 1):
    z = D_ if k else 0; surf(0, 'hedge', (W_ if k else 0, 0, z), (0, 0, -1 if k else 1), W_, 4.2, (1.25, 1.18, 1.05), grid=6, scale=(16, 7.6))
    x = W_ if k else 0; surf(0, 'brick', (x, 0, 0 if k else D_), (-1 if k else 1, 0, 0), D_, 5.0, (RUST, TEAL)[k], grid=4)
for a in ((-.4, 0, -.4, 60.4, 8, 0), (-.4, 0, 24, 60.4, 8, 24.4), (-.4, 0, 0, 0, 8, 24), (60, 0, 0, 60.4, 8, 24)): solid(*a)
# ---- trenches
for k in (0, 1):
    a, b, c, d = R4(k, 12, 2, 48, 4); solid(a, TR-.3, b, c, TR, d, True)
deck2(16, 2, 44, 4, TR, 'concrete', tint=(1., .92, .84), grid=G_)
face2('brick', (12, TR, 2), (0, 0, 1), 36, -TR, SAND, grid=G_); face2('brick', (48, TR, 4), (0, 0, -1), 36, -TR, SAND, grid=G_)
for z0, z1 in ((1.6, 2), (4, 4.4)):
    for k in (0, 1): r = R4(k, 12, z0, 48, z1); solid(r[0], TR, r[1], r[2], -.3, r[3])
stairs2(12, 2, 16, 4, TR, 0, 'x', -1, (), 8, 'steel'); stairs2(44, 2, 48, 4, TR, 0, 'x', 1, (), 8, 'steel')
for x in (20.5, 37.5): deck2(x, 2, x+2, 4, 0, 'planks', tint=WARM, thick=.15)
# ---- signal towers
tw = (1, 14, 7.4, 20)
for k in (0, 1):
    a, b, c, d = R4(k, *tw); col = (REDS, BLUS)[k]; deck(a, b, c, d, TW, 'planks', WARM, .25, 'planks', (.95, .88, .8)); box(0, a-.3, 7.0, b-.3, c+.3, 7.25, d+.3, 'corrug', col, faces='NSEWTB', grid=GRID)
bx2(1, TW-.25, 13.9, 7.5, TW, 14.0, 'solid', (.8, .3, .2), (.2, .45, .75), faces='SB', solid_=False); bx2(7.4, TW-.25, 14, 7.5, TW, 20, 'solid', (.8, .3, .2), (.2, .45, .75), faces='EB', solid_=False)
for z0, z1 in ((14, 18.1),): bx2(7.28, TW, z0, 7.4, TW+1.0, z1, 'panel', (1.4, 1.1, .9), (.7, 1., 1.2), faces='EWNST')
bx2(3.1, TW, 14, 7.28, TW+1.0, 14.12, 'panel', (1.4, 1.1, .9), (.7, 1., 1.2), faces='NST'); bx2(1, TW, 19.88, 7.4, TW+1.0, 20, 'panel', (1.4, 1.1, .9), (.7, 1., 1.2), faces='NST'); bx2(1, TW, 14, 1.12, 7.0, 20, 'panel', (1.3, 1.1, .95), (.8, 1., 1.15), faces='EW', grid=GRID)
for x, z in ((1.05, 14.05), (7.2, 14.05), (1.05, 19.75), (7.2, 19.75)): bx2(x, 0, z, x+.2, 7.0, z+.2, 'metal', (1.4, 1., .7), (.7, 1.05, 1.2), faces='NSEW', grid=3.5)
stairs2(1, 7, 3, 14, 0, TW, 'z', 1, (1,), 13); stairs2(7.4, 18.2, 14.4, 20, 0, TW, 'x', -1, (-1, 1), 13)
bx2(2.2, 0, 16, 5.6, 1.1, 17, 'crate', fit=(0, 0, 96, 32))
# ---- banks with a low wall along the front
bx2(0, 0, 0, 8, BK, 5, 'brick', SAND, (.95, 1., 1.02), top='grass', faces='NET', grid=G_)
for k in (0, 1): a, b, c, d = R4(k, 0, 0, 8, 5); solid(a, BK-.3, b, c, BK, d, True)
bx2(7.5, BK, 2.9, 8, BK+.95, 5, 'brick', faces='NSEWT', grid=G_); bx2(7.5, BK, 0, 8, BK+.95, .9, 'brick', faces='NSEWT', grid=G_); stairs2(8, 1.0, 12, 2.8, 0, BK, 'x', -1, (1, -1), 8, 'planks')
# ---- the gantry over the tracks, with steps from either side
deck(28.9, 5, 31.1, 19, TW, 'steel', (1.1, 1.1, 1.1), .2, 'steel', (.75, .75, .75), grid=3.5); face2('metal', (28.9, TW-.2, 5), (-1, 0, 0), 14, .2, (1.5, 1.1, .4), grid=5)
rail2('x', 28.95, 5, 11, TW); rail2('x', 28.95, 13, 19, TW); stairs2(31.1, 5, 38.1, 6.8, 0, TW, 'x', -1, (1, -1), 13, 'steel'); rail2('z', 5.05, 28.9, 31.1, TW); rail2('x', 31.05, 6.9, 7.0, TW) if 0 else None
for z in (7.2,): bx2(28.95, 0, z, 29.15, TW-.2, z+.2, 'metal', (1.5, 1.1, .4), faces='NSEW', grid=5); bx2(30.85, 0, z, 31.05, TW-.2, z+.2, 'metal', (1.5, 1.1, .4), faces='NSEW', grid=5)
bx2(29.0, TW, 11.1, 29.15, TW+1.1, 12.9, 'corrug', REDS, BLUS, faces='NSEWT')
# ---- wagons
def wagon(x0, x1, z0, z1, t, t2):
    bx2(x0, .5, z0, x1, 2.9, z1, 'corrug', t, t2, faces='NSEWTB', grid=GRID, solid_=False); bx2(x0-.15, .3, z0+.2, x1+.15, .5, z1-.2, 'solid', (.3, .28, .28), faces='NSEW', solid_=False)
    for k in (0, 1): a, b, c, d = R4(k, x0, z0, x1, z1); solid(a, 0, b, c, 2.9, d)
    for x in (x0+.9, x1-.9):
        for zz, f in ((z0+.05, 'S'), (z1-.05, 'N')): bx2(x-.4, .05, zz-.05, x+.4, .7, zz+.05, 'solid', (.45, .2, .16), faces=f+'EW', solid_=False)
wagon(15.5, 22.5, 12.9, 15.5, REDS, BLUS); wagon(24.3, 28.0, 12.9, 15.5, np.array((.8, 1.1, .8)), np.array((1.3, 1.1, .6)))
# ---- cover on the grass and between the tracks
for x0, z0, x1, z1, h in ((12.5, 5.6, 12.9, 8.0, 1.15), (19.0, 5.2, 22.0, 5.6, 1.15), (25.4, 5.6, 25.8, 8.6, 2.2), (10.2, 10.6, 10.6, 13.0, 1.15), (43.2, 5.2, 46.0, 5.6, 2.3), (17.0, 18.0, 17.4, 21.0, 2.2)): bx2(x0, 0, z0, x1, h, z1, 'brick', faces='NSEWT', grid=G_)
for x, y, z, s in ((16.6, 0, 7.4, 1.2), (16.8, 1.2, 7.5, .9), (30.9, 0, 21.0, 1.2), (21.4, 0, 16.6, 1.1), (9.0, 0, 7.2, 1.2), (34.5, 0, 12.3, 1.1)): bx2(x, y, z, x+s, y+s, z+s, 'crate', **CR)
for x, z, c in ((13.6, 9.6, (1.4, .6, .35)), (13.9, 10.3, (.5, .9, 1.1)), (23.2, 17.4, (1.4, .6, .35)), (40.2, 7.2, (.6, 1.1, .6))): cyl2(x, z, 0, .92, .31, 'metal', c, 7)
cyl2(52.5, 3.5, 2.4, 5.4, 1.5, 'metal', (1.0, .95, .9), 9, True, False); bx2(51.6, 0, 2.6, 53.4, 2.4, 4.4, 'brick', faces='NSEW', grid=G_)
for k in (0, 1): a, b, c, d = R4(k, 51.1, 2.1, 53.9, 4.9); solid(a, 2.4, b, c, 5.4, d)
# ---- light, signs
lamp2(4.2, 6.7, 17, (1., .78, .5), 6, (.6, .88, 1.)); lamp2(4.2, TW-.55, 17, (1., .72, .42), 5, (.5, .85, 1.));
face2('sign', (.04, 2.2, 12.6), (1, 0, 0), 3.2, 1.6, grid=None, fit=(.5, .5, 63.5, 31.5))
