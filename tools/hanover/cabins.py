"""What cockpit.js needs to draw the view from the driver's seat, written into the header of each vehicle: python cabins.py [name...]   Run after lamps.py; can be run again.
ws   [z, y of the foot of the windscreen, z, y of its top, half the width inside].  build_cars.py takes it from the slope of the glass and often runs down the hood, so it is listed here, read off the outline of the roof and hood in the plane of the driver.
eye  the driver's eyes.   mir  the two door mirrors [x, y, z of the middle of the glass, half width, half height].   shut  1 when there is no window behind, bed 1 on a pickup."""
import sys, os, gzip, json, struct, numpy as np
from ortho import read, C
WS = dict(ambulance=(-1.8, 1.36, -1.05, 1.88), bronco=(-.95, 1.42, -.55, 1.86), camaro=(-.8, 1.01, -.2, 1.29), cascadia=(-3.1, 2.16, -2.72, 2.95), civic=(-1.2, .98, -.3, 1.37), compass=(-1.05, 1.2, -.33, 1.57), corvette=(-1.08, .82, -.45, 1.13),
    crownvic=(-.85, 1.03, -.25, 1.41), cruze=(-.95, 1.0, -.3, 1.37), dump=(-2.6, 2.06, -2.46, 2.64), explorer=(-.97, 1.22, -.35, 1.64), f150=(-1.42, 1.35, -.95, 1.7), firetruck=(-4.22, 1.75, -3.98, 2.5), garbage=(-4.15, 1.75, -3.83, 2.55), minivan=(-1.5, 1.3, -.85, 1.72),
    model3=(-1.15, .9, -.2, 1.34), mustang=(-.72, .99, -.22, 1.28), passat=(-1.05, .95, -.3, 1.31), pickup90=(-.97, 1.41, -.6, 1.91), postvan=(-1.87, 1.46, -1.12, 2.03), q7=(-1.0, 1.23, -.42, 1.61), ram=(-1.38, 1.41, -.92, 1.73), schoolbus=(-2.36, 1.9, -2.12, 2.54),
    service=(-1.1, 1.46, -.55, 1.84), sprinter=(-1.78, 1.5, -1.28, 2.12), suburban=(-1.4, 1.33, -.72, 1.68), suvgen=(-1.1, 1.13, -.42, 1.46), towtruck=(-3.25, 1.68, -3.03, 2.4))
EYE = dict(firetruck=(-.63, 2.22, -3.36), towtruck=(-.52, 2.12, -2.42), dump=(-.42, 2.42, -1.95), cascadia=(-.56, 2.62, -2.3))
HW = dict(dump=.8); SHUT = 'ambulance postvan sprinter service firetruck garbage towtruck dump cascadia'.split(); BED = 'f150 ram pickup90'.split()
for n in sys.argv[1:] or WS:
    f = f'{C}/{n}.bin'; b = gzip.decompress(open(f, 'rb').read()); k, = struct.unpack('<I', b[:4]); h, R, I = read(n); e = list(EYE.get(n) or h['eye']); w = WS[n]; s = h['lods'][0][0]; P = R[np.unique(I[s[0]:s[0] + s[1]]), :6].copy().view('<i2').astype('f8') * h['s']
    q = P[(P[:, 2] > e[2] + .3) & (P[:, 2] < e[2] + .7) & (P[:, 1] > e[1] - .7) & (P[:, 1] < e[1])]; bw = min(np.percentile(abs(q[:, 0]), 99.5), h['ground'][0]); old = h.get('ws') or [0, 0, 0, 0, HW.get(n)]; hw = round(float(min(HW.get(n, old[4]), bw - .05)), 3); e[0] = -round(min(abs(e[0]), hw * .56), 3); mir = []
    for sd in (-1, 1):      # the housing is what stands out beyond the doors beside the windscreen; its glass is the rear face of its outer part
        q = P[(P[:, 0] * sd > bw + .05) & (P[:, 2] > w[2] - .75) & (P[:, 2] < min(e[2] + (.05 if h["hi"][1] > 2.3 else -.1), w[2] + (.65 if h["hi"][1] > 2.3 else .1))) & (P[:, 1] > w[1] - .13) & (P[:, 1] < e[1] + .5)]
        if len(q) < 8: continue
        lo, hi = q.min(0), q.max(0); x0, x1 = sorted((lo[0], hi[0])); q2 = q[abs(q[:, 0] - (x0 + x1) / 2) < (x1 - x0) / 2]; x0, x1 = (x0, x1 + .045) if sd < 0 else (x0 - .045, x1); mir.append([round(float(v), 3) for v in ((x0 + x1) / 2, (lo[1] + hi[1]) / 2, hi[2] + .004, max((x1 - x0) / 2 - .012, .05), max((hi[1] - lo[1]) / 2 - .012, .04))])
    if n == 'model3': mir[0] = [-mir[1][0], *mir[1][1:]]      # on the left a piece of the wheel arch was taken for the housing: the glass hung 19 cm behind it
    h['ws'] = [*w, hw]; h.update({'look': .2} if h['hi'][1] > 2.7 and n != 'schoolbus' or n == 'towtruck' else {'look': .13} if n == 'schoolbus' else {}); h['eye'] = e; h['mir'] = mir; h.pop('shut', 0); h.pop('bed', 0); h.update({'shut': 1} if n in SHUT else {'bed': 1} if n in BED else {}); j = json.dumps(h, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(f, 'wb').write(gzip.compress(struct.pack('<I', len(j)) + j + b[4 + k:], 9, mtime=0)); print(n, 'hw', hw, 'eye', e, mir)
