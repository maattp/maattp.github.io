"""16 CC0 Poly Haven scans -> apps/hanover/tex/{i}c.webp (colour) and {i}n.webp (normal xy, roughness), 1024 px, plus means.json (linear)."""
import requests, io, json, os, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from geo import *
L = 'leafy_grass forest_leaves_03 farm_soil gravel_floor asphalt_04 brushed_concrete dirt_floor brick_wall_006 brown_brick_02 corrugated_iron weathered_plank_siding grey_roof_01 tree_bark_03 concrete_block_wall asphalt_02 pine_bark'.split()
D = f'{APP}/tex'; os.makedirs(D, exist_ok=True)
def one(i):
    n = L[i]; f = requests.get(f'https://api.polyhaven.com/files/{n}', timeout=40).json(); get = lambda k: Image.open(io.BytesIO(requests.get(f[k]['1k']['jpg']['url'], timeout=60).content))
    c = get('Diffuse').convert('RGB').resize((1024, 1024)); nk = 'nor_gl'; no = np.asarray(get(nk).convert('RGB').resize((1024, 1024))); rk = next((k for k in ('Rough', 'rough') if k in f), None)
    ro = np.asarray(get(rk).convert('L').resize((1024, 1024))) if rk else np.asarray(get('arm').convert('RGB').resize((1024, 1024)))[..., 1]
    c.save(f'{D}/{i}c.webp', quality=82, method=6); Image.fromarray(np.dstack([no[..., 0], no[..., 1], ro])).save(f'{D}/{i}n.webp', quality=86, method=6)
    a = np.asarray(c) / 255.; return [round(float(v), 4) for v in np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).mean((0, 1))]
with ThreadPoolExecutor(8) as p: json.dump(dict(names=L, mean=list(p.map(one, range(len(L))))), open(f'{D}/means.json', 'w'))
