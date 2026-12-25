// node herdsites.mjs [FILE]: finds the places of the animals in the running game (herdsites.js) and writes apps/hanover/src/herdplaces.js. FILE: use the answer of an earlier run
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawnSync } from 'node:child_process';
const here = import.meta.dirname, out = here + '/../../apps/hanover/src/herdplaces.js'; let f = process.argv[2]; if (!f) { f = path.join(os.tmpdir(), 'herdsites-' + process.pid + '.json'); const r = spawnSync('node', ['shot.mjs', '-'], { cwd: here, stdio: 'inherit', env: { ...process.env, SAVE: f, MAX: '280000', JS: fs.readFileSync(here + '/herdsites.js', 'utf8') } }); if (r.status) process.exit(1); }
const D = JSON.parse(fs.readFileSync(f, 'utf8')), h = (x, z) => { const s = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453; return s - Math.floor(s); };
// what is kept there follows from the size of the barn, a little by chance: d dairy herd, b beef cattle, c beef cows with calves, h horses, s sheep
const kind = p => { const r = h(p.x, p.z), big = p.A > 300; return r < (big ? .44 : .20) ? 'd' : r < (big ? .64 : .46) ? 'b' : r < (big ? .86 : .74) ? 'c' : r < (big ? .95 : .91) ? 'h' : h(p.z, p.x) < .5 ? 's' : big ? 'd' : 'b'; }, n = (k, p) => Math.round(Math.min(p.area / { d: 330, b: 360, c: 380, h: 1300, s: 260 }[k], { d: 22, b: 20, c: 20, h: 6, s: 22 }[k]));
const L = D.out.map(p => { const k = kind(p); return [k, p.x, p.z, p.a, p.hw, p.hd, Math.max(3, n(k, p))]; });
fs.writeFileSync(out, `// Where animals are kept and where wild ones may be met. Written by tools/hanover/herdsites.mjs: do not edit by hand
// kind (d dairy, b beef, c cows with calves, h horses, s sheep), middle x z, angle, half width, half depth, how many
export const PADDOCKS = ${JSON.stringify(L)};
// deer, turkeys, foxes: x, z and a place in the wood they run for. geese: on the bank, and on the water. ducks: on the water. hogs: a burrow. cross: from one side of a road to the other
export const WILD = ${JSON.stringify(D.W)};
`); if (!process.argv[2]) fs.rmSync(f); console.log(L.length, 'paddocks', JSON.stringify(L.reduce((o, l) => { o[l[0]] = (o[l[0]] || 0) + 1; return o; }, {})), Object.entries(D.W).map(([k, v]) => k + ' ' + v.length).join(', '), fs.statSync(out).size, 'bytes');
