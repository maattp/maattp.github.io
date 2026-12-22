"""Engine loops for apps/hanover/sound/*.bin: every firing is simulated (its own strength, timing and turbulence), sent through a modelled exhaust, and closed into a seamless loop.
python build_engines.py [demo.wav]     file: gzip of [u32 loops][per loop: f32 rpm, u32 samples] then int16 samples at 24 kHz"""
import sys, gzip, struct, os, numpy as np
FS = 24000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/hanover/sound')
# angles: firing angles in the 720 degree cycle, bank: which exhaust side; pipe: metres; muf: how closed the muffler is (low-pass Hz); body: resonances (Hz, Q, gain)
K = {
 'four':   dict(ang=[0,180,360,540], bank=[0,0,0,0], var=.13, pipe=[2.9], muf=620, body=[(95,3,.8),(190,3,.6),(410,2.5,.35)], hiss=.30, tick=.05, knock=0, width=62, rpms=[780,1250,1900,2800,4000,5600]),
 'six':    dict(ang=[0,120,240,360,480,600], bank=[0,1,0,1,0,1], var=.15, pipe=[2.7,3.2], muf=560, body=[(80,3,.9),(165,3,.6),(340,2.5,.35)], hiss=.28, tick=.04, knock=0, width=66, rpms=[700,1150,1800,2700,3900,5400]),
 'eight':  dict(ang=[0,90,180,270,360,450,540,630], bank=[0,1,1,0,1,0,0,1], var=.17, pipe=[2.6,3.05], muf=520, body=[(62,3,1.1),(125,3,.8),(260,2.5,.4)], hiss=.26, tick=.03, knock=0, width=72, rpms=[650,1100,1700,2600,3800,5400]),
 'muscle': dict(ang=[0,90,180,270,360,450,540,630], bank=[0,1,1,0,1,0,0,1], var=.15, pipe=[1.9,2.25], muf=1150, body=[(70,3,1.1),(140,3,.8),(300,2,.6),(620,2,.35)], hiss=.36, tick=.02, knock=0, width=60, rpms=[720,1200,1900,2900,4300,6000]),
 'diesel': dict(ang=[0,120,240,360,480,600], bank=[0]*6, var=.16, pipe=[3.6], muf=480, body=[(48,3,1.0),(96,3,.9),(210,2.5,.5)], hiss=.40, tick=.05, knock=.55, width=58, rpms=[620,850,1150,1500,1900,2300]),
 'tractor':dict(ang=[0,180,360,540], bank=[0]*4, var=.2, pipe=[1.5], muf=800, body=[(58,3,1.0),(130,3,.9),(330,2.5,.5)], hiss=.34, tick=.06, knock=.65, width=52, rpms=[700,950,1250,1600,2000,2400]),
 'twin':   dict(ang=[0,315], bank=[0,1], var=.2, pipe=[1.3,1.55], muf=1300, body=[(75,3,1.2),(150,3,.8),(380,2,.5)], hiss=.34, tick=.06, knock=.05, width=70, rpms=[880,1300,1900,2700,3800,5200]),
 'single': dict(ang=[0], bank=[0], var=.18, pipe=[.95], muf=1700, body=[(110,3,1.0),(240,3,.8),(620,2,.5)], hiss=.38, tick=.08, knock=.03, width=78, rpms=[1400,2100,3100,4400,6000,7800]),
 'plane':  dict(ang=[0,180,360,540], bank=[0,1,0,1], var=.10, pipe=[.75,.9], muf=1500, body=[(85,3,1.0),(180,3,.8),(420,2,.5)], hiss=.40, tick=.03, knock=0, width=80, prop=2, rpms=[650,1000,1400,1800,2200,2700]),
}
def res(f, body, muf):
    H = np.zeros(len(f), complex); s = 1j * f
    for f0, q, g in body: H += g * (s * f0 / q) / (f0 * f0 - f * f + s * f0 / q + 1e-9)
    return (H + .55) / (1 + (f / muf) ** 2) ** .75
