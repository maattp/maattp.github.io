// Buildings whose finished shape (porch, steps, eaves, garage: everything) reaches over a street or its sidewalk.
// node porchroad.mjs [km from the centre, 3.5]    lists them    AT=x,z another centre        --fix   moves them back in data/buildings.json.gz (run again until nothing is left, then bake.mjs)
// --fix moves a building straight away from the street. Where a neighbour stands in the way it goes as far as it can and gets a shallow porch (np).
import { execFileSync } from 'node:child_process'; import fs from 'node:fs'; import zlib from 'node:zlib';
const [CX, CZ] = (process.env.AT || '0,0').split(',').map(Number), fix = process.argv.includes('--fix'), R = (+process.argv.slice(2).find(a => +a) || 3.5) * 1000, F = new URL('../../apps/hanover/data/buildings.json.gz', import.meta.url);
const JS = `(async()=>{const h=__h,u=new URL('src/',document.baseURI).href,[{house},{Buf},{SF},{roadAt}]=await Promise.all(['houses','city','field','roads'].map(m=>import(u+m+'.js')));const D=new Buf(60000),out=[],SW=new Map();let n=0,er=0;
{let q=0;for(const n of SF.walkN){for(let i=0;i<n-1;i++){const a=(q+i)*2,X=SF.walkX,s=[X[a],X[a+1],X[a+2],X[a+3],Math.max(SF.walkW[q+i],SF.walkW[q+i+1])/100],l=Math.ceil(Math.hypot(s[2]-s[0],s[3]-s[1])/6)+1,K=new Set();for(let k=0;k<=l;k++)for(const e of[-6,0,6])for(const f of[-6,0,6])K.add(Math.floor((s[0]+(s[2]-s[0])*k/l+e)/8)+','+Math.floor((s[1]+(s[3]-s[1])*k/l+f)/8));for(const k of K){let g=SW.get(k);if(!g)SW.set(k,g=[]);g.push(s)}}q+=n}}
const road=e=>e.c<6&&!e.br;
for(const b of h.C.list){if(Math.hypot(b.x-(${CX}),b.z-(${CZ}))>${R}||b.hand||b.i>=1e6)continue;n++;D.nv=D.ni=0;const H=b.k==='house';if(H){try{house(b,D,D,true)}catch(e){er++;continue}}else for(const w of b.W)for(let i=0;i<=16;i++)for(let j=0;j<=16;j++){const U=(i/16-.5)*w.w,V=(j/16-.5)*w.d;D.v([w.x+U*w.c-V*w.s,b.y||0,w.z+U*w.s+V*w.c],[0,1,0],0,0,0,0,[0,0,0])}
let need=0,st=0,sw=0,at=null;const seen=new Set();for(let i=0;i<D.nv;i++){const x=D.P[i*3],y=D.P[i*3+1],z=D.P[i*3+2],k=Math.round(x*5)+','+Math.round(z*5)+(y-b.gy<2.6?'a':'b');if(seen.has(k))continue;seen.add(k);const r=roadAt(x,z,road,6);if(!r)continue;const d=Math.abs(r.d),e=r.e,P=e.P,q=r.k*3,dx=P[q+3]-P[q],dz=P[q+5]-P[q+2],l=Math.hypot(dx,dz)||1,g=Math.sign(r.d)||1,nx=-dz/l*g,nz=dx/l*g;let w=0,c=0;if(d<e.w/2-.05){st=Math.max(st,e.w/2-d);w=e.w/2+.6-d}
if((!H||y-b.gy<2.6))for(const s of SW.get(Math.floor(x/8)+','+Math.floor(z/8))||[]){const ex=s[2]-s[0],ez=s[3]-s[1],t=((x-s[0])*ex+(z-s[1])*ez)/(ex*ex+ez*ez||1);if(t<0||t>1||Math.abs(ex*dx+ez*dz)<.8*l*Math.hypot(ex,ez))continue;const o=(x-s[0]-ex*t)*nx+(z-s[1]-ez*t)*nz;if(o>-6&&o<s[4]-.1){if(o>-s[4]){sw=Math.max(sw,s[4]-o);w=Math.max(w,s[4]+.15-o)}else if(d<e.w/2+.3)w=Math.max(w,s[4]+.15-o)}}
if(w>need){need=w;at=[nx,nz,h.R.names?.[e.name]||'',e.c]}}
if(at)out.push([b.i,b.k,b.era||'',+need.toFixed(2),+st.toFixed(2),+sw.toFixed(2),+at[0].toFixed(4),+at[1].toFixed(4),at[2],at[3],Math.round(b.x),Math.round(b.z)])}
return JSON.stringify({n,er,out})})()`;
const o = execFileSync('node', ['shot.mjs', '-'], { encoding: 'utf8', maxBuffer: 1e8, env: { ...process.env, W: 640, H: 360, MAX: 90000, JS, QS: 'raw=1', WAIT: 100, SAVE: '.porch.' + process.pid } }), f = '.porch.' + process.pid; if (!fs.existsSync(f)) { console.log(o.slice(0, 3000)); process.exit(1); }
const { n, er, out } = JSON.parse(fs.readFileSync(f, 'utf8')); fs.rmSync(f); out.sort((a, b) => b[4] - a[4] || b[3] - a[3]); console.log(`${n} buildings, ${er} errors, ${out.filter(a => a[4] > .05).length} over a street, ${out.filter(a => a[5] > .1).length} over a sidewalk`); for (const a of out.slice(0, +process.env.TOP || 25)) console.log(a.join(' ; '));
if (fix) {
  const B = JSON.parse(zlib.gunzipSync(fs.readFileSync(F))), box = (w, m = 0) => { const c = Math.cos(w[4] / 1e4), s = Math.sin(w[4] / 1e4); return { x: w[0] / 100, z: w[1] / 100, a: w[2] / 200 + m, b: w[3] / 200 + m, c, s }; };
  const hit = (p, q) => { const X = q.x - p.x, Z = q.z - p.z; for (const [c, s] of [[p.c, p.s], [-p.s, p.c], [q.c, q.s], [-q.s, q.c]]) { const r = o => o.a * Math.abs(o.c * c + o.s * s) + o.b * Math.abs(-o.s * c + o.c * s); if (Math.abs(X * c + Z * s) > r(p) + r(q)) return false; } return true; };
  let moved = 0, shallow = 0, stuck = 0; const alive = b => !(b[8] && b[8].gone);
  for (const [i, k, , need, st, , nx, nz] of out) {
    const b = B[i]; if (st < .05 && need < .3 || b[8]?.shops) continue; const near = B.map((o, j) => [o, j]).filter(([o, j]) => j !== i && alive(o) && Math.hypot(o[6][0][0] - b[6][0][0], o[6][0][1] - b[6][0][1]) < 6000).flatMap(([o]) => o[6].map(w => box(w)));
    const at = m => b[6].map(w => box([w[0] + nx * m * 100, w[1] + nz * m * 100, ...w.slice(2)], .4)), own = near.filter(q => !at(0).some(p => hit(p, q))); let m = 0; const want = Math.min(need, 7); while (m < want && !at(Math.min(want, m + .25)).some(p => own.some(q => hit(p, q)))) m = Math.min(want, m + .25);
    if (m < want - .05 && k === 'house') { while (b.length < 9) b.push({}); b[8] = b[8] || {}; if (!b[8].np) { b[8].np = 1; shallow++; } else stuck++; }
    if (m > .05) { const dx = Math.round(nx * m * 100), dz = Math.round(nz * m * 100); for (const w of b[6]) { w[0] += dx; w[1] += dz; } b[7] = b[7].map((v, j) => Array.isArray(v) ? v.map((q, e) => q + (e & 1 ? dz : dx)) : v + (j & 1 ? dz : dx)); moved++; }
  }
  fs.writeFileSync(F, zlib.gzipSync(JSON.stringify(B), { level: 9 })); console.log(`${moved} moved, ${shallow} got a shallow porch, ${stuck} still have no room`);
}
