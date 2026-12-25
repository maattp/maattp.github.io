// A driver for the gravel pit, run inside the page (pit.mjs): takes the pairs of flags in turn, each with a run-up. __bot.go({ max, lazy, skip }) sets P.auto; __bot.fly(seconds) plays that much game as fast as it goes (h.pause must be on).
(() => { const h = __h, P = h.P, B = window.__bot = { i: 0, leg: 0, jam: 0, jumps: [], log: [] }, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  B.go = (o = {}) => import('./src/pitplace.js').then(({ GATES }) => { B.o = o; B.G = GATES; B.i = o.from ?? 0; B.leg = 0; P.auto = c => B.drive(c); });
  B.drive = c => {
    const o = B.o, g = B.G[B.i % B.G.length], s = Math.sin(g[2]), k = Math.cos(g[2]), run = o.run ?? 34, along = -(c.p.x - g[0]) * s - (c.p.z - g[1]) * k, off = (c.p.x - g[0]) * k - (c.p.z - g[1]) * s; let tx, tz, v = o.max ?? 17;
    if (o.still) return { thr: 0, brk: 0, steer: 0 }; if (B.leg === 0) { tx = g[0] + s * run; tz = g[1] + k * run; if (Math.hypot(tx - c.p.x, tz - c.p.z) < 9 || along > -run && along < -10 && Math.abs(off) < -along * .35 && (c.f.x * -s + c.f.z * -k) > .75) B.leg = 1; } if (B.leg === 1) { const q = Math.min(along + 14, 22); tx = g[0] - s * q; tz = g[1] - k * q; if (along > 14 || Math.hypot(c.p.x - g[0], c.p.z - g[1]) > 70) { B.i++; B.leg = 0; B.t = 0; } }
    const dx = tx - c.p.x, dz = tz - c.p.z, a = Math.atan2(dx * c.r.x + dz * c.r.z, dx * c.f.x + dz * c.f.z), d = Math.hypot(dx, dz); if (B.leg === 0) v = Math.min(v, 5 + Math.min(d, 60) * .4); v *= clamp(1.25 - Math.abs(a) * .8, .3, 1); B.t = (B.t || 0) + 1 / 60; if (B.t > 32) { B.i++; B.leg = 0; B.t = 0; }
    if (c.v.length() < .8 && c.on) B.jam += 1 / 60; else B.jam = Math.max(0, B.jam - .1); if (B.back > 0) { B.back -= 1 / 60; return { thr: 0, brk: 1, steer: -clamp(a * 2, -1, 1), hb: false }; } if (B.jam > 1.2) { B.jam = 0; B.back = 1.6; }
    return { steer: clamp(a * 2.2, -1, 1), thr: c.fwd < v ? 1 : 0, brk: c.fwd > v + 4 ? .6 : 0, hb: !!o.slide && Math.abs(a) > .5 && c.fwd > 8 };
  };
  B.sit = async (n, x = 3428, z = -2728, yaw = 3.0) => { if (P.car) h.Play.exit(); const { M, loadModel } = await import('./src/cars.js'); if (!M.get(n)?.h) await loadModel(n); const c = h.Play.add(n, x, z, yaw, 0xc01818); h.Play.enter({ car: c }); c.place(x, z, yaw); B.step(20); return c; };
  B.step = (n, each) => { for (let i = 0; i < n; i++) { h.Play.stepPlay(1 / 60, h.camera); if (each && each() === false) return i; } return n; };
})();
