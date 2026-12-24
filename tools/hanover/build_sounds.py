"""Everything heard in apps/hanover that is not an engine -> sound/world.bin: ground under the tyres, squeal, wind, rain, leaves, crickets, steps, bumps, crashes, doors, birds.
python build_sounds.py [dir for wav files]     file: gzip of [u32 bytes of json][json {name: [first sample, samples, loop]}] then int16 at 24 kHz. Loops are made on a circle, so they close by themselves."""
import sys, gzip, json, struct, os, numpy as np
FS = 24000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/sound/world.bin'); S = {}
rs = np.random.default_rng(7); fr = lambda n: np.fft.rfftfreq(n, 1 / FS)
def shape(n, g):                                             # noise with the spectrum g(f), on a circle
    y = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, n)) * g(fr(n) + 1e-3), n); return y / y.std()
band = lambda lo, hi, a=2, b=2: lambda f: 1 / np.sqrt(1 + (lo / f) ** (2 * a)) / np.sqrt(1 + (f / hi) ** (2 * b))
def slow(n, hz, depth): y = shape(n, band(.05, hz, 1, 3)); return np.exp(y * depth)
def filt(y, g): return np.fft.irfft(np.fft.rfft(y) * g(fr(len(y)) + 1e-3), len(y))
def grains(n, rate, make, env=None):                         # many small events at random moments
    y = np.zeros(n)
    for _ in range(rs.poisson(rate * n / FS)):
        j = rs.integers(n); a = 1 if env is None else env[j]
        if rs.random() < a: g = make(); y[(j + np.arange(len(g))) % n] += g
    return y
def tap(f, q, amp, noise=.6):                                # a struck little body
    m = int(min(.12, 5 * q / f) * FS) + 24; t = np.arange(m) / FS; e = np.exp(-t * np.pi * f / q); k = np.minimum(1, t / .0006); return amp * k * e * (np.sin(2 * np.pi * f * t + rs.uniform(0, 6)) + noise * rs.normal(0, 1, m) * np.exp(-t * 900))
def rustle(lo, hi, ms, amp):                                 # a leaf or blade drawn along something: soft at both ends
    m = max(16, int(rs.uniform(.5, 1.5) * ms * FS / 1000)); w = np.hanning(m) ** .8; y = rs.normal(0, 1, m + 64); f = np.exp(rs.uniform(np.log(lo), np.log(hi))); F = np.fft.rfft(y); q = np.fft.rfftfreq(m + 64, 1 / FS) + 1; F *= np.exp(-(np.log(q / f) / .5) ** 2); y = np.fft.irfft(F, m + 64)[:m]; return amp * y / (y.std() + 1e-9) * w
def put(name, y, level, loop=True): y = y * level / np.sqrt((y ** 2).mean()) if loop else y * level / np.abs(y).max(); y = np.tanh(y * 1.02) if not loop else np.where(abs(y) > .7, np.sign(y) * (.7 + .3 * np.tanh((abs(y) - .7) / .3)), y); S[name] = (y, loop)
ln = lambda s=.7: rs.lognormal(0, s)
# a tyre near its limit is a dull tearing with no note in it; only one that really slides cries, and then several patches of tread at once, each wandering and coming and going
def scrub(n): g = grains(n, 700, lambda: rustle(220, 900, 9, ln(.6))); return filt(g, band(150, 1000, 1.5, 1.5)) / g.std() * slow(n, 9, .22) + .5 * shape(n, band(110, 420, 2, 1.5)) * slow(n, 5, .2)
def voice(n, f):
    j = 1 + .045 * shape(n, band(.2, 3, 1, 2)) + .016 * shape(n, band(8, 60, 1, 2)) + .02 * shape(n, band(80, 400, 1, 2)); ph = np.cumsum(f * j); ph *= round(ph[-1] / FS) * FS / ph[-1]; a = 2 * np.pi * ph / FS
    e = np.clip(shape(n, band(.3, 4, 1, 2)) * .5 + .55, 0, 1.6) * slow(n, 45, .28); return e * (np.sin(a) + .30 * np.sin(2 * a + 1) + .10 * np.sin(3 * a + 2))
