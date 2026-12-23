"""Download chosen Objaverse GLBs to data/obja/glb/<name>.glb"""
from datadir import DATA
import json, gzip, glob, os, requests
from concurrent.futures import ThreadPoolExecutor
from geo import *
W = dict(f150='79ebd5ca', ram='5b389805', model3='5ef9b845', civic='ff844e29', tucson='7674a3bd', q7='65917c52', bronco='0876db48', suburban='49c2a07d', compass='e4087350', passat='f946c79a', camaro='e0dc72a5', corvette='790c40cc', cruze='c532af3f', mustang='c3be292e', sprinter='f69de131', civil='8ff2a13f', cascadia='280b6d7e', dump='b4c755ea', cessna='e104f0a6', cessnab='8e8d0a8e', piper='ba310f1e', crownvic='9f30d360', explorer='8b34e0df', tractor='278fc1e0', sedan10='7fd6e157', suvgen='2866efdf', pack='20f9af9b', pickup90='6c48c94b', harley='15e67a30')
D = f'{DATA}/obja/glb'; os.makedirs(D, exist_ok=True)
H = {x['uid'][:8]: x for f in glob.glob(f'{DATA}/obja/hits*.json') for x in json.load(open(f))}
B = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
P = json.loads(gzip.decompress(requests.get(B + 'object-paths.json.gz', timeout=120).content))
def g(kv):
    n, u = kv; h = H.get(u)
    if not h: return n, 'no record'
    f = f'{D}/{n}.glb'
    if not os.path.exists(f): open(f, 'wb').write(requests.get(B + P[h['uid']], timeout=240).content)
    return n, h['name'], h['user'], h['lic'], round(os.path.getsize(f) / 1e6, 1)
with ThreadPoolExecutor(5) as p: r = list(p.map(g, W.items()))
json.dump(r, open(f'{DATA}/obja/credits.json', 'w'), indent=0)
for x in r: print(*x)
