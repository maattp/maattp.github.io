#!/usr/bin/env python3
"""Plays and records every sound in the game: seven tunes (each kitchen world also gets a faster take for the last half minute), voices and kitchen noises.
audiogen.py OUTDIR.   Melodies are written out below: pitch:length in eighths, bars split by |. 22 kHz, one channel, loops wrap round without a seam."""
import math, os, re, sys, wave
from functools import lru_cache
import numpy as np
SR = 22050; TAU = 2*math.pi; OUT = sys.argv[1] if len(sys.argv) > 1 else 'wav'
def write(name, x, peak=.8):
    x = np.asarray(x, float); x = x/(np.abs(x).max() or 1)*peak if peak else np.clip(x, -1, 1)
    with wave.open(f'{OUT}/{name}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes())
def filt(x, f): X = np.fft.rfft(x); return np.fft.irfft(X*f(np.fft.rfftfreq(len(x), 1/SR)), len(x))         # circular, so loops stay seamless
lp = lambda c, o=2: lambda f: 1/np.sqrt(1+(f/c)**(2*o))
hp = lambda c, o=2: lambda f: 1/np.sqrt(1+(c/np.maximum(f, 1e-3))**(2*o))
bp = lambda c, w: lambda f: np.exp(-((f-c)/w)**2)
T = lambda L: np.arange(int(L*SR))/SR
hz = lambda m: 440*2**((m-69)/12)

# ------------------------------------------------------------------ instruments: (midi note, seconds held) -> samples
def harm(f, t, amp, dec, top=8500, det=0., inh=0.):      # a plucked or struck string or bar: overtones that die faster the higher they are
    x = np.zeros(len(t)); k = 1
    while k*f < top and k < 40:
        a = amp(k)
        if a: q = f*k*math.sqrt(1+inh*k*k); x += a*np.sin(TAU*q*t+k*.7)*np.exp(-t*dec(k)); x += a*np.sin(TAU*q*(1+det)*t)*np.exp(-t*dec(k))*.8 if det else 0
        k += 1
    return x
@lru_cache(None)
def note(ins, m, d):
    f = hz(m); d = round(d, 3); rel = lambda t, r: np.where(t < d, 1, np.exp(-(t-d)/r)); at = lambda t, a: np.minimum(1, t/a)
    if ins == 'uke': t = T(min(d, .9)+.25); return harm(f, t, lambda k: math.sin(math.pi*k*.21)/k**1.1, lambda k: 2.6+k*1.5, det=.0015)*at(t, .002)*rel(t, .05)
    if ins == 'piano': t = T(d+.3); return harm(f, t, lambda k: (1 if k < 7 else .5)/k**1.15, lambda k: 1.3+k*.75, det=.003, inh=.0004)*at(t, .002)*rel(t, .07)
    if ins == 'pizz': t = T(.45); return harm(f, t, lambda k: math.sin(math.pi*k*.13)/k**.9, lambda k: 7+k*3.2)*at(t, .002)
    if ins == 'marimba': t = T(.7); return (np.sin(TAU*f*t)*np.exp(-t*6)+.28*np.sin(TAU*f*3.93*t)*np.exp(-t*17)+.10*np.sin(TAU*f*9.2*t)*np.exp(-t*50))*at(t, .0015)
    if ins == 'glock': t = T(1.5); return (np.sin(TAU*f*t)*np.exp(-t*3.2)+.34*np.sin(TAU*f*2.756*t)*np.exp(-t*8)+.10*np.sin(TAU*min(f*5.4, 9800)*t)*np.exp(-t*18))*at(t, .001)
    if ins == 'box': t = T(1.1); return harm(f, t, lambda k: {1: 1, 2: .35, 3: .5, 5: .2, 6: .12}.get(k, 0), lambda k: 3.2+k*1.6)*at(t, .001)
    if ins == 'bass': t = T(d+.12); return (harm(f, t, lambda k: 1/k**1.25, lambda k: 2.2+k*1.9, top=1900)+.20*np.sin(TAU*190*t)*np.exp(-t*60))*at(t, .004)*rel(t, .03)
    if ins == 'slap': t = T(d+.08); return np.tanh(harm(f, t, lambda k: (1+.5*(k % 2))/k**.9, lambda k: 3+k*1.5, top=3600)*1.2)*at(t, .002)*rel(t, .02)
    if ins == 'clav': t = T(min(d, .3)+.06); return harm(f, t, lambda k: math.sin(math.pi*k*.11)/k**.55, lambda k: 5+k*.9, top=5200)*at(t, .001)*rel(t, .015)
    if ins == 'whistle':
        t = T(d+.08); v = 1+.007*np.sin(TAU*5.6*t)*at(t, .25)-.035*np.exp(-t/.03); ph = np.cumsum(f*v)/SR*TAU; n = np.random.default_rng(m).standard_normal(len(t)); n = filt(n, bp(f, f*.12)); return (np.sin(ph)+.07*np.sin(2*ph)+.10*n/(n.std()+1e-9)*.5)*at(t, .03)*rel(t, .03)
    t = T(d+.10); v = 1+.006*np.sin(TAU*5.3*t)*np.clip((t-.12)/.2, 0, 1); ph = np.cumsum(f*v)/SR*TAU; x = np.zeros(len(t)); K = int(min(28, 8000/f))
    if ins == 'clar':
        for k in range(1, K+1): x += np.sin(k*ph)*(1 if k % 2 else .16)/k*math.exp(-(k*f/3400)**2)
        return x*at(t, .022)*rel(t, .025)
    if ins == 'acc':                                        # accordion: two reeds a shade apart
        for k in range(1, K+1): x += (np.sin(k*ph)+np.sin(k*ph*1.0052+k))/k**.85*math.exp(-(k*f/3000)**2)*(.6 if k % 2 == 0 else 1)
        return x*at(t, .03)*rel(t, .03)
    if ins == 'brass':
        e = at(t, .035)*(.62+.38*np.exp(-t*7))*rel(t, .03)
        for k in range(1, K+1): x += np.sin(k*ph)/k**.7*np.exp(-(k*f/(700+2300*e))**1.5)*e
        return x
    if ins == 'lead':
        for k in range(1, K+1, 2): x += (np.sin(k*ph)+.7*np.sin(k*ph*1.004+1))/k*math.exp(-(k*f/5200)**2)
        return x*at(t, .004)*(.55+.45*np.exp(-t*5))*rel(t, .03)
    if ins == 'synb':
        for k in range(1, K+1): x += np.sin(k*ph)/k*np.exp(-(k*f/(260+1500*np.exp(-t*11)))**2)
        return x*at(t, .003)*rel(t, .02)
    if ins == 'pad':
        t = T(d+.35); x = np.zeros(len(t))
        for k in range(1, K+1):
            for q in (-.004, .0045): x += np.sin(TAU*f*(1+q)*k*t+k*q*700)/k*math.exp(-(k*f/1700)**2)
        return x*at(t, .09)*rel(t, .12)
    raise KeyError(ins)
@lru_cache(None)
def drum(k):
    r = np.random.default_rng(sum(map(ord, k))); n = lambda t: r.standard_normal(len(t))
    def nz(L, f, d): t = T(L); return filt(n(t), f)*np.exp(-t/d)
    def tone(L, f, d, drop=0.): t = T(L); return np.sin(TAU*np.cumsum(f*(1+drop*np.exp(-t*40)))/SR)*np.exp(-t/d)
    unit = lambda x: x/np.abs(x).max()
    return unit({'kick': lambda: np.tanh(tone(.28, 54, .09, 2.2)*1.8), 'snare': lambda: unit(nz(.22, lambda f: hp(900)(f)*lp(7000)(f), .055))+.7*tone(.22, 190, .04, .4), 'brush': lambda: nz(.16, lambda f: hp(1600)(f)*lp(6000)(f), .045)*np.minimum(1, T(.16)/.012),
        'hat': lambda: nz(.06, hp(6500), .014), 'ohat': lambda: nz(.28, hp(6000), .08), 'ride': lambda: unit(nz(.5, hp(5200), .12))*.6+.3*sum(tone(.5, f, .16) for f in (3130, 4270, 5411, 6890)), 'clap': lambda: unit(sum(np.pad(nz(.16, bp(1500, 900), .03), (int(o*SR), 0))[:int(.16*SR)] for o in (0, .011, .023))),
        'shake': lambda: nz(.08, hp(5200), .02)*np.minimum(1, T(.08)/.018), 'sleigh': lambda: nz(.2, lambda f: bp(5400, 500)(f)+bp(7300, 600)(f)+.6*bp(8900, 500)(f), .05), 'tamb': lambda: nz(.16, lambda f: bp(6900, 900)(f)+.5*bp(9200, 800)(f), .04), 'congah': lambda: tone(.25, 330, .06, .25)+.15*unit(nz(.25, bp(1600, 900), .01)), 'congal': lambda: tone(.32, 215, .09, .25)+.12*unit(nz(.32, bp(1300, 900), .01)),
        'wood': lambda: tone(.10, 980, .018)+.5*tone(.10, 1570, .012), 'woodl': lambda: tone(.10, 720, .02)+.5*tone(.10, 1180, .012), 'bell': lambda: tone(.22, 587, .05)+.7*tone(.22, 845, .045), 'rim': lambda: tone(.06, 1650, .008)+.5*unit(nz(.06, bp(2600, 1200), .006)), 'stomp': lambda: unit(nz(.22, lp(240), .05))+tone(.22, 82, .07, .6), 'timb': lambda: tone(.25, 460, .06, .1)+.4*tone(.25, 930, .04)}[k]())

# ------------------------------------------------------------------ reading the tunes
PC = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
def tune(s, n):
    bars = []; L = 1.
    for b in s.split('|'):
        o = []; t = 0
        for k in b.split():
            p, _, l = k.partition(':'); L = float(l) if l else L
            if p != 'r': o.append((t, L, 12*(int(p[-1])+1)+PC[p[0]]+p.count('#')-p[1:].count('b')))
            t += L
        assert abs(t-n) < 1e-6, (b, t); bars.append(o)
    return bars
Q = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), '9': (0, 4, 10, 14), 'dim': (0, 3, 6, 9)}
def chords(s, n):
    out = []
    for b in s.split('|'):
        k = b.split(); o = []
        for i, c in enumerate(k): r = PC[c[0].lower()]; q = c[1:]; r += q.startswith('#'); r -= q.startswith('b'); o.append((i*n/len(k), n/len(k), r % 12, Q[q.lstrip('#b')]))
        out.append(o)
    return out