def squeal(n): v = sum(w * voice(n, f) for f, w in ((742, 1), (861, .8), (1010, .55), (1190, .3))); return filt(v, band(300, 2200, 1, 2)) / v.std() + .55 * shape(n, lambda f: np.exp(-(np.log(f / 900) / .38) ** 2)) * slow(n, 20, .3)
def world():
    n = FS * 5
    # tyres on asphalt: a low roar, the air ring of the tyre near 210 Hz, a little grain; smooth, dark
    put('asphalt', shape(n, band(35, 260, 2, 1.1)) * slow(n, 3, .12) + .45 * shape(n, lambda f: np.exp(-(np.log(f / 210) / .16) ** 2)) + .22 * shape(n, band(500, 1100, 2, 2)) * slow(n, 9, .2), .16)
    put('pass', shape(n, band(320, 1300, 1.6, 1.5)) * slow(n, 5, .12), .15)      # another car going by: mostly its tyres
    # wheels over soft uneven ground: lumps, nothing above a few hundred hertz
    lump = grains(n, 13, lambda: (lambda m, f: ln(.5) * np.sin(2 * np.pi * f * np.arange(m) / FS) * np.exp(-np.arange(m) / FS * 22) * np.minimum(1, np.arange(m) / 90))(int(.2 * FS), rs.uniform(38, 85)))
    put('soil', lump / lump.std() + .8 * shape(n, band(30, 170, 2, 1.6)) * slow(n, 6, .45), .17)
    # grass: thousands of soft strokes, darker than one expects, in uneven tufts
    tuft = slow(n, 5, .55); tuft /= tuft.max(); g = grains(n, 900, lambda: rustle(280, 1500, 26, ln(.6)), np.clip(tuft * 1.6, .1, 1)); put('grass', filt(g, band(140, 1500, 1.5, 1.6)) / g.std() + .35 * shape(n, band(120, 700, 2, 1.3)) * tuft * 2, .13)
    # standing crop: leaves dragged along the body, stalks knocked over
    g = grains(n, 420, lambda: rustle(500, 2400, 45, ln(.6)), np.clip(tuft * 1.7, .15, 1)); k = grains(n, 30, lambda: tap(rs.uniform(170, 620), rs.uniform(3, 7), ln(.6), .8)); put('crop', filt(g, band(180, 2300, 1.5, 1.6)) / g.std() + .8 * k / k.std() + .3 * shape(n, band(70, 400)), .15)
    # gravel: a grinding bed, stones that click against each other, now and then one against the car
    bed = shape(n, band(220, 1300, 1.3, 1.3)) * slow(n, 14, .35); st = grains(n, 520, lambda: tap(np.exp(rs.uniform(np.log(700), np.log(3400))), rs.uniform(1.5, 4), ln(.8), .9)); pg = grains(n, 5, lambda: tap(rs.uniform(300, 900), rs.uniform(6, 14), ln(.4), .3)); put('gravel', bed + 1.1 * filt(st, band(300, 3600, 1, 2)) / st.std() + .32 * pg / pg.std() + .5 * shape(n, band(35, 200)), .15)
    # water thrown up by the tyres
    put('spray', shape(n, band(900, 4200, 1.4, 1.3)) * slow(n, 16, .22) + .25 * shape(n, band(150, 700)), .12)
    put('scrub', scrub(FS * 5), .12); put('squeal', squeal(FS * 5), .10)
    # air past the car: low, with buffets
    put('wind', shape(n, band(60, 420, 1.4, 1)) * slow(n, 4, .3) + .18 * shape(n, band(700, 2400, 2, 1.5)) * slow(n, 7, .35), .15)
    m = FS * 9; gust = slow(m, .35, .75); gust /= gust.max()
    g = grains(m, 380, lambda: rustle(700, 3300, 55, ln(.6)), np.clip(gust * 1.3, .04, 1)); put('leaves', filt(g, band(350, 2600, 1.5, 1.4)) / g.std() + .5 * shape(m, band(250, 1100, 1.5, 1.2)) * gust * 2, .11)
    g = grains(m, 1500, lambda: tap(np.exp(rs.uniform(np.log(1100), np.log(5200))), rs.uniform(1.5, 5), ln(.9), .5)); put('rain', g / g.std() + .55 * shape(m, band(500, 3600, 1.2, 1.2)), .12)
    g = grains(m, 230, lambda: tap(rs.uniform(240, 900), rs.uniform(2, 5), ln(.9), .9)); put('roof', filt(g, band(120, 1700)) / g.std() + .3 * shape(m, band(150, 900)), .14)
    # crickets: pulses in threes and fours, several animals, each with its own pitch and beat
    y = np.zeros(m); t = np.arange(m) / FS
    for i in range(9): f = rs.uniform(4050, 4900); beat = m / FS / round(m / FS / rs.uniform(.42, .8)); pu = rs.integers(3, 5); u = (t + rs.uniform(0, 1)) % beat; e = sum(np.exp(-((u - .02 - k * .024) / .0065) ** 2) for k in range(pu)); y += e * np.sin(2 * np.pi * round(f * m / FS) * t * FS / m) * ln(.6)
    put('crickets', y, .08)
    # a car horn: two notes, reedy, hard edged
    y = 0
    for f in (400, 500): x = np.sin(2 * np.pi * f * np.arange(FS) / FS); y = y + np.tanh(3.2 * x + .8)
    y = filt(y - y.mean(), lambda f: (1 / np.sqrt(1 + (260 / f) ** 4)) / np.sqrt(1 + (f / 4200) ** 6) * (1 + 1.6 * np.exp(-((f - 2300) / 900) ** 2))); put('horn', y, .2)
