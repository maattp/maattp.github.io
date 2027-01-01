# Harlow Junction itself, run by mapgen.py.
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
floor(PLAT, 'concrete', 0, 14.4, 34, 19.6, 0, (1.08, 1.04, 1.), holes=[(-1, 99, 4.95, 99)]); floor(PLAT, 'gravel', 0, 19.6, 34, 25, 0); surf(PLAT, 'solid', (-.05, 0, 19.3), (0, 1, 0), 34.1, .35, (.95, .75, .22))
for z in (20.9, 22.7): box(PLAT, 0, 0, z, 34, .09, z+.09, 'metal', (1.3, 1.1, .95), faces='ST', solid_=False, grid=17)
fence = [(3.4, 'brick', (1.0, .95, .9))]
wall('x', -T, 0, 14.4, 25.4, 0, 3.4, [hw(16.6)], lo=(EXTW, fence, (14.4, 25.4)), hi=(PLAT, fence, (14.4, 25)), jamb=('brick', W1)); window(PLAT, EXTW, 'x', -T/2, 16.6, -1)
wall('z', 25, 25.4, 0, 40, 0, 3.4, lo=(PLAT, fence, (0, 34)))
box(PLAT, 0, 4.15, 14.4, 34, 4.4, 18.9, 'corrug', (.95, .85, .75), faces='T', solid_=True, grid=GRID); ceil(PLAT, 'planks', 0, 14.4, 34, 18.9, 4.15, (1.15, 1.05, .95), e=0); surf(PLAT, 'panel', (0, 3.9, 18.92), (0, 0, 1), 34, .55, (1.5, 1.35, 1.1), grid=8.5, scale=(32, 58))
for x in (3, 9.8, 16.6, 23.4, 30.2): cyl(PLAT, x, 18.5, 0, 4.15, .14, 'metal', (.75, 1.1, 1.0), 5, False); box(PLAT, x-.22, 0, 18.28, x+.22, .35, 18.72, 'metal', (.75, 1.1, 1.), faces='NSEWT', solid_=False)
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
        for e, nx in ((a, -1), (b, 1)):
            if e in (cx0, cx1): continue      # the end wall is there
            zz = min(z, z-nz*.1); surf(PLAT, 'solid', (e, .12, zz if nx < 0 else zz+.1), (nx, 0, 0), .1, 2.6, (.8, .7, .45), grid=None)
        solid(a, 0, min(z, z-nz*.1), b, 2.9, max(z, z-nz*.1))
    for a, b in dr: surf(PLAT, 'train', (b, 2.45, z) if nz < 0 else (a, 2.45, z), (0, 0, nz), b-a, .42, grid=None, fit=(0, 0, 64, 9)); surf(PLAT, 'solid', (a, 2.45, z-nz*.1) if nz < 0 else (b, 2.45, z-nz*.1), (0, 0, -nz), b-a, .2, (.5, .35, .2), grid=None); solid(a, 2.45, min(z, z-nz*.1), b, 2.9, max(z, z-nz*.1))
for x, nx in ((cx0, -1), (cx1, 1)): surf(PLAT, 'train', (x, .12, cz0 if nx < 0 else cz1), (nx, 0, 0), 3, 2.75, grid=None, fit=(0, 0, 64, 64)); surf(PLAT, 'trainin', (x-nx*.1, .12, cz1 if nx < 0 else cz0), (-nx, 0, 0), 3, 2.45, grid=None, fit=(0, 0, 64, 64)); solid(min(x, x-nx*.1), 0, cz0, max(x, x-nx*.1), 2.9, cz1)
surf(PLAT, 'planks', (cx0, .1, cz0), (0, 1, 0), 22, 3, (1., .85, .75)); solid(cx0, 0, cz0, cx1, .1, cz1, True)
surf(PLAT, 'panel', (cx1, 2.57, cz0), (0, -1, 0), 22, 3, (1.6, 1.5, 1.35)); box(PLAT, cx0-.1, 2.86, cz0-.12, cx1+.1, 2.98, cz1+.12, 'metal', (1.1, 1., .95), faces='NSEWTB', grid=11); box(PLAT, cx0+.4, 2.98, cz0+.5, cx1-.4, 3.2, cz1-.5, 'metal', (1.25, 1.15, 1.05), faces='NSEWT', grid=11)
for x in (7, 9.6, 12.2, 18.6, 21): box(PLAT, x, .1, 22.35, x+1.1, .55, 23.05, 'solid', (.30, .42, .32), faces='SEWT'); box(PLAT, x, .55, 22.9, x+1.1, 1.15, 23.08, 'solid', (.34, .48, .36), faces='ST', solid_=False)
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
for z in (lz-.75, lz+.68): box(SHED, 34.4, 0, z, 56, .07, z+.08, 'metal', (1.3, 1.1, .95), faces='ST', solid_=False, grid=17)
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