class Song:
    def __init__(s, bpm, bars, n=8, swing=.5, tr=0): s.e = 30/bpm; s.n = n; s.bars = bars; s.sw = swing; s.tr = tr; s.N = int(round(bars*n*s.e*SR)); s.x = np.zeros(s.N); s.wet = np.zeros(s.N); s.r = np.random.default_rng(5)
    def at(s, bar, e):           # swing leans on every second eighth
        i = int(e); f = e-i
        if s.sw != .5: p = i % 2; e = i-p+(2*s.sw if p else 0)+f*(2*(1-s.sw) if p else 2*s.sw)
        return (bar*s.n+e)*s.e
    def put(s, t, y, g, wet=.2):
        i = int((t+s.r.normal()*.0025)*SR) % s.N; k = len(y)
        while k > 0: m = min(k, s.N-i); s.x[i:i+m] += y[:m]*g; s.wet[i:i+m] += y[:m]*g*wet; y = y[m:]; k -= m; i = 0
    def play(s, ins, bar, e, l, m, g, leg=.9, wet=.25): t = s.at(bar, e); d = s.at(bar, e+l)-t; s.put(t, note(ins, m+s.tr, round(d*leg, 2)), g*(.94+.12*s.r.random()), wet)
    def hit(s, k, bar, e, g, wet=.10): s.put(s.at(bar, e), drum(k), g*(.92+.16*s.r.random()), wet)
    def mel(s, ins, bar, tn, g, oct=0, leg=.9, wet=.3):
        for i, b in enumerate(tn): [s.play(ins, bar+i, t, l, m+12*oct, g, leg, wet) for t, l, m in b]
    def under(s, ins, bar, tn, ch, g, oct=0, leg=.9):       # second part: the next chord note below the tune
        for i, b in enumerate(tn):
            for t, l, m in b:
                c = [c for c in ch[i] if c[0] <= t][-1]; q = m-3
                while (q-c[2]) % 12 not in [v % 12 for v in c[3]]: q -= 1
                s.play(ins, bar+i, t, l, q+12*oct, g, leg)
    def done(s, name, level=.17):
        t = T(.9); ir = np.random.default_rng(3).standard_normal(len(t))*np.exp(-t/.17); ir[:int(.012*SR)] = 0; ir = np.pad(ir, (0, max(0, s.N-len(ir))))[:s.N]; w = np.fft.irfft(np.fft.rfft(s.wet)*np.fft.rfft(ir), s.N); w = filt(w, lambda f: hp(250)(f)*lp(4500)(f)); w *= .55*s.wet.std()/(w.std()+1e-9)
        x = filt(s.x+w, lambda f: hp(45)(f)*(1+.75*(1-lp(2200, 1)(f)))); x = x/x.std()*level; x = np.tanh(x*1.25)/1.25; write(name, x, peak=None); return len(x)/SR
