// A standard-mapping controller (Backbone, Xbox, PlayStation), read once a frame. Safari only shows a pad after its first button press, so it may appear or vanish at any time.
import { clamp } from './core.js';
export const BTN = { A: 0, B: 1, X: 2, Y: 3, LB: 4, RB: 5, LT: 6, RT: 7, VIEW: 8, MENU: 9, L3: 10, R3: 11, UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15 };
export const G = { on: false, index: -1, lx: 0, ly: 0, rx: 0, ry: 0, lt: 0, rt: 0, held: [], since: [], down: new Set() };
const stick = (x, y) => { const l = Math.hypot(x, y), k = l < .13 ? 0 : clamp((l - .13) / .82, 0, 1) / l; return [x * k, y * k]; }, trig = b => { const v = b ? b.value || +b.pressed : 0; return v < .04 ? 0 : clamp((v - .04) / .92, 0, 1); };
export const curve = (v, p) => Math.sign(v) * Math.abs(v) ** p;
export const held = k => !!G.held[BTN[k]], down = k => G.down.has(BTN[k]), long = (k, s, now) => held(k) && now - G.since[BTN[k]] > s * 1000;
const clear = () => { G.lx = G.ly = G.rx = G.ry = G.lt = G.rt = 0; G.held = []; G.down.clear(); };
// returns 'used' when a hand is on it, 'lost' on the frame it is unplugged
export function poll(now) {
  let g = null; for (const q of navigator.getGamepads?.() || []) if (q && q.connected !== false && (q.mapping === 'standard' || q.buttons.length >= 16)) { if (!g || q.index === G.index || g.index !== G.index && q.buttons.some(b => b.pressed)) g = q; }
  if (!g) { const was = G.on; G.on = false; G.index = -1; clear(); return was ? 'lost' : ''; }
  G.on = true; G.index = g.index; G.down.clear(); const a = g.axes; [G.lx, G.ly] = stick(a[0] || 0, a[1] || 0); [G.rx, G.ry] = stick(a[2] || 0, a[3] || 0); G.lt = trig(g.buttons[6]); G.rt = trig(g.buttons[7]);
  g.buttons.forEach((b, i) => { const p = b.pressed || b.value > .5; if (p && !G.held[i]) { G.down.add(i); G.since[i] = now; } G.held[i] = p; });
  return G.down.size || Math.hypot(G.lx, G.ly) > .3 || Math.hypot(G.rx, G.ry) > .3 || G.lt > .2 || G.rt > .2 ? 'used' : '';
}
