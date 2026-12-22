"""Takes out the buildings that are not buildings: standing corn, scrub and hedge trees that the lidar step took for barns and houses. Sets gone=1 in apps/hanover/data/buildings.json.gz (kept in the list, other files count by position).
Run after build_buildings.py, next to clear_roads.py; a second run changes nothing. The list is lanes/gone.json: found from height, roughness and colour in lidar and aerial photo, then looked through by eye."""
import gzip, json, os
H = os.path.dirname(os.path.abspath(__file__)); F = f'{H}/../../apps/hanover/data/buildings.json.gz'; B = json.loads(gzip.open(F).read()); n = 0
for i in json.load(open(f'{H}/lanes/gone.json')):
    b = B[i]
    while len(b) < 9: b.append({})
    if not (b[8] or {}).get('gone'): b[8] = {**(b[8] or {}), 'gone': 1}; n += 1
open(F, 'wb').write(gzip.compress(json.dumps(B, separators=(',', ':')).encode(), 9, mtime=0)); print(n, 'taken out')