def voicing(r, q, lo=57): return sorted({lo+(r+v-lo) % 12 for v in q})

SONGS = {
 'menu': dict(bpm=132, swing=.62, a='c6|a7|dm7|g7|c6|a7|dm7 g7|c6', b='f6|fm6|c6|a7|d7|d7|g7|g7',
   A='g4:1 c5 e5:2 d5:1 c5 e5:2|c#5:3 a4:1 r a4 b4 c#5|d5:1 f5 a5:2 g5:1 f5 a5:2|g5:3 b4:1 r g4 a4 b4|c5:1 e5 g5:2 f#5:1 g5 e5:2|a5:2 g5:1 e5 c#5:2 a4|d5:1 f5 e5 d5 b4 a4 g4 b4|c5:3 g4:1 c5:2 r',
   B='a5:3 c5:1 f5:2 a5|g#5:3 c5:1 f5:2 g#5|g5:2 e5:1 g5 r c6 b5 g5|a5:3 e5:1 c#5:2 e5|f#5:2 d5:1 a4 r a4 d5 f#5|a5:2 f#5 e5:1 d5 c5:2|b4:1 d5 g5:2 f5:1 d5 b4:2|g4:2 a4 b4 r'),
 'diner': dict(bpm=160, swing=.64, a='f6 d7|gm7 c7|f6 d7|gm7 c7|f6 f7|bb6 bbm6|f6 c7|f6', b='a7|a7|d7|d7|g7|g7|c7|c7',
   A='c5:1 f5 r f5 f#5 d5 r:2|g5:1 bb5 r bb5 a5 g5 e5:2|c5:1 f5 r f5 f#5 a5 r:2|g5:2 e5:1 c5 r c5 d5 e5|f5:1 a5 c6:2 a5:1 eb5 r:2|d5:1 f5 bb5:2 g#5:1 f5 db5:2|c5:1 f5 a5 g5 r e5 g5 e5|f5:2 c5:1 f5 r:4',
   B='c#6:2 a5:1 e5 r e5 g5 a5|c#6:1 b5 a5:2 g5 e5|c6:2 a5:1 f#5 r f#5 a5 c6|b5:1 a5 f#5:2 d5 r|b5:2 g5:1 f5 r d5 f5 g5|b5:1 a5 g5:2 f5 d5|c5:1 e5 g5 bb5 r bb5 a5 g5|e5:2 g5 c6 r'),
 'ship': dict(bpm=174, n=6, swing=.5, a='dm|dm|c|c|dm|dm|am|dm', b='f|c|dm|am|bb|f|gm a7|dm',
   A='d5:2 d5:1 d5 e5 f5|a5:2 f5:1 d5:2 a4:1|c5:2 c5:1 c5 d5 e5|g5:2 e5:1 c5:3|d5:2 d5:1 d5 e5 f5|a5:2 g5:1 f5 e5 d5|e5:2 c5:1 a4:2 c5:1|d5:3 d5:2 r:1',
   B='a5:2 a5:1 a5 g5 f5|g5:2 e5:1 c5:2 e5:1|f5:2 f5:1 f5 e5 d5|e5:2 c5:1 a4:3|d5:1 f5 bb5 a5:2 f5:1|a5:2 f5:1 c5:2 f5:1|g5:1 f5 d5 e5 c#5 a4|d5:3 d5:2 r:1'),
 'street': dict(bpm=114, swing=.5, a='f7|bb7|f7|c7|f7|bb7|bb7 c7|f7', b='dm7|g7|dm7|g7|bb6|f6|gm7|c7',
   A='c5:.5 d5 f5:1 r:.5 f5 g5:1 a5 f5:.5 r d5:1 c5|d5:.5 f5 ab5:1 r:.5 ab5 g5:1 f5 d5:.5 r f5:2|c5:.5 d5 f5:1 r:.5 f5 g5:1 a5 c6:.5 r a5:1 g5|bb5:1 g5:.5 e5 r:1 c5 r g5:.5 f5 e5:1 r|c5:.5 d5 f5:1 r:.5 f5 g5:1 a5 f5:.5 r d5:1 c5|d5:.5 f5 ab5:1 r:.5 ab5 g5:1 f5 d5:.5 r f5:2|d5:.5 f5 bb5:1 ab5:.5 f5 d5:1 e5:.5 g5 bb5:1 g5 e5|f5:1 r:.5 f5 r:1 f4 r:4',
   B='a5:3 f5:1 d5:2 f5|g5:3 f5:1 d5:2 b4|a5:3 f5:1 c6:2 a5|b5:3 a5:1 g5:4|bb5:2 f5:1 bb5 r a5 g5 f5|a5:2 f5:1 c5 r c5 d5 f5|g5:1 bb5 d6:2 c6:1 bb5 g5:2|e5:1 g5 bb5 c6 r:4'),
 'ice': dict(bpm=142, swing=.5, a='g|em7|c6|d7|g|em7|am7 d7|g', b='c6|d7|bm7|em7|am7|cm6|g|d7',
   A='d5:2 g5:1 a5 b5:2 a5:1 g5|e5:2 g5:1 b5 a5:2 g5|c5:1 e5 g5:2 c6 b5:1 a5|a5:2 f#5 d5:4|d5:2 g5:1 a5 b5:2 d6|c6:1 b5 g5:2 e5 g5|a5:1 c6 b5 a5 f#5 a5 g5 f#5|g5:4 r',
   B='e5:2 g5:1 c6 e6:2 d6:1 c6|d6:2 a5:1 f#5 a5:4|b5:2 f#5:1 b5 d6:2 c6:1 b5|b5:2 g5:1 e5 g5:4|c6:1 a5 e5:2 a5:1 c6 e6:2|eb6:2 c6 a5 g5|d6:1 b5 g5:2 b5:1 d6 g6:2|f#6:2 d6 a5 f#5'),
 'lava': dict(bpm=184, swing=.5, a='am|am|e7|e7|e7|e7|am|am', b='dm|am|e7|am|dm|am|b7 e7|am',
   A='a4:1 c5 e5:2 r:1 e5 d#5 e5|f5:1 e5 c5:2 r:1 a4 b4 c5|b4:1 d5 g#5:2 r:1 g#5 f5 e5|f5:1 e5 d5 b4 r:4|b4:1 d5 e5:2 r:1 e5 f5 g#5|b5:1 g#5 f5 e5 r d5 c5 b4|c5:1 e5 a5:2 r:1 e5 c5 e5|a4:2 r:6',
   B='a5:1 a5 f5:2 r:1 d5 f5 a5|c6:2 a5:1 e5 r e5 a5 c6|b5:1 b5 g#5:2 r:1 e5 g#5 b5|a5:2 e5:1 c5 r:4|a5:1 a5 f5:2 r:1 d5 f5 a5|c6:2 a5:1 e5 r e5 a5 c6|b5:1 a5 f#5 d#5 e5 g#5 b5 d6|c6:1 b5 a5:2 r:4'),
 'space': dict(bpm=140, swing=.5, a='em|c|g|d|em|c|am|b7', b='c|d|em|g|c|d|b7|b7',
   A='e5:1 b5 a5 b5 e5 g5 f#5 g5|e5:1 c6 b5 c6 e5:2 g5|d5:1 b5 a5 b5 d5 g5 b5 d6|c6:1 b5 a5 f#5 d5:4|e5:1 b5 a5 b5 e5 g5 b5 e6|d6:1 c6 b5 g5 e5:4|a5:1 c6 e6:2 d6:1 c6 a5:2|b5:2 a5:1 f#5 d#5:2 f#5',
   B='g5:3 e5:1 c6:2 b5:1 a5|a5:3 f#5:1 d6:2 c6:1 a5|b5:3 g5:1 e6:2 d6:1 b5|d6:4 b5:2 g5|e6:2 d6:1 c6 g5:2 c6|f#6:2 e6:1 d6 a5:2 d6|d#6:2 b5:1 f#5 a5:2 b5|b5:1 c6 b5 a5 f#5 d#5 b4:2') }

