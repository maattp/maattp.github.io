"""OpenStreetMap with the strip in the east (raw/east/osm.json), joined to the rest by id. frame() is what the moved square is built from (FRAME=east, see geo.py), whole() the entire map as build_surfaces.py wants it."""
from datadir import DATA
import json, os
import numpy as np
from geo import *
from south_osm import osm, streets_of
WEST, TOP = 9000, 92 * 10 ** 14      # the moved square is filled from here on, everything further west is known already; made-up ids
EXTRA = os.path.join(DATA, 'east', 'raw', 'extra.json')
def joined(o, more):
    seen = {(e['type'], e['id']): i for i, e in enumerate(o)}
    for e in more:
        k = (e['type'], e['id']); i = seen.get(k)
        if i is None: seen[k] = len(o); o.append(e)
        elif 'tags' in e and 'tags' not in o[i]: o[i] = {**o[i], **e}
    return o
def whole(): return joined(osm(), json.load(open(f'{RAW}/east/osm.json'))['elements'] + json.load(open(EXTRA)))
def frame():
    o = joined(osm(streets=False), json.load(open(f'{RAW}/east/osm.json'))['elements']); n0 = len(o); N, top = streets_of(o, f'{RAW}/east/segments.json', TOP, ('residential', 'unclassified', 'tertiary', 'secondary', 'primary'))      # the 'unknown' ones round Durham are power lines and old railway
    made = o[n0:]
    # roads that leave the map end at its edge, and the ones that ended at the old edge south of z = HALF get the same junction there again (south_osm.py cut them)
    a, b = HALF - 24.5, EAST - 24.5; LINE = [(0, a, lambda p: p[1] > HALF), (0, b, lambda p: True), (1, 24.5 - HALF, lambda p: p[0] > a), (1, SOUTH - 24.5, lambda p: True)]; more = []; cut = [0] * 4
    for w in o:
        if w['type'] != 'way' or w.get('tags', {}).get('highway') not in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential'): continue
        s = [i for i in w['nodes'] if i in N]; parts = [[]]
        for i, j in zip(s, s[1:] + [None]):
            parts[-1].append(i)
            if j is None: break
            p, q = np.array(N[i]), np.array(N[j]); X = []
            for k, (c, v, ok) in enumerate(LINE):
                if (p[c] <= v) == (q[c] <= v): continue
                u = [0., 1.] if p[c] <= v else [1., 0.]      # u[0] inside, u[1] outside: the same halving as in south_osm.py, for the same point to the last digit
                for _ in range(40): m = (u[0] + u[1]) / 2; u[int((p + (q - p) * m)[c] > v)] = m
                x = p + (q - p) * u[0]
                if ok(x) and x[0] > WEST: X.append((u[0], k, x))
            for _, k, x in sorted(X, key=lambda t: t[0]):
                top += 1; lon, lat = w2ll(*x); more.append(dict(type='node', id=top, lon=float(lon), lat=float(lat))); parts[-1].append(top); parts.append([top]); cut[k] += 1
        if len(parts) > 1:
            w['nodes'] = parts[0]
            for q in parts[1:]: top += 1; more.append(dict(type='way', id=top, nodes=q, tags=w['tags']))
    print('roads cut at the old edge, east, north, south:', cut); json.dump(made + more, open(EXTRA, 'w')); o += more; N.update({e['id']: ll2w(e['lon'], e['lat']) for e in more if e['type'] == 'node'})
    # only what lies in the east or belongs to something that does
    here = {i for i, p in N.items() if p[0] > WEST}; W = {w['id'] for w in o if w['type'] == 'way' and any(i in here for i in w['nodes'])}; R = [r for r in o if r['type'] == 'relation' and any(m['type'] == 'way' and m['ref'] in W for m in r['members'])]
    for r in R: W |= {m['ref'] for m in r['members'] if m['type'] == 'way'}
    keep = here | {i for w in o if w['type'] == 'way' and w['id'] in W for i in w['nodes']}; R = {r['id'] for r in R}; return [e for e in o if e['id'] in {'node': keep, 'way': W, 'relation': R}[e['type']]]
