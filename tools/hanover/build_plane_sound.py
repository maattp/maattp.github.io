"""Aircraft engines for apps/hanover/sound/: plane.bin and planehi.bin (a flat four turning a two-blade propeller), jet.bin and jethi.bin (the Tutor's J85). Same file format as build_engines.py.
Two layers each: the first is the engine turning over, the second the noise of thrust; audio.js mixes them by power, so opening the throttle is heard as more engine and not only as louder. python build_plane_sound.py"""
import gzip, struct, os, numpy as np
FS = 24000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/sound')
def band(rs, N, f, f0, w): x = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, N)) * np.exp(-((np.log(f + 1) - np.log(f0)) / w) ** 2), N); return x / x.std()
def filt(y, H): return np.fft.irfft(np.fft.rfft(y) * H, len(y))
def done(y, f, lo=30, drive=.6): y = y / y.std(); F = np.fft.rfft(np.tanh(y * drive)); F[f < lo] = 0; y = np.fft.irfft(F, len(y)); return y / np.sqrt((y ** 2).mean()) * .17
def lift(f, a): return 1 + a * (f / 380) ** 2 / (1 + (f / 380) ** 2) / (1 + (f / 2600) ** 2)          # small speakers begin at 200 Hz: the harmonics have to carry the note
def shaft(rpm, secs, even=2): n = max(even, round(secs * rpm / 60 / even) * even); N = round(n * 60 / rpm * FS); return n, N, np.arange(N) / N, np.fft.rfftfreq(N, 1 / FS)
def wander(rs, n, a): d = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, n)) * np.exp(-np.arange(n // 2 + 1) / max(1, n * .06)), n); return d * a / (d.std() + 1e-9)
def prop(rpm, rs, hi, secs=2.6):
    n, N, u, f = shaft(rpm, secs); T = N / FS; d = wander(rs, n, .004 if hi else .010); y = np.zeros(N); ex = np.zeros(N); tick = np.zeros(N); cyl = 1 + rs.normal(0, .10, 4); bl = (1.0, .93); s = rpm / 2700
    for r in range(n):
        for i in range(2):
            t0 = (r + i / 2 + d[r]) * 60 / rpm
            # a blade goes by: a push and a pull, the steeper the closer its tip comes to the speed of sound
            w = (.0042 - .0027 * s) * (1 if hi else 1.5); L = int(w * 12 * FS); j = int((t0 - w * 6) * FS); x = (np.arange(L) + j) / FS - t0; g = -x / w * np.exp(-(x / w) ** 2 / 2); np.add.at(y, (j + np.arange(L)) % N, bl[i] * (1 + rs.normal(0, .06)) * g)
            # a cylinder fires: sharp blow-down out of a short stack
            t1 = t0 + .31 * 60 / rpm + rs.normal(0, .00025); L = int(.03 * FS); j = int(t1 * FS); x = np.arange(L) / FS; p = (1 - np.exp(-x / .0003)) * np.exp(-x / (.0030 if hi else .0042)); np.add.at(ex, (j + np.arange(L)) % N, cyl[(r % 2) * 2 + i] * (1 + rs.normal(0, .10 if hi else .2)) * (p + rs.normal(0, 1, L) * p * .5))
            M = int(.003 * FS); np.add.at(tick, (int((t0 + .1 * 60 / rpm) * FS) + np.arange(M)) % N, rs.uniform(.3, 1) * np.exp(-np.arange(M) / FS * 1700) * rs.normal(0, 1, M))
    s1 = 1j * f; H = sum(g * (s1 * f0 / q) / (f0 * f0 - f * f + s1 * f0 / q + 1e-9) for f0, q, g in ((120, 2, .8), (260, 2.2, 1.), (540, 2, .9), (980, 2, .7), (1700, 1.6, .5))) + .35; r = -.55 / np.sqrt(1 + (f / 1400) ** 2); pipe = 1 / (1 - r * np.exp(-2j * np.pi * f * 2 * .8 / 480))
    ex = filt(ex - ex.mean(), H * pipe / (1 + (f / (3400 if hi else 1500)) ** 2)); ex /= ex.std(); y /= y.std(); ph = (u * n * 2) % 1; chop = np.exp(-((ph - .5) / .16) ** 2); rush = band(rs, N, f, 900 if hi else 380, .8) * (.35 + chop)
    if hi: return done(filt(y * .75 + ex * .95 + rush * .34 + band(rs, N, f, 2100, .5) * chop * .10, lift(f, 3.4)), f, 45, .7)
    return done(filt(y * .55 + ex * 1.0 + rush * .16 + tick * .5, lift(f, 1.6)), f, 32, .55)
def jet(rpm, rs, hi, secs=3.4):
    n, N, u, f = shaft(rpm, secs, 1); T = N / FS; k = (rpm - 8000) / 8500; slow = band(rs, N, f, 1.4, .7); fast = band(rs, N, f, 12, .8); t = u * 2 * np.pi
    if hi:                                                     # the exhaust: a deep torn roar, with steep fronts that crackle as the thrust comes up
        y = band(rs, N, f, 110 + 60 * k, .8) * (1 + .25 * slow + .2 * fast) + .85 * band(rs, N, f, 420, .7) * (1 + .3 * fast) + .5 * band(rs, N, f, 1200, .6) * (1 + .3 * fast) + .2 * band(rs, N, f, 3000, .5); y /= y.std(); c = np.zeros(N)
        for _ in range(int(T * (12 + 70 * k ** 1.5))): j = rs.integers(N); M = int(.014 * FS); x = np.arange(M) / FS; np.add.at(c, (j + np.arange(M)) % N, rs.exponential(1.) * (np.exp(-x * 520) - .8 * np.exp(-((x - .005) / .0028) ** 2)))
        c = filt(c - c.mean(), 1 / (1 + (f / 3500) ** 2)); return done(y + c / c.std() * (.25 + .55 * k), f, 32, .45)
    w = np.zeros(N); wob = .30 * np.sin(2 * t) + .22 * np.sin(5 * t + 1)          # the compressor sings on whole turns of the shaft; each tone is blurred by the flow
    for q, a in ((4, .25), (8, .5), (11, .9), (16, .55), (22, .4), (31, .22)): w += a * np.sin(t * n * q + wob * q * .3 + .45 * band(rs, N, f, 9, .5)) * (1 + .25 * fast)
    w = filt(w, 1 / (1 + (f / 5200) ** 4)); y = w / w.std() * .75 + .8 * band(rs, N, f, 300, .8) * (1 + .2 * slow) + .45 * band(rs, N, f, 1800, .7) * (1 + .15 * fast); return done(y, f, 60, .5)
if __name__ == '__main__':
    for name, fn, hi, R in (('plane', prop, 0, [600, 850, 1200, 1700, 2200, 2700]), ('planehi', prop, 1, [1200, 1650, 2150, 2700]), ('jet', jet, 0, [5000, 8000, 11000, 14000, 16500]), ('jethi', jet, 1, [8000, 12000, 16500])):
        rs = np.random.default_rng(114); L = [(r, np.clip(fn(r, rs, hi), -1, 1)) for r in R]; b = struct.pack('<I', len(L)) + b''.join(struct.pack('<fI', r, len(y)) for r, y in L) + b''.join((y * 32767).astype('<i2').tobytes() for _, y in L)
        open(f'{OUT}/{name}.bin', 'wb').write(gzip.compress(b, 9, mtime=0)); print(name, len(b) // 1000, 'KB raw, seams', ' '.join('%.3f' % abs(y[0] - y[-1]) for _, y in L))
