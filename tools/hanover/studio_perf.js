// Ten cars close up, for before and after: node studio.mjs - "$(cat studio_perf.js)"   gives the time of a picture, of drawCars() (steps of 2.5 us), draw calls, triangles in the last picture and in each level of detail
const N='model3 civic f150 sedan10 corolla suvgen tucson minivan pickup90 q7'.split(' ');ST.clear();for(let i=0;i<N.length;i++)await ST.car(N[i],0x7a0d10,(i%2)*3.4-1.7,-(i>>1)*7);for(const c of ST.cars)c.v.copy(c.f).multiplyScalar(14);
const q=ST.r.backend.device.queue,cpu=[],gpu=[],phys=[];const {Cars,cam,r}=ST;const med=a=>{a=[...a].sort((x,y)=>x-y);return a[a.length>>1]};
for(let i=0;i<46;i++){let t=performance.now();ST.tick({thr:.2,brk:0,steer:0});phys.push(performance.now()-t);ST.view(ST.cars[4],35,9,2.1);t=performance.now();for(let k=0;k<40;k++)Cars.drawCars(cam);cpu.push((performance.now()-t)/40);await q.onSubmittedWorkDone();t=performance.now();await ST.draw();await q.onSubmittedWorkDone();gpu.push(performance.now()-t)}
r.info.reset?.();await ST.draw();const inf={calls:r.info.render.drawCalls,tris:r.info.render.triangles};
const lod=N.map(n=>{const m=Cars.M.get(n);return n+' '+m.lods.slice(0,3).map(L=>L.mesh.reduce((s,o)=>s+o.geometry.drawRange.count/3,0)).join('/')});
return JSON.stringify({frame_ms:med(gpu.slice(10)).toFixed(1),drawCars_us:(med(cpu.slice(10))*1000).toFixed(1),...inf,lod});
