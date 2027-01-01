// The night shift: rounds, doors, perks, the box, power and everything you can walk up to and press A on.
#include "game.h"
Game gm; Mesh *m_plank, *m_shutter, *m_boxbase, *m_boxlid, *m_grenade, *m_lever, *m_gib; static sprite_t *gicon[NGUN]; static float leverk;
typedef struct { vec3 p; float t; int kind; bool on; } Drop; static Drop dr[6];
static const int PKPRICE[NPERKS] = { 2500, 3000, 2000, 500, 2000 }; static const char *PKNAME[NPERKS] = { "IRON HIDE", "QUICK HANDS", "TWIN TAP", "SECOND WIND", "LONG STRIDE" };
static const uint8_t PKC[NPERKS][3] = { {255, 70, 50}, {90, 255, 110}, {255, 170, 60}, {90, 200, 255}, {255, 236, 90} };
void game_load(void) {
    world_load(); zombie_init(); weapon_init(); m_plank = mesh_load("plank"); m_shutter = mesh_load("shutter"); m_boxbase = mesh_load("boxbase"); m_boxlid = mesh_load("boxlid"); m_grenade = mesh_load("grenade"); m_lever = mesh_load("lever"); m_gib = mesh_load("gib"); range_load(); train_load();
    for (int i = 0; i < NGUN; i++) { char b[24]; sprintf(b, "icon%d.i4", i); gicon[i] = load_spr(b); }
}
void game_start(void) {
    me = 0; memset(&gm, 0, sizeof gm); gm.players = 1; nades_reset(); memset(dr, 0, sizeof dr); world_reset(); zombie_reset(); fx_reset(); hud_reset(); player_reset(); weapon_reset(); leverk = 0;
    for (int w = 0; w < NWIN; w++) { gm.planks[w] = 6; for (int i = 0; i < 6; i++) gm.plank_a[w][i] = srand1()*.13f; } gm.box_at = 1+rand() % 2; gm.inter_t = 4; flow_update(pl.pos, true);
}
void game_points(int n) { if (gm.train || gm.line) return; if (gm.double_t > 0 && n > 0) n *= 2; pl.points += n; hud_popup(n); }
static bool pay(int n) { if (pl.points < n) { snd_play(S_DENY, .4f); return false; } pl.points -= n; hud_popup(-n); snd_play(S_CASH, .8f); return true; }

