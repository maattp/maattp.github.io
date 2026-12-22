// Frame rate readout (top right) and automatic resolution: steps down when the picture is what holds the frame rate back, steps back if that did not help.
import { Q, PHONE } from './core.js';
const TIER = PHONE ? [[.7, 1748 * 804], [.6, 1748 * 804], [.55, 1520 * 700], [.5, 1400 * 644], [.45, 1311 * 603]] : [[.67, 2560 * 1600], [.6, 2240 * 1400], [.54, 1920 * 1200], [.5, 1600 * 1000]];
export function makeMeter(post, resized) {
  const el = document.getElementById('fps'), jit = typeof WebAssembly !== 'undefined'; let n = 0, t0 = 0, cpu = 0, tier = 0, slow = 0, trial = 0, stop = Q.has('test') || Q.has('fixed'), skip = 6;
  const set = k => { tier = k; [post.scale, post.maxOut] = TIER[k]; resized(); skip = 2; };
  return (now, ms, lag) => {
    n++; cpu += ms; if (!t0) t0 = now; const d = now - t0; if (d < 1000) return; const f = n / d * 1000, c = cpu / n; n = 0; cpu = 0; t0 = now; if (document.hidden || d > 3000) return;
    el.textContent = `${Math.round(f)} fps · ${c.toFixed(0)} ms script · ${(lag || 0).toFixed(0)} ms delay · ${post.u.res.value.x}×${post.u.res.value.y}` + (jit ? '' : ' · Chrome’s JavaScript compiler is off'); el.classList.toggle('bad', f < 40);
    if (stop || !jit) return; if (skip > 0) { skip--; return; }
    if (trial) { if (f < trial * 1.08) { stop = true; set(tier - 1); } trial = 0; return; }
    slow = f < 52 ? slow + 1 : 0; if (slow >= 3 && tier < TIER.length - 1) { slow = 0; trial = f; set(tier + 1); }
  };
}
