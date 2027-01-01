// Two controllers, one pair of hands: input, movement, aiming help, health.
#include "game.h"
Player pl; Input in; Mine my; int me;

static Stick stick(int port) {        // each pad learns its own reach, because worn sticks fall well short of the full 85
    static float reach[4][2] = { {66, 66}, {66, 66}, {66, 66}, {66, 66} }; joypad_inputs_t j = joypad_get_inputs(port); float x = j.stick_x, y = j.stick_y; { reach[port][0] = fminf(84, fmaxf(reach[port][0], fabsf(x))); reach[port][1] = fminf(84, fmaxf(reach[port][1], fabsf(y))); x /= reach[port][0]; y /= reach[port][1]; }
    float l = sqrtf(x*x+y*y); if (l < .11f) return (Stick){0, 0}; float k = fminf(1, (l-.11f)/.86f)/l; return (Stick){ x*k, y*k };
}
void input_rumble(float s, float t) { if (sv.rumble && s >= my.rum_s*.8f) { my.rum_t = fmaxf(my.rum_t, t); my.rum_s = s; } }
void input_update(float dt) {
    if (!me || gm.players < 2) joypad_poll(); int p0 = 0, p1 = 1; if (gm.players > 1) duo_pads(&p0, &p1); bool c0 = joypad_is_connected(p0), c1 = p1 >= 0 && joypad_is_connected(p1); two_pads = c0 && c1; memset(&in, 0, sizeof in);
    int L = sv.swap ? p1 : p0, R = sv.swap ? p0 : p1; if (!two_pads) L = R = c0 || p1 < 0 ? p0 : p1; my.pad[0] = L; my.pad[1] = R;
    joypad_buttons_t hl = joypad_get_buttons_held(L), hr = joypad_get_buttons_held(R), pL = joypad_get_buttons_pressed(L), pR = joypad_get_buttons_pressed(R); Stick a = stick(L), b = stick(R);
#ifdef TEST_SCENE
    extern bool demo_on; extern Stick demo_s[2]; extern joypad_buttons_t demo_b[2], demo_was[2]; if (demo_on) { void demo_think(float); demo_think(dt); two_pads = true; a = demo_s[0]; b = demo_s[1]; hl = demo_b[0]; hr = demo_b[1]; pL.raw = hl.raw & ~demo_was[0].raw; pR.raw = hr.raw & ~demo_was[1].raw; }
#endif
    #define P(k) (pL.k || pR.k)
    #define H(k) (hl.k || hr.k)
    if (two_pads) {
        in.mx = a.x; in.my = a.y; in.lx = b.x; in.ly = b.y; in.aim = hl.z; in.fire = hr.z; in.fire_p = pR.z;
        // Each job sits on the hand that is not busy when it is wanted: a left button costs steering, a right one costs aiming. B is easier to hit than A on the right pad, A on the left.
        // Only what a thumb or finger reaches with a hand on each middle grip: the sticks, Z, A, B and, at a stretch, Start.
        in.use = hl.a; in.use_p = pL.a; in.melee_p = pL.b; in.reload_p = pR.b; in.swap_p = pR.a; in.nade_p = pR.start;
        // The left thumb has to leave the stick for the knife, so the walk carries on as it was until the thumb is back.
        float m = sqrtf(a.x*a.x+a.y*a.y), k = sqrtf(my.keep.x*my.keep.x+my.keep.y*my.keep.y); my.age += dt;
        if (!my.coast && m > .4f && (m > k-.1f || my.age > .2f)) { my.keep = a; my.age = 0; } if (pL.b && my.age < .3f) { my.coast = true; my.ct = 0; }
        if (my.coast) { my.ct += dt; if (my.ct > 1.1f || m > .5f && my.ct > .15f || (!hl.b && my.ct > .35f)) { my.coast = false; my.age = 9; } else { in.mx = my.keep.x; in.my = my.keep.y; in.coast = true; } }
    } else {                          // one pad, held by the left and middle grips: the left hand has the D-pad and L, the right one the stick and Z, and reaches over for A, B and C
        in.lx = b.x; in.ly = b.y; in.mx = (hr.d_right ? 1 : 0)-(hr.d_left ? 1 : 0); in.my = (hr.d_up ? 1 : 0)-(hr.d_down ? 1 : 0); if (in.mx != 0 && in.my != 0) { in.mx *= .75f; in.my *= .75f; } in.aim = hr.l; in.fire = hr.z; in.fire_p = pR.z;
        in.use = hr.a; in.use_p = in.reload_p = pR.a; in.swap_p = pR.b; in.melee_p = pR.c_down; in.nade_p = pR.c_left;
    }
    in.start_p = pL.start; in.a = P(a) || (two_pads && pR.start); in.b = P(b);
    int d = a.y > .5f || b.y > .5f || H(d_up) ? 1 : a.y < -.5f || b.y < -.5f || H(d_down) ? 2 : a.x < -.5f || b.x < -.5f || H(d_left) ? 3 : a.x > .5f || b.x > .5f || H(d_right) ? 4 : 0; my.rep -= dt;
    if (d && (d != my.lastd || my.rep <= 0)) { my.rep = d != my.lastd ? .38f : .13f; in.up = d == 1; in.dn = d == 2; in.lf = d == 3; in.rt = d == 4; } my.lastd = d;
    my.rum_t -= dt; bool on = my.rum_t > 0 && (my.rum_s > .7f || (frame_no & 1)); if (on != my.rum_on) { my.rum_on = on; for (int i = 0; i < 2; i++) if (joypad_get_rumble_supported(my.pad[i])) joypad_set_rumble_active(my.pad[i], on); } if (my.rum_t <= 0) my.rum_s = 0;
}

