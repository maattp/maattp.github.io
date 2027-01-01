#!/usr/bin/env python3
"""Synthesizes every sound in the game: engines, effects and the soundtrack."""
import math, os, sys, wave
from functools import lru_cache
import numpy as np

SR = 22050
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1999)


def write(name, x, sr=SR, peak=.89):
    x = np.asarray(x, float)
    if peak: x = x/(np.abs(x).max() or 1)*peak              # None: the level is already set
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = x[:, None]
    with wave.open(f'{OUT}/{name}.wav', 'wb') as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype('<i2').tobytes())


def filt(x, f):
    """Circular filtering by a frequency response f(Hz) -> gain (keeps loops seamless)."""
    X = np.fft.rfft(x, axis=0); h = f(np.fft.rfftfreq(len(x), 1/SR)); return np.fft.irfft(X*(h[:, None] if x.ndim > 1 else h), len(x), axis=0)


lp = lambda c, o=2: lambda f: 1/np.sqrt(1+(f/c)**(2*o))
hp = lambda c, o=2: lambda f: 1/np.sqrt(1+(c/np.maximum(f, 1e-3))**(2*o))
pk = lambda c, w, g: lambda f: 1+g*np.exp(-((f-c)/w)**2)


# ------------------------------------------------------------------ engines
# One recording sped up with the revs turns shrill: its resonances climb with it and what passes 11 kHz folds back as a whistle.
# So each engine is made at three speeds with the same pipe, and audio.c crossfades between them.
BANDS = (1800, 3200, 5400)


def engine(i, firing, pipe, rasp, drive, cut):
    """firing: crank angles (0..720) of each cylinder with its exhaust weight. pipe: (Hz, width, gain) of the exhaust, cut: where it goes dull."""
    for b, rpm in enumerate(BANDS + (3400,)):
        off = b == 3; r = np.random.default_rng(40+i); n1 = SR*120/rpm; cyc = int(round(1.6*SR/n1/2))*2; n = int(round(n1*cyc)); x = np.zeros(n)
        L = int(SR*.030); d = np.arange(L)/SR; burn = np.exp(-d/(.0035 if off else .0052))*np.sin(2*np.pi*95*d+.5)       # a thump of fixed length, whatever the revs
        for c in range(cyc):
            for a, g in firing:
                amp = g*(1+(r.random()-.5)*(.5 if off else .22)); k = int((c+a/720)*n/cyc+r.normal()*n1*.0016)
                np.add.at(x, (k+np.arange(L)) % n, burn*amp)
        env = filt(np.abs(x), lp(300)); nz = filt(r.standard_normal(n), lambda f: hp(140)(f)*lp(1100, 1)(f))*env
        x = x/x.std()+nz/nz.std()*rasp*(.6 if off else 1)
        x = filt(x, lambda q: (.45+sum(g*np.exp(-((q-c)/w)**2) for c, w, g in pipe))*hp(38)(q)*lp(cut*(.7 if off else 1), 1)(q))
        x = np.tanh(x/x.std()*drive*(.5 if off else 1)); x = filt(x, lambda q: hp(38)(q)*lp(cut*(1.3 if off else 1.9), 2)(q))
        x = np.tanh(x/x.std()*.55); write(f'eng{i}_{"off" if off else b}', x/x.std()*.30, peak=None)


ev = lambda n, w=None: [(720/n*k, 1 if w is None else w[k % len(w)]) for k in range(n)]
engine(0, ev(4, [1, .62, .86, .55]), [(130, 70, 1.1), (290, 120, 1.3), (620, 240, 1.1)], .5, .9, 1400)
engine(1, ev(4, [1, .48, .88, .42]), [(105, 60, 1.3), (230, 110, 1.4), (520, 220, 1.1)], .6, 1.1, 1250)
engine(2, [(a, w) for a, w in zip((0, 90, 180, 270, 360, 450, 540, 630), (1, .40, .9, 1, .35, .95, .45, .8))], [(75, 45, 1.6), (160, 80, 1.5), (380, 190, 1.1)], .65, 1.4, 1100)
engine(3, ev(6, [1, .6, .85, .7, .95, .5]), [(115, 60, 1.2), (260, 120, 1.4), (560, 240, 1.1)], .55, 1.1, 1300)
engine(4, [(a, w) for a, w in zip((0, 90, 180, 270, 360, 450, 540, 630), (1, .55, .85, .6, .95, .5, .9, .6))], [(125, 65, 1.2), (300, 130, 1.3), (700, 280, 1.0)], .5, 1.2, 1400)

