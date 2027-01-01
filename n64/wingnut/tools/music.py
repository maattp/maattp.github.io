#!/usr/bin/env python3
# The ten tunes, written out here note by note and played by FluidSynth with the instruments of FluidR3 (MIT licence), each part on its own, then mixed in stereo.
# tools/music.py OUTDIR [song...]     needs: fluidsynth, fluid-soundfont-gm, numpy
# A melody: NOTE:LENGTH in sixteenths, bars between |, ~ in front slides into the note, - is a rest, _ holds the note before it (also over a bar line). Loops are seamless: whatever rings past the end is added to the start.
import sys, os, re, struct, subprocess, tempfile, wave
from multiprocessing import Pool
import numpy as np
SR, OUT = 44100, 22050; SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'; PPQ = 480
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): m = re.match(r'([A-G])([#b]*)(-?\d)$', s); return NOTE[m[1]]+m[2].count('#')-m[2].count('b')+12*(int(m[3])+1)
KIND = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), '9': (0, 4, 10, 14), 'm9': (0, 3, 10, 14), 'add9': (0, 4, 7, 14), '6': (0, 4, 7, 9), '7sus': (0, 5, 7, 10), 'sus4': (0, 5, 7), '5': (0, 7)}
def chord(s): m = re.match(r'([A-G][#b]?)(.*)$', s); return midi(m[1]+'2'), KIND[m[2]]
def bars(ch): return [[chord(c) for c in b.split(',')] for b in ch.split()]
def at(bs, bar, step): b = bs[bar % len(bs)]; return b[int(step*len(b)//16)]

def voicing(ch, centre, last):         # the inversion that moves least from the chord before
    r, k = ch; pcs = [(r+i) % 12 for i in k]; best = None
    for lo in range(centre-10, centre+4):
        if lo % 12 not in pcs: continue
        v = [lo]; order = sorted(pcs, key=lambda p: (p-lo) % 12)[1:]; v += [lo+((p-lo) % 12) for p in order]; c = abs(np.mean(v)-centre)*.6+(sum(min(abs(a-b) for b in last) for a in v) if last else 0)
        if best is None or c < best[0]: best = (c, v)
    return best[1]

TOP = {65: 84, 28: 84, 33: 84, 34: 84, 36: 84, 46: 81}; STIFF = (1, 5, 8, 9, 12, 45, 98, 105, 108, 114)         # the font is silent above these notes (harp: nearly); no slides or vibrato on what is struck
class Part:          # one instrument: notes, slides and vibrato, as a midi file
    def __init__(s, prog, drum=False): s.prog, s.drum, s.ev = prog, drum, []
    def note(s, t, d, n, v): assert s.drum or 24 <= n <= TOP.get(s.prog, 96), (s.prog, n); s.ev += [(t, 2, bytes([0x90 | s.c(), int(n), int(np.clip(v, 1, 127))])), (t+d, 0, bytes([0x80 | s.c(), int(n), 0]))]
    def c(s): return 9 if s.drum else 0
    def bend(s, t, semi): b = int(np.clip(8192+semi/2*8192, 0, 16383)); s.ev.append((t, 1, bytes([0xE0 | s.c(), b & 127, b >> 7])))
    def mod(s, t, v): s.ev.append((t, 1, bytes([0xB0 | s.c(), 1, v])))
    def render(s, secs, tps):
        ev = sorted((max(0, int(round(t*tps))), o, b) for t, o, b in s.ev); out = bytearray(); p = 0
        def vl(n):
            r = [n & 127]; n >>= 7
            while n: r.append(n & 127 | 128); n >>= 7
            return bytes(r[::-1])
        out += b'\0'+bytes([0xFF, 0x51, 3])+struct.pack('>I', 500000)[1:]; out += b'\0'+bytes([0xC0 | s.c(), s.prog])
        for t, _, b in ev: out += vl(t-p)+b; p = t
        out += vl(0)+bytes([0xFF, 0x2F, 0])
        with tempfile.TemporaryDirectory() as d:
            open(d+'/a.mid', 'wb').write(b'MThd'+struct.pack('>IHHH', 6, 0, 1, PPQ)+b'MTrk'+struct.pack('>I', len(out))+out)
            subprocess.run(['fluidsynth', '-ni', '-q', '-g', '.5', '-R', '0', '-C', '0', '-r', str(SR), '-F', d+'/a.wav', SF, d+'/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            w = wave.open(d+'/a.wav'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)/32768.
        n = int(round(secs*SR)); y = np.zeros((n, 2)); 
        for i in range(0, len(x), n): q = x[i:i+n]; y[:len(q)] += q
        return y

DR = dict(k=36, K=36, s=38, S=40, r=37, c=39, h=42, p=44, o=46, x=51, b=53, w=56, C=49, t=54, T=41, l=43, m=47, n=48, u=50, a=69, g=70, q=62, O=63, L=64, i=60, j=61, v=65, V=66, A=67, B=68, z=75, y=76, Y=77, G=81, J=83)
LV = {'X': 120, 'x': 98, 'o': 72, '-': 46}; TRIM = dict(a=.72, g=.62, t=.75, z=.72, y=.75, Y=.75, w=.8, c=.92, v=.85, J=.85, h=1.15, o=1.15, x=1.1, k=1.1)        # the font's shakers are as loud as its snare
FILLS = {'snare': 's:........x.ooxxXX k:x.......x.......', 'toms': 'u:........xx...... n:..........xx.... m:............xx.. l:..............xX s:x...x...........', 'stop': 's:....x.x.....XxXX k:x..x..x.........', 'small': 's:....x..o....x.xx', 'perc': 'i:........x.xx.x.. j:.........x....x. O:........o..o..xx L:............x.x.', 'roll': 's:--oo--ooooxxxxXX k:x...x...x...x...'}

def harmony(n, ch):     # a voice under the melody: the next note of the chord that is at least a third away
    r, k = ch
    for d in range(3, 10):
        if (n-d-r) % 12 in [i % 12 for i in k]: return n-d
    return n-12

def smooth(n):        # the next length that is quick to transform (the tempo moves by less than .5%)
    while True:
        n += 4-n % 4; m = n
        for p in (2, 3, 5, 7):
            while m % p == 0: m //= p
        if m == 1: return n

def song(name, sg):
    bpm = sg['bpm']; st = 15/bpm; nb = sum(s['bars'] for s in sg['form']); n = smooth(int(nb*16*st*SR)); secs = n/SR; st = secs/nb/16; sw = sg.get('swing', 0)*st; rng = np.random.default_rng(len(name)+nb*7+bpm); tps = PPQ*2          # midi at 120 bpm: 960 ticks a second
    def tm(bar, step): return (bar*16+step)*st+(sw if (int(step) & 1) else 0)
    parts = {}
    def part(key, prog, pan, gain, rev, drum=False):
        if key not in parts: parts[key] = (Part(prog, drum), pan, gain, rev)
        return parts[key][0]
    bar0 = 0
    for si, sec in enumerate(sg['form']):
        ch = bars(sg['ch'][sec['ch']]); N = sec['bars']; up = sec.get('up', 0); sn = sg['form'][(si+1) % len(sg['form'])]; after = bars(sg['ch'][sn['ch']])[0][0][0]+sn.get('up', 0)        # the root the next section starts on
        # drums
        for pat in [sec['dr']] if isinstance(sec['dr'], str) else sec['dr']:
            for b in range(N):
                fill = sec.get('fill', 'small' if N > 4 else None) if b == N-1 else 'small' if b % 4 == 3 and N > 4 else None; rows = dict(q.split(':') for q in sg['dr'][pat].split())
                if fill: f = dict(q.split(':') for q in FILLS[sg.get('fills', {}).get(fill, fill)].split()); first = min(min((i for i, c in enumerate(v) if c != '.'), default=16) for v in f.values()); first = 8 if fill != 'small' else 12
                for d in sorted(set(rows) | (set(f) if fill else set())):
                    row = rows.get(d, '.'*16)*(1 if len(rows.get(d, '.'*16)) >= 16 else 2); row = row[(b*16) % len(row):][:16]
                    if fill and d not in ('hxtagJkKc' if fill == 'small' else 'hxtagJ'): row = row[:first]+f.get(d, '.'*16)[first:]
                    for i, c in enumerate(row):
                        if c == '.': continue
                        v = (LV[c]+rng.integers(-7, 8)-(5 if i % 4 else 0))*TRIM.get(d, 1); part('drums', sg.get('kit', 0), 0, sg.get('dg', 1.), .10, True).note(tm(bar0+b, i)+(0 if d in 'kK' else rng.uniform(-.003, .005)), .12, DR[d], v)
        if sec.get('crash', 1): part('drums', sg.get('kit', 0), 0, sg.get('dg', 1.), .10, True).note(tm(bar0, 0), .5, 49 if si & 1 else 57, 104)
        # bass
        if sec.get('bass', 'b') is not None:
            pr, g = sg['bass']; pats = sg['bp'][sec.get('bass', 'b')]; p = part('bass', pr, 0, g, .02)
            for b in range(N):
                pt = pats[b % len(pats)]
                for (i, d, deg) in pt:
                    r, k = at(ch, b, i); r += up; r = r-12 if r > sg.get('bhi', 47) else r; r = r-12; r = r+12 if r < 31 else r; nx = at(ch, b+1, 0)[0]+up if b+1 < N else after
                    n = r+{'1': 0, '8': 12, '5': 7, '5_': -5 if r-5 >= 28 else 7, '3': k[1], '6': 9 if k[1] > 3 else 10, '7': 11 if 11 in k else 10, '2': 2, '4': 5}.get(deg, 0)
                    if deg == 'n': t_ = nx-12 if nx > sg.get('bhi', 47) else nx; t_ -= 12; t_ = t_+12 if t_ < 31 else t_; n = t_-1 if t_ > r else t_+1 if t_ < r else r+7
                    p.note(tm(bar0+b, i)+rng.uniform(-.002, .004), d*st*.92, n, (112 if i == 0 else 100 if deg != '8' else 108)+rng.integers(-6, 6))
        # chords, arpeggios, riffs
        for li in sec['ly']:
            kind, pr, pan, g, pat, cen = sg['ly'][li]; p = part('l'+li, pr, pan, g, sg.get('lrev', {}).get(li, .22)); last = None; strum = .011 if pr in (24, 25, 26, 27, 28, 105, 46) else .0
            for b in range(N):
                row = pat if isinstance(pat, str) else pat[b % len(pat)]; held = row[:8].rstrip('.')[-1:]; row = row[:8]+held+row[9:] if len(ch[b % len(ch)]) > 1 and row[8] == '.' and held in ('X', 'O') else row; hits = [i for i, c in enumerate(row) if c != '.']
                for hi, i in enumerate(hits):
                    c = row[i]; cc = at(ch, b, i); nxt = hits[hi+1] if hi+1 < len(hits) else 16; gap = nxt-i
                    if kind == 'p': r = cc[0]+up; r = r-12 if r > 47 else r; r = r-12 if r-12 >= 38 else r; v = [r] if c in 'mM' else [r, r+7, r+12]; d = gap*st*.95 if c == 'X' else .10; vel = 112 if c in 'XM' else 92
                    else:
                        v = voicing(cc, cen, last); last = v; v = [q+up for q in v]
                        if kind == 'a': e = v+[v[0]+12, v[1]+12, v[2]+12]; v = [e[int(c)]]; d = max(st*1.6, gap*st); vel = 90+(12 if i % 4 == 0 else 0)
                        else: d = gap*st*.96 if c in 'XO' else st*.75; vel = {'X': 96, 'O': 70, 'x': 104, 'o': 76, '-': 52}[c]
                    if kind == 'c' and pr == 105 and len(v) > 3: v = v[:3]
                    vs = v if i % 4 == 0 or not strum else v[::-1]
                    for q, n in enumerate(vs): p.note(tm(bar0+b, i)+q*strum+rng.uniform(-.003, .005), d, n, vel+rng.integers(-7, 7))
        # melodies
        for (mel, pr, oc, pan, g, hm) in sec.get('ld', []):
            ms = [x.split() for x in sg['mel'][mel].split('|')]; p = part(f'm{pr}{pan}{g}{oc}{hm}', pr, pan, g, sg.get('mrev', .24)); ns = []
            for b in range(N):
                i = 0
                for tk in ms[b % len(ms)]:
                    a, l = tk.split(':'); l = int(l)
                    if a == '_': ns[-1][2] += l; ns[-1][4:] = [b, i]
                    elif a != '-': ns.append([b, i, l, a, b, i])
                    i += l
                assert i == 16, (name, mel, b, i)
            for b, i, l, a, hb, hi in ns:         # the harmony goes with the chord a held note arrives in
                sl = a[0] == '~' and pr not in STIFF; n = midi(a.lstrip('~'))+12*oc; n = (harmony(n, at(ch, hb, hi)) if hm else n)+up; t = tm(bar0+b, i)+rng.uniform(-.004, .006)+(.008 if hm else 0); d = l*st*(.97 if l > 2 else .86)
                if sl and not hm: p.bend(t-.004, -1.6); [p.bend(t+.012*k, -1.6+1.6*k/6) for k in range(1, 7)]
                if l >= 5 and pr not in STIFF: p.mod(t, 0); [p.mod(t+.16+.03*k, 12*k) for k in range(1, 6)]; p.mod(t+d, 0)
                p.note(t, d, n, (112 if i % 8 == 0 else 104 if i % 4 == 0 else 98)+rng.integers(-6, 6)-(14 if hm else 0))
        bar0 += N
    # the mix
    n = int(round(secs*SR)); mix = np.zeros((n, 2)); send = np.zeros((n, 2)); f = np.fft.rfftfreq(n, 1/SR); rms = {}
    def eq(x, lo=0, hi=0, peak=()):
        h = np.ones(len(f)); h = h/np.sqrt(1+(lo/np.maximum(f, 1e-3))**4) if lo else h; h = h/np.sqrt(1+(f/hi)**4) if hi else h
        for fr, db, w in peak: h = h*10**(db/20*np.exp(-(np.log2(np.maximum(f, 1)/fr)/w)**2))
        return np.fft.irfft(np.fft.rfft(x, axis=0)*h[:, None], n, axis=0)
    env = np.ones(n)
    if sg.get('pump'):
        for q in range(nb*4): i = int(q*4*st*SR); L = int(st*3.4*SR); w = 1-sg['pump']*(1-np.linspace(0, 1, L)**.7); j = (np.arange(L)+i) % n; env[j] = np.minimum(env[j], w)
    for k, (p, pan, g, rev) in parts.items():
        x = p.render(secs, tps)
        if k == 'bass': m = x.mean(1); x = np.stack([m, m], 1); x = eq(x, 42, 0, [(62, -2.5, .6), (700, 4, 1.), (1500, 3, .8)]); ref = .105
        elif k == 'drums': x = eq(x, 30, 0, [(70, 3, .6), (380, -3, .8), (5500, 3.5, 1.)]); x = np.tanh(x*2.4)/2.2; ref = .125
        elif k[0] == 'm': x = eq(x, 180, 0, [(2600, 2, 1.)]); ref = .100
        else: x = eq(x, 190, 0, [(2800, -1.5, 1.)]); ref = .052
        a = np.sqrt((x**2).mean(1)); live = a > a.max()*.05; r_ = np.sqrt((a[live]**2).mean()) if live.any() else 1
        x = x*(ref/max(r_, 1e-6))*g; th = (pan+1)*np.pi/4; m = x.mean(1); x = np.stack([x[:, 0]*.45+m*.55, x[:, 1]*.45+m*.55], 1)*np.array([np.cos(th), np.sin(th)])*1.414
        if k not in ('drums',): x = x*(env[:, None] if k != 'bass' or sg.get('pump') else 1)
        mix += x; send += x*rev
    L = int(SR*sg.get('room', 1.1)); ir = np.zeros((n, 2)); t = np.arange(L)/SR; rg = np.random.default_rng(5); ir[int(.018*SR):int(.018*SR)+L] = rg.standard_normal((L, 2))*np.exp(-t*6.9/(L/SR))[:, None]; ir /= np.sqrt((ir**2).sum(0)); IR = np.fft.rfft(ir, axis=0)
    wet = np.fft.irfft(np.fft.rfft(send, axis=0)*IR, n, axis=0); wet = eq(wet, 260, 5200); 
    if sg.get('echo'): d = int(sg['echo'][0]*st*SR); e = np.roll(send[:, ::-1], d, 0)*sg['echo'][1]*2+np.roll(send, d*2, 0)*sg['echo'][1]; wet += eq(e, 300, 4200)
    mix += wet*1.1
    e2 = np.fft.irfft(np.fft.rfft((mix**2).mean(1))*np.exp(-(f/9)**2), n); lev = np.sqrt(np.maximum(e2, 1e-8)); tgt = np.sqrt((mix**2).mean()); gr = (np.maximum(lev/tgt, .5))**-.35; mix *= gr[:, None]         # glue
    X = np.fft.rfft(mix, axis=0); m2 = n*OUT//SR; m2 -= m2 & 1; Y = X[:m2//2+1].copy(); ff = np.arange(len(Y))*SR/n; Y *= (10**(2.5/20*np.clip((ff-3500)/4000, 0, 1))*np.clip((10900-ff)/500, 0, 1))[:, None]; y = np.fft.irfft(Y, m2, axis=0)*m2/n
    y = y/np.sqrt((y**2).mean())*.19; y = np.tanh(y*1.05)/np.tanh(1.05*1.6); y *= min(1, .97/np.abs(y).max()); return y

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'songs.py')).read())
def job(a):
    out, k = a; y = song(k, SONGS[k]); w = wave.open(f'{out}/{k}.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(OUT); w.writeframes((y*32767).astype('<i2').tobytes()); w.close()
    F = np.abs(np.fft.rfft(y.mean(1)))**2; ff = np.fft.rfftfreq(len(y), 1/OUT); E = F.sum(); sh = ' '.join(f'{100*F[(ff >= a) & (ff < b)].sum()/E:.0f}' for a, b in ((0, 120), (120, 400), (400, 1500), (1500, 4000), (4000, 11025)))
    return f'{k}: {len(y)/OUT:.1f} s  rms {np.sqrt((y**2).mean()):.3f} peak {np.abs(y).max():.2f} side {np.sqrt(((y[:,0]-y[:,1])**2).mean()/((y[:,0]+y[:,1])**2).mean()):.2f}  bands% {sh}'
if __name__ == '__main__':
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    with Pool(int(os.environ.get('JOBS', 4))) as p: [print(r, flush=True) for r in p.imap_unordered(job, [(o, k) for k in (sys.argv[2:] or SONGS)])]
