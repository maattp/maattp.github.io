// Two controllers, one pair of hands: input, movement, aiming help, health.
#include "game.h"
Player pl; Input in; bool two_pads; static float rum_t, rum_s; static bool rum_on;

typedef struct { float x, y; } Stick;
static Stick stick(int port) {        // each pad learns its own reach, because worn sticks fall well short of the full 85
    static float reach[2][2] = { {66, 66}, {66, 66} }; joypad_inputs_t j = joypad_get_inputs(port); float x = j.stick_x, y = j.stick_y; if (port < 2) { reach[port][0] = fminf(84, fmaxf(reach[port][0], fabsf(x))); reach[port][1] = fminf(84, fmaxf(reach[port][1], fabsf(y))); x /= reach[port][0]; y /= reach[port][1]; }
    float l = sqrtf(x*x+y*y); if (l < .11f) return (Stick){0, 0}; float k = fminf(1, (l-.11f)/.86f)/l; return (Stick){ x*k, y*k };
}
void input_rumble(float s, float t) { if (sv.rumble && s >= rum_s*.8f) { rum_t = fmaxf(rum_t, t); rum_s = s; } }
void input_update(float dt) {
    joypad_poll(); bool c0 = joypad_is_connected(0), c1 = joypad_is_connected(1); two_pads = c0 && c1; Input p = in; memset(&in, 0, sizeof in); (void)p;
    int L = sv.swap ? 1 : 0, R = !L; if (!two_pads) L = R = c0 ? 0 : 1;
    joypad_buttons_t hl = joypad_get_buttons_held(L), hr = joypad_get_buttons_held(R), pL = joypad_get_buttons_pressed(L), pR = joypad_get_buttons_pressed(R); Stick a = stick(L), b = stick(R);
    #define P(k) (pL.k || pR.k)
    #define H(k) (hl.k || hr.k)
    if (two_pads) {
        in.mx = a.x; in.my = a.y; in.lx = b.x; in.ly = b.y; in.aim = hl.z; in.fire = hr.z; in.fire_p = pR.z;
        // Only what a thumb or finger reaches with a hand on each middle grip: the sticks, Z, A, B and, at a stretch, Start.
        in.use = hr.a; in.use_p = in.reload_p = pR.a; in.swap_p = pR.b; in.nade_p = pR.start; in.melee_p = pL.b; in.jump_p = pL.a;
        static float ah; static bool arm; if (pL.a) { ah = 0; arm = !pl.crouch; } else if (!hl.a) arm = false; if (arm && (ah += dt) > .3f && pl.ground) { arm = false; in.crouch_p = true; }     // held: crouch, or slide out of a sprint
        // The left thumb has to leave the stick to reach A and B, so the walk carries on as it was until the thumb is back.
        static Stick keep; static float age = 9, ct; static bool coast; float m = sqrtf(a.x*a.x+a.y*a.y), k = sqrtf(keep.x*keep.x+keep.y*keep.y); age += dt;
        if (!coast && m > .4f && (m > k-.1f || age > .2f)) { keep = a; age = 0; } if ((pL.a || pL.b) && age < .3f) { coast = true; ct = 0; }
        if (coast) { ct += dt; if (ct > 1.1f || m > .5f && ct > .15f || (!hl.a && !hl.b && ct > .35f)) { coast = false; age = 9; } else { in.mx = keep.x; in.my = keep.y; in.coast = true; } }
    } else {                          // one pad: stick looks, C buttons walk
        in.lx = b.x; in.ly = b.y; in.mx = (hr.c_right ? 1 : 0)-(hr.c_left ? 1 : 0); in.my = (hr.c_up ? 1 : 0)-(hr.c_down ? 1 : 0); if (in.mx != 0 && in.my != 0) { in.mx *= .75f; in.my *= .75f; } in.aim = hr.r; in.fire = hr.z; in.fire_p = pR.z;
        in.use = hr.a; in.use_p = in.reload_p = pR.a; in.swap_p = pR.b; in.melee_p = pR.l; in.nade_p = pR.d_left; in.jump_p = pR.d_up; in.crouch_p = pR.d_down;
    }
    in.start_p = pL.start; in.a = P(a) || (two_pads && pR.start); in.b = P(b);
    static float rep; static int lastd; int d = a.y > .5f || b.y > .5f || H(d_up) ? 1 : a.y < -.5f || b.y < -.5f || H(d_down) ? 2 : a.x < -.5f || b.x < -.5f || H(d_left) ? 3 : a.x > .5f || b.x > .5f || H(d_right) ? 4 : 0; rep -= dt;
    if (d && (d != lastd || rep <= 0)) { rep = d != lastd ? .38f : .13f; in.up = d == 1; in.dn = d == 2; in.lf = d == 3; in.rt = d == 4; } lastd = d;
    rum_t -= dt; bool on = rum_t > 0 && (rum_s > .7f || (frame_no & 1)); if (on != rum_on) { rum_on = on; for (int i = 0; i < 2; i++) if (joypad_get_rumble_supported(i)) joypad_set_rumble_active(i, on); } if (rum_t <= 0) rum_s = 0;
}

