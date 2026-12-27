// A harness race in numbers: eight horses and sulkies, one mile, two laps. How strength is spent, the wind behind another sulky, a wide trip, breaking stride, and how the other drivers think.
// No imports and no clock of its own: tools/hanover/racesim.mjs runs a thousand of them. m: metres run on the line along the rail since the start (below 0 behind the starting gate), w: metres out from that line, v: metres a second over the ground.
export const MILE = 1609.34, LONG = 4.1, SIDE = 1.42, LANE = 1.75, LEN = 2.4, FIELD = 8;      // a horse with its sulky; how close two run abreast; from one path to the next; what a judge calls a length
export const rng = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, FREE = 11.2, EVEN = 13.45, POW = 2.0, WIND = .32;      // FREE: costs nothing; EVEN: used up exactly after two minutes; WIND: how much slower the air behind a sulky makes the work feel
export const post = i => .35 + i * 2.02;      // behind the gate
const cost = (h, v, dr) => { const x = Math.max(0, (v / h.a - WIND * dr - FREE) / (EVEN - FREE)); return x ** POW / 120; };
const top = h => h.a * (15.7 - 4.4 * (1 - Math.min(1, h.E / .16)) ** 2);
// how fast to go to let horse o on the inside by. If he is held up behind h himself, h drives on and clears him: each waiting for the other, they once came to a stand on the back stretch, and no result ever came
const wait = (h, o, d) => o.ahead === h && h.m > o.m ? 13.6 : Math.max(11.6, o.v - d);
// the speed that brings a horse to the wire with nothing left
function spend(h, rem) { let v = 13.5; if (h.E <= .01) return 11.3 * h.a; for (let i = 0; i < 9; i++) { const T = rem / v, x = (Math.max(.004, h.E - .015) * 120 / T) ** (1 / POW); v = v * .4 + .6 * h.a * (FREE + x * (EVEN - FREE) + WIND * h.dr); } return Math.min(v, top(h)); }
export class Race {
  constructor(track, start, seed, me = -1) {      // start: where on the oval the race begins; me: which horse the player drives
    const r = this.r = rng(seed * 7919 + 17); this.T = track; this.s0 = start; this.me = me; this.t = 0; this.out = []; this.split = []; this.log = []; this.done = false; this.tick = 0;
    const role = []; const idx = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [r() + (7 - i) * .055, i]).sort((a, b) => b[0] - a[0]).map(q => q[1]); idx.forEach((i, k) => { role[i] = k < 2 ? 'leave' : k < 4 ? 'tuck' : 'close'; }); role[idx[4]] = 'over'; if (r() < .5) role[idx[5]] = 'over2'; if (r() < .3) role[idx[2]] = 'leave';
    this.H = role.map((q, i) => ({ i, m: 0, w: post(i), v: 0, vw: 0, E: 1, a: 1 + (r() + r() + r() - 1.5) * .0105, role: q, want: post(i), go: 13, dr: 0, rough: 0, br: 0, brT: 0, brAt: r() < .028 ? r() * 170 : r() < .012 ? 700 + r() * 800 : -1, when: q === 'over' ? 790 + r() * 160 : q === 'over2' ? 960 + r() * 120 : 1190 + r() * 130, sprint: 1609 - 280 - r() * 170, fin: 0, ph: r(), ahead: null, gap: 99, len: 0, off: 0 }));
    if (me >= 0) { const p = this.H[me]; p.a = 1.0015; p.role = 'me'; p.brAt = -1; }
  }
  // what is in front in path w, and is that path free beside this horse
  look(h, w = h.w, half = SIDE * .86) { let g = 99, a = null; for (const o of this.H) if (o !== h && !o.gone) { const d = o.m - h.m; if (d > 0 && Math.abs(o.w - w) < half) { const q = d - LONG; if (q < g) { g = q; a = o; } } } h.gap = g; return a; }
  free(h, w, back = 1.2, front = .8) { for (const o of this.H) if (o !== h && !o.gone) { const d = o.m - h.m; if (d < LONG + front && d > -LONG - back - Math.max(0, o.v - h.v) * 1.4 && Math.min(Math.abs(o.w - w), Math.abs(o.want - w)) < SIDE && Math.abs(o.w - w) < Math.abs(h.w - w) + SIDE * .9) return false; } return true; }
  behind() { return [...this.H].sort((a, b) => b.m - a.m); }
  think(h) {
    const L = this.order[0], rem = MILE - h.m, lead = L === h; h.ahead = this.look(h); const gap = h.gap; let go = 13, w = h.want;
    const inside = () => { const t = h.w - LANE; if (h.w > .5 && this.free(h, Math.max(0, h.w < LANE * 1.5 ? 0 : t))) { w = h.w < LANE * 1.5 ? 0 : t; return true; } return false; };
    if (h.br > 0) { h.want = this.free(h, h.w + LANE, 3) && h.w < 4 ? h.w + LANE : h.w; return; }
    if (h.m < 270) {      // off the gate: some go, some look for a seat on the rail
      go = h.role === 'leave' ? 14.35 : h.role === 'tuck' ? 13.75 : 12.9; if (h.m > 6 && !inside() && h.w > .5) { if (h.role !== 'leave' || h.m > 190) { const o = this.H.filter(o => o !== h && o.w < h.w - .6 && Math.abs(o.m - h.m) < LONG + 1.5).sort((a, b) => b.m - a.m)[0]; if (o) go = Math.min(go, wait(h, o, .55)); } } }
    else if (rem > MILE - h.sprint) {
      if (lead && h.w < 1) { const o = this.order[1], side = o && o.w > .9 && h.m - o.m < LONG; go = (h.m < 800 ? 13.02 : h.m < 1100 ? 13.15 : 13.4) + (side ? .16 : 0) + h.ph * .22; }
      else if (h.w > .9 && !(h.role === 'over' || h.role === 'over2' || h.pulled) || h.w > .9 && h.m < h.when) { go = 13.2; if (!inside()) { const o = this.H.filter(o => o !== h && o.w < h.w - .6 && Math.abs(o.m - h.m) < LONG + 1.5).sort((a, b) => b.m - a.m)[0]; if (o) go = wait(h, o, .5); } }
      else { go = L.v + .45; if (h.w < .9 && h.m > h.when && h.E > (h.role === 'over' ? .36 : .40) && !lead && this.free(h, LANE, 2.5, 4)) { w = LANE; h.pulled = true; } if (h.w > .9) { go = L.v + (L.m - h.m > 3 ? .42 : -.02); if (h.E < .16) inside(); } } }
    else {      // the drive home
      go = spend(h, Math.max(20, rem)); h.pulled = true; const o = h.ahead; if (o && gap < 5 && go > o.v + .10) { const a = h.w + LANE, b = h.w - LANE; let best = null; for (const q of [a, b, h.w + LANE * 2]) { if (q < -.05 || q > 9 || !this.free(h, q, 1.4, 1)) continue; const s = this.look(h, q) ? h.gap : 60, c = Math.min(s, 30) - Math.abs(q - h.w) * 1.6 - q * .5; if (!best || c > best[0]) best = [c, q]; } h.gap = gap; if (best && best[0] > gap + .5) w = best[1]; }
      else if (h.w > .5 && gap > 12 && this.T.k(this.s0 + h.m) > .004) inside(); }
    h.want = Math.max(0, w); h.go = go;
  }
  // one step. I: what the player asks of his horse {thr, brk, steer}
  step(dt, I) {
    this.t += dt; this.order = this.behind(); if ((this.tick += dt) > .2) { this.tick = 0; for (const h of this.H) if (h.i !== this.me && !h.fin && !h.held) this.think(h); }
    for (const h of this.H) {
      if (h.held) continue; const k = this.T.k(this.s0 + h.m), o = this.look(h); let dr = 0; for (const q of this.H) if (q !== h) { const d = q.m - h.m - LONG, s = Math.abs(q.w - h.w); if (d > -.4 && d < 7 && s < 1.1) dr = Math.max(dr, (1 - Math.max(0, d - .8) / 6.2) * (1 - s / 1.1)); } h.dr += (dr - h.dr) * Math.min(1, dt * 3);
      let a = 0, vw = 0; const vt = top(h);
      if (h.fin) { const u = this.done ? this.t - this.end : 0, to = !this.done ? 12.6 : u < 5 ? 11 : u < 12 ? 8 : 5.6; a = clamp((to - h.v) * .5, -1.7, .6); vw = clamp((Math.max(h.w, .6 + (h.i % 3) * 1.6) - h.w) * .4, -.5, .5); if (h.i === this.me && I) vw = I.steer * 1.4; }
      else if (h.i === this.me && I) {
        const thr = h.br > 0 ? 0 : I.thr; a = thr * 1.75 * (1 - (h.v / vt) ** 7) - (1 - thr) * .30 * Math.max(h.v < 2 || I.brk > .1 ? 0 : -9, h.v - 11.9 * Math.min(1, .75 + h.E)) - I.brk * 2.9; if (h.v > vt) a = Math.min(a, -.6); vw = clamp(I.steer, -1, 1) * 1.75; if (!I.steer && h.w < .55) vw = -h.w * 1.2;
        // rough-gaited: pushed too hard, or a tired horse urged on
        const hard = thr > .8 ? Math.max(0, h.v / h.a - 14.7) * .42 : 0, spent = h.E < .05 && thr > .5 && h.v > 12.6 ? .20 : 0; h.rough = clamp(h.rough + (hard + spent > 0 ? hard + spent : -.38) * dt, 0, 1); if (h.rough >= 1 && !h.br) this.stride(h); }
      else { a = clamp((Math.min(h.go, vt) - h.v) * 1.1, -2.2, 1.15); vw = clamp((h.want - h.w) * 1.5, -1.5, 1.5); if (h.brAt >= 0 && h.m > h.brAt && !h.br) { h.brAt = -1; this.stride(h); } }
      if (h.br > 0) { const pull = h.i === this.me && I ? I.brk > .3 : true; h.brT += pull ? dt : dt * .22; if (h.i !== this.me || !I) a = clamp((10.4 - h.v) * .9, -2.4, .3); else if (!pull) a = clamp((10.2 - h.v) * .5, -1.4, 0); if (h.brT > 1.7 && (h.v < 11.3 || !pull)) { h.br = 0; h.rough = 0; this.log.push([this.t, h.i, 'back']); } }
      h.v = Math.max(0, h.v + a * dt); let cap = 99; if (o && h.gap < 9) { cap = o.v + (h.gap - .45) * 1.1; if (h.v > cap) h.v = Math.max(cap, h.v - 5 * dt, o.v - 1.5); if (h.gap < .05) h.v = Math.min(h.v, o.v - .2); }
      h.vw += (vw - h.vw) * Math.min(1, dt * 5); let w = h.w + h.vw * dt; for (const q of this.H) if (q !== h) { const d = q.m - h.m; if (Math.abs(d) < LONG && Math.abs(q.w - w) < SIDE) { const s = Math.abs(q.w - h.w) < .01 ? (h.i < q.i ? -1 : 1) : Math.sign(h.w - q.w), to = q.w + s * SIDE; if (Math.abs(h.w - q.w) >= SIDE - .02) { w = to; h.vw *= .2; h.touch = this.t; } else w = h.w + clamp(to - h.w, -.9 * dt, .9 * dt); } } h.w = clamp(w, -.12, this.T.width(this.s0 + h.m) - 1.2);
      const ds = h.v * dt / (1 + k * h.w), m0 = h.m; h.m += ds; h.off += h.v * dt - ds; h.run = h.v * dt; if (!h.fin) h.E = clamp(h.E - (h.br > 0 ? .3 : 1) * cost(h, h.v, h.dr) * dt + (h.v < 10.8 ? .0016 * dt : 0), 0, 1);
      if (!h.fin && h.m >= MILE) { h.fin = this.t - (h.m - MILE) / Math.max(1, ds / dt); this.out.push(h); this.out.sort((a, b) => a.fin - b.fin); if (this.out.length === this.H.length) { this.done = true; this.end = this.t; } } }
    const f = this.order[0]; while (this.split.length < 4) { const q = MILE * (this.split.length + 1) / 4, M = Math.max(...this.H.map(h => h.m)); if (M < q) break; this.split.push(this.split.length === 3 ? this.out[0].fin : this.t - (M - q) / Math.max(1, f.v)); }
  }
  stride(h) { h.br = 1; h.brT = 0; h.rough = 1; h.broke = (h.broke || 0) + 1; this.log.push([this.t, h.i, 'break']); }
  // off the gate at speed v
  begin(v) { this.t = 0; for (const h of this.H) { h.m = 0; h.v = v; h.w = post(h.i); h.want = h.w; h.held = false; } }
}
export const clock = s => { const m = Math.floor(s / 60), q = s - m * 60, f = Math.floor(q * 5) ; return `${m ? m + ':' : ':'}${m ? String(Math.floor(q)).padStart(2, '0') : Math.floor(q)}.${f % 5}`; };      // fifths of a second, as everywhere in the sport
