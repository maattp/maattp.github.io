// What the driver sees behind: the real vehicle models, drawn once more, small, into one picture with a cell for each mirror (left, right, inside).
// Each cell looks from its mirror's glass the way the driver's glance is thrown back, just wide enough. One draw per model and shape: a copy of a vehicle knows its cell, and what leaves the cell is dropped.
// cockpit.js lays the cells on the glass, over the road, trees and sky it traces itself. Only while someone sits in the driver's seat.
import { THREE, U, PHONE, BARE } from './core.js';
import { uniformArray, undress, R3, settled } from './fast.js';
import { M, REC, rec, lit0, four8, corner } from './cars.js'; import { ranged } from './chunks.js'; import { K } from './city.js';
import { lampAt } from './props.js'; import { skyLookup } from './sky.js';
import { Fn, vec2, vec3, vec4, float, attribute, texture, varying, mix, smoothstep, select, step, max, abs, floor, fract, normalize, dot, reflect, pow, positionWorld, Discard, clamp, instanceIndex } from 'three/tsl';
const W = PHONE ? 264 : 512, H = PHONE ? 176 : 320, NEAR = .3, MOST = 24, ID = 1024;
const four = () => uniformArray([0, 1, 2].map(() => new THREE.Vector4(0, 0, 0, 1)), 'vec4'), at = four(), right = four(), up = four(), ahead = four();      // w: scale across, scale up
let RT, scene, cam, blank, n = 0, live = false; const sets = new Map();
const target = () => RT ||= new THREE.RenderTarget(W * 3, H, { type: THREE.HalfFloatType, samples: 4, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const eyed = (p, c) => { const v = p.sub(at.element(c).xyz); return vec3(dot(v, right.element(c).xyz).mul(at.element(c).w), dot(v, up.element(c).xyz).mul(right.element(c).w), dot(v, ahead.element(c).xyz)); };
// colour of the vehicle seen from the glass of mirror c towards p (world); a is 0 where there is none
export const behindAt = (p, c) => Fn(() => { const v = eyed(p, c), q = v.xy.div(max(v.z, .01)), on = step(max(abs(q.x), abs(q.y)), .985).mul(step(.3, v.z)); return texture(target().texture, vec2(q.x.mul(.5).add(.5).add(c.toFloat()).div(3), q.y.mul(-.5).add(.5))).level(0).mul(on); })();
function material(m) {
  const mat = new THREE.NodeMaterial(); mat.side = THREE.DoubleSide; mat.lights = false; mat.fog = false; mat.toneMapped = false;
  if (!blank) { blank = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); blank.colorSpace = THREE.SRGBColorSpace; blank.needsUpdate = true; }
  const raw = attribute('cid', 'uint').toInt(), id = raw.mod(ID), cell = raw.div(ID).mod(4), pane = raw.div(ID * 4), R = k => rec.element(id.mul(REC).add(k)), A = four8(), { p0, n0, rgb } = corner(m.h);
  const app = (v, t) => vec3(dot(R(0).xyz, v).add(R(0).w.mul(t)), dot(R(1).xyz, v).add(R(1).w.mul(t)), dot(R(2).xyz, v).add(R(2).w.mul(t))), nobody = A.x.toInt().equal(110).and(R(9).y.toInt().notEqual(1)).and(R(9).y.toInt().notEqual(3)), wp = app(select(nobody, vec3(0, -9, 0), p0), 1), e = eyed(wp, cell), eV = varying(e);
  mat.positionNode = wp; mat.vertexNode = vec4(e.x.div(3).add(cell.toFloat().sub(1).mul(2 / 3).mul(e.z)), e.y, float(NEAR), e.z);
  const flat = v => varying(v).setInterpolation('flat', 'first'), kf = flat(vec3(A.y.toFloat(), pane.toFloat(), 0)), k = kf.x.mod(16).add(.5).floor(), textured = floor(kf.x.div(16)).mod(2).greaterThan(.5), is = v => k.sub(v).abs().lessThan(.5), vc = flat(pow(rgb, vec3(2.2))), pc = flat(R(6)), nV = varying(app(n0, 0)), P = varying(wp), x = varying(p0.x), lit = varying(lit0()), uv = varying(attribute('vT', 'vec2'));
  mat.colorNode = Fn(() => {
    Discard(max(abs(eV.x), abs(eV.y)).greaterThan(eV.z)); const glass = kf.y.greaterThan(.5); Discard(glass.and(is(3).not()));      // of the see-through parts only the windows
    const V = normalize(at.element(0).xyz.sub(P)), n1 = normalize(nV), back = dot(n1, V).lessThan(-.12), n = normalize(select(back, n1.negate(), n1)), tc = texture(m.tex || blank, uv), bit = b => step(.25, fract(floor(pc.w.div(b).add(.001)).mul(.5)));
    const mask = select(textured, clamp(tc.a.oneMinus().mul(2), 0, 1), float(1)), own = select(textured, tc.rgb, vc), painted = is(1), dark = glass.or(back.and(painted)), col = select(dark, vec3(.018, .020, .022), select(painted, mix(own, select(textured, own.mul(pc.rgb), pc.rgb), mask), own));
    const r = reflect(V.negate(), n), F = pow(max(dot(n, V), 0).oneMinus(), 5).mul(.9).add(.05), metal = select(is(2), float(.75), select(is(9), float(.35), float(0))), shine = select(glass.or(painted.and(back.not())), F, float(0)).add(metal), sky = mix(vec3(.020, .030, .012).mul(lit), skyLookup(normalize(vec3(r.x, max(r.y, .02), r.z))), smoothstep(.02, .14, r.y));
    const light = U.sunCol.mul(max(dot(n, U.sunDir), 0)).mul(1 / Math.PI).add(skyLookup(vec3(0, 1, 0)).mul(n.y.mul(.42).add(.58))).add(lit.mul(n.y.negate().mul(.5).add(.5).mul(.09))).mul(vec3(1.45, .80, .32).mul(lampAt(P.xz).mul(U.night).mul(24)).add(1));
    const day = mix(float(1), float(.055), U.night), blink = step(.5, fract(U.time.mul(1.45))).mul(select(x.lessThan(0), bit(4), bit(8))), run = bit(1).mul(mix(float(1.1), float(.10), U.night));
    const glow = select(is(4), vec3(1, .94, .82).mul(bit(1).mul(U.night.mul(14).add(7))), select(is(5), vec3(1, .018, .010).mul(bit(2).mul(day).mul(5).add(run)), select(is(6), vec3(1, .30, .015).mul(blink.mul(mix(float(1), float(.17), U.night)).mul(8)), vec3(0))));
    return vec4(col.mul(light).mul(metal.oneMinus()).add(sky.mul(shine)).add(glow), 1);
  })(); return mat;
}
function shapes(m) {                      // the same buffers as in cars.js, with a list of our own
  let s = sets.get(m); if (s) return s; const mat = material(m); s = m.lods.map(L => { const ids = new THREE.InstancedBufferAttribute(new Uint32Array(MOST * 3), 1); ids.gpuType = THREE.IntType; ids.setUsage(THREE.DynamicDrawUsage); const p = L.mesh.slice(0, 2).map((o, i) => { const g = new THREE.InstancedBufferGeometry(), a = o.geometry, own = i ? ids.clone() : ids; if (i) { own.gpuType = THREE.IntType; own.setUsage(THREE.DynamicDrawUsage); } for (const q in a.attributes) if (q !== 'cid') g.setAttribute(q, a.attributes[q]); g.setAttribute('cid', own); g.setIndex(a.index); g.setDrawRange(a.drawRange.start, a.drawRange.count); g.boundingSphere = a.boundingSphere; g.instanceCount = 0; const e = new THREE.Mesh(g, mat); e.frustumCulled = false; e.matrixAutoUpdate = false; e.visible = false; scene.add(e); return { e, ids: own, pane: o.material === m.mats[1] ? 1 : 0 }; }); return { p, n: 0 }; }); sets.set(m, s); return s;
}
const v = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), Y = new THREE.Vector3();
// cells: [{ p, d, x, y }] in the vehicle's own frame: middle of the glass, direction of the glance thrown back, half width and height of the view (tangents). list: [distance, body] nearest first
export function aimRear(body, cells, list) {
  target(); if (!scene) { scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(); cam.matrixAutoUpdate = false; } for (const s of sets.values()) for (const l of s) l.n = 0; n = 0; live = !!cells; if (!cells) return; Y.set(0, 1, 0).applyQuaternion(body.quat);
  cells.forEach((q, i) => { if (!q) return; c.set(...q.d).applyQuaternion(body.quat).normalize(); a.crossVectors(c, Y).normalize(); b.crossVectors(a, c); v.set(...q.p).applyQuaternion(body.quat).add(body.pos); at.array[i].set(v.x, v.y, v.z, 1 / q.x); right.array[i].set(a.x, a.y, a.z, 1 / q.y); up.array[i].set(b.x, b.y, b.z, 0); ahead.array[i].set(c.x, c.y, c.z, 0);
    let k = 0; for (const [, o] of list) { if (k >= MOST) break; const h = o.model.h, r = Math.max(h.hi[2], -h.lo[2]) + .3; a.copy(right.array[i]); c.copy(ahead.array[i]); v.copy(o.pos).sub(at.array[i]); const z = v.dot(c); if (z < -r || Math.abs(v.dot(a)) - r * Math.hypot(1, q.x) > Math.max(z, 0) * q.x) continue; const L = shapes(o.model), l = L[Math.min(z < 26 ? 1 : z < 60 ? 2 : 3, L.length - 1)]; for (const e of l.p) e.ids.array[l.n] = o.id + i * ID + e.pane * ID * 4; l.n++; n++; k++; } });
}
// the buildings behind: the town's own meshes (city.js) with a plain material. Every stretch is drawn three times, once for each cell; which cell follows from the number of the copy, whatever number it starts at
const REACH = PHONE ? 170 : 260, MOSTP = 48, houses = new Map(); let wall, near = [], turn = 0;
function wallMaterial() {
  const mat = new THREE.NodeMaterial(); mat.side = THREE.FrontSide; mat.lights = false; mat.fog = false; const c = instanceIndex.toInt().mod(3), p0 = attribute('position', 'vec3'), e = eyed(p0, c), eV = varying(e), P = varying(p0), n0 = varying(attribute('normal', 'vec4').xyz), flat = v => varying(v).setInterpolation('flat', 'first'), worn = undress(), kd = flat(worn.at.z), C = varying(worn.hue.rgb), lit = varying(lit0());
  mat.positionNode = p0; mat.vertexNode = vec4(e.x.div(3).add(c.toFloat().sub(1).mul(2 / 3).mul(e.z)), e.y, float(NEAR), e.z); const is = v => kd.sub(v).abs().lessThan(.5);
  mat.colorNode = Fn(() => { Discard(max(abs(eV.x), abs(eV.y)).greaterThan(eV.z)); const n = normalize(n0), glass = is(K.glass).or(is(K.shopGlass)), col = select(glass, vec3(.030, .036, .042), select(is(K.sign), vec3(.42, .40, .38), C)), V = normalize(at.element(0).xyz.sub(P)), r = reflect(V.negate(), n), sky = skyLookup(normalize(vec3(r.x, max(r.y, .05), r.z)));
    const light = U.sunCol.mul(max(dot(n, U.sunDir), 0)).mul(1 / Math.PI).add(skyLookup(vec3(0, 1, 0)).mul(n.y.mul(.42).add(.58))).add(lit.mul(n.y.negate().mul(.5).add(.5).mul(.09))).mul(vec3(1.45, .80, .32).mul(lampAt(P.xz).mul(U.night).mul(24)).add(1));
    return vec4(col.mul(light).add(select(glass, sky.mul(.25), vec3(0))), 1); })(); return mat;
}
const copyOf = o => { let e = houses.get(o.geometry); if (e) return e; const g = new THREE.BufferGeometry(), s = o.geometry; for (const q in s.attributes) g.setAttribute(q, s.attributes[q]); g.setIndex(s.index); g.boundingSphere = s.boundingSphere; g.lean = true; e = ranged('', g, MOSTP, wall ||= wallMaterial()); e._mergedDrawInstanceCounts.fill(3); scene.add(e); houses.set(s, e); s.addEventListener('dispose', () => { scene.remove(e); houses.delete(s); g.dispose(); }); return e; };
const behind = (s, more = 0) => { const o = s.center, r = s.radius; for (let i = 0; i < 3; i++) { const p = at.array[i], f = ahead.array[i], a = right.array[i], x = o.x - p.x, y = o.y - p.y, z = o.z - p.z; if (x * x + y * y + z * z > (REACH + r + more) ** 2) return false; const d = x * f.x + y * f.y + z * f.z, q = 1 / p.w; if (d > -r && Math.abs(x * a.x + y * a.y + z * a.z) - r * Math.hypot(1, q) < Math.max(d, 0) * q) return true; } return false; };
function town(city) {
  for (const e of houses.values()) e.userData.none(); if (!city) return; if (turn++ % 12 === 0) near = city.children.filter(o => o.isMesh && o.geometry.attributes.bC && o.geometry.boundingSphere && o.geometry.pieces && Math.hypot(o.geometry.boundingSphere.center.x - at.array[0].x, o.geometry.boundingSphere.center.z - at.array[0].z) - o.geometry.boundingSphere.radius < REACH + 60);
  for (const o of near) { if (!o.parent || !o.visible || !o.geometry.pieces || !behind(o.geometry.boundingSphere)) continue; let e = null, k = 0; const lim = Math.min(o.userData.lim ?? 1e9, REACH); for (const p of o.geometry.pieces) { if (k >= MOSTP || !behind(p[2])) continue; const c = p[2].center, a = at.array[0]; if (Math.hypot(c.x - a.x, c.z - a.z) - p[2].radius > lim) continue; e ||= copyOf(o); e.static = settled; e.userData.add(p[0], p[1]); k++; } }
}

