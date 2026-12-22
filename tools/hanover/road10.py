"""10th Street and Grey Road 4 as they are on the ground, read off the aerial photo (estrip.py): where the lanes change, how wide the pavement is, where its middle runs.
Frame E: s metres east of 17th Avenue, v metres south. Used by build_surfaces.py, which slides every other road onto the photo by itself."""
import numpy as np
A = np.array([950., -234.]); U = np.array([1600., -351.]); U /= np.hypot(*U); V = np.array([-U[1], U[0]])
sv = lambda p: ((np.asarray(p, float) - A) @ U, (np.asarray(p, float) - A) @ V)
xz = lambda s, v: A + U * s + V * v
# middle of the pavement: v at s
MID = np.array([(-600, .5), (-480, .75), (-240, .65), (-190, .5), (-30, .3), (60, .1), (200, 0), (250, -.3), (440, -.5), (700, -.6), (830, -.85), (900, -1.1), (1040, -1.1), (1180, -1.35), (1230, -2.3), (1300, -4), (1600, -3.9), (1700, -2.2), (1781, 0)])
# from s to s: width, lanes, parking, town (kerbs and sidewalks). The lanes at 1300-1781 are one way each and a turn lane between
RUN = [(-600, -231, 13.7, 2, 2.3, 1), (-231, 890, 13.9, 4, 0, 1), (890, 1040, 13.4, 4, 0, 1), (1040, 1296, 7.6, 2, 0, 0), (1296, 1781, 10.5, 3, 0, 0)]
CUT = [(908, 1296)]                              # edges to divide, and at which s
LEG = {829: (11.6, 2, 0), 39: (11, 2, 1), 188: (12.4, 3, 1), 946: (9.6, 2, 1), 498: (9.6, 2, 1)}      # side streets at the lights: width, lanes, town
AVE = {i: (13, 3, 1) for i in (65, 189, 190, 191, 192, 193, 363, 364)}         # 7th Avenue past the Hanover Mall: a lane each way and turn lanes between, kerbs and sidewalks (aerial photo)
def split(N, E, i, t):                       # the far part becomes a new edge at the end of the list; t metres from a
    e = E[i]; p = np.array(e['p'], float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))]; k = int(np.searchsorted(S, t)); q = [float(np.interp(t, S, p[:, c])) for c in range(3)]
    N.append([q[0], q[1], q[2], '']); n = len(N) - 1; f = dict(e); f['a'] = n; f['p'] = [q] + e['p'][k:]; e['p'] = e['p'][:k] + [q]; e['b'] = n; E.append(f); return len(E) - 1
def cross5(N, E):
    """5th Street meets 7th Avenue at one set of lights (roads.js, controls) with its two arms 17 m apart. As two junctions the piece between is too short for a truck to wait in, so both arms go to one point; the node left over moves south along the avenue."""
    a, b, c = E[189]['a'], E[189]['b'], E[190]['b']; P = lambda n: np.array(N[n][:3], float); p, q, r = P(a), P(b), P(c); J = (p + q) / 2; M = q + (r - q) * .55
    for n, x in ((a, J), (b, M)): N[n][:3] = [round(float(v), 2) for v in x]
    J, M = list(N[a][:3]), list(N[b][:3]); E[65]['p' ][0 if E[65]['a'] == a else -1] = J; E[189]['p'] = [J, M]; E[190]['p'] = [M, list(N[c][:3])]
    for i in (160, 975):
        e = E[i]; k = 'a' if e['a'] in (a, b) else 'b'; e[k] = a; g = e['p'] if k == 'a' else e['p'][::-1]; h = g[0]; g = [J] + [u for u in g[1:] if np.hypot(u[0] - h[0], u[2] - h[2]) > 24]; e['p'] = g if k == 'a' else g[::-1]
    print('5th Street lights at', J, flush=True)
def prep(N, E):
    """Lanes and widths. Call before anything is measured; returns {edge: (width, parking)}"""
    main = lambda e: ('10th Street' in e['n'] or 'Grey' in e['n'] and '4' in e['n']) and e['c'] == 1; W = {}; P = lambda n: [N[n][0], N[n][2]]
    for i, s in CUT:
        a, b = sv(P(E[i]['a']))[0], sv(P(E[i]['b']))[0]; split(N, E, i, abs(s - a)); assert min(a, b) < s < max(a, b)
    far = split(N, E, 910, sum(np.hypot(*np.diff(np.array(E[910]['p'], float)[:, [0, 2]], axis=0).T)) - 118); LEG[far] = (12, 3, 1)      # 24th Avenue south of the lights
    d = E[1807]; d['c'], d['l'], d['u'], d['g'], d['v'] = 3, 3, 1, 0, 20; W[1807] = (14.4, 0)                                           # the way in to Walmart is a road with its own lights
    for i, e in enumerate(E):
        a, b = sv(P(e['a'])), sv(P(e['b'])); m = (a[0] + b[0]) / 2
        if main(e) and abs(a[1]) < 9 and abs(b[1]) < 9:
            for s0, s1, w, l, pk, u in RUN:
                if s0 < m < s1 and N[e['a']][0] + N[e['b']][0] > 690: W[i] = (w, pk); e['l'], e['u'] = l, u; e['main'] = 1
    LEG.update(AVE); LEG.update({160: (11, 2, 1), 161: (9.4, 2, 1), 162: (9.4, 2, 1)}); cross5(N, E)      # 5th Street east of the avenue is asphalt with kerbs, not gravel
    for i in (160, 161, 162): E[i]['g'] = 0
    for i, (w, l, u) in LEG.items(): W[i] = (w, 0); E[i]['l'], E[i]['u'] = l, u
    for i, e in enumerate(E):                    # more points, so the middle can bend
        if not e.get('main'): continue
        p = np.array(e['p'], float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))]; q = np.unique(np.r_[S, np.linspace(0, S[-1], max(2, int(S[-1] / 12) + 1))]); q = q[np.r_[True, np.diff(q) > 2]]; q[-1] = S[-1]; e['p'] = np.c_[[np.interp(q, S, p[:, c]) for c in range(3)]].T.tolist()
    return W
mid = lambda s: np.interp(s, MID[:, 0], MID[:, 1])
def pin(N, E, DL):
    """The surveyed middle wins over the automatic slide: call with the slides, before they are applied"""
    for e in E:
        if not e.get('main'): continue
        for n in (e['a'], e['b']): s, v = sv([N[n][0], N[n][2]]); ds = DL[n] @ U; DL[n] = np.round(U * np.clip(ds, -1.5, 1.5) + V * (mid(s) - v), 2)
    for n, s in ((E[829]['a'], 879.0), (E[39]['a'], 592.5)): a = sv([N[n][0], N[n][2]]); DL[n] = np.round(DL[n] - U * (DL[n] @ U) + U * (s - a[0]), 2)
def bend(e):                                     # after the slide
    for k in range(len(e['X'])): s, v = sv(e['X'][k]); e['X'][k] = np.round(xz(s, mid(s)), 2)
# extra pavement: the right turn lane into Walmart, widening at 24th Avenue
WEDGE = [[(1522, -8), (1522, -13), (1534, -12.9), (1600, -12.6), (1655, -8.6), (1655, -7.5)]]
wedges = lambda: [[tuple(xz(*p)) for p in w] for w in WEDGE]
def walk(e, side, p):
    """sidewalk: (from the kerb, width) or None; side 1 is right of the edge's direction"""
    s, v = sv(p); n = v < mid(s)
    if s > (1003 if not n else 975): return None
    return .16, (4.6 if n and 712 < s < 868 else 2.3)
