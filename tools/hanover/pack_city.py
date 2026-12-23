"""Compact roads.json + buildings.json for the game (gzipped JSON, integers in cm)."""
from datadir import DATA
import json, gzip
from geo import *
r = json.load(open(f'{DATA}/mid/roads.json')); names = sorted({e['n'] for e in r['edges']}); ix = {n: i for i, n in enumerate(names)}; c = lambda v: int(round(v * 100))
E = []
for e in r['edges']:
    q = [[c(v) for v in p] for p in e['p']]; d = q[0] + [b - a for p, s in zip(q, q[1:]) for a, b in zip(p, s)]
    E.append([e['a'], e['b'], e['c'], ix[e['n']], c(e['w']), e['l'], e['g'], e['u'], e['v'], e['o'], e['br'], e['s'], d])
N = [[c(n[0]), c(n[1]), c(n[2]), {'traffic_signals': 1, 'stop': 2}.get(n[3], 0)] for n in r['nodes']]
def out(n, o): b = gzip.compress(json.dumps(o, separators=(',', ':')).encode(), 9, mtime=0); open(f'{OUT}/{n}.json.gz', 'wb').write(b); print(n, len(b) // 1000, 'kB')
out('roads', dict(names=names, nodes=N, edges=E))
B = []
for b in json.load(open(f'{DATA}/mid/buildings.json')):
    o = [b['k'], c(b['y']), c(b['lo']), c(b['f']), c(b['dr']), b['dt'] | b['u'] << 1 | (b['s'] == 'n' or b['k'] == 'house' and 1655 < b['R'][0][0] < 2360 and -1310 < b['R'][0][1] < -790) << 2, [[c(v) for v in w[:4]] + [int(round(w[4] * 1e4)), w[5], c(w[6]), c(w[7])] for w in b['R']], [c(v) for p in b['p'] for v in p]]
    x = {k: b[k] for k in ('n', 'shops', 'no', 'lv', 'mat', 'rc') if k in b}; B.append(o + ([x] if x else []))
out('buildings', B)
