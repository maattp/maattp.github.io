// At most SLOTS (3) test browsers on this computer at once, over all worktrees: await slot() before starting one. The place is free again when the process ends, however it ends.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const D = path.join(os.tmpdir(), 'hanover-slots'), N = +process.env.SLOTS || 3, alive = p => { try { process.kill(p, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
export async function slot() {
  fs.mkdirSync(D, { recursive: true }); const t0 = Date.now(); for (let said = false; ; await new Promise(r => setTimeout(r, 700 + Math.random() * 600))) for (let i = 0; i < N; i++) {
    const f = path.join(D, i + ''); try { const p = +fs.readFileSync(f, 'utf8'); if (p && !alive(p)) fs.rmSync(f, { force: true }); } catch { /* free */ }
    try { fs.writeFileSync(f, process.pid + '', { flag: 'wx' }); process.on('exit', () => { try { if (+fs.readFileSync(f, 'utf8') === process.pid) fs.rmSync(f); } catch { /* gone */ } }); if (said) console.log('waited ' + Math.round((Date.now() - t0) / 1000) + ' s for a free browser place'); return; } catch (e) { if (e.code !== 'EEXIST') throw e; said = Date.now() - t0 > 3000; }
  }
}
