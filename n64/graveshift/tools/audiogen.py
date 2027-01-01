#!/usr/bin/env python3
"""Every sound, synthesised: guns, voices, machines, stingers and music. The announcer is espeak-ng, processed.   audiogen.py OUTDIR"""
import os, subprocess, sys, tempfile
import numpy as np
from scipy import signal
from scipy.io import wavfile
SR = 22050; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(64)
T = lambda d: np.arange(int(d*SR))/SR
env = lambda t, tau, a=.001: np.exp(-t/tau)*np.clip(t/a, 0, 1)
nz = lambda n: rng.normal(0, 1, n)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, min(hi, SR*.49)], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, min(f, SR*.49), 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'highpass', fs=SR, output='sos'), x)
def res(x, f, q): b, a = signal.iirpeak(f, q, fs=SR); return signal.lfilter(b, a, x)
def sat(x, g): return np.tanh(x*g)/np.tanh(g)
def norm(x, p=.92): return x/max(1e-9, np.abs(x).max())*p
def mixat(*parts):
    n = max(int(o*SR)+len(x) for o, x in parts); y = np.zeros(n)
    for o, x in parts: i = int(o*SR); y[i:i+len(x)] += x
    return y
def reverb(x, tau=.5, wet=.3, bright=4000, pre=.012, tail=None):
    t = T(tail or tau*3); ir = lp(nz(len(t)), bright)*np.exp(-t/tau); ir[:int(pre*SR)] = 0; w = signal.fftconvolve(x, ir/np.sqrt((ir**2).sum())); y = np.zeros(len(w)); y[:len(x)] += x; return y+w*wet
def save(n, x, p=.92, fade=.012):
    x = norm(np.asarray(x, float), p); k = int(fade*SR)
    if fade: x[-k:] *= np.linspace(1, 0, k)
    wavfile.write(f'{OUT}/{n}.wav', SR, np.int16(x*32767))
def loopsave(n, x, p, cross=1.5):      # the end is blended into the start, so it loops without a seam
    k = int(cross*SR); a = x[:-k].copy(); w = np.linspace(0, 1, k); a[:k] = a[:k]*np.sqrt(w)+x[-k:]*np.sqrt(1-w); save(n, a, p, 0)
def click(f, d=.03, q=9, g=1.): t = T(d+.05); return g*sum(res(nz(len(t))*env(t, d*.22), f*k, q) for k in (1, 1.52, 2.27))

# ------------------------------------------------------------------ guns
def shot(d, body, thump, crack, tail, sub=1., drive=3., bright=5000, tt=.22):
    t = T(d); lo, hi = body; x = bp(nz(len(t)), lo, hi)*env(t, tail*.28)*2.2; x += hp(nz(len(t)), 2500)*env(t, .006, .0003)*crack
    f = thump*(1+2.6*np.exp(-t/.018)); x += np.sin(2*np.pi*np.cumsum(f)/SR)*env(t, .055)*1.5*sub; x = sat(x, drive); y = lp(nz(len(t)), bright*.35)*env(t, tail, .012)*tt+lp(nz(len(t)), 420)*env(t, tail*1.5, .02)*tt*1.5
    for dl, g in ((.031, .20), (.057, .14), (.093, .10)): k = int(dl*SR); y[k:] += lp(x, 2200)[:-k]*g
    return lp(x+y, bright*1.7)
