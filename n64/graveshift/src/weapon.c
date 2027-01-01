// Guns: numbers, firing, reload animation and the first-person view.
#include "game.h"
#include "gun_gen.h"
//  name, overcharged name, damage, rounds/min, reload s, hip spread (rad), kick, sight fov, sight time, move, headshot x, mag, reserve, pellets, bodies pierced, automatic, shell by shell, box only, held at (right, down, forward)
const GunSpec GUNS[NGUN] = {
    { "KESTREL .45", "FALCON'S FURY", 42, 430, 1.45f, .020f, .9f, 42, .16f, 1.0f, 2.6f, 8, 80, 1, 1, 0, 0, 0, {.105f, -.125f, .34f} },
    { "VIPER .357", "KING COBRA", 240, 190, 2.4f, .022f, 2.3f, 40, .18f, .98f, 3.0f, 6, 72, 1, 2, 0, 0, 0, {.105f, -.130f, .34f} },
    { "WASP-9", "THE HORNET", 56, 850, 2.0f, .034f, .62f, 42, .16f, 1.0f, 2.2f, 32, 256, 1, 1, 1, 0, 0, {.115f, -.150f, .30f} },
    { "STAG 12", "WHITE HART", 60, 84, .46f, .055f, 2.6f, 44, .22f, .95f, 1.5f, 7, 63, 8, 1, 0, 1, 0, {.120f, -.150f, .26f} },
    { "BRUTE DB", "HADES", 70, 230, 2.1f, .080f, 3.4f, 45, .20f, .97f, 1.4f, 2, 64, 10, 2, 0, 0, 0, {.120f, -.140f, .32f} },
    { "RANGER M1", "THE VETERAN", 118, 360, 1.9f, .024f, 1.35f, 36, .20f, .95f, 2.8f, 8, 112, 1, 2, 0, 0, 0, {.115f, -.145f, .26f} },
    { "HALBERD AR", "VALKYRIE", 78, 720, 2.0f, .030f, .72f, 36, .19f, .96f, 2.4f, 30, 270, 1, 1, 1, 0, 0, {.115f, -.155f, .28f} },
    { "VOLK-47", "WINTER WOLF", 104, 610, 2.3f, .034f, .98f, 38, .21f, .94f, 2.3f, 30, 270, 1, 2, 1, 0, 1, {.115f, -.150f, .28f} },
    { "LONGBOW .50", "JUDGEMENT", 900, 52, 2.8f, .070f, 4.2f, 16, .28f, .88f, 3.5f, 5, 55, 1, 6, 0, 0, 1, {.120f, -.160f, .26f} },
    { "HAMMER LMG", "ANVIL OF THOR", 92, 760, 5.0f, .042f, .85f, 40, .32f, .85f, 2.2f, 100, 400, 1, 2, 1, 0, 1, {.125f, -.165f, .28f} },
    { "ARC-9 STORM", "TEMPEST", 1600, 150, 2.6f, .010f, 1.6f, 42, .22f, .93f, 1.0f, 10, 60, 1, 1, 0, 0, 1, {.125f, -.165f, .28f} },
    { "THUMPER", "EARTHSHAKER", 1000, 130, 3.0f, .015f, 2.4f, 44, .24f, .90f, 1.0f, 6, 42, 1, 1, 0, 0, 1, {.125f, -.165f, .28f} },
};
Weapon wp; static Mesh *gm_[4][NGUN];       // without the triangles nobody can see (tools/gunvis.c): held ready, in any movement, out in the world; and flat outlines for the far side of a map
enum { GM_READY, GM_ANY, GM_WORLD, GM_FAR }; static T3DViewport gvp;
typedef struct { vec3 p, v; float t; bool on, shell; float dmg, spin; int own; } Nade; static Nade nd[8];

