// Sign sheets of the villages: the shared one of the town (facade.js) is full. One sheet is one texture, one mesh and one draw call.
//   onSheet(sheet('name')) before a village's plots, onSheet() after them. What is built in between by the kit of neustadt.js paints on that sheet.
// fn.big = 2: twice the pixels a board gets at most.
// Its boards are drawn once, when the city is built, and stay; in a town of outer.js only their cases and posts come and go.
import { THREE, U, PHONE, free as drop, squeeze } from './core.js';
import { attribute, texture, uv, vec4, float } from 'three/tsl';
import { pieces } from './chunks.js';
import { K, nearer } from './city.js';
import { Fr, MORE } from './facade.js'; import * as Close from './closeup.js';
export function sheet(name, AT = 2048, AH = 1024) {
  const AS = PHONE ? 2 : 1, cv = new OffscreenCanvas(AT / AS, AH / AS), pen = cv.getContext('2d'), SH = [], done = new Map(); pen.scale(1 / AS, 1 / AS); let top = 0, VS = null; const o = { built: 0, get used() { return top; } };
  const cell = (w, h) => { w = Math.ceil(w); h = Math.ceil(h); let b = null; for (const q of SH) if (q.h >= h && q.h < h * 1.4 + 6 && q.x + w + 6 <= AT && (!b || q.h < b.h)) b = q; if (!b) { const H = Math.ceil(h / 8) * 8; if (top + H > AH) { b = SH.find(q => q.h >= h && q.x + w + 6 <= AT); if (!b) { if (h > 14) return cell(w * .75, h * .75); console.warn('village sign sheet full'); return [0, 0, 8, 8]; } } else { SH.push(b = { x: 0, y: top, h: H }); top += H + 6; } } const r = [b.x, b.y, w, h]; b.x += w + 6; return r; };
  o.paint = (wm, hm, fn, ppm) => { if (o.built) return null; let m = done.get(fn); if (!m) done.set(fn, m = {}); const id = wm.toFixed(1) + 'x' + hm.toFixed(1); if (m[id]) return m[id]; { const b = fn.big || 1; ppm = Math.min(ppm, 460 * b / wm, 190 * b / hm); } const [x, y, w, h] = cell(wm * ppm, hm * ppm); return m[id] = Close.drawn([(x + .5) / AT, (y + .5) / AH, (x + w - .5) / AT, (y + h - .5) / AH], wm, hm, fn, w / wm / AS, () => { pen.save(); pen.beginPath(); pen.rect(x, y, w, h); pen.clip(); pen.translate(x, y); pen.scale(w / wm / 100, h / hm / 100); pen.textAlign = 'center'; pen.textBaseline = 'middle'; pen.lineJoin = 'round'; fn(pen, wm * 100, hm * 100); pen.restore(); }); };
  o.quad = (F, a, b, c, d, n, q, lit) => { if (q && !o.built) { Close.board(q, a, b, c, d, n, lit * (F.dim ?? .4)); (VS ||= Fr.prototype.marks()).quad(a, b, c, d, n, [1, 1, 1], lit * (F.dim ?? .4), [q[0], q[3], q[2], q[3], q[2], q[1], q[0], q[1]]); } };
  // takes the place of Fr.sign on everything built there
  o.sign = function (t0, t1, y0, y1, out, fn, p = {}) { const q = o.paint(t1 - t0, y1 - y0, fn, p.ppm || 46); if (!p.cut && p.th !== 0) this.box(t0 - .03, t1 + .03, y0 - .03, y1 + .03, out - (p.th || .12), out - .004, K.trim, p.c || [.06, .06, .06]); for (const z of p.cut && p.ex && !PHONE ? [0, p.ex] : [0]) o.quad(this, this.p(t0, y0, out + z), this.p(t1, y0, out + z), this.p(t1, y1, out + z), this.p(t0, y1, out + z), this.N, q, p.lit || 0); };
  MORE.push(g => { o.built = 1; if (!VS) return; const t0 = squeeze(cv, { srgb: true, aniso: 16 }) || drop(new THREE.CanvasTexture(cv)); t0.colorSpace = THREE.SRGBColorSpace; t0.flipY = false; t0.anisotropy = 16; t0.generateMipmaps = true; t0.minFilter = THREE.LinearMipmapLinearFilter; const A = attribute('fc', 'vec4'), t = texture(t0, uv()), m = new THREE.MeshStandardNodeMaterial(); m.colorNode = vec4(t.rgb.mul(A.rgb).mul(.82), 1); m.opacityNode = t.a; m.alphaTest = .45; m.roughnessNode = float(.5); m.emissiveNode = t.rgb.mul(A.w).mul(U.night.mul(.9).add(.05)); m.positionNode = nearer(float(3.3)); const q = VS.geo(), w = pieces(new THREE.Mesh(q, m), q.pieces); w.matrixAutoUpdate = false; w.castShadow = false; w.receiveShadow = true; w.name = name; w.userData.d = w.userData.lim = 700; g.add(w); VS = null; done.clear(); });
  return o;
}
const first = sheet('village signs'); export let SHT = first; export const onSheet = s => { SHT = s || first; }, SIGNS = first;
