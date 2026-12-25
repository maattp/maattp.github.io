// Numbers shared by the shaders of the sky and by what moves them: heaven.js (stars, mist, dew, the clock of the week), storm.js, fireworks.js. All of them stand at "nothing" on an ordinary day.
import { THREE } from './core.js';
import { uniform } from './fast.js';
const v4 = () => uniform(new THREE.Vector4(0, 0, 0, 0)), v3 = () => uniform(new THREE.Vector3());
export const X = {
  storm: uniform(0), front: uniform(-1e6), tail: uniform(-2e6), gloom: uniform(0), shut: uniform(0), pour: uniform(0), z0: uniform(0),      // a thunderstorm: how much of one there is, where its edge and its end stand (x, metres), how dark it is, how much of the sun it takes away, how hard it rains
  flash: v4(), flashC: v3(), flat: uniform(0), calm: uniform(1),      // a light from far above: where (w: how far it reaches), colour and strength; how much of it the whole sky takes. calm: 0 while one is about, for the temporal pass and the exposure
  bow: uniform(0), ex: v3(), ey: v3(), ez: v3(), dark: uniform(1),      // rainbow; the rows of the turn from the world to the stars; how far from the lights of a town
  metA: v3(), metB: v3(), met: v4(), north: uniform(0),      // a meteor: where it starts, which way, [head, length, brightness, 0]; northern light
  mist: uniform(0), mistO: uniform(new THREE.Vector2()), dew: uniform(0),
};
export const W = { mist: null };      // the map of low ground, made at the first mist
export const MIST = 96, MCELL = 64;
