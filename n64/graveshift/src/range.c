// The shooting range in the yard. Gun Run: a minute of pop-up targets, a new gun every few hits. Free practice: every gun, no clock.
#include "game.h"
enum { T_OFF, T_DISC, T_BOARD, T_SLIDE, T_CLAY, T_GOLD, T_STAFF };     // staff must not be shot
enum { RUN_TIME = 60, PER_GUN = 5, NT = 8 };
typedef struct { int kind; vec3 p, v; float yaw, up, t, life, phase; bool down; } Target;
static Target tg[NT]; static Mesh *mdisc, *mboard, *mclay, *mgold, *mstaff, *mbench; static bool practice, done, best; bool range_bot;
static float left, ready, played, spawn_t, combo_t, done_t, gun_t, named; static int score, hits, shots, combo, top, guni, gunhits, gunsused, beep;
static const uint8_t ORDER[NGUN] = { G_KESTREL, G_WASP, G_STAG, G_RANGER, G_VIPER, G_HALBERD, G_BRUTE, G_VOLK, G_LONGBOW, G_HAMMER, G_STORM, G_THUMPER };
#define X0 35.0f
#define X1 38.55f
#define Z0 (-1.7f)
#define Z1 5.1f

static void gun(int i, bool oc) { guni = (i+NGUN) % NGUN; gunhits = 0; gun_t = 0; named = 1.3f; weapon_set(ORDER[guni], oc); }
static int mult(void) { int m = 1+combo/5; return m > 5 ? 5 : m; }
static float height(const Target *q) { return q->kind == T_BOARD || q->kind == T_STAFF ? .95f : q->kind == T_CLAY || q->kind == T_GOLD ? 0 : 1.25f; }
static vec3 middle(const Target *q) { return vadd(q->p, V3(0, height(q), 0)); }
static bool live(const Target *q) { return q->kind && !q->down && q->up > .5f; }
bool range_aim(int i, vec3 *p) { if (!gm.range || i >= NT || !live(&tg[i]) || tg[i].kind == T_STAFF) return false; *p = middle(&tg[i]); return true; }

