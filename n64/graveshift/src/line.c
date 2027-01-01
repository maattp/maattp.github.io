// High Line: one rifle on a catwalk above a freight yard. Raiders below go about their business until they work out where the shots come from,
// then take cover and shoot back. Every shot at the player is announced (a laser, an arrow, a beep) and can be dodged by stepping behind a panel.
#include "game.h"
#include "soldier_gen.h"
#define HY 8.0f                     // the catwalk
#define MAXR 14
#define TRK 26.0f                   // the line the trains use
enum { K_RAIDER, K_RADIO, K_CLIMBER, K_MARKSMAN, K_HEAVY };
enum { R_OFF, R_WALK, R_IDLE, R_LOOK, R_RUN, R_HIDE, R_STEP, R_AIM, R_BACK, R_CALL, R_CLIMB, R_BOARD, R_STRIKE, R_DEAD };
typedef struct {
    int st, kind, at, to, goal, cover, shots, burst, ladder, anim; bool los, told, flush; vec3 pos, lock, home; float yaw, want, hp, aware, calm, t, wait, think, lost, flash, hurt, lf, tw, v, lane, warn, scale, pitch, chase;
} Raider;
static Raider rd[MAXR];
// ---- where they can walk. Cover has a second spot, a step to the side (or the same one, where standing up is enough), to shoot from.
typedef struct { float x, z, px, pz; } Way;
static const Way WP[] = { {11.3f, 49.5f}, {11.3f, 45.6f}, {30, 49.5f}, {30, 46.25f}, {48.8f, 49.5f}, {48.8f, 45}, {3, 45}, {23.5f, 46}, {36, 46}, {57, 45}, {3, 41}, {13, 41}, {23, 41}, {34, 42}, {45, 41}, {56.5f, 41}, {8.2f, 41}, {27, 41}, {33.3f, 40.5f}, {50.6f, 41},
    {8.2f, 33.6f}, {13.5f, 33.6f}, {26.6f, 33.5f}, {33.3f, 33.5f}, {47, 33.6f}, {50.6f, 33.5f}, {8.3f, 28.8f}, {12, 28.8f}, {20, 28.8f}, {25, 28.8f}, {34, 28.8f}, {38, 28.8f}, {47.5f, 28.8f}, {57.5f, 28.8f}, {57.5f, 34}, {2, 28.8f}, {2, 36},
    {4, 23}, {11, 23.2f}, {19, 23.4f}, {26, 23}, {36, 23.2f}, {46, 23.2f}, {56.8f, 23.4f}, {4, 16.5f}, {11, 17.6f}, {18.5f, 16}, {31, 16}, {39.5f, 16.5f}, {56, 17}, {5, 8}, {12, 8}, {18.9f, 6.5f}, {25, 9}, {31, 8}, {41.1f, 6.5f}, {48, 9}, {56.6f, 8},
#define LAD 58
    {18.9f, 4.4f}, {41.1f, 4.4f}, {1.65f, 24}, {58.35f, 24},
#define COV 62
    {8.9f, 15.3f, 7.1f, 14.9f}, {13.1f, 15.3f, 14.9f, 14.9f}, {22.9f, 20.3f, 21.1f, 19.9f}, {27.1f, 20.3f, 28.9f, 19.9f}, {35.2f, 16.3f, 37.3f, 16}, {45.9f, 18.3f, 44.1f, 17.9f}, {50.1f, 18.3f, 51.9f, 17.9f}, {18.5f, 10.4f, 18.5f, 10.4f}, {31, 13.2f, 31, 13.2f}, {41.2f, 21.2f, 41.2f, 21.2f}, {54.3f, 11.8f, 54.3f, 11.8f},
    {15.7f, 32.2f, 15.7f, 32.2f}, {42.7f, 32.6f, 42.7f, 32.6f}, {29.7f, 31.2f, 29.7f, 31.2f}, {6.6f, 21, 6.6f, 21}, {31.8f, 22.5f, 31.8f, 22.5f}, {53.6f, 23.1f, 53.6f, 23.1f}, {16.6f, 22.7f, 16.6f, 22.7f}, {5.3f, 36.3f, 7.4f, 35.9f}, {53.7f, 37.3f, 51.6f, 36.9f}, {10.8f, 39.3f, 9, 39}, {24, 39.3f, 26, 39}, {36.4f, 39.3f, 34.4f, 39}, {47.6f, 39.3f, 49.4f, 39}, {21.1f, 45, 21.1f, 45}, {41.2f, 44.4f, 41.2f, 44.4f} };
#define NWP ARRAY_LEN(WP)
static const int DOOR_[3] = { 0, 2, 4 }; static const float LADX[4] = { 18.9f, 41.1f, 1.65f, 58.35f }, LADZ[4] = { 3.5f, 3.5f, 23.2f, 23.2f }; static const vec3 ROOF[3] = { {{13, 5.6f, 48.2f}}, {{47, 5.6f, 48.2f}}, {{30, 4.6f, 48.2f}} }, BOX[4] = { {{1.9f, HY, .9f}}, {{58.1f, HY, .9f}}, {{.9f, HY, 20.9f}}, {{59.1f, HY, 20.9f}} };
static uint8_t hop[NWP][NWP]; static float way[NWP][NWP]; static bool wired;
static vec3 wpos(int i) { return V3(WP[i].x, 0, WP[i].z); }
// ---- the game
enum { U_BOLT, U_STEADY, U_MAG, U_QUIET, U_PISTOL, U_ARMOR, U_FEET, U_SUPPLY, NUP };
static const struct { const char *name, *what; int most; } UP[NUP] = { {"FAST BOLT", "NEXT SHOT SOONER", 3}, {"STEADY SCOPE", "STAY ZOOMED IN", 1}, {"BIG MAGAZINE", "3 MORE ROUNDS", 2}, {"QUIET SHOTS", "HARDER TO HEAR", 3}, {"HOT LOADS", "STRONGER PISTOL", 2}, {"BODY ARMOR", "MORE HEALTH", 3}, {"LIGHT FEET", "RUN FASTER", 2}, {"RESUPPLY", "AMMO AND GRENADES", 99} };
static int have[NUP], offer[2], wave, togo, climbs, heavies, marks, radios, total, score, combo, top, kills, covered, longest, picked, multi; static float t, rest, spawn_t, over_t, climb_t, lull, hint_t, gun_gap, noise_t, box_t[4], train_x, train_t, show_t, quietness; static bool over, best; static int train_dir, horned; static vec3 shot_at;
static struct { vec3 p; float t; } drum[7]; static const float DRUM[7][2] = { {15.6f, 12.6f}, {29.6f, 18.4f}, {38.2f, 11.5f}, {44, 20.9f}, {33.2f, 29.6f}, {19, 33.8f}, {49.6f, 31.5f} };
static float full, line_quit; static struct { float t, d; int kind; float ads, gap; } hl[8]; static int hn; static void hit_log(float d, int kind) { hl[hn++ & 7] = (typeof(hl[0])){ t, d, kind, wp.ads, pl.hp }; } int line_bot = -1, line_wave; static struct { float dmg, calm, sus, hot; int shots, hits, fired, hitby; float wt; } st; static float tuned = 1;
static float hard(void) { return fminf(1.6f, (wave-1)/8.f); }
static vec3 chest(void) { return vadd(pl.pos, V3(0, 1.25f, 0)); }
static int mult(void) { int m = 1+combo/4; return m > 6 ? 6 : m; }

// ------------------------------------------------------------------ the freight train: cars of its own, with gaps between them to shoot through
#define CARS 8
#define CARL 11.0f
#define TSPEED 13.0f
static float car_x(int i) { return train_x-train_dir*i*CARL; } static bool car_tall(int i) { return i % 3 == 0; }
static bool train_on(void) { return train_dir != 0; }
bool line_loud(void) { return train_on() && car_x(0)*train_dir > (train_dir > 0 ? 0 : -60)-14 && car_x(CARS-1)*train_dir < (train_dir > 0 ? 60 : 0)+10; }
float line_cast(vec3 o, vec3 d, float maxt, int *ax) {
    if (!train_on()) return maxt; for (int i = 0; i < CARS; i++) {
        float x = car_x(i), h = car_tall(i) ? 9 : 4.6f, lo[3] = { x-h, .5f, TRK-1.5f }, hi[3] = { x+h, car_tall(i) ? 4.0f : 1.65f, TRK+1.5f }, t0 = 0, t1 = maxt; int m = -1; if (car_tall(i)) { lo[0] = x-5; hi[0] = x+5; } bool ok = true;
        for (int k = 0; k < 3 && ok; k++) { if (fabsf(d.v[k]) < 1e-5f) { ok = o.v[k] > lo[k] && o.v[k] < hi[k]; continue; } float v = 1/d.v[k], a = (lo[k]-o.v[k])*v, b = (hi[k]-o.v[k])*v; if (a > b) { float q = a; a = b; b = q; } if (a > t0) { t0 = a; m = k; } if (b < t1) t1 = b; if (t0 > t1) ok = false; }
        if (ok && m >= 0 && t0 < maxt) { maxt = t0; *ax = m; }
    } return maxt;
}
static bool clear(vec3 a, vec3 b) { vec3 v = vsub(b, a); float l = vlen(v); return l < .2f || raycast(a, vmul(v, 1/l), l, NULL) > l-.25f; }

