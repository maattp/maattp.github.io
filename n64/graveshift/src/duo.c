// Two players on one screen: whose turn it is to be "the player", which pads they hold, the body the other one sees, and the co-op rules.
#include "game.h"
#include "soldier_gen.h"
Both other[2]; const color_t PCOL[2] = { {255, 122, 72, 255}, {104, 178, 255, 255} };
#define NPT 8                       // points stored with every frame: head, chest, pelvis, shins, grip, along the barrel, above it
#define BLEED 35.f
#define HELP 3.f

void ply(int i) { if (i == me) return; Both *o = &other[me]; o->pl = pl; o->wp = wp; o->in = in; o->cam = cam; o->my = my; me = i; o = &other[i]; pl = o->pl; wp = o->wp; in = o->in; cam = o->cam; my = o->my; }
Player *plr(int i) { return i == me ? &pl : &other[i].pl; } Mine *mine(int i) { return i == me ? &my : &other[i].my; }
static Weapon *wpn(int i) { return i == me ? &wp : &other[i].wp; }
int ply_near(vec3 p) { bool a = !plr(0)->down, b = !plr(1)->down; if (a != b) return b; return dist2d(plr(1)->pos, p)+fabsf(plr(1)->pos.y-p.y)*2 < dist2d(plr(0)->pos, p)+fabsf(plr(0)->pos.y-p.y)*2; }

// ------------------------------------------------------------------ pads: each player has one or two, in any mix, handed out in the order of the ports
static int port[2][2] = { {0, -1}, {1, -1} }, want, have; static const uint8_t SPLIT[4][2] = { {2, 2}, {2, 1}, {1, 2}, {1, 1} };
static int found(int *c) { int n = 0; for (int i = 0; i < 4; i++) if (joypad_is_connected(i)) c[n++] = i; return n; }
int duo_ready(void) {
    int c[4], n = found(c), k = 0; if (n < 2) return n; have = want; while (SPLIT[have][0]+SPLIT[have][1] > n) have = (have+1) % 4;
    for (int p = 0; p < 2; p++) { port[p][0] = c[k++]; port[p][1] = SPLIT[have][p] > 1 ? c[k++] : -1; } return n;
}
void duo_split(int s) { int c[4], n = found(c); if (n < 2) return; duo_ready(); want = have; do want = (want+s+4) % 4; while (SPLIT[want][0]+SPLIT[want][1] > n); duo_ready(); }
void duo_solo(void) { int c[4], n = found(c); if (n) { port[0][0] = c[0]; port[0][1] = n > 1 ? c[1] : -1; } }        // against a bot: both pads are player 1's
void duo_names(char *split, char *ports) {
    sprintf(split, "%d + %d", SPLIT[have][0], SPLIT[have][1]); char a[2][16]; for (int p = 0; p < 2; p++) if (port[p][1] >= 0) sprintf(a[p], "PORTS %d %d", port[p][0]+1, port[p][1]+1); else sprintf(a[p], "PORT %d", port[p][0]+1); sprintf(ports, "P1  %s    P2  %s", a[0], a[1]);
}
void duo_pads(int *l, int *r) { *l = port[me][0]; *r = port[me][1]; }

static void enter(int i) { memset(&my, 0, sizeof my); memset(&cam, 0, sizeof cam); cam.fov = 52; hud_reset(); player_reset(); weapon_reset(); pl.pos.x += i ? -.7f : .7f; cam.pos = vadd(pl.pos, V3(0, 1.62f, 0)); cam.yaw = pl.yaw; }
static struct { float lf, tw; int la; } bd[2];
void duo_begin(void) { duo_ready(); gm.players = 2; memset(bd, 0, sizeof bd); for (int i = 0; i < 2; i++) { ply(i); enter(i); } ply(0); flow_update(pl.pos, true); }