int weapon_mag(const Slot *s) { int m = GUNS[s->gun].mag+(s->gun == G_LONGBOW ? gm.extra : 0); return s->oc ? m+(m+1)/2 : m; }
int weapon_reserve(const Slot *s) { int m = GUNS[s->gun].reserve; return s->oc ? m*3/2 : m; }
const char *weapon_name(const Slot *s) { return s->oc ? GUNS[s->gun].oc : GUNS[s->gun].name; }
void weapon_init(void) { for (int i = 0; i < NGUN*4; i++) { char b[16]; sprintf(b, "gun%d%s", i % NGUN, (const char *[]){ "", "a", "w", "f" }[i/NGUN]); gm_[i/NGUN][i % NGUN] = mesh_load(b); } gvp = t3d_viewport_create_buffered(FBS*4); t3d_viewport_set_area(&gvp, 0, 0, SCRW, SCRH); }
void nades_reset(void) { memset(nd, 0, sizeof nd); }
void weapon_reset(void) { memset(&wp, 0, sizeof wp); wp.slot[0] = (Slot){ G_KESTREL, GUNS[0].mag, 40, false }; wp.slot[1].gun = -1; wp.state = WS_RAISE; wp.dur = .5f; }
static Slot *cur(void) { return &wp.slot[wp.cur]; }
static void to_state(int s, float d) { wp.state = s; wp.t = 0; wp.dur = d; }

void weapon_give(int gun) {
    Slot n = { gun, 0, 0, false }; n.mag = weapon_mag(&n); n.reserve = weapon_reserve(&n); int at = wp.slot[1].gun < 0 ? 1 : wp.cur;
    for (int i = 0; i < 2; i++) if (wp.slot[i].gun == gun) { at = i; n.oc = wp.slot[i].oc; n.mag = weapon_mag(&n); n.reserve = weapon_reserve(&n); }
    wp.slot[at] = n; wp.cur = at; wp.flash = wp.slide = 0; to_state(WS_RAISE, .45f); snd_play(S_BOLT, .8f);
}
void weapon_set(int gun, bool oc) { Slot n = { gun, 0, 0, oc }; n.mag = weapon_mag(&n); n.reserve = weapon_reserve(&n); wp.slot[0] = n; wp.slot[1].gun = -1; wp.cur = 0; wp.flash = wp.slide = wp.pump = wp.cool = wp.bloom = 0; to_state(WS_RAISE, .22f); snd_play(S_BOLT, .8f); }
void weapon_refill(void) { for (int i = 0; i < 2; i++) if (wp.slot[i].gun >= 0) wp.slot[i].reserve = weapon_reserve(&wp.slot[i]); pl.nades = 4; }