// ------------------------------------------------------------------ rounds
static float round_hp(int r) { float h = r < 10 ? 50+100*r : 950; for (int i = 10; i <= r; i++) h *= 1.1f; return h; }
static int round_count(int r) { static const int C[] = { 6, 8, 13, 18, 24, 27, 28, 28, 29, 33 }; return r <= 10 ? C[r-1] : (int)(.09f*r*r-.0029f*r+23.96f); }
static int hunt_no(void) { int h = (gm.round-5)/6; return h > 4 ? 4 : h; }      // 0 for the first hound round: each hunt has more hounds, and faster ones
static void next_round(void) {
    gm.round++; gm.special = gm.round >= 5 && (gm.round-5) % 6 == 0; gm.boss_due = gm.round >= 8 && gm.round % 4 == 0; gm.total = gm.left = gm.special ? 12+5*hunt_no() : round_count(gm.round); if (gm.players > 1) gm.total = gm.left = gm.total*4/3; gm.spawned = gm.drops = gm.repair_pts = 0; gm.spawn_t = 2.5f; gm.intro_t = 3.5f; gm.hounds = gm.special ? 4+2*hunt_no() : 0; gm.alive_cap = gm.special ? 6+2*hunt_no() : gm.round < 3 ? 8 : gm.round < 6 ? 12 : gm.round < 9 ? 15 : gm.round < 12 ? 18 : 20; if (gm.players > 1) { coop_round(); if (gm.alive_cap > 16) gm.alive_cap = 16; } else pl.nades = pl.nades+2 > 4 ? 4 : pl.nades+2;
    if (gm.special) { hud_banner("THE HUNT", COL_RED); snd_say(S_SIREN, .8f); snd_music(MUS_HUNT); } else { char b[24]; sprintf(b, "ROUND %d", gm.round); hud_banner(gm.round == 1 ? "THE SHIFT BEGINS" : b, COL_RED); snd_say(gm.round == 1 ? S_VSHIFT : S_START, .9f); }
}
static void spawn_one(void) {
    int r = gm.round; if (gm.special) {       // hounds a few at a time among slow bodies, so that there is always something else to shoot
        int h = hunt_no(), out = 0; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE && zs[i].kind == ZK_HOUND) out++;
        if (gm.hounds > 0 && out < 2+(h+1)/2 && gm.spawned > 1 && frand() < .5f) { if (zombie_spawn(ZK_HOUND, 70+round_hp(r)*.12f, 4.2f+.3f*h+frand()*.5f)) { gm.hounds--; gm.spawned++; } return; }
        if (gm.total-gm.spawned > gm.hounds) { if (zombie_spawn(ZK_WALKER, round_hp(r)*.8f, frand() < .15f*h ? 2.3f+frand()*.7f : .95f+frand()*.5f)) gm.spawned++; } return;
    }
    if (gm.boss_due && gm.spawned > gm.total/3) { if (zombie_spawn(ZK_BOSS, round_hp(r)*8, 2.3f+r*.04f)) { gm.boss_due = false; gm.left++; gm.total++; gm.spawned++; hud_banner("THE STATIONMASTER", COL_CYAN); } return; }
    float f = frand(), run = CLAMPF((r-3)*.17f, 0, 1), spr = CLAMPF((r-7)*.11f, 0, .8f), sp = f < spr ? 4.1f+frand()*.7f : f < run ? 2.5f+frand()*1.0f : .95f+frand()*.45f+fminf(.4f, r*.05f); if (zombie_spawn(ZK_WALKER, round_hp(r), sp)) gm.spawned++;
}
static void rounds(float dt) {
    gm.intro_t -= dt; if (gm.inter_t > 0) { gm.inter_t -= dt; if (gm.inter_t <= 0) next_round(); return; } int alive = zombie_alive();
    gm.spawn_t -= dt; if (gm.spawned < gm.total && alive < gm.alive_cap && gm.spawn_t <= 0) { spawn_one(); gm.spawn_t = gm.special ? 1.5f-.15f*hunt_no() : fmaxf(.35f, 2.1f*powf(.92f, gm.round-1)); }
    if (gm.spawned >= gm.total && !alive) { gm.inter_t = 9; snd_say(S_CLEAR, .9f); if (gm.special) snd_music(MUS_AMB); }
}
void game_drop(vec3 p, int kind) { for (int i = 0; i < 6; i++) if (!dr[i].on) { dr[i] = (Drop){ p, 26, kind, true }; snd_at(S_DROP, p, 1); return; } }
void game_killed(Zombie *z, int how, int zone) {
    if (gm.train) { train_killed(z, how, zone); return; }
    if (gm.demo) return; gm.left--; pl.kills++; if (how != DM_NUKE) { game_points(how == DM_MELEE ? 130 : zone == 2 && how == DM_BULLET ? 100 : 60); if (how != DM_ARC || !(pl.kills & 1)) hud_marker(3); } if (zone == 2 && how == DM_BULLET) pl.heads++; gm.last_drop = z->pos;
    if (z->kind == ZK_BOSS) { game_points(1000); game_drop(z->pos, PU_AMMO); hud_banner("STATIONMASTER DOWN", COL_CYAN); for (int i = 0; i < NPERKS; i++) if (gm.power && !(pl.perks >> i & 1)) { pl.perks |= 1 << i; if (i == PK_HIDE) pl.hp = 250; snd_play(S_PERK, .8f); break; } return; }
    if (gm.special) { if (gm.left <= 0) game_drop(z->pos, PU_AMMO); return; }
    if (how != DM_NUKE && node[z->node].cell < FIRST_EXT && gm.drops < 4 && frand() < .032f+.010f*(gm.drops == 0)) { gm.drops++; game_drop(z->pos, rand() % NPU); }
}
static void collect(int k) {
    static const char *N[] = { "MAX AMMO", "INSTA-KILL", "DOUBLE POINTS", "NUKE", "CARPENTER" }; hud_banner(N[k], COL_YEL); snd_play(S_GRAB, .9f); snd_say(S_VAMMO+k, 1);
    if (k == PU_AMMO) for (int p = 0; p < gm.players; p++) { if (gm.players > 1) ply(!me); weapon_refill(); for (int i = 0; i < 2; i++) if (wp.slot[i].gun >= 0) wp.slot[i].mag = weapon_mag(&wp.slot[i]); } if (k == PU_INSTA) gm.insta_t = 30; if (k == PU_DOUBLE) gm.double_t = 30;
    if (k == PU_NUKE) { pl.shake = 1.2f; pl.vig = 0; snd_play(S_BOOM, 1); for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) zombie_damage(&zs[i], zs[i].kind == ZK_BOSS ? zs[i].maxhp*.3f : 1e7f, 1, zs[i].pos, V3(0, 0, 1), DM_NUKE); for (int p = 0; p < gm.players; p++) { if (gm.players > 1) ply(!me); game_points(400); } }
    if (k == PU_CARP) { for (int w = 0; w < NWIN; w++) { gm.planks[w] = 6; gm.plank_t[w] = .4f; } snd_play(S_HAMMER, .9f); game_points(200); }
}
int game_plank_tear(int w, vec3 from) { if (gm.planks[w] <= 0) return 0; int k = --gm.planks[w]; const Window *q = &WIN[w]; vec3 p = q->xaxis ? V3(q->p, .9f+k*.25f, q->mid) : V3(q->mid, .9f+k*.25f, q->p); fx_chunk(CH_PLANK, vadd(p, V3(q->xaxis ? -q->sign*.4f : 0, 0, q->xaxis ? 0 : -q->sign*.4f)), V3(q->xaxis ? -q->sign*1.8f : srand1(), 1.6f, q->xaxis ? srand1() : -q->sign*1.8f)); snd_at(S_BOARD, p, .8f); return gm.planks[w]; }

