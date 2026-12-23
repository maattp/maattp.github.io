"""Roof colour of every building in town, and above-ground pools, from the 25 cm aerial photo.
out: apps/hanover/data/roofs.bin  = 4 bytes per building in buildings.json order: r, g, b (sRGB, median of the roof), 1 if measured
     apps/hanover/data/pools.json = [[x, z, width, depth, angle, 0 above ground / 1 in the ground, rounded / 2 in the ground, square], ...]"""
from datadir import DATA
import cv2, gzip, json, numpy as np
A = cv2.imread(DATA + '/raw/orthotown.tif', cv2.IMREAD_UNCHANGED)[:, :, :3][:, :, ::-1]; S, H = 4, 2560          # px per metre, half size
j = json.loads(gzip.open('../../apps/hanover/data/buildings.json.gz').read()); L = j
out = np.zeros((len(L), 4), 'u1'); occ = np.zeros(A.shape[:2], 'u1')
for i, b in enumerate(L):
    px = []
    for w in b[6]:
        x, z, ww, d, a = w[0] / 100, w[1] / 100, w[2] / 100, w[3] / 100, w[4] / 1e4
        if abs(x) > H - 30 or abs(z) > H - 30: continue
        box = cv2.boxPoints((((x + H) * S, (z + H) * S), (ww * S, d * S), np.degrees(a))).astype('i4'); cv2.fillPoly(occ, [box], 1)
        m = np.zeros((int(np.ptp(box[:, 1])) + 3, int(np.ptp(box[:, 0])) + 3), 'u1'); o = box.min(0) - 1; bi = cv2.boxPoints((((x + H) * S - o[0], (z + H) * S - o[1]), (max(1, ww - 1.6) * S, max(1, d - 1.6) * S), np.degrees(a))).astype('i4'); cv2.fillPoly(m, [bi], 1)
        c = A[o[1]:o[1] + m.shape[0], o[0]:o[0] + m.shape[1]]; px.append(c[m[:c.shape[0], :c.shape[1]] > 0])
    if not px: continue
    p = np.concatenate(px).astype('f4')
    if len(p) < 40: continue
    l = p.sum(1); lo, hi = np.percentile(l, [45, 88]); out[i, :3] = np.median(p[(l >= lo) & (l <= hi)], 0); out[i, 3] = 1       # the sunlit slopes, without chimneys and trees
out.tofile('../../apps/hanover/data/roofs.bin'); print('extras', {k for b in L if len(b) > 8 and b[8] for k in b[8]}); print('measured', int(out[:, 3].sum())); np.save('shots-houses/roofs.npy', out)
hsv = cv2.cvtColor(A, cv2.COLOR_RGB2HSV); m = ((hsv[:, :, 0] > 84) & (hsv[:, :, 0] < 112) & (hsv[:, :, 1] > 70) & (hsv[:, :, 2] > 90)).astype('u1') & (1 - cv2.dilate(occ, np.ones((5, 5), 'u1')))
m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), 'u1')), cv2.MORPH_CLOSE, np.ones((9, 9), 'u1')); n, lab, st, ce = cv2.connectedComponentsWithStats(m); P = []
for k in range(1, n):
    a = st[k][4]
    if not 9 * 16 < a < 90 * 16: continue
    x, y, w, h = st[k][:4]; cs, _ = cv2.findContours((lab[y:y + h, x:x + w] == k).astype('u1'), 0, 2); c = max(cs, key=cv2.contourArea); (rx, ry), (rw, rh), ra = cv2.minAreaRect(c); rw += 1; rh += 1
    if rw < rh: rw, rh, ra = rh, rw, ra + 90
    f = a / (rw * rh)
    if rw / rh > 2.4 or f < .62: continue
    P.append([round((x + rx) / S - H, 1), round((y + ry) / S - H, 1), round(rw / S + .5, 1), round(rh / S + .5, 1), round(np.radians(ra), 2), int(f > .84 or rw / rh > 1.7 and rw > 34)])
print('pools', len(P)); T = []
for n, q in enumerate(P):
    x, z = q[:2]; 
    if abs(x) > H - 10 or abs(z) > H - 10: continue
    t = cv2.resize(A[int((z + H - 9) * S):int((z + H + 9) * S), int((x + H - 9) * S):int((x + H + 9) * S)], (200, 200)).copy(); cv2.putText(t, f'{n} {q[2]}x{q[3]} {"in" if q[5] else "up"}', (4, 16), 0, .5, (255, 255, 0), 1); T.append(t)
# looked at one by one: not pools / above ground / in the ground with square corners; the rest are in the ground and rounded
NOT, UP, SQ = {15, 16, 17, 19, 30, 34, 36, 42}, {0, 2, 3, 4, 5, 6, 8, 9, 14, 20, 21, 22, 28, 33, 39, 43}, {7, 11, 12, 23, 24, 25, 27, 35, 40, 41}
if len(P) != 44: raise SystemExit('the detections changed: look at the sheet and redo the three lists')
P = [q[:5] + [0 if n in UP else 2 if n in SQ else 1] for n, q in enumerate(P) if n not in NOT]; json.dump(P, open('../../apps/hanover/data/pools.json', 'w'), separators=(',', ':'))
while len(T) % 8: T.append(np.zeros((200, 200, 3), 'u1'))
cv2.imwrite('shots-houses/s.jpg', np.vstack([np.hstack(T[i:i + 8]) for i in range(0, len(T), 8)])[:, :, ::-1])
