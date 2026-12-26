// The car radio: the live stream of 101.7 The One (CKNX-FM), whose transmitter stands on the tower near Formosa. It comes straight from the station's own server, and only while somebody sits in a car with the radio on.
// No media element: WebKit plays such a stream but hands the mixer silence, and on an iPhone the element's own volume cannot be set. So the MP3 frames are read here, decoded two and a half seconds at a time
// (by the browser, on its own thread) and laid end to end in the game's mixer.
import { Q } from './core.js';
const STREAM = 'https://blackburn-ais.leanstream.co/CKNXFM-MP3', KEY = 'hanover-radio', ABLE = !Q.has('test') || Q.has('radio');      // the tests do not call the station
// A piece is N frames, decoded with LEAD frames before it and TAIL after: a frame leans on the ones before it, and every decoder starts with a little silence of its own. As all pieces are cut alike, that shifts all of them by the same amount and the seams fit to the sample.
// N is a multiple of 49, so that a piece is a whole number of samples at 48 kHz too.
const N = 98, LEAD = 10, TAIL = 4;
export const Radio = { on: true, live: false, tries: 0, gaps: 0, pieces: 0, ahead: 0 }; try { Radio.on = localStorage.getItem(KEY) !== '0'; } catch { /* private mode */ }
const NONE = new Set(['canoe', 'tractor', 'harley', 'quad', 'sportquad', 'sxs', 'buggy']);
let g = null, lp = null, ctx = null, line = null, retry = 0, away = 0, told = false, seated = 0, tell = () => {};
export const say = f => { tell = f; };
export const has = c => ABLE && !!c && !c.plane && !NONE.has(c.h.n);
export function arm(A, out) { if (!ABLE || ctx === A) return; drop(); ctx = A; g = A.createGain(); g.gain.value = 0; lp = A.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 9000; lp.connect(g).connect(out); }
const lost = l => { if (line !== l) return; drop(); retry = performance.now() + Math.min(60, 4 * 2 ** Radio.tries++) * 1000; };
function drop() { const l = line; line = null; Radio.live = false; if (!l) return; l.stop.abort(); for (const s of l.src) { s.onended = null; s.stop(); s.disconnect(); } l.src.clear(); }
const RATE = [44100, 48000, 32000], KBIT = [[0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]];
// length of the layer 3 frame that begins at i, 0 if none does
function frame(b, i, l) { if (b[i] !== 255 || (b[i + 1] & 0xe6) !== 0xe2) return 0; const v = b[i + 1] >> 3 & 3, k = KBIT[v === 3 ? 0 : 1][b[i + 2] >> 4], r = RATE[b[i + 2] >> 2 & 3]; if (v === 1 || !k || !r) return 0; l.rate = r / (v === 3 ? 1 : v === 2 ? 2 : 4); l.spf = v === 3 ? 1152 : 576; return Math.floor(l.spf / 8 * k * 1000 / l.rate) + (b[i + 2] >> 1 & 1); }
async function tune() {
  const l = line = { stop: new AbortController(), src: new Set(), at: 0, rate: 0, spf: 0 }, A = ctx; let b = new Uint8Array(65536), n = 0, i = 0, F = [];      // F: where the frames in b begin
  try {
    const r = await fetch(STREAM, { signal: l.stop.signal, cache: 'no-store', credentials: 'omit' }); if (!r.ok) throw new Error('radio ' + r.status); const rd = r.body.getReader();
    for (;;) {
      const { done, value } = await rd.read(); if (line !== l) return; if (done) throw new Error('radio: end');
      if (n + value.length > b.length) { const o = new Uint8Array((n + value.length) * 2); o.set(b.subarray(0, n)); b = o; } b.set(value, n); n += value.length;
      while (i + 4 < n) { const k = frame(b, i, l); if (!k) { i++; if (F.length) F = []; continue; } if (i + k + 2 > n) break; if (b[i + k] !== 255) { i++; F = []; continue; } F.push(i); i += k; }
      while (F.length > LEAD + N + TAIL) {
        const a = await A.decodeAudioData(b.slice(F[0], F[LEAD + N + TAIL]).buffer); if (line !== l) return;
        const cut = F[N]; b.copyWithin(0, cut, n); n -= cut; i -= cut; F = F.slice(N).map(v => v - cut); lay(A, l, a);
      }
    }
  } catch (e) { lost(l); }
}
function lay(A, l, a) {
  const one = l.spf / l.rate, from = LEAD * one, len = N * one, s = A.createBufferSource(), t = A.currentTime; if (l.at > t + 25) return;      // far ahead of the clock: leave a piece out
  if (l.at < t + .02) { if (l.at) Radio.gaps++; l.at = Math.ceil((t + (l.at ? 1.5 : .15)) * A.sampleRate) / A.sampleRate; }
  s.buffer = a; s.connect(lp); s.start(l.at, from, len); l.at += len; l.src.add(s); s.onended = () => { l.src.delete(s); s.disconnect(); }; Radio.pieces++; Radio.ahead = l.at - t; Radio.tries = 0;
  if (!Radio.live) { Radio.live = true; if (!told) { told = true; tell('Radio: 101.7 The One'); } }
}
export function toggle() { Radio.on = !Radio.on; try { localStorage.setItem(KEY, Radio.on ? '1' : '0'); } catch { /* private mode */ } Radio.tries = retry = 0; told = Radio.on; tell(Radio.on ? 'Radio: 101.7 The One' : 'Radio off'); if (!Radio.on) drop(); }
// c: the car one sits in, as driver or passenger; inside: the eye is in the cabin
export function stepRadio(dt, c, inside) {
  if (!ctx) return; const want = Radio.on && has(c); seated = want ? seated + dt : 0;
  if (want) away = 0; else if (line && (away += dt) > 8) drop();      // getting out for a moment does not cost a new connection
  if (want && !line && seated > .9 && performance.now() > retry) tune();
  if (line || g.gain.value > 0) { g.gain.setTargetAtTime(want ? inside ? .5 : .36 : 0, ctx.currentTime, want ? .5 : .08); lp.frequency.setTargetAtTime(inside ? 14000 : 6500, ctx.currentTime, .2); }      // from behind the car it comes through the glass
}
let wait = 0; export function hush(v) { clearTimeout(wait); if (v) wait = setTimeout(drop, 20000); }      // paused: silent at once (audio.js), off the line after a while
if (ABLE) addEventListener('visibilitychange', () => { if (document.hidden) drop(); });
export const tap = () => lp;      // for the tests