def loop(k, rpm, rs, secs=2.2):
    cyc = 120 / rpm; n = max(6, round(secs / cyc)); N = int(round(n * cyc * FS)); T = N / FS; t = np.arange(N) / FS; nb = max(k['bank']) + 1; B = np.zeros((nb, N)); knock = np.zeros(N); tick = np.zeros(N); f = np.fft.rfftfreq(N, 1 / FS)
    own = 1 + rs.normal(0, k['var'] * .6, len(k['ang'])); late = rs.normal(0, 1.6, len(k['ang'])); w = k['width'] / 720 * cyc
    drift = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, n)) * np.exp(-np.arange(n // 2 + 1) / max(1, n * .06)), n); drift *= .006 / (drift.std() + 1e-9)          # the crank never turns perfectly evenly
    for c in range(n):
        for i, a in enumerate(k['ang']):
            t0 = (c + drift[c] + (a + late[i] + rs.normal(0, 1.5)) / 720) * cyc; amp = max(.15, own[i] * (1 + rs.normal(0, k['var']))); L = int(w * 7 * FS); j = int(np.floor(t0 * FS)); x = (np.arange(L) - (t0 * FS - j)) / FS; x = np.clip(x, 0, None)
            p = (1 - np.exp(-x / (w * .10))) * np.exp(-x / (w * .62)); p -= .32 * np.exp(-((x - w * 2.1) / (w * .8)) ** 2)          # blow-down, then the suction behind it
            turb = rs.normal(0, 1, L) * p.clip(0) ** 1.3 * k['hiss']; np.add.at(B[k['bank'][i]], (j + np.arange(L)) % N, amp * (p + turb))
            if k['knock']: M = int(.012 * FS); y = np.arange(M) / FS; f1 = rs.normal(1500, 180); np.add.at(knock, (j + np.arange(M)) % N, k['knock'] * max(.1, rs.normal(1, .35)) * np.exp(-y * 620) * (np.sin(2 * np.pi * f1 * y) + .6 * np.sin(2 * np.pi * f1 * 1.83 * y + 1) + rs.normal(0, .5, M)))
            for dv in (.18, .43): M = int(.004 * FS); y = np.arange(M) / FS; np.add.at(tick, (int((t0 + dv * cyc) * FS) + np.arange(M)) % N, k['tick'] * rs.uniform(.4, 1.3) * np.exp(-y * 1500) * rs.normal(0, 1, M))
    out = np.zeros(len(f), complex)
    for b in range(nb):
        d = 2 * k['pipe'][b] / 480; r = -.62 / np.sqrt(1 + (f / 700) ** 2); out += np.fft.rfft(B[b] - B[b].mean()) / (1 - r * np.exp(-2j * np.pi * f * d)) * (1 if b == 0 else .86)     # open pipe: the pulse runs back and forth, losing its top end
    y = np.fft.irfft(out * res(f, k['body'], k['muf']), N); y /= np.sqrt((y ** 2).mean()); kn = np.fft.irfft(np.fft.rfft(knock) / (1 + (f / 3200) ** 2), N); y = y + kn * .9 + tick * 1.0
    intake = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, N)) * np.exp(-((np.log(f + 1) - np.log(520)) / .75) ** 2), N); intake /= intake.std(); y += intake * (.05 + .11 * rpm / k['rpms'][-1]) * (1 + .5 * np.sin(2 * np.pi * t * n * len(k['ang']) / T))
    if k.get('prop'):                                        # blades chop the air: a soft thud and a rush twice a turn
        ph = (t * n * 2 * k['prop'] / T) % 1; g = np.exp(-((ph - .5) / .13) ** 2); wn = np.fft.irfft(np.fft.rfft(rs.normal(0, 1, N)) * np.exp(-((np.log(f + 1) - np.log(330)) / .8) ** 2), N); y += (g - g.mean()) * .9 * rpm / 2700 + wn / wn.std() * g * .65 * rpm / 2700
    y = np.tanh(y * .62); F = np.fft.rfft(y); F[f < 24] = 0; y = np.fft.irfft(F, N); return y / np.sqrt((y ** 2).mean()) * .17
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); tot = 0
    for name, k in K.items():
        rs = np.random.default_rng(abs(hash(name)) % 1000 if False else sum(map(ord, name))); L = [(r, np.clip(loop(k, r, rs), -1, 1)) for r in k['rpms']]
        b = struct.pack('<I', len(L)) + b''.join(struct.pack('<fI', 120 / (len(y) / FS) * round(len(y) / FS / (120 / r)), len(y)) for r, y in L) + b''.join((y * 32767).astype('<i2').tobytes() for _, y in L)
        z = gzip.compress(b, 9, mtime=0); open(f'{OUT}/{name}.bin', 'wb').write(z); tot += len(z); ac = []
        for r, y in L: c = int(round(120 / r * FS)); a = y[:len(y) // c * c].reshape(-1, c); ac.append(np.mean([np.corrcoef(a[i], a[i + 1])[0, 1] for i in range(len(a) - 1)]))
        print(f'{name:8} {len(z) / 1e3:5.0f} KB   likeness of one cycle to the next (an electronic tone is 1.00):', ' '.join('%.2f' % v for v in ac), '  peak %.2f' % max(abs(y).max() for _, y in L))
    print('total %.2f MB' % (tot / 1e6))
