"""Draws the tracks from above: tools/sim.sh map OUT.png"""
import sys
from PIL import Image, ImageDraw
S, O = {}, {}
for l in sys.stdin:
    f = l.split()
    if f[0] == 'S': S.setdefault(int(f[1]), {}).setdefault(int(f[2]), []).append([float(x) for x in f[3:]])
    else: O.setdefault(int(f[1]), []).append((int(f[2]), float(f[3]), float(f[4])))
im = Image.new('RGB', (1840, 920), (40, 60, 44)); d = ImageDraw.Draw(im)
for t, R in S.items():
    ox, oy = (t % 4)*460+220, (t//4)*460+230; P = lambda x, z: (ox+x, oy+z)
    for r, s in R.items():
        for i, a in enumerate(s[:-1]):
            b = s[i+1]; fl = int(a[5]); c = (30, 90, 190) if fl & 4 else (120, 90, 60) if fl & 1024 else (190, 90, 220) if fl & 16 else (150, 220, 255) if fl & 32 else (90, 90, 90) if fl & 64 else (150, 150, 155)
            k = .6+min(a[2], 50)/100; c = tuple(int(x*k) for x in c)
            d.polygon([P(a[0]-a[6]*a[3], a[1]-a[7]*a[3]), P(a[0]+a[6]*a[4], a[1]+a[7]*a[4]), P(b[0]+b[6]*b[4], b[1]+b[7]*b[4]), P(b[0]-b[6]*b[3], b[1]-b[7]*b[3])], fill=c)
        for i in range(0, len(s), 20 if r == 0 else 10): d.text(P(s[i][0], s[i][1]), str(i), fill=(255, 255, 0) if r == 0 else (255, 120, 120))
    for k, x, z in O.get(t, []): d.ellipse([ox+x-2, oy+z-2, ox+x+2, oy+z+2], fill=[(255, 140, 0), (255, 0, 0), (0, 255, 255), (255, 230, 60), (255, 0, 255)][k])
im.save(sys.argv[1])
