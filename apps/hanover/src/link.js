// What the game knows about playing together. Nothing here does anything until somebody opens "Play together": then net.js is fetched and fills this in. Everywhere else asks N.on first, so playing alone is the same game as before.
export const N = {
  on: false,          // in a room
  mod: null,          // net.js, once it is there
  ghosts: [],         // the others' vehicles: Cars moved by what arrives, never by the physics here
  feet: [],           // the others on foot, as something that traffic stops for
  snd: [],            // the others' vehicles as audio.js hears traffic
  plane: null,        // one of them in the air, for its engine
  horn: 0,            // how loud their horn is here
  ride: null,         // the vehicle one is a passenger in
  follow: false,      // the cars about are those of another player's game (traffic.js spawns none)
  sig: null,          // the clock of the traffic lights, once it is shared
  near: (x, z, r) => N.ghosts.some(g => (g.p.x - x) ** 2 + (g.p.z - z) ** 2 < r * r) || N.feet.some(f => (f.b.pos.x - x) ** 2 + (f.b.pos.z - z) ** 2 < r * r),
};
let busy = null; export const net = () => N.mod ? Promise.resolve(N.mod) : busy ||= import('./net.js').then(m => { m.init(); return N.mod = m; }).catch(e => { busy = null; throw e; });