static void spawn(void) {
    int s = -1; for (int i = 0; i < NT; i++) if (!tg[i].kind) { s = i; break; } if (s < 0) return; float f = frand(), hard = practice ? .4f : CLAMPF(played/RUN_TIME, 0, 1); vec3 eye = V3(pl.pos.x, pl.pos.y+1.62f, pl.pos.z), n;
    Target q = {0}; q.kind = f < .32f ? T_DISC : f < .58f ? T_BOARD : f < .74f ? T_SLIDE : f < .88f ? T_CLAY : f < .93f ? T_GOLD : T_STAFF; if (played < 6 && q.kind > T_BOARD) q.kind = rand() & 1 ? T_DISC : T_BOARD; if (practice && q.kind == T_GOLD) q.kind = T_CLAY;
    for (int k = 0; k < 12; k++) {
        float w = frand(); q.p = w < .70f ? V3(41.5f+frand()*(5+6*hard), 0, -1.9f+frand()*6.6f) : w < .86f ? V3(45+frand()*4.6f, 2.6f, -4.9f+frand()*1.6f) : V3(41.5f+frand()*9, 0, -9+frand()*3);
        if (q.kind >= T_CLAY && q.kind <= T_GOLD) { q.p = V3(43+frand()*6, .3f, -1.5f+frand()*6); q.v = V3(0, 7.2f+frand()*1.6f, (q.p.z > 1.8f ? -1 : 1)*(1+frand()*2.2f)); }
        vec3 m = q.kind == T_CLAY || q.kind == T_GOLD ? V3(q.p.x, 2.4f, q.p.z) : middle(&q); bool ok = true; float a = atan2f(m.x-eye.x, m.z-eye.z); if (q.kind == T_SLIDE && q.p.y > 1) ok = false;
        for (int i = 0; i < NT && ok; i++) if (tg[i].kind) { vec3 o = middle(&tg[i]); if (fabsf(wrapa(atan2f(o.x-eye.x, o.z-eye.z)-a)) < .11f) ok = false; }
        for (int e = -1; e < 2 && ok; e++) { vec3 o = vadd(m, V3(0, 0, e*(q.kind == T_SLIDE ? 1.6f : .45f))), d = vsub(o, eye); float l = vlen(d); if (raycast(eye, vmul(d, 1/l), l+.3f, &n) < l+.25f) ok = false; }
        if (!ok) continue; if (q.kind != T_CLAY && q.kind != T_GOLD && floor_at(q.p.x, q.p.y+.1f, q.p.z) < q.p.y-.1f) continue;
        q.yaw = atan2f(eye.x-m.x, eye.z-m.z); q.life = lerpf(3.6f, 2.2f, hard)+(practice ? 1.5f : 0); q.phase = frand()*6.28f; tg[s] = q; snd_at(q.kind == T_CLAY || q.kind == T_GOLD ? S_SWING : S_BOLT, m, .9f); return;
    }
}
int range_ray(vec3 o, vec3 d, float maxt, float *t, int *zone) {
    int b = -1; for (int i = 0; i < NT; i++) {
        const Target *q = &tg[i]; if (!live(q)) continue; vec3 n = V3(fm_sinf(q->yaw), 0, fm_cosf(q->yaw)), c = middle(q), e = vsub(c, o); int z = 0; float k;
        if (q->kind == T_CLAY || q->kind == T_GOLD) { k = vdot(e, d); vec3 m = vsub(vmad(o, d, k), c); if (vdot(m, m) < sqf(.40f)) z = 1; }
        else {
            float den = vdot(n, d); if (den > -.05f) continue; k = vdot(n, e)/den; vec3 m = vsub(vmad(o, d, k), c); float u = m.x*n.z-m.z*n.x, v = m.y;
            if (height(q) > 1) { float r = u*u+v*v; if (r < sqf(.17f)) z = 2; else if (r < sqf(.46f)) z = 1; } else if (u*u+sqf(v-.68f) < sqf(.21f)) z = 2; else if (fabsf(u) < .33f && v < .52f && v > -.95f) z = 1;
        }
        if (z && k > 0 && k < maxt) { maxt = k; b = i; *zone = z; }
    } *t = maxt; return b;
}
void range_shot(void) { if (gm.range && !done && ready <= 0) shots++; }
void range_hit(int i, int zone, vec3 at) {
    Target *q = &tg[i]; if (!live(q) || done) return; q->down = true; q->t = 0;
    if (q->kind == T_STAFF) { combo = 0; score = score > 300 ? score-300 : 0; score_popup(at, -300, COL_RED); snd_play(S_DENY, .9f); fx_spark(at, 4, RGBA32(120, 170, 255, 255)); return; }
    combo++; if (combo > top) top = combo; combo_t = 2.6f; hits++; gunhits++; int v = q->kind == T_GOLD ? 250 : q->kind == T_CLAY ? 150 : (q->kind == T_SLIDE ? 100 : 50)+(zone == 2 ? 50 : 0); v *= mult(); score += v; score_popup(at, v, q->kind == T_GOLD ? COL_YEL : zone == 2 ? COL_CYAN : COL_WHITE);
    snd_ding(at, .70f+.03f*(combo > 10 ? 10 : combo)); if (zone == 2 && q->kind != T_CLAY) snd_play(S_HEAD, .4f); if (q->kind == T_GOLD) { snd_play(S_GRAB, .8f); if (!practice) left += 3; } bool clay = q->kind == T_CLAY || q->kind == T_GOLD;
    fx_spark(at, clay ? 12 : 6, clay ? RGBA32(255, 170, 60, 255) : RGBA32(255, 236, 170, 255)); if (clay) { fx_smoke(at, .5f, RGBA32(230, 150, 90, 200)); q->kind = T_OFF; }
}
void range_blast(vec3 p, float r) { for (int i = 0; i < NT; i++) { vec3 m = middle(&tg[i]); if (live(&tg[i]) && tg[i].kind != T_STAFF && vlen(vsub(m, p)) < r) range_hit(i, 1, m); } }
bool range_arc(vec3 from) {       // the Storm: the target nearest the sights, then up to three more close to it
    int b = -1; float bs = .965f; for (int i = 0; i < NT; i++) if (live(&tg[i]) && tg[i].kind != T_STAFF) { vec3 v = vsub(middle(&tg[i]), cam.pos); float c = vdot(v, cam.f)/fmaxf(vlen(v), .1f); if (c > bs) { bs = c; b = i; } }
    if (b < 0) return false; for (int k = 0; k < 4 && b >= 0; k++) { vec3 m = middle(&tg[b]); fx_arc(from, m); from = m; range_hit(b, 1, m); b = -1; float d = 4; for (int i = 0; i < NT; i++) if (live(&tg[i]) && tg[i].kind != T_STAFF) { float l = vlen(vsub(middle(&tg[i]), m)); if (l < d) { d = l; b = i; } } } hud_marker(1); return true;
}

