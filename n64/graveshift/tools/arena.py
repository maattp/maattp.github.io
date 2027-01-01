# THE ROUNDHOUSE: the arena for one against one, run by mapgen.py in place of station.py. 30 x 26 m, the same seen from either end:
# everything is placed twice, turned half a circle round the middle. Three ways across the centre, one above the other.
#   y 3.2  galleries along the south and north walls, joined by a high bridge     y 0  the yard, with a turntable bridge over the pit     y -2.4  the pit, and a tunnel out of each side
W_, D_, UP, DN = 30., 26., 3.2, -2.4
GRID = 3.3
# ---- the yard, cut open for the pit and for the tunnels' stairs
CON = np.array((1.06, 1.02, .98))
deck2(0, 0, 30, 8, 0, 'concrete', tint=CON); deck2(0, 8, 2.6, 18, 0, 'concrete', tint=CON); deck2(4.4, 8, 10, 18, 0, 'concrete', tint=CON); deck2(2.6, 8, 4.4, 13.8, 0, 'concrete', tint=CON)
# ---- outer walls
TOP = 6.4
for k in (0, 1):
    t = (RUST, TEAL)[k]; z = D_ if k else 0; n = (0, 0, -1 if k else 1); o = lambda y: (W_ if k else 0, y, z); surf(0, 'tile', o(0), n, W_, 1.2, t*1.05); surf(0, 'brick', o(1.2), n, W_, UP-1.5, W1); surf(0, 'plaster', o(UP), n, W_, TOP-UP, SAND if k == 0 else np.array((.95, 1.02, 1.02)))
    x = W_ if k else 0; n = (-1 if k else 1, 0, 0); o = lambda y: (x, y, 0 if k else D_); surf(0, 'tile', o(0), n, D_, 1.2, np.array((1., .98, .92))); surf(0, 'brick', o(1.2), n, D_, TOP-1.2, W1)
for a in ((-.4, 0, -.4, 30.4, TOP, 0), (-.4, 0, 26, 30.4, TOP, 26.4), (-.4, 0, 0, 0, TOP, 26), (30, 0, 0, 30.4, TOP, 26)): solid(*a)
face2('window', (.03, 2.6, 15.6), (1, 0, 0), 5.2, 2.6, grid=None, fit=(0, 0, 128, 64), emis=True)
# ---- galleries: brick arcades below, planks and lamps above, a tin roof over them
for k in (0, 1):
    a, b, c, d = R4(k, 0, 0, 30, 5); t = (WARM, np.array((.84, .98, 1.02)))[k]; deck(a, b, c, d, UP, 'planks', t, .25, 'planks', (.95, .88, .8)); ceil(0, 'corrug', a, b, c, d, TOP-.2, (1., .95, .88), e=0); solid(a, TOP-.2, b, c, TOP, d)
