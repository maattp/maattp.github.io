#!/usr/bin/env python3
"""All sound, synthesised from nothing: tools/audiogen.py OUTDIR [name...]   (needs numpy)
Ten tunes of 32 bars (melodies, chords and drum parts are written out below) and the effects."""
import sys, wave, re, zlib
from multiprocessing import Pool
import numpy as np
SR = 22050; O = sys.argv[1]; only = sys.argv[2:]; pi2 = 2*np.pi


def save(n, x, peak=.9):
    x = np.asarray(x, float); x = x/(np.abs(x).max()+1e-9)*peak
    w = wave.open(f'{O}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()


def filt(x, lo=None, hi=None):              # circular, so loops stay seamless
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR)
    if hi: F = F/(1+(f/hi)**4)
    if lo: F = F*(1-1/(1+(f/lo)**4))
    return np.fft.irfft(F, len(x))


def T(s): return np.arange(int(SR*s))/SR
def noise(t, seed=1): return np.random.default_rng(seed).standard_normal(len(t))
def hz(m): return 440*2**((m-69)/12)
def ends(t, a=.004, r=.012): return np.minimum(t/a, 1)*np.clip((t[-1]-t)/r, 0, 1)


# ---- instruments: f in Hz, d in seconds
def harm(f, t, amp, cut=None, vib=0, n=40):
    ph = pi2*f*(t+(vib*.0045*np.sin(pi2*5.6*t)*np.clip((t-.12)*6, 0, 1)/5.6 if vib else 0)); x = np.zeros_like(t)
    for k in range(1, n+1):
        if k*f > 9800: break
        a = amp(k)
        if a is not None and a != 0: x += a*np.sin(k*ph+k*k*.3)*(1/(1+(k*f/cut)**4) if cut is not None else 1)
    return x


def saw(k): return 1/k
def square(k): return 1/k if k & 1 else 0
def pulse(w): return lambda k: np.sin(np.pi*k*w)/k*1.4


def pluck(f, d, p=.2, d0=2.5, d1=.35, bright=1.):        # a string: high partials die first
    t = T(d); x = np.zeros_like(t)
    for k in range(1, 30):
        if k*f > 9800: break
        x += np.sin(pi2*k*f*(1+.00008*k*k)*t)*np.sin(np.pi*k*p)/k**(1.4-.5*bright)*np.exp(-t*(d0+d1*k**1.3*(f/220)**.4))
    return x*ends(t, .0015)


def i_banjo(f, d): return pluck(f, max(d, .35), .09, 5, .5, 1.3)*1.6
def i_guitar(f, d): return pluck(f, max(d, .4), .17, 2.6, .3, .9)*1.3
def i_twang(f, d): t = T(d+.25); return (pluck(f, d+.25, .08, 1.6, .12, 1.1)*(1+.45*np.sin(pi2*7.5*t)))*1.5
def i_pizz(f, d): return pluck(f, .35, .3, 9, .9, .5)*1.7
def i_harp(f, d): return pluck(f, max(d, .7), .35, 3, .5, .5)*1.3
def i_slap(f, d): t = T(d); return (harm(f, t, saw, 300+2600*np.exp(-t/.045))*.9+np.sin(pi2*f*t)*.6)*np.exp(-t/.5)*ends(t, .002, .02)
def i_sub(f, d): t = T(d); return (harm(f, t, saw, 250+900*np.exp(-t/.09))+.5*np.sin(pi2*f*t))*ends(t, .004, .02)
def i_acid(f, d): t = T(d); return np.tanh(harm(f, t, saw, 350+2200*np.exp(-t/.07))*1.6)*ends(t, .003, .02)
def i_upright(f, d): return pluck(f, d, .4, 2.2, .5, .4)*1.5+np.sin(pi2*f*T(d))*np.exp(-T(d)/.35)*.5
def i_lead(f, d): t = T(d); return (harm(f*1.003, t, saw, 2600+2500*np.exp(-t/.12), 1)+harm(f*.997, t, saw, 2600+2500*np.exp(-t/.12), 1))*.55*ends(t, .008, .03)
def i_square(f, d): t = T(d); return harm(f, t, square, 4200, 1)*.8*ends(t, .006, .025)*(.65+.35*np.exp(-t/.2))
def i_super(f, d): t = T(d+.05); return sum(harm(f*q, t, saw, 5200, .4) for q in (.992, .997, 1, 1.004, 1.009))*.3*ends(t, .006, .06)
def i_fiddle(f, d): t = T(d); return harm(f, t, lambda k: (1/k)*(1.5 if k in (2, 3, 5) else .8), 3800, 1.3)*.7*np.minimum(t/.035, 1)*ends(t, .03, .03)
def i_flute(f, d): t = T(d); return (harm(f, t, lambda k: [1, .32, .12, .05, .03][k-1] if k < 6 else 0, None, 1.4)+.10*filt(noise(t, 5), f*.8, f*3)*np.exp(-t/.06)+.03*filt(noise(t, 6), f, 5000))*np.minimum(t/.03, 1)*ends(t, .02, .04)*1.1
def i_whistle(f, d): t = T(d); return (np.sin(pi2*f*2*(t+.0007*np.sin(pi2*5.5*t)*np.clip(t*4, 0, 1)))+.02*noise(t))*np.minimum(t/.04, 1)*ends(t, .03, .05)*.8
def i_brass(f, d): t = T(d); return harm(f, t, saw, 500+3300*np.minimum(t/.045, 1)*(.6+.4*np.exp(-t/.18)), .8)*.9*ends(t, .012, .035)
def i_steel(f, d): t = T(max(d, .5)); return sum(a*np.sin(pi2*f*r*t+b)*np.exp(-t*q) for r, a, q, b in ((1, 1, 4, 0), (2.003, .75, 5.5, 1), (3.01, .3, 9, 2), (4.02, .22, 12, 3), (5.9, .1, 20, 0)))*ends(t, .002)*(1+.12*np.sin(pi2*6*t))
def i_marimba(f, d): t = T(.5); return (np.sin(pi2*f*t)*np.exp(-t*7)+.35*np.sin(pi2*f*3.93*t)*np.exp(-t*22)+.12*np.sin(pi2*f*9.2*t)*np.exp(-t*50))*ends(t, .0015)*1.2
def i_bell(f, d): t = T(1.1); return sum(a*np.sin(pi2*f*r*t)*np.exp(-t*q) for r, a, q in ((1, 1, 3.5), (2.76, .5, 6), (5.4, .28, 10), (8.9, .1, 16)) if f*r < 10500)*ends(t, .001)
def i_epiano(f, d): t = T(d+.2); return np.sin(pi2*f*t+1.5*np.exp(-t/.25)*np.sin(pi2*f*t)+.5*np.exp(-t/.05)*np.sin(pi2*f*7*t))*np.exp(-t/.9)*ends(t, .003, .1)
def i_clav(f, d): t = T(min(d, .18)); return np.tanh(pluck(f, len(t)/SR, .06, 6, .4, 1.3)*2.2)*.8
def i_organ(f, d): t = T(d); return sum(np.sin(pi2*f*k*(t+.0006*np.sin(pi2*6.3*t)))*a for k, a in ((.5, .5), (1, 1), (1.5, .4), (2, .7), (3, .35), (4, .25)) if f*k < 9000)*.45*ends(t, .006, .03)
def i_pad(f, d): t = T(d); return (harm(f*1.004, t, saw, 1300, 0, 14)+harm(f*.996, t, saw, 1300, 0, 14))*.5*np.minimum(t/.12, 1)*ends(t, .1, .12)
def i_strings(f, d): t = T(d); return (harm(f*1.003, t, saw, 2600, 1)+harm(f*.996, t, saw, 2600, .7))*.5*np.minimum(t/.07, 1)*ends(t, .05, .08)
def i_choir(f, d): t = T(d); return harm(f, t, lambda k: np.exp(-((k*f-650)/420)**2)+.5*np.exp(-((k*f-1100)/300)**2)+.25/k, None, 1.5)*.9*np.minimum(t/.09, 1)*ends(t, .08, .1)
def i_arp(f, d): t = T(d+.05); return harm(f, t, pulse(.3), 1200+3200*np.exp(-t/.06))*np.exp(-t/.14)*ends(t, .002, .02)
def i_dist(f, d): t = T(d); x = harm(f, t, saw, None, .5, 24)+harm(f*1.4983, t, saw, None, .5, 20)+.7*harm(f*2.004, t, saw, None, .5, 16); return filt(np.tanh(x*2.6), 90, 3400)*ends(t, .002, .015)
def i_solo(f, d): t = T(d); return filt(np.tanh(harm(f, t, saw, None, 2, 24)*3+.4*np.sin(pi2*f*t)), 200, 3600)*ends(t, .004, .02)*.8
def i_mute(f, d): t = T(.11); return filt(np.tanh((harm(f, t, saw, 1700, 0, 20)+harm(f*1.4983, t, saw, 1500, 0, 20))*2.4), 80, 2400)*np.exp(-t/.045)*ends(t, .002, .02)