S = [shot(.55, (350, 3800), 95, 1.2, .14), mixat((0, shot(.8, (200, 3200), 68, 1.5, .24, 1.3, 4)), (.0, shot(.3, (900, 6000), 120, 1., .05)*.4)), shot(.32, (600, 5200), 120, 1.3, .08, .7, 2.5, 6000), shot(.95, (140, 2600), 58, 1., .30, 1.5, 5, 4200, .4), mixat((0, shot(1., (110, 2400), 50, 1.2, .34, 1.7, 6, 4000, .5)), (.012, shot(.5, (200, 3000), 70, .8, .2)*.6)),
     mixat((0, shot(.75, (300, 4600), 80, 1.8, .24, 1.1, 4, 6000)), (.05, click(2600, .03, 14, .5))), shot(.42, (420, 4800), 100, 1.5, .11, .95, 3.2, 6000), shot(.5, (260, 3600), 78, 1.4, .15, 1.2, 4, 5000), mixat((0, shot(1.3, (120, 3400), 46, 2.2, .45, 1.8, 6, 5500, .55)), (.02, shot(.7, (300, 2500), 70, .5, .3)*.5)), shot(.45, (220, 3400), 72, 1.2, .13, 1.3, 4, 4800)]
for i, x in enumerate(S): save(f'gun{i}', x, .95)
t = T(.75); f = 900*np.exp(-t/.09)+160; ph = 2*np.pi*np.cumsum(f*(1+.25*np.sin(2*np.pi*93*t)))/SR; x = (sat(np.sin(ph)+.5*np.sin(ph*2.01), 3)*env(t, .13)+bp(nz(len(t)), 1800, 8000)*env(t, .10)*(rng.random(len(t)) > .86)*2.4+np.sin(2*np.pi*60*t)*env(t, .2)*.7); save('gun10', reverb(x, .2, .35))
t = T(.6); f = 240*np.exp(-t/.05)+62; save('gun11', reverb(sat(np.sin(2*np.pi*np.cumsum(f)/SR)*env(t, .09)*1.6+bp(nz(len(t)), 300, 1800)*env(t, .03), 2.5), .18, .3, 2500))
t = T(.5); f = 1500*np.exp(-t/.07)+300; save('ocshot', reverb(np.sin(2*np.pi*np.cumsum(f)/SR)*env(t, .07)+.5*np.sin(2*np.pi*np.cumsum(f*1.5)/SR)*env(t, .05), .15, .5, 7000), .6)
save('dry', click(3100, .02, 16), .5); save('magout', mixat((0, click(1500, .04, 8)), (.05, bp(nz(int(.09*SR)), 800, 4000)*np.hanning(int(.09*SR))*.25)), .6)
save('magin', mixat((0, bp(nz(int(.05*SR)), 700, 3000)*.2), (.05, click(950, .06, 7, 1.4)), (.055, click(2300, .03, 10, .6))), .75); save('bolt', mixat((0, click(1900, .04, 10)), (.03, bp(nz(int(.06*SR)), 1500, 6000)*.18), (.10, click(1250, .05, 8, 1.4)), (.102, click(2900, .03, 12, .7))), .75)
save('shell', mixat((0, click(1300, .035, 8)), (.035, click(2100, .03, 12, .7))), .6); save('pump', mixat((0, click(900, .05, 6)), (.02, bp(nz(int(.09*SR)), 600, 3500)*.3), (.15, click(1100, .06, 6, 1.5)), (.155, click(2400, .03, 10, .7))), .8)
t = T(1.9); save('horn', reverb(lp(sum(signal.sawtooth(2*np.pi*f*t*(1+.002*np.sin(5*t))) for f in (311, 370, 466, 554)), 2600)*np.interp(t, [0, .06, .75, .85, .95, 1.01, 1.7, 1.9], [0, 1, .9, 0, 0, 1, .8, 0]), .5, .35, tail=.5), .7)
t = T(.5); tk = lambda d: bp(nz(len(t)), 120, 900)*env(t, .03)*d+np.sin(2*np.pi*74*t)*env(t, .06)*d; save('clack', mixat((0, tk(1)), (.13, tk(.8))), .7)
t = T(.34); save('ding', sum(np.sin(2*np.pi*f*t)*env(t, d)*g for f, d, g in ((1240, .085, 1), (1985, .06, .55), (3310, .04, .45), (4870, .022, .35)))+bp(nz(len(t)), 900, 4500)*env(t, .006)*1.6, .8); t = T(.12); save('casing', sum(np.sin(2*np.pi*f*t)*env(t, .025)*g for f, g in ((4200, 1), (6300, .6), (7900, .4)))+mixat((.05, sum(np.sin(2*np.pi*f*T(.06))*env(T(.06), .015)*.5 for f in (4600, 6900))), (0, np.zeros(len(t))))[:len(t)], .3)
t = T(1.9); x = sat(lp(nz(len(t)), 900)*env(t, .35)*2+np.sin(2*np.pi*np.cumsum(80*np.exp(-t/.25)+28)/SR)*env(t, .4)*2+hp(nz(len(t)), 1500)*env(t, .03), 3.5); save('boom', reverb(x+lp(nz(len(t)), 300)*env(t, .7, .05), .5, .3, 1500, tail=.6), .98)
t = T(.10); save('hit', bp(nz(len(t)), 250, 1600)*env(t, .022)+np.sin(2*np.pi*150*t)*env(t, .02)*1.5, .8); t = T(.045); save('marker', np.sin(2*np.pi*2100*t)*env(t, .009)+np.sin(2*np.pi*3150*t)*env(t, .006)*.6, .45)
t = T(.32); g = np.clip(np.sin(2*np.pi*(26-40*t)*t), 0, 1); save('headshot', mixat((0, bp(nz(len(t)), 300, 2600)*env(t, .05)*1.3), (.0, click(700, .05, 4, 1.4)), (.03, bp(nz(len(t)), 500, 1800)*g*env(t, .09)*.9)), .95)
t = T(.22); save('swing', bp(nz(len(t)), 900, 3600)*np.hanning(len(t))**2, .45); save('stab', mixat((0, click(1700, .04, 6)), (.01, bp(nz(int(.18*SR)), 250, 1700)*env(T(.18), .05)*1.5)), .85); t = T(.18); save('impact', bp(nz(len(t)), 1200, 6500)*env(t, .02)+bp(nz(len(t)), 300, 1200)*env(t, .04)*.6, .42)
for i in range(3): t = T(.13); save(f'step{i}', bp(nz(len(t)), 120, 700+i*160)*env(t, .028, .004)+bp(nz(len(t)), 1500, 4500)*env(t, .02, .01)*.12, .42)
t = T(.2); save('land', lp(nz(len(t)), 500)*env(t, .045)+np.sin(2*np.pi*70*t)*env(t, .05), .6); save('pin', mixat((0, click(3600, .03, 18)), (.09, click(2700, .05, 20, .6))), .5); save('bounce', click(1700, .05, 16), .5)