static void begin(void) {
    game_start(); gm.range = true; gm.inter_t = 1e9f; gm.round = 0; memset(tg, 0, sizeof tg); score_pops_reset(); pl.pos = V3(37, 0, 1.6f); pl.yaw = PI/2; pl.nades = 0; pl.perks = 1 << PK_HANDS; done = best = false; left = RUN_TIME; ready = practice ? 0 : 2.4f;
    score = hits = shots = combo = top = beep = 0; gunsused = 1; played = spawn_t = combo_t = done_t = 0; cam.fov = 52; gun(0, false); snd_music(practice ? MUS_AMB : MUS_HUNT);
}
static void finish(void) {
    done = true; done_t = 0; snd_say(S_CLEAR, 1); combo = 0; for (int i = 0; i < NT; i++) tg[i].down = true; int s = score/10 > 65535 ? 65535 : score/10; if (s > sv.best_range) { sv.best_range = s; best = true; save_write(); }
#ifdef TEST_SCENE
    debugf("RANGE score=%d hits=%d shots=%d top=%d guns=%d\n", score, hits, shots, top, gunsused);
#endif
}
#ifdef TEST_SCENE
static void bot(float dt) {       // turns at a human pace towards the nearest target and fires when more or less on it
    static int at = -1; static float wait; vec3 p; wait -= dt; if (at < 0 || !range_aim(at, &p)) { at = -1; float b = 9; for (int i = 0; i < NT; i++) if (range_aim(i, &p)) { vec3 v = vsub(p, cam.pos); float a = fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw)); if (a < b) { b = a; at = i; } } wait = .22f; if (at < 0) return; range_aim(at, &p); }
    if (wait > 0) return; vec3 v = vsub(p, cam.pos); float y = wrapa(atan2f(v.x, v.z)-pl.yaw), q = asinf(v.y/vlen(v))-pl.pitch, k = fminf(1, dt*9); pl.yaw += y*k; pl.pitch += q*k; if (fabsf(y)+fabsf(q) < .03f) in.fire = in.fire_p = true;
}
#endif
void range_update(float dt) {     // called by game_update in place of the rounds
    Slot *s = &wp.slot[wp.cur]; s->reserve = weapon_reserve(s); pl.hp = 100; pl.pos.x = CLAMPF(pl.pos.x, X0, X1); pl.pos.z = CLAMPF(pl.pos.z, Z0, Z1); named -= dt;
    for (int i = 0; i < NT; i++) {
        Target *q = &tg[i]; if (!q->kind) continue; q->t += dt;
        if (q->kind == T_CLAY || q->kind == T_GOLD) { q->up = 1; q->v.y -= 7*dt; q->p = vmad(q->p, q->v, dt); q->phase += dt*7; if (q->p.y < 0 || q->down) q->kind = T_OFF; continue; }
        if (q->down || q->t > q->life) { q->up -= dt*(q->down ? 7 : 4); if (q->up <= 0) q->kind = T_OFF; } else q->up = fminf(1, q->up+dt*6); if (q->kind == T_SLIDE && !q->down) q->p.z += fm_cosf(q->phase+q->t*2.1f)*1.5f*2.1f*dt;
    }
    if (done) { done_t += dt; return; }
    if (ready > 0) { int a = (int)ceilf(ready/.8f); ready -= dt; if (ready <= 0) snd_play(S_UIOK, 1); else if ((int)ceilf(ready/.8f) != a) snd_play(S_UI, 1); return; }
    played += dt; gun_t += dt; if (combo_t > 0) { combo_t -= dt; if (combo_t <= 0) combo = 0; }
    int up = 0, want = practice ? 4 : 3+(int)(played/14); if (want > 6) want = 6; for (int i = 0; i < NT; i++) up += tg[i].kind && !tg[i].down; spawn_t -= dt; if (up < want && spawn_t <= 0) { spawn(); spawn_t = up < 2 ? .12f : .38f; }
    if (practice) return; if (gunhits >= PER_GUN || gun_t > 11) { bool oc = s->oc || guni == NGUN-1; gun(guni+1, oc); gunsused++; snd_play(S_PERK, .35f); }
    left -= dt; if (left < 5 && (int)left != beep) { beep = (int)left; snd_play(S_UI, .9f); } if (left <= 0) { left = 0; finish(); }
}
void range_input(float dt) {      // before the player and the gun see the buttons
    (void)dt;
#ifdef TEST_SCENE
    if (range_bot && !done && ready <= 0) bot(dt);
#endif
    if (done || ready > 0) in.fire = in.fire_p = false; in.nade_p = in.melee_p = false; if (!done && in.swap_p) gun(guni+1, false); if (!done && two_pads && in.use_p) gun(guni-1, false); in.swap_p = false;
}
void range_draw(void) {
    float R[9], A[9]; gfx_rot_y(R, PI/2); if (world_visible(V3(39.1f, .5f, 1.7f), 3.6f)) game_prop(mbench, R, V3(39.1f, 0, 1.7f), 1, V3(0, 0, 0));
    for (int i = 0; i < NT; i++) {
        const Target *q = &tg[i]; if (!q->kind || !world_visible(middle(q), 1.1f)) continue; Mesh *m = q->kind == T_BOARD ? mboard : q->kind == T_STAFF ? mstaff : q->kind == T_CLAY ? mclay : q->kind == T_GOLD ? mgold : mdisc;
        if (q->kind == T_CLAY || q->kind == T_GOLD) gfx_euler(A, q->yaw+.5f*fm_sinf(q->phase), .5f*fm_cosf(q->phase), 0); else gfx_euler(A, q->yaw, (1-smooth(q->up))*1.5f, 0); game_prop(m, A, q->p, 1, V3(0, 0, 0));
    }
}
void range_hud(void) {
    float k = sv.wide ? 1 : 4/3.f, by = SCRH-SAFEY-3, rx = SCRW-SAFEX-2; const Slot *s = &wp.slot[wp.cur]; if (done) return;
    score_pops_draw();
    if (ready > 0) { int n = (int)ceilf(ready/.8f); txt(F_BIG, COL_YEL, 1, 160, 92, "%d", n); txt(F_MED, COL_WHITE, 1, 160, 62, "GUN RUN"); txt(F_SMALL, COL_WHITE, 1, 160, 158, "%d HITS  NEXT GUN", PER_GUN); txt(F_SMALL, RGBA32(130, 180, 255, 255), 1, 160, 172, "DO NOT SHOOT THE BLUE STAFF"); }
    if (practice) txt(F_SMALL, COL_WHITE, 1, 160, SAFEY+14, "FREE PRACTICE"); else { txt(F_BIG, left < 10 ? COL_RED : COL_WHITE, 1, 160, SAFEY+26, "%d", (int)ceilf(left)); }
    txt(F_MED, COL_YEL, 0, SAFEX+2, by, "%d", score); if (mult() > 1) { txt(F_MED, COL_CYAN, 0, SAFEX+2, by-18, "X%d", mult()); hud_flush(); hud_2d(); float w = 40*k*CLAMPF(combo_t/2.6f, 0, 1); fill(SAFEX+2, by-14, SAFEX+2+w, by-12, COL_CYAN); }
    txt(F_SMALL, s->oc ? COL_CYAN : COL_WHITE, 2, rx, by-18, "%s", weapon_name(s)); txt(F_MED, s->mag*4 <= weapon_mag(s) ? COL_RED : COL_WHITE, 2, rx, by, "%d", s->mag);
    if (!practice) { hud_flush(); hud_2d(); for (int i = 0; i < PER_GUN; i++) { float x = rx-(PER_GUN-i)*8*k+2; fill(x, by-34, x+6*k, by-30, i < gunhits ? COL_YEL : RGBA32(60, 56, 60, 255)); } }
    if (named > 0 && ready <= 0) txt(F_MED, COL_CYAN, 1, 160, 176, "%s", weapon_name(s)); else if (practice) txt(F_SMALL, COL_GREY, 1, 160, by, two_pads ? "RA  NEXT GUN   LB  LAST GUN" : "B  NEXT GUN");
}
static void results(void) {
    static const struct { int s; const char *n; } RANK[] = { { 30000, "STATION LEGEND" }, { 20000, "SHARPSHOOTER" }, { 12000, "MARKSMAN" }, { 6000, "TICKET INSPECTOR" }, { 0, "NEW STARTER" } }; int r = 0; while (score < RANK[r].s) r++;
    hud_flush(); hud_2d(); fill(sv.wide ? 60 : 40, 38, sv.wide ? 260 : 280, 206, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_CYAN, 1, 160, 60, "TIME UP"); txt(F_BIG, COL_YEL, 1, 160, 92, "%d", score); txt(F_SMALL, COL_WHITE, 1, 160, 107, "%s", RANK[r].n); if (best) txt(F_SMALL, COL_GREEN, 1, 160, 119, "NEW BEST"); else txt(F_SMALL, COL_GREY, 1, 160, 119, "BEST %d", sv.best_range*10);
    const char *L[] = { "TARGETS HIT", "ACCURACY", "BEST STREAK", "GUNS USED" }; int v[] = { hits, shots ? (hits*100/shots > 100 ? 100 : hits*100/shots) : 0, top, gunsused }; for (int i = 0; i < 4; i++) { txt(F_SMALL, COL_GREY, 0, 92, 137+i*13, "%s", L[i]); txt(F_SMALL, COL_WHITE, 2, 228, 137+i*13, i == 1 ? "%d%%" : "%d", v[i]); }
    if (done_t > .8f) txt(F_SMALL, COL_YEL, 1, 160, 198, "A  AGAIN     B  MENU");
}
void range_load(void) { mdisc = mesh_load("tdisc"); mboard = mesh_load("tboard"); mclay = mesh_load("tclay"); mgold = mesh_load("tgold"); mstaff = mesh_load("tstaff"); mbench = mesh_load("tbench"); }
void range_run(bool free_) {
    practice = free_; begin(); diag_reset(); frame_dt(); int pause = 0;
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); input_update(dt); if (!pause) { game_update(dt); if (in.start_p && !done) { pause = 1; in.start_p = in.a = false; snd_play(S_UI, .8f); } } PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); int go = 0;
        if (pause) { int r = menu_pause(); if (r == 1) pause = 0; if (r == 2) go = 2; } else if (done) { results(); if (done_t > .8f) go = in.a || in.start_p ? 1 : in.b ? 2 : 0; }
#ifdef TEST_SCENE
        if (range_bot && done_t > 4) go = 1; if (frame_no % 90 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("R left=%.0f score=%d hits=%d tri=%d gun=%d heap=%d\n", left, score, hits, stat_tris, guni, h.used); }
#endif
        gfx_end(); if (go == 1) { snd_play(S_UIOK, .8f); begin(); frame_dt(); } if (go == 2) break;
    } gm.range = false; snd_stop_all();
}