def drum(n):
    if n == 'k': t = T(.24); return np.sin(pi2*(47*t+8.5*(1-np.exp(-t*34))))*np.exp(-t/.10)*1.25+filt(noise(t), 1500)*np.exp(-t/.003)*.25
    if n == 'K': t = T(.16); return np.tanh(np.sin(pi2*(52*t+9*(1-np.exp(-t*45))))*np.exp(-t/.06)*1.9)+filt(noise(t), 2500)*np.exp(-t/.004)*.5
    if n == 's': t = T(.22); return (np.sin(pi2*192*t)+.6*np.sin(pi2*331*t))*np.exp(-t/.045)*.6+filt(noise(t, 2), 900, 8000)*np.exp(-t/.065)*.62
    if n == 'S': t = T(.32); g = np.where(t < .17, 1, np.exp(-(t-.17)/.012)); return np.sin(pi2*180*t)*np.exp(-t/.05)*.7+filt(noise(t, 3), 500, 7000)*(.35+.65*np.exp(-t/.05))*g*.62      # gated
    if n == 'g': t = T(.1); return filt(noise(t, 4), 1200, 7000)*np.exp(-t/.022)*.25
    if n == 'b': t = T(.18); return filt(noise(t, 5), 1800, 7000)*(.25+.75*np.exp(-((t-.06)/.05)**2))*np.exp(-t/.07)*.5       # brush
    if n == 'h': t = T(.05); return filt(noise(t, 6), 6000)*np.exp(-t/.013)*.42
    if n == 'o': t = T(.2); return filt(noise(t, 7), 5500)*np.exp(-t/.065)*.4
    if n == 'x': t = T(.06); return filt(noise(t, 8), 4500, 9000)*np.sin(np.pi*np.minimum(t/.055, 1))*.26      # shaker
    if n == 'j': t = T(.14); return sum(np.sin(pi2*f*t+f) for f in (5200, 6130, 7340, 8110))*np.exp(-t/.035)*.11+filt(noise(t, 9), 6000)*np.exp(-t/.03)*.12     # sleigh bells
    if n == 'c': t = T(.2); return filt(noise(t, 10), 900, 5200)*(np.exp(-t/.055)+.7*(t % .011 < .004)*(t < .034))*.6
    if n == 'r': t = T(.05); return (np.sin(pi2*1700*t)+np.sin(pi2*2450*t))*np.exp(-t/.008)*.5
    if n == 'w': t = T(.13); return np.tanh((np.sign(np.sin(pi2*562*t))+np.sign(np.sin(pi2*845*t)))*.6)*np.exp(-t/.035)*.26       # cowbell
    if n in 'TtUu': f = {'T': 82, 't': 112, 'U': 150, 'u': 205}[n]; t = T(.3); return np.sin(pi2*(f*t+f*.035*(1-np.exp(-t*25))))*np.exp(-t/.10)*.95+filt(noise(t, 11), 300, 2500)*np.exp(-t/.012)*.3
    if n in 'nm': f = {'n': 330, 'm': 225}[n]; t = T(.2); return np.sin(pi2*(f*t+f*.012*(1-np.exp(-t*40))))*np.exp(-t/.055)*.7+filt(noise(t, 12), 800, 3500)*np.exp(-t/.006)*.35      # conga
    if n == 'C': t = T(1.3); return filt(noise(t, 13), 3500)*np.exp(-t/.34)*.42+sum(np.sin(pi2*f*t) for f in (3170, 4230, 5410, 6990))*np.exp(-t/.2)*.03


NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): m = re.match(r'([A-G])([#b]*)(-?\d)$', s); return NOTE[m[1]]+m[2].count('#')-m[2].count('b')+12*(int(m[3])+1)
KIND = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'm6': (0, 3, 7, 9), '5': (0, 7), 'sus': (0, 5, 7)}
def chord(s): m = re.match(r'([A-G][#b]?)(.*)$', s); r = midi(m[1]+'2'); return r, KIND[m[2]]


def voiced(ch, lo):          # the chord's notes, packed just above lo
    r, k = ch; return sorted((r+i-lo) % 12+lo for i in k)


