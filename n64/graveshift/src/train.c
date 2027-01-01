// The night express: an open wagon at the back of a moving train, the dead running after it. The train stays at the origin and everything
// else slides past towards -z. Stretches of line are drawn from a few ready-made pieces, picked by their number.
#include "game.h"
#define SPEED 12.0f
#define SEG 20.0f
#define LEG 42.0f                   // seconds from one station to the next
#define MAXOBJ 8
enum { O_OFF, O_DRUM, O_BAG };
typedef struct { int kind; vec3 p; } Obj;
static Obj ob[MAXOBJ]; static Mesh *mtrack, *mside[4], *mtun, *mport, *mplat, *mwagon, *mcoach, *mdrum, *mbag, *mcar; static bool best, over; bool train_bot, train_safe; static int score, combo, top, stations, tun0, tun1, plat; static float t, leg_t, spawn_t, drum_t, bag_t, clack_t, combo_t, over_t, dim, s, hint_t; static int pend;
bool train_tunnel(void) { return dim < .8f; }
vec3 train_light(void) { return V3(.98f*dim, .88f*dim, .80f*dim+.06f); }
static int mult(void) { int m = 1+combo/5; return m > 8 ? 8 : m; }
static int seg_of(float z) { return (int)floorf((s+z)/SEG); }
static bool at_plat(float x, float z) { int k = seg_of(z); return x > 2.7f && x < 7 && plat && k >= plat && k < plat+2; }

bool train_platform(float x, float z) { return at_plat(x, z); }

// ------------------------------------------------------------------ what the rest of the game asks about the ground
float train_floor(float x, float y, float z) { if (fabsf(x) < 1.62f && fabsf(z) < 4.7f && y > WAGON_Y-.5f) return WAGON_Y; if (at_plat(x, z) && y > .5f) return 1; return 0; }
float train_cast(vec3 o, vec3 d, float maxt, vec3 *n) {
    float best_ = maxt; int ax = -1; float B[4][6] = { { -60, -1, -90, 60, 0, 90 }, { -1.55f, .6f, -4.6f, 1.55f, WAGON_Y, 4.6f }, { -1.5f, .6f, 5.4f, 1.5f, 4.2f, 24 }, { 2.7f, 0, 0, 7, 1, 0 } }; if (plat) { B[3][2] = plat*SEG-s; B[3][5] = B[3][2]+2*SEG; }
    for (int i = 0; i < 4; i++) { float t0 = 0, t1 = best_; int m = -1; bool ok = B[i][5] > B[i][2]; for (int k = 0; k < 3 && ok; k++) { if (fabsf(d.v[k]) < 1e-5f) { ok = o.v[k] > B[i][k] && o.v[k] < B[i][k+3]; continue; } float v = 1/d.v[k], a = (B[i][k]-o.v[k])*v, b = (B[i][k+3]-o.v[k])*v; if (a > b) { float q = a; a = b; b = q; } if (a > t0) { t0 = a; m = k; } if (b < t1) t1 = b; if (t0 > t1) ok = false; } if (ok && m >= 0 && t0 < best_) { best_ = t0; ax = m; } }
    if (n) { *n = V3(0, 0, 0); if (ax >= 0) n->v[ax] = d.v[ax] > 0 ? -1 : 1; } return best_;
}

