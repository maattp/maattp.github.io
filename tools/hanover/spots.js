// What a picture costs at a few places, standing: JSF=spots.js node phonecost.mjs      compare two copies of the game with APP=, in turns
const h=__h,q=h.renderer.backend.device.queue;h.pause=true;h.free=true;h.renderer.setAnimationLoop(null);
const one=async()=>{const t=performance.now();let c=0;for(let i=0;i<8;i++){const u=performance.now();h.frame(u);c+=performance.now()-u;if(i%4===3)await q.onSubmittedWorkDone()}return[(performance.now()-t)/8,c/8]},avg=a=>a.reduce((x,y)=>x+y,0)/a.length,L=[];
for(const p of ['62,-33,2,-78,0,14','980,0,1.8,10,-3,15','5937,2125,1.8,10,-3,15','-600,-2500,6,200,2,15','-9700,1900,1.8,90,-3,15']){h.look(...p.split(',').map(Number));for(let i=0;i<30;i++)await one();const a=[];for(let i=0;i<60;i++)a.push(await one());a.sort((x,y)=>x[0]-y[0]);const m=a.slice(6,42);L.push(avg(m.map(x=>x[0])).toFixed(2)+' ('+avg(m.map(x=>x[1])).toFixed(2)+')')}
out('whole (script) ms: '+L.join(' | '));out('DONE');