// ------------------------------------------------------------------ ways across the yard
static void wire(void) {
    if (wired) return; wired = true; const int n = NWP; for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { way[i][j] = i == j ? 0 : 1e6f; hop[i][j] = j; }
    for (int i = 0; i < n; i++) for (int j = i+1; j < n; j++) {
        vec3 a = wpos(i), v = vsub(wpos(j), a); float l = vlen(v); if (l > 17) continue; vec3 d = vmul(v, 1/l), s = V3(d.z*.42f, 0, -d.x*.42f); bool ok = true;
        for (int k = -1; k < 2 && ok; k++) { vec3 o = vadd(a, vmul(s, k)); o.y = .6f; ok = raycast(o, d, l, NULL) >= l; } if (ok) way[i][j] = way[j][i] = l;
    }
    for (int k = 0; k < n; k++) for (int i = 0; i < n; i++) if (way[i][k] < 1e5f) for (int j = 0; j < n; j++) if (way[i][k]+way[k][j] < way[i][j]) { way[i][j] = way[i][k]+way[k][j]; hop[i][j] = hop[i][k]; }
}
static void go(Raider *r, int goal) {       // may turn round between two points: the straight line between them is known to be free
    if (r->at != r->to && dist2d(r->pos, wpos(r->at))+way[r->at][goal] < dist2d(r->pos, wpos(r->to))+way[r->to][goal]) { int q = r->at; r->at = r->to; r->to = q; } r->goal = goal;
}
static bool rail_wait(const Raider *r, vec3 n) {       // nobody steps in front of a train
    if (!train_on() && train_t > 3.2f) return false; bool a = fabsf(r->pos.z-TRK) < 2, b = fabsf(n.z-TRK) < 2; if (!b || a) return false; if (!train_on()) return true; return car_x(CARS-1)*train_dir < n.x*train_dir+10;
}
static bool walk(Raider *r, float speed, float dt) {       // true: there
    vec3 w = wpos(r->to), v = vsub(w, r->pos); v.y = 0; float d = sqrtf(v.x*v.x+v.z*v.z); if (d < .25f) { r->at = r->to; if (r->at == r->goal) { r->v = 0; return true; } r->to = hop[r->at][r->goal]; return false; }
    vec3 n = vmad(r->pos, v, fminf(1, speed*dt/d)); if (rail_wait(r, n)) { r->v = 0; return false; } r->pos = n; r->v = speed; r->want = atan2f(v.x, v.z); return false;
}
// Along the catwalk: how far from the end of the left wing, round both corners.
static float cat_s(vec3 p) { if (p.z > 3.4f) return p.x < 30 ? 23-p.z : 78.05f+p.z-1.65f; float s = 21.35f+p.x-1.65f; return p.x < 3.3f ? s-p.z+1.65f : p.x > 56.7f ? s+p.z-1.65f : s; }
static vec3 cat_pos(float s) { if (s < 21.35f) return V3(1.65f, HY, 23-s); if (s < 78.05f) return V3(1.65f+s-21.35f, HY, 1.65f); return V3(58.35f, HY, 1.65f+s-78.05f); }

// ------------------------------------------------------------------ points
static void points(vec3 p, int v, color_t c) { v = v*mult(); score += v; vec3 d = vsub(p, cam.pos); float l = vlen(d); score_popup(vadd(l > 30 ? vmad(cam.pos, d, 30/l) : p, V3(0, .6f, 0)), v, c); }
static void noise(vec3 from, float loud);
static int alive(void) { int n = 0; for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st != R_DEAD) n++; return n; }
static bool spotted(void) { for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st != R_DEAD && rd[i].aware >= 1) return true; return false; }
static void drop_(Raider *r, int how, int zone, float dist, vec3 at) {
    bool air = r->st == R_CLIMB, calling = r->st == R_CALL, moving = r->v > .5f || air, unseen = !spotted(); int v = 100, was = r->st; r->st = R_DEAD; r->t = 0; r->v = 0; r->anim = rand() & 1; r->aware = 0; kills++; pl.kills++; lull = 0; multi++;
    snd_at(S_DIE0+(rand() & 1), vmad(cam.pos, vsub(r->pos, cam.pos), .35f), .8f); hud_marker(3); combo++; if (combo > top) top = combo;
    const char *s = NULL; color_t c = COL_YEL; if (zone == 2 && how == DM_BULLET) { v += 100; pl.heads++; s = "HEADSHOT"; } if (dist > 35 && how == DM_BULLET) { v += 50; s = zone == 2 ? "LONG HEADSHOT" : "LONG SHOT"; } v += how == DM_BULLET ? (int)dist : 0; if (moving && how == DM_BULLET) v += 50; if (unseen) v += 50;
    if (line_loud() && how == DM_BULLET) { covered++; v += 50; } if (dist > longest && how == DM_BULLET) longest = dist; if (calling) { s = "CALL CUT OFF"; v += 150; c = COL_CYAN; } if (r->kind == K_MARKSMAN) { s = "MARKSMAN DOWN"; v += 200; c = COL_CYAN; } if (r->kind == K_HEAVY) v += 150; if (air) { s = "KNOCKED OFF"; v += 100; }
    if (multi == 2) { s = "TWO FOR ONE"; v += 250; c = COL_GREEN; } else if (multi > 2) { s = "COLLATERAL"; v += 400; c = COL_GREEN; }
    if (r->flush) v = 50;       // sent because nobody was being shot: no living to be made from that
    points(vadd(at, V3(0, .4f, 0)), v, zone == 2 ? COL_CYAN : COL_WHITE); if (s && my.ban_t < 2.2f) { hud_banner(s, c); my.ban_t = 1.5f; }
    (void)was; for (int i = 0; i < MAXR; i++) { Raider *o = &rd[i]; if (o == r || !o->st || o->st == R_DEAD || o->aware >= 1) continue; float d = dist2d(o->pos, r->pos); if (d < 10) { o->aware = fmaxf(o->aware, .34f)+.10f; o->calm = 4; if (o->st == R_WALK || o->st == R_IDLE) { o->st = R_LOOK; o->t = 2+frand()*2; o->want = atan2f(r->pos.x-o->pos.x, r->pos.z-o->pos.z); } } }
}
static void hurt(Raider *r, float d, int how, int zone, float dist, vec3 at) { if (r->st == R_DEAD || !r->st) return; r->hurt = .15f; r->hp -= d; if (r->hp <= 0) drop_(r, how, zone, dist, at); else { hud_marker(zone == 2 ? 2 : 1); r->aware = fmaxf(r->aware, 1); r->lost = 0; r->lock = chest(); if (r->st == R_AIM) { r->st = R_HIDE; r->t = 0; r->wait = .6f; } } }

// ------------------------------------------------------------------ bodies
#define FR(T, a, f) ({ int n_ = T##ANIM[a].n, k_ = (int)(f); T##ANIM[a].first+(k_ < 0 ? 0 : k_ >= n_ ? n_-1 : k_); })
static Pose pose_of(const Raider *r) {
    Pose b = { r->pos, r->yaw, 0, 0, 0, false }; if (r->st == R_DEAD) { float q = r->t*15; b.up = r->anim ? FR(U, UA_DEATHB, q) : FR(U, UA_DEATHA, q); b.leg = r->anim ? FR(L, LA_DEATHB, q) : FR(L, LA_DEATHA, q); b.dead = true; if (r->t > 4) b.pos.y -= (r->t-4)*.5f; return b; }
    int la = r->st == R_HIDE ? LA_KNEEL : r->st == R_CLIMB ? LA_JOG : r->v < .3f ? LA_STAND : r->v > 3 ? LA_RUN : LA_JOG; b.leg = FR(L, la, r->lf); float p = r->pitch;
    b.up = r->st == R_CLIMB ? FR(U, UA_THROW, 3+2*fm_sinf(r->pos.y*5)) : r->st == R_STRIKE ? FR(U, UA_MELEE, r->t*12) : r->st == R_CALL ? FR(U, UA_RELOAD, 3+2*fm_sinf(r->t*2)) : r->flash > 0 ? FR(U, UA_KICK, (p+1)*2+.5f) : r->st == R_AIM || r->st == R_LOOK || r->st == R_STEP ? FR(U, UA_AIM, (p+1)*4+.5f) : r->st == R_HIDE ? FR(U, UA_AIM, 4) : FR(U, UA_CARRY, r->lf*12/14); return b;
}
static vec3 head(const Raider *r) { return vadd(r->pos, V3(0, r->st == R_HIDE ? 1.15f : 1.66f, 0)); }
static vec3 muzzle(const Raider *r) { float s = fm_sinf(r->yaw), c = fm_cosf(r->yaw); return V3(r->pos.x+s*.75f, r->pos.y+1.45f+.6f*r->pitch, r->pos.z+c*.75f); }

