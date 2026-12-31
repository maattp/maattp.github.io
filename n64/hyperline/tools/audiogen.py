#!/usr/bin/env python3
"""Engine, effects and music, all synthesised: tools/audiogen.py OUTDIR"""
import sys, wave
import numpy as np
SR = 22050; O = sys.argv[1]; rng = np.random.default_rng(7)


def save(n, x, peak=.9):
    x = np.asarray(x, float); x = x/(np.abs(x).max()+1e-9)*peak
    w = wave.open(f'{O}/{n}.wav', 'wb'); w.setparams((1, 2, SR, 0, 'NONE', '')); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()


def lp(x, fc):                                      # gentle low pass, circular so that loops stay seamless
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); return np.fft.irfft(F/(1+(f/fc)**4), len(x))


def hp(x, fc): return x-lp(x, fc)
def t_(s): return np.arange(int(SR*s))/SR
def env(t, a, d): return np.minimum(t/a, 1)*np.exp(-t/d)


# engine: one second with whole cycles of a 60 Hz firing order, buzzy and a little uneven, so it loops
t = t_(1); e = np.zeros_like(t)
for k, a in ((1, .8), (2, 1), (3, .55), (4, .7), (5, .3), (6, .45), (8, .3), (10, .2), (12, .16), (16, .1), (20, .06)): e += a*np.sin(2*np.pi*60*k*t+k*k*.7)
e = np.tanh(e*.9)*(1+.12*np.sin(2*np.pi*15*t)+.08*np.sin(2*np.pi*30*t)); save('engine', lp(e, 4200), .8)
n = rng.standard_normal(SR); save('wind', hp(lp(n, 1500), 300), .7)
n = rng.standard_normal(SR); s = hp(lp(n, 2600), 900)*(1+.3*np.sin(2*np.pi*7*t))+.35*np.sin(2*np.pi*(980*t)+3*np.sin(2*np.pi*11*t)); save('skid', s, .6)


def tone(f, d, k=3, a=.004): t = t_(d); return sum(np.sin(2*np.pi*f*i*t)/i for i in range(1, k+1))*env(t, a, d/4)
def seq(ns, gap, d): x = np.zeros(int(SR*(gap*len(ns)+d))); [np.add.at(x, np.arange(len(q))+int(SR*gap*i), q) for i, q in enumerate(tone(f, d) for f in ns)]; return x


save('move', tone(880, .09), .5); save('ok', seq([660, 990], .05, .2), .6); save('back', seq([660, 440], .05, .15), .5)
save('beep', tone(523, .3, 5), .7); save('go', tone(1046, .7, 5), .8)
save('gate', seq([1318, 1760], .07, .35), .7); save('finish', seq([784, 988, 1175, 1568], .1, .7), .8); save('medal', seq([1047, 1319, 1568, 2093, 2637], .08, .8), .7)
t = t_(.8); n = rng.standard_normal(len(t)); f = 200+1800*np.minimum(t/.35, 1); w = np.sin(2*np.pi*np.cumsum(f)/SR)
save('boost', (lp(hp(n, 500), 3500)*.8+w*.5)*np.minimum(t/.03, 1)*np.exp(-t/.3), .8)
t = t_(.35); save('land', np.sin(2*np.pi*(70*t+30*(1-np.exp(-t*18))/18*4))*np.exp(-t/.09)+lp(rng.standard_normal(len(t)), 900)*np.exp(-t/.05), .9)
t = t_(.3); save('hit', lp(rng.standard_normal(len(t)), 2500)*np.exp(-t/.06)+np.sin(2*np.pi*190*t)*np.exp(-t/.08)*.7, .9)


# ---- music
def note(m): return 440*2**((m-69)/12)


