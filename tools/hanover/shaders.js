// How long Apple's compiler needs for every shader, one after another: KEEP=1 JSF=shaders.js MAX=100000 node phonecost.mjs
const dv=__h.renderer.backend.device,R=[],t00=performance.now();__h.renderer.setAnimationLoop(null);await dv.queue.onSubmittedWorkDone();const seen=new Set();
for(const {c,d} of [...__T]){const re=s=>s&&{...s,module:dv.createShaderModule({code:__salt(__code.get(s.module))})},key=(__code.get(d.vertex?.module)||'')+(__code.get(d.fragment?.module)||'')+(__code.get(d.compute?.module)||'');if(seen.has(key))continue;seen.add(key);const t=performance.now();
try{await dv[c?'createComputePipelineAsync':'createRenderPipelineAsync']({...d,vertex:re(d.vertex),fragment:re(d.fragment),compute:re(d.compute)});}catch(e){out('failed '+d.label+' '+e.message)}
R.push([performance.now()-t,d.label||'',key]);if(performance.now()-t00>70000){out('stopped early');break}}
out(R.length+' shaders of '+__T.length+', '+(R.reduce((a,r)=>a+r[0],0)/1000).toFixed(1)+' s in all');R.sort((a,b)=>b[0]-a[0]);
for(const [ms,n,k] of R.slice(0,22))out(ms.toFixed(0)+' ms '+(k.length/1024).toFixed(0)+'k loops '+(k.match(/for \(/g)||[]).length+' '+n);out('median '+R[R.length>>1][0].toFixed(0)+' ms');R.slice(0,4).forEach(r=>out('@@SRC '+r[1]+'\n'+r[2]+'\n@@END'));