// ------------------------------------------------------------------ points, drums and mailbags
static void points(vec3 p, int v, color_t c) { v *= mult(); if (gm.double_t > 0) v *= 2; score += v; score_popup(p, v, c); }
static void streak(void) { combo++; if (combo > top) top = combo; combo_t = 4; }
void train_killed(Zombie *z, int how, int zone) {
    pl.kills++; streak(); vec3 p = vadd(z->pos, V3(0, 1.5f*z->scale, 0)); bool air = z->win == TZ_LEAP; if (zone == 2 && how == DM_BULLET) pl.heads++;
    if (z->kind == ZK_BOSS) { points(p, 1500, COL_CYAN); hud_banner("STATIONMASTER DOWN", COL_CYAN); } else points(p, (how == DM_MELEE ? 150 : how == DM_BLAST ? 120 : zone == 2 && how == DM_BULLET ? 150 : 100)+(air ? 100 : 0), air ? COL_YEL : zone == 2 ? COL_CYAN : COL_WHITE); hud_marker(3);
}
static void open_bag(vec3 p) {
    fx_smoke(p, .6f, RGBA32(210, 190, 150, 220)); fx_spark(p, 8, RGBA32(255, 226, 140, 255)); snd_play(S_GRAB, .9f); streak(); points(p, 200, COL_GREEN); float f = frand();
    if (f < .62f) { int g; do g = 1+rand() % (NGUN-1); while (g == wp.slot[0].gun || g == wp.slot[1].gun); weapon_give(g); hud_banner(GUNS[g].name, COL_CYAN); }
    else if (f < .76f) { gm.insta_t = 12; hud_banner("INSTA-KILL", COL_YEL); snd_say(S_VINSTA, 1); } else if (f < .90f) { gm.double_t = 15; hud_banner("DOUBLE POINTS", COL_YEL); snd_say(S_VDOUBLE, 1); } else { pl.hp = 100; pl.nades = 4; hud_banner("GRENADES", COL_GREEN); }
}
static vec3 mid(const Obj *o) { return vadd(o->p, V3(0, o->kind == O_DRUM ? .45f : 2.55f, 0)); }
static void obj_hit(int i) { Obj *o = &ob[i]; vec3 p = mid(o); int k = o->kind; if (!k) return; o->kind = O_OFF; if (k == O_BAG) open_bag(p); else { points(p, 50, COL_WHITE); explode(p, 4.4f, 400+80*stations); } }
int train_ray(vec3 o, vec3 d, float maxt, float *tt, int *zone) { int b = -1; for (int i = 0; i < MAXOBJ; i++) if (ob[i].kind) { vec3 e = vsub(mid(&ob[i]), o); float k = vdot(e, d); if (k < 0 || k > maxt) continue; vec3 m = vmad(e, d, -k); if (vdot(m, m) < sqf(ob[i].kind == O_DRUM ? .52f : .50f)) { maxt = k; b = i; } } *tt = maxt; *zone = 1; return b; }
void train_hit(int i) { obj_hit(i); }
void train_blast(vec3 p, float r) { for (int i = 0; i < MAXOBJ; i++) if (ob[i].kind == O_DRUM && vlen(vsub(mid(&ob[i]), p)) < r) obj_hit(i); }
static void put(int kind) { for (int i = 0; i < MAXOBJ; i++) if (!ob[i].kind) { int side = rand() & 1 || plat ? -1 : 1; ob[i] = (Obj){ kind, V3(side*(kind == O_DRUM ? 3.4f+frand()*1.6f : 3.3f), 0, 30) }; return; } }

