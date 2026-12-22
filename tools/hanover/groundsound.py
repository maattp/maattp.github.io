"""Loudness and balance of recordings: groundsound.py dir [dir2]     hiss: share of the energy above 3 kHz; clicks: jumps far above the neighbourhood"""
import sys, glob, numpy as np, scipy.io.wavfile as w
for d in sys.argv[1:]:
    print(d)
    for n in sorted(glob.glob(d + '/*.wav')):
        r, x = w.read(n); x = x / 32768.
        if len(x) < 100: print('  empty', n); continue
        F = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / r); T = F.sum() + 1e-20; b = lambda lo, hi: 100 * F[(f >= lo) & (f < hi)].sum() / T; j = np.abs(np.diff(x, 2)); e = np.convolve(j, np.ones(400) / 400, 'same') + 1e-4
        print('  %-10s %5.1f dB  peak %.2f  below 200 Hz %3.0f%%  200-1000 %3.0f%%  1-3 kHz %3.0f%%  hiss %4.1f%%  clicks %d' % (n.split('/')[-1][:-4], 10 * np.log10((x ** 2).mean() + 1e-12), abs(x).max(), b(0, 200), b(200, 1000), b(1000, 3000), b(3000, 1e9), (j > 25 * e).sum()))
