"""Crop the aerial photo around a world point. usage: ocrop.py out x z half [size]"""
from datadir import DATA
import sys, os, numpy as np
from PIL import Image
D = DATA + '/raw/orthotown_tiles'; o, x, z, h = sys.argv[1], *map(float, sys.argv[2:5]); S = int(sys.argv[5]) if len(sys.argv) > 5 else 1000
p0, q0, n = int((x - h + 2560) * 4), int((z - h + 2560) * 4), int(h * 8); a = Image.new('RGB', (n, n))
for r in range(q0 // 1024, (q0 + n) // 1024 + 1):
    for c in range(p0 // 1024, (p0 + n) // 1024 + 1):
        f = f'{D}/{r}_{c}.jpg'
        if os.path.exists(f): a.paste(Image.open(f), (c * 1024 - p0, r * 1024 - q0))
a.resize((S, S), Image.LANCZOS).save(o)