// ------------------------------------------------------------------ the body
typedef struct { uint32_t vert, idx; uint8_t nv, last; uint16_t ni; } __attribute__((packed)) RawBatch;
typedef struct { uint8_t *d; int16_t *pts; uint32_t off[3], stride[3]; rspq_block_t *blk[3][3]; int tris[3]; } Rig; static Rig up_, leg_; static sprite_t *tb[2], *th[2];      // upper body and legs move apart from each other
static void rig_load(Rig *g, const char *fn) {
    int sz; g->d = asset_load(fn, &sz); uint32_t *h = (uint32_t *)g->d; g->pts = (int16_t *)(g->d+h[2]); RawBatch *rb = (RawBatch *)(g->d+h[3]); uint8_t *ib = g->d+h[4]; uint16_t *pt = (uint16_t *)(h+11); static Batch tmp[64];
    for (int l = 0; l < 3; l++) { g->off[l] = h[5+l*2]; g->stride[l] = h[6+l*2]; g->tris[l] = 0; for (int p = 0; p < 3; p++) { int a = pt[(l*3+p)*2], n = pt[(l*3+p)*2+1]; for (int k = 0; k < n; k++) { RawBatch *r = &rb[a+k]; tmp[k] = (Batch){ r->vert, r->idx, r->nv, r->last, r->ni, 0 }; g->tris[l] += r->ni; t3d_indexbuffer_convert((int16_t *)(ib+r->idx), r->ni); } g->blk[l][p] = n ? part_record(ib, tmp, n, 1) : NULL; } }
    data_cache_hit_writeback_invalidate(g->d, sz);
}
static void rig_free(Rig *g) { for (int i = 0; i < 9; i++) if (g->blk[i/3][i % 3]) rspq_block_free(g->blk[i/3][i % 3]); free(g->d); memset(g, 0, sizeof *g); }
void body_load(void) { if (up_.d) return; rig_load(&up_, "rom:/soldier_up.zmb"); rig_load(&leg_, "rom:/soldier_leg.zmb"); for (int i = 0; i < 2; i++) { char b[24]; sprintf(b, "sbody%d.ci4", i); tb[i] = load_spr(b); sprintf(b, "shead%d.ci4", i); th[i] = load_spr(b); } }
void body_free(void) { if (!up_.d) return; rspq_wait(); rig_free(&up_); rig_free(&leg_); for (int i = 0; i < 2; i++) { sprite_free(tb[i]); sprite_free(th[i]); } }

