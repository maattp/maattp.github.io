import { QL, first, judge, tryLevels, TRIES } from './quality.js';
import { THREE, U, S, Q, loadScans, clamp, lerp, PHONE, LEAN, ANDROID } from './core.js';
import * as G from './ground.js';
import { makeTerrain } from './terrain.js'; import { outskirts } from './outskirts.js';
import { makePost } from './post.js';
import { updateSky, sunLight, lightDir } from './sky.js';
import { loadRoads, shapeGround, clearTrees, buildRoads, R, roadAt } from './roads.js';
import { loadCity, buildCity, makeDriveways, C, SignAtlas } from './city.js';
import { at, claimDowntown, buildDowntown, finishDowntown } from './downtown.js';
import './midtown.js'; import { BEDS, clearStreet } from './westend.js'; import { fenceWalls } from './strip.js'; import './bigstores.js'; import './roundabout.js'; import './plaza.js'; import './raceway.js'; import './places.js'; import './rink.js'; import './schools.js'; import './churches.js'; import './smallchurches.js'; import './civic.js'; import './neustadt.js'; import './ayton.js'; import './walkerton-public.js'; import './walkerton-shops.js'; import { claimCentre } from './mildmay.js'; import './mildmay-churches.js'; import './mildmay-public.js'; import { claimWalkerton, layWalks } from './walkerton.js'; import { countryLots } from './field.js'; import { stepTrot } from './trotters.js'; import { stepFilm } from './drivein.js'; import { homes, claimHomes, clearHomes } from './homes.js';
import { loadTrees, makeTrees, T } from './trees.js';
import { loadGrass, makeGrass } from './grass.js';
import { loadCrops, makeCrops, alongRows, mergeCrops, fieldAt, trample } from './crops.js';
import { loadClouds, cloudShadow, CU } from './clouds.js';
import { rows, landDone, FLD } from './land.js';
import { updateField } from './field.js';
import { makeFarms, farmParking, loadFarms } from './farms.js';
import { loadWater, buildWater } from './water.js';
import { loadBlock, applyBlock } from './block.js'; import { claimFarm, farmLanes } from './farmblock.js'; import './gateways.js'; import './durham.js'; import './durham-south.js'; import { dressPoles, claimDurhamMain } from './durham-main.js'; import './durham-dams.js'; import './durham-public.js'; import './mildmay-homes.js'; import './mildmay-school.js'; import { mildmayTrees, claimMildmay } from './mildmay-street.js'; import { claimHouse, clearHouse } from './crescent-house.js'; import { claimCrescent, clearCrescent } from './crescent-street.js'; import './durham-churches.js'; import './durham-schools.js';
import { positionWorld } from 'three/tsl';
import { groundY } from './physics.js';
import { AIR, loadAirport } from './airport.js';
import * as Play from './play.js';
import * as Tr from './traffic.js';
import { buildProps, LM } from './props.js';
import { startAudio, stepAudio } from './audio.js';
import { initWeather, stepWeather, W as Weather } from './weather.js';
import * as Cars from './cars.js';
import { initSmoke, stepSmoke } from './smoke.js'; import { initTyres, stepTyres } from './tyres.js'; import * as Para from './parachute.js'; const { initChute, drawChute, stepEmpty } = Para; import { readCounts } from './counts.js'; import { initCockpit } from './cockpit.js'; import { drawRear, warmRear } from './rear.js';
import { makeMeter } from './meter.js'; import * as Dbg from './debug.js'; const DB = Dbg.D;
import { makeGuard, stopped } from './guard.js';
import { makeHelpers, Helpers } from './helpers.js';
import { warmUp, Warm, relayer, layerStep, Layer } from './warm.js';
import { makeContacts } from './contact.js'; import { loadPeople, initPeople, info as folkInfo } from './people.js'; import * as Folk from './folk.js';
import { startSqueeze } from './bc.js';
import { bakeTown, checkSurvey } from './town.js';
import { loadPieces, buildPieces, bakePieces } from './pieces.js';
import { roadMaterial } from './roadmat.js';
import { updateGrids, gridsReady, bakeFields } from './grids.js';
import { Cascades, settle, still, refresh, R3 } from './fast.js';
import { slimTrees } from './trees.js'; import { slimLanes } from './farmlanes.js'; import { slimProps } from './props.js'; import { slimStrip } from './strip.js'; import { slimRoads } from './roads.js'; import { slimFolk } from './folk.js';
const $ = s => document.querySelector(s), bar = $('#bar'), msg = $('#msg');
const H = window.__h = { THREE, U, S, G, errors: [], ready: false };
addEventListener('error', e => H.errors.push(String(e.message))); addEventListener('unhandledrejection', e => H.errors.push(String(e.reason?.stack || e.reason)));
// A phone kills a page that uses too much memory without telling it. The last step reached is kept, so the next launch can say where it stopped, and waits for a tap instead of dying over and over.
const TR = 'hanover-last', VER = $('#ver').textContent, trail = t => { try { t ? localStorage.setItem(TR, VER + ' · ' + t + ' · ' + Math.round(performance.now() / 1000) + ' s') : localStorage.removeItem(TR); } catch {} };
let left = null; try { left = PHONE ? localStorage.getItem(TR) : null; } catch {}
if (PHONE) { addEventListener('pagehide', () => trail()); addEventListener('pageshow', e => { if (e.persisted) trail('Resumed'); }); }
const say = (t, f) => { if (PHONE) trail(t); msg.textContent = t; bar.style.width = f * 100 + '%'; };
const tick = () => new Promise(r => setTimeout(r));
async function boot() {
  if (left) { trail(); msg.textContent = 'Last time the phone closed the game at: ' + left + '. Tap to try again.'; await new Promise(k => $('#load').addEventListener('click', k, { once: true })); }
  if (!navigator.gpu) throw new Error('This game needs WebGPU. Open it in a current version of Chrome.');
  const lim = (await navigator.gpu?.requestAdapter({ powerPreference: 'high-performance' }))?.limits.maxSampledTexturesPerShaderStage ?? 16;      // the ground reads 26 textures
  if (navigator.gpu && (+Q.get('textures') || lim) < 26) throw new Error('This graphics chip, or its driver, cannot draw this game: it reads 16 pictures at once and the ground needs 26. A newer version of the browser or of the system may help.');
  const renderer = H.renderer = new THREE.WebGPURenderer({ antialias: false, alpha: false, powerPreference: 'high-performance', reversedDepthBuffer: true, trackTimestamp: Q.has('perf'), requiredLimits: { maxSampledTexturesPerShaderStage: Math.min(+Q.get('textures') || lim, 32) } });
  await renderer.init(); R3.r = renderer; if (PHONE) makeHelpers(renderer.backend.device, LEAN ? 3 : 5); if (Q.get('raw') !== 'tex') startSqueeze(renderer); if (!renderer.backend.isWebGPUBackend) throw new Error('WebGPU is not available in this browser.');
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; $('#view').append(renderer.domElement); renderer.autoClear = true;
  const scene = H.scene = new THREE.Scene(), camera = H.camera = new THREE.PerspectiveCamera(60, 1, .12, 60000);
  say('Lidar terrain', .1); // one at a time keeps the peak down on a phone
  const parts = [loadBlock, () => G.loadGround(), loadScans, loadRoads, () => loadCity(c => { claimDowntown(c); claimHomes(c); claimFarm(c); claimDurhamMain(c); claimWalkerton(c); claimMildmay(c); claimCentre(c); claimHouse(c); claimCrescent(c); }), loadTrees, loadGrass, loadCrops, loadClouds, loadWater, loadAirport, loadFarms, loadPieces, () => Q.get('people') !== '0' && loadPeople()]; if (PHONE) for (const f of parts) await f(); else await Promise.all(parts.map(f => f())); say('Ground', .4); applyBlock(T, G.H16); farmLanes(); mergeCrops(); layWalks(); countryLots(); shapeGround(); clearTrees(T); clearStreet(T); clearHomes(T); mildmayTrees(T); clearCrescent(T); clearHouse(T); H.R = R; H.C = C;
  const terrain = await makeTerrain(scene); H.out = outskirts(scene); H.water = buildWater(scene); await tick(); say('Buildings', .5); const atlas = new SignAtlas(), city = buildCity(scene, atlas, (f, n) => { buildDowntown(scene, f, n, C); }); if (Q.get('bake') === '1') { H.bake = await bakeTown(C, C.bake); H.ready = true; return; } H.homes = homes(scene, city.children[0].material); for (const [f, u, v, h, r] of BEDS) C.shrubs.push([...at(f, u, v), h, r, 3]); await tick(); say('Roads', .7); makeDriveways(); farmParking(); buildRoads(C); atlas.texture(); await tick(); say('Trees', .85); const trees = await makeTrees(renderer, scene, C.shrubs, C.driveways); H.trees = trees; fenceWalls(); H.T = T;
  Cars.initCars(scene); initCockpit(scene); initChute(scene); H.Cars = Cars;
  sunLight.castShadow = true; first(); sunLight.shadow.mapSize.set(QL.shadow, QL.shadow); sunLight.shadow.camera.near = 1; sunLight.shadow.camera.far = 3000; sunLight.shadow.bias = -.0002; sunLight.shadow.normalBias = .06; scene.add(sunLight, sunLight.target);
  const csm = new Cascades(sunLight, { cascades: 4, maxFar: 900, mode: 'custom', lightMargin: 400, customSplitsCallback: (n, a, f, o) => o.push(14 / 900, 60 / 900, 240 / 900, 1) }); csm.fade = !PHONE; sunLight.shadow.shadowNode = csm.mul(cloudShadow(positionWorld)); H.csm = csm; trees.userData.csm = csm; trees.userData.light = lightDir;
  Tr.initTraffic(); const props = buildProps(), land = H.land = buildPieces(scene, { road: roadMaterial(), prop: props.prop, wire: props.wire }); if (Q.get('bake') === 'land') { H.bake = [...await bakePieces(), ['fields.bin', await bakeFields(FLD, alongRows(rows))]]; H.ready = true; return; } H.farms = makeFarms(scene); dressPoles(T.extra); H.shops = finishDowntown(scene, C.posts); if (folkInfo()) { initPeople(scene); Folk.initFolk(); H.Folk = Folk; } const grass = makeGrass(renderer, scene, fieldAt), crops = makeCrops(renderer, scene, rows); landDone();
  const post = H.post = makePost(renderer, scene, camera); post.glow = props.glow; const fit = () => { post.scale = QL.scale; post.maxOut = QL.out; if (!post.resize(...Play.viewSize())) return; relayer(); csm.updateFrustums?.(); csm.keep = null; refresh(); }; fit(); addEventListener('resize', fit);
  const [px, pz, py, yaw, pitch] = (Q.get('at') || '0,60,40,0,-8').split(',').map(Number); camera.rotation.order = 'YXZ'; camera.position.set(px, G.height(px, pz) + py, pz); camera.rotation.set(pitch * Math.PI / 180, yaw * Math.PI / 180, 0); if (Q.has('tod')) S.tod = +Q.get('tod');
  H.look = (x, z, up, yaw, pitch, tod) => { camera.position.set(x, G.height(x, z) + up, z); camera.rotation.set(pitch * Math.PI / 180, yaw * Math.PI / 180, 0); if (tod != null) S.tod = tod; post.u.reset.value = 1; };
  initWeather(post); initSmoke(post); initTyres(scene, post); H.Weather = Weather; { const v = (Q.get('at') || Q.get('spawn') || '40,-14').split(',').map(Number); await gridsReady({ x: v[0], z: v[1] }); await city.userData.ready?.({ x: v[0], z: v[1] }); await land.userData.ready({ x: v[0], y: G.height(v[0], v[1]), z: v[1] }); } say('Vehicles', .95); await Play.initPlay(renderer); const P = H.P = Play.P; H.Tr = Tr; H.Play = Play; H.air = AIR; H.road = roadAt; H.gy = groundY; H.free = (Q.has('test') || Q.has('at')) && !Q.has('play');
  const t0 = performance.now(); let last = t0, n = 0; H.ft = []; const contacts = makeContacts(scene, Cars.bodies); const meter = makeMeter(post, fit); makeGuard(renderer, () => DB.on ? Dbg.report() : '');
  const frame = H.frame = now => { H.pictures = (H.pictures || 0) + 1;
    if (Play.resting(n)) return; if (P.moved) { P.moved = false; post.u.reset.value = 1; csm.keep = null; }
    const begun = performance.now();
    const dt = Math.min((now - last) / 1000, .1); last = now; U.time.value += dt; U.dt.value = dt; CU.wind.value.set(-U.time.value * 7, -U.time.value * 2.5); stepWeather(dt); if (!H.pause && !P.paused) { S.tod = (S.tod + dt / 180) % 24; if (!H.free) { Play.stepPlay(dt, camera); } DB.m('driving'); Tr.stepTraffic(dt, camera, H.free ? null : P, QL.cars); DB.m('traffic'); if (!H.free) { Play.camera(dt, camera); stepEmpty(dt, P, Tr); Play.hud(dt, camera); stepAudio(dt, P, Tr, camera); } } drawChute(H.pause || P.paused ? 0 : dt, P); stepTrot(H.pause || P.paused ? 0 : dt, camera, H.free ? null : P); stepFilm(H.pause || P.paused ? 0 : dt); DB.m('camera, sound'); Folk.stepFolk(H.pause || P.paused ? 0 : dt, camera, H.free ? null : P); DB.m('people'); post.begin(); updateSky(renderer, scene, now / 1000, n === 0); DB.m('sky');
    sunLight.position.copy(camera.position).addScaledVector(lightDir, 500); sunLight.target.position.copy(camera.position); sunLight.updateMatrixWorld(); sunLight.target.updateMatrixWorld();
    const y = U.sunDir.value.y; post.u.expo.value = y > 0 ? lerp(1.5, .52, clamp(Math.pow(y, .45) * 1.05, 0, 1)) : lerp(.62, 5, clamp(-y / .15, 0, 1));
    { const c = P.car, j = c?.jet && P.smoke && c.h.jet; stepSmoke(H.pause || P.paused ? 0 : dt, j ? smokeAt.set(j[0], j[1] - .25, j[2] + .6).applyQuaternion(c.b.quat).add(c.b.pos) : null, c?.v); stepTyres(H.pause || P.paused ? 0 : dt, [c, ...Tr.loose], camera, Tr.cars); }
    DB.m('smoke, tyres'); updateGrids(camera.position); updateField(renderer, camera.position); terrain.userData.update(camera); H.out.userData.update(camera); DB.m('ground'); land.userData.update(camera); H.farms.userData.update(camera); H.water.userData.update(camera); DB.m('roads'); city.userData.update(camera); H.homes.userData.update(camera); H.shops.userData.update(camera); DB.m('buildings'); trees.userData.update(camera); grass.userData.update(camera); crops.userData.update(camera); trample(P.car); readCounts(renderer); DB.m('trees, grass'); props.update(); contacts.userData.update(camera); post.lights(Tr, P, camera); settle(scene); layerStep(renderer.domElement); DB.m('lamps, signs'); post.render(() => { Cars.drawCars(camera); DB.m('vehicles'); drawRear(renderer, city); DB.m('mirrors'); Folk.drawFolk(camera); Warm.before?.(); }); DB.m('drawing'); meter(now, performance.now() - begun, H.lag); H.ft.push(performance.now() - begun); if (H.ft.length > 200) H.ft.shift(); n++; H.frames = n;
  };
  // pictures waiting for the graphics chip are delay between the hand and the screen: the delay goes to the readout.
  // ?ahead=N sets a ceiling. Off by default: Chrome reports a finished picture late, so a low one cuts the frame rate or makes it uneven (turn.mjs)
  let due = 0, drawn = 0; const most = +(Q.get('ahead') || 99), gq = renderer.backend.device.queue, paced = now => { if (due >= most) return; if (ANDROID || QL.cap || QL.half) { if (now - drawn < (QL.cap || QL.half ? 27 : 10)) return; drawn = now; }      /* 120 pictures a second only make the phone hot */ const dp = Dbg.begin(now); frame(now); due++; Dbg.end(dp, due); if (dp) Dbg.overlay(); const f = () => { due--; Dbg.done(dp); H.lag = (H.lag || 0) * .9 + (performance.now() - now) * .1; }; gq.onSubmittedWorkDone().then(f, f); };
  // look all round behind the loading screen: materials, shapes and vehicles are prepared the first time they are seen, which stopped the picture (stall.mjs, warm.js)
  H.steps = [['sky', () => updateSky(renderer, scene, 0, true)], ['field', () => { updateGrids(camera.position); updateField(renderer, camera.position); }], ...[['terrain', terrain], ['land', land], ['farms', H.farms], ['water', H.water], ['city', city], ['homes', H.homes], ['shops', H.shops], ['trees', trees], ['grass', grass], ['crops', crops]].map(([n, o]) => [n, () => o.userData.update(camera)]), ['mirrors', () => warmRear(renderer, city)]];
  H.Helpers = Helpers; H.Para = Para; if (PHONE) G.packHeights(); await warmUp(H, say);
  if (TRIES) { const was = H.pause; H.pause = true; H.tried = await tryLevels(async () => { const t = performance.now(); renderer._nodes.nodeFrame.update(); frame(t); await gq.onSubmittedWorkDone(); return performance.now() - t; }); H.pause = was; }
  if (!PHONE && QL.want === 'auto' && !Q.has('test') && !Q.has('fixed')) { const g = [], c = [], was = H.pause; H.pause = true; for (let i = 0; i < 14; i++) { const t = performance.now(); frame(t); c.push(performance.now() - t); await gq.onSubmittedWorkDone(); g.push(performance.now() - t); } H.pause = was; const mid = a => a.slice(4).sort((x, y) => x - y)[4]; judge(H.speed = mid(g), mid(c)); }
  H.slim = () => { slimTrees(); slimLanes(); slimProps(); slimStrip(); slimRoads(); slimFolk(); H.slim = null; }; if (Q.get('slim') !== '0') H.slim();
  H.loop = paced; addEventListener('hanover-speed', async () => { const box = $('#speed'), pre = box.querySelector('pre'), done = v => box.classList.toggle('done', v); if (box.classList.contains('on')) return; box.classList.add('on'); done(false); pre.textContent = ''; const wake = P.wake; P.wake = 1e9; const m = await import('./speed.js'), p = camera.position, f = camera.getWorldDirection(new THREE.Vector3()), up = p.y - G.height(p.x, p.z); const text = H.speedText = await m.speedTest(H, s => box.querySelector('b').textContent = s, [['Here', [p.x, p.z, up, Math.atan2(-f.x, -f.z) * 180 / Math.PI, Math.asin(f.y) * 180 / Math.PI, S.tod]], ['Downtown', [0, -26, 1.7, -80, -3, 15]]]); P.wake = Math.max(wake, 40); box.querySelector('b').textContent = 'Speed test'; pre.textContent = text; done(true); });
  addEventListener('hanover-debug', () => { Dbg.toggle(H); Dbg.keep(); Dbg.overlay(); });      // a pad's button does not count as a touch: Safari then refuses the clipboard, and the text is shown with a button of its own
  addEventListener('hanover-report', async () => { H.speedText = Dbg.report() + (stopped() ? '\n\nLAST STOP: ' + stopped() : ''); const l = $('#pause [data-a=report] i'); try { await navigator.clipboard.writeText(H.speedText); l.textContent = 'Copied'; } catch { const box = $('#speed'); box.classList.add('on', 'done'); box.querySelector('b').textContent = 'Debug report'; box.querySelector('pre').textContent = H.speedText; } });
  $('#speed [data-s=copy]').onclick = async e => { try { await navigator.clipboard.writeText(H.speedText); e.target.textContent = 'Copied'; } catch { getSelection().selectAllChildren($('#speed pre')); e.target.textContent = 'Hold the text to copy'; } }; $('#speed [data-s=close]').onclick = () => { $('#speed').classList.remove('on'); $('#speed [data-s=copy]').textContent = 'Copy'; };
  renderer.setAnimationLoop(paced); say(PHONE ? 'Tap to start' : 'Click to start', 1); const go = P.go = () => { if (P.on) return; P.on = true; relayer(); if (Dbg.kept()) { Dbg.toggle(H); Dbg.overlay(); } if (ANDROID) document.documentElement.requestFullscreen?.({ navigationUI: 'hide' }).then(() => screen.orientation?.lock?.('landscape')).catch(() => {}); if (PHONE) { trail('Playing'); setInterval(() => { if (document.visibilityState === 'visible') trail('Playing'); }, 5000); } startAudio(); $('#load').classList.add('gone'); $('#hud').classList.add('on'); if (!Q.has('test') && !PHONE && P.mode !== 'pad') renderer.domElement.requestPointerLock?.()?.catch?.(() => {}); }; if (Q.has('test')) go(); else { $('#load').addEventListener('click', go, { once: true }); $('#keys').classList.add('on'); } H.ready = true; H.Warm = Warm; H.Layer = Layer; if (!PHONE) setTimeout(checkSurvey, Q.has('test') ? 0 : 5000);
}
const smokeAt = new THREE.Vector3();
boot().catch(e => { H.errors.push(String(e.stack || e)); say(e.message, 0); console.error(e); });
