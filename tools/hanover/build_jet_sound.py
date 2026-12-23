"""The Tutor's J85 turbojet for apps/hanover/sound/jet.bin, same file format as build_engines.py. python build_jet_sound.py
Heard from behind and beside: the exhaust is a deep, crackling roar whose pitch falls slowly from about 160 Hz; the compressor whistles above it, strong at idle and buried at full power."""
import gzip, struct, os, numpy as np
FS = 24000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/sound/jet.bin')
RPM = [8000, 10000, 12000, 14000, 16500]
def band(rs, N, f, f0, w): x = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, N)) * np.exp(-((np.log(f + 1) - np.log(f0)) / w) ** 2), N); return x / x.std()
def loop(rpm, rs, secs=3.0):
    n = round(secs * rpm / 60); N = round(n * 60 / rpm * FS); T = N / FS; t = np.arange(N) / FS; f = np.fft.rfftfreq(N, 1 / FS); u = (rpm - 8000) / 8500
    slow = band(rs, N, f, 1.4, .7); fast = band(rs, N, f, 11, .8)
    roar = band(rs, N, f, 95 + 75 * u, .85) * (1 + .22 * slow + .16 * fast) + (.75 + .25 * u) * band(rs, N, f, 430, .75) * (1 + .3 * fast) + (.30 + .15 * u) * band(rs, N, f, 1050, .6) * (1 + .25 * fast)
    crack = np.zeros(N)                                                # full power tears the air in steep little fronts
    for _ in range(int(T * 34 * u ** 2)): j = rs.integers(N); M = int(.012 * FS); y = np.arange(M) / FS; np.add.at(crack, (j + np.arange(M)) % N, rs.exponential(1.) * (np.exp(-y * 420) - 1.6 * np.exp(-((y - .0045) / .0025) ** 2) * .5))
    crack = np.fft.irfft(np.fft.rfft(crack) / (1 + (f / 2200) ** 2), N)
    whine = np.zeros(N); wob = .35 * np.sin(2 * np.pi * t * 2 / T * 1) + .25 * np.sin(2 * np.pi * t * 5 / T + 1)
    for k, a in ((8, .55), (11, .8), (16, .5), (22, .28)):             # whole turns of the shaft per loop, so it closes; each tone wavers a little and is blurred by the flow
        ph = 2 * np.pi * n * k * t / T + wob * k * .35 + .5 * band(rs, N, f, 9, .5); whine += a * np.sin(ph) * (1 + .25 * fast)
    whine = np.fft.irfft(np.fft.rfft(whine) / (1 + (f / 3600) ** 4), N); y = roar * (.42 + .75 * u) + crack * .8 * u + whine * (.24 - .11 * u) + band(rs, N, f, 2300, .55) * (.13 + .10 * u)
    F = np.fft.rfft(np.tanh(y * .6)); F[f < 28] = 0; y = np.fft.irfft(F, N); return y / np.sqrt((y ** 2).mean()) * .17
if __name__ == '__main__':
    rs = np.random.default_rng(114); L = [(r, np.clip(loop(r, rs), -1, 1)) for r in RPM]
    b = struct.pack('<I', len(L)) + b''.join(struct.pack('<fI', r, len(y)) for r, y in L) + b''.join((y * 32767).astype('<i2').tobytes() for _, y in L); open(OUT, 'wb').write(gzip.compress(b, 9, mtime=0)); print(os.path.getsize(OUT) // 1000, 'KB')
    for r, y in L: P = abs(np.fft.rfft(y)) ** 2; f = np.fft.rfftfreq(len(y), 1 / FS); print(r, 'share below 300 Hz %.2f, 300-1500 %.2f, 1500-3000 %.2f, above %.3f, peak %.2f, seam %.3f' % (*[P[(f >= a) & (f < c)].sum() / P.sum() for a, c in ((0, 300), (300, 1500), (1500, 3000), (3000, 1e5))], abs(y).max(), abs(y[0] - y[-1])))
