"""OpenStreetMap with the strip in the west (raw/west/osm.json), joined to the rest by id: east_osm.py the other way round. frame() is what the moved square is built from (FRAME=west, see geo.py), whole() the entire map as build_surfaces.py wants it."""
from datadir import DATA
import json, os
import numpy as np
from geo import *
from south_osm import osm, streets_of
from east_osm import joined, whole as _whole
LIM, TOP = -9000, 94 * 10 ** 14      # the moved square is filled up to here, everything further east is known already; made-up ids
EXTRA = os.path.join(DATA, 'west', 'raw', 'extra.json')
def whole(): return joined(_whole(), json.load(open(f'{RAW}/west/osm.json'))['elements'] + json.load(open(EXTRA)))
def frame():
    o = joined(osm(streets=False), json.load(open(f'{RAW}/west/osm.json'))['elements']); n0 = len(o); N, top = streets_of(o, f'{RAW}/west/segments.json', TOP, ('residential', 'unclassified', 'tertiary', 'secondary', 'primary'))
    made = o[n0:]
    # roads that leave the map end at its edge, and the ones that ended at the old edge south of z = HALF get the same junction there again (south_osm.py cut them). axis, value, which side is inside, where it holds
    a, b = 24.5 - HALF, 24.5 - WEST; LINE = [(0, a, 1, lambda p: p[1] > HALF), (0, b, 1, lambda p: True), (1, 24.5 - HALF, 1, lambda p: p[0] < a), (1, SOUTH - 24.5, -1, lambda p: True)]; more = []; cut = [0] * 4
    for w in o:
        if w['type'] != 'way' or w.get('tags', {}).get('highway') not in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential'): continue
        s = [i for i in w['nodes'] if i in N]; parts = [[]]
        for i, j in zip(s, s[1:] + [None]):
            parts[-1].append(i)
            if j is None: break
            p, q = np.array(N[i]), np.array(N[j]); X = []
            for k, (c, v, g, ok) in enumerate(LINE):
                inn = lambda x: (x[c] - v) * g >= 0
                if inn(p) == inn(q): continue
                u, o_ = (0., 1.) if inn(p) else (1., 0.)      # u inside, o_ outside: the same halving as in south_osm.py, for the same point to the last digit
                for _ in range(40): m = (u + o_) / 2; u, o_ = (m, o_) if inn(p + (q - p) * m) else (u, m)
                x = p + (q - p) * u
                if ok(x) and x[0] < LIM: X.append((u, k, x))
            for _, k, x in sorted(X, key=lambda t: t[0]):
                top += 1; lon, lat = w2ll(*x); more.append(dict(type='node', id=top, lon=float(lon), lat=float(lat))); parts[-1].append(top); parts.append([top]); cut[k] += 1
        if len(parts) > 1:
            w['nodes'] = parts[0]
            for q in parts[1:]: top += 1; more.append(dict(type='way', id=top, nodes=q, tags=w['tags']))
    print('roads cut at the old edge, west, north, south:', cut); json.dump(made + more, open(EXTRA, 'w')); o += more; N.update({e['id']: ll2w(e['lon'], e['lat']) for e in more if e['type'] == 'node'})
    # only what lies in the west or belongs to something that does
    here = {i for i, p in N.items() if p[0] < LIM}; W = {w['id'] for w in o if w['type'] == 'way' and any(i in here for i in w['nodes'])}; R = [r for r in o if r['type'] == 'relation' and any(m['type'] == 'way' and m['ref'] in W for m in r['members'])]
    for r in R: W |= {m['ref'] for m in r['members'] if m['type'] == 'way'}
    keep = here | {i for w in o if w['type'] == 'way' and w['id'] in W for i in w['nodes']}; R = {r['id'] for r in R}; return [e for e in o if e['id'] in {'node': keep, 'way': W, 'relation': R}[e['type']]]
