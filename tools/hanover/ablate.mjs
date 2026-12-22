// What each part costs on the GPU, by switching it off every other block of frames: node ablate.mjs [query]   PLACES=downtown,forest,air
import { execFileSync } from 'node:child_process';
const js = `(async()=>{const h=__h,q=h.renderer.backend.device.queue,R=h.renderer,S=h.scene,post=h.post,out=[];R.setAnimationLoop(null);let t=performance.now();const fr=async()=>{h.frame(t+=16.7);const b=performance.now();await q.onSubmittedWorkDone();return performance.now()-b},lo=v=>{v.sort((a,b)=>a-b);return v.slice(0,v.length>>1).reduce((a,b)=>a+b,0)/(v.length>>1)};
const ab=async(off,on)=>{const A=[],B=[];for(let k=0;k<7;k++){on();await fr();for(let i=0;i<4;i++)A.push(await fr());off();await fr();for(let i=0;i<4;i++)B.push(await fr())}on();return [lo(A),lo(A)-lo(B)]};
const P={downtown:[62,-33,2,-78,0,14],forest:[-2600,900,3,60,0,14],air:[0,600,300,0,-20,14],strip:[1700,-420,2,0,0,14]};
for(const n of '${process.env.PLACES || 'downtown,forest'}'.split(',')){h.look(...P[n]);for(let i=0;i<50;i++)await fr();const r=[];const add=(k,[a,d])=>r.push([k,a,d]);
for(const nm of ['terrain','roads','city','shops','props','trees','grass','crops','water']){const L=S.children.filter(c=>c.name===nm);if(!L.length)continue;const orig=L.map(o=>o.layers.mask);add(nm,await ab(()=>L.forEach(o=>o.traverse(c=>{c.__m??=c.layers.mask;c.layers.mask=0})),()=>L.forEach(o=>o.traverse(c=>{if(c.__m!=null)c.layers.mask=c.__m}))))}
const ub=h.csm.updateBefore;add('shadow maps',await ab(()=>{h.csm.updateBefore=function(f){ub.call(this,f);for(const l of this.lights)l.shadow.needsUpdate=false}},()=>{h.csm.updateBefore=ub}));
const rr=R.render;add('whole scene',await ab(()=>{R.render=function(s,c){if(s===S)return;return rr.call(this,s,c)}},()=>{R.render=rr}));
for(const k in post.quads){const o=post.quads[k],f=o.render;add(k,await ab(()=>{o.render=()=>{}},()=>{o.render=f}))}
out.push(n+' total '+lo(r.map(x=>x[1])).toFixed(1)+': '+r.map(x=>x[0]+' '+x[2].toFixed(1)).join(', '))}return out.join(' | ')})()`;
console.log(execFileSync('node', ['shot.mjs', '-'], { encoding: 'utf8', env: { W: 874, H: 402, DPR: 3, MAX: 95000, ...process.env, QS: 'x=1' + (process.argv[2] || ''), JS: js } }).replace(/ \| /g, '\n'));
