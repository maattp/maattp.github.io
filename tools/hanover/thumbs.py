"""Contact sheet of Objaverse thumbnails. usage: thumbs.py out.jpg uid8 uid8 ..."""
from datadir import DATA
import sys, json, io, requests
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
from geo import *
import glob
H = {x['uid'][:8]: x for f in glob.glob(f'{DATA}/obja/hits*.json') for x in json.load(open(f))}
def g(u):
    try: return u, Image.open(io.BytesIO(requests.get(H[u]['thumb'], timeout=20).content)).convert('RGB').resize((320, 180))
    except Exception as e: return u, Image.new('RGB', (320, 180), 'red')
us = [u for u in sys.argv[2:] if u in H]
with ThreadPoolExecutor(12) as p: r = list(p.map(g, us))
C = 5; im = Image.new('RGB', (C * 320, -(-len(r) // C) * 200)); d = ImageDraw.Draw(im)
for i, (u, t) in enumerate(r):
    x, y = i % C * 320, i // C * 200; im.paste(t, (x, y)); d.text((x + 4, y + 184), f"{u} {H[u]['name'][:34]} {H[u]['faces']//1000}k", fill='white')
im.save(sys.argv[1], quality=85)
