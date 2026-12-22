// Keeps errors of the graphics chip for the speed test report, and offers a new start when the chip has stopped the page.
const KEY = 'hanover-picture'; export const Guard = { log: [] };
const keep = s => { Guard.log.push(s); if (Guard.log.length > 6) Guard.log.shift(); try { localStorage.setItem(KEY, Guard.log.join(' | ')); } catch { /* private mode */ } };
export const last = () => { try { return localStorage.getItem(KEY) || ''; } catch { return ''; } };
export function makeGuard(renderer) {
  const dv = renderer.backend.device, t0 = performance.now(), at = () => Math.round((performance.now() - t0) / 1000) + ' s'; let ne = 0;
  dv.addEventListener('uncapturederror', e => { if (ne++ < 3) keep(at() + ' ' + String(e.error?.message).slice(0, 220)); });
  dv.lost.then(i => { keep(at() + ' graphics lost: ' + i.reason + ' ' + String(i.message).slice(0, 160)); const b = document.createElement('button'); b.textContent = 'The graphics chip stopped the game. Tap to start again.'; b.style.cssText = 'position:fixed;inset:0;z-index:99;background:#0b0d0c;color:#fff;border:0;font:600 19px system-ui'; b.onclick = () => location.reload(); document.body.append(b); });
}
