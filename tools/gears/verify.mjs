// Headless check of apps/gears over CDP: mechanics, touch drags, screenshots.
//   python3 -m http.server 8137 &   then   node tools/gears/verify.mjs
// Runs its sections (mech, touch, tap, looks) in parallel; name one to run it alone.
// Shots land in tools/data/gearshots/ (gitignored): look at them.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { setTimeout as sleep } from 'node:timers/promises';
const SECTIONS = ['mech', 'touch', 'tap', 'looks'], ONLY = process.argv[2];
if (!ONLY) {
  const codes = await Promise.all(SECTIONS.map((x) => new Promise((res) => { let out = ''; const c = spawn(process.execPath, [process.argv[1], x]); c.stdout.on('data', (d) => out += d); c.stderr.on('data', (d) => out += d); c.on('close', (k) => { console.log(`== ${x}\n${out.trim()}`); res(k); }); })));
  process.exit(codes.some(Boolean) ? 1 : 0);
}
const PORT = 9341 + SECTIONS.indexOf(ONLY), URL = process.env.GEARS_URL || 'http://localhost:8137/apps/gears/', OUT = 'tools/data/gearshots';
mkdirSync(OUT, { recursive: true }); const prof = mkdtempSync(tmpdir() + '/gears-');
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [`--remote-debugging-port=${PORT}`, '--headless=new', '--use-angle=metal', '--no-first-run', `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
let ws, id = 0, fail = 0; const pend = new Map(), logs = [];
const send = (method, params = {}) => new Promise((res, rej) => { pend.set(++id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (x) => { const r = await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
const shot = async (n) => writeFileSync(`${OUT}/${n}.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'));
const check = (ok, m) => { console.log((ok ? 'ok   ' : 'FAIL ') + m); if (!ok) fail++; };
const G = 'window.__gears', touch = (type, ...pts) => send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], i) => ({ x, y, id: i })) });
async function dragTo(a, b, hold) { await touch('touchStart', a); for (let i = 1; i <= 14; i++) { await touch('touchMove', [a[0] + (b[0] - a[0]) * i / 14, a[1] + (b[1] - a[1]) * i / 14]); await sleep(16); } if (hold) await hold(); await touch('touchEnd'); await sleep(200); }
const tap = async (p) => { await touch('touchStart', p); await sleep(40); await touch('touchEnd'); await sleep(250); };
const item = (t) => ev(`(()=>{const e=document.querySelector('.it[data-t=${t}]');e.scrollIntoView({inline:'center',block:'nearest'});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`);
const size = (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: true });
try {
  let t; for (let i = 0; i < 60 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((x) => x.type === 'page'); } catch {} await sleep(250); }
  ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r));
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.rej(new Error(JSON.stringify(d.error))) : p.res(d.result); } else if (d.method === 'Runtime.exceptionThrown') logs.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); else if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) logs.push(d.params.args.map((a) => a.value ?? a.description).join(' ')); });
  await send('Runtime.enable'); await send('Page.enable'); await send('Network.enable'); await send('Network.setBypassServiceWorker', { bypass: true }); await send('Emulation.setTouchEmulationEnabled', { enabled: true });
  await size(402, 874); await send('Page.navigate', { url: URL }); for (let i = 0; i < 80 && !(await ev(`!!${G}`)); i++) await sleep(100); await sleep(500);
  check(await ev(`!!${G}`), 'boots');

  if (ONLY === 'mech') {
  // every example: runs, unjammed, no overlaps, teeth interleave before and after running
  const n = await ev(`${G}.EXAMPLES.length`);
  for (let i = 0; i < n; i++) {
    const r = await ev(`(()=>{const g=${G};g.open(g.example(${i}));const t0=g.teeth();for(let k=0;k<600;k++)g.step(1/60);const c=g.net.comps;return {name:g.EXAMPLES[${i}][0],t0,t1:g.teeth(),jam:c.map(x=>x.jam).filter(Boolean),over:g.net.over.size,comps:c.filter(x=>x.bodies.some(b=>b.cs.length)).length,contacts:g.net.contacts.length,still:c.filter(x=>x.motors.length).flatMap(x=>x.bodies).filter(b=>b.rate===null).length}})()`);
    check(!r.jam.length && !r.over && r.comps === 1 && !r.still && r.t0 < 0.02 && r.t1 < 0.02, `${r.name}: ${r.contacts} meshes, tooth error ${r.t0.toFixed(4)} -> ${r.t1.toFixed(4)} ${JSON.stringify(r)}`);
  }
  // the clock's hands turn at 1 : 1/60 : 1/720, clockwise
  const hands = await ev(`(()=>{const g=${G};g.load(g.example(1));return Object.values(g.M.parts).filter(p=>p.type==='hand').sort((a,b)=>a.sl-b.sl).map(p=>g.net.body.get(p.shaft+':'+p.sl).rate*60/Math.PI/2)})()`);
  check(Math.abs(hands[0] + 1) < 1e-9 && Math.abs(hands[1] + 1 / 60) < 1e-9 && Math.abs(hands[2] + 1 / 720) < 1e-9, 'clock hand rpm ' + hands);
  const last = await ev(`(()=>{const g=${G};g.load(g.example(5));const p=Object.values(g.M.parts).find(p=>p.type==='eyes');return Math.PI*2/Math.abs(g.net.body.get(p.shaft+':0').rate)/31557600})()`); check(last > 0.99e6 && last < 1.02e6, 'last gear takes ' + Math.round(last) + ' years per turn');
  // rack reverses rather than running off
  const rack = await ev(`(()=>{const g=${G};g.load(g.example(3));const k=Object.values(g.M.parts).find(p=>p.type==='rack'),s=g.M.shafts[k.shaft];let lo=0,hi=0;for(let i=0;i<9000;i++){g.step(1/60);lo=Math.min(lo,s.q[0]);hi=Math.max(hi,s.q[0])}return [lo,hi,g.teeth()]})()`); check(rack[1] - rack[0] > 5 && rack[1] - rack[0] < 14 && rack[2] < 0.02, 'rack travel ' + rack);
  // resizing pushes neighbours, keeps meshes
  const rs = await ev(`(()=>{const g=${G},o=[];for(const [e,ty,ch] of [[0,'gear',{N:40}],[0,'gear',{m:0.3}],[3,'bevel',{N:20}],[5,'gear',{N:31}],[3,'worm',{m:0.15}]]){g.load(g.example(e));const n=g.net.contacts.length,p=Object.values(g.M.parts).filter(p=>p.type===ty)[1]||Object.values(g.M.parts).find(p=>p.type===ty);g.resize(p.id,ch);o.push([ty,JSON.stringify(ch),n,g.net.contacts.length,g.teeth()])}return o})()`);
  for (const r of rs) check(r[2] === r[3] && r[4] < 0.02, 'resize ' + r.join(' '));
  // jams
  const jam = await ev(`(()=>{const g=${G},P=(t,o,s)=>{const p=g.make(t,o);p.shaft=s;g.M.parts[p.id]=p;return p};const mk=(sh)=>{g.load({shafts:{},parts:{},next:50});sh.forEach((s,i)=>g.M.shafts[i+1]={id:i+1,ax:s[0],p:s[1],q:[0,0,0]})};const R=[];
    mk([[2,[0,0,0]],[2,[4,0,0]],[2,[2,3.4641016,0]]]);for(const s of [1,2,3])P('gear',{N:20},s);P('motor',{},1).t=-2;g.refresh();R.push(g.net.contacts.length+':'+g.net.comps[0].jam);
    mk([[2,[0,0,0]],[0,[0,2.7,0]]]);P('gear',{N:20},1);P('worm',{},2);P('motor',{},1).t=-2;g.refresh();R.push(g.net.contacts.length+':'+g.net.comps[0].jam);
    mk([[2,[0,0,0]],[2,[4,0,0]]]);P('gear',{N:20},1);P('gear',{N:20},2);P('motor',{},1).t=-2;P('motor',{},2).t=-2;g.refresh();R.push(g.net.contacts.length+':'+g.net.comps[0].jam);return R})()`);
  check(jam.join() === '3:fight,1:worm,1:motors', 'jams ' + jam);

  }
  const big = 'Object.values('+G+'.M.parts).find(p=>p.N===28).id';
  if (ONLY === 'touch') {
  // real touches: drag a gear from the tray next to the big gear; it must mesh
  await ev(`${G}.open(${G}.example(0))`); await sleep(1500);
  const c = await ev(`${G}.screen(${big})`), n0 = await ev(`${G}.net.contacts.length`);
  await dragTo(await item('gear'), [c[0] - 60, c[1] + 58 + 150], () => shot('p-drag'));
  check(await ev(`${G}.net.contacts.length`) === n0 + 1, 'tray drag meshes a gear'); check(await ev(`!${G}.net.comps.some(c=>c.jam)`), 'without jamming'); check(await ev(`${G}.net.comps.length`) === 1, 'and it joins the machine');
  await sleep(700); await shot('p-panel');
  const sel = await ev(`${G}.sel`); await ev(`document.querySelector('[data-a=close]').click()`); await sleep(700);
  const s1 = await ev(`${G}.screen(${sel})`); await dragTo(s1, [200, 860]); check(!(await ev(`!!${G}.M.parts[${sel}]`)), 'dragging to the tray removes it');
  await ev(`document.getElementById('bUndo').click()`); await sleep(200); check(await ev(`!!${G}.M.parts[${sel}] && ${G}.net.contacts.length===${n0 + 1}`), 'undo brings it back, still meshed');
  // drop an accessory on an axle by aiming at a gear
  const c2 = await ev(`${G}.screen(${sel})`); await dragTo(await item('fan'), [c2[0], c2[1] + 58]); check(await ev(`${G}.M.parts[${G}.sel].shaft===${G}.M.parts[${sel}].shaft`), 'pinwheel lands on the axle');
  // orbit, pinch
  const y0 = await ev(`${G}.cam.yaw`); await dragTo([30, 130], [150, 150]); check(await ev(`${G}.cam.yaw`) !== y0, 'one finger orbits');
  const d0 = await ev(`${G}.cam.dist`); await touch('touchStart', [40, 150], [120, 150]); for (let i = 0; i < 8; i++) await touch('touchMove', [40, 150], [120 + i * 12, 150]); await touch('touchEnd'); check(await ev(`${G}.cam.dist`) < d0, 'pinch zooms');
  // hand crank: grab the knob, go round, let go: it coasts, then stops and the page goes idle
  await ev(`${G}.openEx(4)`); await ev(`${G}.frameAll(-Math.PI/2,0.1,true)`); await sleep(700);
  const knob = () => ev(`(()=>{const g=${G},c=Object.values(g.M.parts).find(p=>p.type==='crank'),s=g.M.shafts[c.shaft],a=s.q[0]+c.phi,C=g.center(c.id),k=[0,Math.cos(a)*c.arm,Math.sin(a)*c.arm];return {q:s.q[0],k:g.project([C[0]-1,C[1]+k[1],C[2]+k[2]]),c:g.project([C[0]-1,C[1],C[2]])}})()`);
  const k0 = await knob(), rr = [k0.k[0] - k0.c[0], k0.k[1] - k0.c[1]]; await touch('touchStart', k0.k);
  for (let i = 1; i <= 40; i++) { const a = i * 0.15; await touch('touchMove', [k0.c[0] + rr[0] * Math.cos(a) - rr[1] * Math.sin(a), k0.c[1] + rr[0] * Math.sin(a) + rr[1] * Math.cos(a)]); await sleep(16); }
  const k1 = await knob(); await touch('touchEnd'); await sleep(400); const k2 = await knob(); check(Math.abs(k1.q - k0.q) > 5 && Math.abs(k1.q - k0.q) < 6.6, 'crank follows the finger: ' + (k1.q - k0.q).toFixed(2) + ' rad'); check(Math.abs(k2.q - k1.q) > 0.1, 'and coasts');
  for (let i = 0; i < 40 && await ev(`Object.values(${G}.M.parts).some(p=>p._v)`); i++) await sleep(250); await sleep(600); const f0 = await ev(`${G}.info.render.frame`); await sleep(500); check(await ev(`${G}.info.render.frame`) === f0, 'draws nothing once still');
  // offline launch after one visit
  await send('Network.setBypassServiceWorker', { bypass: false }); await send('Page.reload'); await sleep(2500); await send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  await send('Page.reload'); await sleep(2000); check(await ev(`!!window.__gears && Object.keys(${G}.M.parts).length > 5`), 'offline relaunch works and keeps the machine'); await send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  }
  if (ONLY === 'tap') for (const ty of await ev(`[...document.querySelectorAll('.it')].map(e=>e.dataset.t)`)) { await ev(`${G}.open(${G}.example(0)); ${G}.select(${big})`); const k = await ev(`Object.keys(${G}.M.parts).length`); await sleep(150); await tap(await item(ty)); check(await ev(`Object.keys(${G}.M.parts).length`) === k + 1 && !(await ev(`${G}.net.over.size`)), 'tap adds ' + ty); }
  if (ONLY === 'icon') { // node tools/gears/verify.mjs icon -> rewrites the home-screen icons
    for (const s of [180, 192, 512]) { await send('Emulation.setDeviceMetricsOverride', { width: 512, height: 512, deviceScaleFactor: s / 512, mobile: false });
      await ev(`(()=>{const g=${G};document.querySelectorAll('.bar,#trayWrap,#toast,#panel').forEach(e=>e.style.opacity=0);const M={shafts:{1:{id:1,ax:2,p:[0,0,0],q:[0.16,0,0]},2:{id:2,ax:2,p:[4.3*Math.cos(0.8),4.3*Math.sin(0.8),0],q:[0,0,0]}},parts:{},next:9};const P=(t,o,s,z)=>{const p=g.make(t,o);p.shaft=s;p.t=z;M.parts[p.id]=p};P('gear',{N:27,col:5},1,0);P('eyes',{size:1.75,col:2},1,.8);P('gear',{N:16,col:0},2,0);g.load(M);g.cam.g=null;Object.assign(g.cam,{yaw:0.22,pitch:0.12,dist:13.5,t:[0.75,0.7,0]})})()`);
      await sleep(900); await ev(`${G}.cam.g=null`); writeFileSync(`apps/gears/icon-${s}.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64')); }
  }
  if (ONLY === 'looks') {
  await shot('p-first'); for (let i = 0; i < 6; i++) { await ev(`${G}.openEx(${i})`); await sleep(1300); await shot('ex' + i); }
  await ev(`${G}.open(${G}.example(4))`); await ev(`document.getElementById('bView').click()`); await sleep(200);
  await ev(`${G}.frameAll(Math.PI/2+Math.PI,0,true)`); await sleep(900); await shot('p-crank');
  await ev(`document.getElementById('bMenu').click()`); await sleep(300); await shot('p-menu'); await ev(`document.getElementById('menu').classList.remove('on')`);
  await size(874, 402); await sleep(800); await ev(`${G}.open(${G}.example(1))`); await sleep(1500); await ev(`${G}.select(Object.values(${G}.M.parts).find(p=>p.N===70).id)`); await sleep(1200); await shot('l-clock');
  await size(1280, 800); await sleep(800); await ev(`${G}.openEx(5)`); await sleep(1800); await shot('d-million'); console.log('gpu', await ev(`JSON.stringify(${G}.info.render)`));
  }
  check(!logs.length, 'no console errors ' + logs.join('\n').slice(0, 1500));
} catch (e) { console.error(e); fail++; } finally { chrome.kill(); await sleep(500); rmSync(prof, { recursive: true, force: true, maxRetries: 5 }); }
console.log(fail ? `${fail} FAILED` : 'all good'); process.exit(fail ? 1 : 0);
