"""Engine loops, ground loops, doors and steps from real recordings (all CC0 or public domain). Run after build_engines.py and build_sounds.py, which still make what no recording was found for.
/opt/homebrew/bin/python3.13 -I build_recorded.py [engines] [world]     sources: sound-src/ in the main checkout (not in git):
  chev/  loops at a measured engine speed out of github.com/Jxstrr0/350Chev (sounds/CREDITS.md there); only the CC0 / public domain ones are used here
  nox/   "Essentials Series" by Nox_Sound_Design, itch.io, CC0
An engine at another speed: its firings are cut out one by one and set down closer together or further apart (the pitch follows the crank, the ring of metal and pipe stays), with a small share of plain resampling."""
import sys, os, glob, gzip, struct, json, subprocess, numpy as np, scipy.signal as ss, scipy.ndimage as nd
FS = 24000; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + '/../../apps/hanover/sound/'; SRC = os.environ.get('SRC') or subprocess.run(['git', '-C', HERE, 'rev-parse', '--path-format=absolute', '--git-common-dir'], capture_output=True, text=True).stdout.strip()[:-4] + 'tools/hanover/sound-src/'
NOX = SRC + 'nox/Essentials_Series_NOX_SOUND/'; CAR = NOX + 'Vehicle_Essentials_NOX_SOUND/Vehicle_Essential_Car/Vehicle_Car_'; TRUCK = NOX + 'Vehicle_Essentials_NOX_SOUND/Vehicle_Essential_Truck/Vehicle_Truck_'; FEET = NOX + 'Footsteps_Essentials_NOX_SOUND/'
MODEL = '4a6d50d5'                                                        # the release whose modelled loops lend() starts from
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(FS), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').astype(float)
def hp(x, f, n=2): return ss.sosfiltfilt(ss.butter(n, f, 'high', fs=FS, output='sos'), x)
CEN = 25 * 2 ** (np.arange(0, 27) / 3)                                  # thirds of an octave, 25 Hz to 10 kHz
def env(x):                                                            # level in every third
    f, p = ss.welch(x, FS, nperseg=4096); return np.array([10 * np.log10(p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6) + 6)].mean() * c + 1e-12) for c in CEN])
def smooth(e): return nd.gaussian_filter1d(e, 2.0, mode='nearest')      # without the single harmonics
def shape(x, d):                                                       # filter a loop by d dB per third, round and round
    f = np.fft.rfftfreq(len(x), 1 / FS); g = np.interp(np.log(np.maximum(f, 1)), np.log(CEN), d); return np.fft.irfft(np.fft.rfft(x) * 10 ** (g / 20), len(x))
