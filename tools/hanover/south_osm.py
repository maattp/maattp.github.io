"""OpenStreetMap for the whole map: raw/osm.json, the rest of the southern strip joined to it by id, and streets that only Overture has."""
import json, os
import numpy as np
from shapely.geometry import LineString, Point
from geo import *
def streets_of(o, segments, top, KINDS=('residential', 'unclassified', 'tertiary', 'secondary', 'primary', 'unknown')):
    """Streets that only Overture has, put into o as ways of their own; made-up ids count up from top"""
    N = {e['id']: ll2w(e['lon'], e['lat']) for e in o if e['type'] == 'node' and 'lat' in e}; W = [(w['tags'].get('name'), LineString([N[i] for i in w['nodes'] if i in N])) for w in o if w['type'] == 'way' and 'highway' in w.get('tags', {}) and sum(i in N for i in w['nodes']) > 1]
    def known(name, g):      # most of it lies within a few metres of an OSM way: of the same name if it has one, of any if not
        n = max(4, int(g.length / 10)); P = [g.interpolate(i / n, normalized=True) for i in range(n + 1)]; L = [l for k, l in W if (name is None or k == name) and l.distance(g) < 8]; return sum(any(l.distance(p) < 8 for l in L) for p in P) > .5 * len(P)
    for s in json.load(open(segments)):
        if s['c'] not in KINDS: continue
        q = np.array(s['g']['coordinates'])[:, :2]; ids = []; g = LineString(np.c_[ll2w(*q.T)])
        if known(s['n'], g) or not s['n'] and (g.length < 200 or s['c'] != 'unknown'): continue      # short nameless bits are drives
        W.append((s['n'], g))
        for j, (lon, lat) in enumerate(q):
            p = ll2w(lon, lat); near = min(N, key=lambda i: (N[i][0] - p[0]) ** 2 + (N[i][1] - p[1]) ** 2)
            if np.hypot(N[near][0] - p[0], N[near][1] - p[1]) < 4: ids.append(near); continue
            top += 1; o.append(dict(type='node', id=top, lon=lon, lat=lat)); N[top] = p; ids.append(top)
            if j in (0, len(q) - 1):      # a street end between two nodes of another street: a junction there
                best = None
                for w in o:
                    if w['type'] != 'way' or w.get('tags', {}).get('highway') not in ('primary', 'secondary', 'residential', 'unclassified', 'tertiary') or w['id'] >= 9 * 10 ** 15: continue
                    n = [i for i in w['nodes'] if i in N]
                    if len(n) < 2 or abs(N[n[0]][0] - p[0]) > 4000: continue
                    for a, b in zip(n, n[1:]):
                        d = LineString([N[a], N[b]]).distance(Point(p))
                        if best is None or d < best[0]: best = d, w, a, b
                if best is None: continue
                print('  a street end joins',  best[1]['tags'].get('name'), round(best[0], 1))
                if best[0] < 12: k = next(i for i in range(len(best[1]['nodes']) - 1) if set(best[1]['nodes'][i:i + 2]) == {best[2], best[3]}); best[1]['nodes'].insert(k + 1, top)
        print('only in Overture:', s['c'], 'named' if s['n'] else 'no name', round(g.length), 'm'); top += 1; o.append(dict(type='way', id=top, nodes=ids, tags=dict(highway='residential', surface='asphalt', **({'name': s['n']} if s['n'] else {}))))
    return N, top
def osm(streets=True):
    o, seen = [], {}
    for f in ('osm.json', 'south/osm.json'):
        for e in json.load(open(f'{RAW}/{f}'))['elements']:
            k = (e['type'], e['id']); i = seen.get(k)
            if i is None: seen[k] = len(o); o.append(e)
            elif 'tags' in e and 'tags' not in o[i]: o[i] = {**o[i], **e}
    if not streets: return o
    N, top = streets_of(o, f'{RAW}/south/segments.json', 9 * 10 ** 15)
    # roads that leave the map in the strip end at its edge (the builders drop a stretch that is not wholly inside)
    IN = HALF - 24.5; more = []
    for w in o:
        if w['type'] != 'way' or w.get('tags', {}).get('highway') not in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential'): continue
        s = [i for i in w['nodes'] if i in N]; inn = lambda p: abs(p[0]) <= IN and p[1] <= SOUTH - 24.5; parts = [[]]
        if not any(N[i][1] > HALF and not inn(N[i]) for i in s): continue
        for a, b in zip(s, s[1:] + [None]):
            parts[-1].append(a)
            if b is None or inn(N[a]) == inn(N[b]): continue
            p, q = np.array(N[a]), np.array(N[b]); u, v = (0., 1.) if inn(p) else (1., 0.)      # u inside, v outside
            for _ in range(40): m = (u + v) / 2; u, v = (m, v) if inn(p + (q - p) * m) else (u, m)
            c = p + (q - p) * u
            if c[1] < HALF: continue
            top += 1; lon, lat = w2ll(*c); more.append(dict(type='node', id=top, lon=lon, lat=lat)); parts[-1].append(top); parts.append([top])
        if len(parts) > 1:
            w['nodes'] = parts[0]
            for q in parts[1:]: top += 1; more.append(dict(type='way', id=top, nodes=q, tags=w['tags']))
    print('road pieces cut at the edge', len(more)); return o + more