export function drawRear(renderer, city) { if (BARE) return;      // after drawCars, which fills in where everybody is
  if (!RT || !live && !n || !Rear.on) return; town(Rear.town ? city : null); for (const s of sets.values()) for (const l of s) for (const { e, ids } of l.p) { e.visible = l.n > 0; e.geometry.instanceCount = l.n; e.static = settled; if (l.n) { ids.needsUpdate = true; R3.r._attributes.update(ids, 1); } }      /* static and sent by hand, as in cars.js */
  const was = renderer.getRenderTarget(), mrt = renderer.getMRT(), al = renderer.getClearAlpha(), col = renderer.getClearColor(new THREE.Color()), auto = renderer.autoClear; renderer.setMRT(null); renderer.autoClear = true; renderer.setClearColor(0, 0); renderer.setRenderTarget(RT); renderer.render(scene, cam); renderer.setRenderTarget(was); renderer.setMRT(mrt); renderer.setClearColor(col, al); renderer.autoClear = auto; 
}
export function warmRear(renderer, city) { if (BARE) return;      // build what the mirrors need behind the loading screen: every model that is loaded, once
  aimRear({ quat: new THREE.Quaternion(), pos: new THREE.Vector3(0, -900, 0) }, null, []); const o = city.children.find(o => o.visible && o.geometry?.pieces && o.geometry.attributes.bC), s = o?.geometry.boundingSphere; if (s) for (let i = 0; i < 3; i++) { at.array[i].set(s.center.x, s.center.y, s.center.z, 1); ahead.array[i].set(0, 0, 1, 0); right.array[i].set(1, 0, 0, 1); } turn = 0;
  for (const m of M.values()) if (m.lods && !m.h.hinge) for (const l of shapes(m).slice(1, 2)) { for (const e of l.p) e.ids.array[0] = e.pane * ID * 4; l.n = 1; n++; } drawRear(renderer, city); turn = 0; for (const s of sets.values()) for (const l of s) l.n = 0; n = 0; 
}
export const Rear = { on: true, town: true, get n() { return n; }, get rt() { return RT; }, sets, houses };