float player_maxhp(void) { return pl.perks >> PK_HIDE & 1 ? 250 : 100; }
void player_reset(void) { memset(&pl, 0, sizeof pl); pl.pos = (vec3)START_POS; pl.yaw = PI; pl.eye = 1.62f; pl.hp = 100; pl.points = 500; pl.nades = 2; pl.stamina = 1; pl.ground = true; pl.hurt_t = 9; }
void player_hurt(float d, vec3 from) {
    if (d <= 0 || pl.down || pl.revive_t > 0 || gm.over || diag.run) return; pl.hp -= d; pl.hurt_t = 0; pl.vig = 1; pl.shake = fmaxf(pl.shake, .55f); vec3 v = vsub(from, pl.pos); pl.hitdir = wrapa(atan2f(v.x, v.z)-pl.yaw); pl.hit_t = 1; input_rumble(1, .22f); snd_play(S_HURT0+(rand() & 1), .8f);
    if (pl.hp > 0) return;
    if (pl.perks >> PK_WIND & 1) { pl.down = true; pl.dead_t = 0; pl.hp = 1; pl.perks = 0; hud_banner("SECOND WIND", COL_CYAN); } else { pl.hp = 0; pl.down = true; gm.over = true; gm.over_t = 0; }
}
// Aiming help: slows the stick over a zombie, follows it a little, and snaps on when the sights come up.
static int assist_target(float *yaw, float *pitch, float cone) {
    int best = -1; float bs = cone; for (int i = 0; i < MAXZ; i++) {
        const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE || (z->state == ZS_RISE && z->t < .8f)) continue; float h = z->crawler ? .28f : z->kind == ZK_HOUND ? .75f : 1.25f*z->scale; vec3 v = vsub(vadd(z->pos, V3(0, h, 0)), cam.pos); float d = vlen(v); if (d > 26 || d < .3f) continue;
        float y = wrapa(atan2f(v.x, v.z)-pl.yaw), p = asinf(CLAMPF(v.y/d, -1.f, 1.f))-pl.pitch, s = sqrtf(y*y+p*p*.6f)+d*.0025f; if (s >= bs) continue; vec3 n; if (raycast(cam.pos, vmul(v, 1/d), d, &n) < d-.35f) continue; bs = s; best = i; *yaw = y; *pitch = p;
    } return best;
}
void player_update(float dt) {
    static bool was_aim; static int lt = -1; static float lty, ltp; float ty = 0, tp = 0; pl.cell = cell_at(vadd(pl.pos, V3(0, .3f, 0)));
    if (pl.down) {
        pl.dead_t += dt; pl.eye = approach(pl.eye, .42f, dt*5); cam.roll = approach(cam.roll, .35f, dt*3); pl.vel = V3(0, pl.vel.y, 0);
        if (!gm.over && pl.dead_t > 5.5f) { pl.down = false; pl.hp = player_maxhp(); pl.revive_t = 2.5f; pl.hurt_t = 9; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && dist2d(zs[i].pos, pl.pos) < 3) zombie_damage(&zs[i], 400, 1, zs[i].pos, V3(0, 0, 1), DM_BLAST); }
    } else {
        // --- look
        float slow = 1; int as = sv.assist; int t = as && (frame_no & 1 || lt >= 0) ? assist_target(&ty, &tp, .16f) : -1;
        if (t >= 0) {
            float d = sqrtf(ty*ty+tp*tp); slow = d < .075f ? (as > 1 ? .55f : .75f) : 1;
            if (t == lt && (fabsf(in.lx)+fabsf(in.ly)+fabsf(in.mx)+fabsf(in.my)) > .1f && d < .11f) { float k = (as > 1 ? .55f : .3f); pl.yaw += CLAMPF(wrapa(ty-lty), -.05f, .05f)*k; pl.pitch += CLAMPF(tp-ltp, -.04f, .04f)*k*.6f; }
        } lt = t; lty = ty; ltp = tp;
        if (in.aim && !was_aim && as && wp.state == WS_READY) { int q = assist_target(&ty, &tp, as > 1 ? .24f : .14f); if (q >= 0) { pl.yaw += ty*.85f; pl.pitch += tp*.8f; lt = -1; } } was_aim = in.aim;
        float zoom = cam.fov/52, sens = .55f+sv.sens*.13f; static float turn; float l = sqrtf(in.lx*in.lx+in.ly*in.ly); turn = approach(turn, l > .93f && wp.ads < .3f ? 1 : 0, dt*4.5f); float cv = l > 0 ? (.38f*l+.62f*l*l*l)/l : 0, base = 2.55f*sens*zoom*slow*(1-.18f*wp.ads);
        pl.yaw = wrapa(pl.yaw-in.lx*cv*base*(1+.55f*turn)*dt); pl.pitch = CLAMPF(pl.pitch+in.ly*cv*base*.68f*(sv.invert ? -1 : 1)*dt, -1.35f, 1.35f);
        // --- move
        bool stride = pl.perks >> PK_STRIDE & 1; static float fwd_t; fwd_t = in.my > .88f && fabsf(in.mx) < .55f ? fwd_t+dt : 0; static float taps; static bool wasf; taps -= dt; bool f = in.my > .8f; bool dbl = false; if (f && !wasf) { if (taps > 0) dbl = true; taps = .32f; } wasf = f;
        bool can = in.my > .7f && !in.aim && !in.fire && wp.state != WS_RELOAD && wp.state != WS_MELEE && wp.state != WS_THROW && pl.slide_t <= 0; if (!pl.sprint && can && pl.stamina > .25f && ((sv.autosprint && fwd_t > .32f) || dbl)) { pl.sprint = true; pl.crouch = false; } static float ago; ago = pl.sprint ? 0 : ago+dt; if (in.coast && can && pl.stamina > 0 && ago < .3f) pl.sprint = true; if (!can || pl.stamina <= 0) pl.sprint = false;
        pl.stamina = CLAMPF(pl.stamina+(pl.sprint ? -dt/(stride ? 9.f : 4.5f) : dt/3.5f), 0, 1);
        if (in.crouch_p) { if (pl.sprint && pl.ground) { pl.slide_t = .62f; pl.crouch = true; pl.vel = vmul(V3(fm_sinf(pl.yaw), 0, fm_cosf(pl.yaw)), stride ? 9.4f : 8.4f); pl.sprint = false; snd_play(S_SWING, .5f); } else pl.crouch = !pl.crouch; }
        if (in.jump_p && pl.ground) { if (pl.crouch) pl.crouch = false; else { pl.vel.y = 4.7f; pl.ground = false; } }
        float sp = (pl.sprint ? 6.3f : pl.crouch ? 2.2f : 4.25f)*(stride ? 1.12f : 1)*GUNS[wp.slot[wp.cur].gun].move*lerpf(1, .62f, wp.ads); float back = in.my < 0 ? .85f : 1; float sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); vec3 w = V3((sy*in.my*back-cy*in.mx)*sp, 0, (cy*in.my*back+sy*in.mx)*sp);
        if (pl.slide_t > 0) { pl.slide_t -= dt; pl.vel.x *= 1-1.7f*dt; pl.vel.z *= 1-1.7f*dt; } else { float k = pl.ground ? dt*12 : dt*2.5f; pl.vel.x = approach(pl.vel.x, w.x, k); pl.vel.z = approach(pl.vel.z, w.z, k); }
        pl.eye = approach(pl.eye, pl.slide_t > 0 ? .78f : pl.crouch ? 1.08f : 1.62f, dt*11); cam.roll = approach(cam.roll, (pl.slide_t > 0 ? .06f : 0)-in.mx*.012f, dt*8);
    }
    pl.vel.y -= 13*dt; float yv = pl.vel.y; pl.pos.x += pl.vel.x*dt; pl.pos.z += pl.vel.z*dt; pl.pos.y += pl.vel.y*dt; move_circle(&pl.pos, .34f, pl.eye+.15f, pl.ground ? .42f : .12f, true);
    float fl = floor_at(pl.pos.x, pl.pos.y+(pl.ground ? .05f : -.1f), pl.pos.z); if (fl < -5) fl = floor_at(pl.pos.x, pl.pos.y+.6f, pl.pos.z); static float step_off;
    if (pl.pos.y <= fl+.001f || (pl.ground && pl.pos.y-fl < .36f && pl.vel.y <= 0)) { float dy = fl-pl.pos.y; if (!pl.ground && yv < -4) { snd_play(S_LAND, CLAMPF(-yv*.1f, .3f, 1)); wp.kickv -= 1.5f; pl.shake = fmaxf(pl.shake, -yv*.02f); } if (pl.ground) step_off = CLAMPF(step_off-dy, -.4f, .4f); pl.pos.y = fl; pl.vel.y = 0; pl.ground = true; } else pl.ground = false;
    step_off = approach(step_off, 0, dt*12);
    float v = sqrtf(sqf(pl.vel.x)+sqf(pl.vel.z)); if (pl.ground && pl.slide_t <= 0) { wp.bob += v*dt*1.75f; pl.step_d += v*dt; if (pl.step_d > (pl.sprint ? 2.5f : 1.75f)) { pl.step_d = 0; snd_play(S_STEP0+rand() % 3, pl.crouch ? .15f : pl.sprint ? .5f : .32f); } } wp.swayx = approach(wp.swayx, pl.ground ? CLAMPF(v/4.2f, 0, 1.6f) : 0, dt*8);
    // --- health
    pl.hurt_t += dt; pl.revive_t -= dt; pl.vig = fmaxf(pl.hp < 45 && !diag.run ? .75f : 0, pl.vig-dt*1.4f); pl.hit_t = fmaxf(0, pl.hit_t-dt); if (!pl.down && pl.hurt_t > 3.6f && pl.hp < player_maxhp()) pl.hp = fminf(player_maxhp(), pl.hp+dt*55); static float hb; hb -= dt; if (!pl.down && pl.hp < 45 && hb <= 0) { hb = .85f; snd_play(S_HEART, .8f); }
    // --- camera
    pl.shake = fmaxf(0, pl.shake-dt*2.2f); float sh = pl.shake*pl.shake*.05f, bob = pl.ground ? fm_sinf(wp.bob*2)*.016f*fminf(1.3f, v/4)*(1-wp.ads*.8f) : 0; const GunSpec *g = &GUNS[wp.slot[wp.cur].gun];
    cam.pos = vadd(pl.pos, V3(0, pl.eye+bob+step_off, 0)); cam.yaw = pl.yaw+srand1()*sh; cam.pitch = pl.pitch+srand1()*sh+wp.kick*.006f; cam.fov = approach(cam.fov, lerpf(52+(pl.sprint ? 4 : pl.slide_t > 0 ? 5 : 0), g->adsfov, smooth(wp.ads)), dt*18);
}