fade = lambda y, a=.002, b=.02: y * np.minimum(1, np.arange(len(y)) / (a * FS)) * np.minimum(1, np.arange(len(y))[::-1] / (b * FS))
def pad(L, n):
    y = np.zeros(n)
    for at, g in L: j = int(at * FS); g = g[:n - j]; y[j:j + len(g)] += g
    return fade(y)
env = lambda n, k: np.exp(-np.arange(n) / FS * k)
def shots():
    N = lambda s: int(s * FS)
    for i in range(4):
        thud = lambda f, k, a: a * np.sin(2 * np.pi * f * np.arange(N(.2)) / FS) * env(N(.2), k) * np.minimum(1, np.arange(N(.2)) / 40)
        put(f'step{i}', pad([(.002, thud(rs.uniform(110, 150), 48, .55)), (.002, .9 * filt(rs.normal(0, 1, N(.2)), band(250, 1500)) * env(N(.2), 95)), (rs.uniform(.07, .095), .6 * filt(rs.normal(0, 1, N(.15)), band(400, 2200)) * env(N(.15), 80))], N(.28)), .5, False)
        put(f'stepgrass{i}', pad([(.002, thud(rs.uniform(70, 95), 40, .45))] + [(rs.uniform(0, .13), rustle(350, 1700, 45, .16 * ln(.4))) for _ in range(16)], N(.32)), .42, False)
        put(f'stepgravel{i}', pad([(.002, thud(rs.uniform(80, 110), 42, .28))] + [(abs(rs.normal(.05, .045)), tap(rs.uniform(700, 3000), rs.uniform(1.5, 3.5), .22 * ln(.6), .9)) for _ in range(46)], N(.34)), .48, False)
        put(f'stepwater{i}', pad([(rs.uniform(0, .12), rustle(500, 2600, 90, .5)) for _ in range(9)] + [(rs.uniform(.03, .3), .5 * np.sin(2 * np.pi * np.cumsum(np.linspace(rs.uniform(500, 900), rs.uniform(1100, 1900), N(.04))) / FS) * np.hanning(N(.04))) for _ in range(6)], N(.5)), .45, False)
        put(f'bump{i}', pad([(.002, np.sin(2 * np.pi * np.cumsum(np.linspace(rs.uniform(75, 95), 42, N(.3))) / FS) * env(N(.3), 17)), (.006, .75 * filt(rs.normal(0, 1, N(.2)), band(140, 900)) * env(N(.2), 45))] + [(rs.uniform(.01, .12), tap(rs.uniform(260, 1100), rs.uniform(4, 9), .05 * ln(.5), .5)) for _ in range(6)], N(.4)), .7, False)
    for i in range(3):
        modes = [(rs.uniform(.0, .05), tap(rs.uniform(150, 2600), rs.uniform(9, 40), .3 * ln(.6), .3)) for _ in range(26)]; bits = [(abs(rs.normal(.16, .16)), tap(rs.uniform(1400, 5200), rs.uniform(3, 14), .10 * ln(.7), .6)) for _ in range(50)]
        put(f'crash{i}', pad([(.002, 1.5 * np.sin(2 * np.pi * np.cumsum(np.linspace(110, 48, N(.4))) / FS) * env(N(.4), 13)), (.002, 1.1 * filt(rs.normal(0, 1, N(.5)), band(140, 2600, 1, 1)) * env(N(.5), 15) * np.exp(.5 * shape(N(.5), band(10, 90))))] + modes + bits, N(.95)), .9, False)
    cl = lambda at, a: [(at, a * tap(rs.uniform(900, 1300), 5, .35, .9)), (at + .012, a * tap(rs.uniform(300, 420), 5, .5, .7))]
    put('dooropen', pad(cl(.005, .8) + cl(.05, .5) + [(.08, .12 * shape(N(.35), band(200, 900)) * np.hanning(N(.35)))], N(.5)), .4, False)
    put('doorshut', pad([(.004, 1.2 * np.sin(2 * np.pi * np.cumsum(np.linspace(120, 62, N(.3))) / FS) * env(N(.3), 24)), (.004, 1.1 * filt(rs.normal(0, 1, N(.25)), band(160, 1000)) * env(N(.25), 38))] + cl(.012, .6) + cl(.055, .35), N(.45)), .75, False)
    m = N(.95); t = np.arange(m) / FS; ph = np.cumsum(9.5 + .8 * np.sin(2 * np.pi * 1.3 * t)) / FS; w = .55 + .45 * np.cos(2 * np.pi * ph); st = (filt(np.sign(np.sin(2 * np.pi * np.cumsum(185 * (1.1 - .25 * w)) / FS)), band(150, 1100)) * .5 + .5 * shape(m, band(200, 1300))) * w + .35 * shape(m, band(50, 160)) * w
    put('starter', pad([(0, fade(st, .01, .09)), (.90, 1.7 * filt(rs.normal(0, 1, N(.5)), band(55, 420)) * env(N(.5), 7))], N(1.35)), .5, False)
    put('tick', pad([(.001, tap(2100, 5, .8, .8)), (.003, tap(780, 5, .5, .4))], N(.05)), .3, False); put('tock', pad([(.001, tap(1650, 5, .8, .8)), (.003, tap(640, 5, .5, .4))], N(.05)), .3, False)