# ------------------------------------------------------------------ voices: a rough glottal source through moving formants
def voice(d, f0, form, breath=.25, growl=28, depth=.6, rough=.05, shape=None, drive=3.5):
    n = int(d*SR); t = np.arange(n)/SR; u = t/d; k = np.linspace(0, 1, len(f0)); f = np.interp(u, k, f0)*(1+lp(nz(n), 18)*rough*6); ph = np.cumsum(f)/SR; src = 2*(ph % 1)-1; src = src+.5*(2*((ph*.5) % 1)-1); src = src*(1-depth*(.5+.5*np.sin(2*np.pi*growl*t+3*np.sin(2*np.pi*3*t))))+nz(n)*breath; y = np.zeros(n)
    form = np.array(form, float); kk = np.linspace(0, 1, len(form)); B = 256; z = [np.zeros(2)]*3
    for s in range(0, n, B):
        for j, g in enumerate((1., .75, .4)): fr = np.interp(s/n, kk, form[:, j]); b, a = signal.iirpeak(min(fr, 9000), (5, 8, 9)[j], fs=SR); o, z[j] = signal.lfilter(b, a, src[s:s+B], zi=z[j]); y[s:s+B] += o*g
    e = np.interp(u, *(shape or ([0, .12, .7, 1], [0, 1, .75, 0]))); return sat(norm(y)*e, drive)