def walk(s, bar, ch, nxt, g):    # jazz bass: chord notes on each beat, stepping into the next bar
    beats = []
    for t, l, r, q in ch:
        r = 36+(r-4) % 12+4-12*(((r-4) % 12+4) > 9); seq = [r, r+q[1], r+q[2], r+(q[3] if len(q) > 3 else 12)]; beats += seq[:int(l/2)] if l > 4 else [seq[0], seq[2]]
    n = 36+(nxt-4) % 12+4-12*(((nxt-4) % 12+4) > 9); beats[-1] = n+(1 if beats[-2] > n else -1); [s.play('bass', bar, i*2, 2, m, g, .92, .05) for i, m in enumerate(beats)]
def comp(s, ins, bar, ch, hits, g, lo=57, leg=.6, n=4):
    for e, l in hits: c = [c for c in ch if c[0] <= e+.01][-1]; [s.play(ins, bar, e, l, m, g, leg, .25) for m in voicing(c[2], c[3], lo)[:n]]
def root(c, lo=36): return lo+(c[2]-lo) % 12

def render(name, hurry=False):
    S = SONGS[name]; n = S.get('n', 8); A, B, ca, cb = tune(S['A'], n), tune(S['B'], n), chords(S['a'], n), chords(S['b'], n); form = [(A, ca, 0), (B, cb, 3)] if hurry else [(A, ca, 0), (A, ca, 1), (B, cb, 2), (A, ca, 3)] if n == 8 else [(A, ca, 0), (B, cb, 1), (A, ca, 2), (B, cb, 3)]
    s = Song(S['bpm']*(1.24 if hurry else 1), 8*len(form), n, S['swing'], 2 if hurry else 0); lead = []
    for k, (tn, ch, v) in enumerate(form):
        b0 = k*8
        for i in range(8):
            b = b0+i; c = ch[i]; nx = (ch[i+1] if i < 7 else form[(k+1) % len(form)][1][0])[0][2]; fill = i == 7; x8 = range(n)
            if name == 'menu':
                walk(s, b, c, nx, .55) if v in (1, 2, 3) else [s.play('bass', b, e, 2, root([q for q in c if q[0] <= e][-1])+(7 if e % 8 == 4 and len(c) == 1 else 0), .5, .6, .05) for e in (0, 4)]
                comp(s, 'uke', b, c, [(0, 1), (2, 1), (3, 1), (4, 1), (6, 1), (7, 1)], .30, 60); [s.hit('brush', b, e, .22) for e in (2, 6)]; [s.hit('hat', b, e, .10+.05*(e % 2 == 0)) for e in x8]; [s.hit('kick', b, e, .42) for e in (0, 4)]; [s.hit('wood', b, e, .16) for e in ((5, 6, 7) if fill else (3,))]
            if name == 'diner':
                walk(s, b, c, nx, .62); comp(s, 'piano', b, c, [(1, 1), (4, .8), (7, 1)] if i % 2 else [(0, 1.2), (3, 1), (5, 1)], .20, 58); [s.hit('ride', b, e, g) for e, g in ((0, .16), (2, .20), (3, .11), (4, .16), (6, .20), (7, .11))]; [s.hit('hat', b, e, .2) for e in (2, 6)]; [s.hit('kick', b, e, .28) for e in (0, 4)]; [s.hit('brush', b, e, .24) for e in ((2, 4, 5, 6, 7) if fill else (2, 6))]; s.hit('rim', b, 3, .10)
            if name == 'ship':
                [s.play('bass', b, e, 2, root([q for q in c if q[0] <= e][-1])+(0 if e == 0 or len(c) > 1 else 7-12*(root(c[0]) > 42)), .62, .8, .05) for e in (0, 3)]; comp(s, 'acc', b, c, [(1, 1), (2, 1), (4, 1), (5, 1)], .055, 57, .5); s.hit('stomp', b, 0, .55); s.hit('clap', b, 3, .22); [s.hit('tamb', b, e, .12 if e % 3 else .18) for e in range(6)]; v >= 2 and [s.hit('shake', b, e+.5, .08) for e in range(6)]; fill and [s.hit('woodl', b, e, .24) for e in (3, 4, 5)]
            if name == 'street':
                r = root(c[0], 29); q = root(c[-1], 29); [s.play('slap', b, e, l, (r if e < 4 else q)+o, .40, .8, .03) for e, l, o in ((0, 1, 0), (1.5, .5, 12), (2.5, .5, 0), (3, .5, 10 if len(c[0][3]) > 3 and c[0][3][3] == 10 else 7), (4, .8, 0), (5.5, .5, 12), (6.5, .5, 7), (7, .5, 9), (7.5, .5, 11))]
                comp(s, 'clav', b, c, [(.5, .4), (1, .4), (2.5, .4), (3.5, .4), (4.5, .4), (5, .4), (6.5, .4), (7.5, .4)], .11, 58, .8); [s.hit('kick', b, e, .6) for e in (0, 2.5, 4, 5.5)]; [s.hit('snare', b, e, .34) for e in ((2, 6, 7, 7.5) if fill else (2, 6))]; [s.hit('hat', b, e/2, .09+.06*(e % 2 == 0)) for e in range(16)]; s.hit('ohat', b, 7, .09); v >= 1 and [s.hit('clap', b, e, .2) for e in (2, 6)]; v == 2 and [s.play('pad', b, t, l, m, .05, 1) for t, l, r, qq in c for m in voicing(r, qq, 60)]
            if name == 'ice':
                [s.play('pizz', b, e, 2, root([q for q in c if q[0] <= e][-1])+(7 if e == 4 and len(c) == 1 else 0), .75, 1, .15) for e in (0, 3, 4)]; arp = voicing(c[0][2], c[0][3], 67); [s.play('box', b, e, 1, (voicing(c[-1][2], c[-1][3], 67) if e >= 4 else arp)[(e % 4*2 % 3+(e // 4)) % 3], .15, 1, .5) for e in x8]; [s.hit('sleigh', b, e, .30 if e % 2 == 0 else .15) for e in x8]; [s.hit('kick', b, e, .30) for e in (0, 4)]; [s.hit('brush', b, e, .16) for e in (2, 6)]; v >= 2 and [s.play('pad', b, t, l, m, .07, 1, .5) for t, l, r, q in c for m in voicing(r, q, 55)]; fill and [s.hit('wood', b, e, .16) for e in (4, 5, 6, 7)]
            if name == 'lava':
                [s.play('bass', b, e, l, (root(c[0], 33) if e < 6 else root((0, 0, nx), 33))+o, .68, .85, .05) for e, l, o in ((3, 3, 7 if len(c) == 1 else root(c[-1], 33)-root(c[0], 33)), (6, 2, 0))]; i == 0 and s.play('bass', b, 0, 2, root(c[0], 33), .68, .8, .05)
                vo = voicing(c[0][2], c[0][3], 64)[:3]; vz = voicing(c[-1][2], c[-1][3], 64)[:3]; [s.play('piano', b, e, 1, ((vo if e < 4 else vz)[j % 3])+(12 if j == 3 else 0), .22, .7) for e, j in zip((0, 1, 2, 3, 5, 6, 7), (0, 2, 1, 3, 2, 0, 3))]; [s.hit('congal' if e in (6, 7) else 'congah', b, e, .34 if e in (2, 6, 7) else .14) for e in (0, 2, 3, 4, 6, 7)]; [s.hit('bell', b, e, .11) for e in (0, 2, 4, 6)]; [s.hit('wood', b, e, .20) for e in ((0, 3, 6) if b % 2 == 0 else (2, 4))]; [s.hit('shake', b, e, .10) for e in x8]; s.hit('kick', b, 0, .4); s.hit('kick', b, 3, .3); fill and [s.hit('timb', b, e, .3) for e in (4, 5, 6, 6.5, 7, 7.5)]
            if name == 'space':
                [s.play('synb', b, e, 1, root(c[0], 28)+12*(e % 2), .38, .7, .05) for e in x8]; ar = voicing(c[0][2], c[0][3], 64)[:3]; [s.play('box', b, e/2, .5, ar[e % 3]+12*(e % 4 == 3), .09, 1, .5) for e in range(16)]; [s.hit('kick', b, e, .55) for e in (0, 2, 4, 6)]; [s.hit('clap', b, e, .30) for e in (2, 6)]; [s.hit('ohat', b, e, .10) for e in (1, 3, 5, 7)]; [s.hit('hat', b, e/2, .07) for e in range(16)]; v >= 1 and [s.play('pad', b, t, l, m, .06, 1, .5) for t, l, r, q in c for m in voicing(r, q, 55)]; fill and [s.hit('snare', b, e, .26) for e in (6, 6.5, 7, 7.5)]
            if hurry: [s.hit('woodl' if e % 2 else 'wood', b, e, .12) for e in range(0, n)]; [s.hit('shake', b, e+.5, .09) for e in range(n)]
        # the tune, handed from one instrument to the next
        P = {'menu': ('whistle', 'whistle', 'clar', 'whistle'), 'diner': ('clar', 'clar', 'brass', 'clar'), 'ship': ('acc', 'acc', 'whistle', 'acc'), 'street': ('brass', 'brass', 'clar', 'brass'), 'ice': ('glock', 'glock', 'whistle', 'glock'), 'lava': ('marimba', 'brass', 'brass', 'brass'), 'space': ('lead', 'lead', 'lead', 'lead')}[name][v]
        G = dict(whistle=.34, clar=.42, acc=.20, brass=.26, glock=.40, marimba=.62, lead=.24)[P]; keep = s.x, s.wet; s.x = np.zeros(s.N); s.wet = np.zeros(s.N); s.mel(P, b0, tn, G, 0, .92); lead.append((b0, s.x, s.wet)); s.x, s.wet = keep
        D = {'menu': (None, 'glock', 'pizz', 'clar'), 'diner': (None, 'brass', 'clar', 'glock'), 'ship': (None, 'pizz', 'pizz', 'glock'), 'street': (None, 'clar', 'glock', 'lead'), 'ice': (None, 'pizz', 'glock', 'whistle'), 'lava': ('pizz', 'marimba', 'marimba', 'marimba'), 'space': (None, 'glock', 'glock', 'glock')}[name][v]
        if D: g = dict(glock=.16, pizz=.42, clar=.20, brass=.13, lead=.10, whistle=.14, marimba=.34)[D]; s.mel(D, b0, tn, g, 1 if D == 'glock' and name not in ('ice', 'space') else 0) if D in ('glock', 'marimba') else s.under(D, b0, tn, ch, g)
    band = lambda x: filt(x, lambda f: (f > 280)*(f < 5000)*1.); acc = band(s.x); k = s.N//len(form)
    for i, (b0, x, w) in enumerate(lead): g = min(4, max(.3, 10**(3.5/20)*acc[i*k:(i+1)*k].std()/band(x)[i*k:(i+1)*k].std())); s.x += x*g; s.wet += w*g          # the tune stays the same amount above the band whoever plays it
    return name+('_h' if hurry else ''), s.done(name+('_h' if hurry else ''))

def jingles():
    s = Song(150, 3, 8, .5); s.N += SR; s.x = np.zeros(s.N); s.wet = np.zeros(s.N)
    for e, l, c in ((0, 1, (60, 64, 67, 72)), (1, 1, (60, 64, 67, 72)), (2, 1, (60, 64, 67, 72)), (3, 2, (60, 65, 69, 77)), (5, 1, (62, 67, 71, 79)), (6, 2, (62, 67, 71, 74)), (8, 6, (60, 64, 67, 76, 84))): [s.play('brass', 0, e, l, m, .20) for m in c]; s.play('glock', 0, e, l, c[-1]+12, .25); s.play('bass', 0, e, l, c[0]-12, .5)
    [s.play('glock', 0, 8+i*.5, 1, m, .22) for i, m in enumerate((84, 88, 91, 96, 100, 103))]; [s.hit('snare', 0, e, .3) for e in (0, 1, 2, 3, 5, 6, 6.5, 7, 7.5)]; s.hit('kick', 0, 8, .6); s.hit('ride', 0, 8, .4); s.done('win', .16)
    s = Song(104, 2, 8, .5); s.N += SR; s.x = np.zeros(s.N); s.wet = np.zeros(s.N)
    for e, l, c in ((0, 2, (67, 63, 60)), (2, 2, (66, 62, 59)), (4, 2, (65, 61, 58)), (6, 5, (64, 60, 55))): [s.play('brass', 0, e, l, m, .2) for m in c]; s.play('bass', 0, e, l, c[-1]-12, .5); s.play('pizz', 0, e+1, 1, c[0], .4)
    s.hit('wood', 0, 12, .3); s.hit('woodl', 0, 13, .3); s.done('lose', .15); return 'jingles', 0

# ------------------------------------------------------------------ voices: a buzzing throat through three moving formants
V = dict(a=(820, 1280, 2700), e=(520, 1900, 2600), i=(310, 2350, 3100), o=(480, 860, 2500), u=(330, 760, 2400), m=(250, 900, 2100))
def voice(path, f0, L, size=1., breath=.04, gate=None, buzz=1.):      # path: [(vowel, when 0..1)], f0: pitch over 0..1
    t = T(L); u = t/L; F = np.array([np.interp(u, [w for _, w in path], [V[v][k]*size for v, _ in path]) for k in range(3)]); f = np.interp(u, np.linspace(0, 1, len(f0)), f0)*(1+.012*np.sin(TAU*6.5*t)); ph = np.cumsum(f)/SR; x = np.zeros(len(t)); k = 1
    while k*min(f0) < 7500 and k < 60:
        q = k*f; a = sum(g*np.exp(-((q-F[j])/(b*size))**2) for j, (g, b) in enumerate(((1, 150), (.7, 210), (.35, 320))))+.02; x += a*np.sin(TAU*k*ph+k*k*.3)/k**(.35*buzz)*(q < 9500); k += 1
    n = np.random.default_rng(7).standard_normal(len(t)); x += breath*filt(n, lambda f: hp(1500)(f)*lp(6000)(f)); e = np.minimum(1, t/.018)*np.minimum(1, (L-t)/.06); return x*e*(np.interp(u, np.linspace(0, 1, len(gate)), gate) if gate else 1)
def voices():
    y = lambda p, L, q=1.: [('hey', voice([('e', 0), ('e', .35), ('i', 1)], [p*.95, p*1.28, p*1.05], L, q)), ('ouch', voice([('a', 0), ('o', .5), ('u', 1)], [p*1.55, p*1.2, p*.62], L*2, q)), ('yay', voice([('i', 0), ('e', .22), ('e', .6), ('i', 1)], [p*1.0, p*1.5, p*1.62, p*1.35], L*1.45, q))]
    who = [y(330, .24, 1.12), y(415, .22, 1.22), None, y(205, .30, .92), None, None, y(470, .20, 1.3), None]
    who[2] = [('hey', voice([('i', 0), ('e', .3), ('a', .6), ('u', 1)], [520, 780, 700, 520], .34, 1.3)), ('ouch', voice([('i', 0), ('a', .3), ('a', .7), ('u', 1)], [900, 980, 760, 430], .55, 1.3)), ('yay', voice([('m', 0), ('i', .2), ('e', .5), ('a', .8), ('u', 1)], [600, 900, 980, 900, 640], .48, 1.3))]      # cat
    rib = lambda p, n, L: voice([('o', 0), ('a', .5), ('o', 1)], [p, p*1.5, p*1.15], L, 1.05, gate=[v for _ in range(n) for v in (.05, 1, .8)], buzz=.7); who[4] = [('hey', np.concatenate([rib(170, 4, .13), np.zeros(400), rib(230, 4, .12)])), ('ouch', rib(330, 14, .5)[::-1]), ('yay', np.concatenate([rib(200, 4, .11), np.zeros(300), rib(260, 4, .11), np.zeros(300), rib(340, 5, .15)]))]      # frog
    bl = lambda fs, L: np.concatenate([(np.sign(np.sin(TAU*f*T(L)))*.3+np.sin(TAU*f*T(L)))*np.minimum(1, T(L)/.004)*np.minimum(1, (L-T(L))/.012) for f in fs]); who[5] = [('hey', filt(bl((660, 990), .075), lp(4200))), ('ouch', filt(bl((1180, 940, 740, 560, 420, 310), .065), lp(4200))), ('yay', filt(bl((660, 880, 1100, 1320), .065), lp(4200)))]       # robot
    hk = lambda p, L: voice([('a', 0), ('e', .5), ('a', 1)], [p, p*1.12, p*.92], L, 1.0, buzz=.4); who[7] = [('hey', np.concatenate([hk(300, .10), np.zeros(300), hk(350, .14)])), ('ouch', hk(480, .10)*0+hk(420, .10)), ('yay', np.concatenate([hk(330, .09), np.zeros(300), hk(390, .09), np.zeros(300), hk(460, .16)]))]; who[7][1] = ('ouch', voice([('a', 0), ('e', .4), ('u', 1)], [560, 480, 240], .5, 1.0, buzz=.4))       # penguin
    for i, w in enumerate(who): [write(f'v{i}_{n}', filt(np.pad(x, (0, 200)), lambda f: hp(160)(f)*lp(6500)(f)), .72) for n, x in w]
    return 'voices', 0

def effects():
    r = np.random.default_rng(11); n = lambda L: r.standard_normal(int(L*SR)); e = lambda L, a, d: np.minimum(1, T(L)/a)*np.exp(-T(L)/d); unit = lambda x: x/(np.abs(x).max()+1e-9)
    sweep = lambda L, f0, f1, d, c=1.: np.sin(TAU*np.cumsum(f0*(f1/f0)**((T(L)/L)**c))/SR)*e(L, .003, d); nz = lambda L, f, a, d: unit(filt(n(L), f))*e(L, a, d); bub = lambda f, L=.09: sweep(L, f, f*2.1, L*.45)
    def mix(L, *p):
        x = np.zeros(int(L*SR))
        for t, g, y in p: i = int(t*SR); y = y[:len(x)-i]; x[i:i+len(y)] += y*g
        return x
    gl = lambda m, d=.4: note('glock', m, d); mr = lambda m: note('marimba', m, .3); W = write
    W('pick', mix(.14, (0, 1, sweep(.10, 420, 980, .035)), (0, .2, nz(.03, hp(3000), .001, .006))), .55); W('put', mix(.16, (0, 1, sweep(.12, 300, 170, .03)), (0, .5, nz(.05, bp(1500, 900), .001, .010))), .6); W('add', mix(.2, (0, 1, bub(330)), (.05, .7, bub(470, .07)), (.0, .25, nz(.1, bp(2400, 1200), .004, .02))), .6)
    for i, f in enumerate((640, 720, 580)): W(f'chop{i}', mix(.12, (0, 1, nz(.05, bp(3200, 1800), .0008, .007)), (0, .9, drum('wood')*.5), (0, .8, sweep(.08, f*.5, f*.34, .018))), .62)
    W('chopped', mix(.5, (0, .6, mr(79)), (.055, .8, mr(84)), (.055, .25, gl(96))), .6); W('pour', mix(.5, *[(.02+i*.045, .8-.05*i, bub(260+40*((i*7) % 5)+i*18, .08)) for i in range(8)], (0, .3, nz(.45, bp(1100, 700), .04, .14))), .6)
    W('throw', nz(.24, bp(1500, 900), .06, .05)+.35*sweep(.24, 380, 820, .08), .45); W('catch', mix(.15, (0, 1, nz(.06, lp(1600), .001, .014)), (0, .8, sweep(.1, 260, 420, .03))), .6); W('land', mix(.16, (0, 1, sweep(.14, 190, 90, .03)), (0, .4, nz(.05, bp(900, 600), .001, .012))), .55)
    W('dash', nz(.22, lambda f: bp(900, 700)(f)+.5*bp(2600, 1400)(f), .018, .05)+.25*sweep(.22, 300, 640, .05), .5); [W(f'step{i}', mix(.06, (0, 1, nz(.05, bp(700+300*i, 500), .001, .007)), (0, .6, sweep(.05, 210+30*i, 130, .01))), .34) for i in (0, 1)]
    W('deny', mix(.26, (0, 1, np.tanh(sweep(.11, 196, 180, .06)*2)), (.11, .9, np.tanh(sweep(.13, 156, 140, .06)*2))), .42); W('trash', mix(.4, *[(.02+.04*i, .8*r.random()+.2, nz(.08, bp(1500+2500*r.random(), 1200), .002, .014)) for i in range(7)], (.05, .5, sweep(.2, 260, 120, .06))), .5)
    for c in range(4):       # the till rings a step higher for every dish in a row
        k = (0, 2, 4, 7)[c]; W(f'serve{c}', mix(1.1, (0, .5, nz(.05, hp(4000), .001, .012)), *[(.05+.065*i, .9, gl(m+k, .5)) for i, m in enumerate((79, 84, 88, 91)[:3+(c > 1)])], *[(.05+.065*i, .5, mr(m+k-12)) for i, m in enumerate((79, 84, 88))], *([(.32+.05*i, .35, gl(m+k)) for i, m in enumerate((96, 91, 96, 100))] if c == 3 else [])), .68)
    W('wrong', mix(.5, (0, 1, note('brass', 53, .14)), (.17, 1, note('brass', 47, .22))), .5); W('order', mix(.9, (0, 1, gl(88)), (.13, 1, gl(93)), (0, .25, drum('wood')), (.13, .25, drum('wood'))), .52); W('lost', mix(.8, *[(.14*i, .9, note('pizz', m, .2)) for i, m in enumerate((67, 63, 60, 55))], (.42, .5, note('bass', 43, .2))), .6)
    W('done', mix(1.1, (0, 1, harm(1760, T(1), lambda k: {1: 1, 2: .5, 3: .25}.get(k, 0), lambda k: 4+2*k)), (0, .2, nz(.02, hp(5000), .001, .004))), .5); W('warn', mix(.22, (0, 1, note('marimba', 88, .1)), (.08, .9, note('marimba', 88, .1))), .5)
    W('ignite', mix(.8, (0, 1, nz(.7, lp(700), .05, .2)), (0, .7, sweep(.5, 70, 150, .2)), (.02, .35, nz(.5, bp(2200, 1400), .03, .12))), .7); W('out', mix(.6, (0, 1, nz(.5, hp(2500), .01, .14)), (.02, .3, sweep(.3, 500, 160, .1))), .5)
    c = np.zeros(SR*2); [np.add.at(c, (int(r.random()*len(c))+np.arange(260)) % len(c), r.standard_normal(260)*np.exp(-np.arange(260)/(18+50*r.random()))*r.random()**2) for _ in range(90)]; W('fire', unit(filt(c, hp(700)))+.55*unit(filt(n(2), lambda f: bp(260, 260)(f))*(1+.4*np.sin(TAU*3*T(2)))), .6)
    z = filt(n(1.5), lambda f: hp(2600)(f)*lp(7500)(f)); W('sizzle', unit(z*(1+.4*filt(n(1.5), lp(18))/.03*.3)), .42); b = np.zeros(SR*2); [np.add.at(b, (int(r.random()*len(b))+np.arange(len(y))) % len(b), y*(.4+.6*r.random())) for y in (bub(180+260*r.random(), .05+.05*r.random()) for _ in range(34))]; W('boil', b, .5); W('spray', unit(filt(n(1), lambda f: bp(3600, 2200)(f)+.4*bp(900, 500)(f))), .45)
    W('fall', sweep(.75, 1150, 300, .6, .8)*(1+.15*np.sin(TAU*9*T(.75)))*np.minimum(1, (.75-T(.75))/.05), .4); W('splash', mix(.7, (0, 1, nz(.6, lambda f: bp(1400, 1300)(f), .006, .12)), (.05, .6, bub(240, .12)), (.14, .5, bub(330)), (.22, .4, bub(460))), .65); t = T(.5); W('boing', np.sin(TAU*np.cumsum(190+120*np.sin(TAU*13*t)*np.exp(-t*6)+90*t)/SR)*np.exp(-t/.16)+.3*mix(.5, (0, 1, nz(.05, lp(1200), .001, .012))), .65)
    W('back', mix(.8, *[(.045*i, .8, gl(m)) for i, m in enumerate((84, 88, 91, 96, 100))]), .5); h = lambda f: sum(np.sin(TAU*f*k*T(.2))/k**.8 for k in range(1, 9))*np.minimum(1, T(.2)/.012)*np.minimum(1, (.2-T(.2))/.03); hh = unit(h(392)+h(494)); W('honk', filt(np.concatenate([hh[:int(.11*SR)], np.zeros(900), hh]), lp(2800)), .5)
    W('vent', nz(.9, lambda f: bp(2400, 1900)(f)+.5*bp(500, 300)(f), .12, .3), .5); W('wash', mix(.3, (0, 1, nz(.26, bp(2600, 1400), .05, .07)), (.08, .4, bub(520, .06)), (.16, .35, bub(700, .05))), .42); W('washed', mix(.5, (0, 1, harm(1480, T(.4), lambda k: {1: 1, 2: .2, 3: .5}.get(k, 0), lambda k: 9+4*k)), (.05, .5, gl(98))), .5); W('plate', mix(.4, (0, 1, harm(1180, T(.25), lambda k: {1: 1, 2: .5, 3: .6, 5: .3}.get(k, 0), lambda k: 20+6*k)), (.07, .7, harm(1310, T(.25), lambda k: {1: 1, 2: .5, 3: .6}.get(k, 0), lambda k: 22+6*k))), .5)
    W('spout', mix(.3, (0, 1, bub(300, .12)), (0, .5, nz(.2, lp(900), .01, .04))), .5); W('count', mix(.3, (0, 1, mr(72)), (0, .6, drum('wood')), (0, .5, note('pizz', 60, .1))), .7); W('go', mix(.9, *[(0, .5, note('brass', m, .4)) for m in (60, 64, 67, 72)], (0, .7, gl(96)), (.05, .5, gl(100)), (0, .4, drum('clap'))), .7); W('tick', drum('woodl')+.4*np.pad(drum('wood'), (0, 0))[:len(drum('woodl'))], .5)
    t = T(.9); pea = np.sin(TAU*2300*t+6*np.sin(TAU*32*t))+.5*np.sin(TAU*2700*t+6*np.sin(TAU*32*t+1)); g = np.minimum(1, t/.02)*np.minimum(1, (.9-t)/.08)*((t < .14) | (t > .2)); W('whistle', filt(pea*g, lp(4500)), .42)
    for i, m in enumerate((79, 84, 91)): W(f'star{i}', mix(1.2, (0, .9, gl(m)), (.05, .6, gl(m+4)), (.10, .6, gl(m+7)), (0, .6, mr(m-12)), (0, .3, drum('clap')), *([(.18+.06*k, .4, gl(q)) for k, q in enumerate((96, 100, 103, 108))] if i == 2 else [])), .7)
    W('move', mix(.12, (0, 1, mr(81))), .42); W('ok', mix(.35, (0, .9, mr(79)), (.06, 1, mr(86)), (.06, .3, gl(98))), .55); W('cancel', mix(.3, (0, 1, mr(74)), (.06, .9, mr(67))), .5); W('join', mix(.5, *[(.05*i, .9, mr(m)) for i, m in enumerate((72, 76, 79, 84))], (.2, .4, gl(96))), .6); W('coin', mix(.3, (0, .8, gl(100, .1)), (.05, .9, gl(103, .2))), .32)
    return 'effects', 0

if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True); only = sys.argv[2:]
    with Pool(4) as p:
        R = [p.apply_async(render, a) for a in [(k, h) for k in SONGS for h in (False, True) if not (k == 'menu' and h)]]+[p.apply_async(f) for f in (jingles, voices, effects)]
        for q in R: k, l = q.get(); print(f'{k} {l:.1f}s' if l else k, end='  ')
    print()