def tone(L, harm=(1, .12, .04), vib=0, rough=0):             # a bird's voice: [start, seconds, from Hz, to Hz, loudness]
    n = int((max(a + d for a, d, *_ in L) + .1) * FS); y = np.zeros(n)
    for a, d, f0, f1, v in L:
        m = int(d * FS); u = np.linspace(0, 1, m); f = f0 * (f1 / f0) ** u * (1 + vib * np.sin(2 * np.pi * 28 * u * d)); p = 2 * np.pi * np.cumsum(f) / FS; e = np.sin(np.pi * np.clip(u, 0, 1) ** .7) ** .8
        if rough: e = e * (1 + rough * shape(m, band(40, 260)))
        j = int(a * FS); y[j:j + m] += v * e * sum(h * np.sin((k + 1) * p) for k, h in enumerate(harm) if (k + 1) * max(f0, f1) < FS / 2.1)
    return fade(y, .004, .05)
def birds():
    U = rs.uniform
    for i in range(3):                                       # robin: rising and falling phrases with rests
        L = []; a = 0
        for _ in range(5):
            f = U(1900, 2700)
            for _ in range(rs.integers(2, 4)): d = U(.09, .15); g = f * U(.75, 1.35); L.append((a, d, f, g, U(.6, 1))); a += d * .95; f = g * U(.85, 1.2)
            a += U(.16, .32)
        put(f'robin{i}', tone(L, vib=.012), .5, False)
    put('chickadee0', tone([(0, .38, 4050, 3950, 1), (.5, .36, 3420, 3380, .9)]), .5, False)
    put('chickadee1', tone([(0, .07, 6900, 5200, .6), (.09, .05, 6200, 4800, .6)] + [(.18 + k * .19, .15, 3500, 3350, 1) for k in range(4)], (.6, .5, .5), rough=.45), .45, False)
    for i in range(2):                                       # song sparrow: three clear notes, a buzz, a trill
        f = U(3300, 3900); put(f'sparrow{i}', tone([(k * .21, .09, f, f * 1.02, 1) for k in range(3)] + [(.66, .2, f * 1.35, f * 1.3, .7)] + [(.92 + k * .055, .04, f * .85, f * 1.1, .7) for k in range(12)] + [(1.62, .12, f * 1.2, f * .8, .6)], vib=.01), .45, False)
    put('blackbird', tone([(0, .09, 1700, 1500, .5), (.12, .1, 2300, 2100, .7), (.25, .75, 3300, 2900, 1)], (1, .4, .2), vib=.05, rough=.35), .45, False)
    for i in range(2): put(f'crow{i}', tone([(k * U(.42, .5), U(.22, .28), 640, 520, 1) for k in range(2 + i)], (.35, .7, 1, .9, .7, .5, .35, .22, .12), rough=.55), .5, False)
    put('dove', tone([(0, .32, 480, 720, .7), (.34, .22, 700, 500, .8), (.85, .42, 520, 500, 1), (1.55, .42, 515, 495, .95), (2.25, .42, 510, 490, .85)], (1, .05)), .5, False)
    put('jay', tone([(0, .28, 2700, 2150, 1), (.42, .3, 2700, 2100, .9)], (.7, 1, .5), rough=.5), .45, False)