// ------------------------------------------------------------------ the dead
static void send(void) {
    int n = gm.round; float f = frand(), hp = 55+28*n, sp = 3.0f+fminf(2.2f, .25f*n)+frand()*1.2f, x = srand1(); bool pack = n >= 2 && frand() < .16f;
#ifdef TEST_SCENE
    if (train_safe) { x = fabsf(x); if (f < .55f) f = .6f; }
#endif
    if (pend) { pend = 0; if (zombie_place(ZK_BOSS, 1300+700*n, 3.2f, V3(0, 0, -34), TZ_CHASE, 0)) { hud_banner("THE STATIONMASTER", COL_CYAN); snd_say(S_BOSS, 1); } return; }
    if (pack) { zombie_place(ZK_HOUND, 40+12*n, 7+frand(), V3(x > 0 ? 3.7f : -3.7f, at_plat(3.7f, -30) && x > 0 ? 1 : 0, -30), TZ_CHASE, x > 0 ? 1 : -1); return; }
    if (n >= 2 && f < .14f && dim > .8f) { Zombie *z = zombie_place(ZK_WALKER, hp, 3.2f, V3(x*.7f, 4.2f, 19), TZ_ROOF, 0); if (z) snd_at(S_SCREAM, V3(0, 4, 8), 1); return; }       // along the roof of the coach and down behind the player
    int side = f < .55f ? 0 : x > 0 ? 1 : -1; float px = side ? side*(2.8f+frand()*.9f) : x*2.2f, pz = -25+frand()*5; zombie_place(ZK_WALKER, hp, sp, V3(px, at_plat(px, pz) ? 1 : 0, pz), TZ_CHASE, side);       // between the train and the hedges
}
static void station(void) {
    stations++; gm.round++; leg_t = 0;
#ifdef TEST_SCENE
    if (train_safe) { leg_t = 36; gm.round = 2; }
#endif
 pl.nades = pl.nades+1 > 4 ? 4 : pl.nades+1; pl.hp = 100; char b[24]; sprintf(b, "STATION %d", stations); hud_banner(b, COL_YEL); points(vmad(cam.pos, cam.f, 6), 500*stations, COL_GREEN); if (gm.round % 3 == 0) pend = 1;
    if (gm.round >= 2) { tun0 = seg_of(0)+10; tun1 = tun0+6; }
}
static void platform(void) {         // comes into view a few seconds before the leg ends, with a welcome party on it
    plat = seg_of(0)+3; snd_say(S_HORN, .9f); int n = 3+gm.round; if (n > 7) n = 7; for (int i = 0; i < n; i++) zombie_place(ZK_WALKER, 55+28*gm.round, 2.8f, V3(3.3f+frand()*1.6f, 1, plat*SEG-s+4+i*(32.f/n)+frand()*2), TZ_WAIT, 1);
}
float train_leg; int train_view, train_round;       // tests: where in the leg to start, and which way to look
static void begin(void) {
#ifdef TEST_SCENE
    int r0 = train_round > 1 ? train_round : 1;
#endif
    game_start(); gm.train = true; gm.inter_t = 1e9f; gm.round = 1; memset(ob, 0, sizeof ob); pl.pos = V3(0, WAGON_Y, .5f); pl.yaw = PI; pl.nades = 2; pl.perks = 1 << PK_HANDS; weapon_give(G_WASP); score = combo = top = stations = pend = tun0 = tun1 = plat = 0; t = leg_t = over_t = s = 0; spawn_t = 1.5f; drum_t = 2; bag_t = 6; dim = 1; best = over = false; hint_t = 6; cam.fov = 52; snd_music(MUS_HUNT); snd_say(S_HORN, .9f);
#ifdef TEST_SCENE
    gm.round = r0; leg_t = train_leg; if (r0 > 1) { tun0 = 4; tun1 = 10; } if (train_view) pl.yaw = PI+train_view*PI/4;
#endif
}
#ifdef TEST_SCENE
static void bot(float dt) {
    vec3 b = V3(0, 0, 0); float bd = 1e9f; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE && zs[i].pos.z < 7) { vec3 m = vadd(zs[i].pos, V3(0, 1.1f*zs[i].scale, 0)), v = vsub(m, cam.pos); float a = vlen(v)+3*fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw)); if (a < bd) { bd = a; b = m; } }
    for (int i = 0; i < MAXOBJ; i++) if (ob[i].kind == O_BAG && ob[i].p.z < 2 && ob[i].p.z > -20 && bd > 7) { bd = 7; b = mid(&ob[i]); }
    if (bd > 30) return; vec3 v = vsub(b, cam.pos); float y = wrapa(atan2f(v.x, v.z)-pl.yaw), q = asinf(v.y/vlen(v))-pl.pitch, k = fminf(1, dt*7); pl.yaw += y*k; pl.pitch += q*k; if (fabsf(y)+fabsf(q) < .05f) { in.fire = true; in.fire_p = frame_no & 2; }
}
#endif
void train_input(float dt) {
    (void)dt;
#ifdef TEST_SCENE
    if (train_safe) {        // whoever is inside a platform
        static int in_ = 0, on = 0, n = 0; pl.hp = 100; if (frame_no % 400 == 0) for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].win == TZ_ABOARD) zs[i].state = ZS_FREE;
        for (int i = 0; i < MAXZ; i++) { const Zombie *z = &zs[i]; if (z->state == ZS_FREE || (z->win != TZ_CHASE && z->win != TZ_LEAP)) continue; n++; if (z->pos.x > 2.7f && at_plat(z->pos.x, z->pos.z)) { if (z->pos.y < .8f) in_++; else on++; } }
        if (frame_no % 300 == 0) debugf("PLAT stations=%d chasing=%d on=%d inside=%d body-frames\n", stations, n, on, in_);
    }
    if (train_bot) bot(dt);