O, A_, U_, E_, I_ = (430, 820, 2400), (760, 1250, 2500), (330, 700, 2200), (540, 1700, 2500), (330, 2100, 2900)
G = [((1.5, [82, 96, 74, 62], [U_, O, A_, O]), {}), ((1.2, [105, 88, 92, 70], [A_, O, U_]), dict(growl=34)), ((1.8, [66, 72, 90, 60], [O, A_, E_, U_]), dict(growl=22, depth=.75)), ((1.0, [120, 140, 95], [E_, A_, O]), dict(growl=40, breath=.4)), ((1.4, [74, 70, 66], [U_, U_, O]), dict(breath=.7, growl=18)), ((1.1, [92, 118, 84], [O, E_, A_]), dict(growl=30, depth=.8))]
for i, (a, k) in enumerate(G): save(f'groan{i}', reverb(voice(*a, **k), .25, .22, 2500, tail=.4), .8)
save('attack0', voice(.55, [130, 190, 110], [A_, E_, A_], .5, 45, .7), .9); save('attack1', voice(.6, [105, 160, 90], [O, A_, O], .5, 38, .8), .9); save('die0', voice(.9, [150, 105, 60], [A_, O, U_], .5, 30, .7), .85); save('die1', voice(.75, [120, 90, 70], [E_, A_, U_], .8, 24, .8), .85)
save('scream', reverb(voice(1.3, [240, 520, 470, 260], [E_, I_, A_, O], .7, 62, .6, .09, ([0, .08, .7, 1], [0, 1, .9, 0]), 5), .5, .35, 4500, tail=.7), .95); save('boss', reverb(voice(2.0, [48, 62, 55, 40], [O, A_, O, U_], .4, 16, .8, .07, None, 6), .6, .4, 1800, tail=.8), .98)
save('hurt0', voice(.32, [150, 170, 120], [A_, O], .35, 1, 0, .02, None, 1.6), .75); save('hurt1', voice(.28, [165, 140, 110], [E_, U_], .4, 1, 0, .02, None, 1.6), .75)
t = T(.75); hb = lambda o: np.sin(2*np.pi*np.cumsum(62*np.exp(-T(.2)/.1)+34)/SR)*env(T(.2), .06, .008); save('heart', mixat((0, hb(0)), (.22, hb(0)*.7), (.74, np.zeros(200))), .8)
with tempfile.TemporaryDirectory() as td:
    for n, s in (('v_ammo', 'max ammo!'), ('v_insta', 'insta kill!'), ('v_double', 'double points!'), ('v_nuke', 'kaboom!'), ('v_carp', 'carpenter!'), ('v_over', 'overcharged!'), ('v_shift', 'the shift, begins'), ('v_fight', 'fight!'), ('v_first', 'first blood!'), ('v_spree', 'killing spree!'), ('v_point', 'match point!'), ('v_red', 'red, wins!'), ('v_blue', 'blue, wins!')):
        subprocess.run(['espeak-ng', '-v', 'en-us+m7', '-s', '118', '-p', '12', '-a', '190', '-w', td+'/a.wav', s], check=True); r, x = wavfile.read(td+'/a.wav'); x = signal.resample_poly(x/32768., SR, int(r*.80)); x = x[np.abs(x).cumsum() > .02]
        lo = signal.resample_poly(x, 5, 4)[:len(x)]; lo = np.pad(lo, (0, len(x)-len(lo))); y = sat(hp(x+.55*lo, 90), 2.6); save(n, reverb(y, .55, .55, 3200, .03, 1.0), .95)