#define FR(T, a, f) ({ int n = T##ANIM[a].n, k = (int)(f); T##ANIM[a].first+(k < 0 ? 0 : k >= n ? n-1 : k); })
static void body_step(int i, float dt) {       // legs: which way, how fast
    Player *p = plr(i); float s = fm_sinf(p->yaw), c = fm_cosf(p->yaw), f = p->vel.x*s+p->vel.z*c, l = p->vel.x*c-p->vel.z*s, v = sqrtf(f*f+l*l), tw = 0, nat = 3.6f; int a = LA_STAND;
    if (p->down) a = LA_KNEEL; else if (v > .5f) { if (fabsf(l) > fabsf(f)*1.7f) { a = l > 0 ? LA_LEFT : LA_RIGHT; nat = 2.9f; } else if (f < 0) { a = LA_BACK; nat = 2.8f; tw = atan2f(-l, -f); } else { a = p->sprint ? LA_RUN : LA_JOG; nat = p->sprint ? 5.2f : 3.6f; tw = atan2f(l, f); } }
    bd[i].la = a; bd[i].tw = approach(bd[i].tw, CLAMPF(tw, -.7f, .7f), dt*10); int n = LANIM[a].n; if (n > 1) { bd[i].lf += dt*24*CLAMPF(v/nat, .5f, 1.6f); while (bd[i].lf >= n) bd[i].lf -= n; }
}
static bool frames(int i, int *up, int *leg) {     // true: dead, one pose for all of it
    const Player *p = plr(i); const Weapon *w = wpn(i); float t = w->dur > 0 ? CLAMPF(w->t/w->dur, 0, 1) : 1; *leg = FR(L, bd[i].la, bd[i].lf);
    if ((gm.over || gm.duel) && p->down) { float q = (gm.duel ? p->dead_t : gm.over_t)*15; *up = FR(U, UA_DEATHB, q); *leg = FR(L, LA_DEATHB, q); return true; }
    *up = w->state == WS_RELOAD ? FR(U, UA_RELOAD, t*15.9f) : w->state == WS_MELEE ? FR(U, UA_MELEE, t*9.9f) : w->state == WS_THROW ? FR(U, UA_THROW, t*11.9f) : p->sprint ? FR(U, UA_CARRY, bd[i].lf*12/14) : w->flash > 0 ? FR(U, UA_KICK, (p->pitch+1)*2+.5f) : FR(U, UA_AIM, (p->pitch+1)*4+.5f); return false;
}
static vec3 spoint(vec3 o, int f, int k, float yaw) { const int16_t *q = up_.pts+f*NPT*3+k*3; float s = fm_sinf(yaw), c = fm_cosf(yaw), x = q[0]/256.f, y = q[1]/256.f, z = q[2]/256.f; return V3(o.x+x*c+z*s, o.y+y, o.z-x*s+z*c); }
static float hips(int up, int leg) { return (leg_.pts[leg*NPT*3+7]-up_.pts[up*NPT*3+7])/256.f; }        // how far the legs have let the upper body down
// The same points and sizes as for the dead. fat: how much wider than the body still counts, for shots from far away.
bool pose_ray(const Pose *b, float fat, vec3 o, vec3 d, float maxt, float *t, int *zone) {
    if (!up_.d || b->dead) return false; if (b->big > 0 && b->big != 1) { Pose q = *b; q.big = 0; o = vadd(b->pos, vmul(vsub(o, b->pos), 1/b->big)); if (!pose_ray(&q, fat, o, d, maxt/b->big, t, zone)) return false; *t *= b->big; return true; } vec3 c = vsub(vadd(b->pos, V3(0, .9f, 0)), o); float k = vdot(c, d), m = maxt, q; if (k < -1.2f || k-1.4f > maxt) return false; vec3 e = vmad(c, d, -k); if (vdot(e, e) > sqf(1.3f+fat)) return false;
    int z = -1; float dy = hips(b->up, b->leg), s = fm_sinf(b->yaw+b->tw), h = fm_cosf(b->yaw+b->tw); vec3 w[5]; for (int j = 0; j < 3; j++) { w[j] = spoint(b->pos, b->up, j, b->yaw); w[j].y += dy; } for (int j = 3; j < 5; j++) { const int16_t *g = leg_.pts+b->leg*NPT*3+j*3; float x = g[0]/256.f, v = g[2]/256.f; w[j] = V3(b->pos.x+x*h+v*s, b->pos.y+g[1]/256.f, b->pos.z-x*s+v*h); }
    if (capsule(o, d, w[0], w[0], .18f+fat*.45f, &q) && q < m) { m = q-.05f; z = 2; } if (capsule(o, d, w[1], w[2], .28f+fat, &q) && q < m) { m = q; z = 1; } for (int j = 3; j < 5; j++) if (capsule(o, d, w[2], w[j], .15f+fat, &q) && q < m) { m = q; z = 0; }
    if (z < 0) return false; *t = fmaxf(0, m); *zone = z; return true;
}
static Pose pose(int i) { const Player *p = plr(i); Pose b = { p->pos, p->yaw, bd[i].tw, 0, 0, false }; b.dead = frames(i, &b.up, &b.leg); return b; }
bool duo_ray(int i, vec3 o, vec3 d, float maxt, float *t, int *zone) { if (!up_.d) return false; Pose b = pose(i); return pose_ray(&b, 0, o, d, maxt, t, zone); }
static int far_body(vec3 p) { float d = vlen(vsub(p, cam.pos))*cam.fov/52; return d > 15 ? 2 : d > 6; }
void poses_draw(const Pose *b, const uint8_t *skin, const vec3 *light, int n) {     // each skin's two textures are loaded once, however many wear it
    T3DMat4FP *mu[MAXPOSE], *ml[MAXPOSE]; int l[MAXPOSE]; float R[9]; if (!up_.d || !n) return;
    for (int j = 0; j < n; j++) { l[j] = far_body(b[j].pos); mu[j] = gfx_mat(); ml[j] = gfx_mat(); vec3 at = b[j].pos; float k_ = b[j].big > 0 ? b[j].big : 1; if (!b[j].dead) at.y += hips(b[j].up, b[j].leg)*k_; gfx_rot_y(R, b[j].yaw); gfx_trs(mu[j], R, at, k_/256.f); gfx_rot_y(R, b[j].yaw+(b[j].dead ? 0 : b[j].tw)); gfx_trs(ml[j], R, b[j].pos, k_/256.f); stat_tris += up_.tris[l[j]]+leg_.tris[l[j]]; }
    mode_lit(light[0], V3(0, 0, 0));
    for (int c = 0; c < 2; c++) for (int k = 0; k < 2; k++) { bool any = false; for (int j = 0; j < n; j++) {
        if (skin[j] != c) continue; if (!any) { any = true; rdpq_sync_pipe(); rdpq_sync_load(); rdpq_sync_tile(); rdpq_sprite_upload(TILE0, k ? th[c] : tb[c], &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE }); }
        if (n > 1) lit_set(light[j]); int q = l[j];
        if (!k) { t3d_segment_set(1, leg_.d+leg_.off[q]+leg_.stride[q]*b[j].leg); t3d_matrix_push(ml[j]); rspq_block_run(leg_.blk[q][1]); t3d_matrix_pop(1); }
        t3d_segment_set(1, up_.d+up_.off[q]+up_.stride[q]*b[j].up); t3d_matrix_push(mu[j]); rspq_block_run(up_.blk[q][k ? 2 : 0]); t3d_matrix_pop(1);
    } }
}
vec3 pose_gun(const Pose *b, float R[9]) {      // where the hands hold it, and which way it points
    vec3 g = spoint(b->pos, b->up, 5, b->yaw), z = vsub(spoint(b->pos, b->up, 6, b->yaw), g), y = vsub(spoint(b->pos, b->up, 7, b->yaw), g); z = vmul(z, 1/fmaxf(vlen(z), .01f)); y = vmul(y, 1/fmaxf(vlen(y), .01f)); vec3 x = V3(y.y*z.z-y.z*z.y, y.z*z.x-y.x*z.z, y.x*z.y-y.y*z.x);
    for (int k = 0; k < 3; k++) { R[k] = x.v[k]; R[3+k] = y.v[k]; R[6+k] = z.v[k]; } g.y += hips(b->up, b->leg); if (b->big > 0) g = vadd(b->pos, vmul(vsub(g, b->pos), b->big)); return g;
}
static bool shown; static vec3 tip;
void duo_draw(void) {
    shown = false; int i = !me; const Player *p = plr(i); const Weapon *w = wpn(i); if (!up_.d || mine(i)->out) return; if (!world_visible(vadd(p->pos, V3(0, .9f, 0)), 1.2f) || world_hidden(V3(p->pos.x-.9f, p->pos.y, p->pos.z-.9f), V3(p->pos.x+.9f, p->pos.y+2, p->pos.z+.9f))) return;
    shown = true; Pose b = pose(i); uint8_t sk = i; vec3 q = vadd(vmul(node_light(p->pos), .92f), V3(.16f, .16f, .17f)); if (w->flash > 0) q = vadd(q, V3(.3f, .25f, .12f)); if (duel_flare(i) > 0) q = vadd(q, vmul(V3(.1f, .35f, .8f), duel_flare(i))); else if (p->hurt_t < .12f) q = vadd(q, V3(.5f, .1f, .1f));
    poses_draw(&b, &sk, &q, 1); const Slot *s = &w->slot[w->cur]; if (b.dead || s->gun < 0 || w->state == WS_DRINK) return;
    float R[9]; vec3 g = pose_gun(&b, R); tip = weapon_draw_held(s->gun, s->oc, g, R, 1.1f, q);
}
void duo_draw_fx(void) {
    if (!shown) return; int i = !me; const Player *p = plr(i); const Weapon *w = wpn(i); vec3 c = vadd(p->pos, V3(0, .02f, 0)); float s = .48f;
    bb_begin(SP_SHADOW, BL_DECAL); bb_quad(vadd(c, V3(-s, 0, s)), vadd(c, V3(s, 0, s)), vadd(c, V3(-s, 0, -s)), vadd(c, V3(s, 0, -s)), RGBA32(0, 0, 0, 130)); bb_end();
    if (w->flash > 0) { float k = GUNS[w->slot[w->cur].gun].kick > 2 ? .62f : .42f; k *= .8f+.4f*frand(); bb_begin(SP_FLASH, BL_ADD); bb_draw(tip, k, k, frand()*3, w->slot[w->cur].oc ? RGBA32(130, 255, 240, 255) : RGBA32(255, 226, 170, 255)); bb_end(); }
}
// A frame for both of them: their bodies, and no standing inside each other.
void duo_step(float dt) {
    for (int i = 0; i < 2; i++) body_step(i, dt); if (mine(0)->out || mine(1)->out || (gm.duel && (plr(0)->down || plr(1)->down))) return; vec3 v = vsub(plr(1)->pos, plr(0)->pos); float d = sqrtf(v.x*v.x+v.z*v.z); if (d > .62f || fabsf(v.y) > 1.5f) return;
    if (d < .01f) { v.x = .01f; d = .01f; } float k = (.62f-d)*.5f*fminf(1, dt*14)/d; for (int i = 0; i < 2; i++) { ply(i); if (pl.down) continue; pl.pos.x += i ? v.x*k : -v.x*k; pl.pos.z += i ? v.z*k : -v.z*k; move_circle(&pl.pos, .34f, 1.7f, .42f, true); }
}