face2('panel', (0, UP-.25, 5), (0, 0, 1), 30, .25, (1.5, .8, .5), (.5, 1.1, 1.3), grid=4); face2('panel', (0, TOP-.55, 5), (0, 0, 1), 30, .55, (1.5, .8, .5), (.5, 1.1, 1.3), grid=4, scale=(32, 58))
for x in (4.9, 10.4, 19.6, 25.1): bx2(x-.16, 0, 4.64, x+.16, UP-.25, 4.96, 'metal', (1.5, .9, .6), (.55, 1.1, 1.3), faces='NSEW'); bx2(x-.07, UP, 4.82, x+.07, TOP-.5, 4.96, 'metal', (1.5, .9, .6), (.55, 1.1, 1.3), faces='NSEW', solid_=False)
stairs2(0, 5, 2.2, 11, 0, UP, 'z', -1, (1,), 11); stairs2(27.8, 5, 30, 11, 0, UP, 'z', -1, (-1,), 11)
for a, b in ((2.2, 6.6), (8.6, 13.8), (16.2, 21.4), (23.4, 27.8)): rail2('z', 4.93, a, b, UP)
# cover below: two brick piers that stagger the long view, and a boiler between them
bx2(8.6, 0, 0, 9.0, UP-.25, 2.5, 'brick', faces='NEW', grid=3.3); bx2(20.6, 0, 2.4, 21.0, UP-.25, 4.6, 'brick', faces='NSEW', grid=3.3)
bx2(13.2, 0, 0, 16.8, 1.9, 1.5, 'metal', (1.3, .55, .4), (.45, .85, 1.1), faces='NEWT', grid=3.3)
# cover above: an office box in the middle and crates either side
bx2(13.6, UP, 0, 16.4, UP+2.2, 2.0, 'panel', (1.3, 1.1, .95), faces='NEWT', grid=3.3); face2('window', (14.2, UP+1.0, 2.03), (0, 0, 1), 1.6, .9, grid=None, fit=(0, 0, 42, 21), emis=True)
CR = dict(fit=(.5, .5, 31.5, 31.5))
for x, y, z, s in ((9.0, UP, .5, 1.2), (9.2, UP+1.2, .6, .9), (21.6, UP, 3.0, 1.2), (4.6, UP, .2, 1.0), (4.4, 0, .3, 1.2), (25.0, 0, 2.9, 1.1), (8.4, 0, 18.6, 1.2), (8.5, 1.2, 18.7, .9), (5.0, 0, 19.0, 1.1)): bx2(x, y, z, x+s, y+s, z+s, 'crate', **CR)
# ---- the high bridge
deck(13.8, 5, 16.2, 21, UP, 'steel', (1.1, 1.1, 1.1), .2, 'steel', (.75, .75, .75)); face2('metal', (13.8, UP-.2, 5), (-1, 0, 0), 16, .2, (1.5, 1.1, .4))
rail2('x', 13.85, 5, 11.6, UP); rail2('x', 13.85, 14.4, 21, UP)
for x in (13.9, 15.9): bx2(x, 0, 7.5, x+.2, UP-.2, 7.7, 'metal', (1.5, 1.1, .4), faces='NSEW')
# ---- the turntable over the pit
deck(10, 11.7, 20, 14.3, 0, 'planks', (1.15, 1., .88), .3, 'steel', (.7, .7, .7)); face2('metal', (20, -.3, 11.7), (0, 0, -1), 10, .3, (1.5, .7, .35))
for z in (12.25, 13.65): box(0, 10, 0, z, 20, .07, z+.09, 'metal', (1.3, 1.1, .95), faces='NST', solid_=False, grid=8)
# ---- the pit
solid(-.01, DN-.3, 8, 30.01, DN, 18, True); surf(0, 'concrete', (10, DN, 8), (0, 1, 0), 10, 10, (.96, .9, .84)); face2('concrete', (2.6, DN, 11.8), (0, 1, 0), 0, 0) if 0 else None
surf(0, 'concrete', (2.6, DN, 11.8), (0, 1, 0), 7.4, 2.0, (.96, .9, .84)); surf(0, 'concrete', (20, DN, 12.2), (0, 1, 0), 7.4, 2.0, (.96, .9, .84))
face2('brick', (10, DN, 18), (1, 0, 0), 10, -DN, SAND, holes=[(4.2, 6.2, 0, 2.1)]); face2('brick', (10, DN, 8), (0, 0, 1), 10, -DN, SAND)
for k in (0, 1): solid(*[(10, DN, 7.6), (10, DN, 18)][k], *[(20, -.3, 8), (20, -.3, 18.4)][k])
stairs2(10, 8, 15, 9.8, DN, 0, 'x', -1, (1,), 9)
bx2(16.6, DN, 9.4, 17.8, DN+1.2, 10.6, 'crate', **CR); cyl2(18.9, 9.2, DN, DN+.92, .31, 'metal', (1.4, .6, .35), 8)
face2('solid', (9.96, -.005, 8), (0, 1, 0), 0, 0) if 0 else None
# ---- a tunnel west and one east, with stairs up to the yard
T_ = dict(tint=(1.02, 1.1, 1.08))
face2('tile', (2.6, DN, 11.8), (0, 0, 1), 7.4, 2.1, **T_); face2('tile', (10, DN, 13.8), (0, 0, -1), 5.6, 2.1, **T_); face2('tile', (2.6, DN, 18), (1, 0, 0), 6.2, -DN, **T_); face2('tile', (4.4, DN, 13.8), (-1, 0, 0), 4.2, -DN, **T_); face2('concrete', (2.6, -.3, 13.8), (0, 0, 1), 1.8, .3)
surf(0, 'concrete', (10, -.3, 11.8), (0, -1, 0), 7.4, 2.0, (.9, .9, .9)); surf(0, 'concrete', (27.4, -.3, 12.2), (0, -1, 0), 7.4, 2.0, (.9, .9, .9))
for a in ((0, 8, 10, 11.8), (4.4, 13.8, 10, 18), (0, 11.8, 2.6, 18)): (lambda r: solid(r[0], DN, r[1], r[2], -.3, r[3]))(a); (lambda r: solid(r[0], DN, r[1], r[2], -.3, r[3]))(R4(1, *a))
stairs2(2.6, 13.8, 4.4, 18, DN, 0, 'z', 1, (), 9, 'steel'); rail2('x', 4.45, 13.8, 18, 0); rail2('x', 2.55, 13.8, 18, 0); rail2('z', 13.75, 2.6, 4.4, 0)
# ---- cover in the yard
bx2(5.2, 0, 6.6, 7.6, 2.5, 10.6, 'corrug', (1.5, .62, .42), (.45, .85, 1.25), grid=3.3); cyl2(7.3, 15.9, 0, 2.6, 1.05, 'metal', (.75, 1.1, .85), 10); cyl2(7.3, 15.9, 2.6, 2.9, 1.1, 'solid', (.3, .36, .34), 10, True, False, .3)
for x, z, c in ((1.0, 12.4, (1.4, .6, .35)), (1.5, 13.0, (.5, .9, 1.1)), (9.4, 10.9, (.6, 1.1, .6)), (11.2, 6.2, (1.4, .6, .35))): cyl2(x, z, 0, .92, .31, 'metal', c, 8)
# ---- light, signs
for x in (6.2, 12, 18.6, 24): lamp2(x, UP-.5, 2.6, (1., .70, .40), 5.5, (.50, .85, 1.0))
for x in (7, 15, 23): lamp2(x, TOP-.5, 3.1, (1., .78, .5), 6, (.62, .88, 1.0))
lamp2(6, -.36, 12.8, (1., .8, .5), 5, (.55, .9, 1.)); lamp2(12.4, -.36, 13, (1., .85, .55), 6); lamp2(18, UP+2.4, 4.9, (.9, .8, .6), 7) if 0 else None
face2('sign', (18.4, 4.3, .04), (0, 0, 1), 3, 1.5, grid=None, fit=(.5, .5, 63.5, 31.5))
for k, p, n in ((1, (10.6, 1.9, 0), (0, 0, 1)), (3, (18.6, 1.9, 0), (0, 0, 1)), (2, (0, 1.9, 24), (1, 0, 0)), (0, (6.9, 4.9, 0), (0, 0, 1))): poster(0, k, p, n, 1.1); poster(0, k, (W_-p[0], p[1], D_-p[2]), (-n[0], 0, -n[2]), 1.1)