# ------------------------------------------------------------------ world and machines
save('board', mixat((0, bp(nz(int(.05*SR)), 200, 2400)), (.02, click(420, .10, 4, 1.8)), (.09, click(650, .08, 5, 1.2)), (.16, bp(nz(int(.12*SR)), 300, 1500)*env(T(.12), .04)*.6)), .85); save('hammer', mixat((0, click(520, .08, 5, 1.5)), (0, click(1900, .03, 9, .7)), (.13, click(560, .08, 5, 1.3)), (.13, click(1950, .03, 9, .6))), .75)
t = T(.9); save('dig', bp(nz(len(t)), 120, 1100)*(.4+.6*np.clip(np.sin(2*np.pi*5*t), 0, 1))*np.hanning(len(t)), .75)
bell = lambda f, d, g=1.: g*sum(np.sin(2*np.pi*f*k*T(d))*env(T(d), d*.28/k**.6)*a for k, a in ((1, 1), (2.76, .5), (5.4, .25)))
save('cash', mixat((0, click(2200, .03, 9, .5)), (.04, bell(1760, .4)), (.10, bell(2349, .5))), .6); t = T(.25); save('deny', sat(signal.square(2*np.pi*140*t)*env(t, .3)*(t < .10)+signal.square(2*np.pi*105*t)*(t > .12), 1), .35)
t = T(1.5); save('door', reverb(bp(nz(len(t)), 150, 1800)*(.5+.5*np.sin(2*np.pi*17*t)**2)*np.interp(t, [0, .1, 1.1, 1.5], [0, 1, .8, 0])+mixat((1.15, click(180, .25, 3, 3)), (0, np.zeros(len(t))))[:len(t)], .3, .3, 2500, tail=.4), .85)
t = T(2.6); f = 38+90*(1-np.exp(-t/.7)); x = sat(np.sin(2*np.pi*np.cumsum(f)/SR)+.5*np.sin(4*np.pi*np.cumsum(f)/SR), 2)*np.interp(t, [0, .3, 2, 2.6], [0, 1, .7, 0])+mixat((0, click(300, .2, 3, 4)), (.02, shot(.5, (200, 2500), 50, 1, .2)), (0, np.zeros(len(t))))[:len(t)]; save('power', reverb(x, .5, .3, 3000, tail=.6), .95)
n2 = lambda m: 440*2**((m-69)/12)
def pluck(m, d, g=1., br=.35): t = T(d); return g*sum(np.sin(2*np.pi*n2(m)*k*t+k)*env(t, d*br/k**.9, .003)/k**1.2 for k in range(1, 7) if n2(m)*k < 10000)
save('box', reverb(mixat(*[(i*.19, pluck(m, .9)) for i, m in enumerate((76, 79, 83, 81, 78, 74, 71, 74, 78, 83, 86, 90))]), .5, .4, 6000, tail=.8), .7); save('boxgone', reverb(voice(2.2, [300, 330, 280, 260, 220], [A_, E_, A_, E_, O], .3, 7, .9, .03, None, 2), .7, .5, 3500, tail=.9), .85)
save('perk', reverb(mixat(*[(i*.13, pluck(m, .7)) for i, m in enumerate((67, 71, 74, 79, 78, 74, 76, 83))]), .4, .3, 6000, tail=.5), .7); t = T(.9); save('drink', bp(nz(len(t)), 400, 1600)*.12+sum(mixat((o, np.sin(2*np.pi*np.cumsum(260+500*T(.09)/.09)/SR)*np.hanning(int(.09*SR))), (0, np.zeros(len(t))))[:len(t)] for o in (.1, .3, .5)), .6)
save('drop', reverb(mixat(*[(i*.05, bell(f, .7, .7)) for i, f in enumerate((988, 1319, 1661, 1976))]), .5, .4, tail=.6), .6); save('grab', reverb(mixat((0, bell(880, .6)), (.06, bell(1319, .6)), (.12, bell(1760, .9))), .4, .35, tail=.5), .7)
save('ui', bell(1200, .07), .35); save('uiok', mixat((0, bell(1000, .1)), (.05, bell(1500, .16))), .45); save('charge', reverb(mixat((0, sat(np.sin(2*np.pi*np.cumsum(120+900*(T(1.8)/1.8)**2)/SR), 2)*np.linspace(.2, 1, int(1.8*SR))), (1.8, shot(.8, (300, 5000), 60, 1.5, .3))), .5, .35, tail=.7), .8)
t = T(3.4); save('siren', reverb(sat(np.sin(2*np.pi*np.cumsum(230+260*np.sin(np.pi*t/3.4)**1.5)/SR), 3)*np.interp(t, [0, .5, 2.6, 3.4], [0, 1, 1, 0]), .8, .5, 2500, tail=.9), .7)