// ------------------------------------------------------------------ noticing the player
static void alert(Raider *r, vec3 where) {
    bool was = r->aware >= 1; r->aware = 1; r->lock = where; r->lost = 0; r->calm = 9; if (was) return; r->told = false; r->chase = 1.1f; if (my.ban_t <= 0 && show_t <= 0) { hud_banner("SPOTTED", COL_RED); my.ban_t = 1.2f; show_t = 9; snd_play(S_DENY, .7f); }
    if (r->kind == K_RAIDER && (r->st == R_WALK || r->st == R_IDLE || r->st == R_LOOK)) { r->st = R_LOOK; r->t = .5f+frand()*.4f; }
}
static void noise(vec3 from, float loud) {       // the first shot only makes them look up: it takes a second or a third from about the same place to give it away
    if (line_loud()) return; bool same = noise_t > 0 && dist2d(shot_at, from) < 8; float k = loud*(.30f+.10f*hard())*(same ? 1.35f : .8f); noise_t = 12; shot_at = from;
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD || r->st == R_CLIMB || r->st == R_BOARD || r->st == R_STRIKE) continue; float d = vlen(vsub(r->pos, from)); if (r->aware >= 1) { if (d < 34*loud && r->lost > 1.5f) { r->lock = vadd(from, V3(0, 1.25f, 0)); r->lost = 0; } continue; }
        r->aware = fminf(.98f, r->aware+k*(1.25f-d/90)*(r->kind == K_MARKSMAN ? 1.3f : 1)); r->calm = 3.5f; if (same && r->aware > .9f) alert(r, vadd(from, V3(0, 1.25f, 0))); else if (r->aware > .33f && (r->st == R_WALK || r->st == R_IDLE)) { r->st = R_LOOK; r->t = 1.8f+frand()*1.6f; r->want = atan2f(from.x-r->pos.x, from.z-r->pos.z)+srand1()*.5f; } }
}
static void sense(Raider *r, float dt) {
    vec3 e = head(r), c = chest(), v = vsub(c, e); float d = vlen(v), off = fabsf(wrapa(atan2f(v.x, v.z)-r->yaw)); r->los = d < 75 && (clear(e, c) || clear(e, vadd(c, V3(0, .38f, 0))));
    if (r->aware >= 1) { if (r->los) { r->lost = 0; if (r->st != R_AIM) r->lock = c; } else r->lost += dt; if (r->lost > (r->kind == K_MARKSMAN ? 7 : 4.5f) && r->st != R_AIM) { r->aware = .6f; r->calm = 1.5f; } return; }
    float mv = sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), gain = 0; if (r->los && off < 1.25f && r->st != R_CALL) gain = (.055f+.045f*hard())*(pl.sprint ? 2 : mv > 1 ? 1.1f : .5f)*(1.35f-d/60)*(r->aware > .33f ? 2 : 1)*(r->kind == K_MARKSMAN ? 1.8f : 1);
    if (gain > 0 && !gm.over) { r->aware += gain*dt; r->calm = fmaxf(r->calm, 1); if (r->aware >= 1) alert(r, c); } else { r->calm -= dt; if (r->calm < 0) r->aware = fmaxf(0, r->aware-.10f*dt); }
}
// ------------------------------------------------------------------ what each one does
static bool taken(const Raider *me_, int c) { for (int i = 0; i < MAXR; i++) if (&rd[i] != me_ && rd[i].st && rd[i].st != R_DEAD && rd[i].cover == c) return true; return false; }
static void take_cover(Raider *r) {       // the nearest place that hides from where the player is now and lets one shoot from beside it
    int b = -1; float bd = 1e9f; vec3 e = cam.pos; for (int i = COV; i < NWP; i++) {
        float d = fminf(dist2d(r->pos, wpos(r->at))+way[r->at][i], dist2d(r->pos, wpos(r->to))+way[r->to][i])+frand()*3; if (d >= bd || d > 45 || taken(r, i) || i == r->cover) continue; vec3 h = V3(WP[i].x, .85f, WP[i].z), p = V3(WP[i].px, 1.5f, WP[i].pz); if (clear(h, e)) d += 14; if (!clear(p, e)) d += 12; if (d < bd) { bd = d; b = i; }
    } if (b < 0) b = r->cover >= 0 ? r->cover : COV+rand() % (NWP-COV); r->cover = b; go(r, b); r->st = R_RUN; r->shots = 0;
}
static int tokens(void) { int n = 1+(wave >= 3)+(wave >= 8)+(wave >= 12); return n; }
static float windup(const Raider *r) { float k = r->kind == K_MARKSMAN ? 2.1f : r->kind == K_HEAVY ? 1.5f : 1.45f; return k*(1-.32f*fminf(1.2f, hard())); }
static bool may_aim(const Raider *r) { int n = 0; for (int i = 0; i < MAXR; i++) if (rd[i].st == R_AIM) n++; return n < tokens()+(r->kind == K_MARKSMAN) && gun_gap <= 0 && !gm.over; }
static void start_aim(Raider *r) { r->st = R_AIM; r->t = 0; r->burst = r->kind == K_HEAVY ? 5 : r->kind == K_MARKSMAN ? 1 : wave < 5 ? 1 : wave < 9 ? 2 : 3; r->warn = 0; gun_gap = .9f-.4f*fminf(1, hard()); }
static void shoot(Raider *r) {
    vec3 m = muzzle(r), c = chest(), d = vsub(r->lock, m); float l = vlen(d); d = vmul(d, 1/l); r->flash = .07f; snd_at(r->kind == K_MARKSMAN ? S_GUN0+G_LONGBOW : r->kind == K_HEAVY ? S_GUN0+G_HAMMER : S_GUN0+G_RANGER, vmad(cam.pos, vsub(m, cam.pos), .30f), .8f);
    float mv = sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), moved = vlen(vsub(c, r->lock)), p = (r->kind == K_HEAVY ? .5f : r->kind == K_MARKSMAN ? .95f : .72f+.1f*fminf(1, hard()))*(mv > 4.4f ? .15f : mv > 2 ? .4f : 1); if (moved > 1) p = 0; if (pl.hurt_t > 8) p *= .4f;       /* the first one after a quiet spell is mostly a warning */ if (pl.hurt_t < .8f) p *= .5f; st.shots++;
    bool open = clear(m, c) || clear(m, vadd(c, V3(0, .3f, 0))); if (open && frand() < p) { st.hits++; gun_gap = fmaxf(gun_gap, 2.2f-.9f*hard()); float dmg = (r->kind == K_MARKSMAN ? 40 : r->kind == K_HEAVY ? 8 : wave >= 5 ? (wave >= 9 ? 11 : 14) : 20)*(1+.2f*fminf(1.5f, hard()))*tuned; st.dmg += dmg; hit_log(dmg, r->kind); fx_tracer(m, vadd(c, V3(0, -.1f, 0)), RGBA32(255, 200, 130, 220), .03f); player_hurt(dmg, m); return; }
    vec3 n, q = vadd(r->lock, V3(srand1()*.7f, srand1()*.5f, srand1()*.5f)); d = vsub(q, m); l = vlen(d); d = vmul(d, 1/l); float h = raycast(m, d, l+6, &n); vec3 at = vmad(m, d, h); fx_tracer(m, at, RGBA32(255, 200, 130, 200), .03f); if (h < l+6) { fx_impact(at, n); snd_at(S_IMPACT, at, .7f); } else snd_play(S_SWING, .25f);
}
static int post(const Raider *r) {       // somewhere to wander to: not too far, and not where another one is already
    for (int k = 0; k < 30; k++) { int i = togo <= 0 && lull > 10 && alive() < 4 ? (k & 1 ? 38+rand() % 5 : 27+rand() % 6) : 6+rand() % (LAD-6); if ( (WP[i].z > 47)) continue; float d = way[r->at][i]; if (d > (k < 15 ? 16 : 40) || d < 3 || (k < 15 && fabsf(WP[i].x-r->home.x)+fabsf(WP[i].z-r->home.z) > 20)) continue; bool ok = true; for (int j = 0; j < MAXR; j++) if (&rd[j] != r && rd[j].st && rd[j].goal == i) ok = false; if (ok) return i; } return r->at;
}
static void think(Raider *r, float dt) {
    vec3 v = vsub(r->lock, r->pos); float aimed = atan2f(v.x, v.z); r->v = 0; r->flash -= dt; r->hurt -= dt; r->t += r->st == R_LOOK ? -dt : dt; r->think -= dt;
    if (r->think <= 0) { r->think = .22f; if (r->st < R_CLIMB) sense(r, .22f); } if (r->aware >= 1 && !r->told && (r->chase -= dt) <= 0) { r->told = true; for (int i = 0; i < MAXR; i++) { Raider *o = &rd[i]; if (o->st && o->st < R_CLIMB && o->aware < 1 && dist2d(o->pos, r->pos) < 13+4*fminf(1, hard())) { o->aware = fminf(.95f, o->aware+.35f); o->calm = 4; } } }
    switch (r->st) {
    case R_WALK: if (r->kind == K_RADIO || r->kind == K_CLIMBER) { bool arr = walk(r, r->kind == K_RADIO ? 2.6f : 4.4f, dt); if (arr) { r->t = 0; if (r->kind == K_RADIO) { r->st = R_CALL; hud_banner("RADIO CALL", COL_CYAN); snd_play(S_SIREN, .25f); } else { r->st = R_CLIMB; r->pos = V3(LADX[r->ladder], 0, LADZ[r->ladder]+.28f); hud_banner("CLIMBER ON THE LADDER", COL_YEL); snd_play(S_BOARD, .8f); } } break; }
        if (r->aware >= 1) { r->st = R_LOOK; r->t = .4f; break; } if (walk(r, r->wait, dt)) { r->st = R_IDLE; r->t = 0; r->wait = 1.6f+frand()*3; r->want = r->yaw+srand1()*1.5f; } break;
    case R_IDLE: if (r->aware >= 1) { r->st = R_LOOK; r->t = .4f; break; } if (r->kind == K_MARKSMAN) { r->want = atan2f(30-r->pos.x+fm_sinf(r->t*.35f)*30, -46); break; } if (r->t > r->wait) { if (rand() % 3 == 0) { r->t = 0; r->want = r->yaw+srand1()*2; } else { go(r, post(r)); r->st = R_WALK; r->wait = 1.25f+.5f*fminf(1, hard())+frand()*.3f; } } break;
    case R_LOOK: if (r->aware >= 1) r->want = aimed; if (r->t > 0) break; if (r->aware >= 1) { if (r->kind == K_MARKSMAN) { r->st = R_HIDE; r->t = 0; r->wait = .3f; } else if (r->kind == K_HEAVY) { r->st = R_STEP; r->t = 0; r->wait = .5f; } else take_cover(r); } else { r->st = R_IDLE; r->t = 0; r->wait = 1; } break;
    case R_RUN: if (walk(r, 4.3f+.7f*fminf(1, hard()), dt)) { r->st = R_HIDE; r->t = 0; r->wait = .5f+frand()*.8f; } break;
    case R_HIDE:
        r->want = aimed; if (r->aware < 1) { if (r->aware < .5f || r->kind == K_MARKSMAN) { r->cover = -1; r->st = R_IDLE; r->t = 0; r->wait = .5f; } break; } if (r->t < r->wait) break;
        if (r->kind != K_MARKSMAN && (r->shots > 2+(rand() & 1) || (r->los && r->t > r->wait+1.2f && r->st == R_HIDE && WP[r->cover].px != WP[r->cover].x))) { take_cover(r); break; } if (may_aim(r)) { if (r->kind == K_MARKSMAN) { if (r->los || r->lost < 3) start_aim(r); } else { r->st = R_STEP; r->t = 0; r->wait = 0; } } break;
    case R_STEP:
        if (r->kind == K_HEAVY) { r->want = aimed; if (r->aware < 1) { r->st = R_IDLE; r->t = 0; r->wait = 1; break; } if (r->t > r->wait && r->los && may_aim(r)) { start_aim(r); break; } if (r->t > 3.5f && !r->los) { go(r, post(r)); r->st = R_WALK; r->wait = 1.5f; } break; }
        { vec3 w = V3(WP[r->cover].px, 0, WP[r->cover].pz), q = vsub(w, r->pos); float d = vlen(q); if (d > .12f) { r->pos = vmad(r->pos, q, fminf(1, 3.4f*dt/d)); r->v = 3; r->want = aimed; break; } r->want = aimed; if (r->lost < 2.5f) start_aim(r); else if (r->t > 2.4f) { r->shots++; r->st = R_BACK; } } break;
    case R_AIM: {
        float W = windup(r); if (r->t < W-.24f) { if (r->los || clear(head(r), chest())) { vec3 c = chest(); r->lock = vmad(r->lock, vsub(c, r->lock), fminf(1, dt*9)); r->lost = 0; } else r->lost += dt; } r->want = aimed; if (r->lost > 1.1f) { r->st = R_BACK; r->shots++; break; }
        int k0 = (int)((r->t-dt)/W*4), k1 = (int)(r->t/W*4); if (k1 > k0 && k1 < 4) snd_play(S_UI, .22f+.16f*k1); if (r->t >= W) { shoot(r); if (--r->burst > 0) { r->t = W-(r->kind == K_HEAVY ? .16f : .26f); r->lock = vmad(r->lock, vsub(chest(), r->lock), .5f); } else { r->shots++; r->st = R_BACK; r->t = 0; } } } break;
    case R_BACK: if (r->kind == K_HEAVY) { r->st = R_STEP; r->t = 0; r->wait = 1.8f; break; } if (r->kind == K_MARKSMAN) { r->st = R_HIDE; r->t = 0; r->wait = 3.2f; break; } { vec3 q = vsub(wpos(r->cover), r->pos); q.y = 0; float d = vlen(q); if (d > .12f) { r->pos = vmad(r->pos, q, fminf(1, 3.4f*dt/d)); r->v = 3; r->want = atan2f(q.x, q.z); break; } r->at = r->to = r->cover; r->st = R_HIDE; r->t = 0; r->wait = (1.9f-.7f*fminf(1, hard()))*(.7f+.6f*frand()); } break;
    case R_CALL: { float w = 13-3*fminf(1, hard()); r->want = r->yaw; if ((int)(r->t*1.5f) != (int)((r->t-dt)*1.5f)) snd_at(S_UI, vmad(cam.pos, vsub(r->pos, cam.pos), .2f), .6f); if (r->t > w) { togo += 3; total += 3; spawn_t = 0; hud_banner("MORE ARE COMING", COL_RED); snd_say(S_SIREN, .5f); r->kind = K_RAIDER; r->st = R_IDLE; r->t = 0; r->wait = 1; r->home = r->pos; for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st < R_CLIMB) { rd[i].aware = fmaxf(rd[i].aware, .6f); rd[i].calm = 6; } } } break;
    case R_CLIMB: r->want = r->ladder < 2 ? PI : PI; r->pos.y += (1.15f+.25f*fminf(1, hard()))*dt; r->v = 2; if (r->pos.y > HY+.1f) { r->pos = V3(LADX[r->ladder], HY, r->ladder < 2 ? 2.6f : 22.2f); r->st = R_BOARD; r->t = 0; hud_banner("ON THE CATWALK", COL_RED); snd_play(S_DENY, .8f); } break;
    case R_BOARD: {
        vec3 q = vsub(pl.pos, r->pos); float d = sqrtf(q.x*q.x+q.z*q.z); r->pitch = 0; if (d < 1.25f) { r->st = R_STRIKE; r->t = 0; r->want = atan2f(q.x, q.z); break; }
        float a = cat_s(r->pos), b = cat_s(pl.pos); vec3 w = d < 3 ? pl.pos : cat_pos(a+CLAMPF(b-a, -2, 2)); q = vsub(w, r->pos); q.y = 0; d = fmaxf(vlen(q), .05f); if (r->t < .5f) break; float sp = 3.0f+.5f*fminf(1, hard()); r->pos = vmad(r->pos, q, sp*dt/d); move_circle(&r->pos, .3f, 1.7f, .3f, false); r->v = sp; r->want = atan2f(q.x, q.z); } break;
    case R_STRIKE: { vec3 q = vsub(pl.pos, r->pos); if (r->t < .4f) r->want = atan2f(q.x, q.z); if (r->t >= .55f && r->t-dt < .55f) { snd_play(S_SWING, .7f); if (dist2d(pl.pos, r->pos) < 1.7f) { st.dmg += 30; hit_log(30, 9); player_hurt(30*tuned, r->pos); } } if (r->t > 1.1f) { r->st = R_BOARD; r->t = .5f; } } break;
    case R_DEAD: if (r->pos.y > 0 && r->pos.y < HY-.1f && r->kind != K_MARKSMAN) { r->calm += 12*dt; r->pos.y = fmaxf(0, r->pos.y-r->calm*dt); r->pos.z += dt*.8f; } if (r->t > 6) r->st = R_OFF; return;
    }
    if (train_on() && fabsf(r->pos.z-TRK) < 1.7f && r->pos.y < .5f) for (int i = 0; i < CARS; i++) if (fabsf(car_x(i)-r->pos.x) < 5) { multi = 0; points(vadd(r->pos, V3(0, 1.5f, 0)), 100, COL_YEL); hud_banner("HIT BY THE TRAIN", COL_YEL); drop_(r, DM_BLAST, 1, 0, r->pos); return; }
    float y = wrapa(r->want-r->yaw); r->yaw = wrapa(r->yaw+CLAMPF(y, -7*dt, 7*dt)); if (r->st == R_AIM || r->st == R_STEP) { vec3 q = vsub(r->lock, vadd(r->pos, V3(0, 1.4f, 0))); r->pitch = approach(r->pitch, atan2f(q.y, sqrtf(q.x*q.x+q.z*q.z)), dt*10); } else r->pitch = approach(r->pitch, r->st == R_LOOK && r->aware > .33f ? .25f : 0, dt*6);
    int n = r->v > 3 ? LANIM[LA_RUN].n : LANIM[LA_JOG].n; r->lf += dt*24*CLAMPF(r->v/(r->v > 3 ? 5.2f : 3.6f), .45f, 1.4f); while (r->lf >= n) r->lf -= n;
}