def song(name, bpm, bars, prog, style):
    st = 60/bpm/4; N = int(round(SR*st*16*bars)); mix = np.zeros(N)
    def add(x, at, g=1.):
        i = int(at*SR) % N; idx = (np.arange(len(x))+i) % N; np.add.at(mix, idx, x*g)     # tails wrap round, so the loop has no seam
    tk = t_(.25); kick = np.sin(2*np.pi*(48*tk+9*(1-np.exp(-tk*30))))*np.exp(-tk/.11)
    th = t_(.06); hat = hp(rng.standard_normal(len(th)), 5500)*np.exp(-th/.016); to = t_(.16); ohat = hp(rng.standard_normal(len(to)), 5000)*np.exp(-to/.05)
    tc = t_(.22); clap = hp(lp(rng.standard_normal(len(tc)), 5000), 900)*(np.exp(-tc/.06)+.6*(tc % .011 < .004)*(tc < .035))
    def saw(f, d, cut, dec, det=.004):
        t = t_(d); x = sum(2*((f*(1+q)*t+q*77) % 1)-1 for q in (-det, 0, det)); L = 2048*4; y = np.zeros(max(L, len(x))); y[:len(x)] = x*np.minimum(t/.004, 1)*np.minimum((d-t)/.01, 1)*np.exp(-t/dec); return lp(y, cut)[:len(x)]
    cache = {}
    def c(k, fn):
        if k not in cache: cache[k] = fn()
        return cache[k]
    lead = style['lead']
    for b in range(bars):
        root, chord = prog[b//2 % len(prog)] if style.get('half') else prog[b % len(prog)]; T0 = b*16*st; sec = b*8//bars
        full = sec not in (0, 4) or style.get('flat'); drums = not (sec == 4 and b % (bars//8) < bars//16)
        for s in range(16):
            at = T0+s*st
            if drums and s % 4 == 0: add(kick, at, 1.0)
            if drums and s % 8 == 4: add(clap, at, .42)
            if drums and s % 4 == 2: add(ohat, at, .20)
            if full and s % 2: add(hat, at, .13)
            if style['bass'][s]: m = root+style['bass'][s]-1; add(c(('b', m), lambda: saw(note(m), st*.95, 900 if style.get('soft') else 1500, .16)), at, .34 if s % 4 else .22)
            if sec != 0 or style.get('flat'):
                m = chord[style['arp'][s] % len(chord)]+12*(style['arp'][s]//len(chord)); x = c(('a', m), lambda: saw(note(m), st*1.4, 3200, .09, .003))
                add(x, at, .11); add(x, at+3*st, .05); add(x, at+6*st, .025)
        for m in chord: add(c(('p', m), lambda: saw(note(m), st*15.6, 1100, 9, .007)), T0, .055)
        if sec in (2, 3, 5, 6, 7):
            for s, d, k in lead[b % len(lead)]:
                m = chord[k % len(chord)]+12*(1+k//len(chord)); x = c(('l', m, d), lambda: saw(note(m), st*d, 2800, .5, .006)); add(x, T0+s*st, .13); add(x, T0+(s+3)*st, .05)
    save(name, np.tanh(mix*1.05), .85)


Am, F, Cc, Gg, Dm, Em = (33, (57, 60, 64)), (29, (57, 60, 65)), (36, (55, 60, 64)), (31, (55, 59, 62)), (38, (57, 62, 65)), (40, (55, 59, 64))
L1 = [[(0, 3, 2), (3, 3, 1), (6, 4, 2), (12, 4, 3)], [(0, 6, 2), (8, 2, 1), (10, 6, 0)], [(0, 3, 2), (3, 3, 3), (6, 4, 4), (12, 4, 3)], [(0, 8, 2), (8, 8, 1)]]
L2 = [[(0, 2, 0), (2, 2, 1), (4, 4, 2), (10, 6, 1)], [(0, 2, 2), (2, 2, 3), (4, 8, 2)], [(0, 2, 0), (2, 2, 1), (4, 4, 2), (10, 6, 4)], [(0, 12, 3)]]
B1 = [0, 0, 1, 1, 0, 1, 1, 13, 0, 1, 1, 1, 0, 1, 13, 1]; B2 = [1, 0, 1, 0, 1, 0, 1, 13]*2; B3 = [0, 1, 1, 1]*4
song('music0', 112, 16, [F, Gg, Am, Am, F, Gg, Cc, Em], dict(bass=B2, arp=[0, 1, 2, 3, 2, 1]*2+[0, 1, 2, 3], lead=L2, soft=True))
song('music1', 156, 32, [Am, F, Cc, Gg], dict(bass=B3, arp=[0, 2, 1, 3, 2, 4, 1, 3]*2, lead=L1, half=True))
song('music2', 164, 32, [Dm, Am, F, Gg, Dm, Am, Em, Em], dict(bass=B1, arp=[0, 1, 2, 4, 3, 2, 1, 2]*2, lead=L2, half=True))
