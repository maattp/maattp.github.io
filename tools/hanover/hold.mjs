// Runs a command with both browser places taken, so that timings are not disturbed: node hold.mjs command...    At most 5 minutes; the other agents wait meanwhile
import { spawn } from 'node:child_process'; import { slot } from './slot.mjs'; const N = +process.env.SLOTS || 2; for (let i = 0; i < N; i++) await slot();
const [c, ...a] = process.argv.slice(2), p = spawn(c, a, { stdio: 'inherit', env: { ...process.env, SLOTS: N + 1 } }), t = setTimeout(() => { console.log('five minutes are over'); p.kill(); }, 300000); p.on('exit', x => { clearTimeout(t); process.exit(x ?? 1); });