AW = lambda f: 2.0 + 20 * np.log10(12194 ** 2 * f ** 4 / ((f * f + 20.6 ** 2) * np.sqrt((f * f + 107.7 ** 2) * (f * f + 737.9 ** 2)) * (f * f + 12194 ** 2)) + 1e-9)
def loud(x, to):                                                       # as loud to the ear (half way between plain and A-weighted) as `to`
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / FS); y = np.fft.irfft(F * 10 ** (AW(np.maximum(f, 5)) / 40), len(x)); return x * to / np.sqrt((y ** 2).mean())
def limit(x, top=.92): p = np.abs(x).max(); return x if p < top else np.where(np.abs(x) > top * .7, np.sign(x) * (top * .7 + top * .3 * np.tanh((np.abs(x) - top * .7) / (top * .3))), x)
# ---- engines: name: [(file, its rpm, cylinders)], speeds to make with the source each comes from
N = {'idle4': (CAR + 'Engine_Idle_Exterior_Loop_Mono_02.wav', 0, 4), 'i4': ('i4_rev', 2274, 4), 'f4': ('f4_rev', 5472, 4), 'v6': ('v6_idle', 651, 6), 'i6b': ('i6big_idle', 1419, 6), 'i6t': ('i6t_rev', 3530, 6), 'v6r': ('v6_rev', 4111, 6), 'f54': ('v8x54_idle', 999, 8), 'c57r': ('v8x57_rev', 1444, 8), 'sc': ('v8xsc_hi', 6478, 8), 'vette': ('v8x62_idle', 635, 8), 'semi': ('d6big_idle', 700, 6), 'mack': ('d6big_rev', 1752, 6), 'd4b': ('d4b_idle', 649, 4), 'd4m': ('d4m_idle', 915, 4), 'tdi': ('d4s_rev', 2191, 4)}
K = {'four': [(780, 'idle4'), (1100, 'idle4'), (1600, 'i4'), (2250, 'i4'), (3100, 'i4'), (4400, 'f4'), (6000, 'f4')], 'six': [(700, 'v6'), (980, 'v6'), (1400, 'i6b'), (1950, 'i6b'), (2800, 'i6t'), (3900, 'v6r'), (5500, 'v6r')], 'eight': [(650, 'f54'), (1000, 'f54'), (1450, 'c57r'), (2000, 'c57r'), (2700, 'c57r'), (3900, 'sc'), (5500, 'sc')], 'muscle': [(720, 'vette'), (1000, 'vette'), (1450, 'c57r'), (2050, 'c57r'), (2850, 'c57r'), (4200, 'sc'), (6100, 'sc')], 'diesel': [(620, 'semi'), (850, 'semi'), (1200, 'mack'), (1600, 'mack'), (2200, 'mack')], 'tractor': [(700, 'd4b'), (950, 'd4m'), (1300, 'd4m'), (1750, 'tdi'), (2400, 'tdi')]}
def period(x, near=None, cyl=4):                                         # the crank's two turns, in samples: the lag at which the sound is most like itself
    y = ss.sosfilt(ss.butter(2, [40, 1500], 'band', fs=FS, output='sos'), x); n = len(y); F = np.fft.rfft(y, 2 * n); a = np.fft.irfft(np.abs(F) ** 2)[:n // 2]; a /= a[0] * (1 - np.arange(len(a)) / n); lo, hi = (int(near * .94), int(near * 1.06) + 1) if near else (int(120 / 1150 * FS), int(120 / 600 * FS)); i = lo + int(np.argmax(a[lo:hi])); return i, a[i]
def firings(x, T, cyl):                                                 # where each firing begins: steps of T/cyl, led along by likeness to the firing one cycle before
    y = np.abs(ss.hilbert(ss.sosfilt(ss.butter(2, [50, 900], 'band', fs=FS, output='sos'), x))); s = T / cyl; ph = [sum(y[int(o + i * s)] for i in range(int((len(y) - o) / s) - 1)) for o in range(int(s))]; m = [float(np.argmin(ph))]; z = ss.sosfilt(ss.butter(2, [40, 2500], 'band', fs=FS, output='sos'), x); w = int(s * .9)
    while m[-1] + 2.2 * s < len(x):
        g = m[-1] + s
        if len(m) > cyl:
            r = int(m[-cyl]); a = z[r:r + w]; q = int(s * .10) + 1; c = [np.dot(a, z[int(g) + d:int(g) + d + w]) if int(g) + d + w < len(z) else -1e9 for d in range(-q, q + 1)]; g += (np.argmax(c) - q) * .5
        m.append(g)
    return np.array(m)
def at(x, p, n): i = np.arange(n) + p; j = np.floor(i).astype(int); f = i - j; ok = (j >= 0) & (j < len(x) - 1); j = np.clip(j, 0, len(x) - 2); return np.where(ok, x[j] * (1 - f) + x[j + 1] * f, 0)
def respeed(x, T, cyl, rpm, rs, secs=2.6):
    T1 = 120 / rpm * FS; ratio = T / T1; a = ratio ** .35                # share done by plain resampling
    if abs(a - 1) > .003: n = int(len(x) / a); x = np.interp(np.arange(n) * a, np.arange(len(x)), x); T = T / a
    m = firings(x, T, cyl); s0 = T / cyl; s1 = T1 / cyl; nc = max(8, round(secs * FS / T1)); L = int(round(nc * T1)); y = np.zeros(L); W = np.zeros(L); have = (len(m) - 2) // cyl - 1; c = int(rs.integers(0, have)); half = max(s0, s1) * 1.0
    dev = np.diff(m) - s0; dev = np.clip(dev, -s0 * .04, s0 * .04) - np.clip(dev, -s0 * .04, s0 * .04).mean(); off = 0; w = int(2 * half); win = np.hanning(w + 1)[:w]
    for k in range(nc):
        for i in range(cyl):
            j = c * cyl + i; t = (k * cyl + i) * s1; g = at(x, m[j] - half + s0 * .5, w) * win; o = t - half + s1 * .5; q = int(np.floor(o)); idx = (q + np.arange(w)) % L; np.add.at(y, idx, g); np.add.at(W, idx, win)
        c = c + 1 if c + 1 < have and rs.random() > .12 else int(rs.integers(0, have))      # on to the next turn, now and then a jump, so that a short recording does not beat time
    return y / np.maximum(W, .25)
def engines():
    X = {}
    for k, (f, rpm, cyl) in N.items():
        x = load(f if '/' in f else SRC + f'chev/{f}.wav'); x = x[int(.05 * FS):len(x) - int(.05 * FS)] if len(x) > FS else x; x = hp(x, 28); T, like = period(x, 120 / rpm * FS if rpm else None, cyl); X[k] = (x, T, cyl, smooth(env(x / x.std()))); print(f'{k:6} {120 / T * FS:5.0f} rpm  likeness {like:.2f}')
    for name, L in K.items():
        rs = np.random.default_rng(sum(map(ord, name))); own = {}; res = []
        for r, k in L: own.setdefault(k, []).append(np.log(r))
        P = sorted((np.mean(v), k) for k, v in own.items()); px = [p for p, _ in P]; E = np.array([X[k][3] for _, k in P]); mean = E.mean(0)
        for r, k in L:
            x, T, cyl, e0 = X[k]; y = respeed(x, T, cyl, r, rs); want = np.array([np.interp(np.log(r), px, E[:, b]) for b in range(len(CEN))]) * .7 + mean * .3; want = np.where(CEN < r / 120 * cyl * .45, want - 5, want); d = np.clip(want - smooth(env(y / y.std())), -14, 12); y = shape(y, d - d.mean()); y = shape(y, np.where(CEN < 32, -12, 0)); y = soften(y, -8 if name == 'muscle' else -10); y = limit(loud(y, .044 * (r / L[0][0]) ** .32)); res.append((r, y))
        b = struct.pack('<I', len(res)) + b''.join(struct.pack('<fI', r, len(y)) for r, y in res) + b''.join((y * 32767).astype('<i2').tobytes() for _, y in res); z = gzip.compress(b, 9, mtime=0); open(OUT + name + '.bin', 'wb').write(z)
        print(f'{name:8} {len(z) / 1e3:.0f} KB  peak to mean', ' '.join('%.1f' % (np.abs(y).max() / y.std()) for _, y in res), ' above 1 kHz', ' '.join('%.0f' % share(y) for _, y in res), 'dB')
def soften(y, top):                                                      # a phone's speaker has no bottom: with more than this above 1 kHz an engine is a hiss
    for _ in range(12):
        if share(y) <= top: break
        y = shape(y, np.where(CEN > 700, -1.2 * np.clip(np.log2(CEN / 700), 0, 2), 0))
    return y
def share(y): f, p = ss.welch(y, FS, nperseg=4096); return 10 * np.log10(p[f > 1000].sum() / p.sum())
def lend():                                                            # no recording was found for the motorcycle and the quads: the modelled loops get the tone of the real engines and sharper firings
    M = np.mean([smooth(env((x := hp(load(SRC + f'chev/{f}.wav'), 28)) / x.std())) for f in ('i4_rev', 'v8x57_rev', 'f4_rev', 'd4s_rev')], axis=0)
    for name in ('twin', 'single'):
        z = gzip.decompress(subprocess.run(['git', '-C', HERE, 'show', MODEL + ':apps/hanover/sound/' + name + '.bin'], capture_output=True, check=True).stdout); c = struct.unpack('<I', z[:4])[0]; o = 4 + c * 8; res = []
        for i in range(c):
            r, m = struct.unpack('<fI', z[4 + i * 8:12 + i * 8]); y = np.frombuffer(z[o:o + m * 2], '<i2') / 32768; o += m * 2; e = nd.gaussian_filter1d(np.abs(ss.hilbert(y)), .0012 * FS, mode='wrap'); y = y * (e / e.mean()) ** (.35 if r < 3000 else .8); y = y - y.mean(); d = np.clip(M - smooth(env(y / y.std())), -14, 16); y = soften(shape(y, d - d.mean()), -9); res.append((r, limit(loud(y, .05 * (r / 1000) ** .2))))
        z = gzip.compress(struct.pack('<I', len(res)) + b''.join(struct.pack('<fI', r, len(y)) for r, y in res) + b''.join((y * 32767).astype('<i2').tobytes() for _, y in res), 9, mtime=0); open(OUT + name + '.bin', 'wb').write(z); print(name, 'peak to mean', ' '.join('%.1f' % (np.abs(y).max() / y.std()) for _, y in res), ' above 1 kHz', ' '.join('%.0f' % share(y) for _, y in res))
# ---- the ground
def untone(x, keep=.12):                                               # take out the engine's steady notes: what stands still in the picture of time and pitch
    f, t, Z = ss.stft(x, FS, nperseg=2048, noverlap=1536); A = np.abs(Z); H = nd.median_filter(A, (1, 31)); V = nd.median_filter(A, (25, 1)); m = np.where(f[:, None] < 1500, np.clip((V / (H + 1e-9)) ** 1.5, keep, 1), 1); return ss.istft(Z * m, FS, nperseg=2048, noverlap=1536)[1][:len(x)]
def ring(x, fade=.35):                                                  # end into beginning
    n = int(fade * FS); a = np.sin(np.linspace(0, np.pi / 2, n)); y = x[:len(x) - n].copy(); y[:n] = y[:n] * a + x[len(x) - n:] * a[::-1]; return y
def even(x, k=.6):                                                     # slow swells flattened by k, so that a loop does not pulse; stones stay
    e = np.sqrt(nd.gaussian_filter1d(x * x, .5 * FS, mode='wrap')); return x * (e.mean() / e) ** k
def one(f, top=.8, secs=None, fade=.03): x = hp(load(f), 45); e = np.abs(x) > np.abs(x).max() * .015; i = max(0, int(np.argmax(e)) - 60); x = x[i:i + int(secs * FS)] if secs else x[i:]; n = int(fade * FS); x[-n:] *= np.linspace(1, 0, n); return x / np.abs(x).max() * top
def world():
    z = gzip.decompress(open(OUT + 'world.bin', 'rb').read()); n = struct.unpack('<I', z[:4])[0]; J = json.loads(z[4:4 + n]); I = np.frombuffer(z[4 + n:], '<i2') / 32768; S = {k: (I[o:o + m], l) for k, (o, m, l) in J.items()}
    def bed(k, f, to=.12, low=30, tilt=None, cut=None, soft=-7): x = load(f); x = x[:int(cut * FS)] if cut else x; e0 = smooth(env(hp(x, low))); x = ring(even(untone(hp(x, low)))); x = shape(x, np.clip(e0 - smooth(env(x)), -12, 12)); x = soften(x, soft); x = shape(x, tilt) if tilt is not None else x; x = limit(loud(x, to)); S[k] = (x, S[k][1] if k in S else 1); print(f'{k:8} {len(x) / FS:.1f} s  above 1 kHz {share(x):.0f} dB  peak to mean {np.abs(x).max() / x.std():.1f}')
    bed('grass', TRUCK + 'Drive_Grass_Exterior_Loop_Stereo.wav'); bed('gravel', TRUCK + 'Drive_Dirty_Ground_Exterior_Loop_Stereo.wav'); bed('asphalt', CAR + 'Drive_Exterior_Loop_Mono.wav', cut=9); bed('pass', TRUCK + 'Drive_Exterior_Loop_Stereo_01.wav', low=60); bed('cabin', CAR + 'Drive_Interior_Loop_Stereo_02.wav', cut=9, to=.10)
    S['dooropen'] = (one(CAR + 'Door_Opening_Exterior_Mono_02.wav'), 0); S['doorshut'] = (one(CAR + 'Door_Closing_Exterior_Mono_01.wav', .9), 0); S['starter'] = (one(SRC + 'chev/crank.wav', .8), 0); S['starterdiesel'] = (one(SRC + 'chev/crank_dsl.wav', .8, 1.9, .3), 0)
    for k, d in (('stepgrass', 'Grass'), ('stepgravel', 'Gravel')):
        L = sorted(glob.glob(FEET + f'Footsteps_{d}/Footsteps_{d}_Walk/*.wav'))
        for i in range(4): S[f'{k}{i}'] = (limit(loud(one(L[i * len(L) // 4], .7, .6), .05)), 0)
    o = 0; J = {}; B = []
    for k, (x, l) in S.items(): J[k] = [o, len(x), l]; o += len(x); B.append((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    h = json.dumps(J, separators=(',', ':')).encode(); h += b' ' * (-(4 + len(h)) % 4); z = gzip.compress(struct.pack('<I', len(h)) + h + b''.join(B), 9, mtime=0); open(OUT + 'world.bin', 'wb').write(z); print('world %.2f MB' % (len(z) / 1e6))
if __name__ == '__main__':
    a = sys.argv[1:] or ['engines', 'world']
    if 'engines' in a: engines(); lend()
    if 'world' in a: world()