// ------------------------------------------------------------------ waves
static Raider *fresh(int kind) {
    Raider *r = NULL; for (int i = 0; i < MAXR && !r; i++) if (!rd[i].st) r = &rd[i]; for (int i = 0; i < MAXR && !r; i++) if (rd[i].st == R_DEAD && rd[i].t > 2) r = &rd[i]; if (!r) return NULL;
    memset(r, 0, sizeof *r); r->kind = kind; r->cover = -1; r->think = frand()*.2f; r->hp = kind == K_HEAVY ? 190 : 100; r->yaw = r->want = PI; r->scale = 1; r->lock = chest();
    if (kind == K_MARKSMAN) { int k = rand() % 3; for (int q = 0; q < 3; q++, k = (k+1) % 3) { bool used = false; for (int i = 0; i < MAXR; i++) if (&rd[i] != r && rd[i].st && rd[i].kind == K_MARKSMAN && rd[i].st != R_DEAD && dist2d(rd[i].pos, ROOF[k]) < 2) used = true; if (!used) break; } r->pos = ROOF[k]; r->st = R_IDLE; r->t = frand()*9; return r; }
    int d = DOOR_[rand() % 3]; r->at = r->to = d; r->pos = vadd(wpos(d), V3((rand() & 1 ? 1 : -1)*(2.4f+frand()), 0, frand()*.8f)); r->st = R_WALK; r->wait = 2.9f+frand()*.6f; return r;
}
static void home(Raider *r, bool near_) {       // a part of the yard to look after
    for (int k = 0; k < 40; k++) { int i = 10+rand() % (LAD-10); float z = WP[i].z; if (near_ ? z > 30 || z < 7 : z < 14) continue; bool ok = true; for (int j = 0; j < MAXR; j++) if (&rd[j] != r && rd[j].st && rd[j].st != R_DEAD && rd[j].goal == i) ok = false; if (!ok && k < 25) continue; r->home = wpos(i); go(r, i); return; } r->home = wpos(40); go(r, 40);
}
static bool send(void) {
    int kind = K_RAIDER; if (marks > 0) { marks--; kind = K_MARKSMAN; } else if (radios > 0 && togo < total-2) { radios--; kind = K_RADIO; } else if (heavies > 0 && frand() < .3f) { heavies--; kind = K_HEAVY; } else if (heavies >= togo) { heavies--; kind = K_HEAVY; }
    Raider *r = fresh(kind); if (!r) return false; if (kind == K_RADIO) { static const int SPOT[] = { 11, 14, 23, 28, 21, 24 }; go(r, SPOT[rand() % 6]); } else if (kind != K_MARKSMAN) home(r, kind == K_HEAVY || frand() < .55f); if (kind == K_MARKSMAN) hud_banner("MARKSMAN ON THE ROOF", COL_RED); return true;
}
static int climbers_seen; static void climber(bool flush) {       // comes for the player by the ladder that is nearest to them
    Raider *r = fresh(K_CLIMBER); if (!r) return; climbers_seen++; int b = 0; float bd = 1e9f; for (int i = 0; i < 4; i++) { float d = fabsf(cat_s(pl.pos)-cat_s(V3(LADX[i], HY, LADZ[i] < 4 ? 1.65f : 22)))+frand()*14; bool used = false; for (int j = 0; j < MAXR; j++) if (&rd[j] != r && rd[j].st && rd[j].kind == K_CLIMBER && rd[j].st != R_DEAD && rd[j].ladder == i) used = true; if (used) d += 99; if (d < bd) { bd = d; b = i; } } r->flush = flush; r->ladder = b; go(r, LAD+b); r->home = wpos(LAD+b);
}
static int climbers_out(void) { int n = 0; for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st != R_DEAD && rd[i].kind == K_CLIMBER) n++; return n; }
static void next_wave(void) {
    wave++; gm.round = wave; int w = wave; climbs = w < 2 ? 0 : 1+(w-2)/2 > 5 ? 5 : 1+(w-2)/2; heavies = w < 6 ? 0 : 1+(w-6)/2 > 4 ? 4 : 1+(w-6)/2; marks = w < 5 ? 0 : 1+(w-5)/3 > 3 ? 3 : 1+(w-5)/3; radios = w >= 3 && w % 2 ? 1 : 0; total = togo = 4+w*5/4 > 22 ? 22 : 4+w*5/4; spawn_t = 0; climb_t = 12; lull = 0; memset(&st, 0, sizeof st); climbers_seen = 0; st.wt = t;
    for (int i = 0; i < 7; i++) if (drum[i].t > 0) drum[i].t = 0; char b[24]; sprintf(b, "WAVE %d", w); hud_banner(b, COL_RED); snd_say(S_START, .9f); if (w > 1) { pl.nades = pl.nades < 4 ? pl.nades+1 : 4; }
}
static void offers(void) { picked = -1; for (int k = 0; k < 2; k++) { int q, n = 0; do q = rand() % NUP; while ((have[q] >= UP[q].most || (k && q == offer[0]) || (q == U_SUPPLY && rand() % 2)) && ++n < 200); offer[k] = q; } show_t = 0; }
static void pick(int k) {
    int q = offer[k]; picked = k; have[q]++; snd_play(S_PERK, .6f); hud_banner(UP[q].name, COL_CYAN); gm.bolt = .28f*have[U_BOLT]; gm.steady = have[U_STEADY]; gm.extra = 3*have[U_MAG]; gm.armor = 30*have[U_ARMOR]; gm.feet = .13f*have[U_FEET]; quietness = .26f*have[U_QUIET]; if (q == U_ARMOR) pl.hp = player_maxhp(); if (q == U_SUPPLY) { weapon_refill(); wp.slot[0].mag = weapon_mag(&wp.slot[0]); }
}
static int cap(void) { int c = 3+wave; return c > 10 ? 10 : c; }
static void waves(float dt) {
    if (rest > 0) { rest -= dt; if (picked < 0 && wave) { if (in.use_p) { pick(0); in.use_p = in.reload_p = false; } else if (in.swap_p) { pick(1); in.swap_p = false; } } if (rest <= 0) { if (wave && picked < 0) pick(0); next_wave(); } return; }
    int n = alive(), c = climbers_out(); lull += dt; spawn_t -= dt; if (togo > 0 && n-c < cap() && spawn_t <= 0) { if (send()) togo--; spawn_t = togo > total-3 ? .7f : fmaxf(1.1f, 3.2f-.2f*wave); }
    climb_t -= dt; if (climb_t <= 0 && c < 1+(wave >= 7)) { if (climbs > 0) { climbs--; total++; climber(false); climb_t = fmaxf(9, 20-wave); } else if (lull > 28 && n > 0) { climber(true); total++; climb_t = 16; lull = 10; } }        // hiding does not stop the clock
    if (togo <= 0 && climbs <= 0 && n == 0) { rest = 9; points(vmad(cam.pos, cam.f, 6), 250*wave, COL_GREEN); hud_banner("YARD CLEAR", COL_GREEN); snd_say(S_CLEAR, .9f); wp.slot[0].reserve = wp.slot[0].reserve+10 > 40 ? 40 : wp.slot[0].reserve+10; offers();
#ifdef TEST_SCENE
        debugf("LINE wave %d took %.0fs score=%d kills=%d heads=%d x%d damage=%.0f they shot %d hit %d, player shot %d hit %d, hidden/suspicious/spotted %.0f/%.0f/%.0f%% climbers=%d t=%.0f\n", wave, t-st.wt, score, kills, pl.heads, mult(), st.dmg, st.shots, st.hits, st.fired, st.hitby, st.calm*100/(t-st.wt), st.sus*100/(t-st.wt), st.hot*100/(t-st.wt), climbers_seen, t);
#endif
    }
}
static void train(float dt) {
    if (!train_on()) { train_t -= dt; if (train_t < 3 && !horned) { horned = 1; snd_say(S_HORN, .9f); if (my.ban_t <= 0) hud_banner("TRAIN COMING", COL_YEL); } if (train_t <= 0) { train_dir = rand() & 1 ? 1 : -1; train_x = train_dir > 0 ? -6 : 66; horned = 0; } return; }
    train_x += train_dir*TSPEED*dt; static float clack; clack -= dt; if (clack <= 0) { clack = .42f; if (line_loud()) { snd_at(S_CLACK, V3(CLAMPF(pl.pos.x, 4, 56), 6, 12), 1); } } if (car_x(CARS-1)*train_dir > (train_dir > 0 ? 68 : 8)) { train_dir = 0; train_t = 30+frand()*12; }
}