# ------------------------------------------------------------------ music
def pad(ms, d, a=.8, r=1.2, cut=1100, det=.004):
    t = T(d+r); e = np.interp(t, [0, a, d, d+r], [0, 1, .9, 0]); x = sum(signal.sawtooth(2*np.pi*n2(m)*(1+q)*t+m*q*900) for m in ms for q in (-det, 0, det)); return lp(x, cut)*e/len(ms)
def low(m, d): t = T(d); return sat(np.sin(2*np.pi*n2(m)*t)+.35*np.sin(4*np.pi*n2(m)*t), 1.6)*np.interp(t, [0, .02, d*.7, d], [0, 1, .6, 0])
def drum(g=1.): t = T(.6); return g*(np.sin(2*np.pi*np.cumsum(48+110*np.exp(-t/.03))/SR)*env(t, .16)+lp(nz(len(t)), 500)*env(t, .05)*.5)
def brass(ms, d, cut=1800): t = T(d); e = np.interp(t, [0, .05, .25, d*.75, d], [0, 1, .75, .6, 0]); return sat(lp(sum(signal.sawtooth(2*np.pi*n2(m)*t*(1+q)) for m in ms for q in (-.003, .003)), cut)*e/len(ms), 1.5)
save('start', reverb(mixat((0, drum(1.4)), (0, brass((38, 45, 50), 1.6)), (.55, drum(1.)), (.8, drum(1.2)), (.8, brass((41, 48, 53), .8)), (1.5, drum(1.5)), (1.5, brass((37, 44, 49, 56), 2.6)), (1.5, pad((61, 64, 68), 2.2, .2)*.4)), .9, .4, 3000, tail=1.4), .85)
save('clear', reverb(mixat((0, pluck(62, 1.4)), (.18, pluck(65, 1.4)), (.36, pluck(69, 1.6)), (.7, pluck(68, 2.2)), (0, pad((38, 45, 53), 2.2, .3)*.6), (.7, pad((37, 44, 52), 2., .3)*.7)), .9, .45, 3500, tail=1.3), .75)
b = .5; K = []
for i, (ch, ml) in enumerate((((38, 45, 53), (74, 77, 81, 77)), ((34, 46, 50), (70, 74, 77, 74)), ((31, 43, 50), (67, 70, 74, 79)), ((33, 45, 49), (69, 73, 76, 81)), ((38, 45, 53), (86, 81, 77, 74)), ((38, 50, 57), (74, 74, 74, 74)))): o = i*4*b; K += [(o, pad(ch, 4*b, .1, .8)*.8), (o, low(ch[0], 4*b)*.5), (o, drum(.8))]+[(o+j*b, pluck(m, 1.5, .55)) for j, m in enumerate(ml)]
save('over', reverb(mixat(*K), 1., .4, 3500, tail=1.4), .85)
# menu: a slow waltz of the railway, 24 bars at 92 bpm
b = 60/92; K = []; prog = [(38, 50, 57, 65), (38, 50, 57, 65), (34, 50, 58, 65), (34, 50, 58, 62), (31, 50, 55, 62), (31, 46, 55, 62), (33, 49, 57, 64), (33, 49, 55, 64)]; mel = [74, None, 77, 76, 74, None, 70, 69, None, 74, 72, 70, 67, None, 70, 69, 69, None, 73, 76, 79, 77, 76, None]; bars = 16
for i in range(bars):
    c = prog[i % 8]; o = i*3*b; K += [(o, pad(c[1:], 3*b, .5, .9, 800+500*(i >= 8))*.42), (o, low(c[0], 2.6*b)*.55)]+[(o+j*b/2, pluck(c[1+(0, 2, 1, 2, 1, 2)[j]]+12, .9, .24, .3)) for j in range(6)]+([(o, drum(.6)), (o+2*b, drum(.25))] if i >= 4 else [])