#endif
    if (gm.over) in.fire = in.fire_p = false;
}
void train_update(float dt) {
    for (int i = 0; i < 2; i++) if (wp.slot[i].gun >= 0) wp.slot[i].reserve = weapon_reserve(&wp.slot[i]);
    // the ride: a slow sway, a knock at every rail joint
    clack_t -= dt; if (clack_t <= 0) { clack_t += 1.25f; snd_play(S_CLACK, .42f); } cam.pos.y += .010f*fm_sinf(t*8.3f)+(clack_t > 1.1f ? .012f : 0); cam.roll = approach(cam.roll, .010f*fm_sinf(t*1.7f), .2f); s += SPEED*dt; t += dt; hint_t -= dt;
    int k = seg_of(0); bool in_t = tun1 && k >= tun0 && k < tun1; dim = approach(dim, in_t ? .62f : 1, dt*4); if (tun1 && k > tun1+4) tun1 = 0; if (plat && k > plat+5) plat = 0;
    for (int i = 0; i < MAXOBJ; i++) if (ob[i].kind) { ob[i].p.z -= SPEED*dt; if (ob[i].p.z < -48) ob[i].kind = O_OFF; }
    if (gm.over) { over_t += dt; if (!over) { over = true; combo = 0; snd_say(S_VOVER, 1); int q = score/10 > 65535 ? 65535 : score/10; if (q > sv.best_train) { sv.best_train = q; best = true; } sv.kills += pl.kills; sv.heads += pl.heads; save_write();
#ifdef TEST_SCENE
            debugf("TRAIN over t=%.0f score=%d kills=%d stations=%d top=%d\n", t, score, pl.kills, stations, top);
#endif
        } return; }
    if (combo_t > 0) { combo_t -= dt; if (combo_t <= 0) combo = 0; } static float hp; if (pl.hp < hp-1) combo /= 2; hp = pl.hp; gm.insta_t = fmaxf(0, gm.insta_t-dt); gm.double_t = fmaxf(0, gm.double_t-dt);
    float o = leg_t; leg_t += dt; if (o < LEG-5 && leg_t >= LEG-5) platform(); if (leg_t >= LEG) station();
    drum_t -= dt; if (drum_t <= 0 && !in_t) { put(O_DRUM); drum_t = 1.3f+frand()*1.6f; } bag_t -= dt; if (bag_t <= 0 && !in_t) { put(O_BAG); bag_t = 8+frand()*3; }
    int cap = 7+gm.round*2; if (cap > 16) cap = 16; spawn_t -= dt; if (spawn_t <= 0 && zombie_alive() < cap) { send(); spawn_t = fmaxf(.38f, 1.25f-.12f*gm.round)*(.7f+.6f*frand()); }
}