// ------------------------------------------------------------------ co-op: nobody is lost while the other one can still get there
static int downs[2];
void coop_down(void) {
    Mine *o = mine(!me); downs[me]++; if (gm.charger_state && gm.charger_own == me) { Slot *s = &wp.slot[wp.cur]; s->oc = true; s->mag = weapon_mag(s); s->reserve = weapon_reserve(s); gm.charger_state = 0; }
    bool wind = pl.perks >> PK_WIND & 1; pl.perks = 0; pl.down = true; pl.sprint = false; pl.dead_t = 0; my.rise = wind; my.last = false; my.mend = 0;
    if (!wind && plr(!me)->down && !o->rise) { pl.hp = 0; gm.over = true; gm.over_t = 0; o->last = false; return; }
    pl.hp = 1; if (wind) { hud_banner("SECOND WIND", COL_CYAN); return; }
    my.last = true; my.bleed = BLEED; my.kept = wp; weapon_reset(); hud_banner("YOU ARE DOWN", COL_RED); snprintf(o->ban, sizeof o->ban, "PLAYER %d IS DOWN", me+1); o->ban_c = PCOL[me]; o->ban_t = 2.8f; snd_play(S_DENY, .8f);
}
static void stand(void) { pl.down = my.last = my.rise = my.out = false; pl.hp = player_maxhp(); pl.hurt_t = 9; pl.revive_t = 2.5f; pl.vig = 0; my.mend = 0; }
void coop_player(float dt) {
    my.mended = 0; if (!pl.down) { my.rise = false; return; } if (gm.over || !my.last) return;
    if (my.up) { if (my.mend >= 1) { Weapon k = my.kept; stand(); wp = k; wp.state = WS_RAISE; wp.t = 0; wp.dur = .5f; wp.flash = wp.ads = 0; hud_banner("BACK ON YOUR FEET", COL_GREEN); snd_play(S_PERK, .6f); } } else { my.mend = 0; my.bleed -= dt; }
    my.up = false; if (my.last && my.bleed <= 0) { my.last = false; my.out = true; Mine *o = mine(!me); snprintf(o->ban, sizeof o->ban, "PLAYER %d RETURNS NEXT ROUND", me+1); o->ban_c = PCOL[me]; o->ban_t = 2.8f; }
}
void coop_round(void) { for (int i = 0; i < 2; i++) { ply(!me); pl.nades = pl.nades+2 > 4 ? 4 : pl.nades+2; if (my.out) { vec3 s = START_POS; stand(); pl.hp = 100; pl.pos = s; pl.vel = V3(0, 0, 0); pl.yaw = PI; pl.pitch = 0; cam.roll = 0; weapon_reset(); if (pl.points < 1500) pl.points = 1500; } } }
bool coop_help(void) {
    Player *p = plr(!me); Mine *o = mine(!me); if (!o->last || dist2d(p->pos, pl.pos) > 1.6f || fabsf(p->pos.y-pl.pos.y) > 1.4f) return false;
    snprintf(my.prompt, sizeof my.prompt, "HOLD A  HELP P%d", !me+1); if (in.use) { in.reload_p = false; o->up = true; o->mend += 1/(HELP/(pl.perks >> PK_WIND & 1 ? .5f : 1))*gm.dt; my.mended = o->mend; } return true;
}
static void bar(float cx, float y, float k, color_t c) { fill(cx-41, y, cx+41, y+5, RGBA32(20, 24, 28, 255)); fill(cx-40, y+1, cx-40+80*CLAMPF(k, 0, 1), y+4, c); }
static const color_t PKC[NPERKS] = { {214, 66, 52, 255}, {86, 196, 96, 255}, {240, 170, 60, 255}, {88, 190, 236, 255}, {238, 222, 90, 255} };
void hud_name(int i, const char *s, color_t c, bool always) {       // over the other one's head; on the edge of the view if it must be found
    const Player *p = plr(i); vec3 h = vadd(p->pos, V3(0, p->down ? 1.45f : 2.05f, 0)); float x, y, w, x0 = view.x+SAFEX+14, x1 = view.x+view.w-SAFEX-14, y0 = fmaxf(view.y+26, 40), y1 = view.y+view.h-34; bool on = gfx_project(h, &x, &y, &w);
    if (!on) { if (!always) return; vec3 v = vsub(h, cam.pos); x = vdot(v, cam.r) > 0 ? x1 : x0; y = (y0+y1)/2; } else if (!always && (x < x0-10 || x > x1+10)) return; txt(F_SMALL, c, 1, CLAMPF(x, x0, x1), CLAMPF(y, y0, y1), "%s", s);
}
void hud_gun(float rx, float by) { const Slot *s = &wp.slot[wp.cur]; float k = sv.wide ? 1 : 4/3.f;
    int low = s->mag*4 <= weapon_mag(s); txt(F_SMALL, s->oc ? COL_CYAN : COL_WHITE, 2, rx, by-16, "%s", weapon_name(s)); txt(F_SMALL, s->reserve ? COL_GREY : COL_RED, 2, rx, by, "%d", s->reserve); txt(F_MED, low ? COL_RED : COL_WHITE, 2, rx-(s->reserve > 99 ? 22 : 16)*k, by, "%d", s->mag); for (int i = 0; i < pl.nades; i++) icon(10, rx-5-i*10, by-32, 12, RGBA32(214, 226, 190, 255));
}
void hud_low(float cx, float y) { const Slot *s = &wp.slot[wp.cur]; if (s->mag == 0 && s->reserve > 0 && wp.state == WS_READY) txt(F_SMALL, COL_RED, 1, cx, y, two_pads ? "RB  RELOAD" : "RELOAD"); else if (s->mag+s->reserve == 0) txt(F_SMALL, COL_RED, 1, cx, y, "NO AMMO"); }
void coop_hud(void) {
    Mine *o = mine(!me); Player *p = plr(!me); float k = sv.wide ? 1 : 4/3.f, cx = view.x+view.w/2, cy = view.y+view.h/2, bx = SAFEX+2, by = fminf(view.y+view.h-5, SCRH-SAFEY-3), rx = SCRW-SAFEX-2, ty = fmaxf(view.y+12, SAFEY+10);
    if (o->last) { char b[24]; snprintf(b, sizeof b, "HELP P%d  %d", !me+1, (int)o->bleed+1); hud_name(!me, b, frame_no & 8 ? COL_WHITE : COL_RED, true); } else if (!o->out && !p->down) hud_name(!me, me ? "P1" : "P2", PCOL[!me], false);
    txt(F_BIG, gm.intro_t > 0 && frame_no/6 % 2 ? COL_WHITE : RGBA32(224, 44, 28, 255), 0, bx, by, "%d", gm.round ? gm.round : 1); float px = bx+(gm.round > 9 ? 40 : 23)*k;
    txt(F_MED, PCOL[me], 0, px, by, "%d", (int)my.shown_pts); for (int i = 0; i < 8; i++) if (my.pop[i].t > 0) { float q = 1-my.pop[i].t/.9f; txt(F_SMALL, my.pop[i].v > 0 ? RGBA32(255, 226, 120, 255) : RGBA32(255, 90, 70, 255), 0, px+44+q*22+my.pop[i].dx, by-6-q*20, "%+d", my.pop[i].v); }
    int n = 0; for (int i = 0; i < NPERKS; i++) if (pl.perks >> i & 1) { float x = bx+7+n++*17; fill(x-7, by-41, x+7, by-24, PKC[i]); fill(x-6, by-40, x+6, by-25, RGBA32(28, 24, 26, 255)); icon(i, x, by-32.5f, 14, RGBA32(255, 250, 236, 255)); }
    hud_gun(rx, by);
    float tx = rx-8; if (gm.insta_t > 0) { if (gm.insta_t > 5 || frame_no & 4) icon(6, tx, ty+2, 16, COL_YEL); tx -= 20; } if (gm.double_t > 0 && (gm.double_t > 5 || frame_no & 4)) icon(7, tx, ty+2, 16, COL_YEL);
    float py = cy+34;
    if (my.last) { if (my.mend > 0) { txt(F_SMALL, COL_GREEN, 1, cx, py, "HOLD ON"); bar(cx, py+4, my.mend, COL_GREEN); } else { txt(F_SMALL, COL_RED, 1, cx, py, "BLEEDING OUT"); bar(cx, py+4, my.bleed/BLEED, COL_RED); } }
    else if (pl.down && !gm.over) { txt(F_SMALL, COL_CYAN, 1, cx, py, "GETTING UP"); bar(cx, py+4, pl.dead_t/5.5f, COL_CYAN); }
    else if (my.mended > 0) { txt(F_SMALL, COL_GREEN, 1, cx, py, "HELPING PLAYER %d", !me+1); bar(cx, py+4, my.mended, COL_GREEN); }
    else if (my.prompt[0]) { const char *q = my.prompt; bool h = !strncmp(q, "HOLD A ", 7), t = h || !strncmp(q, "A  ", 3); if (two_pads && t) txt(F_SMALL, COL_WHITE, 1, cx, py, "%sLA%s", h ? "HOLD " : "", h ? q+6 : q+1); else txt(F_SMALL, COL_WHITE, 1, cx, py, "%s", q); }
    else hud_low(cx, py);
    if (my.ban_t > 0 && (my.ban_t > .5f || frame_no & 1)) txt(F_MED, my.ban_c, 1, cx, view.half ? cy-22 : 62, "%s", my.ban); if (gm.over) txt(F_MED, COL_RED, 1, cx, cy, "SHIFT OVER");
    if (o->out && !gm.over && my.ban_t <= 0) txt(F_SMALL, PCOL[!me], 1, cx, ty+4, "PLAYER %d RETURNS NEXT ROUND", !me+1);
}
void coop_over(void) {
    int r = gm.round, k[2], h[2], p[2], d[2] = { downs[0], downs[1] }; for (int i = 0; i < 2; i++) { k[i] = plr(i)->kills; h[i] = plr(i)->heads; p[i] = plr(i)->points; sv.kills += k[i]; sv.heads += h[i]; } bool best = r > sv.best_coop; if (best) sv.best_coop = r > 255 ? 255 : r; sv.games++; save_write(); snd_stop_all(); snd_music(MUS_OVER); demo_begin(); gm.round = r; float t = 0;
    for (;;) {
        gfx_begin(); float dt = frame_dt(); t += dt; input_update(dt); demo_step(dt); snd_update(); game_draw(); hud_2d(); fill(sv.wide ? 46 : 26, 36, sv.wide ? 274 : 294, 206, RGBA32(12, 10, 16, 190)); txt(F_MED, COL_RED, 1, 160, 58, "SHIFT OVER"); txt(F_MED, COL_WHITE, 1, 160, 82, "YOU LASTED %d ROUND%s", r, r == 1 ? "" : "S"); if (best) txt(F_SMALL, COL_YEL, 1, 160, 96, "NEW TWO PLAYER BEST");
        static const char *N[] = { "KILLS", "HEADSHOTS", "TIMES DOWN", "POINTS" }; int *v[] = { k, h, d, p }; for (int i = 0; i < 2; i++) txt(F_SMALL, PCOL[i], 2, 196+i*56, 114, "PLAYER %d", i+1); for (int j = 0; j < 4; j++) { txt(F_SMALL, COL_GREY, 0, 68, 130+j*14, "%s", N[j]); for (int i = 0; i < 2; i++) { int a = v[j][i], b = v[j][!i]; txt(F_SMALL, (j == 2 ? a < b : a > b) ? COL_YEL : COL_WHITE, 2, 196+i*56, 130+j*14, "%d", a); } }
        if (t > 1.2f) txt(F_SMALL, COL_YEL, 1, 160, 196, "A  CONTINUE"); gfx_end(); snd_update(); if (t > 1.2f && (in.a || in.start_p)) return;
    }
}
void coop_reset(void) { downs[0] = downs[1] = 0; }
