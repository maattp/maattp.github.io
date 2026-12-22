"""How much steady tone stands out of a recording: python whine.py a.wav b.wav     (dB of the strongest narrow lines over their surroundings, 300-4000 Hz)"""
import sys, numpy as np, scipy.io.wavfile as w, scipy.signal as sg
for n in sys.argv[1:]:
    r, x = w.read(n); f, t, S = sg.spectrogram(x / 32768, r, nperseg=4096, noverlap=2048); k = (f > 300) & (f < 4000); D = 10 * np.log10(S[k] + 1e-14); L = sg.medfilt2d(D, (41, 1)); p = np.sort(D - L, 0)[-8:].mean(0); q = S.sum(0) > 1e-9; share = [(S[k] * (D - L > 8)).sum(0) / S[k].sum(0)]; print('%-24s lines stand out %.1f dB, tone is %.0f%% of the energy there' % (n.split('/')[-1], np.median(p[q]), 100 * np.median(share[0][q])))