// ------------------------------------------------------------------ things to press A on
static float at(vec3 p, float reach) { vec3 v = vsub(p, pl.pos); if (v.y > 2.6f || v.y < -1.0f) return -1; float d = sqrtf(v.x*v.x+v.z*v.z); if (d > reach) return -1; if (d > .7f && (v.x*fm_sinf(pl.yaw)+v.z*fm_cosf(pl.yaw))/d < .35f) return -1; return d; }
#define SAY(...) snprintf(my.prompt, sizeof my.prompt, __VA_ARGS__)
static vec3 window_spot(int w) { const Window *q = &WIN[w]; return q->xaxis ? V3(q->p-q->sign*.4f, 1, q->mid) : V3(q->mid, 1, q->p-q->sign*.4f); }
static void repair(int w, float dt) {
    SAY("HOLD A  REPAIR"); my.mending = in.use ? w : -1; if (in.use) { in.reload_p = false; my.use_t += dt; if (my.use_t > (pl.perks >> PK_HANDS & 1 ? .4f : .7f)) { my.use_t = 0; gm.planks[w]++; gm.plank_t[w] = .22f; snd_play(S_HAMMER, .8f); if (gm.repair_pts < 40+10*gm.round) { gm.repair_pts += 10; game_points(10); } } } else my.use_t = .3f;
}
static void use(float dt) {
    my.prompt[0] = 0; if (pl.down || gm.over || gm.demo) { my.mending = -1; return; } if (gm.players > 1 && coop_help()) return;
    // Once begun, a repair goes on for as long as the button is held, so the player can look round and shoot meanwhile.
    if (!in.use) my.mending = -1; if (my.mending >= 0 && gm.planks[my.mending] < 6) { vec3 p = window_spot(my.mending); if (dist2d(p, pl.pos) < 1.7f && fabsf(pl.pos.y+1-p.y) < 1.5f) { repair(my.mending, dt); return; } } my.mending = -1;
    bool free_ = wp.state == WS_READY || wp.state == WS_RAISE || wp.state == WS_RELOAD; float t;
    for (int i = 0; i < NDOOR; i++) if (!door_bought[i]) { const Door *d = &DOOR[i]; vec3 p = d->xaxis ? V3(d->p, d->y0, CLAMPF(pl.pos.z, d->a0, d->a1)) : V3(CLAMPF(pl.pos.x, d->a0, d->a1), d->y0, d->p); if (at(p, 1.5f) >= 0) { SAY("A  OPEN SHUTTER  %d", d->price); if (in.use_p) { in.reload_p = false; if (pay(d->price)) { door_bought[i] = 1; snd_at(S_DOOR, vadd(p, V3(0, 1.4f, 0)), 1); } } return; } }
    for (int i = 0; i < NWALLBUY; i++) { const WallBuy *w = &WALLBUY[i]; if ((pl.pos.x-w->x)*w->nx+(pl.pos.z-w->z)*w->nz < 0 || at(V3(w->x, w->y, w->z), 1.8f) < 0) continue;       // not through the wall it hangs on
        Slot *own = NULL; for (int k = 0; k < 2; k++) if (wp.slot[k].gun == w->gun) own = &wp.slot[k]; int price = own ? own->oc ? 4500 : w->price/2 : w->price; if (own && own->reserve >= weapon_reserve(own)) { SAY("%s  FULL", weapon_name(own)); return; }
        SAY("A  %s%s  %d", GUNS[w->gun].name, own ? " AMMO" : "", price); if (in.use_p && free_) { in.reload_p = false; if (pay(price)) { if (own) own->reserve = weapon_reserve(own); else weapon_give(w->gun); } } return; }
    for (int i = 0; i < NPERK; i++) { const PerkSpot *q = &PERKSPOT[i]; int k = q->perk; if (at(V3(q->fx, q->y+1, q->fz), 1.35f) < 0) continue; if (pl.perks >> k & 1) { SAY("%s", PKNAME[k]); return; } if (k == PK_WIND && gm.wind_buys >= 3) { SAY("SOLD OUT"); return; } if (!gm.power && k != PK_WIND) { SAY("NEEDS POWER"); return; }
        SAY("A  %s  %d", PKNAME[k], PKPRICE[k]); if (in.use_p && free_) { in.reload_p = false; if (pay(PKPRICE[k])) { pl.perks |= 1 << k; if (k == PK_WIND) gm.wind_buys++; if (k == PK_HIDE) pl.hp = 250; wp.state = WS_DRINK; wp.t = 0; wp.dur = 1.5f; snd_play(S_PERK, .7f); snd_say(S_DRINK, .9f); hud_banner(PKNAME[k], RGBA32(PKC[k][0], PKC[k][1], PKC[k][2], 255)); } } return; }
    if (!gm.power && at((vec3)POWER_POS, 1.8f) >= 0) { SAY("A  TURN ON THE POWER"); if (in.use_p) { in.reload_p = false; gm.power = true; snd_say(S_POWER, 1); hud_banner("POWER RESTORED", COL_YEL); pl.shake = .4f; } return; }
    { const BoxSpot *b = &BOXSPOT[gm.box_at]; if (at(V3(b->x, b->y+.6f, b->z), 1.7f) >= 0 && gm.box_state != 3) { if (gm.box_state == 0) { SAY("A  LOST PROPERTY BOX  950"); if (in.use_p && free_) { in.reload_p = false; if (pay(950)) { gm.box_state = 1; gm.box_t = 0; gm.box_uses++; gm.box_own = me; snd_say(S_BOX, .9f); } } return; } if (gm.box_state == 2) { SAY("A  TAKE %s", GUNS[gm.box_gun].name); if (in.use_p && free_) { in.reload_p = false; weapon_give(gm.box_gun); gm.box_state = 0; } return; } } }
    if (at((vec3)CHARGER_POS, 2.1f) >= 0) { Slot *s = &wp.slot[wp.cur]; if (!gm.power) { SAY("OVERCHARGER  NEEDS POWER"); return; } if (gm.charger_state) return; if (s->oc) { SAY("ALREADY OVERCHARGED"); return; } SAY("A  OVERCHARGE  5000"); if (in.use_p && free_) { in.reload_p = false; if (pay(5000)) { gm.charger_state = 1; gm.charger_own = me; gm.charger_t = 0; gm.charger_slot = *s; wp.state = WS_DRINK; wp.t = 0; wp.dur = 3.2f; snd_say(S_CHARGE, 1); } } return; }
    for (int w = 0; w < NWIN; w++) if (gm.planks[w] < 6 && at(window_spot(w), 1.55f) >= 0) { repair(w, dt); return; }
    (void)t; my.use_t = .3f;
}
static void machines(float dt) {
    for (int i = 0; i < NDOOR; i++) if (door_bought[i] && door_open[i] < 1) door_open[i] = fminf(1, door_open[i]+dt/1.3f); for (int w = 0; w < NWIN; w++) gm.plank_t[w] = fmaxf(0, gm.plank_t[w]-dt); leverk = approach(leverk, gm.power ? 1 : 0, dt*6); gm.box_t += dt;
    if (gm.box_state == 1) { static int last; int k = (int)(gm.box_t*(11-gm.box_t*2.4f)); if (k != last) { last = k; int g; do g = rand() % NGUN; while (g == gm.box_gun); gm.box_gun = g; } if (gm.box_t > 3.4f) {
            if (gm.box_uses > 3 && frand() < .28f) { gm.box_state = 3; gm.box_t = 0; if (gm.players > 1) ply(gm.box_own); game_points(950); snd_say(S_BOXGONE, 1); hud_banner("THE BOX MOVES ON", COL_CYAN); }
            else { int g; do { g = rand() % NGUN; if (!GUNS[g].boxgun && frand() < .45f) g = 7+rand() % 5; } while (g == wp.slot[0].gun || g == wp.slot[1].gun || g == G_KESTREL); gm.box_gun = g; gm.box_state = 2; gm.box_t = 0; } } }
    else if (gm.box_state == 2 && gm.box_t > 9) gm.box_state = 0; else if (gm.box_state == 3 && gm.box_t > 4) { gm.box_at = (gm.box_at+1+rand() % (NBOXSPOT-1)) % NBOXSPOT; gm.box_state = gm.box_uses = 0; }
    gm.box_lid = approach(gm.box_lid, gm.box_state ? 1 : 0, dt*6);
    if (gm.charger_state) { gm.charger_t += dt; if (frame_no % 5 == 0) fx_spark(vadd((vec3)CHARGER_POS, V3(-.4f+srand1()*.3f, 1.3f, srand1()*.4f)), 2, RGBA32(120, 255, 240, 255)); if (gm.charger_t > 3) { if (gm.players > 1) ply(gm.charger_own); Slot *s = &wp.slot[wp.cur]; s->oc = true; s->mag = weapon_mag(s); s->reserve = weapon_reserve(s); gm.charger_state = 0; hud_banner(weapon_name(s), COL_CYAN); snd_play(S_OC, .9f); } }
    gm.insta_t = fmaxf(0, gm.insta_t-dt); gm.double_t = fmaxf(0, gm.double_t-dt);
    for (int i = 0; i < 6; i++) if (dr[i].on) { dr[i].t -= dt; if (dr[i].t <= 0) dr[i].on = false; else for (int p = 0; p < gm.players && dr[i].on; p++) { if (gm.players > 1) ply(p); if (!pl.down && dist2d(dr[i].p, pl.pos) < 1.15f && fabsf(dr[i].p.y-pl.pos.y) < 1.4f) { dr[i].on = false; collect(dr[i].kind); } } }
}
static void update_two(float dt) {
    gm.dt = dt; gm.time += dt; if (gm.over) gm.over_t += dt;
    for (int i = 0; i < 2; i++) { ply(i); coop_player(dt); if (my.out) continue; bool rl = in.reload_p; use(dt); if (two_pads) in.reload_p = rl; player_update(dt); weapon_update(dt); }
    duo_step(dt); ply(0); gm.shout = true; if (!gm.over) rounds(dt); ply(0); machines(dt); gm.shout = false; nades_update(dt); ply(ply_near(V3(0, 0, 0))); flow_update(pl.pos, false); zombie_update(dt); fx_update(dt); for (int i = 0; i < 2; i++) { ply(i); hud_update(dt); } ply(0);
}
void game_update(float dt) {
    if (gm.duel) { duel_update(dt); return; }
    if (gm.players > 1) { update_two(dt); return; }
    if (gm.range || gm.train) { gm.time += dt; if (gm.range) range_input(dt); else train_input(dt); player_update(dt); weapon_update(dt); if (gm.range) range_update(dt); else train_update(dt); nades_update(dt); if (gm.train) zombie_update(dt); fx_update(dt); hud_update(dt); score_pops_update(dt); return; }
    if (gm.line) { gm.time += dt; line_input(dt); player_update(dt); weapon_update(dt); line_update(dt); nades_update(dt); fx_update(dt); hud_update(dt); score_pops_update(dt); return; }
    gm.time += dt; if (gm.over) gm.over_t += dt; if (!gm.demo) { { bool rl = in.reload_p; use(dt); if (two_pads) in.reload_p = rl; } player_update(dt); weapon_update(dt); } if (!diag.run && !gm.demo && !gm.over) rounds(dt); machines(dt); nades_update(dt); flow_update(pl.pos, false); zombie_update(dt); fx_update(dt); hud_update(dt);
}