# ------------------------------------------------------------------ loops and effects
n = SR; t = np.arange(n)/SR; nz = rng.standard_normal(n)
sq = filt(nz, lambda f: np.exp(-((f-620)/130)**2)+.55*np.exp(-((f-880)/120)**2)+.10*np.exp(-((f-1500)/300)**2)+.10*lp(1800)(f))
write('skid', sq*(1+.35*np.sin(2*np.pi*23*t)+.2*np.sin(2*np.pi*41*t)))
write('wind', filt(rng.standard_normal(n*2), lambda f: lp(420, 1)(f)*hp(90)(f)))
b = np.zeros(n//2)
for k in range(24): b[(np.arange(400)+int(k*n/2/24)) % len(b)] += np.exp(-np.arange(400)/90)*np.sin(np.arange(400)*.05)*(.7+.6*rng.random())
write('rough', b+filt(rng.standard_normal(n//2), lp(700))*.6)


def env(L, a, d): t = np.arange(int(L*SR))/SR; return t, np.minimum(1, t/a)*np.exp(-t/d)


t, e = env(.09, .002, .02); write('move', np.sin(2*np.pi*1350*t)*e+.4*np.sin(2*np.pi*2700*t)*e, peak=.5)
t, e = env(.35, .002, .09); write('ok', (np.sin(2*np.pi*(880+440*(t > .06))*t)+.4*np.sin(2*np.pi*2*(880+440*(t > .06))*t))*e, peak=.6)
t, e = env(.2, .002, .05); write('back', np.sin(2*np.pi*(700-240*(t > .05))*t)*e, peak=.6)
t = np.arange(int(.32*SR))/SR; sqr = lambda f, t: sum(np.sin(2*np.pi*f*k*t)/k for k in (1, 3, 5))
write('beep', sqr(620, t)*np.minimum(1, (.32-t)/.03)*np.minimum(1, t/.004), peak=.6)
t = np.arange(int(.8*SR))/SR; write('go', sqr(1240, t)*np.minimum(1, (.8-t)/.2)*np.minimum(1, t/.004), peak=.7)
t, e = env(.45, .001, .09); write('hit', (np.sin(2*np.pi*70*t*np.exp(-t*3))*1.4+rng.standard_normal(len(t))*np.exp(-t/.04)*.9+.35*np.sin(2*np.pi*1230*t)*np.exp(-t/.07)+.25*np.sin(2*np.pi*2110*t)*np.exp(-t/.05))*e**.5)
t, e = env(.09, .001, .015); write('shift', rng.standard_normal(len(t))*e+np.sin(2*np.pi*180*t)*e)
t = np.arange(int(.4*SR))/SR; write('blow', filt(rng.standard_normal(len(t)), lambda f: hp(1800)(f)*lp(6000)(f))*np.exp(-t/.09)*np.minimum(1, t/.01)*(1+.5*np.sin(2*np.pi*34*t)), peak=.6)
t = np.arange(int(1.1*SR))/SR; c = np.zeros(len(t))
for k, f in enumerate((1047, 1319, 1568, 2093)): m = t > k*.075; c[m] += np.sin(2*np.pi*f*t[m])*np.exp(-(t[m]-k*.075)/.22)+.3*np.sin(2*np.pi*3*f*t[m])*np.exp(-(t[m]-k*.075)/.05)
write('cash', c, peak=.7)

# ------------------------------------------------------------------ soundtrack: additive voices on a grid
hz = lambda m: 440*2**((m-69)/12)
NOTE = {n: i for i, n in enumerate(['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'])}


@lru_cache(None)
def voice(patch, m, dur):
    f = hz(m); rel = {'ep': .35, 'pad': .6, 'lead': .12, 'bass': .05, 'acid': .04, 'stab': .12, 'organ': .04, 'pluck': .3, 'gtr': .06}[patch]
    n = int((dur+rel)*SR); t = np.arange(n)/SR; g = np.minimum(1, t/.003)*np.where(t < dur, 1, np.exp(-(t-dur)/(rel*.3)))
    if patch == 'ep':                                            # FM tine piano
        x = np.sin(2*np.pi*f*t+1.5*np.exp(-t/.5)*np.sin(2*np.pi*f*t)+.45*np.exp(-t/.06)*np.sin(2*np.pi*f*14*t))*np.exp(-t/1.1); return x*g
    if patch == 'bass':
        x = np.sin(2*np.pi*f*t+2.4*np.exp(-t/.09)*np.sin(2*np.pi*f*t))*np.exp(-t/.7)+.5*np.sin(2*np.pi*f*t); return np.tanh(x*1.3)*g
    K = int(min(40, 9500/f)); x = np.zeros(n)
    for k in range(1, K+1):
        if patch == 'pad':
            for d in (-.0045, 0, .005): x += np.sin(2*np.pi*f*(1+d)*k*t+k*d*900)/k*np.exp(-(k*f/1500)**2)*.4
        elif patch == 'lead': x += (np.sin(2*np.pi*f*k*t+.25*k*np.sin(2*np.pi*5.4*t)*np.minimum(1, t/.35))+np.sin(2*np.pi*f*1.004*k*t))/k*np.exp(-(k*f/4200)**2)*.5
        elif patch == 'acid': c = 500+3400*np.exp(-t/.075); q = k*f/c; x += np.sin(2*np.pi*f*k*t)/k*(np.exp(-q**4)+1.6*np.exp(-((q-1)/.22)**2))
        elif patch == 'stab': x += (np.sin(2*np.pi*f*k*t)+np.sin(2*np.pi*f*1.007*k*t+1))/k*np.exp(-t*(3+k*1.7))*.6
        elif patch == 'pluck': x += np.sin(2*np.pi*f*k*t)/k*np.exp(-t*(2.2+k*2.4))
        elif patch == 'gtr': x += np.sin(2*np.pi*f*k*t)/k*np.exp(-t*(1.2+k*.25))
        elif patch == 'organ':
            if k in (1, 2, 3, 4, 6, 8): x += np.sin(2*np.pi*f*k*t+.3*np.sin(2*np.pi*6.6*t))*{1: 1, 2: .8, 3: .6, 4: .4, 6: .3, 8: .3}[k]*.5
    if patch == 'gtr': x += np.roll(x, 3)*.0; x = np.tanh(x*3.2)*.8
    if patch == 'pad': g = np.minimum(1, t/.18)*np.where(t < dur, 1, np.exp(-(t-dur)/.2))
    return x*g


@lru_cache(None)
def drum(k):
    r = np.random.default_rng(sum(map(ord, k)))
    def N(L): return np.arange(int(L*SR))/SR
    if k == 'kick': t = N(.32); return np.tanh(np.sin(2*np.pi*(46*t+5.2*(1-np.exp(-t*34))))*np.exp(-t/.13)*2)*.95
    if k == 'snare': t = N(.24); return (np.sin(2*np.pi*188*t)*np.exp(-t/.05)*.7+filt(r.standard_normal(len(t)), hp(1300))*np.exp(-t/.062)*.62)
    if k == 'clap': t = N(.24); e = sum(np.where(t > d, np.exp(-(t-d)/.012), 0) for d in (0, .011, .022))+np.exp(-t/.075)*.6; return filt(r.standard_normal(len(t)), lambda f: hp(800)(f)*lp(4500)(f))*e*.55
    if k == 'hat': t = N(.06); return filt(r.standard_normal(len(t)), hp(6500))*np.exp(-t/.014)*.55
    if k == 'open': t = N(.24); return filt(r.standard_normal(len(t)), hp(6000))*np.exp(-t/.075)*.5
    if k == 'crash': t = N(1.4); return filt(r.standard_normal(len(t)), hp(3500))*np.exp(-t/.42)*.6
    if k == 'tom': t = N(.3); return np.sin(2*np.pi*(95*t+2.4*(1-np.exp(-t*18))))*np.exp(-t/.11)
    if k == 'rim': t = N(.05); return np.sin(2*np.pi*1700*t)*np.exp(-t/.008)*.5
    if k == 'shk': t = N(.07); return filt(r.standard_normal(len(t)), hp(5000))*np.exp(-((t-.02)/.016)**2)*.32


class Song:
    def __init__(s, bpm, bars, swing=0):
        s.st = 60/bpm/4; s.n = int(round(bars*16*s.st*SR)); s.bars = bars; s.sw = swing; s.bus = {}

    def add(s, bus, step, x, g=1., pan=0.):
        """step: 16ths from the start; tails wrap so the loop is seamless."""
        if int(step) % 2 and step == int(step): step += s.sw
        b = s.bus.setdefault(bus, np.zeros((s.n, 2))); i = int(step*s.st*SR); k = (i+np.arange(len(x))) % s.n
        L, R = math.cos((pan+1)*math.pi/4)*1.414, math.sin((pan+1)*math.pi/4)*1.414
        np.add.at(b[:, 0], k, x*g*L); np.add.at(b[:, 1], k, x*g*R)

    def note(s, bus, patch, step, m, ln, g=1., pan=0.): s.add(bus, step, voice(patch, m, round(ln*s.st, 4)), g, pan)
    def drums(s, bar, pat, g=1.):
        for k, p in pat.items():
            for i, c in enumerate(p):
                if c != '.': s.add('drum', bar*16+i, drum(k), g*{'x': 1, 'o': .55, '-': .32}[c], {'hat': .25, 'shk': -.3, 'open': .25, 'rim': -.25}.get(k, 0))

    def mix(s, name, gains, delay=None, duck=None, verb=.18):
        out = np.zeros((s.n, 2)); wet = np.zeros((s.n, 2))
        for k, b in s.bus.items():
            g, w = gains[k]
            if k == 'drum': b = np.tanh(b*1.1)
            if duck is not None and k != 'drum': b = b*duck[:, None]
            out += b*g; wet += b*g*w
        if delay:
            d = int(delay*s.st*SR); a = wet
            for q in range(1, 5): e = np.roll(a, d*q, 0)*.46**q; out += e[:, ::-1] if q % 2 else e
        r = np.random.default_rng(5); L = int(1.1*SR); ir = np.zeros((s.n, 2)); ir[:L] = r.standard_normal((L, 2))*np.exp(-np.arange(L)/SR/.27)[:, None]; ir[:300] = 0
        w = np.fft.irfft(np.fft.rfft(wet, axis=0)*np.fft.rfft(ir, axis=0), s.n, axis=0); out += w/np.abs(w).max()*np.abs(out).max()*verb
        out = filt(out, lambda f: hp(32)(f)*(1+.35*(f > 5000))); out = np.tanh(out/np.abs(out).std()*.27/.9)
        write(name, out, peak=.86); print(name, f'{s.n/SR:.1f}s')

    def duck(s, steps, depth=.5):
        d = np.ones(s.n); L = int(3.4*s.st*SR); c = 1-depth*(1-np.arange(L)/L)**1.5
        for q in steps: k = (int(q*s.st*SR)+np.arange(L)) % s.n; d[k] = np.minimum(d[k], c)
        return d


ch = lambda r, q: [NOTE[r]+i for i in {'m9': (0, 3, 7, 10, 14), 'M9': (0, 4, 7, 11, 14), '13': (0, 4, 10, 14, 21), 'm11': (0, 3, 10, 14, 17), 'm': (0, 3, 7), 'M': (0, 4, 7), 'sus': (0, 5, 7), 'm7': (0, 3, 7, 10), 'M7': (0, 4, 7, 11), '7': (0, 4, 7, 10)}[q]]


def song_menu():                                                # late-night showroom jazz-house
    s = Song(116, 24, .16); pr = [('F', 'm9'), ('Bb', '13'), ('Eb', 'M9'), ('C', 'm9'), ('Ab', 'M9'), ('G', 'm11'), ('F', 'm9'), ('Bb', '13')]; r = np.random.default_rng(3)
    mel = [(0, 72, 3), (3, 75, 1), (4, 79, 4), (10, 77, 2), (12, 75, 2), (14, 72, 2), (16, 74, 6), (24, 70, 2), (26, 72, 2), (28, 74, 3), (32, 75, 4), (36, 74, 2), (38, 70, 4), (44, 67, 2), (46, 70, 2), (48, 72, 8), (58, 79, 2), (60, 82, 4)]
    for b in range(24):
        rt, q = pr[b % 8]; c = ch(rt, q); sec = b//8
        for st, ln, g in ((0, 3, .9), (3, 2, .5), (6, 4, .8), (11, 2, .55), (14, 2, .6)):
            if (b+st) % 5 != 4:
                for i, n_ in enumerate(c[1:]): s.note('ep', 'ep', b*16+st, 48+n_ if n_ < 15 else 36+n_, ln, g*.5, (i-1.5)*.25)
        root = 24+NOTE[rt]+(12 if NOTE[rt] < 5 else 0)
        for st, o, ln in ((0, 0, 3), (3, 0, 1), (6, 12, 2), (8, 7, 2), (10, 10 if 'm' in q or q == '13' else 11, 2), (13, 12, 1), (14, 7, 2)): s.note('bass', 'bass', b*16+st, root+o, ln*.85, .9)
        s.drums(b, {'kick': 'x...x...x...x.o.', 'clap': '....x.......x..-', 'hat': '-.x.-.x.-.x.-.xo', 'shk': 'oooooooooooooooo', 'rim': '...o..o....o..o.' if sec else '................'})
        if b % 8 == 0: s.add('drum', b*16, drum('crash'), .5)
        for n_ in c[:4]: s.note('pad', 'pad', b*16, 60+n_ % 12, 15.5, .22)
        if sec == 2 or (sec == 1 and b % 8 >= 4):
            for st in range(0, 16, 2):
                if r.random() < .6: s.note('plk', 'pluck', b*16+st, 72+c[r.integers(len(c))] % 12+12*r.integers(2), 1.5, .5, .4*(-1)**(st//2))
    for sec in (1, 2):
        for k in (0, 1):
            for st, m, ln in mel: s.note('lead', 'lead', sec*128+k*64+st, m if k == 0 else {82: 84}.get(m, m), ln*.9, .5)
    s.mix('music0', {'ep': (.55, .5), 'bass': (.62, 0), 'drum': (.62, .06), 'pad': (.35, .5), 'plk': (.30, .9), 'lead': (.26, .8)}, 3, s.duck(range(0, 24*16, 4), .35))


def song_race1():                                               # breakbeat with distorted guitar
    s = Song(168, 40); pr = [('E', 'm'), ('E', 'm'), ('G', 'M'), ('A', 'M'), ('C', 'M'), ('C', 'M'), ('D', 'M'), ('B', 'm')]
    brk = [{'kick': 'x.....x...x.....', 'snare': '....x..o.o..x..o', 'hat': 'x.x.x.x.x.x.x.x.'}, {'kick': 'x..x......x..x..', 'snare': '....x..o.o..x...', 'hat': 'x.x.x.x.x.x.x.x.'}]
    hook = [(0, 76, 3), (3, 79, 3), (6, 83, 4), (10, 81, 2), (12, 79, 4), (16, 78, 3), (19, 76, 3), (22, 74, 6), (28, 71, 4), (32, 72, 3), (35, 76, 3), (38, 79, 6), (44, 76, 4), (48, 78, 4), (52, 81, 4), (56, 83, 6), (62, 86, 2)]
    for b in range(40):
        rt, q = pr[b % 8]; c = ch(rt, q); sec = b//8; root = 28+(NOTE[rt]-4) % 12
        p = dict(brk[b % 2])
        if b % 8 == 7: p = {'kick': 'x.....x.........', 'snare': '....x..oo.oxoxxx', 'tom': '..........x.x...', 'hat': 'x.x.x.x.........'}
        s.drums(b, p)
        if b % 8 == 0: s.add('drum', b*16, drum('crash'), .8)
        for st in range(0, 16, 2):
            s.note('bass', 'bass', b*16+st, root+(12 if st in (6, 14) else 0), 1.7, .9)
        if sec != 0:
            pat = ((0, 2), (3, 2), (6, 1), (8, 2), (11, 2), (14, 1)) if sec != 3 else ((0, 14),)
            for st, ln in pat:
                for o in (0, 7, 12): s.note('gtr', 'gtr', b*16+st, root+12+o, ln*.9, .4, -.45); s.note('gtr', 'gtr', b*16+st+.06, root+12+o, ln*.9, .4, .45)
        for n_ in c: s.note('pad', 'pad', b*16, 60+n_ % 12, 15.5, .3)
        if sec in (0, 3):
            for st in range(16): s.note('acid', 'acid', b*16+st, 40+c[(0, 2, 1, 0, 2, 0, 1, 2)[st % 8]]+(12 if st % 3 == 0 else 0), .8, .55, .3*math.sin(st))
    for sec in (2, 4):
        for st, m, ln in hook: s.note('lead', 'lead', sec*128+st*2, m, ln*1.9, .55); s.note('lead', 'lead', sec*128+st*2, m-12, ln*1.9, .3)
    s.mix('music1', {'bass': (.55, 0), 'drum': (.72, .08), 'gtr': (.26, .15), 'pad': (.26, .5), 'acid': (.22, .7), 'lead': (.30, .8)}, 3)


def song_race2():                                               # neon trance-funk
    s = Song(136, 32); pr = [('A', 'm7'), ('F', 'M7'), ('D', 'm7'), ('E', '7')]; r = np.random.default_rng(8)
    ln_ = [33, 0, 45, 33, 0, 33, 43, 0, 33, 45, 0, 33, 40, 0, 43, 45]
    mel = [(0, 81, 6), (6, 84, 2), (8, 83, 4), (12, 79, 4), (16, 81, 10), (26, 76, 2), (28, 79, 4), (32, 77, 6), (38, 81, 2), (40, 84, 6), (46, 86, 2), (48, 83, 8), (56, 80, 4), (60, 76, 4)]
    for b in range(32):
        rt, q = pr[(b//2) % 4]; c = ch(rt, q); sec = b//8; sh = {'A': 0, 'F': -4, 'D': 5, 'E': 7}[rt]-(12 if rt in 'DE' else 0)
        s.drums(b, {'kick': 'x...x...x...x...' if b % 8 != 7 else 'x...x...x.......', 'clap': '....x.......x...' if sec else '................', 'hat': 'oo-ooo-ooo-ooo-o' if sec else '..x...x...x...x.', 'open': '..x...x...x...x.', 'snare': '................' if b % 8 != 7 else '........o.o.oxxx'})
        if b % 8 == 0: s.add('drum', b*16, drum('crash'), .8)
        for st, m in enumerate(ln_):
            if m: s.note('acid', 'acid', b*16+st, m+sh, .85, .75 if st % 4 else .95)
        for st in (0, 3, 6, 10, 13) if sec in (1, 3) else (2, 6, 10, 14):
            for i, n_ in enumerate(c): s.note('stab', 'stab', b*16+st, 57+(n_-9) % 12+(12 if i == 0 else 0), 1.4, .4, (i-1.5)*.35)
        for n_ in c: s.note('pad', 'pad', b*16, 57+(n_-9) % 12, 15.8, .34)
        if sec >= 2:
            for st in range(16): s.note('plk', 'pluck', b*16+st, 69+(c[(st*3) % 4]-9) % 12+12*((st//4) % 2), .9, .38, .5*math.sin(st*1.3))
    for sec in (1, 3):
        for k in (0, 1):
            for st, m, ln in mel: s.note('lead', 'lead', sec*128+k*64+st, m, ln*.95, .55)
    s.mix('music2', {'acid': (.42, .12), 'drum': (.72, .06), 'stab': (.36, .6), 'pad': (.28, .5), 'plk': (.24, .9), 'lead': (.27, .8)}, 3, s.duck(range(0, 32*16, 4), .55))


def song_results():
    s = Song(92, 8, .2); pr = [('Db', 'M9'), ('C', 'm9'), ('F', 'm9'), ('Eb', '13')]; mel = [(4, 77, 3), (8, 80, 4), (14, 79, 2), (16, 75, 8), (28, 72, 4), (32, 74, 3), (36, 75, 3), (40, 79, 8), (52, 77, 4), (56, 72, 6)]
    for b in range(8):
        rt, q = pr[b % 4]; c = ch(rt, q); root = 25+(NOTE[rt]-1) % 12
        for st, ln, g in ((0, 6, .9), (7, 3, .5), (10, 5, .7)):
            for i, n_ in enumerate(c[1:]): s.note('ep', 'ep', b*16+st, 49+(n_-1) % 24, ln, g*.5, (i-1.5)*.25)
        for st, o, ln in ((0, 0, 5), (7, 12, 1), (8, 0, 3), (12, 7, 3)): s.note('bass', 'bass', b*16+st, root+o, ln, .9)
        s.drums(b, {'kick': 'x......ox.o.....', 'snare': '....x.......x..-', 'hat': 'x-o-x-o-x-o-x-oo'}); [s.note('pad', 'pad', b*16, 61+(n_-1) % 12, 15.5, .25) for n_ in c[:4]]
    for k in (0, 1):
        for st, m, ln in mel: s.note('lead', 'lead', k*64+st, m, ln*.95, .5)
    s.mix('music3', {'ep': (.55, .4), 'bass': (.6, 0), 'drum': (.55, .06), 'pad': (.35, .5), 'lead': (.24, .9)}, 3)


todo = {'menu': song_menu, 'race1': song_race1, 'race2': song_race2, 'results': song_results}
import multiprocessing as mp
if __name__ == '__main__':
    ps = [mp.Process(target=f) for f in todo.values()]; [p.start() for p in ps]; [p.join() for p in ps]; assert all(p.exitcode == 0 for p in ps)
