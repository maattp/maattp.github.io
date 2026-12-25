// Builds the town, its roads and its poles with the game's own code and saves them ready to load: node bake.mjs           writes apps/hanover/data/town.bin and data/land/ (two minutes)
// node bake.mjs --check   builds them again and fails if the saved files differ: run it after changing plots, houses, yards, roads, poles or the survey data
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto'; import { execFileSync } from 'node:child_process';
const D = '../../apps/hanover/data/', check = process.argv.includes('--check'), tmp = '.town.' + process.pid + '.b64', sum = x => crypto.createHash('sha256').update(x).digest('hex').slice(0, 16), MB = n => (n / 1e6).toFixed(1) + ' MB';
const text = `const b64=b=>{let s='';for(let i=0;i<b.length;i+=0x6000)s+=btoa(String.fromCharCode.apply(null,b.subarray(i,i+0x6000)));return s}`;
const run = (what, js) => { try { console.log(execFileSync('node', ['shot.mjs', '-'], { encoding: 'utf8', env: { ...process.env, QS: 'bake=' + what, JS: `(()=>{const b=__h.bake;if(!b)return '';${text};return ${js}})()`, SAVE: tmp, MAX: '100000' } }).trim()); return fs.readFileSync(tmp, 'utf8'); } finally { fs.rmSync(tmp, { force: true }); } };
const old = f => fs.existsSync(f) ? fs.readFileSync(f) : Buffer.alloc(0), wrong = [];
{
  const out = D + 'town.bin', b = Buffer.from(run('1', 'b64(b)'), 'base64'); if (b.length < 1e6) throw new Error('nothing was built'); const n = b.readUInt32LE(0), h = JSON.parse(b.subarray(4, 4 + n)), mb = l => MB(l.reduce((a, e) => a + e.n, 0));
  console.log(`town ${MB(b.length)} ${sum(b)}: ${h.far.length} distant meshes ${mb(h.far)}, ${h.rec.length} squares of ${h.rec.reduce((a, r) => a + r.c, 0)} buildings ${mb(h.rec)}, boxes ${MB(h.solids[1])}, extras ${MB(h.extras[1])}`);
  if (!check) fs.writeFileSync(out, b); else if (!old(out).equals(b)) wrong.push('town.bin');
}
if (!wrong.length) {      // the roads are laid between the houses of the town just written
  const F = JSON.parse(run('land', 'JSON.stringify(b.map(([n,a])=>[n,b64(a)]))')).map(([n, s]) => [n, Buffer.from(s, 'base64')]), dir = D + 'land/', h = JSON.parse(F[0][1]), S = {}; for (const p of h.packs) for (const [s, nv, ni] of p[7]) { const e = S[s] ||= [0, 0]; e[0] += nv; e[1] += ni; }
  console.log(`land ${MB(F.reduce((a, f) => a + f[1].length, 0))} in ${F.length} files: ${h.packs.length} packs, ${MB(F.find(f => f[0] === 'far.bin')[1].length)} seen from afar, field maps ${MB(F.find(f => f[0] === 'fields.bin')[1].length)}, largest region ${MB(Math.max(...F.filter(f => /_/.test(f[0])).map(f => f[1].length)))}; vertices and indices ${JSON.stringify(S)}`);
  const have = fs.existsSync(dir) ? fs.readdirSync(dir) : [], names = F.map(f => f[0]);
  if (check) { for (const [n, b] of F) if (!old(dir + n).equals(b)) wrong.push('land/' + n); for (const n of have) if (!names.includes(n)) wrong.push('land/' + n); } else { fs.mkdirSync(dir, { recursive: true }); for (const n of have) if (!names.includes(n)) fs.rmSync(path.join(dir, n)); for (const [n, b] of F) fs.writeFileSync(dir + n, b); }
}
if (check && !wrong.length) {      // a phone must find the same poles, signs and stones: a place whose dice fall differently there makes it refuse the baked map
  let o; try { o = (await import('child_process')).execFileSync('node', ['shot.mjs', '-'], { env: { ...process.env, QS: 'phone=1', W: '874', H: '402', DPR: '1', MAX: '90000', JS: '__h.errors.length' }, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }); } catch (e) { o = 'FAILED ' + e.stdout + e.stderr; }
  if (!/boot ok/.test(o) || /FAILED|out of date/.test(o)) wrong.push('the start as a phone: ' + o.slice(0, 300));
}
if (check) { if (wrong.length) { console.error('OUT OF DATE: ' + wrong.slice(0, 8).join(', ') + ': not what the code builds now. Run node bake.mjs'); process.exitCode = 1; } else console.log('up to date'); }