static vec3 muzzle(void) { float a = wp.ads; return vadd(cam.pos, vadd(vmul(cam.f, .75f), vadd(vmul(cam.r, .10f*(1-a)), vmul(cam.u, -.09f+.05f*a)))); }
void explode(vec3 p, float r, float dmg) {
    fx_explosion(p); snd_at(S_BOOM, p, 1.4f); float d = dist2d(p, pl.pos)+fabsf(p.y-pl.pos.y-1)*.5f; if (d < 12) { pl.shake = fmaxf(pl.shake, 1.2f*(1-d/12)); input_rumble(1, .3f); }
    for (int i = 0; i < MAXZ; i++) { Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE) continue; vec3 c = vadd(z->pos, V3(0, .9f, 0)), v = vsub(c, p); float q = vlen(v); if (q > r) continue; vec3 n; vec3 dn = vmul(v, 1/fmaxf(q, .1f)); if (q > .8f && raycast(p, dn, q-.4f, &n) < q-.45f) continue; zombie_damage(z, dmg*(1-.65f*q/r), 1, c, dn, DM_BLAST); }
    if (gm.range) { range_blast(p, r); return; } if (gm.train) { train_blast(p, r); return; } if (gm.line) { line_blast(p, r, dmg); }
    if (gm.duel) { duel_blast(p, r, dmg); return; }
    if (d < r*.6f) player_hurt(28*(1-d/(r*.6f))+6, p);
}
static void arc_fire(float dmg) {
    if (gm.range && range_arc(muzzle())) return;
    vec3 d = cam.f, m = muzzle(), n; float wall = raycast(cam.pos, d, 40, &n); if (gm.duel && duel_arc(m, wall)) return; int hit = -1; float best = 1e9f;
    for (int i = 0; i < MAXZ; i++) { Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE) continue; vec3 v = vsub(vadd(z->pos, V3(0, 1.1f*z->scale, 0)), cam.pos); float q = vlen(v), c = vdot(v, d)/fmaxf(q, .01f); if (q < wall+.6f && c > .975f-.10f/(q+.8f) && q < best) { best = q; hit = i; } }
    if (hit < 0) { vec3 e = vmad(cam.pos, d, wall); fx_arc(m, e); fx_spark(e, 5, RGBA32(150, 230, 255, 255)); return; }
    uint32_t done = 0; vec3 from = m;
    for (int k = 0; k < 8 && hit >= 0; k++) {
        Zombie *z = &zs[hit]; vec3 c = vadd(z->pos, V3(0, 1.1f*z->scale, 0)); fx_arc(from, c); fx_spark(c, 3, RGBA32(150, 230, 255, 255)); done |= 1u << hit; from = c; zombie_damage(z, dmg, 1, c, d, DM_ARC); hit = -1; best = 5.5f;
        for (int i = 0; i < MAXZ; i++) if (!(done >> i & 1) && zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) { float q = vlen(vsub(zs[i].pos, z->pos)); if (q < best) { best = q; hit = i; } }
    }
}
static void fire(void) {
    Slot *s = cur(); const GunSpec *g = &GUNS[s->gun]; s->mag--; bool tap = pl.perks >> PK_TAP & 1; wp.cool = 60.f/g->rpm/(tap ? 1.33f : 1)/(s->gun == G_LONGBOW ? 1+gm.bolt : 1); float dmg = g->dmg*(s->oc ? 2.6f : 1)*(tap ? 1.25f : 1);
    snd_play(S_GUN0+s->gun, .95f); if (s->oc) snd_play(S_OC, .55f); wp.flash = .055f; wp.slide = 1; float k = g->kick*(1-.35f*wp.ads); wp.kickv += 2.6f+k*1.6f; pl.pitch += k*.0085f*(.8f+.4f*frand()); pl.yaw += k*.0042f*srand1(); input_rumble(CLAMPF(k*.35f, .2f, 1), .06f+.02f*k);
    if (s->gun == G_STAG) wp.pump = 1; if (s->gun == G_LONGBOW) wp.pump = 1;
    vec3 rt = muzzle(); range_shot(); if (gm.duel) duel_fired();
    if (s->gun == G_STORM) { arc_fire(dmg); return; }
    if (s->gun == G_THUMPER) { for (int i = 0; i < 8; i++) if (!nd[i].on) { nd[i] = (Nade){ rt, vadd(vmul(cam.f, 24), V3(0, 1.6f, 0)), 3, true, true, dmg, 0, me }; break; } return; }
    float spr = (g->spread*(1-wp.ads*(g->pellets > 1 ? .35f : .94f))+wp.bloom*.03f); int nh = 0; uint32_t credited = 0;
    for (int p = 0; p < g->pellets; p++) {
        float a = frand()*2*PI, q = sqrtf(frand())*spr*(gfx_aspect() > 1.5f ? 1 : 1); vec3 d = vadd(cam.f, vadd(vmul(cam.r, fm_cosf(a)*q), vmul(cam.u, fm_sinf(a)*q))); d = vmul(d, 1/vlen(d)); vec3 n; float w = raycast(cam.pos, d, gm.line ? 95 : 60, &n); ZHit h[6]; int c = gm.line ? 0 : zombie_ray(cam.pos, d, w, h, 6), left = g->pen+(s->oc ? 1 : 0); float dm = dmg, end = w;
        for (int i = 0; i < c && left > 0; i++, left--) { Zombie *z = &zs[h[i].z]; vec3 at = vmad(cam.pos, d, h[i].t); float m = h[i].zone == 2 ? g->head : h[i].zone == 0 ? .75f : 1; if (g->pellets > 1) m *= CLAMPF(1.25f-h[i].t/16, .25f, 1.f); fx_blood(at, d, g->pellets > 1 ? .5f : 1); if (!(credited >> h[i].z & 1)) { credited |= 1u << h[i].z; if (z->state != ZS_DIE) game_points(10); } nh = h[i].zone == 2 ? 2 : nh ? nh : 1; zombie_damage(z, dm*m, h[i].zone, at, d, DM_BULLET); dm *= .75f; if (left == 1) end = h[i].t; }
        if (gm.train && left > 0) { float t; int q, zn; if ((q = train_ray(cam.pos, d, end, &t, &zn)) >= 0) { train_hit(q); nh = nh ? nh : 1; end = t; } if (end == w && w < 60 && cam.pos.y+d.y*w < .1f) { if (p < 3) fx_spark(vmad(cam.pos, d, w), 2, RGBA32(214, 190, 150, 255)); w = 60; } }
        if (gm.duel) { float t; int zn; if (duel_ray(me, cam.pos, d, end, &t, &zn)) { int k = duel_hit(s->gun, zn, vmad(cam.pos, d, t), d, t); nh = k > nh ? k : nh; end = t; } if (gm.over) break; }
        if (gm.line) nh = line_shot(s->gun, cam.pos, d, w, left, &end);
        if (gm.range) for (int q, zn; left > 0; left--) { float t; if ((q = range_ray(cam.pos, d, w, &t, &zn)) < 0) break; range_hit(q, zn, vmad(cam.pos, d, t)); nh = zn == 2 ? 2 : nh ? nh : 1; if (left == 1) end = t; }
        if (end == w && w < (gm.line ? 95 : 60)) { vec3 at = vmad(cam.pos, d, w); if (p < 4) fx_impact(at, n); if (!p) snd_at(S_IMPACT, at, .5f); }
        if (p < 3) fx_tracer(rt, vmad(cam.pos, d, end), s->oc ? RGBA32(120, 255, 236, 210) : RGBA32(255, 226, 150, 170), .014f);
    }
    if (nh) { if (!gm.line) hud_marker(nh); snd_play(S_MARKER, nh == 2 ? .8f : .55f); if (nh == 2) snd_play(S_HEAD, .6f); }
    wp.bloom = fminf(1, wp.bloom+.22f);
    if (s->gun != G_BRUTE && s->gun != G_VIPER) fx_casing(vadd(cam.pos, vadd(vmul(cam.f, .34f), vadd(vmul(cam.r, .10f*(1-wp.ads)+.03f), vmul(cam.u, -.10f+.05f*wp.ads)))), vadd(vmul(cam.r, 1.8f+frand()), V3(0, 1.8f+frand(), 0)));
}
static void melee(void) {
    if (gm.duel) { duel_melee(); return; } if (gm.line) { line_melee(); return; }
    const Zombie *b = NULL; float best = 2.1f; for (int i = 0; i < MAXZ; i++) { const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE) continue; vec3 v = vsub(z->pos, pl.pos); float d = sqrtf(v.x*v.x+v.z*v.z); if (d < best && fabsf(v.y) < 1.4f && (v.x*fm_sinf(pl.yaw)+v.z*fm_cosf(pl.yaw))/fmaxf(d, .1f) > .72f) { best = d; b = z; } }
    if (b) { vec3 at = vadd(b->pos, V3(0, b->crawler ? .3f : 1.3f, 0)); game_points(10); fx_blood(at, cam.f, 1.6f); zombie_damage((Zombie *)b, 160, 1, at, cam.f, DM_MELEE); snd_play(S_STAB, .9f); hud_marker(1); input_rumble(.8f, .1f); }
}
static void throw_nade(void) { for (int i = 0; i < 8; i++) if (!nd[i].on) { pl.nades--; nd[i] = (Nade){ vadd(cam.pos, vadd(vmul(cam.f, .4f), vmul(cam.r, -.15f))), vadd(vadd(vmul(cam.f, 13), V3(0, 3.2f, 0)), vmul(pl.vel, .5f)), 1.9f, true, false, 900+gm.round*60, 0, me }; break; } }
void nades_update(float dt) {
    for (int i = 0; i < 8; i++) if (nd[i].on) {
        Nade *n = &nd[i]; n->t -= dt; n->spin += dt*9; n->v.y -= (n->shell ? 7 : 12)*dt; float sp = vlen(n->v), l = sp*dt; vec3 d = vmul(n->v, 1/fmaxf(sp, .01f)), nn; float t = raycast(n->p, d, l+.05f, &nn); bool boom = n->t <= 0; ZHit h;
        if (n->shell && zombie_ray(n->p, d, l+.1f, &h, 1)) boom = true; if (gm.range && n->shell) { float rt; int zn; if (range_ray(n->p, d, l+.1f, &rt, &zn) >= 0) boom = true; } if (gm.train && n->shell) { float rt; int zn; if (train_ray(n->p, d, l+.1f, &rt, &zn) >= 0) boom = true; } if (gm.duel && n->shell) { float rt; int zn; if (duel_ray(n->own, n->p, d, l+.1f, &rt, &zn)) { boom = true; n->p = vmad(n->p, d, rt); } }
        if (t < l+.05f) { n->p = vmad(n->p, d, fmaxf(0, t-.05f)); if (n->shell) boom = true; else { float k = vdot(n->v, nn); if (k < -1.5f) snd_at(S_BOUNCE, n->p, .5f); n->v = vmul(vmad(n->v, nn, -1.42f*k), nn.y > .5f ? .62f : .75f); } } else n->p = vmad(n->p, n->v, dt);
        if (boom) { n->on = false; if (gm.players > 1) ply(n->own); explode(vadd(n->p, V3(0, .1f, 0)), n->shell ? 3.6f : 4.6f, n->dmg); }
    }
}
void nades_draw(void) { bool any = false; for (int i = 0; i < 8; i++) if (nd[i].on) { if (!any) { mode_lit(node_light(nd[i].p), V3(0, 0, 0)); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1))); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); any = true; } T3DMat4FP *m = gfx_mat(); float R[9]; gfx_euler(R, nd[i].spin, nd[i].spin*.7f, 0); gfx_trs(m, R, nd[i].p, (nd[i].shell ? .7f : 1.f)/256); t3d_matrix_push(m); rspq_block_run(m_grenade->blk[0]); t3d_matrix_pop(1); } }

