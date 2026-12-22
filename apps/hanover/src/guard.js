// Watches that a phone really shows the picture. Seen once on a real iPhone (v17): the game ran at 58 fps behind an empty screen, then the picture came back by itself; cause unknown.
// Every two seconds a tiny copy of the canvas is looked at. Two empty ones in a row: the canvas is set up again, and what happened is kept for the speed test report.
import { PHONE, S } from './core.js';
const KEY = 'hanover-picture'; export const Guard = { log: [], blank: 0 };
const keep = s => { Guard.log.push(s); if (Guard.log.length > 6) Guard.log.shift(); try { localStorage.setItem(KEY, Guard.log.join(' | ')); } catch { /* private mode */ } };
export const last = () => { try { return localStorage.getItem(KEY) || ''; } catch { return ''; } };
export function makeGuard(renderer, P, again) {
  const dv = renderer.backend.device, cv = renderer.domElement, t0 = performance.now(), at = () => Math.round((performance.now() - t0) / 1000) + ' s'; let ne = 0, next = 0, since = 0, g = null;
  dv.addEventListener('uncapturederror', e => { if (ne++ < 3) keep(at() + ' ' + String(e.error?.message).slice(0, 220)); });
  dv.lost.then(i => { keep(at() + ' graphics lost: ' + i.reason + ' ' + String(i.message).slice(0, 160)); const b = document.createElement('button'); b.textContent = 'The graphics chip stopped the game. Tap to start again.'; b.style.cssText = 'position:fixed;inset:0;z-index:99;background:#0b0d0c;color:#fff;border:0;font:600 19px system-ui'; b.onclick = () => location.reload(); document.body.append(b); });
  // call straight after a frame, in the same turn: later the canvas is empty anyway
  return now => {
    if (!PHONE || !P.on || P.paused || now < next || Guard.blank > 5) return; next = now + 2000;
    if (!g) { const c = document.createElement('canvas'); c.width = 8; c.height = 4; g = c.getContext('2d', { willReadFrequently: true }); }
    let sum = 0; try { g.clearRect(0, 0, 8, 4); g.drawImage(cv, 0, 0, 8, 4); const d = g.getImageData(0, 0, 8, 4).data; for (let i = 0; i < d.length; i += 4) sum += d[i] + d[i + 1] + d[i + 2]; } catch { return; }
    if (sum > 0) { if (since) keep(at() + ' picture back after ' + Math.round((now - since) / 1000) + ' s'); since = 0; return; }
    if (!since) { since = now; next = now + 500; return; } Guard.blank++; keep(`${at()} empty picture ${cv.width}x${cv.height}, ${S.tod.toFixed(1)} h`); again();
  };
}