def tune(name, s):
    rng = np.random.default_rng(zlib.crc32(name.encode())); st = 60/s['bpm']/4; N = int(round(SR*st*16*32)); dry, wet, duck = np.zeros(N), np.zeros(N), np.zeros(N); sw = s.get('swing', 0)*st; cache = {}
    def put(bus, x, at, g):
        i = int(round(at*SR)) % N; n = min(len(x), N); e = min(n, N-i); bus[i:i+e] += x[:e]*g
        if n > e: bus[:n-e] += x[e:n]*g
    def play(ins, m, bar, step, dur, g, rev=.2, ducked=False):
        d = max(.04, dur*st*s.get('gate', {}).get(ins, .94)); k = (ins, m, round(d, 3))
        if k not in cache: cache[k] = globals()['i_'+ins](hz(m), d)
        at = (bar*16+step)*st+(sw if int(step) % 4 == 2 and s.get('sw8') else sw if int(step) % 2 == 1 and not s.get('sw8') else 0)+rng.normal(0, .0012); g *= 1+rng.normal(0, .05); put(duck if ducked else dry, cache[k], at, g); put(wet, cache[k], at, g*rev)
    def hit(ch_, bar, step, g=1): k = ('d', ch_); cache.setdefault(k, drum(ch_)); at = (bar*16+step)*st+(sw if (step % 4 == 2 if s.get('sw8') else step % 2) else 0); put(dry, cache[k], at, g*s.get('dr', .5)); put(wet, cache[k], at, g*(0 if ch_ in 'kKhox' else .09))
    ca, cb = s['A'].split(), s['B'].split(); ma, mb = s['a'].split('|'), s['b'].split('|'); assert len(ca) == len(cb) == len(ma) == len(mb) == 8, name
    for bar in range(32):
        sec, b = bar//8, bar % 8; B = sec == 2; ch = chord((cb if B else ca)[b]); nx = chord(((cb if B else ca)+[(s['B'] if sec == 1 else s['A']).split()[0]])[b+1]); P = s['parts'][sec]
        # drums
        pat = s['drums'][P.get('drums', 0)]; fill = b == 7 and sec != 3 or bar == 31
        for c_, p in pat.items():
            for i, x in enumerate(p[(bar*16) % len(p):][:16] if len(p) > 16 else p):
                if fill and i >= 8 and c_ not in 'kKhoxj': continue
                if x != '.': hit(c_, bar, i, {'x': 1, 'o': .55, '-': .3}[x])
        if fill:
            for i, c_ in s['fill']: hit(c_, bar, i, .9)
        if b == 0: hit('C', bar, 0, .8 if sec else .6)
        # bass
        for i, d, n in s['bass'][P.get('bass', 0)]:
            r = ch[0]; r = r if r >= s.get('blo', 38) else r+12; r -= 12 if r-12 >= s.get('blo', 38)-2 else 0; third = ch[1][1] if len(ch[1]) > 2 else 7
            m = r+{'1': 0, '3': third, '5': 7, '8': 12, '6': 9, '7': 10, 'n': 0, '4': 5, '2': 2}[n[0]]; m = nx[0]+(-1 if (nx[0]-r) % 12 > 6 else 1 if nx[0] != r else -1)+(12 if nx[0] < s.get('blo', 38)-2 else 0) if n[0] == 'n' else m
            play(s['bins'], m-12*(n.endswith('_')), bar, i, d, s.get('bg', .42), .03)
        # chords and figures
        for ins, lo, pt, g, rev in P.get('comp', []):
            v = voiced(ch, lo)
            for i, d, w in pt:
                for m in ([v[j % len(v)]+12*(j//len(v)) for j in ([w] if isinstance(w, int) else w)] if w != 'all' else v): play(ins, m, bar, i, d, g, rev, ins in ('pad', 'super', 'strings', 'arp'))
        # tune, its echo and its second voice
        for ins, tr, g, rev, second in P.get('lead', []):
            i = 0
            for tok in (mb if B else ma)[b].split():
                n, d = tok.split(':'); d = int(d)
                if n != '-':
                    m = midi(n)+tr
                    if second: c_ = [x for o in range(1, 9) for x in [ch[0]+k+12*(o-2) for k in ch[1]] if x <= m-3]; m = max(c_)
                    play(ins, m, bar, i, d, g, rev)
                    if s.get('echo'): play(ins, m, bar, i+s['echo'][0], d, g*s['echo'][1], rev)
                i += d
            assert i == 16, (name, sec, b, i)
    if s.get('pump'):        # everything soft breathes with the kick
        t = np.arange(N)/SR % (4*st); duck *= 1-s['pump']*np.exp(-t/(st*1.3))
    tr_ = T(1.5 if s.get('hall') else .8); ir = noise(tr_, 42)*np.exp(-tr_/(.33 if s.get('hall') else .15)); ir = filt(ir, 350, 4200); H = np.zeros(N); H[int(.018*SR):int(.018*SR)+len(ir)] = ir/np.sqrt((ir**2).sum())
    mix = filt(dry+duck+np.fft.irfft(np.fft.rfft(wet)*np.fft.rfft(H), N), 38); mix += .9*filt(mix, 1700); mix *= .21/np.sqrt((mix**2).mean()); mix = np.tanh(mix*1.25)/1.05; save(name, mix, .88)
    return name, N/SR


E8 = [(i, 2, 'all') for i in range(0, 16, 2)]
def roll(*o): return [(i*16//len(o), 2, k) for i, k in enumerate(o)]
OFF = [(i, 1.6, 'all') for i in (2, 6, 10, 14)]; HOLD = [(0, 15.6, 'all')]
FILL1 = [(8, 's'), (10, 's'), (11, 's'), (12, 'U'), (13, 'U'), (14, 't'), (15, 'T')]; FILL2 = [(8, 'u'), (9, 'u'), (10, 'U'), (11, 'U'), (12, 't'), (13, 't'), (14, 'T'), (15, 'T')]; FILL3 = [(8, 's'), (11, 's'), (12, 's'), (13, 's'), (14, 's'), (15, 's')]

SONGS = {
 # menu: bright arcade funk, slap bass and brass
 'music0': dict(bpm=146, A='D G A D Bm G A A', B='G A F#m Bm G A D D', bins='slap', bg=.31, dr=.50, blo=38,
  a='F#5:3 A5:3 D6:4 C#6:2 A5:4|B5:3 A5:3 G5:4 D5:2 G5:4|A5:3 C#6:3 E6:4 D6:2 C#6:4|D6:6 A5:2 F#5:4 -:4|D6:3 C#6:3 B5:4 F#5:2 B5:4|B5:3 A5:3 G5:4 B5:2 D6:4|C#6:4 B5:2 C#6:2 E6:4 C#6:4|A5:8 -:2 A4:2 B4:2 D5:2',
  b='D6:6 B5:2 G5:4 B5:4|E6:6 C#6:2 A5:4 C#6:4|C#6:4 A5:2 C#6:2 F#6:4 E6:4|D6:8 B5:4 F#5:4|G5:2 B5:2 D6:4 B5:2 D6:2 G6:4|F#6:2 E6:2 C#6:4 E6:8|F#6:6 E6:2 D6:4 A5:4|D6:8 -:2 A4:2 B4:2 D5:2',
  bass=[[(0, 2, '1'), (2, 1, '8'), (3, 1, '1'), (6, 2, '5'), (8, 2, '1'), (10, 1, '8'), (11, 1, '1'), (12, 2, '6'), (14, 2, 'n')]], fill=FILL1, drums=[{'k': 'x..x..x.x..x....', 's': '....x..-....x..-', 'h': 'x-x-x-x-x-x-x-x-', 'o': '..............x.'}, {'k': 'x..x..x.x..x....', 's': '....x..o....x..o', 'c': '....x.......x...', 'h': 'x.xox.xox.xox.xo', 'o': '..x...x...x...x.'}],
  parts=[dict(comp=[('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08), ('brass', 58, [(0, 1.5, 'all'), (3, 1.5, 'all')], .07, .2)], lead=[('square', 0, .20, .25, False), ('marimba', 0, .2, .2, False)]), dict(drums=1, comp=[('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08), ('organ', 55, OFF, .07, .15)], lead=[('brass', -12, .25, .25, False), ('square', 0, .11, .25, True)]),
   dict(drums=1, comp=[('strings', 58, HOLD, .07, .35), ('guitar', 52, E8, .08, .15)], lead=[('lead', -12, .22, .3, False), ('bell', 0, .09, .3, False)]), dict(drums=1, comp=[('brass', 58, [(0, 1.5, 'all'), (3, 1.5, 'all'), (11, 2, 'all')], .09, .2), ('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08)], lead=[('square', 0, .18, .25, False), ('brass', -12, .18, .25, False), ('marimba', 0, .16, .2, False)])]),
 # Sunflower Run: bluegrass at full tilt
 'music1': dict(bpm=154, A='G G C G G Em D D', B='C G C G A7 A7 D D7', bins='upright', bg=.27, dr=.46,
  a='D5:2 E5:2 G5:4 B5:2 A5:2 G5:4|E5:2 G5:2 D5:6 -:2 B4:2 D5:2|E5:4 G5:2 E5:2 C5:4 E5:4|D5:8 B4:2 D5:2 G5:4|B5:2 B5:2 A5:2 G5:2 A5:4 G5:2 E5:2|G5:4 E5:2 D5:2 B4:4 D5:4|A4:2 B4:2 D5:4 F#5:2 E5:2 D5:4|A5:6 F#5:2 D5:4 -:4',
  b='G5:4 E5:4 C5:2 E5:2 G5:4|D5:4 B4:4 G4:2 B4:2 D5:4|E5:2 E5:2 G5:2 A5:2 G5:4 E5:4|D5:12 -:4|C#5:4 E5:4 A5:4 G5:4|F#5:2 G5:2 A5:8 -:4|F#5:4 A5:4 D6:4 C6:4|A5:2 C6:2 B5:2 A5:2 F#5:4 D5:4',
  bass=[[(0, 4, '1'), (4, 4, '5_'), (8, 4, '1'), (12, 4, '5_')], [(0, 4, '1'), (4, 4, '3'), (8, 4, '5'), (12, 4, 'n')]], fill=FILL3, drums=[{'k': 'x.......x.......', 'b': '..x-..x-..x-..x-', 'x': 'x-x-x-x-x-x-x-x-'}, {'k': 'x.......x.......', 's': '..o-x.o-..o-x.o-', 'x': 'x-x-x-x-x-x-x-x-', 'h': '..x...x...x...x.'}],
  parts=[dict(comp=[('banjo', 55, [(i, 1, k) for i, k in enumerate((0, 1, 2, 4, 1, 2, 0, 4, 1, 2, 0, 4, 1, 2, 4, 2))], .17, .12)], lead=[('fiddle', 0, .24, .25, False)]), dict(drums=1, bass=1, comp=[('banjo', 55, [(i, 1, k) for i, k in enumerate((0, 1, 2, 4, 1, 2, 0, 4, 1, 2, 0, 4, 1, 2, 4, 2))], .13, .12), ('guitar', 50, OFF, .10, .1)], lead=[('fiddle', 0, .22, .25, False), ('fiddle', 0, .15, .25, True)]),
   dict(drums=1, comp=[('guitar', 50, OFF, .12, .1), ('pad', 55, HOLD, .05, .3)], lead=[('banjo', 0, .34, .15, False), ('whistle', -12, .15, .4, False)]), dict(drums=1, bass=1, comp=[('banjo', 55, [(i, 1, k) for i, k in enumerate((0, 1, 2, 4, 1, 2, 0, 4, 1, 2, 0, 4, 1, 2, 4, 2))], .15, .12), ('guitar', 50, OFF, .11, .1)], lead=[('fiddle', 0, .21, .25, False), ('guitar', 0, .22, .2, False), ('fiddle', 0, .13, .25, True)])]),
 # Coconut Cove: calypso, steel drums and congas
 'music2': dict(bpm=134, A='C C F G C Am F G', B='F G Em Am F G C C7', bins='slap', bg=.28, dr=.44,
  a='E5:3 G5:3 E5:2 C5:3 D5:3 E5:2|G5:6 E5:2 -:2 C5:2 D5:2 E5:2|F5:3 A5:3 F5:2 D5:4 F5:4|E5:3 D5:3 B4:2 D5:8|E5:3 G5:3 C6:2 B5:3 G5:3 E5:2|A5:6 G5:2 E5:4 C5:4|D5:3 F5:3 A5:2 G5:3 F5:3 D5:2|B4:4 D5:4 G5:6 -:2',
  b='A5:4 C6:2 A5:2 F5:4 A5:4|G5:4 B5:2 G5:2 D5:4 G5:4|E5:3 G5:3 B5:2 A5:3 G5:3 E5:2|A5:10 -:2 G5:2 A5:2|C6:3 A5:3 F5:2 A5:4 C6:4|B5:3 G5:3 D5:2 G5:4 B5:4|C6:6 G5:2 E5:4 G5:4|C6:8 -:2 C5:2 D5:2 E5:2',
  bass=[[(0, 3, '1'), (3, 3, '5_'), (6, 2, '1'), (8, 3, '1'), (11, 3, '5'), (14, 2, 'n')]], fill=[(8, 'n'), (9, 'n'), (10, 'm'), (11, 'n'), (12, 'u'), (13, 'U'), (14, 't'), (15, 's')], drums=[{'k': 'x...x...x...x...', 'n': '..x...xx..x...x.', 'm': '......o...o....x', 'x': 'x-xox-xox-xox-xo', 'r': 'x..x..x...x.x...'}, {'k': 'x...x...x...x...', 's': '...x..x....x..x.', 'n': '..x...xx..x...x.', 'x': 'x-xox-xox-xox-xo', 'o': '..x...x...x...x.'}],
  parts=[dict(comp=[('guitar', 55, [(2, 1, 'all'), (3, 1, 'all'), (6, 1, 'all'), (10, 1, 'all'), (11, 1, 'all'), (14, 1, 'all')], .11, .12)], lead=[('steel', 0, .30, .3, False)]), dict(drums=1, comp=[('guitar', 55, OFF, .11, .12), ('marimba', 60, roll(0, 1, 2, 1, 3, 2, 1, 2), .16, .2)], lead=[('steel', 0, .27, .3, False), ('steel', 0, .18, .3, True)]),
   dict(drums=1, comp=[('pad', 55, HOLD, .07, .3), ('marimba', 60, roll(0, 1, 2, 1, 3, 2, 1, 2), .18, .2)], lead=[('brass', -12, .22, .3, False), ('steel', 0, .2, .3, False)]), dict(drums=1, comp=[('guitar', 55, OFF, .11, .12), ('marimba', 60, roll(0, 1, 2, 1, 3, 2, 1, 2), .15, .2), ('brass', 58, [(0, 1.5, 'all'), (3, 1.5, 'all')], .07, .2)], lead=[('steel', 0, .28, .3, False), ('flute', 0, .15, .3, False)])]),
 # Copper Canyon: surf guitar rides into a western
 'music3': dict(bpm=162, A='Em Em G D C C B7 Em', B='Am Em Am Em C D B7 B7', bins='sub', bg=.42, dr=.5, blo=40, hall=True, echo=(3, .25),
  a='E4:2 B4:2 E5:8 D5:2 B4:2|E5:10 -:2 G5:2 F#5:2|G5:4 D5:4 B4:4 D5:4|F#5:6 E5:2 D5:8|E5:4 G5:2 E5:2 C5:4 E5:4|G5:6 F#5:2 E5:4 C5:4|D#5:4 F#5:4 B5:4 A5:4|G5:2 F#5:2 E5:8 -:4',
  b='C6:6 B5:2 A5:4 E5:4|B5:6 A5:2 G5:4 E5:4|A5:2 B5:2 C6:4 B5:4 A5:4|G5:8 E5:4 -:4|E5:2 G5:2 C6:4 B5:4 G5:4|A5:4 F#5:4 D5:4 F#5:4|B5:6 A5:2 F#5:4 D#5:4|B4:4 D#5:4 F#5:4 A5:4',
  bass=[[(0, 2, '1'), (2, 1, '1'), (3, 1, '1'), (4, 2, '1'), (6, 2, '5'), (8, 2, '1'), (10, 1, '1'), (11, 1, '1'), (12, 2, '8'), (14, 2, '5')]], fill=FILL2, drums=[{'k': 'x.......x.......', 't': 'x.oox.oox.oox.oo', 'x': '..x...x...x...x.'}, {'k': 'x..x..x.x..x..x.', 's': '....x.......x..o', 'h': 'x.xxx.xxx.xxx.xx', 'w': 'x.......x.......'}],
  parts=[dict(comp=[('guitar', 52, [(0, 2, 'all'), (2, 1, 'all'), (3, 1, 'all'), (4, 2, 'all'), (8, 2, 'all'), (10, 1, 'all'), (11, 1, 'all'), (12, 2, 'all')], .07, .2)], lead=[('twang', 0, .36, .45, False)]), dict(drums=1, comp=[('guitar', 52, OFF, .11, .2), ('choir', 55, HOLD, .07, .5)], lead=[('twang', 0, .33, .4, False), ('brass', -12, .16, .4, True)]),
   dict(drums=1, comp=[('strings', 55, HOLD, .09, .5), ('guitar', 52, E8, .06, .2)], lead=[('whistle', -12, .30, .6, False), ('twang', -12, .22, .4, False)]), dict(drums=1, comp=[('choir', 55, HOLD, .09, .5), ('guitar', 52, OFF, .11, .2)], lead=[('twang', 0, .32, .4, False), ('brass', 0, .15, .4, False), ('brass', -12, .13, .4, True)])]),
 # Neon Nights: bright city pop at full speed
 'music4': dict(bpm=156, A='D E C#m F#m D E A A', B='F#m D A E F#m D E E7', bins='slap', bg=.31, dr=.52, pump=.35, echo=(3, .2),
  a='F#5:3 F#5:1 A5:2 D6:4 C#6:2 A5:4|B5:3 B5:1 G#5:2 E5:4 G#5:2 B5:4|C#6:3 B5:3 G#5:4 E5:2 G#5:4|A5:6 F#5:2 C#5:2 F#5:2 G#5:2 A5:2|F#5:3 F#5:1 A5:2 D6:4 E6:2 F#6:4|E6:3 D6:3 B5:4 G#5:2 B5:4|C#6:6 A5:2 E5:4 A5:4|A5:8 -:2 C#5:2 D5:2 E5:2',
  b='C#6:4 A5:4 C#6:2 D6:2 C#6:4|D6:6 A5:2 F#5:4 A5:4|E6:4 C#6:4 A5:4 C#6:4|B5:10 -:2 G#5:2 A5:2|C#6:2 C#6:2 F#6:4 E6:2 C#6:2 A5:4|D6:4 F#6:4 E6:4 D6:4|E6:3 B5:3 G#5:2 B5:3 E6:3 G#6:2|E6:8 D6:4 B5:4',
  bass=[[(0, 2, '1'), (2, 1, '8'), (3, 1, '1'), (6, 1, '8'), (8, 2, '1'), (10, 1, '8'), (11, 1, '5'), (13, 1, '8'), (14, 2, 'n')]], blo=38, fill=[(8, 'S'), (11, 'S'), (12, 'U'), (13, 'U'), (14, 't'), (15, 'T')], drums=[{'K': 'x...x...x...x...', 'S': '....x.......x...', 'h': 'x-oxx-oxx-oxx-ox'}, {'K': 'x...x...x...x.x.', 'S': '....x.......x...', 'c': '....x.......x..o', 'h': 'x-oxx-oxx-oxx-ox', 'o': '..x...x...x...x.'}],
  parts=[dict(comp=[('super', 57, [(0, 1.5, 'all'), (3, 1.5, 'all'), (6, 1.5, 'all'), (10, 1.5, 'all')], .07, .2), ('arp', 64, [(i, 1, k) for i, k in enumerate((0, 2, 1, 3, 4, 3, 1, 2)*2)], .09, .2)], lead=[('square', 0, .20, .25, False), ('bell', 0, .07, .3, False)]), dict(drums=1, comp=[('super', 57, [(0, 1.5, 'all'), (3, 1.5, 'all'), (6, 1.5, 'all'), (10, 1.5, 'all')], .07, .2), ('clav', 57, [(2, 1, 'all'), (5, 1, 'all'), (13, 1, 'all')], .1, .1)], lead=[('brass', -12, .23, .25, False), ('square', 0, .13, .25, True)]),
   dict(drums=1, comp=[('pad', 57, HOLD, .09, .3), ('arp', 64, [(i, 1, k) for i, k in enumerate((0, 2, 1, 3, 4, 3, 1, 2)*2)], .12, .2)], lead=[('super', 0, .2, .3, False), ('bell', 0, .07, .3, False)]), dict(drums=1, comp=[('super', 57, OFF, .08, .2), ('arp', 64, [(i, 1, k) for i, k in enumerate((0, 1, 2, 3, 2, 1, 2, 3)*2)], .1, .2)], lead=[('square', 0, .18, .25, False), ('brass', -12, .17, .25, False), ('bell', 0, .08, .3, False)])]),
 # Frostbite Pass: bells, pizzicato and sleigh bells
 'music5': dict(bpm=146, A='F Bb C F Dm Gm C C', B='Bb C Am Dm Bb C F F', bins='upright', bg=.28, dr=.44, hall=True,
  a='C5:2 F5:2 A5:2 C6:2 A5:4 F5:4|D5:2 F5:2 Bb5:4 A5:2 G5:2 F5:4|E5:2 G5:2 C6:4 Bb5:4 G5:4|A5:8 F5:4 -:4|D5:2 F5:2 A5:2 D6:2 C6:4 A5:4|Bb5:4 D6:2 Bb5:2 G5:4 Bb5:4|C6:4 Bb5:2 A5:2 G5:4 E5:4|G5:8 C5:2 D5:2 E5:4',
  b='D6:6 C6:2 Bb5:4 F5:4|E5:4 G5:4 C6:8|C6:6 Bb5:2 A5:4 E5:4|F5:4 A5:4 D6:8|F6:4 D6:4 Bb5:4 D6:4|E6:4 C6:4 G5:4 C6:4|A5:4 C6:4 F6:8|F6:4 -:4 C5:2 D5:2 E5:4',
  bass=[[(0, 4, '1'), (4, 4, '5_'), (8, 4, '1'), (12, 2, '5_'), (14, 2, 'n')], [(0, 2, '1'), (2, 2, '8'), (4, 2, '5'), (6, 2, '8'), (8, 2, '1'), (10, 2, '8'), (12, 2, '5'), (14, 2, 'n')]], fill=FILL3, drums=[{'k': 'x.......x.......', 'j': 'x.o.x.o.x.o.x.o.', 'r': '....x.......x...'}, {'k': 'x.....x.x.......', 's': '....x..o....x.oo', 'j': 'x.o.x.o.x.o.x.o.', 'h': '..x...x...x...x.'}],
  parts=[dict(comp=[('pizz', 57, OFF, .22, .25)], lead=[('bell', 0, .24, .4, False), ('pizz', 0, .2, .3, False)]), dict(drums=1, bass=1, comp=[('pizz', 57, OFF, .2, .25), ('strings', 55, HOLD, .07, .4)], lead=[('bell', 0, .18, .4, False), ('flute', 0, .22, .4, False), ('flute', 0, .14, .4, True)]),
   dict(drums=1, bass=1, comp=[('harp', 60, [(i, 2, k) for i, k in zip(range(0, 16, 2), (0, 1, 2, 3, 4, 3, 2, 1))], .16, .3), ('choir', 57, HOLD, .07, .5)], lead=[('strings', 0, .22, .45, False), ('brass', -12, .18, .4, False)]), dict(drums=1, bass=1, comp=[('pizz', 57, OFF, .2, .25), ('brass', 53, [(0, 2, 'all'), (6, 1, 'all'), (8, 2, 'all')], .07, .3)], lead=[('bell', 0, .2, .4, False), ('strings', 0, .18, .4, False), ('flute', 0, .14, .4, True)])]),
 # Mossy Ruins: pan flute over log drums
 'music6': dict(bpm=140, A='Dm Dm C Dm F G Dm Dm', B='Bb C Dm Dm Bb C A A', bins='sub', bg=.42, dr=.48, hall=True, blo=38, echo=(3, .22),
  a='D5:4 F5:2 G5:2 A5:6 G5:2|F5:2 G5:2 D5:8 -:4|C5:2 E5:2 G5:6 E5:2 C5:4|D5:12 -:4|F5:2 G5:2 A5:4 C6:4 A5:4|B5:4 A5:2 G5:2 D5:4 G5:4|A5:6 G5:2 F5:2 E5:2 D5:4|D5:10 -:6',
  b='D6:6 C6:2 Bb5:4 F5:4|G5:4 C6:4 E6:4 C6:4|D6:4 A5:4 F5:4 A5:4|D6:12 -:4|Bb5:4 A5:2 Bb5:2 D6:4 Bb5:4|C6:4 Bb5:2 C6:2 E6:4 G5:4|A5:4 C#6:4 E6:8|A5:2 G5:2 E5:2 C#5:2 A4:8',
  bass=[[(0, 3, '1'), (3, 3, '1'), (6, 2, '5'), (8, 3, '1'), (11, 1, '7_'), (12, 2, '8'), (14, 2, '5')]], fill=FILL2, drums=[{'T': 'x.....x...x.....', 'n': '..x..x..x..x..x.', 'm': '....x..x....x..x', 'x': 'x-x-x-x-x-x-x-x-'}, {'k': 'x.....x.x.x.....', 's': '....x.......x...', 'n': '..x..x..x..x..x.', 'm': '....x..x....x..x', 'x': 'xoxoxoxoxoxoxoxo', 'U': '......x.......xo'}],
  parts=[dict(comp=[('marimba', 50, [(i, 1, k) for i, k in zip((0, 2, 3, 5, 6, 8, 10, 11, 13, 14), (0, 2, 1, 2, 3, 0, 2, 1, 2, 3))], .26, .2)], lead=[('flute', 0, .32, .5, False)]), dict(drums=1, comp=[('marimba', 50, [(i, 1, k) for i, k in zip((0, 2, 3, 5, 6, 8, 10, 11, 13, 14), (0, 2, 1, 2, 3, 0, 2, 1, 2, 3))], .24, .2), ('choir', 50, HOLD, .07, .5)], lead=[('flute', 0, .28, .5, False), ('flute', 0, .18, .4, True), ('marimba', 0, .14, .2, False)]),
   dict(drums=1, comp=[('choir', 53, HOLD, .11, .5), ('harp', 62, [(i, 1, k) for i, k in enumerate((0, 1, 2, 3, 4, 3, 2, 1)*2)], .10, .3)], lead=[('brass', -12, .24, .4, False), ('flute', 0, .2, .4, False)]), dict(drums=1, comp=[('marimba', 50, [(i, 1, k) for i, k in zip((0, 2, 3, 5, 6, 8, 10, 11, 13, 14), (0, 2, 1, 2, 3, 0, 2, 1, 2, 3))], .24, .2), ('strings', 50, HOLD, .08, .4)], lead=[('strings', 0, .2, .4, False), ('flute', 0, .22, .5, False), ('brass', -12, .12, .4, True)])]),
 # Magma Works: metal
 'music7': dict(bpm=168, A='Em F Em F Em G F B7', B='C D Em Em Am Bb B7 B7', bins='acid', bg=.26, dr=.56, blo=40,
  a='E5:2 E5:2 B5:4 Bb5:2 A5:2 G5:4|F5:4 A5:4 C6:6 A5:2|B5:4 G5:4 E5:4 G5:4|F5:2 G5:2 A5:4 F5:8|E5:2 E5:2 B5:4 D6:4 B5:4|D6:4 B5:2 G5:2 D5:8|C6:4 A5:4 F5:4 A5:4|B5:4 F#5:4 D#5:8',
  b='E6:6 D6:2 C6:4 G5:4|F#5:4 A5:4 D6:8|B5:4 E6:4 G6:4 E6:4|B5:12 -:4|C6:6 B5:2 A5:4 E5:4|D6:4 Bb5:4 F5:4 Bb5:4|B5:4 D#6:4 F#6:4 D#6:4|B5:8 A5:4 F#5:4',
  bass=[[(i, 1 if i % 4 else 2, '1') for i in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15)], [(i, 2, '1') for i in range(0, 16, 2)]], fill=[(8, 's'), (9, 's'), (10, 'u'), (11, 'u'), (12, 'U'), (13, 'U'), (14, 'T'), (15, 'T')], drums=[{'K': 'x.xxx.xxx.xxx.xx', 's': '....x.......x...', 'h': 'x...x...x...x...'}, {'K': 'x.x...x.x.x...x.', 's': '....x.......x..o', 'o': 'x...x...x...x...', 'h': '..x...x...x...x.'}],
  parts=[dict(comp=[('mute', 40, [(i, 1, 0) for i in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15)], .34, .06)], lead=[('solo', -12, .22, .25, False)]), dict(comp=[('mute', 40, [(i, 1, 0) for i in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15)], .33, .06), ('organ', 52, HOLD, .07, .3)], lead=[('solo', -12, .22, .25, False), ('organ', 0, .16, .3, False)]),
   dict(drums=1, bass=1, comp=[('dist', 40, [(0, 7.5, 0), (8, 7.5, 0)], .22, .12), ('choir', 55, HOLD, .09, .4)], lead=[('solo', -12, .23, .3, False), ('brass', -12, .14, .3, True)]), dict(drums=1, bass=1, comp=[('dist', 40, [(0, 3, 0), (3, 3, 0), (6, 2, 0), (8, 3, 0), (11, 3, 0), (14, 2, 0)], .20, .1), ('organ', 52, HOLD, .06, .3)], lead=[('solo', 0, .18, .3, False), ('solo', -12, .13, .25, True), ('organ', 0, .12, .3, False)])]),
 # Cloudtop Circuit: trance in the sky
 'music8': dict(bpm=150, A='G A F#m Bm G A D D', B='Bm G D A G A Bb C', bins='sub', bg=.26, dr=.5, pump=.6, hall=True, blo=38, echo=(3, .28),
  a='D5:4 G5:4 B5:6 A5:2|A5:4 E5:4 C#5:4 E5:4|F#5:4 A5:4 C#6:6 B5:2|B5:8 F#5:4 D5:4|G5:4 B5:4 D6:6 C#6:2|C#6:4 A5:4 E5:4 A5:4|F#5:4 A5:4 D6:8|D6:6 -:2 A5:4 B5:4',
  b='D6:6 C#6:2 B5:4 F#5:4|B5:6 A5:2 G5:4 D5:4|A5:4 F#5:4 A5:4 D6:4|E6:8 C#6:4 A5:4|B5:4 D6:4 G6:6 F#6:2|E6:4 C#6:4 A5:8|F6:6 D6:2 Bb5:4 D6:4|E6:6 G6:2 E6:4 C6:4',
  bass=[[(i, 1.8, '1') for i in (2, 6, 10, 14)], [(i, 1, '1') for i in (1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15)]], fill=FILL3, drums=[{'K': 'x...x...x...x...', 'o': '..x...x...x...x.', 'x': 'x-x-x-x-x-x-x-x-'}, {'K': 'x...x...x...x...', 'c': '....x.......x...', 's': '....o.......o..-', 'o': '..x...x...x...x.', 'h': 'x-xxx-xxx-xxx-xx'}],
  parts=[dict(comp=[('strings', 55, HOLD, .10, .5), ('arp', 62, [(i, 1, k) for i, k in enumerate((0, 1, 2, 3, 4, 3, 2, 1)*2)], .13, .3)], lead=[('bell', 0, .13, .5, False), ('lead', 0, .15, .4, False)]), dict(drums=1, bass=1, comp=[('pad', 55, HOLD, .11, .5), ('arp', 62, [(i, 1, k) for i, k in enumerate((0, 1, 2, 3, 4, 3, 2, 1)*2)], .13, .3)], lead=[('super', 0, .22, .4, False), ('strings', 0, .12, .4, True)]),
   dict(drums=1, bass=1, comp=[('choir', 57, HOLD, .09, .5), ('super', 57, [(0, 3, 'all'), (3, 3, 'all'), (6, 4, 'all'), (10, 3, 'all'), (13, 3, 'all')], .055, .3)], lead=[('super', 0, .23, .45, False), ('bell', 0, .08, .5, False)]), dict(drums=1, bass=1, comp=[('super', 57, OFF, .06, .3), ('arp', 62, [(i, 1, k) for i, k in enumerate((0, 1, 2, 3, 4, 3, 2, 1)*2)], .12, .3), ('strings', 55, HOLD, .07, .4)], lead=[('super', 0, .21, .4, False), ('super', 0, .11, .4, True), ('bell', 12, .05, .5, False)])]),
 # Battle: breakbeat funk
 'music9': dict(bpm=138, swing=.12, A='Cm Cm Ab Bb Cm Cm Ab G', B='Fm Cm Fm G Ab Bb G G', bins='slap', bg=.31, dr=.52, blo=36,
  a='C5:2 Eb5:2 F5:2 F#5:2 G5:4 -:2 C5:2|Bb5:2 G5:2 F5:2 Eb5:2 C5:6 -:2|C5:2 Eb5:2 Ab5:4 G5:2 Eb5:2 C5:4|D5:4 F5:4 Bb5:6 -:2|C6:2 C6:2 Bb5:2 G5:2 F5:4 Eb5:2 F5:2|G5:2 F5:2 Eb5:2 C5:2 Bb4:4 C5:4|Ab5:6 G5:2 Eb5:4 C5:4|D5:4 G5:4 B5:4 -:4',
  b='C6:6 Ab5:2 F5:4 Ab5:4|G5:6 Eb5:2 C5:8|F5:2 G5:2 Ab5:4 C6:4 Ab5:4|B5:4 G5:4 D5:4 G5:4|C6:4 Eb6:4 C6:4 Ab5:4|D6:4 F6:4 D6:4 Bb5:4|G5:2 B5:2 D6:4 F6:4 D6:4|G5:8 -:8',
  bass=[[(0, 2, '1'), (3, 1, '1'), (5, 1, '8'), (6, 1, '7'), (7, 1, '5'), (10, 2, '1'), (12, 1, '3'), (13, 1, '4'), (14, 2, '5')], [(0, 1, '1'), (2, 1, '8'), (3, 1, '1'), (6, 2, '5'), (8, 1, '1'), (10, 1, '8'), (11, 1, '7'), (13, 1, '5'), (14, 2, 'n')]], fill=FILL1, drums=[{'k': 'x.x.......xx....', 's': '....x..o.o..x..o', 'h': 'x.x.x.x.x.x.x.x.'}, {'k': 'x.x.......xx..x.', 's': '....x..o.o..x..o', 'h': 'xoxoxoxoxox.xoxo', 'o': '...........x....', 'w': '..x..x..x..x..x.'}],
  parts=[dict(comp=[('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .12, .08)], lead=[('square', 0, .22, .2, False)]), dict(drums=1, bass=1, comp=[('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08), ('brass', 58, [(0, 1.3, 'all'), (3, 1.3, 'all'), (11, 2.5, 'all')], .09, .25)], lead=[('solo', -12, .19, .2, False), ('square', 0, .1, .2, True)]),
   dict(drums=1, comp=[('organ', 55, HOLD, .07, .25), ('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08)], lead=[('brass', -12, .25, .3, False), ('brass', -12, .15, .3, True)]), dict(drums=1, bass=1, comp=[('brass', 58, [(0, 1.3, 'all'), (3, 1.3, 'all'), (11, 2.5, 'all')], .10, .25), ('clav', 55, [(i, 1, 'all') for i in (2, 5, 7, 10, 13)], .11, .08)], lead=[('square', 0, .18, .2, False), ('brass', -12, .16, .2, False)])]),
}


# ---- effects
def seqn(ins, ns, gap, d, g=1.): x = np.zeros(int(SR*(gap*len(ns)+1.4))); [x.__setitem__(slice(int(SR*gap*i), int(SR*gap*i)+len(q)), x[int(SR*gap*i):int(SR*gap*i)+len(q)]+q*g) for i, q in enumerate(globals()['i_'+ins](hz(midi(n)), d) for n in ns)]; e = np.flatnonzero(np.abs(x) > .004*np.abs(x).max()); return x[:e[-1]+1]
def lay(*xs): n = max(len(x)+int(SR*o) for x, o in xs); y = np.zeros(n); [y.__setitem__(slice(int(SR*o), int(SR*o)+len(x)), y[int(SR*o):int(SR*o)+len(x)]+x) for x, o in xs]; return y
def sweep(a, b, d, c=3., sh=0): t = T(d); f = b+(a-b)*np.exp(-t*c/d); p = np.cumsum(f)/SR; return np.sin(pi2*p)+sh*np.sin(pi2*2*p)+sh*.5*np.sin(pi2*3*p)
def whoosh(d, f0, f1, q=.5, seed=3):        # noise through a band that moves
    t = T(d); x = noise(t, seed); y = np.zeros_like(t); K = 14
    for k in range(K): c = f0*(f1/f0)**(k/(K-1)); w = np.exp(-((t/d-k/(K-1))*K*.6)**2); y += filt(x, c*(1-q*.5), c*(1+q*.5))*w
    return y


def effects():
    t = T(1); e = np.zeros_like(t)          # engine: one second of whole cycles at 60 Hz firing, uneven like a small motor, so it loops
    for k, a in ((1, .7), (2, 1), (3, .65), (4, .75), (5, .35), (6, .5), (7, .2), (8, .32), (10, .22), (12, .18), (14, .1), (16, .12), (20, .07), (24, .05)): e += a*np.sin(pi2*60*k*t+k*k*.7)
    pop = sum(np.exp(-(((t-i/30) % (1/30))*30*6))*np.sin(pi2*480*((t-i/30) % (1/30))) for i in (0,)); save('engine', filt(np.tanh(e*.85+.5*pop)*(1+.16*np.sin(pi2*15*t)+.1*np.sin(pi2*30*t))+.05*filt(noise(t, 2), 300, 3000), 40, 4600), .8)
    w = T(3); save('wind', filt(noise(w, 9), 260, 1500)*(1+.22*np.sin(pi2*w/3*2)+.14*np.sin(pi2*w/3*5+1))+.3*filt(noise(w, 10), 1800, 4200)*(1+.4*np.sin(pi2*w/3*3)), .7)
    save('skid', filt(noise(t, 3), 900, 2600)*(1+.3*np.sin(pi2*7*t))+.30*np.sin(pi2*880*t+3*np.sin(pi2*11*t))+.18*np.sin(pi2*1320*t+2*np.sin(pi2*13*t)), .6)
    save('move', i_marimba(hz(84), .1)[:int(SR*.12)]*ends(T(.12)), .5); save('ok', seqn('bell', ['E5', 'A5', 'C#6'], .045, .2)[:int(SR*.5)]*np.exp(-T(.5)[:int(SR*.5)]/.2), .6); save('back', seqn('marimba', ['A5', 'E5'], .06, .15), .55)
    save('beep', i_square(hz(69), .28)+.6*i_bell(hz(81), .3)[:int(SR*.28)], .7); save('go', lay((i_super(hz(81), .6), 0), (i_super(hz(85), .6)*.7, 0), (i_bell(hz(93), .5)*.5, 0)), .8)
    save('nut', lay((i_bell(hz(midi('B6')), .2)[:int(SR*.07)], 0), (i_bell(hz(midi('E7')), .3)[:int(SR*.4)]*np.exp(-T(.4)/.12), .06)), .6)
    ta = T(.35); glass = filt(noise(ta, 4), 3000)*np.exp(-ta/.05)+sum(np.sin(pi2*f*ta+f)*np.exp(-ta/(.04+.02*(f % 5))) for f in (2210, 2960, 3730, 4410, 5620))*.3; tick = [(i_marimba(hz(m), .1)[:int(SR*.09)]*np.exp(-T(.09)/.03)*.8, .12+i*.066) for i, m in enumerate([72, 76, 79, 84]*4)][:14]      # the box breaks, then the slot spins for as long as the game's does
    save('box', lay((glass*1.1, 0), *tick), .75); save('got', lay((seqn('bell', ['C6', 'E6', 'G6', 'C7'], .05, .3), 0), (i_brass(hz(72), .18)*.4, .0))[:int(SR*.8)]*np.exp(-T(.8)/.3), .65)
    tb = T(.75); save('boost', lay((whoosh(.75, 400, 3800)*1.4*np.exp(-tb/.35), 0), (sweep(140, 520, .6, 2, .4)*np.exp(-T(.6)/.2)*.4, 0), (drum('K')*.5, 0)), .85)
    save('turbo', lay((whoosh(.6, 900, 5200, .7, 5)*1.5*np.exp(-T(.6)/.25), 0), (sweep(300, 1500, .35, 2.5, .5)*np.exp(-T(.35)/.12)*.5, 0), (i_bell(hz(88), .3)[:int(SR*.3)]*.25, .03)), .8)
    save('jump', sweep(330, 990, .2, -1.6, .25)*np.exp(-T(.2)/.09)*ends(T(.2)), .6); tl = T(.3); save('land', np.sin(pi2*(62*tl+5*(1-np.exp(-tl*26))))*np.exp(-tl/.08)+filt(noise(tl, 6), 150, 1200)*np.exp(-tl/.05)*.8+np.sin(pi2*(240*tl+6*np.sin(pi2*18*tl)))*np.exp(-tl/.06)*.25, .85)
    tu = T(.22); save('bump', np.sin(pi2*(130*tu+4*(1-np.exp(-tu*40))))*np.exp(-tu/.05)+filt(noise(tu, 7), 700, 3500)*np.exp(-tu/.018)*.8+.3*np.sin(pi2*610*tu)*np.exp(-tu/.03), .8)
    th = T(.95); sp = sweep(1150, 260, .95, 2.2, .35)*(.6+.4*np.sin(pi2*13*th))*np.exp(-th/.4)*.6; save('hit', lay((sp, .03), (filt(noise(T(.25), 8), 400, 4000)*np.exp(-T(.25)/.04), 0), (drum('t')*1.2, 0)), .85)
    tx = T(1.3); save('boom', np.tanh((filt(noise(tx, 9), 30, 700)*np.exp(-tx/.35)*1.8+np.sin(pi2*(38*tx+14*(1-np.exp(-tx*9))))*np.exp(-tx/.3)*1.6+filt(noise(tx, 10), 900, 5000)*np.exp(-tx/.09))*1.6), .95)
    save('throw', lay((whoosh(.3, 2600, 700, .6, 11)*1.3*np.exp(-T(.3)/.14), 0), (sweep(900, 340, .2, 2, .2)*np.exp(-T(.2)/.08)*.45, 0)), .7)
    save('lap', seqn('brass', ['G5', 'C6', 'E6'], .09, .22)+0, .7); save('win', lay((seqn('brass', ['G4', 'C5', 'E5', 'G5', 'E5', 'G5'], .11, .16), 0), (i_brass(hz(72), 1)*.9, .68), (i_brass(hz(76), 1)*.8, .68), (i_brass(hz(79), 1)*.8, .68), (i_brass(hz(84), 1)*.7, .68), (drum('C'), .68), (drum('T'), .68), (i_bell(hz(96), 1)*.3, .68)), .85)
    save('lose', lay(*[(i_brass(hz(midi(n)), d)*(1), o) for n, d, o in (('E4', .25, 0), ('Eb4', .25, .28), ('D4', .25, .56), ('C#4', .9, .84))]), .7)
    ts = T(1.6); zap = filt(np.sign(np.sin(pi2*90*ts+9*np.sin(pi2*37*ts)))*noise(ts, 12), 700, 6000)*np.exp(-ts/.07); save('storm', np.tanh(lay((zap*1.4, 0), (filt(noise(ts, 13), 30, 420)*(np.exp(-ts/.5)*(1+.6*np.sin(pi2*9*ts+2*np.sin(pi2*3*ts))))*2.4, .05))*1.3), .95)
    tq = T(.85); save('horn', np.tanh(sum(harm(f, tq, saw, 3200, .3) for f in (311, 392, 466, 622))*1.1)*ends(tq, .012, .12)*(1-.3*((tq > .18) & (tq < .22))), .85)
    save('pop', lay((sweep(1500, 300, .09, 3)*np.exp(-T(.09)/.03), 0), (filt(noise(T(.14), 14), 1500)*np.exp(-T(.14)/.02), 0), (sweep(700, 1600, .12, -1.2)*np.exp(-T(.12)/.05)*.5, .05)), .75)
    save('glide', lay((whoosh(.9, 500, 2400, .5, 15)*1.2*np.sin(np.pi*T(.9)/.9), 0), (seqn('harp', ['D5', 'F#5', 'A5', 'D6', 'F#6'], .05, .4)*.5, .04)), .75); save('fall', sweep(1300, 170, 1.05, 1.6, .2)*(1+.25*np.sin(pi2*9*T(1.05)))*ends(T(1.05), .02, .2), .6)
    save('warn', lay(*[(i_square(hz(m), .1), i*.12) for i, m in enumerate((81, 75)*4)]), .6); save('star', lay((seqn('super', ['C5', 'E5', 'G5', 'C6', 'D6', 'F6', 'A6', 'C7'], .055, .12), 0), (i_bell(hz(96), .8)*.5, .42)), .75)


def job(n): return effects() or ('effects', 0) if n == 'effects' else tune(n, SONGS[n])
if __name__ == '__main__':
    with Pool() as p:
        for r in p.imap_unordered(job, only or [*SONGS, 'effects']): print(*r)
