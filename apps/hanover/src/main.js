import { THREE, U, S, Q, loadScans, clamp, lerp } from './core.js';
import * as G from './ground.js';
import { makeTerrain } from './terrain.js';
import { makePost } from './post.js';
import { updateSky, sunLight, lightDir } from './sky.js';
import { loadRoads, buildRoads, R } from './roads.js';
import { loadCity, buildCity, makeDriveways, C, SignAtlas } from './city.js';
import { loadTrees, makeTrees, T } from './trees.js';
import * as Cars from './cars.js';
import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js';
const $ = s => document.querySelector(s), bar = $('#bar'), msg = $('#msg');
const H = window.__h = { THREE, U, S, G, errors: [], ready: false };
addEventListener('error', e => H.errors.push(String(e.message))); addEventListener('unhandledrejection', e => H.errors.push(String(e.reason?.stack || e.reason)));
const say = (t, f) => { msg.textContent = t; bar.style.width = f * 100 + '%'; };
const tick = () => new Promise(r => setTimeout(r));
async function boot() {
  if (!navigator.gpu) throw new Error('This game needs WebGPU. Open it in a current version of Chrome.');
  const renderer = H.renderer = new THREE.WebGPURenderer({ antialias: false, powerPreference: 'high-performance', reversedDepthBuffer: true, trackTimestamp: Q.has('perf'), requiredLimits: {} });
  await renderer.init(); if (!renderer.backend.isWebGPUBackend) throw new Error('WebGPU is not available in this browser.');
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; $('#view').append(renderer.domElement); renderer.autoClear = true;
  const scene = H.scene = new THREE.Scene(), camera = H.camera = new THREE.PerspectiveCamera(60, 1, .12, 60000);
  say('Lidar terrain', .1); await Promise.all([G.loadGround(), loadScans(), loadRoads(), loadCity(), loadTrees()]); say('Ground', .4); H.R = R; H.C = C;
  const terrain = await makeTerrain(scene); await tick(); say('Buildings', .5); const atlas = new SignAtlas(), city = buildCity(scene, atlas); await tick(); say('Roads', .7); makeDriveways(); buildRoads(scene, C); atlas.texture(); await tick(); say('Trees', .85); const trees = await makeTrees(renderer, scene, C.shrubs, C.driveways); H.trees = trees; H.T = T;
  Cars.initCars(scene); H.Cars = Cars;
  sunLight.castShadow = true; sunLight.shadow.mapSize.set(2048, 2048); sunLight.shadow.camera.near = 1; sunLight.shadow.camera.far = 3000; sunLight.shadow.bias = -.0002; sunLight.shadow.normalBias = .06; scene.add(sunLight, sunLight.target);
  const csm = new CSMShadowNode(sunLight, { cascades: 4, maxFar: 900, mode: 'custom', lightMargin: 400, customSplitsCallback: (n, a, f, o) => o.push(14 / 900, 60 / 900, 240 / 900, 1) }); csm.fade = true; sunLight.shadow.shadowNode = csm; H.csm = csm;
  const post = H.post = makePost(renderer, scene, camera); const fit = () => { post.resize(innerWidth, innerHeight); csm.updateFrustums?.(); }; fit(); addEventListener('resize', fit);
  const [px, pz, py, yaw, pitch] = (Q.get('at') || '0,60,40,0,-8').split(',').map(Number); camera.rotation.order = 'YXZ'; camera.position.set(px, G.height(px, pz) + py, pz); camera.rotation.set(pitch * Math.PI / 180, yaw * Math.PI / 180, 0); if (Q.has('tod')) S.tod = +Q.get('tod');
  H.look = (x, z, up, yaw, pitch, tod) => { camera.position.set(x, G.height(x, z) + up, z); camera.rotation.set(pitch * Math.PI / 180, yaw * Math.PI / 180, 0); if (tod != null) S.tod = tod; post.u.reset.value = 1; };
  const t0 = performance.now(); let last = t0, n = 0; H.ft = [];
  const frame = H.frame = now => {
    const dt = Math.min((now - last) / 1000, .1); last = now; U.time.value += dt; U.dt.value = dt; post.begin(); updateSky(renderer, scene, now / 1000, n === 0);
    sunLight.position.copy(camera.position).addScaledVector(lightDir, 500); sunLight.target.position.copy(camera.position); sunLight.updateMatrixWorld(); sunLight.target.updateMatrixWorld();
    const y = U.sunDir.value.y; post.u.expo.value = y > 0 ? lerp(1.5, .52, clamp(Math.pow(y, .45) * 1.05, 0, 1)) : lerp(.62, 5, clamp(-y / .15, 0, 1));
    terrain.userData.update(camera); city.userData.update(camera); trees.userData.update(camera); post.render(() => Cars.drawCars(camera)); H.ft.push(performance.now() - now); if (H.ft.length > 200) H.ft.shift(); n++; H.frames = n;
  };
  renderer.setAnimationLoop(frame); say('', 1); $('#load').classList.add('gone'); H.ready = true;
}
boot().catch(e => { H.errors.push(String(e.stack || e)); say(e.message, 0); console.error(e); });
