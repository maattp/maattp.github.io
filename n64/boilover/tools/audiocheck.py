#!/usr/bin/env python3
"""Numbers for sounds nobody has listened to yet: loudness, harshness, loop seams, and tune notes that clash with their chord.   audiocheck.py WAVDIR"""
import sys, glob, os, wave
import numpy as np
D = sys.argv[1]; sys.argv[1:] = []; sys.path.insert(0, os.path.dirname(__file__)); import audiogen as A
rd = lambda p: np.frombuffer(wave.open(p).readframes(1 << 26), '<i2')/32768
bad = 0
for p in sorted(glob.glob(D+'/*.wav')):
    k = os.path.basename(p)[:-4]; x = rd(p); X = np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/A.SR); hi = X[(f > 4000)].sum()/X.sum(); cen = (X*f).sum()/X.sum(); loop = k.split('_h')[0] in A.SONGS or k in ('fire', 'sizzle', 'boil', 'spray'); seam = abs(x[0]-x[-1])/(np.abs(np.diff(x)).max()+1e-9)
    w = x[:len(x)//4410*4410].reshape(-1, 4410); rms = np.sqrt((w**2).mean(1)) if len(w) else np.array([x.std()]); flag = ('SEAM ' if loop and seam > 1 else '')+('CLIP ' if (np.abs(x) > .995).mean() > .0002 else '')+('SHRILL' if hi > .35 and k not in ('sizzle', 'out', 'fire', 'vent', 'spray', 'wash') else '')
    if k.split('_h')[0] in A.SONGS or flag: print(f'{k:10s} {len(x)/A.SR:5.1f}s peak {np.abs(x).max():.2f} rms {x.std():.3f} loudest/quietest fifth {np.percentile(rms, 95):.3f}/{np.percentile(rms, 5):.3f} centroid {cen:5.0f} above4k {hi*100:4.1f}% {flag}'); bad += bool(flag)
for k, s in A.SONGS.items():
    n = s.get('n', 8); out = []; tot = 0
    for part, c in (('A', 'a'), ('B', 'b')):
        for i, (bar, ch) in enumerate(zip(A.tune(s[part], n), A.chords(s[c], n))):
            for t, l, m in bar:
                h = [q for q in ch if q[0] <= t][-1]; iv = (m-h[2]) % 12; tot += 1; clash = all(abs((iv-v % 12+6) % 12-6) != 0 for v in h[3])
                if clash and l >= 2 and iv not in (2, 9): out.append(f'{part}{i+1}@{t:g}:{m} over {h[2]}+{iv}')
    print(f'{k}: {tot} notes, held notes outside the chord (bar@eighth): {out}')
