// At most SLOTS (2) test browsers on this computer at once, over all worktrees, first come first served: await slot() before starting one. The place is free again when the process ends, however it ends.
// Taking more places than two is for measurements that cannot wait: SLOTS=3 node ...
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const D = path.join(os.tmpdir(), 'hanover-slots'), L = path.join(os.tmpdir(), 'hanover-line'), N = +process.env.SLOTS || 2, alive = p => { try { process.kill(p, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
// browser profiles (180 MB each) that runs cut short have left behind: any that has not been touched for half an hour. Only folders these tools make
const sweep = () => { for (const f of fs.readdirSync(os.tmpdir())) if (/^(h[a-z]{2}|still)-[A-Za-z0-9]{6}$/.test(f)) { const q = path.join(os.tmpdir(), f); try { if (fs.existsSync(path.join(q, 'Local State')) && Date.now() - Math.max(fs.statSync(q).mtimeMs, fs.statSync(path.join(q, 'Local State')).mtimeMs) > 18e5) fs.rmSync(q, { recursive: true, force: true }); } catch { /* somebody else was quicker */ } } };
export async function slot() {
  sweep();
  fs.mkdirSync(D, { recursive: true }); fs.mkdirSync(L, { recursive: true }); const t0 = Date.now(), me = path.join(L, t0 + '-' + process.pid), gone = f => { try { fs.rmSync(f, { force: true }); } catch { /* gone */ } }; fs.writeFileSync(me, ''); process.on('exit', () => gone(me));
  for (; ; await new Promise(r => setTimeout(r, 400 + Math.random() * 300))) {
    const line = fs.readdirSync(L).sort().filter(f => { const ok = alive(+f.split('-')[1]); if (!ok) gone(path.join(L, f)); return ok; }); if (N < 3 && line[0] !== path.basename(me)) continue;      // somebody was here before
    for (let i = 0; i < N; i++) {
      const f = path.join(D, i + ''); try { const p = +fs.readFileSync(f, 'utf8'); if (p && !alive(p)) gone(f); } catch { /* free */ }
      try { fs.writeFileSync(f, process.pid + '', { flag: 'wx' }); process.on('exit', () => { try { if (+fs.readFileSync(f, 'utf8') === process.pid) fs.rmSync(f); } catch { /* gone */ } }); gone(me); if (Date.now() - t0 > 3000) console.log('waited ' + Math.round((Date.now() - t0) / 1000) + ' s for a free browser place'); return; } catch (e) { if (e.code !== 'EEXIST') throw e; }
    }
  }
}
