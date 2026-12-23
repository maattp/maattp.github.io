// Frame rate readout (top right) and, with quality on Auto, the steps down its ladder: one down when frames are slow, back up if that did not help.
import { Q } from './core.js';
import { QL, rung, down } from './quality.js';
// How the game really ran, for the speed test report: a row for every 20 s of play, the last 15 minutes
export const Past = { rows: [], held: false, text: () => Past.rows.map(r => `${r.at} ${Math.round(r.f / r.n)} fps (low ${Math.round(r.low)}, longest ${Math.round(r.gap)} ms, late ${r.late}) script ${(r.c / r.n).toFixed(1)} delay ${Math.round(r.lag / r.n)} ${r.level} ${r.res}`).join('\n') };
export function makeMeter(post, resized) {
  const born = performance.now(); let before = 0, gap = 0, late = 0, row = null; const note = (f, c, lag) => { const s = Math.round((performance.now() - born) / 1000), level = QL.level + (QL.cap || QL.half ? ' at 30' : ''), res = post.u.res.value.x + 'x' + post.u.res.value.y; if (!row || row.n >= 20 || row.level !== level || row.res !== res) { Past.rows.push(row = { at: `${s / 60 | 0}:${String(s % 60).padStart(2, '0')}`, n: 0, f: 0, low: 999, gap: 0, late: 0, c: 0, lag: 0, level, res }); if (Past.rows.length > 45) Past.rows.shift(); } row.n++; row.f += f; row.c += c; row.lag += lag; row.low = Math.min(row.low, f); row.gap = Math.max(row.gap, gap); row.late += late; };
  const el = document.getElementById('fps'), jit = typeof WebAssembly !== 'undefined'; let n = 0, t0 = 0, cpu = 0, slow = 0, since = 0, trial = 0, steps = [], stop = Q.has('test') || Q.has('fixed'), skip = 6;
  QL.changed = () => { post.scale = QL.scale; post.maxOut = QL.out; resized(); skip = 2; }; QL.again = () => { stop = false; slow = trial = since = 0; steps = []; };
  return (now, ms, lag) => {
    if (Past.held) { before = t0 = n = cpu = 0; row = null; return; } if (before && now - before < 3000) { gap = Math.max(gap, now - before); if (now - before > (QL.cap || QL.half ? 45 : 25)) late++; } before = now;
    n++; cpu += ms; if (!t0) t0 = now; const d = now - t0; if (d < 1000) return; const f = n / d * 1000, c = cpu / n; n = 0; cpu = 0; t0 = now; if (document.hidden || d > 3000) { gap = late = 0; return; } note(f, c, lag || 0); gap = late = 0;
    el.textContent = `${Math.round(f)} fps · ${c.toFixed(0)} ms script · ${(lag || 0).toFixed(0)} ms delay · ${post.u.res.value.x}×${post.u.res.value.y}` + (jit ? '' : ' · Chrome’s JavaScript compiler is off'); el.classList.toggle('bad', f < (QL.cap || QL.half ? 24 : 40));
    if (stop || QL.want !== 'auto') return; if (skip > 0) { skip--; return; }
    const slowed = QL.cap || QL.half; if (trial && slowed) trial = 0; if (trial) { if (f < trial * 1.05 && ++since > 1) { stop = true; rung(...steps[steps.length - since]); } else if (f >= trial * 1.05) since = 0; trial = 0; return; }
    slow = f < (slowed ? 26 : 52) ? slow + 1 : 0; if (slow >= 3) { slow = 0; const at = [QL.rung, QL.sharp]; if (down(c > 700 / f)) { trial = f; steps.push(at); } else stop = true; }
  };
}
