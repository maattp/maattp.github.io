// Frame time at a laptop's real resolution, with each part switched off in turn: DPR=2 W=1728 H=1117 node perf.mjs [x,z,up,yaw,pitch,tod]
import { execFileSync } from 'node:child_process';
const at = process.argv[2] || '62,-33,2,-78,0,14', only = process.env.ONLY;
const js = `(async()=>{const h=__h,post=h.post,R=h.renderer,S=h.scene;h.look(${at});const w=ms=>new Promise(r=>setTimeout(r,ms));await w(5000);
const m=async(ms=1500)=>{await w(350);const f=h.frames,t=performance.now(),k=h.ft.length;await w(ms);const n=h.frames-f;return [+((performance.now()-t)/n).toFixed(1),+(h.ft.slice(-Math.min(n,150)).reduce((a,b)=>a+b,0)/Math.min(n,150)).toFixed(1)]};
const o={px:[post.u.out.value.x,post.u.out.value.y,post.u.res.value.x,post.u.res.value.y].join(' ')};o.base=await m(2500);
const names=[...new Set(S.children.map(c=>c.name).filter(Boolean))];for(const n of names){const L=S.children.filter(c=>c.name===n),s=L.map(c=>c.visible);L.forEach(c=>c.visible=false);o['no '+n]=await m();L.forEach((c,i)=>c.visible=s[i])}
const L=[];S.traverse(c=>{if(c.isLight&&c.castShadow)L.push(c)});L.forEach(c=>c.castShadow=false);await w(1500);o['no shadows']=await m();L.forEach(c=>c.castShadow=true);await w(1500);
const s0=post.scale;for(const s of [.5,.35]){post.scale=s;post.resize(innerWidth,innerHeight);o['scale '+s]=await m()}post.scale=s0;const m0=post.maxOut;post.maxOut=1600*900;post.resize(innerWidth,innerHeight);o['out 1600x900']=await m();post.maxOut=m0;post.resize(innerWidth,innerHeight);o.again=await m(2500);return JSON.stringify(o)})()`;
console.log(execFileSync('node', ['shot.mjs', '-'], { encoding: 'utf8', env: { W: 1728, H: 1117, DPR: 2, MAX: 110000, ...process.env, QS: 'test=1', JS: js } }));
