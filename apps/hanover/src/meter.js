// Frame rate readout (top right) and, with quality on Auto, the steps down its ladder: one down when frames are slow, back up if that did not help.
import { Q } from './core.js';
import { QL, LADDER, rung } from './quality.js';
export function makeMeter(post, resized) {
  const el = document.getElementById('fps'), jit = typeof WebAssembly !== 'undefined'; let n = 0, t0 = 0, cpu = 0, slow = 0, since = 0, trial = 0, stop = Q.has('test') || Q.has('fixed'), skip = 6;
  QL.changed = () => { post.scale = QL.scale; post.maxOut = QL.out; resized(); skip = 2; }; QL.again = () => { stop = false; slow = trial = 0; };
  return (now, ms, lag) => {
    n++; cpu += ms; if (!t0) t0 = now; const d = now - t0; if (d < 1000) return; const f = n / d * 1000, c = cpu / n; n = 0; cpu = 0; t0 = now; if (document.hidden || d > 3000) return;
    el.textContent = `${Math.round(f)} fps · ${c.toFixed(0)} ms script · ${(lag || 0).toFixed(0)} ms delay · ${post.u.res.value.x}×${post.u.res.value.y}` + (jit ? '' : ' · Chrome’s JavaScript compiler is off'); el.classList.toggle('bad', f < 40);
    if (stop || QL.want !== 'auto') return; if (skip > 0) { skip--; return; }
    if (trial) { if (f < trial * 1.05 && ++since > 1) { stop = true; rung(QL.rung - since); } else if (f >= trial * 1.05) since = 0; trial = 0; return; }
    slow = f < 52 ? slow + 1 : 0; if (slow >= 3 && QL.rung < LADDER.length - 1) { slow = 0; trial = f; rung(QL.rung + 1); }
  };
}