// ------------------------------------------------------------------ called by the guns
static void drum_hit(int i) { if (drum[i].t > 0) return; drum[i].t = 1; vec3 p = vadd(drum[i].p, V3(0, .5f, 0)); explode(p, 5.2f, 400); }
// One bullet: through one body after another. Returns what to show on the sights.
int line_shot(int gun, vec3 o, vec3 d, float wall, int left, float *end) {
    bool big = gun == G_LONGBOW; int best_ = 0; uint32_t done = 0; multi = 0; *end = wall; for (; left > 0; left--) {
        float bt = wall; int b = -1, zn = 0, q; float u; for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD || done >> i & 1) continue; Pose p = pose_of(r); float fat = CLAMPF((vlen(vsub(r->pos, o))-12)*.0035f, 0, .13f)*(big ? 1 : 1.3f); if (pose_ray(&p, fat, o, d, bt, &u, &q)) { bt = u; b = i; zn = q; } }
        int k = -1; for (int i = 0; i < 7; i++) if (drum[i].t <= 0 && capsule(o, d, vadd(drum[i].p, V3(0, .3f, 0)), vadd(drum[i].p, V3(0, .65f, 0)), .42f, &u) && u < bt) { bt = u; k = i; } if (k >= 0) { *end = bt; drum_hit(k); return best_ ? best_ : 1; }
        if (b < 0) break; done |= 1u << b; vec3 at = vmad(o, d, bt); fx_blood(at, d, 1.3f); best_ = zn == 2 ? 2 : best_ ? best_ : 1; float g = big ? 130 : 42*(1+.6f*have[U_PISTOL]); hurt(&rd[b], g*(zn == 2 ? 3 : zn ? 1 : .8f), DM_BULLET, zn, vlen(vsub(at, o)), at); if (rd[b].st == R_DEAD) best_ = 3; if (left == 1) *end = bt;
    }
    if (!best_ && wall < 90) { vec3 at = vmad(o, d, wall); for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (r->st && r->st < R_CLIMB && r->aware < 1 && vlen(vsub(vadd(r->pos, V3(0, 1, 0)), at)) < 3.5f) { r->aware = fminf(.97f, r->aware+.30f); r->calm = 5; if (r->st == R_WALK || r->st == R_IDLE) { r->st = R_LOOK; r->t = 2; } } } }
    if (big) { st.fired++; st.hitby += best_ > 0; if (!best_ && combo > 0) combo = combo > 4 ? combo-4 : 0; } noise(pl.pos, (big ? 1 : .45f)*(1-quietness)); return best_;
}
void line_blast(vec3 p, float r, float dmg) { multi = 0; for (int i = 0; i < MAXR; i++) { Raider *q = &rd[i]; if (!q->st || q->st == R_DEAD) continue; vec3 c = vadd(q->pos, V3(0, .9f, 0)); float d = vlen(vsub(c, p)); if (d < r && clear(vadd(p, V3(0, .4f, 0)), c)) hurt(q, dmg*(1-.6f*d/r), DM_BLAST, 1, 0, c); } for (int i = 0; i < 7; i++) if (drum[i].t <= 0 && vlen(vsub(drum[i].p, p)) < r) drum_hit(i); noise(p, .3f); }
bool line_melee(void) {
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) continue; vec3 v = vsub(r->pos, pl.pos); float d = sqrtf(v.x*v.x+v.z*v.z); if (d > 2.2f || fabsf(v.y) > 1.9f || (v.x*fm_sinf(pl.yaw)+v.z*fm_cosf(pl.yaw))/fmaxf(d, .1f) < .5f) continue; multi = 0; vec3 at = vadd(r->pos, V3(0, 1.3f, 0)); fx_blood(at, cam.f, 1.6f); snd_play(S_STAB, .9f); input_rumble(.8f, .1f); hurt(r, 110, DM_MELEE, 1, 0, at); return true; } return false;
}
bool line_aim(int i, vec3 *p) { if (i >= MAXR) return false; const Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) { p->y = -99; return true; } *p = vadd(r->pos, V3(0, r->st == R_HIDE ? .95f : 1.38f, 0)); return true; }