// ------------------------------------------------------------------ drawing
static void piece(Mesh *m, float z, float mid_, vec3 l, float r) { const float R[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }; (void)r; float d = fabsf(z+mid_); world_lod = d > 26 ? 2 : d > 12 ? 1 : 0; game_prop(m, R, V3(0, 0, z), 2, l); }
void train_draw(void) {
    vec3 l = train_light(), hi = vmul(l, 1.15f); bool back = cam.f.z < .35f, fore = cam.f.z > -.35f; piece(mwagon, 0, 0, hi, 5); if (fore) piece(mcoach, 0, 0, hi, 0);
    for (int i = 0; i < MAXOBJ; i++) if (ob[i].kind && world_visible(mid(&ob[i]), 1.8f)) { const float R[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }; world_lod = 0; game_prop(ob[i].kind == O_DRUM ? mdrum : mbag, R, ob[i].p, 2, hi); }
    int k0 = seg_of(0); for (int j = 0; j < 4; j++) for (int e = 0; e < 2; e++) {
        if (!j && e) continue; int k = e ? k0+j : k0-j; if (j && (e ? !fore : !back)) continue; float z = k*SEG-s; bool tn = tun1 && k >= tun0 && k < tun1, out = dim < .8f && !tn; vec3 q = tn ? V3(.64f, .56f, .50f) : out ? V3(1.1f, 1, .92f) : hi; piece(mtrack, z, 10, q, 0);
        if (tn) piece(mtun, z, 10, q, 0); else if (plat && k >= plat && k < plat+2) piece(mplat, z, 10, q, 0); else { uint32_t h = (uint32_t)k*2654435761u; int v = h>>28; piece(mside[v < 7 ? 0 : v < 11 ? 1 : v < 13 ? 2 : 3], z, 10, q, 0); }
        if (tun1 && (k == tun1-1)) piece(mport, z+SEG, 0, V3(1, .92f, .84f), 0);
    } world_lod = 0;
}
void train_hud(void) {
    if (over && over_t > 1.3f) return; float k = sv.wide ? 1 : 4/3.f, by = SCRH-SAFEY-3, rx = SCRW-SAFEX-2; const Slot *q = &wp.slot[wp.cur]; score_pops_draw();
    txt(F_MED, COL_YEL, 0, SAFEX+2, by, "%d", score); if (mult() > 1) txt(F_MED, COL_CYAN, 0, SAFEX+2, by-18, "X%d", mult()); txt(F_SMALL, COL_GREY, 1, 160, SAFEY+12, "NEXT STATION"); hud_flush(); hud_2d();
    if (mult() > 1) fill(SAFEX+2, by-14, SAFEX+2+40*k*CLAMPF(combo_t/4, 0, 1), by-12, COL_CYAN); fill(119, SAFEY+16, 201, SAFEY+21, RGBA32(20, 20, 24, 255)); fill(120, SAFEY+17, 120+80*CLAMPF(leg_t/LEG, 0, 1), SAFEY+20, COL_YEL);
    txt(F_SMALL, q->oc ? COL_CYAN : COL_WHITE, 2, rx, by-18, "%s", weapon_name(q)); txt(F_MED, q->mag*4 <= weapon_mag(q) ? COL_RED : COL_WHITE, 2, rx, by, "%d", q->mag); for (int i = 0; i < pl.nades; i++) icon(10, rx-5-i*10, by-35, 12, RGBA32(214, 226, 190, 255));
    if (gm.insta_t > 0) { icon(6, 150, by-20, 20, COL_YEL); txt(F_SMALL, COL_WHITE, 1, 150, by, "%d", (int)gm.insta_t+1); } if (gm.double_t > 0) { icon(7, 176, by-20, 20, COL_YEL); txt(F_SMALL, COL_WHITE, 1, 176, by, "%d", (int)gm.double_t+1); }
    if (hint_t > 0) { txt(F_SMALL, COL_WHITE, 1, 160, 158, "SHOOT MAILBAGS FOR GUNS"); txt(F_SMALL, COL_WHITE, 1, 160, 171, "SHOOT DRUMS TO BLOW THEM UP"); }
}
static void results(void) {
    hud_flush(); hud_2d(); fill(sv.wide ? 60 : 40, 38, sv.wide ? 260 : 280, 206, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_RED, 1, 160, 60, "END OF THE LINE"); txt(F_BIG, COL_YEL, 1, 160, 92, "%d", score); if (best) txt(F_SMALL, COL_GREEN, 1, 160, 110, "NEW BEST"); else txt(F_SMALL, COL_GREY, 1, 160, 110, "BEST %d", sv.best_train*10);
    const char *L[] = { "STATIONS PASSED", "KILLS", "HEADSHOTS", "BEST STREAK" }; int v[] = { stations, pl.kills, pl.heads, top }; for (int i = 0; i < 4; i++) { txt(F_SMALL, COL_GREY, 0, 92, 131+i*13, "%s", L[i]); txt(F_SMALL, COL_WHITE, 2, 228, 131+i*13, "%d", v[i]); } if (over_t > 2) txt(F_SMALL, COL_YEL, 1, 160, 196, "A  AGAIN     B  MENU");
}
void train_load(void) { static const char *N[] = { "rwood", "rfield", "rhouse", "rhedge" }; for (int i = 0; i < 4; i++) mside[i] = mesh_load(N[i]); mtrack = mesh_load("rtrack"); mtun = mesh_load("rtun"); mport = mesh_load("rport"); mplat = mesh_load("rplat"); mwagon = mesh_load("rwagon"); mcoach = mesh_load("rcoach"); mdrum = mesh_load("rdrum"); mbag = mesh_load("rbag"); mcar = mesh_load("rcar"); }
Mesh *train_mesh(int k) { return k == 0 ? mdrum : k == 1 ? mwagon : mcar; }
void train_run(void) {
    begin(); diag_reset(); frame_dt(); int pause = 0;
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); input_update(dt); if (!pause) { game_update(dt); if (in.start_p && !gm.over) { pause = 1; in.start_p = in.a = false; snd_play(S_UI, .8f); } } PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); int go = 0;
        if (pause) { int r = menu_pause(); if (r == 1) pause = 0; if (r == 2) go = 2; } else if (over && over_t > 1.3f) { results(); if (over_t > 2) go = in.a || in.start_p ? 1 : in.b ? 2 : 0; }
#ifdef TEST_SCENE
        if (train_bot && over_t > 4) go = 1; if (frame_no % 90 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("N t=%.0f leg=%.0f score=%d kills=%d hp=%.0f alive=%d round=%d tri=%d z=%d dt=%.0f heap=%d\n", t, leg_t, score, pl.kills, pl.hp, zombie_alive(), gm.round, stat_tris, stat_zdraw, dt*1000, h.used); }
#endif
        gfx_end(); if (go == 1) { snd_play(S_UIOK, .8f); begin(); frame_dt(); } if (go == 2) break;
    } gm.train = false; snd_stop_all();
}
