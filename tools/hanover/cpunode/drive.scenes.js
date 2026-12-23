//--setup      steps by hand, 1/60 s a picture; fr(n) runs n of them and draws only the last five
window.h = __h; const r = h.renderer; r.setAnimationLoop(null); await new Promise(f => setTimeout(f, 300)); let T = performance.now() + 1000, full = true; const pr = h.post.render.bind(h.post); h.post.render = f => full ? pr(f) : f(); window.fr = async n => { for (let i = 0; i < n; i++) { full = i >= n - 5; T += 1000 / 60; h.frame(T); if (full) await r.backend.device.queue.onSubmittedWorkDone(); } };
h.S.tod = 15; h.Play.enter({ car: h.P.home }); h.P.idle = -1e9; return h.P.car.s.n
//--side
const P = h.P, c = P.car; c.v.copy(c.f).multiplyScalar(12); P.auto = () => ({ thr: .3, brk: 0, steer: 0 }); P.ox = 1.5; P.oy = -.02; P.zoom = .75; await fr(30); return __pic()
//--errors
return JSON.stringify(h.errors)