// ------------------------------------------------------------------ the player's side
static void use(void) {
    my.prompt[0] = 0; if (pl.down || gm.over || (rest > 0 && picked < 0 && wave)) return;
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (r->st != R_CLIMB || r->pos.y < 2.5f) continue; vec3 top_ = V3(LADX[r->ladder], HY, r->ladder < 2 ? 2.8f : 22.5f); if (dist2d(top_, pl.pos) > 1.7f) continue; snprintf(my.prompt, sizeof my.prompt, "A  KICK THEM OFF"); if (in.use_p) { in.reload_p = false; multi = 0; snd_play(S_STAB, .9f); drop_(r, DM_MELEE, 1, 0, r->pos); r->calm = 2; } return; }
    for (int i = 0; i < 4; i++) { if (dist2d(BOX[i], pl.pos) > 1.9f) continue; Slot *s = &wp.slot[0]; if (s->reserve >= 40 && pl.nades >= 2) return; if (box_t[i] > 0) { snprintf(my.prompt, sizeof my.prompt, "EMPTY  %d", (int)box_t[i]+1); return; } snprintf(my.prompt, sizeof my.prompt, "A  TAKE AMMO"); if (in.use_p) { in.reload_p = false; s->reserve = 40; if (pl.nades < 2) pl.nades = 2; box_t[i] = 25; snd_play(S_GRAB, .8f); } return; }
}
#ifdef TEST_SCENE
// Somebody to tune the waves with: finds a target, takes a while to bring the sights onto it, shakes, and may or may not mind being aimed at. 0 new to it, 1 average, 2 good.
static void bot(float dt) {
    static const float FIND[] = { 1.5f, .9f, .55f }, SHAKE[] = { .0135f, .0078f, .0045f }, MIND[] = { .35f, .65f, .9f }; static const int STAY[] = { 6, 4, 2 }; static int mark = -1, shots, mag; static float see, ex, ey, hide, spot = 50, goal = 50, mind; static bool ducking; int k = line_bot; memset(&in, 0, sizeof in);
    if (gm.over) return; if (rest > 0 && wave && picked < 0 && rest < 6) { if (frand() < .5f) in.use_p = true; else in.swap_p = true; return; }
    float s = cat_s(pl.pos); int on = 0; float near_ = 1e9f; for (int i = 0; i < MAXR; i++) { if (rd[i].st == R_AIM) on++; if (rd[i].st == R_BOARD || rd[i].st == R_STRIKE) near_ = fminf(near_, dist2d(rd[i].pos, pl.pos)); }
    // move on after a few shots, when hurt, or when warned
    static int was; if (on > was) { mind = frand(); if (mind < MIND[k]) { ducking = true; hide = .3f+frand()*.4f; } } was = on; if (pl.hp < 45) { ducking = true; } if (ducking && !on && pl.hp > 60 && (hide -= dt) < 0) ducking = false;
    if (mag != wp.slot[0].mag) { if (wp.slot[0].mag < mag) shots++; mag = wp.slot[0].mag; } static float idle; idle = mark < 0 ? idle+dt : 0; if (s < goal-1 || s > goal+1) idle = 0; if (shots > STAY[k]+(rand() & 1) || idle > 2.5f) { idle = 0; shots = 0; spot = CLAMPF(s+(frand() < .5f ? -1 : 1)*(10+frand()*16), 4, 95); if (spot < 5 || spot > 94) spot = 50+srand1()*25; }
    static const float COVERS[] = { 16.5f, 10.7f, 4.8f, 28, 35.2f, 42, 49.7f, 57.4f, 64.2f, 71.4f, 82.9f, 88.7f, 94.6f }; if (ducking) { float b = 1e9f; for (int i = 0; i < 13; i++) if (fabsf(COVERS[i]-s) < b) { b = fabsf(COVERS[i]-s); goal = COVERS[i]; } } else { goal = spot; for (int i = 0; i < 13; i++) if (fabsf(goal-COVERS[i]) < 1.9f) goal = COVERS[i]+2.3f; }
    if (wp.slot[0].reserve < 6 && !ducking) { float b = 1e9f; for (int i = 0; i < 4; i++) { float q = i == 0 ? 20 : i == 1 ? 79 : i == 2 ? 2.5f : 97; if (box_t[i] <= 0 && fabsf(q-s) < b) { b = fabsf(q-s); goal = q; } } if (my.prompt[0] == 'A' && frand() < .2f) in.use_p = true; }
    vec3 w = cat_pos(goal), go_ = V3(0, 0, 0); if (fabsf(goal-s) > .5f) { w = cat_pos(s+CLAMPF(goal-s, -1.5f, 1.5f)); go_ = vsub(w, pl.pos); go_.y = 0; go_ = vmul(go_, 1/fmaxf(vlen(go_), .1f)); }
    if (my.prompt[0] == 'A' && my.prompt[3] == 'K' && frand() < .1f) in.use_p = true;
    bool pist = near_ < 9; if (pist != (wp.cur == 1) && wp.state == WS_READY && frand() < .15f) in.swap_p = true; if (mark < 0 || !rd[mark].st || rd[mark].st == R_DEAD || see > 7 || (pist && rd[mark].st < R_BOARD)) { float b = 1e9f; mark = -1; see = 0; for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD || !clear(cam.pos, vadd(r->pos, V3(0, 1.3f, 0)))) continue; vec3 v = vsub(r->pos, cam.pos); float q = fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw))*14+vlen(v)*.3f-(r->st == R_AIM ? 9 : 0)-(r->st == R_CALL ? 12 : 0)-(r->st >= R_CLIMB ? 30 : 0)+frand()*5; if (q < b) { b = q; mark = i; } } }
    float want = pl.yaw, wp_ = pl.pitch; if (mark >= 0 && (!ducking || pist)) { Raider *r = &rd[mark]; vec3 v = vsub(vadd(r->pos, V3(0, r->st == R_HIDE ? .9f : 1.25f, 0)), cam.pos); float d = vlen(v); see += dt; static float et; et -= dt; if (et <= 0) { et = .35f; ex = srand1()*SHAKE[k]*(pist ? 3 : 1); ey = srand1()*SHAKE[k]*(pist ? 3 : 1); } want = atan2f(v.x, v.z)+ex; wp_ = asinf(v.y/d)+ey; in.aim = !pist && fabsf(goal-s) < 1 && see > .25f; bool vis = clear(cam.pos, vmad(cam.pos, v, .97f)); float off = fabsf(wrapa(want-pl.yaw))+fabsf(wp_-pl.pitch); if (see > FIND[k]*(pist ? .5f : 1+d/80) && vis && off < .01f && wp.cool <= 0 && (pist || wp.ads > .95f)) { in.fire_p = frand() < .25f; in.fire = in.fire_p; } if (d < 1.9f) in.melee_p = frand() < .08f; if (!vis && see > 2) mark = -1; }
    static float dbg, lk; static int lastk; if (kills != lastk) { lastk = kills; lk = t; } if (t < lk) lk = t; if (t < dbg-7) dbg = 0; if (t > dbg && t > lk+25) { dbg = t+6; debugf("BOT t=%.0f s=%.1f goal=%.1f spot=%.1f duck=%d mark=%d st=%d see=%.1f off=%.3f ads=%.2f pump=%.2f cur=%d mag=%d/%d ws=%d cool=%.2f sprint=%d\n", t, s, goal, spot, ducking, mark, mark < 0 ? 0 : rd[mark].st, see, fabsf(wrapa(want-pl.yaw))+fabsf(wp_-pl.pitch), wp.ads, wp.pump, wp.cur, wp.slot[wp.cur].mag, wp.slot[wp.cur].reserve, wp.state, wp.cool, pl.sprint); }
    if (wp.slot[wp.cur].mag == 0) in.reload_p = true; float m = (k+2)*1.1f*dt*(wp.ads > .5f ? .6f : 1.6f); pl.yaw = wrapa(pl.yaw+CLAMPF(wrapa(want-pl.yaw), -m, m)); pl.pitch += CLAMPF(wp_-pl.pitch, -m, m); float sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); in.my = CLAMPF(go_.x*sy+go_.z*cy, -1, 1); in.mx = CLAMPF(-go_.x*cy+go_.z*sy, -1, 1); gfx_look();
}
#endif
void line_input(float dt) {
#ifdef TEST_SCENE
    if (line_bot >= 0) bot(dt);
#endif
    (void)dt; if (gm.over) in.fire = in.fire_p = false; if (!gm.over) waves(dt); bool rl = in.reload_p; use(); if (two_pads) in.reload_p = rl;
}
void line_update(float dt) {
    if (rest <= 0) { float w = 0; for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st < R_CLIMB) w = fmaxf(w, rd[i].aware); *(w >= 1 ? &st.hot : w > .33f ? &st.sus : &st.calm) += dt; }
    if (pl.hp > player_maxhp()*.95f) full = t;
    t += dt; hint_t -= dt; noise_t -= dt; gun_gap -= dt; show_t -= dt; wp.slot[1].reserve = 80; for (int i = 0; i < 4; i++) { bool e = box_t[i] > 0; box_t[i] -= dt; if (e && box_t[i] <= 0) snd_at(S_DROP, BOX[i], .6f); } train(dt); for (int i = 0; i < MAXR; i++) if (rd[i].st) think(&rd[i], dt);
    if (gm.over) { over_t += dt; if (!over) { over = true; snd_say(S_VOVER, 1); int q = score/10 > 65535 ? 65535 : score/10; best = q > sv.best_line; if (best) sv.best_line = q; if (wave > sv.best_wave) sv.best_wave = wave > 255 ? 255 : wave; sv.kills += pl.kills; sv.heads += pl.heads; save_write();
#ifdef TEST_SCENE
        debugf("LINE over wave=%d t=%.0f score=%d kills=%d heads=%d damage=%.0f they shot %d hit %d, left=%d, last whole %.0fs before\n", wave, t, score, kills, pl.heads, st.dmg, st.shots, st.hits, togo+climbs+alive(), t-full); debugf("DEATH"); for (int i = 0; i < 8; i++) { int j = (hn+i) & 7; if (t-hl[j].t < 20) debugf("  %s -%.1fs %.0f ads%.0f hp%.0f", hl[j].kind == 9 ? "MELEE" : hl[j].kind == K_MARKSMAN ? "marksman" : hl[j].kind == K_HEAVY ? "heavy" : "rifle", t-hl[j].t, hl[j].d, hl[j].ads, hl[j].gap); } debugf(" pistol=%d\n", wp.cur);
#endif
    } }
}