// ------------------------------------------------------------------ drawing
static bool pmode; static int pmat;
static void prop(Mesh *m, const float R[9], vec3 p, float s) { T3DMat4FP *t = gfx_mat(); gfx_trs(t, R, p, s); t3d_matrix_push(t); for (int i = 0; i < m->n; i++) { int k = m->tab[i].mat; if (k != pmat) { rdpq_sync_pipe(); if (matspr[k]) { rdpq_mode_combiner(CB_WORLD); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); world_bind(k); } else { rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1))); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); } pmat = k; } rspq_block_run(m->blk[i]); } t3d_matrix_pop(1); }
static void pbegin(vec3 p) { if (!pmode) { mode_lit(V3(1, 1, 1), V3(0, 0, 0)); pmode = true; pmat = -1; } lit_set(node_light(p)); }
void game_prop(Mesh *m, const float R[9], vec3 p, int light, vec3 l) { static int lod; pbegin(p); if (light) lit_set(light == 2 ? l : V3(1.15f, 1.15f, 1.15f)); if (lod != world_lod) { lod = world_lod; pmat = -1; } prop(m, R, p, 1/256.f); }
static void props(void) {
    pmode = false; float R[9]; if (gm.train) { train_draw(); nades_draw(); return; }
    if (gm.line) { line_draw(); return; } if (!lv->nwin) { nades_draw(); duel_draw(); return; }
    for (int w = 0; w < NWIN; w++) {
        const Window *q = &WIN[w]; vec3 c = q->xaxis ? V3(q->p, 1.55f, q->mid) : V3(q->mid, 1.55f, q->p); if (!gm.planks[w] || !world_visible(vadd(c, V3(q->xaxis ? -q->sign*.4f : 0, 0, q->xaxis ? 0 : -q->sign*.4f)), 1.2f)) continue; if (dist2d(c, cam.pos) > 30) continue; pbegin(V3(node[q->node_in].x/32.f, node[q->node_in].y/32.f, node[q->node_in].z/32.f));
        for (int i = 0; i < gm.planks[w]; i++) { float off = .24f+(i & 1)*.03f, y = .90f+i*.25f; if (i == gm.planks[w]-1) { off += gm.plank_t[w]*3; } vec3 p = q->xaxis ? V3(q->p-q->sign*off, y, q->mid) : V3(q->mid, y, q->p-q->sign*off); gfx_euler(R, q->xaxis ? PI/2 : 0, 0, gm.plank_a[w][i]); prop(m_plank, R, p, 1/256.f); }
    }
    for (int i = 0; i < NDOOR; i++) if (door_open[i] < .99f) { const Door *d = &DOOR[i]; float m = (d->a0+d->a1)/2; vec3 c = d->xaxis ? V3(d->p, d->y0, m) : V3(m, d->y0, d->p); float w = d->a1-d->a0+.1f, h = d->y1-d->y0; vec3 e = vsub(c, cam.pos); if (vdot(e, e) > 1600) continue; vec3 nr = vadd(c, V3(d->xaxis ? (cam.pos.x < d->p ? -.5f : .5f) : 0, 1, d->xaxis ? 0 : cam.pos.z < d->p ? -.5f : .5f)); if (!world_visible(nr, 2)) continue; pbegin(nr); gfx_rot_y(R, d->xaxis ? PI/2 : 0); for (int k = 0; k < 3; k++) { R[k] *= w; R[3+k] *= h; R[6+k] *= .22f; } c.y += door_open[i]*h; prop(m_shutter, R, c, 1/256.f); }
    const BoxSpot *b = &BOXSPOT[gm.box_at]; vec3 bp = V3(b->x, b->y, b->z); if (gm.box_state == 3 && gm.box_t > 1) bp.y += sqf(gm.box_t-1)*1.6f;
    if (world_visible(vadd(bp, V3(0, .5f, 0)), 1.4f)) { pbegin(V3(b->x+b->nx*.7f, b->y, b->z+b->nz*.7f)); float a = atan2f(b->nx, b->nz); gfx_rot_y(R, a); prop(m_boxbase, R, bp, 1/256.f); float L[9]; gfx_euler(L, a, -gm.box_lid*1.25f, 0); prop(m_boxlid, L, vadd(bp, V3(-b->nx*.36f, .62f, -b->nz*.36f)), 1/256.f); }
    vec3 pp = POWER_POS; if (world_visible(pp, .6f)) { pbegin(V3(pp.x+.8f, pp.y-1.3f, pp.z)); gfx_euler(R, PI/2, lerpf(-.9f, .9f, leverk), 0); prop(m_lever, R, pp, 1/256.f); }
    if (gm.range) range_draw();
    nades_draw(); if (gm.duel) { duel_draw(); return; }
    if (gm.box_state == 1 || gm.box_state == 2) weapon_draw_world(gm.box_gun, vadd(bp, V3(0, .75f+(gm.box_state == 1 ? fminf(1, gm.box_t/2.6f) : 1-gm.box_t/12)*.45f, 0)), atan2f(b->nx, b->nz)+PI/2, 1.25f, false);
    if (gm.charger_state) weapon_draw_world(gm.charger_slot.gun, vadd((vec3)CHARGER_POS, V3(-.35f, 1.35f+.06f*fm_sinf(gm.time*9), 0)), gm.time*3, 1.1f, gm.charger_t > 1.5f);
}
static void signs(void) {
    if (gm.train) return; if (gm.line) line_fx(); else if (gm.duel) duel_draw_fx(); else for (int i = 0; i < NWALLBUY; i++) { const WallBuy *w = &WALLBUY[i]; vec3 c = V3(w->x+w->nx*.02f, w->y, w->z+w->nz*.02f); if ((cam.pos.x-c.x)*w->nx+(cam.pos.z-c.z)*w->nz < 0 || !world_visible(vadd(c, V3(w->nx*.3f, 0, w->nz*.3f)), .9f) || dist2d(c, cam.pos) > 22) continue; spr[SP_CUSTOM] = gicon[w->gun]; bb_begin(SP_CUSTOM, BL_WALL); vec3 r = V3(w->nz*.82f, 0, -w->nx*.82f), u = V3(0, .41f, 0); bb_quad(vadd(vsub(c, r), u), vadd(vadd(c, r), u), vsub(vsub(c, r), u), vsub(vadd(c, r), u), RGBA32(255, 250, 236, 255)); bb_end(); }
    bool any = false; for (int i = 0; i < 6; i++) if (dr[i].on && (dr[i].t > 6 || (int)(dr[i].t*6) & 1)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(vadd(dr[i].p, V3(0, .95f, 0)), .75f, .75f, 0, RGBA32(80, 255, 120, 210)); }
    for (int i = 0; i < lv->nglow; i++) { const Glow *g = &lv->glow[i]; vec3 p = V3(g->x, g->y, g->z); float d = vlen(vsub(p, cam.pos)); if (d > 24 || !world_visible(p, .5f)) continue; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(p, .55f, .55f, 0, RGBA32(g->r, g->g, g->b, 130)); }
    if (!lv->nwin) { if (any) bb_end(); return; }
    for (int i = 0; i < NPERK; i++) if (gm.power || PERKSPOT[i].perk == PK_WIND) { const PerkSpot *q = &PERKSPOT[i]; vec3 p = V3(q->fx+q->nx*.15f, q->y+1.75f, q->fz+q->nz*.15f); if (dist2d(p, cam.pos) > 18 || !world_visible(p, .8f)) continue; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(p, .8f, .5f, 0, RGBA32(PKC[q->perk][0], PKC[q->perk][1], PKC[q->perk][2], 120)); }
    if (gm.power) { vec3 p = vadd((vec3)CHARGER_POS, V3(-.5f, 1.4f, 0)); if (world_visible(p, 1)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(p, .8f, .8f, 0, RGBA32(80, 255, 230, 110+(int)(40*fm_sinf(gm.time*4)))); } }
    { const BoxSpot *b = &BOXSPOT[gm.box_at]; vec3 p = V3(b->x, b->y, b->z); if (world_visible(vadd(p, V3(0, 1, 0)), 1.5f)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(vadd(p, V3(b->nx*.1f, 1.1f, b->nz*.1f)), .5f, 1.1f+gm.box_lid*.4f, 0, RGBA32(110, 200, 255, 60+(int)(gm.box_lid*120))); } }
    if (any) bb_end();
    any = false; static const uint8_t IC[NPU] = { 5, 6, 7, 8, 9 }; for (int i = 0; i < 6; i++) if (dr[i].on && (dr[i].t > 6 || (int)(dr[i].t*6) & 1)) { if (!any) { bb_begin(SP_ICONS, BL_ALPHA); any = true; } int k = IC[dr[i].kind]; bb_uv(k % 8*16, k/8*16, k % 8*16+15.5f, k/8*16+15.5f); float w = fm_cosf(gm.time*2.5f)*.34f; if (fabsf(w) < .05f) w = .05f; bb_draw(vadd(dr[i].p, V3(0, .95f+.06f*fm_sinf(gm.time*3), 0)), fabsf(w), .34f, 0, RGBA32(255, 224, 110, 255)); } if (any) bb_end();
}
static void muzzle_flash(void) { if (wp.flash <= 0 || gm.demo || diag.off & (DG_GUN | DG_FX)) return; hud_2d(); bool oc = wp.slot[wp.cur].oc; float s = (GUNS[wp.slot[wp.cur].gun].kick > 2 ? 40 : 27)*(1-.35f*wp.ads)*(.8f+.4f*frand()), x = wp.muzzlex, y = wp.muzzley; rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (TEX0,0,PRIM,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end(); rdpq_set_prim_color(oc ? RGBA32(130, 255, 240, 255) : wp.slot[wp.cur].gun == G_STORM ? RGBA32(140, 210, 255, 255) : RGBA32(255, 236, 200, 255)); rdpq_sprite_upload(TILE0, spr[SP_FLASH], NULL); rdpq_texture_rectangle_scaled(TILE0, x-s*.8f, y-s, x+s*.8f, y+s, 0, 0, 32, 32); }
void game_scene(void) {
    prof_t = TICKS_READ(); gfx_camera(); world_see(); if (!gm.demo && !gm.over) { weapon_draw(); t3d_viewport_attach(&vp); } PROF(PR_GUN); snd_update(); if (gm.line) line_bodies(); else zombie_draw(); if (gm.players > 1) duo_draw(); PROF(PR_ZOMBIE); snd_update(); PROF(PR_SND);
    props(); world_draw(); PROF(PR_WORLD); world_draw_sky(); PROF(PR_SKY); signs(); if (!(diag.off & DG_FX)) zombie_draw_fx(); if (gm.players > 1) duo_draw_fx(); fx_draw(); muzzle_flash(); PROF(PR_FX); snd_update(); PROF(PR_SND);
}
void game_draw(void) {
    if (gm.players > 1 && !gm.demo) {        // whoever is out until the next round leaves the whole screen to the other
        int o0 = mine(0)->out && !gm.over, o1 = (mine(1)->out && !gm.over) || duel_bot(); for (int i = 0; i < 2; i++) { if (i ? o1 : o0) continue; ply(i); view_set(o0 || o1 ? -1 : i); game_scene(); hud_draw(); } ply(0); view_set(-1); if (!o0 && !o1) { hud_2d(); fill(0, SCRH/2-1, SCRW, SCRH/2+1, RGBA32(0, 0, 0, 255)); } PROF(PR_HUD); return; }
    game_scene(); if (!gm.demo) hud_draw(); PROF(PR_HUD); }
void game_run(bool two) {
    game_start(); if (two) { body_load(); coop_reset(); duo_begin(); } snd_music(MUS_AMB); diag_reset(); frame_dt(); int pause = 0;
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); for (int i = 0; i < gm.players; i++) { if (gm.players > 1) ply(i); input_update(dt); } if (gm.players > 1) ply(0);
        if (!pause) { int who = -1; for (int i = 0; i < gm.players; i++) if ((i == me ? in : other[i].in).start_p) who = i; game_update(dt); if (who >= 0 && !gm.over) { pause = who+1; if (gm.players > 1) ply(who); in.start_p = in.a = false; snd_play(S_UI, .8f); } } PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw();
        if (pause) { if (gm.players > 1) ply(pause-1); int r = menu_pause(); if (r == 1) pause = 0; if (r == 2) { gfx_end(); break; } }
        gfx_end(); if (gm.over && gm.over_t > 3.2f) { if (two) { coop_over(); body_free(); } else menu_over(); return; }
    } snd_stop_all(); if (two) { gm.players = 1; ply(0); body_free(); }
}
