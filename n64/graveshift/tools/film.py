# film.py PREFIX OUT.mp4 [START LENGTH [SOUND_OFFSET]] : puts what tools/film.sh recorded over a drawing of the two pads, moving as the log says they did.
# The frame's number is in the picture's bottom four lines (src/demo.c), which are cut off.
import sys, os, re, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
pre, out = sys.argv[1:3]; t0, length = (float(v) for v in (sys.argv[3:5] or (0, 999))); off = float(sys.argv[5]) if len(sys.argv) > 5 else 0.
W, GH, SH = 1280, 720, 300; S = 2
pad = {}
for l in open(pre+'.log', errors='replace'):
    m = re.search(r'PAD (\d+) ([\d.]+) (\S+) (\S+) (\S+) (\S+) (\d+) (\d+)', l)
    if m: pad[int(m[1])] = [float(v) for v in m.groups()[1:6]]+[int(m[7]), int(m[8])]
here = os.path.dirname(os.path.abspath(__file__)); K = .8*S       # the pads are drawn by tools/film/pads.mjs, 400 x 350 units each
font = lambda n: ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', n*S)
F1, F2, F3 = font(18), font(13), font(21); BG = (20, 20, 26)
pic = {}
for n in ('pad', 'stick0', 'stick1', 'z', 'a', 'b', 'start'): im = Image.open(f'{here}/film/{n}.png').convert('RGBA'); pic[n] = im.resize((int(400*K), int(350*K)), Image.LANCZOS)
base = Image.new('RGBA', (W*S, SH*S), BG+(255,)); bd = ImageDraw.Draw(base); CX = (438*S, 842*S); TOP = 10*S
at = lambda k, dx=0, dy=0: (int(CX[k]-200*K+dx*K), int(TOP+dy*K))
for k in (0, 1): base.alpha_composite(pic['pad'], at(k))
ACT = ((('STICK', 'MOVE'), ('Z', 'AIM'), ('A', 'USE / REPAIR'), ('B', 'KNIFE')), (('STICK', 'LOOK'), ('Z', 'FIRE'), ('A', 'SWAP GUN'), ('B', 'RELOAD'), ('START', 'GRENADE')))
for k, name in enumerate(('LEFT CONTROLLER', 'RIGHT CONTROLLER')): bd.text(((36 if k == 0 else W-36)*S, 30*S), name, font=F2, fill=(150, 150, 162), anchor='lm' if k == 0 else 'rm')
def strip(p, hold):
    im = base.copy(); d = ImageDraw.Draw(im)
    for k in (0, 1):
        sx, sy = p[1+2*k], p[2+2*k]; bits = p[5+k]; on = {'STICK': abs(sx)+abs(sy) > .08, 'Z': bits & 1, 'A': bits & 2, 'B': bits & 4, 'START': bits & 8}
        on = {n: bool(v) or hold.get((k, n), 0) > 0 for n, v in on.items()}
        for n in ('Z', 'A', 'B', 'START'):
            if on[n]: im.alpha_composite(pic[n.lower()], at(k))
        im.alpha_composite(pic['stick1' if on['STICK'] else 'stick0'], at(k, sx*13, -sy*13))
        for i, (n, what) in enumerate(ACT[k]):
            y = (70+i*42)*S; o = on[n]; c = (255, 226, 110) if o else (130, 130, 142); left = k == 0; x = (36 if left else W-36)*S; w = (64 if n in ('STICK', 'START') else 34)*S
            b = [x, y-15*S, x+w, y+15*S] if left else [x-w, y-15*S, x, y+15*S]; d.rounded_rectangle(b, 8*S, fill=c if o else (44, 44, 52)); d.text(((b[0]+b[2])/2, y), n, font=F2, fill=(20, 20, 26) if o else (170, 170, 180), anchor='mm')
            d.text((b[2]+12*S if left else b[0]-12*S, y), what, font=F3 if o else F1, fill=(255, 255, 255) if o else c, anchor='lm' if left else 'rm')
    return im.convert('RGB').resize((W, SH), Image.LANCZOS)
dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', pre+'.mkv', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); fr = []; n = 0; last = 0
def code(a): r = a[476, 20:640:40].astype(int).sum(-1) > 380; return sum(1 << (i-1) for i in range(1, 15) if r[i]) if r[0] and not r[15] else 0
import itertools
enc = None; hold = {}; first = None; ids = []
for n in itertools.count():
    raw = dec.stdout.read(640*480*3)
    if len(raw) < 640*480*3: break
    a = np.frombuffer(raw, np.uint8).reshape(480, 640, 3); k = code(a)
    if k in pad: last = k
    if not last: continue
    if first is None: first = n/60
    ids.append((n/60, last)); T = pad[last][0]
    if n/60-first < t0 or n/60-first > t0+length or n % 2: continue
    if enc is None:
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{GH+SH}', '-r', '30', '-i', '-']
        cmd += ['-ss', f'{n/60+off:.3f}', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', pre+'.raw', '-af', 'loudnorm=I=-16:TP=-1.5,aresample=48000', '-c:a', 'aac', '-b:a', '128k', '-shortest']
        enc = subprocess.Popen(cmd+['-c:v', 'libx264', '-preset', 'medium', '-crf', '27', '-maxrate', '3500k', '-bufsize', '7000k', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in (0, 1):
        for b, nm in enumerate(('Z', 'A', 'B', 'START')):       # a tap stays lit for a fifth of a second, or nobody would see it
            hold[i, nm] = 6 if pad[last][5+i] >> b & 1 and nm != 'Z' else max(0, hold.get((i, nm), 0)-1)
    im = Image.new('RGB', (W, GH+SH), BG); im.paste(Image.fromarray(a[:472, 6:634]).resize((W, GH), Image.LANCZOS), (0, 0)); im.paste(strip(pad[last], hold), (0, GH)); enc.stdin.write(im.tobytes())
if enc: enc.stdin.close(); enc.wait()
g = [pad[b][0]-pad[a][0] for (_, a), (_, b) in zip(ids, ids[1:]) if b != a]; print(f'picture starts {first:.2f} s in, {len(set(i for _, i in ids))} frames shown, game time {pad[ids[-1][1]][0]-pad[ids[0][1]][0]:.1f} s in {ids[-1][0]-ids[0][0]:.1f} s of film')