// ------------------------------------------------------------------ drawing
static vec3 light_of(const Raider *r) { vec3 q = vadd(vmul(node_light(r->pos), .9f), V3(.34f, .36f, .42f)); if (r->kind == K_HEAVY) q = vmul(q, .62f); if (r->kind == K_CLIMBER) q = vadd(q, V3(.25f, .1f, 0)); if (r->flash > 0) q = vadd(q, V3(.4f, .3f, .1f)); if (r->hurt > 0) q = vadd(q, V3(.6f, .1f, .1f)); return q; }
static bool in_sight(const Raider *r) { vec3 c = vadd(r->pos, V3(0, .9f, 0)), lo = vsub(r->pos, V3(.7f, 0, .7f)), hi = vadd(r->pos, V3(.7f, 1.9f, .7f)); return r->st && world_visible(c, 1.3f) && !world_hidden(lo, hi); }
static Pose ps[MAXR]; static int pi_[MAXR], np;
void line_bodies(void) {
    np = 0; uint8_t sk[MAXR]; vec3 l[MAXR]; for (int i = 0; i < MAXR; i++) if (in_sight(&rd[i])) { const Raider *r = &rd[i]; ps[np] = pose_of(r); sk[np] = r->kind != K_CLIMBER && r->kind != K_HEAVY; l[np] = light_of(r); pi_[np++] = i; } poses_draw(ps, sk, l, np);
    for (int j = 0; j < np; j++) { const Raider *r = &rd[pi_[j]]; if (r->st == R_DEAD || r->st == R_CLIMB || vlen(vsub(r->pos, cam.pos))*cam.fov/52 > 17) continue; float R[9]; vec3 g = pose_gun(&ps[j], R); weapon_draw_held(r->kind == K_MARKSMAN ? G_LONGBOW : r->kind == K_HEAVY ? G_HAMMER : r->kind == K_CLIMBER ? G_STAG : G_RANGER, false, g, R, 1.15f, l[j]); }
}
void line_draw(void) {
    const float I[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }; for (int i = 0; i < 7; i++) if (drum[i].t <= 0 && world_visible(vadd(drum[i].p, V3(0, .5f, 0)), .7f)) { world_lod = 0; game_prop(train_mesh(0), I, drum[i].p, 2, V3(1.1f, 1, .95f)); }
    if (train_on()) { float R[9]; gfx_rot_y(R, train_dir*PI/2); for (int i = 0; i < CARS; i++) { float x = car_x(i); if (x < -9 || x > 69 || !world_visible(V3(x, 1.5f, TRK), 6)) continue; world_lod = vlen(vsub(V3(x, 1, TRK), cam.pos))*cam.fov/52 > 18 ? 2 : 1; game_prop(train_mesh(1), R, V3(x, -.02f, TRK), 2, V3(1.1f, 1, .92f)); if (car_tall(i)) { float q[9]; memcpy(q, R, sizeof q); game_prop(train_mesh(2), q, V3(x, 0, TRK), 2, V3(1.1f, 1, .92f)); } } } world_lod = 0;
    nades_draw();
}
static void beam(vec3 a, vec3 b, float w, color_t c) { vec3 d = vsub(b, a), e = vsub(a, cam.pos), s = V3(d.y*e.z-d.z*e.y, d.z*e.x-d.x*e.z, d.x*e.y-d.y*e.x); float l = vlen(s); if (l < 1e-4f) return; s = vmul(s, w/l); bb_quad(vadd(a, s), vadd(b, s), vsub(a, s), vsub(b, s), c); }
void line_fx(void) {
    bool any = false; for (int j = 0; j < np; j++) { const Raider *r = &rd[pi_[j]]; if (r->st == R_CLIMB || (r->st == R_DEAD && r->t > 4)) continue; vec3 c = vadd(r->pos, V3(0, .025f, 0)); const float s = .5f; if (!any) { bb_begin(SP_SHADOW, BL_WALL); any = true; } bb_quad(vadd(c, V3(-s, 0, s)), vadd(c, V3(s, 0, s)), vadd(c, V3(-s, 0, -s)), vadd(c, V3(s, 0, -s)), RGBA32(0, 0, 0, 130)); } if (any) bb_end();
    any = false; for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (r->st != R_AIM || gm.over) continue; if (!any) { bb_begin(SP_TRACER, BL_ADD); any = true; } float k = CLAMPF(r->t/windup(r), 0, 1); vec3 m = muzzle(r), e = vmad(m, vsub(r->lock, m), .985f); beam(m, e, .012f+.022f*k, RGBA32(255, 40+(int)(60*k), 30, 90+(int)(150*k))); } if (any) bb_end();
    any = false; for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) continue; float d = vlen(vsub(r->pos, cam.pos)), k = r->st == R_AIM ? CLAMPF(r->t/windup(r), 0, 1) : 0, s = 0; vec3 m = muzzle(r); color_t c = RGBA32(255, 70, 40, 230);
        if (r->flash > 0) { s = .9f; c = RGBA32(255, 226, 170, 255); } else if (r->kind == K_MARKSMAN && r->st != R_LOOK) { float q = .5f+.5f*fm_sinf(t*(k > 0 ? 16 : 4)); s = (.25f+d*.008f)*(k > 0 ? 1+k : .5f+.5f*q); c = k > 0 ? RGBA32(255, 120, 70, 255) : RGBA32(255, 244, 210, (int)(120+110*q)); m = vadd(r->pos, V3(fm_sinf(r->yaw)*.35f, 1.6f, fm_cosf(r->yaw)*.35f)); } else if (k > 0) s = (.16f+d*.006f)*(.6f+.8f*k);
        if (s <= 0 || !world_visible(r->pos, 2)) continue; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(m, s, s, 0, c); }
    for (int i = 0; i < 4; i++) if (box_t[i] <= 0 && wp.slot[0].reserve < 30 && world_visible(BOX[i], 1)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(vadd(BOX[i], V3(0, .9f, i < 2 ? -.3f : .3f)), .7f, .5f, 0, RGBA32(120, 255, 120, 120+(int)(50*fm_sinf(t*4)))); } if (any) bb_end();
}
static float side(vec3 p) { vec3 v = vsub(p, cam.pos); return wrapa(atan2f(v.x, v.z)-cam.yaw); }       // positive: to the left
static void tri(float cx, float cy, float a, float r0, float w, float h, color_t c) { rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(0); rdpq_mode_end(); rdpq_set_prim_color(c); float kx = sv.wide ? .75f : 1, sn = -sinf(a), cs = -cosf(a), r1 = r0+h, v[3][2] = { {cx+sn*r1*kx, cy+cs*r1}, {cx+(sn*r0-cs*w)*kx, cy+cs*r0+sn*w}, {cx+(sn*r0+cs*w)*kx, cy+cs*r0-sn*w} }; rdpq_triangle(&TRIFMT_FILL, v[0], v[1], v[2]); }
void line_hud(void) {
    if (over && over_t > 1.6f) return; float k = sv.wide ? 1 : 4/3.f, bx = SAFEX+2, by = SCRH-SAFEY-3, rx = SCRW-SAFEX-2, cx = 160, cy = 120; bool sc = wp.ads > .97f && wp.cur == 0; float lens = sc ? 96 : 400;
    // what they know: marks over their heads, and the state of the yard at the top
    int left = togo+climbs+alive(); float worst = 0; for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) continue; if (r->st < R_CLIMB) worst = fmaxf(worst, r->aware); float x, y, w; vec3 p = vadd(r->pos, V3(0, 2.15f, 0)); bool last = left <= 2 && !togo; const char *s = r->st == R_CALL ? "CALLING" : r->st == R_CLIMB || (r->kind == K_CLIMBER && wp.ads < .5f && clear(cam.pos, p)) ? "CLIMBER" : r->aware >= 1 ? "!" : r->aware > .33f ? "?" : last ? "V" : NULL; if (!s || !gfx_project(p, &x, &y, &w) || sqf((x-cx)*(sv.wide ? 1.33f : 1))+sqf(y-cy) > sqf(lens) || y < 34 || (!last && s[1] == 0 && !clear(cam.pos, p))) continue; txt(s[1] ? F_SMALL : F_MED, r->st == R_CALL ? COL_CYAN : r->aware >= 1 ? COL_RED : COL_YEL, 1, x, y-1, "%s", s); }
    txt(F_BIG, RGBA32(224, 44, 28, 255), 0, bx, by, "%d", wave ? wave : 1); float px = bx+(wave > 9 ? 40 : 23)*k; txt(F_MED, COL_YEL, 0, px, by, "%d", score); if (mult() > 1) txt(F_MED, COL_CYAN, 0, px, by-17, "X%d", mult()); if (rest <= 0 && wave) txt(F_SMALL, COL_GREY, 2, rx, SAFEY+12, "%d LEFT", left);
    if (!gm.over && rest <= 0) { bool loud = line_loud(); txt(F_SMALL, loud ? COL_CYAN : worst >= 1 ? COL_RED : worst > .33f ? COL_YEL : COL_GREEN, 1, cx, SAFEY+12, "%s", loud ? "THE TRAIN COVERS YOU" : worst >= 1 ? "SPOTTED" : worst > .33f ? "SUSPICIOUS" : "HIDDEN"); }
    hud_gun(rx, by); hud_flush(); hud_2d();
    if (!gm.over && rest <= 0 && worst < 1 && worst > .05f) { fill(129, SAFEY+16, 191, SAFEY+20, RGBA32(20, 20, 24, 255)); fill(130, SAFEY+17, 130+60*worst, SAFEY+19, worst > .33f ? COL_YEL : COL_GREEN); }
    { float h = CLAMPF(pl.hp/player_maxhp(), 0, 1); if (h < .99f && !gm.over) { fill(bx, by+4, bx+72*k, by+8, RGBA32(40, 14, 12, 255)); fill(bx+1, by+5, bx+1+70*k*h, by+7, h < .4f ? COL_RED : COL_GREEN); } }
    // whoever is about to shoot, or is coming up, is pointed out round the middle of the picture
    for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (gm.over) break; if (r->st == R_AIM) { float q = CLAMPF(r->t/windup(r), 0, 1); tri(cx, cy, side(r->pos), 62-10*q, 5+4*q, 7+5*q, q > .75f && frame_no & 2 ? COL_WHITE : RGBA32(255, 200-(int)(150*q), 40, 255)); } else if (r->st == R_CLIMB || r->st == R_BOARD || r->st == R_CALL) { float a = side(r->pos); if (fabsf(a) > cam.fov*PI/360*1.3f) tri(cx, cy, a, 76, 6, 9, r->st == R_CALL ? COL_CYAN : COL_YEL); } }
    if (rest > 0 && wave && !gm.over) {
        const char *b[2] = { two_pads ? "LA" : "A", two_pads ? "RA" : "B" }; if (picked < 0) for (int i = 0; i < 2; i++) { float x = i ? 168 : 48; fill(x, 130, x+104, 172, RGBA32(12, 10, 16, 200)); txt(F_MED, COL_YEL, 0, x+6, 147, "%s", b[i]); txt(F_SMALL, COL_WHITE, 0, x+28, 146, "%s", UP[offer[i]].name); txt(F_SMALL, COL_GREY, 0, x+6, 163, "%s", UP[offer[i]].what); }
        txt(F_SMALL, COL_GREY, 1, cx, picked < 0 ? 184 : 150, "NEXT WAVE IN %d", (int)rest+1);
    } else if (my.prompt[0] && !gm.over) { const char *p = my.prompt; if (two_pads && !strncmp(p, "A  ", 3)) txt(F_SMALL, COL_WHITE, 1, cx, 166, "LA%s", p+1); else txt(F_SMALL, COL_WHITE, 1, cx, 166, "%s", p); } else if (!gm.over) hud_low(cx, 166);
    if (hint_t > 0 && !wave) { txt(F_SMALL, COL_WHITE, 1, cx, 146, "HIDE WHEN A LASER FINDS YOU"); txt(F_SMALL, COL_WHITE, 1, cx, 158, "SHOOT  MOVE  SHOOT AGAIN"); }
    if (sc) { int b = -1; float u, bt = raycast(cam.pos, cam.f, 95, NULL); int z; for (int i = 0; i < MAXR; i++) if (rd[i].st && rd[i].st != R_DEAD) { Pose p = pose_of(&rd[i]); if (pose_ray(&p, .3f, cam.pos, cam.f, bt, &u, &z)) { bt = u; b = i; } } if (b >= 0) txt(F_SMALL, COL_GREEN, 0, cx+12, cy+18, "%d M", (int)bt); }
    score_pops_draw(); if (my.ban_t > 0 && (my.ban_t > .5f || frame_no & 1)) txt(F_MED, my.ban_c, 1, cx, 58, "%s", my.ban);
}
static void results(void) {
    hud_flush(); hud_2d(); fill(sv.wide ? 60 : 40, 34, sv.wide ? 260 : 280, 212, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_RED, 1, 160, 55, "WAVE %d GOT YOU", wave); txt(F_BIG, COL_YEL, 1, 160, 86, "%d", score); if (best) txt(F_SMALL, COL_GREEN, 1, 160, 103, "NEW BEST"); else txt(F_SMALL, COL_GREY, 1, 160, 103, "BEST %d   WAVE %d", sv.best_line*10, sv.best_wave);
    const char *L[] = { "KILLS", "HEADSHOTS", "LONGEST SHOT", "UNDER A TRAIN'S NOISE", "BEST STREAK" }; int v[] = { kills, pl.heads, longest, covered, top }; for (int i = 0; i < 5; i++) { txt(F_SMALL, COL_GREY, 0, 84, 122+i*13, "%s", L[i]); txt(F_SMALL, COL_WHITE, 2, 236, 122+i*13, i == 2 ? "%d M" : "%d", v[i]); } if (over_t > 2.2f) txt(F_SMALL, COL_YEL, 1, 160, 201, "A  AGAIN     B  MENU");
}

