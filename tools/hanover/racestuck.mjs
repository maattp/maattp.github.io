// Does every harness race come to its end, also with a player in it? The result waits for all eight.  node racestuck.mjs [races]      exit 0 = yes
import { Race, MILE } from '../../apps/hanover/src/racesim.js';
const N = +process.argv[2] || 240, half = 804.67, turn = Math.PI * 65, str = (half - 2 * turn) / 2, T = { L: half, k: s => { s = (s % half + half) % half; return s < str || s >= str + turn && s < 2 * str + turn ? 0 : 1 / 65; }, width: () => 17 };
const today = Math.floor(Date.now() / 864e5); let late = 0, worst = 0; const ex = [];
for (let n = 0; n < N; n++) {
  const seed = today * 8 + n % 4 + 8 * (n >> 2), me = n % 3 ? [1, 4, 2, 5, 3, 0][seed % 6] : -1, R = new Race(T, 100, seed, me); R.begin(15.6); const I = { thr: 0, brk: 0, steer: 0 };
  while (!R.done && R.t < 300) { if (me >= 0) { const h = R.H[me], l = h.m > 1180, to = l ? 14.6 : h.m < 150 ? 13.6 : 13.25; I.thr = h.br < 1 && h.v < to && h.rough < .4 && !h.fin ? 1 : 0; I.brk = h.br > 0 || h.v > to + .8 ? 1 : 0; I.steer = h.fin ? 0 : l ? (h.w < 2.6 ? 1 : 0) : h.w > .6 ? -1 : 0; } R.step(1 / 60, I); }
  const gap = (R.done ? R.end : 300) - (R.out[0]?.fin || 0); worst = Math.max(worst, gap); if (gap > 30) { late++; if (ex.length < 4) ex.push([seed, 'me ' + me, 'done ' + R.done, +R.t.toFixed(0), ...R.H.filter(h => !h.fin || h.fin - R.out[0].fin > 30).map(h => `horse ${h.i} ${h.role} m ${h.m.toFixed(0)} w ${h.w.toFixed(2)} want ${h.want.toFixed(2)} v ${h.v.toFixed(2)} go ${h.go.toFixed(1)} E ${h.E.toFixed(2)} br ${h.br} brT ${h.brT.toFixed(1)} gap ${h.gap.toFixed(2)} ahead ${h.ahead?.i}`)].join(' | ')); }
}
console.log(`${N} races, ${late} where the last comes more than 30 s after the first, longest ${worst.toFixed(1)} s`); for (const e of ex) console.log(e); process.exit(late ? 1 : 0);
