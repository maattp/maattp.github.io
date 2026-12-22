// Safari builds the shaders of one page one after another, half a second and more each. What a worker's own device builds goes into the same store of finished shaders, and workers build side by side:
// so workers build them first (same text, same layouts), and the game's own call then takes a few milliseconds. Only used when a shader turns out not to be in the store: a first start after an update.
const WORK = `let d=null;const lays=new Map(),lay=e=>{const k=JSON.stringify(e);let l=lays.get(k);if(!l)lays.set(k,l=d.createBindGroupLayout({entries:e}));return l};
onmessage=async m=>{const {feat,lim,job}=m.data;try{if(!d){const a=await navigator.gpu.requestAdapter({powerPreference:'high-performance'});d=await a.requestDevice({requiredFeatures:feat.filter(x=>a.features.has(x)),requiredLimits:lim})}
const mod=s=>s&&{...s,module:d.createShaderModule({code:s.module})},layout=d.createPipelineLayout({bindGroupLayouts:job.layout.map(lay)});
if(job.compute)await d.createComputePipelineAsync({layout,compute:mod(job.compute)});else await d.createRenderPipelineAsync({...job,layout,vertex:mod(job.vertex),fragment:mod(job.fragment)});postMessage('')}catch(e){postMessage(String(e.message||e).slice(0,200))}}`;
export const Helpers = { n: 0, jobs: 0, bad: 0, why: '', start() {}, stop() {} };
export function makeHelpers(dv, want) {
  const text = new WeakMap(), groups = new WeakMap(), lays = new WeakMap(), own = {}, idle = [], all = [], line = [], plain = x => JSON.parse(JSON.stringify(x)); let lim = {};
  const wrap = (n, f) => { own[n] = dv[n].bind(dv); dv[n] = f; };
  wrap('createShaderModule', d => { const r = own.createShaderModule(d); text.set(r, d.code); return r; });
  wrap('createBindGroupLayout', d => { const r = own.createBindGroupLayout(d); groups.set(r, plain([...d.entries])); return r; });
  wrap('createPipelineLayout', d => { const g = [...d.bindGroupLayouts].map(x => groups.get(x)), r = own.createPipelineLayout(d); if (g.every(Boolean)) lays.set(r, g); return r; });
  const next = () => { while (idle.length && line.length) { const w = idle.pop(), [job, done] = line.shift(), end = e => { clearTimeout(late); w.onmessage = w.onerror = null; if (e) { Helpers.bad++; Helpers.why = e; } done(); }, late = setTimeout(() => { end('too slow'); }, 25000);
    w.onmessage = e => { idle.push(w); end(e.data); next(); }; w.onerror = e => end(e.message || 'no worker'); w.postMessage({ job, lim, feat: [...dv.features] }); } };
  const stage = s => s && { ...s, module: text.get(s.module) }, pre = d => { try { const l = lays.get(d.layout); if (!Helpers.n || !l) return null; const j = plain({ ...d, layout: l, vertex: stage(d.vertex), fragment: stage(d.fragment), compute: stage(d.compute) }); if (![j.vertex, j.fragment, j.compute].every(s => !s || s.module)) return null; Helpers.jobs++; return new Promise(r => { line.push([j, r]); next(); }); } catch (e) { Helpers.why = String(e.message); return null; } };
  for (const n of ['createRenderPipelineAsync', 'createComputePipelineAsync']) wrap(n, d => { const p = pre(d); if (!p) return own[n](d); const c = { ...d }; if (d.multisample) c.multisample = { ...d.multisample }; return p.then(() => own[n](c)); });      // the library empties its descriptor after the call
  Helpers.start = () => { if (Helpers.n || !want) return; for (const k of ['maxStorageBuffersPerShaderStage', 'maxSampledTexturesPerShaderStage', 'maxSamplersPerShaderStage', 'maxColorAttachmentBytesPerSample', 'maxInterStageShaderVariables', 'maxBindGroups', 'maxBindingsPerBindGroup', 'maxStorageBufferBindingSize', 'maxBufferSize']) if (dv.limits[k] !== undefined) lim[k] = dv.limits[k];
    const url = URL.createObjectURL(new Blob([WORK], { type: 'text/javascript' })); for (let i = 0; i < want; i++) try { const w = new Worker(url); all.push(w); idle.push(w); } catch (e) { Helpers.why = String(e.message); } Helpers.n = all.length; };
  Helpers.stop = () => { for (const w of all) w.terminate(); all.length = idle.length = 0; for (const [, done] of line.splice(0)) done(); Helpers.used = Math.max(Helpers.used || 0, Helpers.n); Helpers.n = 0; want = 0; for (const n in own) delete dv[n]; };
}