// ------------------------------------------------------------------ a run
#ifdef TEST_SCENE
static void room(const char *s) { int lo = 0, hi = 8<<20; while (hi-lo > 4096) { int m = (lo+hi)/2; void *volatile p = malloc(m); if (p) { free(p); lo = m; } else hi = m; } heap_stats_t h; sys_get_heap_stats(&h); debugf("ROOM %s used=%d/%d largest free=%d KB\n", s, h.used/1024, h.total/1024, lo/1024); }
#else
#define room(s)
#endif
void line_begin(void) {
    room("before"); world_use(LV_LINE); room("yard in"); game_start(); gm.line = true; gm.inter_t = 1e9f; room("started"); body_load(); room("bodies in"); wire(); memset(rd, 0, sizeof rd); memset(have, 0, sizeof have); memset(box_t, 0, sizeof box_t); memset(&st, 0, sizeof st); score_pops_reset(); pl.pos = V3(30+3.2f, HY, 1.7f); pl.yaw = 0; pl.pitch = -.22f; pl.nades = 2; pl.points = 0; pl.perks = 0; cam.fov = 52; cam.pos = vadd(pl.pos, V3(0, 1.62f, 0));
    for (int i = 0; i < 7; i++) { drum[i].p = V3(DRUM[i][0], 0, DRUM[i][1]); drum[i].t = 0; } memset(&wp, 0, sizeof wp); wp.state = WS_RAISE; wp.dur = .5f; wp.slot[0] = (Slot){ G_LONGBOW, GUNS[G_LONGBOW].mag, 30, false }; wp.slot[1] = (Slot){ G_KESTREL, GUNS[G_KESTREL].mag, 80, false };
    wave = togo = climbs = heavies = marks = radios = total = score = combo = top = kills = covered = longest = multi = 0; picked = 0; t = over_t = lull = noise_t = gun_gap = show_t = quietness = 0; rest = 6; hint_t = 9; over = best = false; train_dir = horned = 0; train_t = 34; shot_at = pl.pos;
#ifdef TEST_SCENE
    if (line_wave > 1) { wave = line_wave-1; rest = .5f; }
#endif
}
void line_bench(void) {       // wave 9 with most of them in the yard already
    line_begin(); wave = 9; rest = 0; total = 40; togo = 20; spawn_t = climb_t = 99; picked = 0; for (int i = 0; i < 10; i++) { Raider *r = fresh(i == 9 ? K_HEAVY : K_RAIDER); if (r) { home(r, i & 1); r->pos = wpos(r->goal); r->at = r->to = r->goal; } }
}
void line_run(void) {
    line_begin(); snd_music(MUS_AMB); diag_reset(); frame_dt(); int pause = 0;
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); input_update(dt); if (!pause) { game_update(dt); if (in.start_p && !gm.over) { pause = 1; in.start_p = in.a = false; snd_play(S_UI, .8f); } } PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); int go_ = 0;
        if (pause) { int r = menu_pause(); if (r == 1) pause = 0; if (r == 2) go_ = 2; } else if (over && over_t > 1.6f) { results(); if (over_t > 2.2f) go_ = in.a || in.start_p ? 1 : in.b ? 2 : 0; }
#ifdef TEST_SCENE
        if (line_bot >= 0 && over_t > 4) go_ = 1; if (line_quit > 0 && t > line_quit) go_ = 2; static uint32_t t0; if (frame_no % 90 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("H t=%.0f ms=%.1f wave=%d score=%d kills=%d hp=%.0f alive=%d left=%d tri=%d bodies=%d heap=%d/%d\n", t, TICKS_TO_MS(TICKS_SINCE(t0))/90.f, wave, score, kills, pl.hp, alive(), togo, stat_tris, np, h.used/1024, h.total/1024); t0 = TICKS_READ(); }
#endif
        gfx_end(); if (go_ == 1) { snd_play(S_UIOK, .8f); line_begin(); frame_dt(); } if (go_ == 2) break;
    } gm.line = false; snd_stop_all(); room("left"); body_free(); room("bodies gone"); world_use(LV_STATION);
}
#ifdef TEST_SCENE
void line_test(int act, int skill, int from) {       // act 9: is the layout sound? 12: the made-up player, as fast as it goes; else the same in real time
    line_bot = skill; line_wave = from; if (act == 9) {
        line_begin(); int bad = 0; for (int i = 1; i < NWP; i++) if (way[0][i] > 1e5f) { bad++; debugf("LINE way %d at %.1f %.1f cannot be reached\n", i, WP[i].x, WP[i].z); } float far_ = 0; for (int i = 0; i < NWP; i++) if (way[0][i] < 1e5f) far_ = fmaxf(far_, way[0][i]);
        for (int i = COV; i < NWP; i++) { int h = 0, p = 0, n = 0; for (float s = 2; s < 98; s += 2) { vec3 e = vadd(cat_pos(s), V3(0, 1.62f, 0)); if (s > 20 && s < 79) e.z = 2.4f; n++; h += !clear(V3(WP[i].x, .85f, WP[i].z), e); p += clear(V3(WP[i].px, 1.5f, WP[i].pz), e); } debugf("LINE cover %d at %.1f %.1f hides from %d%% of the catwalk, shoots at %d%%\n", i, WP[i].x, WP[i].z, h*100/n, p*100/n); }
        debugf("LINE %d ways, %d bad, longest walk %.0f m\n", (int)NWP, bad, far_); for (;;) { gfx_begin(); gfx_camera(); gfx_end(); } }
    if (act == 13) { line_quit = 2.5f; room("start"); for (int n = 0; ; n++) { line_run(); char b[24]; sprintf(b, "after %d", n+1); room(b); } }       // in and out over and over: does the station's map still fit?
    if (act != 12) { line_run(); return; }
    for (int n = 0; ; n++) { srand(n*77+skill+from*1000); line_begin(); for (int f = 0; ; f++) { game_update(1/25.f); cam.pos = vadd(pl.pos, V3(0, 1.62f, 0)); if (f % 50 == 0) { gfx_begin(); gfx_camera(); world_see(); gfx_end(); snd_update(); } if ((over && over_t > .5f) || t > 1500) break; } }
}
#endif