if __name__ == '__main__':
    world(); shots(); birds(); J = {}; o = 0; P = []
    for k, (y, l) in S.items(): J[k] = [o, len(y), int(l)]; o += len(y); P.append((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); z = gzip.compress(struct.pack('<I', len(j)) + j + b''.join(P), 9, mtime=0); open(OUT, 'wb').write(z)
    for k, (y, l) in S.items():
        F = np.abs(np.fft.rfft(y)) ** 2; f = fr(len(y)); c = np.cumsum(F) / F.sum(); hi = F[f > 3000].sum() / F.sum(); fl = lambda p: f[np.searchsorted(c, p)]
        if l or k[-1] in 'neyt0k': print('%-12s %4.1f s  half the energy below %5.0f Hz, 95 %% below %5.0f, above 3 kHz %4.1f %%  peak %.2f' % (k, len(y) / FS, fl(.5), fl(.95), hi * 100, abs(y).max()))
    print(len(S), 'sounds, %.2f MB, unpacked %.1f MB' % (len(z) / 1e6, o * 2 / 1e6))
    if len(sys.argv) > 1:
        import scipy.io.wavfile as w; os.makedirs(sys.argv[1], exist_ok=True)
        for k, (y, l) in S.items(): w.write(f'{sys.argv[1]}/{k}.wav', FS, (np.clip(y, -1, 1) * 32767).astype('i2'))
