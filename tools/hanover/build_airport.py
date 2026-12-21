"""Airport strips plus stop signs and signals -> data/air.json. aero(H) also gives build_ground the points the land must meet."""
import json, os, numpy as np
from scipy.ndimage import gaussian_filter1d
from geo import HERE, ll2w
def aero(H):
    d = json.load(open(f'{HERE}/data/raw/osm.json'))['elements']; XZ = {e['id']: ll2w(e['lon'], e['lat']) for e in d if e['type'] == 'node'}; S, A = [], []
    for e in d:
        t = e.get('tags', {}); k = t.get('aeroway')
        if e['type'] != 'way' or k not in ('runway', 'taxiway', 'apron') or not t.get('surface') and k == 'runway': continue
        p = np.array([XZ[i] for i in e['nodes'] if i in XZ])
        if k == 'apron':
            if 'fixme' not in t: A.append(p.round(2).tolist())
            continue
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): n = max(1, int(np.hypot(*(b - a)) // 8)); q += [a + (b - a) * i / n for i in range(1, n + 1)]
        q = np.array(q); y = gaussian_filter1d(H(q[:, 0], q[:, 1]), 5 if k == 'runway' else 2, mode='nearest'); S.append(dict(k=k, ref=t.get('ref', ''), w=23 if k == 'runway' else 10.5, p=np.c_[q[:, 0], y, q[:, 1]].round(2).tolist()))
    C = [[*np.round(XZ[e['id']], 1).tolist(), {'traffic_signals': 1, 'stop': 2, 'give_way': 3, 'street_lamp': 4}[e['tags']['highway']]] for e in d if e['type'] == 'node' and e.get('tags', {}).get('highway') in ('traffic_signals', 'stop', 'give_way', 'street_lamp')]
    json.dump(dict(strips=S, aprons=A, ctl=C), open(f'{HERE}/../../apps/hanover/data/air.json', 'w'), separators=(',', ':')); print('airport strips', [(s['k'], s['ref'], len(s['p'])) for s in S], 'aprons', len(A), 'controls', len(C)); return S