float player_maxhp(void) { return (pl.perks >> PK_HIDE & 1 ? 250 : 100)+gm.armor; }
void player_reset(void) { memset(&pl, 0, sizeof pl); pl.pos = (vec3)START_POS; pl.yaw = PI; pl.eye = 1.62f; pl.hp = 100; pl.points = 500; pl.nades = 2; pl.stamina = 1; pl.ground = true; pl.hurt_t = 9; my.lt = -1; my.mending = -1; my.age = 9; my.sl = V3(.8f, .8f, .8f); my.last = false; my.prompt[0] = 0; my.was_aim = my.coast = false; my.turn = my.step_off = 0; }
void player_hurt(float d, vec3 from) {
    if (d <= 0 || pl.down || pl.revive_t > 0 || gm.over || diag.run) return; pl.hp -= d; pl.hurt_t = 0; pl.vig = 1; pl.shake = fmaxf(pl.shake, .55f); vec3 v = vsub(from, pl.pos); pl.hitdir = wrapa(atan2f(v.x, v.z)-pl.yaw); pl.hit_t = 1; input_rumble(1, .22f); snd_play(S_HURT0+(rand() & 1), .8f);
    if (pl.hp > 0) return; if (gm.players > 1) { coop_down(); return; }
    if (pl.perks >> PK_WIND & 1) { pl.down = true; pl.dead_t = 0; pl.hp = 1; pl.perks = 0; hud_banner("SECOND WIND", COL_CYAN); } else { pl.hp = 0; pl.down = true; gm.over = true; gm.over_t = 0; }
}
// Aiming help: slows the stick over a zombie, follows it a little, and snaps on when the sights come up.
static int assist_target(float *yaw, float *pitch, float cone) {
    int best = -1; float bs = cone; for (int i = 0; i < MAXZ; i++) {
        const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE || (z->state == ZS_RISE && z->t < .8f)) continue; float h = z->crawler ? .28f : z->kind == ZK_HOUND ? .75f : 1.25f*z->scale; vec3 v = vsub(vadd(z->pos, V3(0, h, 0)), cam.pos); float d = vlen(v); if (d > 26 || d < .3f) continue;
        float y = wrapa(atan2f(v.x, v.z)-pl.yaw), p = asinf(CLAMPF(v.y/d, -1.f, 1.f))-pl.pitch, s = sqrtf(y*y+p*p*.6f)+d*.0025f; if (s >= bs) continue; vec3 n; if (raycast(cam.pos, vmul(v, 1/d), d, &n) < d-.35f) continue; bs = s; best = i; *yaw = y; *pitch = p;
    }
    vec3 rp; for (int i = 0; range_aim(i, &rp) || (gm.range && i < 8); i++) { if (!range_aim(i, &rp)) continue; vec3 v = vsub(rp, cam.pos); float d = vlen(v), y = wrapa(atan2f(v.x, v.z)-pl.yaw), p = asinf(CLAMPF(v.y/d, -1.f, 1.f))-pl.pitch, s = sqrtf(y*y+p*p*.6f); if (s < bs) { bs = s; best = 100+i; *yaw = y; *pitch = p; } }
    if (gm.line) { bool sc = wp.ads > .9f && gun_scope(wp.slot[wp.cur].gun); for (int i = 0; line_aim(i, &rp); i++) { if (rp.y < -50) continue; vec3 v = vsub(rp, cam.pos); float d = vlen(v), y = wrapa(atan2f(v.x, v.z)-pl.yaw), p = asinf(CLAMPF(v.y/fmaxf(d, .1f), -1.f, 1.f))-pl.pitch, s = sqrtf(y*y+p*p); if (s > (sc ? .045f : cone*.8f) || s >= bs || raycast(cam.pos, vmul(v, 1/d), d, NULL) < d-.35f) continue; bs = s; best = 300+i; *yaw = y; *pitch = p; } }
    if (gm.duel) { if (duel_aim(&rp)) { vec3 v = vsub(rp, cam.pos); float d = vlen(v), y = wrapa(atan2f(v.x, v.z)-pl.yaw), p = asinf(CLAMPF(v.y/fmaxf(d, .1f), -1.f, 1.f))-pl.pitch; if (d < (gun_scope(wp.slot[wp.cur].gun) && wp.ads > .9f ? 62 : 32) && sqrtf(y*y+p*p*.6f) < cone*cam.fov/52 && raycast(cam.pos, vmul(v, 1/d), d, &(vec3){}) > d-.35f) { best = 200; *yaw = y; *pitch = p; } } }
    return best;
}
void player_update(float dt) {
    float ty = 0, tp = 0; pl.cell = cell_at(vadd(pl.pos, V3(0, .3f, 0)));
    if (pl.down && !my.last) {
        pl.dead_t += dt; pl.eye = approach(pl.eye, .42f, dt*5); cam.roll = approach(cam.roll, .35f, dt*3); pl.vel = V3(0, pl.vel.y, 0);
        if (!gm.over && pl.dead_t > 5.5f && (gm.players < 2 || my.rise)) { pl.down = false; pl.hp = player_maxhp(); pl.revive_t = 2.5f; pl.hurt_t = 9; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && dist2d(zs[i].pos, pl.pos) < 3) zombie_damage(&zs[i], 400, 1, zs[i].pos, V3(0, 0, 1), DM_BLAST); }
    } else {
        // --- look
        float slow = 1; int as = sv.assist; int t = as && (frame_no & 1 || my.lt >= 0) ? assist_target(&ty, &tp, .16f) : -1;
        if (t >= 0) {
            float d = sqrtf(ty*ty+tp*tp); slow = d < (gm.line ? .004f+.055f*sqf(cam.fov/52) : .075f) ? (as > 1 ? .55f : .75f) : 1;
            if (t == my.lt && (fabsf(in.lx)+fabsf(in.ly)+fabsf(in.mx)+fabsf(in.my)) > .1f && d < .11f) { float k = (as > 1 ? .55f : .3f); pl.yaw += CLAMPF(wrapa(ty-my.lty), -.05f, .05f)*k; pl.pitch += CLAMPF(tp-my.ltp, -.04f, .04f)*k*.6f; }
        } my.lt = t; my.lty = ty; my.ltp = tp;
        if (in.aim && !my.was_aim && as && wp.state == WS_READY) { int q = assist_target(&ty, &tp, as > 1 ? .24f : .14f); if (q >= 0) { float k = gm.line ? (as > 1 ? .8f : .6f) : !gm.duel ? 1 : gun_scope(wp.slot[wp.cur].gun) ? .15f : .4f; pl.yaw += ty*.85f*k; pl.pitch += tp*.8f*k; my.lt = -1; } } my.was_aim = in.aim;
        float zoom = cam.fov/52, sens = .55f+sv.sens*.13f; float l = sqrtf(in.lx*in.lx+in.ly*in.ly); my.turn = approach(my.turn, l > .93f && wp.ads < .3f ? 1 : 0, dt*4.5f); float cv = l > 0 ? (.38f*l+.62f*l*l*l)/l : 0, base = 2.55f*sens*zoom*slow*(1-.18f*wp.ads);
        pl.yaw = wrapa(pl.yaw-in.lx*cv*base*(1+.55f*my.turn)*dt); pl.pitch = CLAMPF(pl.pitch+in.ly*cv*base*.68f*(sv.invert ? -1 : 1)*dt, -1.35f, 1.35f);
        // --- move
        bool stride = pl.perks >> PK_STRIDE & 1; my.fwd_t = in.my > .88f && fabsf(in.mx) < .55f ? my.fwd_t+dt : 0; my.taps -= dt; bool f = in.my > .8f; bool dbl = false; if (f && !my.wasf) { if (my.taps > 0) dbl = true; my.taps = .32f; } my.wasf = f;
        bool can = !pl.down && in.my > .7f && !in.aim && !in.fire && wp.state != WS_RELOAD && wp.state != WS_MELEE && wp.state != WS_THROW; if (!pl.sprint && can && pl.stamina > .25f && ((sv.autosprint && my.fwd_t > .32f) || dbl)) pl.sprint = true; my.ago = pl.sprint ? 0 : my.ago+dt; if (in.coast && can && pl.stamina > 0 && my.ago < .3f) pl.sprint = true; if (!can || pl.stamina <= 0) pl.sprint = false;
        pl.stamina = CLAMPF(pl.stamina+(pl.sprint ? -dt/(stride ? 9.f : 4.5f) : dt/3.5f), 0, 1);
        float sp = (pl.sprint ? 6.3f : 4.25f)*(stride ? 1.12f : 1)*(1+gm.feet)*GUNS[wp.slot[wp.cur].gun].move*lerpf(1, .62f, wp.ads); float back = in.my < 0 ? .85f : 1; float sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); vec3 w = V3((sy*in.my*back-cy*in.mx)*sp, 0, (cy*in.my*back+sy*in.mx)*sp);
        { float k = pl.ground ? dt*12 : dt*2.5f; pl.vel.x = approach(pl.vel.x, w.x, k); pl.vel.z = approach(pl.vel.z, w.z, k); }
        if (my.last) { pl.vel.x *= .2f; pl.vel.z *= .2f; } pl.eye = approach(pl.eye, my.last ? .8f : 1.62f, dt*(my.last ? 5 : 11)); cam.roll = approach(cam.roll, my.last ? .14f : -in.mx*.012f, dt*8);
    }
    pl.vel.y -= 13*dt; float yv = pl.vel.y, y0 = pl.pos.y; pl.pos.x += pl.vel.x*dt; pl.pos.z += pl.vel.z*dt; pl.pos.y += pl.vel.y*dt;
    if (!pl.ground) pl.pos.y = fmaxf(pl.pos.y, floor_at(pl.pos.x, y0-.1f, pl.pos.z));        // or for one frame the floor it sank into is a wall, and pushes it out of the map
    move_circle(&pl.pos, .34f, pl.eye+.15f, pl.ground ? .42f : .12f, true);
    float fl = floor_at(pl.pos.x, pl.ground ? pl.pos.y+.05f : fmaxf(pl.pos.y, y0)-.1f, pl.pos.z);     // from where the fall began this frame: a fast one is through the floor by now
    if (fl < -5) fl = floor_at(pl.pos.x, pl.pos.y+.6f, pl.pos.z); if (fl < -5 && !gm.train) { int n = node_at(pl.pos); if (n >= 0 && pl.pos.y < node[n].y/32.f) pl.pos = V3(node[n].x/32.f, fl = node[n].y/32.f, node[n].z/32.f); }
    if (pl.pos.y <= fl+.001f || (pl.ground && pl.pos.y-fl < .36f && pl.vel.y <= 0)) { float dy = fl-pl.pos.y; if (!pl.ground && yv < -4) { snd_play(S_LAND, CLAMPF(-yv*.1f, .3f, 1)); wp.kickv -= 1.5f; pl.shake = fmaxf(pl.shake, -yv*.02f); } if (pl.ground) my.step_off = CLAMPF(my.step_off-dy, -.4f, .4f); pl.pos.y = fl; pl.vel.y = 0; pl.ground = true; } else pl.ground = false;
    my.step_off = approach(my.step_off, 0, dt*12);
    float v = sqrtf(sqf(pl.vel.x)+sqf(pl.vel.z)); if (pl.ground) { wp.bob += v*dt*1.75f; pl.step_d += v*dt; if (pl.step_d > (pl.sprint ? 2.5f : 1.75f)) { pl.step_d = 0; snd_play(S_STEP0+rand() % 3, pl.sprint ? .5f : .32f); } } wp.swayx = approach(wp.swayx, pl.ground ? CLAMPF(v/4.2f, 0, 1.6f) : 0, dt*8);
    // --- health
    pl.hurt_t += dt; pl.revive_t -= dt; pl.vig = fmaxf(pl.hp < 45 && !diag.run ? .75f : 0, pl.vig-dt*1.4f); pl.hit_t = fmaxf(0, pl.hit_t-dt); if (!pl.down && pl.hurt_t > (gm.line ? 4.2f : 3.6f) && pl.hp < player_maxhp()) pl.hp = fminf(player_maxhp(), pl.hp+dt*(gm.line ? 32 : 55)); my.hb -= dt; if (!pl.down && pl.hp < 45 && my.hb <= 0) { my.hb = .85f; snd_play(S_HEART, .8f); }
    // --- camera
    pl.shake = fmaxf(0, pl.shake-dt*2.2f); float sh = pl.shake*pl.shake*.05f, bob = pl.ground ? fm_sinf(wp.bob*2)*.016f*fminf(1.3f, v/4)*(1-wp.ads*.8f) : 0; const GunSpec *g = &GUNS[wp.slot[wp.cur].gun];
    cam.pos = vadd(pl.pos, V3(0, pl.eye+bob+my.step_off, 0)); cam.yaw = pl.yaw+srand1()*sh; cam.pitch = pl.pitch+srand1()*sh+wp.kick*.006f; cam.fov = approach(cam.fov, lerpf(52+(pl.sprint ? 4 : 0), gm.line && gun_scope(wp.slot[wp.cur].gun) ? 14 : g->adsfov, smooth(wp.ads)), dt*18);
}