for j in range(len(mel)*2):
    m = mel[j % 24]
    if m and j >= 0: o = j*3*b/3*1.0 if 0 else j*b; K.append((o, pluck(m+(12 if j >= 24 else 0), 2.2, .55, .4)))
L = int(bars*3*b*SR); x = reverb(mixat(*K), 1.1, .45, 3800, tail=2.); y = x[:L].copy(); r = x[L:L*2]; y[:len(r)] += r; save('menu', y, .8, 0)
# in play: wind, far metal and a pulse that never quite resolves
t = T(26.); w = lp(nz(len(t)), 420)*(.5+.3*np.sin(2*np.pi*t/7.1)+.2*np.sin(2*np.pi*t/3.3+1))*.55; w += bp(nz(len(t)), 500, 900)*np.clip(np.sin(2*np.pi*t/9.+2), 0, 1)**2*.18; K = [(0, w)]
for o, c in ((0, (26, 38, 45)), (6.5, (26, 39, 45)), (13, (25, 37, 44)), (19.5, (26, 38, 44))): K.append((o, pad(c, 5.6, 2., 1.8, 420)*.55))
for o, f in ((3.1, 210), (9.7, 164), (15.2, 247), (21.8, 185)): K.append((o, reverb(bell(f, 2.4, .10), .8, .8, 2000, tail=1.)))
loopsave('amb', mixat(*K)[:len(t)], .55); K = [(i*.5, drum(.9 if i % 4 == 0 else .4)) for i in range(32)]+[(i*.25, low(38 if (i//16) % 2 == 0 else 37, .2)*(.5 if i % 2 else .8)) for i in range(64)]+[(i*2, brass(((50, 53, 57), (49, 53, 56), (50, 53, 58), (49, 52, 56))[i % 4], 1.7, 900)*.35) for i in range(8)]; x = mixat(*K); L = 16*SR; y = x[:L].copy(); y[:len(x)-L] += x[L:]; save('hunt', y, .7, 0)
# shields: a glassy tick, a burst that falls apart, and a rising hum
t = T(.16); save('shhit', sum(np.sin(2*np.pi*f*t+2*np.sin(2*np.pi*57*t))*env(t, .035)*g for f, g in ((1480, 1), (2210, .6), (3120, .35)))+bp(nz(len(t)), 2500, 7000)*env(t, .012)*.8, .6)
t = T(.8); save('shbreak', reverb(sat(np.sin(2*np.pi*np.cumsum(140+1500*np.exp(-t/.09))/SR)*env(t, .2)+bp(nz(len(t)), 900, 7500)*env(t, .14)*1.5+mixat(*[(.03+k*.045, bell(2600-k*170, .2, .5/(1+k*.3))) for k in range(8)], (0, np.zeros(len(t))))[:len(t)], 1.6), .4, .3, 6000, tail=.3), .85)
t = T(1.5); save('shup', (np.sin(2*np.pi*np.cumsum(190+520*(t/1.5)**1.6)/SR)+.5*np.sin(2*np.pi*np.cumsum(286+780*(t/1.5)**1.6)/SR))*(.7+.3*np.sin(2*np.pi*19*t))*np.interp(t, [0, .15, 1.25, 1.5], [0, .7, 1, 0]), .6)