void weapon_update(float dt) {
    Slot *s = cur(); const GunSpec *g = &GUNS[s->gun]; float rl = pl.perks >> PK_HANDS & 1 ? .5f : 1; wp.t += dt; wp.cool -= dt; wp.flash -= dt; float before = wp.t-dt;
    wp.slide = fmaxf(0, wp.slide-dt*(g->autofire ? 14 : 9)); if (wp.pump > 0) { float o = wp.pump; wp.pump -= dt*(s->gun == G_LONGBOW ? 1.25f*(1+gm.bolt) : 1.9f); if (o > .72f && wp.pump <= .72f) snd_play(S_PUMP, .7f); }
    wp.bloom = fmaxf(0, wp.bloom-dt*2.6f); wp.kickv -= wp.kick*340*dt; wp.kickv *= expf(-20*dt); wp.kick += wp.kickv*dt;
    bool busy = wp.state != WS_READY; bool aim = in.aim && (!pl.down || my.last) && (wp.state == WS_READY || wp.state == WS_RAISE) && !pl.sprint && !(s->gun == G_LONGBOW && wp.pump > .15f && !gm.steady); wp.ads = CLAMPF(wp.ads+(aim ? dt : -dt)/g->adstime, 0, 1); wp.sprint = approach(wp.sprint, pl.sprint && !busy ? 1 : 0, dt*11);
    if (pl.down && !my.last) return;
#define AT(f) (before < (f)*wp.dur && wp.t >= (f)*wp.dur)
    switch (wp.state) {
    case WS_READY:
        if (in.melee_p) { to_state(WS_MELEE, .52f); snd_play(S_SWING, .8f); break; }
        if (in.nade_p) { if (pl.nades > 0) { to_state(WS_THROW, .62f); snd_play(S_PIN, .7f); break; } snd_play(S_DENY, .4f); }
        if (in.swap_p && wp.slot[!wp.cur].gun >= 0) { to_state(WS_LOWER, .20f); break; }
        if (s->mag > 0 && wp.cool <= 0 && wp.pump <= .1f && (g->autofire ? in.fire : in.fire_p) && wp.sprint < .35f) { fire(); if (s->mag == 0) wp.cool += .12f; }
        else if (in.fire_p && s->mag == 0 && s->reserve == 0) snd_play(S_DRY, .7f);
        if (s->mag < weapon_mag(s) && s->reserve > 0 && wp.pump <= 0 && ((in.reload_p) || (s->mag == 0 && wp.cool <= 0))) { to_state(WS_RELOAD, g->reload*rl); if (g->shells) wp.dur += .18f; }
        break;
    case WS_RELOAD:
        if (in.swap_p && wp.slot[!wp.cur].gun >= 0) { to_state(WS_LOWER, .20f); break; } if (in.melee_p) { to_state(WS_MELEE, .52f); snd_play(S_SWING, .8f); break; }
        if (g->shells) {
            if (AT(.75f)) { snd_play(S_SHELL, .8f); s->mag++; s->reserve--; }
            if (wp.t >= wp.dur) { if (s->mag >= weapon_mag(s) || s->reserve <= 0 || in.fire) { to_state(WS_READY, 0); wp.pump = .8f; } else { wp.t = 0; wp.dur = g->reload*rl; } }
        } else {
            if (AT(.20f)) snd_play(S_MAGOUT, .8f); if (AT(.64f)) snd_play(S_MAGIN, .9f); if (AT(.84f)) snd_play(S_BOLT, .8f);
            if (AT(.70f)) { int n = weapon_mag(s)-s->mag; if (n > s->reserve) n = s->reserve; s->mag += n; s->reserve -= n; }
            if (wp.t >= wp.dur) to_state(WS_READY, 0);
        } break;
    case WS_LOWER: if (wp.t >= wp.dur) { wp.cur = !wp.cur; wp.pump = 0; to_state(WS_RAISE, .30f); snd_play(S_BOLT, .45f); } break;
    case WS_RAISE: if (wp.t >= wp.dur) to_state(WS_READY, 0); break;
    case WS_MELEE: if (AT(.28f)) melee(); if (wp.t >= wp.dur) to_state(WS_READY, 0); break;
    case WS_THROW: if (AT(.55f)) { throw_nade(); snd_play(S_SWING, .5f); } if (wp.t >= wp.dur) to_state(WS_READY, 0); break;
    case WS_DRINK: if (wp.t >= wp.dur) to_state(WS_RAISE, .3f); break;
    }
}

// ------------------------------------------------------------------ drawing
static float bump(float t, float a, float b, float c, float d) { return t < a || t > d ? 0 : t < b ? smooth((t-a)/(b-a)) : t > c ? 1-smooth((t-c)/(d-c)) : 1; }
static void gun_mode(int mat, bool oc) {
    static const uint8_t K[3] = { 104, 26, 0 }; rdpq_set_prim_color(oc && mat < 2 ? RGBA32(mat ? 30 : 40, mat ? 104 : 190, mat ? 96 : 176, 255) : RGBA32(K[mat], K[mat], K[mat]+(mat ? 0 : 8), 255));
}
static void parts(const Mesh *m, bool oc, const float R0[9], vec3 p0, float scale, const vec3 *off, const float (*rot)[3], uint32_t hide, vec3 l) {
    int lastg = -1, lastm = -1; T3DMat4FP *mt = NULL;
    for (int i = 0; i < m->n; i++) {
        int g = m->tab[i].mat>>2, k = m->tab[i].mat & 3; if (hide >> g & 1) continue;
        if (g != lastg) {
            if (mt) t3d_matrix_pop(1); mt = gfx_mat(); float R[9], q[9]; vec3 o = off ? off[g] : V3(0, 0, 0), p = p0; for (int a = 0; a < 3; a++) for (int j = 0; j < 3; j++) p.v[j] += R0[a*3+j]*o.v[a]*scale;
            if (rot && (rot[g][0] != 0 || rot[g][1] != 0 || rot[g][2] != 0)) { gfx_euler(q, rot[g][0], rot[g][1], rot[g][2]); for (int a = 0; a < 3; a++) for (int j = 0; j < 3; j++) R[a*3+j] = q[a*3]*R0[j]+q[a*3+1]*R0[3+j]+q[a*3+2]*R0[6+j]; } else memcpy(R, R0, sizeof R);
            gfx_trs(mt, R, p, scale/1024); t3d_matrix_push(mt); lastg = g;
        }
        if (k != lastm) { rdpq_sync_pipe(); gun_mode(k, oc); if (k == 2) { uint8_t w[4] = { 255, 255, 255, 255 }; t3d_light_set_ambient(w); } else if (lastm == 2 || lastm < 0) { uint8_t a[4] = { CLAMPF(l.x*132, 0, 255), CLAMPF(l.y*132, 0, 255), CLAMPF(l.z*144, 0, 255), 255 }; t3d_light_set_ambient(a); } lastm = k; }
        rspq_block_run(m->blk[i]);
    }
    if (mt) t3d_matrix_pop(1);
}
static const Mesh *world_gun(int gun, vec3 p) { vec3 v = vsub(p, cam.pos); return gm_[vdot(v, v) > sqf(10*52/cam.fov) ? GM_FAR : GM_WORLD][gun]; }
static void gun_state(vec3 l, vec3 dir) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,SHADE), (0,0,0,1))); rdpq_mode_blender(0); rdpq_mode_fog(0); rdpq_mode_zbuf(true, true); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(sv.aa ? AA_REDUCED : AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_end();
    rdpq_sprite_upload(TILE0, spr[SP_CHROME], &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE }); t3d_fog_set_enabled(false); t3d_state_set_vertex_fx(T3D_VERTEX_FX_SPHERICAL_UV, 32, 32); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK);
    uint8_t d[4] = { CLAMPF(l.x*190, 0, 255), CLAMPF(l.y*176, 0, 255), CLAMPF(l.z*156, 0, 255), 255 }; t3d_light_set_directional(0, d, &(T3DVec3){{dir.x, dir.y, dir.z}}); t3d_light_set_count(1);
}
void weapon_draw_world(int gun, vec3 pos, float yaw, float scale, bool oc) {
    vec3 l = vadd(node_light(pos), V3(.25f, .25f, .25f)); gun_state(l, V3(-.4f, .8f, -.3f)); float R[9]; gfx_rot_y(R, yaw); parts(world_gun(gun, pos), oc, R, pos, scale, NULL, NULL, 0x18, l); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
}
vec3 weapon_draw_held(int gun, bool oc, vec3 pos, const float R[9], float scale, vec3 l) {
    gun_state(l, V3(-.4f, .8f, -.3f)); parts(world_gun(gun, pos), oc, R, pos, scale, NULL, NULL, 0x18, l); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0); const GunGeo *q = &GUNGEO[gun]; return V3(pos.x+(R[3]*q->my+R[6]*q->mz)*scale, pos.y+(R[4]*q->my+R[7]*q->mz)*scale, pos.z+(R[5]*q->my+R[8]*q->mz)*scale);
}
void weapon_draw(void) {
    if (diag.off & DG_GUN) return; Slot *s = cur(); if (s->gun < 0) return; const GunSpec *g = &GUNS[s->gun]; const GunGeo *q = &GUNGEO[s->gun]; float a = smooth(wp.ads); if (q->scope && a > .96f) return;
    vec3 l = node_light(pl.pos); for (int i = 0; i < 3; i++) my.sl.v[i] = approach(my.sl.v[i], l.v[i], .15f); l = my.sl; if (wp.flash > 0) l = vadd(l, V3(.5f, .4f, .2f));
    // hold position, then everything that moves it
    float bobx = fm_sinf(wp.bob)*.010f*(1-a*.85f)*wp.swayx, boby = -fabsf(fm_cosf(wp.bob))*.011f*(1-a*.85f)*wp.swayx; float kz = wp.kick*.055f; if (kz > .06f) kz = .06f;
    vec3 p = V3(lerpf(g->hold[0], 0, a)+bobx, lerpf(g->hold[1], -q->sight, a)+boby-kz*.10f, lerpf(g->hold[2], .27f, a)-kz);
    float dy = wrapa(pl.yaw-my.ly), dp = pl.pitch-my.lp; my.ly = pl.yaw; my.lp = pl.pitch; my.sx = approach(my.sx, CLAMPF(dy*.55f, -.05f, .05f), .25f); my.sy = approach(my.sy, CLAMPF(dp*.5f, -.04f, .04f), .25f);
    float yaw = my.sx*(1-a*.7f)+.030f*(1-a), pitch = -wp.kick*.040f*(1-a*.65f)+my.sy*(1-a*.7f), roll = my.sx*1.2f*(1-a)-.05f*(1-a); p.x += my.sx*.10f*(1-a); 
    vec3 off[5] = {0}; float rot[5][3] = {0}; float t = wp.dur > 0 ? CLAMPF(wp.t/wp.dur, 0, 1) : 1; uint32_t hide = 0;
    float sp = wp.sprint; yaw += sp*.75f; pitch += sp*.32f; p.y -= sp*.045f; p.x -= sp*.03f; roll -= sp*.25f;
    off[2].z = -wp.slide*(s->gun == G_KESTREL ? .034f : s->gun == G_STAG || s->gun == G_BRUTE || s->gun == G_VIPER ? 0 : .040f); if (s->gun == G_KESTREL && s->mag == 0 && wp.state != WS_RELOAD) off[2].z = -.034f;
    if (wp.pump > 0) { float k = bump(1-wp.pump, .18f, .42f, .52f, .80f); if (s->gun == G_STAG) { off[2].z = -.085f*k; off[4].z = -.085f*k; } else { off[2].z = -.07f*k; roll += .22f*k; pitch -= .05f*k; off[3] = V3(-.03f*k, .05f*k, -.02f*k); } }
    if (s->gun == G_VIPER) rot[1][2] = -.628f*(8-s->mag)*0;
    switch (wp.state) {
    case WS_RELOAD:
        if (g->shells) { float k = bump(t, 0, .35f, .65f, 1); roll += .38f; pitch -= .10f; p.y += .02f; off[4] = V3(.02f, -.10f+.09f*k, -.20f+.02f*k); }
        else if (s->gun == G_BRUTE) { float o = bump(t, .06f, .22f, .74f, .88f), h = bump(t, .22f, .36f, .60f, .74f); rot[2][1] = rot[1][1] = .55f*o; off[2] = V3(0, -.02f*o, 0); off[1] = V3(0, .03f*o, -.12f*bump(t, .22f, .3f, .32f, .33f)); roll += .25f*o; pitch -= .20f*o; off[4] = V3(.02f*h, -.12f*h, -.13f*h); rot[4][1] = .4f*o; if (t > .32f && t < .52f) hide |= 2; }
        else { float o = bump(t, 0, .16f, .80f, .96f), h = bump(t, .10f, .20f, .64f, .76f), d = bump(t, .20f, .36f, .46f, .64f); roll += .42f*o; pitch -= .16f*o; yaw -= .10f*o; p.y += .02f*o; off[1] = V3(.02f*d, -.34f*d, -.05f*d); vec3 toMag = V3(0, -.09f, s->gun == G_KESTREL ? 0 : s->gun == G_HAMMER ? -.14f : -.17f); off[4] = vadd(vmul(toMag, h), V3(.02f*d, -.34f*d, -.05f*d)); if (d > .98f) hide |= 2; off[2].z -= .045f*bump(t, .80f, .86f, .88f, .92f); if (s->gun == G_KESTREL && t < .86f && s->mag == 0) off[2].z = -.034f; } break;
    case WS_LOWER: p.y -= .26f*smooth(t); pitch += .7f*smooth(t); break;
    case WS_RAISE: p.y -= .26f*(1-smooth(t)); pitch += .7f*(1-smooth(t)); break;
    case WS_MELEE: { float k = bump(t, 0, .28f, .36f, 1); p.z += .16f*k; p.x -= .16f*k; yaw += .95f*k; roll += .55f*k; p.y += .02f*k; } break;
    case WS_THROW: { float k = bump(t, 0, .3f, .6f, 1); p.y -= .10f*k; p.x += .05f*k; roll -= .4f*k; off[4] = V3(.10f*k, .20f*bump(t, .3f, .55f, .6f, .85f)-.12f*k, .10f*k); } break;
    case WS_DRINK: p.y -= .30f; break;
    }
    if (pl.down) { roll += .5f; p.y -= .03f; }
    // The gun goes first, squeezed into the nearest third of the depth range: nothing can poke through it and the world behind it costs nothing.
    if (view.half) p.x *= 1+.5f*(1-a); t3d_viewport_set_area(&gvp, view.x, view.y, view.w, view.h); t3d_viewport_set_perspective(&gvp, (view.half ? 42 : 50)*PI/180, gfx_aspect(), .05f*RU, 3*RU); const float K = .36f; T3DMat4 pr = gvp.matProj; for (int c = 0; c < 4; c++) pr.m[c][2] = K*pr.m[c][2]+(K-1)*pr.m[c][3];
    t3d_viewport_look_at(&gvp, &(T3DVec3){{0, 0, 0}}, &(T3DVec3){{0, 0, -1}}, &(T3DVec3){{0, 1, 0}}); t3d_viewport_set_projection_matrix(&gvp, &pr); t3d_viewport_attach(&gvp);
    gun_state(l, V3(-.45f, .80f, .40f)); float R[9]; gfx_euler(R, PI+yaw, pitch, roll); vec3 pos = V3(p.x, p.y, -p.z); parts(gm_[wp.state == WS_READY && !pl.down ? GM_READY : GM_ANY][s->gun], s->oc, R, pos, 1, off, rot, hide, l);
    vec3 mz = pos; float mo[3] = { 0, q->my, q->mz }; for (int c = 0; c < 3; c++) for (int j = 0; j < 3; j++) mz.v[j] += R[c*3+j]*mo[c]; T3DVec4 o; vec3 e = vmul(mz, RU); t3d_mat4_mul_vec3(&o, &gvp.matCamProj, &e); wp.muzzlex = view.x+(o.v[0]/o.v[3]*.5f+.5f)*view.w; wp.muzzley = view.y+(.5f-o.v[1]/o.v[3]*.5f)*view.h;
    t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0); rdpq_sync_pipe();
}
bool gun_scope(int g) { return GUNGEO[g].scope; } bool gun_dot(int g) { return GUNGEO[g].dot; }
