// High Line: one rifle on a catwalk above a freight yard that is being stormed. Raiders work their way from cover to cover towards the ladders
// while others shoot; runners go straight for a ladder, grenadiers throw at whoever stays put, marksmen keep behind the vents on the far roofs,
// and the freight train brings more of them. Nothing on the screen explains any of it: lasers, glints, colours and sounds do.
#include "game.h"
#include "soldier_gen.h"
#define HY 8.0f                     // the catwalk
#define MAXR 14
#define TRK 26.0f                   // the line the trains use
enum { K_RAIDER, K_GREN, K_RUNNER, K_MARKSMAN, K_HEAVY };
enum { R_OFF, R_RIDE, R_JUMP, R_RUN, R_HIDE, R_LOB, R_STEP, R_AIM, R_BACK, R_ROOF, R_CLIMB, R_OVER, R_BOARD, R_STRIKE, R_DEAD };
typedef struct {
    int st, kind, at, to, goal, cover, shots, burst, ladder, anim, car, vent, next; bool los, carried; vec3 pos, lock, from; float yaw, want, hp, t, wait, think, lost, flash, hurt, lf, v, pitch, fall, zig, phase, scare, eyed, off, side;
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
static const int DOOR_[3] = { 0, 2, 4 }; static const float LADX[4] = { 18.9f, 41.1f, 1.65f, 58.35f }, LADZ[4] = { 3.5f, 3.5f, 23.2f, 23.2f }; static const vec3 BOX[4] = { {{1.9f, HY, .9f}}, {{58.1f, HY, .9f}}, {{.9f, HY, 20.9f}}, {{59.1f, HY, 20.9f}} };
// What the marksmen keep behind, and which of them share a roof.
static const struct { float x, y; int first, n; } VENT[8] = { {4, 5.6f, 0, 3}, {11, 5.6f, 0, 3}, {18, 5.6f, 0, 3}, {26, 4.6f, 3, 2}, {34, 4.6f, 3, 2}, {42, 5.6f, 5, 3}, {49, 5.6f, 5, 3}, {56, 5.6f, 5, 3} };
static uint8_t hop[NWP][NWP]; static float way[NWP][NWP]; static bool wired;
static vec3 wpos(int i) { return V3(WP[i].x, 0, WP[i].z); }
// ---- the game
enum { U_BOLT, U_STEADY, U_MAG, U_BLAST, U_PISTOL, U_ARMOR, U_FEET, U_SUPPLY, NUP };
static const struct { const char *name, *what; int most; } UP[NUP] = { {"FAST BOLT", "NEXT SHOT SOONER", 3}, {"STEADY SCOPE", "STAY ZOOMED IN", 1}, {"BIG MAGAZINE", "3 MORE ROUNDS", 2}, {"BURST ROUNDS", "BULLETS EXPLODE", 2}, {"HOT LOADS", "STRONGER PISTOL", 2}, {"BODY ARMOR", "MORE HEALTH", 3}, {"LIGHT FEET", "RUN FASTER", 2}, {"RESUPPLY", "AMMO AND GRENADES", 99} };
static int have[NUP], offer[2], wave, togo, runners, gunners, heavies, marks, rides, riders, total, score, combo, top, kills, longest, picked, multi; static float t, rest, spawn_t, over_t, gun_gap, box_t[4], train_x, train_t; static bool over, best; static int train_dir, horned;
static struct { vec3 p; float t; } drum[7]; static const float DRUM[7][2] = { {15.6f, 12.6f}, {29.6f, 18.4f}, {38.2f, 11.5f}, {44, 20.9f}, {33.2f, 29.6f}, {19, 33.8f}, {49.6f, 31.5f} };
static float full, line_quit; static struct { float t, d; int kind; float ads, gap; } hl[8]; static int hn; static void hit_log(float d, int kind) { hl[hn++ & 7] = (typeof(hl[0])){ t, d, kind, wp.ads, pl.hp }; } int line_bot = -1, line_wave, line_look = -1; static struct { float dmg; int shots, hits, fired, hitby, boarded, lobs; float wt; } st; static float tuned = 1;
static float hard(void) { return fminf(1.6f, (wave-1)/8.f); }
static vec3 chest(void) { return vadd(pl.pos, V3(0, 1.25f, 0)); }
static int mult(void) { int m = 1+combo/4; return m > 6 ? 6 : m; }

// ------------------------------------------------------------------ the freight train: cars of its own, with gaps between them to shoot through
#define CARS 8
#define CARL 11.0f
static bool cd[CARS];       // which cars have a barrel on them
#define TSPEED 13.0f
static float car_x(int i) { return train_x-train_dir*i*CARL; } static bool car_tall(int i) { return i % 3 == 0; }
static bool train_on(void) { return train_dir != 0; }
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

// ------------------------------------------------------------------ points: the same little numbers as everywhere else in the game, and nothing more
static void points(vec3 p, int v, color_t c) { v = v*mult(); score += v; vec3 d = vsub(p, cam.pos); float l = vlen(d); score_popup(vadd(l > 30 ? vmad(cam.pos, d, 30/l) : p, V3(0, .6f, 0)), v, c); }
static bool up(const Raider *r) { return r->st && r->st != R_DEAD; }
static int alive(void) { int n = 0; for (int i = 0; i < MAXR; i++) n += up(&rd[i]); return n; }
static bool on_ladder(const Raider *r) { return r->st == R_CLIMB || r->st == R_OVER; }
static void drop_(Raider *r, int how, int zone, float dist, vec3 at) {
    r->carried = r->st == R_RIDE; bool air = on_ladder(r) || r->st == R_JUMP, rode = r->st == R_RIDE, moving = r->v > .5f || air || rode; int v = 100; r->st = R_DEAD; r->t = 0; r->v = 0; r->fall = 0; r->anim = rand() & 1; kills++; pl.kills++; multi++;
    snd_at(S_DIE0+(rand() & 1), vmad(cam.pos, vsub(r->pos, cam.pos), .35f), .8f); hud_marker(3); combo++; if (combo > top) top = combo;
    if (how == DM_BULLET) { v += (int)dist; if (zone == 2) { v += 100; pl.heads++; } if (moving) v += 50; if (dist > longest) longest = dist; } if (rode) { v += 100; riders++; } if (air) v += 50; if (r->kind == K_MARKSMAN) v += 200; if (r->kind == K_HEAVY) v += 150; if (r->kind == K_GREN) v += 50; if (multi > 1) v += 150*multi;
    points(vadd(at, V3(0, .4f, 0)), v, multi > 1 ? COL_GREEN : zone == 2 ? COL_CYAN : COL_WHITE);
}
static void hurt(Raider *r, float d, int how, int zone, float dist, vec3 at) { if (!up(r)) return; r->hurt = .15f; r->hp -= d; r->scare = 1.5f; if (r->hp <= 0) drop_(r, how, zone, dist, at); else { hud_marker(zone == 2 ? 2 : 1); if (r->st == R_AIM && r->kind != K_HEAVY) { r->st = R_BACK; r->t = 0; } } }

// ------------------------------------------------------------------ bodies
#define FR(T, a, f) ({ int n_ = T##ANIM[a].n, k_ = (int)(f); T##ANIM[a].first+(k_ < 0 ? 0 : k_ >= n_ ? n_-1 : k_); })
#define CLIMBF(r) (((r)->pos.y/1.24f-(int)((r)->pos.y/1.24f))*9.99f)       // two rungs to a turn, so the hands stay where they hold
static Pose pose_of(const Raider *r) {
    Pose b = { r->pos, r->yaw, 0, 0, 0, false, r->kind == K_HEAVY ? 1.16f : 1 }; if (r->st == R_DEAD) { float q = r->t*15; b.up = r->anim ? FR(U, UA_DEATHB, q) : FR(U, UA_DEATHA, q); b.leg = r->anim ? FR(L, LA_DEATHB, q) : FR(L, LA_DEATHA, q); b.dead = true; if (r->t > 4) b.pos.y -= (r->t-4)*.5f; return b; }
    if (r->zig != 0) { b.pos.x += fm_cosf(r->yaw)*r->zig; b.pos.z -= fm_sinf(r->yaw)*r->zig; }
    int la = r->st == R_HIDE ? LA_KNEEL : r->st == R_ROOF && r->v < .3f ? LA_KNEEL : r->st == R_CLIMB && r->pos.y > 0 ? LA_RUNGS : r->st == R_JUMP ? LA_RUN : r->v < .3f ? LA_STAND : r->v > 3 ? LA_RUN : LA_JOG; b.leg = FR(L, la, r->st == R_JUMP ? 4 : la == LA_RUNGS ? CLIMBF(r) : r->lf); float p = r->pitch;
    b.up = r->st == R_CLIMB && r->pos.y > 0 ? FR(U, UA_CLIMB, CLIMBF(r)) : r->st == R_OVER ? FR(U, UA_CLIMB, 2) : r->st == R_LOB ? FR(U, UA_THROW, r->t*16) : r->st == R_STRIKE ? FR(U, UA_MELEE, r->t*12) : r->flash > 0 ? FR(U, UA_KICK, (p+1)*2+.5f) : r->st == R_AIM || r->st == R_STEP || r->st == R_RIDE || (r->st == R_BOARD && (r->burst > 0 || r->v < 1)) ? FR(U, UA_AIM, (p+1)*4+.5f) : r->st == R_HIDE || (r->st == R_ROOF && r->v < .3f) ? FR(U, UA_AIM, 4) : FR(U, UA_CARRY, r->lf*12/14); return b;
}
static vec3 head(const Raider *r) { return vadd(r->pos, V3(0, r->st == R_HIDE || (r->st == R_ROOF && r->v < .3f) ? 1.15f : 1.66f, 0)); }
static vec3 muzzle(const Raider *r) { float s = fm_sinf(r->yaw), c = fm_cosf(r->yaw); return V3(r->pos.x+s*.75f, r->pos.y+1.45f+.6f*r->pitch, r->pos.z+c*.75f); }

// ------------------------------------------------------------------ what they know: where any of them last saw the player, and for how long nobody has
static vec3 seen, camp_at; static float unseen, camp;
static void sense(Raider *r, float dt) {
    vec3 e = head(r), c = chest(), v = vsub(c, e); float d = vlen(v); r->los = d < 78 && (clear(e, c) || clear(e, vadd(c, V3(0, .38f, 0)))); if (r->los) { r->lost = 0; seen = c; unseen = 0; if (r->st != R_AIM) r->lock = c; } else { r->lost += dt; if (r->st != R_AIM) r->lock = seen; }
    vec3 q = vmul(v, -1/fmaxf(d, .1f)); float k = vdot(q, cam.f); r->eyed = r->los && wp.ads > .9f && k > .9994f ? r->eyed+dt : fmaxf(0, r->eyed-dt*2);       // the glint of a scope resting on them
}
// ------------------------------------------------------------------ choosing where to go
static bool taken(const Raider *me_, int c) { for (int i = 0; i < MAXR; i++) if (&rd[i] != me_ && up(&rd[i]) && (rd[i].cover == c || (c < COV && rd[i].goal == c))) return true; return false; }
static float walk_to(const Raider *r, int i) { return fminf(dist2d(r->pos, wpos(r->at))+way[r->at][i], dist2d(r->pos, wpos(r->to))+way[r->to][i]); }
static void run_to(Raider *r, int goal) { r->cover = goal >= COV ? goal : -1; go(r, goal); r->st = R_RUN; r->t = 0; r->shots = 0; }
// The next piece of cover. push: how much getting closer to the catwalk is worth to them against the run it takes and being seen there.
static void take_cover(Raider *r, float push) {
    int b = -1; float bd = 1e9f; for (int i = COV; i < NWP; i++) {
        float d = walk_to(r, i), gain = r->pos.z-WP[i].z; if (d > 38 || i == r->cover || taken(r, i)) continue; float s = d*.55f-gain*push+frand()*6; if (s > bd) continue;
        vec3 h = V3(WP[i].x, .85f, WP[i].z), p = V3(WP[i].px, 1.5f, WP[i].pz); if (clear(h, seen)) s += 9; if (!clear(p, seen)) s += 6; for (int j = 0; j < MAXR; j++) if (&rd[j] != r && up(&rd[j]) && rd[j].cover >= 0 && dist2d(wpos(rd[j].cover), h) < 5) s += 4; if (s < bd) { bd = s; b = i; }
    } if (b < 0) b = r->cover >= 0 ? r->cover : COV+rand() % (NWP-COV); run_to(r, b);
}
static int bound_up(void) { int n = 0; for (int i = 0; i < MAXR; i++) n += up(&rd[i]) && (rd[i].goal >= LAD && rd[i].goal < COV); return n; }
static int movers(void) { int n = 0; for (int i = 0; i < MAXR; i++) n += rd[i].st == R_RUN && rd[i].kind == K_RAIDER; return n; }
static void to_ladder(Raider *r) {       // the one the player is not looking at, if it isn't much further
    int b = 0; float bd = 1e9f; for (int i = 0; i < 4; i++) { vec3 l = V3(LADX[i], HY, LADZ[i]), v = vsub(l, pl.pos); float d = walk_to(r, LAD+i)+frand()*8; if (fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw)) < .6f) d += 8; for (int j = 0; j < MAXR; j++) if (&rd[j] != r && up(&rd[j]) && rd[j].goal == LAD+i) d += 30; if (d < bd) { bd = d; b = i; } } r->ladder = b; run_to(r, LAD+b);
}
static void onward(Raider *r) {       // enough of this spot
    if (!togo && rides <= 0 && alive() <= 2) { to_ladder(r); return; }        /* nobody has to go looking for the last one */ if (r->pos.z < 18 && bound_up() < 1+(wave >= 4)+(wave >= 8) && frand() < .55f) { to_ladder(r); return; } take_cover(r, unseen > 1 ? .9f : .45f);
}

// ------------------------------------------------------------------ shooting
static int tokens(void) { return 1+(wave >= 3)+(wave >= 6)+(wave >= 10); }
static float windup(const Raider *r) { float k = r->kind == K_MARKSMAN ? 2.0f : r->kind == K_HEAVY ? 1.3f : 1.35f; return k*(1-.30f*fminf(1.2f, hard())); }
static bool may_aim(void) { int n = 0; for (int i = 0; i < MAXR; i++) if (rd[i].st == R_AIM && rd[i].kind != K_MARKSMAN) n++; return n < tokens() && gun_gap <= 0 && !gm.over && rest <= 0; }
static void start_aim(Raider *r) { r->st = R_AIM; r->t = 0; r->burst = r->kind == K_HEAVY ? 8 : r->kind == K_MARKSMAN ? 1 : wave < 5 ? 1 : wave < 9 ? 2 : 3; if (r->kind != K_MARKSMAN) gun_gap = 1.9f-1.1f*fminf(1, hard()); }
static bool vent_used(const Raider *r, int k) { for (int i = 0; i < MAXR; i++) if (&rd[i] != r && up(&rd[i]) && rd[i].kind == K_MARKSMAN && (rd[i].vent == k || rd[i].next == k)) return true; return false; }
static void bang(Raider *r, vec3 m) { r->flash = .07f; snd_at(r->kind == K_MARKSMAN ? S_GUN0+G_LONGBOW : r->kind == K_HEAVY ? S_GUN0+G_HAMMER : S_GUN0+G_RANGER, vmad(cam.pos, vsub(m, cam.pos), .30f), .8f); }
// Every hit on the player comes through here. Several at once count for less, or a marksman, a grenade and a rifle would end it in one second.
static float recent;
static void hit(float d, int kind, vec3 from) { d *= tuned*(recent > 40 ? .4f : recent > 25 ? .7f : 1); recent += d; st.dmg += d; hit_log(d, kind); player_hurt(d, from); }
static void stray(Raider *r) { vec3 m = muzzle(r), n, q = vadd(r->lock, V3(srand1()*.8f, srand1()*.5f, srand1()*.6f)), d = vsub(q, m); float l = vlen(d); d = vmul(d, 1/l); float h = raycast(m, d, l+6, &n); vec3 at = vmad(m, d, h); fx_tracer(m, at, RGBA32(255, 200, 130, 200), .03f); if (h < l+6) { fx_impact(at, n); snd_at(S_IMPACT, at, .7f); } else snd_play(S_SWING, .25f); }
static void shoot(Raider *r) {
    vec3 m = muzzle(r), c = chest(); bang(r, m); float mv = sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), moved = vlen(vsub(c, r->lock)), p = (r->kind == K_HEAVY ? .42f : r->kind == K_MARKSMAN ? .95f : .74f+.1f*fminf(1, hard()))*(mv > 4.4f ? .15f : mv > 2 ? .4f : 1); if (moved > 1) p = 0; if (pl.hurt_t > 8) p *= .4f;       /* the first one after a quiet spell is mostly a warning */ if (pl.hurt_t < .8f) p *= .5f; st.shots++;
    if ((clear(m, c) || clear(m, vadd(c, V3(0, .3f, 0)))) && frand() < p) { st.hits++; gun_gap = fmaxf(gun_gap, 2.0f-.9f*hard()); float dmg = (r->kind == K_MARKSMAN ? 40 : r->kind == K_HEAVY ? 7 : wave >= 5 ? (wave >= 9 ? 11 : 13) : 18)*(r->kind == K_MARKSMAN ? 1 : 1+.2f*fminf(1.5f, hard())); fx_tracer(m, vadd(c, V3(0, -.1f, 0)), RGBA32(255, 200, 130, 220), .03f); hit(dmg, r->kind, m); return; } stray(r);
}
// From the catwalk itself: quick bursts, wilder from further off and at somebody running.
static void board_shot(Raider *r, float d) {
    vec3 m = muzzle(r), c = chest(); m.x += fm_cosf(r->yaw)*r->zig; m.z -= fm_sinf(r->yaw)*r->zig; r->flash = .07f; snd_at(S_GUN0+G_RANGER, m, .8f); float mv = sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), p = CLAMPF(.52f-d*.014f, .15f, .5f)*(mv > 4.4f ? .4f : mv > 2 ? .7f : 1); st.shots++; r->lock = c;
    if (clear(m, c) && frand() < p) { float dmg = 7+3*fminf(1.3f, hard()); st.hits++; fx_tracer(m, vadd(c, V3(0, -.1f, 0)), RGBA32(255, 200, 130, 220), .03f); hit(dmg, r->kind, m); } else stray(r);
}
// ------------------------------------------------------------------ their grenades: what stops anybody living behind one panel
static struct { vec3 p, v; float t, spin; bool on, down; } gr[4]; static float lob_t;
static void gr_boom(int i, bool shot) { gr[i].on = false; if (dist2d(gr[i].p, pl.pos) < 9) { pl.shake = fmaxf(pl.shake, .9f); input_rumble(.9f, .25f); } vec3 p = vadd(gr[i].p, V3(0, .1f, 0)); fx_explosion(p); snd_at(S_BOOM, vmad(cam.pos, vsub(p, cam.pos), .5f), .9f); multi = 0; line_blast(p, 3.4f, 220); float d = vlen(vsub(vadd(pl.pos, V3(0, .5f, 0)), p)); if (d < 3.6f && !shot) { float q = 52*(1-.75f*d/3.6f); hit(q, 8, p); } }
static void grenades(float dt) {
    lob_t -= dt; if (dist2d(camp_at, pl.pos) > 4) { camp_at = pl.pos; camp = 0; } else camp += dt;
    for (int i = 0; i < 4; i++) { typeof(&gr[0]) g = &gr[i]; if (!g->on) continue; g->t -= dt; g->spin += dt*9; if (g->down) { if ((int)(g->t*5) != (int)((g->t+dt)*5)) snd_at(S_UI, g->p, .8f); if (g->t <= 0) gr_boom(i, false); continue; }
        g->v.y -= 12*dt; g->p = vmad(g->p, g->v, dt); bool cat = g->p.z < 3.3f || (g->p.z < 23 && (g->p.x < 3.3f || g->p.x > 56.7f)); if (cat && g->v.y < 0 && g->p.y < HY+.08f && g->p.y > HY-1) { g->p.y = HY+.08f; g->down = true; g->t = 1.35f-.25f*fminf(1, hard()); snd_at(S_BOUNCE, g->p, 1); } else if (g->p.y < .1f) gr_boom(i, true); }
}
static bool can_lob(const Raider *r) { return r->kind == K_GREN && lob_t <= 0 && dist2d(r->pos, pl.pos) < 40 && !gm.over && (camp > 4.5f-1.5f*fminf(1, hard()) || unseen > 2); }
static void lob(Raider *r) {
    for (int i = 0; i < 4; i++) if (!gr[i].on) { vec3 a = vadd(r->pos, V3(0, 1.8f, 0)), b = vadd(pl.pos, V3(srand1()*.8f, 0, 0)), d = vsub(b, a); float T = 1.5f+.018f*vlen(d); gr[i] = (typeof(gr[0])){ a, V3(d.x/T, (d.y+6*T*T)/T, d.z/T), 9, 0, true, false }; snd_at(S_PIN, vmad(cam.pos, vsub(a, cam.pos), .25f), .9f); lob_t = 8-3*fminf(1, hard()); st.lobs++; return; }
}

// ------------------------------------------------------------------ what each one does
static vec3 behind(const Raider *r) { vec3 c = V3(VENT[r->vent].x, VENT[r->vent].y, 49.2f), d = vsub(c, pl.pos); d.y = 0; d = vmul(d, 1.25f/fmaxf(vlen(d), .1f)); c = vadd(c, d); if (c.z > 51.2f) c.z = 51.2f; return c; }
static int marks_out(void) { int n = 0; for (int i = 0; i < MAXR; i++) n += rd[i].kind == K_MARKSMAN && (rd[i].st == R_AIM || rd[i].st == R_STEP); return n; }
static bool slide(Raider *r, vec3 w, float sp, float dt) { vec3 q = vsub(w, r->pos); q.y = 0; float d = vlen(q); if (d < .08f) return true; r->pos = vmad(r->pos, q, fminf(1, sp*dt/d)); r->v = sp; return false; }
static void think(Raider *r, float dt) {
    vec3 v = vsub(r->lock, r->pos); float aimed = atan2f(v.x, v.z); r->v = 0; r->flash -= dt; r->hurt -= dt; r->t += dt; r->think -= dt; r->scare -= dt; float zig = 0, h = fminf(1, hard());
    if (r->think <= 0) { r->think = .2f; if (r->st < R_CLIMB || r->st == R_BOARD) sense(r, .2f); }
    switch (r->st) {
    case R_RIDE: { r->pos = V3(car_x(r->car)+r->off, 1.25f, TRK+(r->car & 1 ? .5f : -.5f)); r->want = aimed; if (!train_on()) { r->st = R_OFF; break; } r->wait -= dt; if (r->wait <= 0 && r->los && rest <= 0) { r->wait = .5f+frand()*1.4f; bang(r, muzzle(r)); stray(r); }
        vec3 w = wpos(r->goal); if (train_dir*(w.x-r->pos.x) < TSPEED*.55f) { r->st = R_JUMP; r->t = 0; r->from = r->pos; } } break;
    case R_JUMP: { float k = fminf(1, r->t/.7f); vec3 w = wpos(r->goal); r->pos = vadd(r->from, vmul(vsub(w, r->from), k)); r->pos.y = 1.25f*(1-k)+2.4f*k*(1-k); r->want = atan2f(w.x-r->from.x, w.z-r->from.z); if (k >= 1) { r->pos = w; r->at = r->to = r->goal; r->cover = -1; if (r->kind == K_RUNNER) to_ladder(r); else take_cover(r, .5f); } } break;
    case R_RUN: {
        float sp = r->kind == K_RUNNER ? 5.3f+.7f*h : r->kind == K_HEAVY ? 2.1f : 4.5f+.5f*h; if (r->scare > 0 && r->kind != K_HEAVY) sp *= 1.15f; if (r->kind == K_RUNNER || r->scare > 0 || r->eyed > .2f) zig = r->kind == K_HEAVY ? 0 : .34f*fm_sinf(t*(5+r->anim)+r->phase);
        if (walk(r, sp, dt)) { r->t = 0; if (r->goal >= LAD && r->goal < COV) { r->st = R_CLIMB; r->ladder = r->goal-LAD; } else if (r->kind == K_HEAVY) { r->st = R_STEP; r->wait = .4f; } else { r->st = R_HIDE; r->wait = .5f+frand()*.9f; } } } break;
    case R_HIDE:
        r->want = aimed; if (r->t < r->wait) break; if (r->los && r->t > r->wait+.5f && WP[r->cover].px != WP[r->cover].x) { take_cover(r, .3f); break; }        // this one doesn't hide from up there
        if (can_lob(r)) { r->st = R_LOB; r->t = 0; break; }
        if (r->scare > 0) { r->wait = r->t+.4f; break; }
        if (movers() < 1+(wave+1)/3 && (r->shots > 1+(r->anim & 1) || (unseen > .8f && frand() < .5f) || r->t > 7)) { onward(r); break; }        // the player has gone to ground: now is the time
        if (may_aim() && unseen < 5 && frand() < .7f) { r->st = R_STEP; r->t = 0; } else r->wait = r->t+.25f+frand()*.4f; break;
    case R_LOB: r->want = aimed; if (r->t >= .42f && r->t-dt < .42f) lob(r); if (r->t > .85f) { r->st = R_HIDE; r->t = 0; r->wait = 1.5f; r->shots++; } break;
    case R_STEP:
        r->want = aimed; if (r->kind == K_HEAVY) { if (r->t > r->wait && may_aim()) { start_aim(r); break; } if (r->shots > 2 || (r->t > 5 && !r->los)) { int k = r->pos.z > 30 ? 26+rand() % 8 : 37+rand() % 7; r->shots = 0; if (!taken(r, k)) run_to(r, k); else r->t = r->wait; } break; }
        if (r->kind == K_MARKSMAN) { if (slide(r, r->from, 2.8f, dt)) start_aim(r); break; } if (!slide(r, V3(WP[r->cover].px, 0, WP[r->cover].pz), 3.6f, dt)) break; start_aim(r); break;
    case R_AIM: {
        float W = windup(r); if (r->t < W-.24f && (r->los || clear(head(r), chest()))) r->lock = vmad(r->lock, vsub(chest(), r->lock), fminf(1, dt*9)); r->want = aimed;
        if (r->kind != K_HEAVY && r->t < W*.85f && ((r->scare > 1 && frand() < dt*6) || (r->eyed > .75f-.3f*h && frand() < dt*(.5f+1.6f*h)))) { r->st = R_BACK; r->t = 0; r->shots++; r->scare = .6f; break; }       // that was close, or about to be
        if (r->t >= W) { shoot(r); if (--r->burst > 0) { r->t = W-(r->kind == K_HEAVY ? .14f : .26f); r->lock = vmad(r->lock, vsub(r->los ? chest() : seen, r->lock), .5f); } else { r->shots++; r->st = R_BACK; r->t = 0; } } } break;
    case R_BACK: if (r->kind == K_HEAVY) { r->st = R_STEP; r->t = 0; r->wait = 1.3f; break; } if (r->kind == K_MARKSMAN) { r->st = R_ROOF; r->t = 0; r->wait = 3.2f-1.2f*h+frand()*2; if (r->shots > 0 || r->scare > 0) { int f = VENT[r->vent].first, n = VENT[r->vent].n, k = f+rand() % n; for (int i = 0; i < n && (k == r->vent || vent_used(r, k)); i++) k = f+(k-f+1) % n; if (!vent_used(r, k)) r->next = k; } break; } if (!slide(r, wpos(r->cover), 3.6f, dt)) break; r->at = r->to = r->cover; r->st = R_HIDE; r->t = 0; r->wait = (1.7f-.7f*h)*(.6f+.7f*frand()); break;
    case R_ROOF: {       // down behind a vent, whichever way round it the player is looking from, and off to another one when nobody is watching
        bool far_ = dist2d(r->pos, behind(r)) > .25f; if (!slide(r, behind(r), far_ ? 4.4f : 2.2f, dt)) { vec3 w = behind(r); if (far_) r->want = atan2f(w.x-r->pos.x, w.z-r->pos.z); break; } r->want = aimed;
        if (r->next != r->vent) { vec3 q = vsub(r->pos, cam.pos); bool watched = vdot(q, cam.f) > vlen(q)*(wp.ads > .9f ? .992f : .93f); if ((!watched && r->t > .8f) || r->t > 7) r->vent = r->next; break; }
        if (r->t < r->wait || unseen > 4 || gm.over || rest > 0 || marks_out() > (wave >= 9)) break; vec3 o = vsub(behind(r), V3(VENT[r->vent].x, 0, 49.2f)), c = chest(); for (int k = 0; k < 2; k++) { r->side = rand() & 1 ? 1 : -1; r->from = vadd(behind(r), V3(o.z*r->side, 0, -o.x*r->side)); r->from.x = CLAMPF(r->from.x, VENT[VENT[r->vent].first].x-3.2f, VENT[VENT[r->vent].first+VENT[r->vent].n-1].x+3.2f); if (clear(vadd(r->from, V3(0, 1.5f, 0)), c)) { r->st = R_STEP; r->t = 0; break; } } if (r->st == R_ROOF) r->wait = r->t+.4f; } break;
    case R_CLIMB: { vec3 w = V3(LADX[r->ladder], 0, LADZ[r->ladder]+.44f); r->want = PI; if (r->pos.y <= 0 && !slide(r, w, 2.6f, dt)) { r->want = atan2f(w.x-r->pos.x, w.z-r->pos.z); break; } float y0 = r->pos.y; r->pos.y += (1.5f+.3f*h)*dt; r->v = 2; if ((int)(y0*1.1f) != (int)(r->pos.y*1.1f)) snd_at(S_CLACK, vmad(cam.pos, vsub(vadd(r->pos, V3(0, 1.5f, 0)), cam.pos), .5f), .75f); if (r->pos.y >= HY) { r->pos.y = HY; r->st = R_OVER; r->t = 0; r->from = r->pos; } } break;
    case R_OVER: { float k = fminf(1, r->t/.7f); vec3 w = V3(LADX[r->ladder], HY, r->ladder < 2 ? 2.5f : 22.1f); r->want = PI; r->pos = vadd(r->from, vmul(vsub(w, r->from), k)); r->pos.y += 4.2f*k*(1-k); r->v = 2; if (k >= 1) { r->pos = w; r->st = R_BOARD; r->t = 0; r->shots = r->burst = 0; r->wait = .1f; st.boarded++; snd_at(S_LAND, w, 1); } } break;
    case R_BOARD: {       // up here with the player: runners weave all the way in, firing as they come, the others stop short and sidestep between bursts
        vec3 q = vsub(pl.pos, r->pos); float d = sqrtf(q.x*q.x+q.z*q.z); if (d < 1.35f) { r->st = R_STRIKE; r->t = 0; r->burst = 0; r->want = atan2f(q.x, q.z); break; } if (r->t < .35f || gm.over) break;
        bool runs = r->kind == K_RUNNER, see = r->los; float a = cat_s(r->pos), b = cat_s(pl.pos), sp = runs ? 4.3f+.8f*h : 3.9f+.5f*h, keep = 7+r->phase*.6f; vec3 w = d < 3 ? pl.pos : cat_pos(a+CLAMPF(b-a, -2, 2)); q = vsub(w, r->pos); q.y = 0; float l = fmaxf(vlen(q), .05f);
        if (runs || !see || d > keep || r->shots > 4) { r->pos = vmad(r->pos, q, fminf(1, sp*dt/l)); move_circle(&r->pos, .3f, 1.7f, .3f, false); r->v = sp; }
        if (d > 2.5f) zig = (runs ? .95f : see ? .9f : .4f)*CLAMPF(1.5f*fm_sinf(t*(runs ? 3.1f : 2.1f)+r->phase), -1, 1); r->want = see ? aimed : atan2f(q.x, q.z);
        r->wait -= dt; if (r->burst > 0) { if (r->wait <= 0) { board_shot(r, d); r->wait = .12f; if (!--r->burst) { r->shots++; r->wait = (runs ? 1.15f : 1.4f)*(1.15f-.35f*h)+.6f*frand(); } } } else if (see && r->wait <= 0 && d < 34) { r->burst = 2+(wave >= 6)+(wave >= 9 && !runs); r->wait = .42f; } } break;
    case R_STRIKE: { vec3 q = vsub(pl.pos, r->pos); if (r->t < .4f) r->want = atan2f(q.x, q.z); if (r->t >= .55f && r->t-dt < .55f) { snd_play(S_SWING, .7f); if (dist2d(pl.pos, r->pos) < 1.8f) { hit(30, 9, r->pos); } } if (r->t > 1.1f) { r->st = R_BOARD; r->t = .5f; } } break;
    case R_DEAD: { if (r->carried) { r->pos.x = car_x(r->car)+r->off; if (!train_on() || r->t > 6) r->st = R_OFF; return; } float fl = r->kind == K_MARKSMAN ? VENT[r->vent].y : r->pos.y > HY-.05f && r->fall == 0 && floor_at(r->pos.x, r->pos.y+.3f, r->pos.z) > HY-.5f ? HY : 0; if (r->pos.y > fl) { r->fall += 12*dt; r->pos.y = fmaxf(fl, r->pos.y-r->fall*dt); } if (r->t > 6) r->st = R_OFF; } return;
    }
    r->zig = approach(r->zig, zig, dt*8);
    if (train_on() && fabsf(r->pos.z-TRK) < 1.7f && r->pos.y < .5f) for (int i = 0; i < CARS; i++) if (fabsf(car_x(i)-r->pos.x) < 5) { multi = 0; drop_(r, DM_BLAST, 1, 0, r->pos); return; }
    float y = wrapa(r->want-r->yaw); r->yaw = wrapa(r->yaw+CLAMPF(y, -8*dt, 8*dt)); if (r->st == R_AIM || r->st == R_STEP || r->st == R_RIDE || r->st == R_ROOF || r->st == R_BOARD) { vec3 q = vsub(r->lock, vadd(r->pos, V3(0, 1.4f, 0))); r->pitch = approach(r->pitch, atan2f(q.y, sqrtf(q.x*q.x+q.z*q.z)), dt*10); } else r->pitch = approach(r->pitch, 0, dt*6);
    int n = r->v > 3 ? LANIM[LA_RUN].n : LANIM[LA_JOG].n; r->lf += dt*24*CLAMPF(r->v/(r->v > 3 ? 5.2f : 3.6f), .45f, 1.4f); while (r->lf >= n) r->lf -= n;
}

// ------------------------------------------------------------------ waves
static Raider *fresh(int kind) {
    Raider *r = NULL; for (int i = 0; i < MAXR && !r; i++) if (!rd[i].st) r = &rd[i]; for (int i = 0; i < MAXR && !r; i++) if (rd[i].st == R_DEAD && rd[i].t > 2) r = &rd[i]; if (!r) return NULL;
    memset(r, 0, sizeof *r); r->kind = kind; r->cover = -1; r->think = frand()*.2f; r->hp = kind == K_HEAVY ? 260 : 100; r->yaw = r->want = PI; r->anim = rand() & 1; r->phase = frand()*6; r->lock = seen; r->lost = 9;
    if (kind == K_MARKSMAN) { int k = rand() % 8; for (int q = 0; q < 8 && vent_used(r, k); q++) k = (k+1) % 8; r->vent = r->next = k; r->pos = behind(r); r->st = R_ROOF; r->wait = 2+frand()*2; return r; }
    int d = DOOR_[rand() % 3]; r->at = r->to = d; r->pos = vadd(wpos(d), V3((rand() & 1 ? 1 : -1)*(2.4f+frand()), 0, frand()*.8f)); r->st = R_RUN; return r;
}
static bool send(void) {
    int k = marks > 0 && (rand() % 4 == 0 || togo <= marks) ? K_MARKSMAN : rand() % (togo > 1 ? togo : 1) < runners ? K_RUNNER : rand() % 3 == 0 && heavies > 0 ? K_HEAVY : gunners > 0 && rand() % 2 ? K_GREN : togo <= runners ? K_RUNNER : togo <= heavies ? K_HEAVY : togo <= gunners ? K_GREN : K_RAIDER;
    Raider *r = fresh(k); if (!r) return false; if (k == K_MARKSMAN) marks--; else if (k == K_RUNNER) { runners--; to_ladder(r); } else if (k == K_HEAVY) { heavies--; run_to(r, 26+rand() % 8); } else { if (k == K_GREN) gunners--; take_cover(r, .35f); } return true;
}
static int step(int from, int every, int most) { int n = wave < from ? 0 : 1+(wave-from)/every; return n > most ? most : n; }
static void next_wave(void) {
    wave++; gm.round = wave; int w = wave; runners = step(2, 1, 7); marks = step(4, 3, 3); gunners = step(3, 3, 4); heavies = step(5, 2, 4); total = 5+w*3/2 > 28 ? 28 : 5+w*3/2; rides = 2+w/2 > 6 ? 6 : 2+w/2; togo = total-rides; spawn_t = 0; memset(&st, 0, sizeof st); st.wt = t; if (!train_on()) train_t = 8+frand()*6;
    for (int i = 0; i < 7; i++) drum[i].t = 0; char b[24]; sprintf(b, "WAVE %d", w); hud_banner(b, COL_RED); snd_say(S_START, .9f); if (w > 1) pl.nades = pl.nades < 4 ? pl.nades+1 : 4;
}
static void offers(void) { picked = -1; for (int k = 0; k < 2; k++) { int q, n = 0; do q = rand() % NUP; while ((have[q] >= UP[q].most || (k && q == offer[0]) || (q == U_SUPPLY && rand() % 2)) && ++n < 200); offer[k] = q; } }
static void pick(int k) {
    int q = offer[k]; picked = k; have[q]++; snd_play(S_PERK, .6f); gm.bolt = .28f*have[U_BOLT]; gm.steady = have[U_STEADY]; gm.extra = 3*have[U_MAG]; gm.armor = 30*have[U_ARMOR]; gm.feet = .13f*have[U_FEET]; if (q == U_ARMOR) pl.hp = player_maxhp(); if (q == U_SUPPLY) { weapon_refill(); wp.slot[0].mag = weapon_mag(&wp.slot[0]); }
}
static int cap(void) { int c = 4+wave; return c > 11 ? 11 : c; }
static void waves(float dt) {
    if (rest > 0) { rest -= dt; if (picked < 0 && wave) { if (in.use_p) { pick(0); in.use_p = in.reload_p = false; } else if (in.swap_p) { pick(1); in.swap_p = false; } } if (rest <= 0) { if (wave && picked < 0) pick(0); next_wave(); } return; }
    unseen += dt; int n = alive(); spawn_t -= dt; if (togo > 0 && n < cap() && spawn_t <= 0) { if (send()) togo--; spawn_t = togo > total-rides-3 ? .6f : fmaxf(.8f, 2.6f-.2f*wave); }
    if (togo <= 0 && rides <= 0 && n == 0) { rest = 8; points(vmad(cam.pos, cam.f, 6), 250*wave, COL_GREEN); snd_say(S_CLEAR, .9f); wp.slot[0].reserve = wp.slot[0].reserve+10 > 40 ? 40 : wp.slot[0].reserve+10; offers();
#ifdef TEST_SCENE
        debugf("LINE wave %d took %.0fs score=%d kills=%d heads=%d x%d damage=%.0f they shot %d hit %d, player shot %d hit %d, boarded/lobs/riders %d/%d/%d%% climbers=%d t=%.0f\n", wave, t-st.wt, score, kills, pl.heads, mult(), st.dmg, st.shots, st.hits, st.fired, st.hitby, st.boarded, st.lobs, riders, st.boarded, t);
#endif
    }
}
static void all_aboard(void) {       // the train brings some of the wave: moving targets while it passes, and close once they have jumped
    static const uint8_t AT[] = { 39, 40, 41, 42, 28, 29, 30, 31 }; static const float OFF[] = { -2.2f, 2.4f, 0 }; int c = 1; for (int i = 0; i < CARS; i++) cd[i] = i % 3 == 1;
    for (int k = 0; rides > 0 && k < 8; k++) { Raider *r = fresh(wave >= 2 && runners > 0 && rand() % 3 == 0 ? K_RUNNER : K_RAIDER); if (!r) break; if (r->kind == K_RUNNER) { runners--; togo++; rides--; togo--; } else rides--; r->st = R_RIDE; r->car = c; r->off = OFF[k % 3 == 2 ? 0 : k & 1]; r->goal = AT[(k*3+rand() % 2) & 7]; r->pos = V3(car_x(c)+r->off, 1.25f, TRK); r->wait = 1+frand(); if (k & 1) { c++; if (car_tall(c)) c++; if (c >= CARS) c = 1; } }
}
static void train(float dt) {
    if (!train_on()) { if (rest > 0) return; if (rides > 0 && togo <= 0 && alive() < 3 && train_t > 3) train_t = 3; train_t -= dt; if (train_t < 3 && !horned) { horned = 1; snd_say(S_HORN, .9f); } if (train_t <= 0) { train_dir = rand() & 1 ? 1 : -1; train_x = train_dir > 0 ? -6 : 66; horned = 0; all_aboard(); } return; }
    train_x += train_dir*TSPEED*dt; static float clack; clack -= dt; if (clack <= 0) { clack = .42f; if (car_x(CARS-1)*train_dir < (train_dir > 0 ? 70 : 10)) snd_at(S_CLACK, V3(CLAMPF(pl.pos.x, 4, 56), 6, 12), 1); } if (car_x(CARS-1)*train_dir > (train_dir > 0 ? 68 : 8)) { train_dir = 0; train_t = 24+frand()*10; }
}

// ------------------------------------------------------------------ called by the guns
static vec3 car_drum(int i) { return V3(car_x(i), 1.25f, TRK); }
static void drum_hit(int i) { if (i >= 8) { cd[i-8] = false; explode(vadd(car_drum(i-8), V3(0, .5f, 0)), 5.2f, 400); return; } if (drum[i].t > 0) return; drum[i].t = 1; explode(vadd(drum[i].p, V3(0, .5f, 0)), 5.2f, 400); }
// One bullet: through one body after another. Returns what to show on the sights.
int line_shot(int gun, vec3 o, vec3 d, float wall, int left, float *end) {
    bool big = gun == G_LONGBOW; int best_ = 0; float hitd = wall; uint32_t done = 0; multi = 0; *end = wall; for (; left > 0; left--) {
        float bt = wall; int b = -1, zn = 0, q; float u; for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!up(r) || done >> i & 1) continue; Pose p = pose_of(r); float fat = CLAMPF((vlen(vsub(r->pos, o))-12)*.0035f, 0, .13f)*(big ? 1 : 1.3f); if (pose_ray(&p, fat, o, d, bt, &u, &q)) { bt = u; b = i; zn = q; } }
        for (int i = 0; i < 4; i++) if (gr[i].on && capsule(o, d, gr[i].p, gr[i].p, .30f, &u) && u < bt) { *end = u; points(gr[i].p, 150, COL_GREEN); gr_boom(i, true); return 1; }
        int k = -1; for (int i = 0; i < 16; i++) { if (i == 7 || (i < 7 ? drum[i].t > 0 : !train_on() || !cd[i-8])) continue; vec3 p = i < 7 ? drum[i].p : car_drum(i-8); if (capsule(o, d, vadd(p, V3(0, .3f, 0)), vadd(p, V3(0, .65f, 0)), .42f, &u) && u < bt) { bt = u; k = i; } } if (k >= 0) { *end = bt; drum_hit(k); return best_ ? best_ : 1; }
        if (b < 0) break; done |= 1u << b; if (!best_) hitd = bt; vec3 at = vmad(o, d, bt); fx_blood(at, d, 1.3f); best_ = zn == 2 ? 2 : best_ ? best_ : 1; float g = big ? 130 : 42*(1+.6f*have[U_PISTOL]); hurt(&rd[b], g*(zn == 2 ? 3 : zn ? 1 : .8f), DM_BULLET, zn, vlen(vsub(at, o)), at); if (rd[b].st == R_DEAD) best_ = 3; if (left == 1) *end = bt;
    }
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!up(r) || done >> i & 1) continue; vec3 v = vsub(vadd(r->pos, V3(0, 1.1f, 0)), o); float k = vdot(v, d); if (k > 2 && k < wall+2 && vlen(vmad(v, d, -k)) < 2.2f) r->scare = 1.3f; }
    if (big && have[U_BLAST] && (best_ || wall < 90)) { vec3 p = vmad(o, d, (best_ ? hitd : wall)-.1f); fx_explosion(p); snd_at(S_BOOM, vmad(cam.pos, d, 12), .6f); line_blast(p, 2.2f+.8f*have[U_BLAST], 110); }
    if (big) { st.fired++; st.hitby += best_ > 0; if (!best_ && combo > 0) combo = combo > 4 ? combo-4 : 0; } return best_;
}
void line_blast(vec3 p, float r, float dmg) { for (int i = 0; i < MAXR; i++) { Raider *q = &rd[i]; if (!up(q)) continue; vec3 c = vadd(q->pos, V3(0, .9f, 0)); float d = vlen(vsub(c, p)); if (d < r && clear(vadd(p, V3(0, .4f, 0)), c)) hurt(q, dmg*(1-.6f*d/r), DM_BLAST, 1, 0, c); } for (int i = 0; i < 7; i++) if (drum[i].t <= 0 && vlen(vsub(drum[i].p, p)) < r) drum_hit(i); if (train_on()) for (int i = 0; i < CARS; i++) if (cd[i] && vlen(vsub(car_drum(i), p)) < r) drum_hit(8+i); }

bool line_melee(void) {
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) continue; vec3 v = vsub(r->pos, pl.pos); float d = sqrtf(v.x*v.x+v.z*v.z); if (d > 2.2f || fabsf(v.y) > 1.9f || (v.x*fm_sinf(pl.yaw)+v.z*fm_cosf(pl.yaw))/fmaxf(d, .1f) < .5f) continue; multi = 0; vec3 at = vadd(r->pos, V3(0, 1.3f, 0)); fx_blood(at, cam.f, 1.6f); snd_play(S_STAB, .9f); input_rumble(.8f, .1f); hurt(r, 110, DM_MELEE, 1, 0, at); return true; } return false;
}
bool line_aim(int i, vec3 *p) { if (i >= MAXR) return false; const Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) { p->y = -99; return true; } *p = vadd(r->pos, V3(0, r->st == R_HIDE || (r->st == R_ROOF && r->v < .3f) ? .95f : 1.38f, 0)); return true; }

// ------------------------------------------------------------------ the player's side
static void use(void) {
    my.prompt[0] = 0; if (pl.down || gm.over || (rest > 0 && picked < 0 && wave)) return;
    for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if ((r->st != R_CLIMB || r->pos.y < 5) && r->st != R_OVER) continue; vec3 top_ = V3(LADX[r->ladder], HY, r->ladder < 2 ? 2.8f : 22.5f); if (dist2d(top_, pl.pos) > 1.7f) continue; snprintf(my.prompt, sizeof my.prompt, "A  KICK THEM OFF"); if (in.use_p) { in.reload_p = false; multi = 0; snd_play(S_STAB, .9f); r->pos.z += .5f; drop_(r, DM_MELEE, 1, 0, r->pos); } return; }
    for (int i = 0; i < 4; i++) { if (dist2d(BOX[i], pl.pos) > 1.9f) continue; Slot *s = &wp.slot[0]; if (s->reserve >= 40 && pl.nades >= 2) return; if (box_t[i] > 0) { snprintf(my.prompt, sizeof my.prompt, "EMPTY  %d", (int)box_t[i]+1); return; } snprintf(my.prompt, sizeof my.prompt, "A  TAKE AMMO"); if (in.use_p) { in.reload_p = false; s->reserve = 40; if (pl.nades < 2) pl.nades = 2; box_t[i] = 25; snd_play(S_GRAB, .8f); } return; }
}
#ifdef TEST_SCENE
static void peek(void) {       // looks at one thing from one place (act 14; what: the skill): 0 a climber from above, 1 from along the catwalk, 2 from the far wing, 3 4 5 the roofs through the scope, 6 the upgrades, 7 the whole yard from a corner, 8 9 the tracks while strolling along, without and with the scope
    static const struct { float x, z, tx, ty, tz; int kind; bool aim; } V[] = { {22.2f, 1.6f, 18.9f, 7, 3.9f, K_RUNNER}, {27, 1.6f, 18.9f, 8.2f, 3, K_RUNNER}, {58, 21, 18.9f, 5, 3.5f, K_RUNNER}, {25, 2.4f, 11, 6.4f, 49, K_MARKSMAN, 1}, {25, 2.4f, 34, 5.4f, 49, K_MARKSMAN, 1}, {34, 2.4f, 49, 6.4f, 49, K_MARKSMAN, 1}, {33, 2, 30, 4, 30, 0}, {2, 21, 50, 1, 45, 0}, {34, 2, 28, 0, 32, 0}, {34, 2, 28, 0, 32, 0, 1} };
    memset(&in, 0, sizeof in); int k = line_look; pl.hp = player_maxhp(); pl.pos = V3(V[k].x+(k > 7 ? 1.2f*fm_sinf(t*.5f) : 0), HY, V[k].z); if (k > 6) rest = 9, picked = 0; vec3 v = vsub(V3(V[k].tx, V[k].ty, V[k].tz), vadd(pl.pos, V3(0, 1.62f, 0))); pl.yaw = atan2f(v.x, v.z); pl.pitch = asinf(v.y/vlen(v)); in.aim = V[k].aim; if (rest > 0 && wave) { if (k == 6) { rest = 5; offer[0] = (int)(t/2)*2%NUP; offer[1] = offer[0]+1; picked = -1; } return; } togo = rides = marks = 0; if (k == 6) { for (int i = 0; i < MAXR; i++) rd[i].st = 0; return; }
    if (k < 6 && !alive()) { Raider *r = fresh(V[k].kind); if (r && V[k].kind == K_RUNNER) { r->at = r->to = 51; r->pos = wpos(51); run_to(r, LAD); } else if (r) { r->vent = r->next = k == 3 ? 1 : k == 4 ? 4 : 6; r->pos = behind(r); } }
}
// Somebody to tune the waves with: finds a target, takes a while to bring the sights onto it, shakes, and may or may not mind being aimed at. 0 new to it, 1 average, 2 good.
static void bot(float dt) {
    static const float FIND[] = { 1.5f, .9f, .55f }, SHAKE[] = { .0135f, .0078f, .0045f }, MIND[] = { .35f, .65f, .9f }; static const int STAY[] = { 6, 4, 2 }; static int mark = -1, shots, mag; static float see, ex, ey, hide, spot = 50, goal = 50, mind; static bool ducking; int k = line_bot; memset(&in, 0, sizeof in);
    if (gm.over) return; if (rest > 0 && wave && picked < 0 && rest < 6) { if (frand() < .5f) in.use_p = true; else in.swap_p = true; return; }
    float s = cat_s(pl.pos); int on = 0; float near_ = 1e9f; for (int i = 0; i < MAXR; i++) { if (rd[i].st == R_AIM && rd[i].los && (rd[i].kind != K_MARKSMAN || k == 2)) on++; if (rd[i].st == R_BOARD || rd[i].st == R_STRIKE) near_ = fminf(near_, dist2d(rd[i].pos, pl.pos)); }
    // move on after a few shots, when hurt, or when warned
    static int was; if (on > was) { mind = frand(); if (mind < MIND[k]) { ducking = true; hide = .3f+frand()*.4f; } } was = on; if (pl.hp < 45) { ducking = true; } if (ducking && ((!on && pl.hp > 60) || pl.hp > 85 || hide < -2) && (hide -= dt) < 0) ducking = false; else if (ducking) hide -= dt*.3f;
    if (mag != wp.slot[0].mag) { if (wp.slot[0].mag < mag) shots++; mag = wp.slot[0].mag; } static float idle; idle = mark < 0 ? idle+dt : 0; if (s < goal-1 || s > goal+1) idle = 0; if (shots > STAY[k]+(rand() & 1) || idle > 2.5f) { idle = 0; shots = 0; spot = CLAMPF(s+(frand() < .5f ? -1 : 1)*(10+frand()*16), 4, 95); if (spot < 5 || spot > 94) spot = 50+srand1()*25; }
    static const float COVERS[] = { 16.5f, 10.7f, 4.8f, 28, 35.2f, 42, 49.7f, 57.4f, 64.2f, 71.4f, 82.9f, 88.7f, 94.6f }; if (ducking) { float b = 1e9f; for (int i = 0; i < 13; i++) if (fabsf(COVERS[i]-s) < b) { b = fabsf(COVERS[i]-s); goal = COVERS[i]; } } else { goal = spot; for (int i = 0; i < 13; i++) if (fabsf(goal-COVERS[i]) < 1.9f) goal = COVERS[i]+2.3f; }
    if (wp.slot[0].reserve < 6 && !ducking) { float b = 1e9f; for (int i = 0; i < 4; i++) { float q = i == 0 ? 20 : i == 1 ? 79 : i == 2 ? 2.5f : 97; if (box_t[i] <= 0 && fabsf(q-s) < b) { b = fabsf(q-s); goal = q; } } if (my.prompt[0] == 'A' && frand() < .2f) in.use_p = true; }
    for (int i = 0; i < 4; i++) if (gr[i].on && gr[i].down && dist2d(gr[i].p, pl.pos) < 4.5f && frand() < .3f+.3f*k) goal = CLAMPF(s+(cat_s(gr[i].p) > s ? -7 : 7), 1, 98);
    vec3 w = cat_pos(goal), go_ = V3(0, 0, 0); if (fabsf(goal-s) > .5f) { w = cat_pos(s+CLAMPF(goal-s, -1.5f, 1.5f)); go_ = vsub(w, pl.pos); go_.y = 0; go_ = vmul(go_, 1/fmaxf(vlen(go_), .1f)); }
    if (my.prompt[0] == 'A' && my.prompt[3] == 'K' && frand() < .1f) in.use_p = true;
    bool pist = near_ < 9; if (pist != (wp.cur == 1) && wp.state == WS_READY && frand() < .15f) in.swap_p = true; if (mark < 0 || !rd[mark].st || rd[mark].st == R_DEAD || see > 7 || (pist && rd[mark].st < R_BOARD)) { float b = 1e9f; mark = -1; see = 0; for (int i = 0; i < MAXR; i++) { Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD || !clear(cam.pos, vadd(r->pos, V3(0, 1.3f, 0)))) continue; vec3 v = vsub(r->pos, cam.pos); float q = fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw))*14+vlen(v)*.3f-(r->st == R_AIM ? 9 : 0)-(r->st >= R_CLIMB ? 30 : 0)+frand()*5; if (q < b) { b = q; mark = i; } } }
    float want = pl.yaw, wp_ = pl.pitch; if (mark >= 0 && (!ducking || pist)) { Raider *r = &rd[mark]; vec3 v = vsub(vadd(r->pos, V3(0, r->st == R_HIDE ? .9f : 1.25f, 0)), cam.pos); float d = vlen(v); see += dt; static float et; et -= dt; if (et <= 0) { et = .35f; ex = srand1()*SHAKE[k]*(pist ? 3 : 1); ey = srand1()*SHAKE[k]*(pist ? 3 : 1); } want = atan2f(v.x, v.z)+ex; wp_ = asinf(v.y/d)+ey; in.aim = !pist && fabsf(goal-s) < 1 && see > .25f; bool vis = clear(cam.pos, vmad(cam.pos, v, .97f)); float off = fabsf(wrapa(want-pl.yaw))+fabsf(wp_-pl.pitch); if (see > FIND[k]*(pist ? .5f : 1+d/80) && vis && off < .01f && wp.cool <= 0 && (pist || wp.ads > .95f)) { in.fire_p = frand() < .25f; in.fire = in.fire_p; } if (d < 1.9f) in.melee_p = frand() < .08f; if (!vis && see > 2) mark = -1; }
    static float dbg, lk; static int lastk; if (kills != lastk) { lastk = kills; lk = t; } if (t < lk) lk = t; if (t < dbg-7) dbg = 0; if (t > dbg && t > lk+25) { dbg = t+6; debugf("BOT t=%.0f s=%.1f goal=%.1f spot=%.1f duck=%d mark=%d st=%d see=%.1f off=%.3f ads=%.2f pump=%.2f cur=%d mag=%d/%d ws=%d cool=%.2f sprint=%d\n", t, s, goal, spot, ducking, mark, mark < 0 ? 0 : rd[mark].st, see, fabsf(wrapa(want-pl.yaw))+fabsf(wp_-pl.pitch), wp.ads, wp.pump, wp.cur, wp.slot[wp.cur].mag, wp.slot[wp.cur].reserve, wp.state, wp.cool, pl.sprint); }
    if (wp.slot[wp.cur].mag == 0) in.reload_p = true; float m = (k+2)*1.1f*dt*(wp.ads > .5f ? .6f : 1.6f); pl.yaw = wrapa(pl.yaw+CLAMPF(wrapa(want-pl.yaw), -m, m)); pl.pitch += CLAMPF(wp_-pl.pitch, -m, m); float sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); in.my = CLAMPF(go_.x*sy+go_.z*cy, -1, 1); in.mx = CLAMPF(-go_.x*cy+go_.z*sy, -1, 1); gfx_look();
}
#endif
void line_input(float dt) {
#ifdef TEST_SCENE
    if (line_look >= 0) peek(); else if (line_bot >= 0) bot(dt);
#endif
    (void)dt; if (gm.over) in.fire = in.fire_p = false; if (!gm.over) waves(dt); bool rl = in.reload_p; use(); if (two_pads) in.reload_p = rl;
}
void line_update(float dt) {
    if (pl.hp > player_maxhp()*.95f) full = t;
    t += dt; gun_gap -= dt; recent = fmaxf(0, recent-26*dt); grenades(dt); wp.slot[1].reserve = 80; for (int i = 0; i < 4; i++) { bool e = box_t[i] > 0; box_t[i] -= dt; if (e && box_t[i] <= 0) snd_at(S_DROP, BOX[i], .6f); } train(dt); for (int i = 0; i < MAXR; i++) if (rd[i].st) think(&rd[i], dt);
    if (gm.over) { over_t += dt; if (!over) { over = true; snd_say(S_VOVER, 1); int q = score/10 > 65535 ? 65535 : score/10; best = q > sv.best_line; if (best) sv.best_line = q; if (wave > sv.best_wave) sv.best_wave = wave > 255 ? 255 : wave; sv.kills += pl.kills; sv.heads += pl.heads; save_write();
#ifdef TEST_SCENE
        debugf("LINE over wave=%d t=%.0f score=%d kills=%d heads=%d damage=%.0f they shot %d hit %d, left=%d, last whole %.0fs before\n", wave, t, score, kills, pl.heads, st.dmg, st.shots, st.hits, togo+rides+alive(), t-full); debugf("DEATH"); for (int i = 0; i < 8; i++) { int j = (hn+i) & 7; if (t-hl[j].t < 20) debugf("  %s -%.1fs %.0f ads%.0f hp%.0f", hl[j].kind == 8 ? "grenade" : hl[j].kind == 9 ? "MELEE" : hl[j].kind == K_MARKSMAN ? "marksman" : hl[j].kind == K_HEAVY ? "heavy" : "rifle", t-hl[j].t, hl[j].d, hl[j].ads, hl[j].gap); } debugf(" pistol=%d\n", wp.cur);
#endif
    } }
}

// ------------------------------------------------------------------ drawing
// One look each: raiders blue, grenadiers green, runners a bright red, heavies dark and big, marksmen as grey as the roofs.
static vec3 light_of(const Raider *r) {
    static const vec3 TINT[] = { {{1, 1, 1}}, {{.62f, 1.25f, .55f}}, {{1.2f, .78f, .62f}}, {{.62f, .64f, .66f}}, {{.52f, .48f, .50f}} }; vec3 q = vadd(vmul(node_light(r->pos), .9f), V3(.34f, .36f, .42f)); for (int i = 0; i < 3; i++) q.v[i] *= TINT[r->kind].v[i];
    if (r->flash > 0) q = vadd(q, V3(.4f, .3f, .1f)); if (r->hurt > 0) q = vadd(q, V3(.6f, .1f, .1f)); return q;
}
static bool in_sight(const Raider *r) { vec3 c = vadd(r->pos, V3(0, .9f, 0)), lo = vsub(r->pos, V3(.7f, 0, .7f)), hi = vadd(r->pos, V3(.7f, 1.9f, .7f)); return r->st && world_visible(c, 1.3f) && !world_hidden(lo, hi); }
static Pose ps[MAXR]; static int pi_[MAXR], np;
void line_bodies(void) {
    np = 0; uint8_t sk[MAXR]; vec3 l[MAXR]; for (int i = 0; i < MAXR; i++) if (in_sight(&rd[i])) { const Raider *r = &rd[i]; ps[np] = pose_of(r); sk[np] = r->kind != K_RUNNER && r->kind != K_HEAVY; l[np] = light_of(r); pi_[np++] = i; } poses_draw(ps, sk, l, np);
    for (int j = 0; j < np; j++) { const Raider *r = &rd[pi_[j]]; if (r->st == R_DEAD || on_ladder(r) || vlen(vsub(r->pos, cam.pos))*cam.fov/52 > 17) continue; float R[9]; vec3 g = pose_gun(&ps[j], R); weapon_draw_held(r->kind == K_MARKSMAN ? G_LONGBOW : r->kind == K_HEAVY ? G_HAMMER : r->kind == K_RUNNER ? G_STAG : G_RANGER, false, g, R, 1.15f, l[j]); }
}
void line_draw(void) {
    const float I[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }; for (int i = 0; i < 7; i++) if (drum[i].t <= 0 && world_visible(vadd(drum[i].p, V3(0, .5f, 0)), .7f)) { world_lod = 0; game_prop(train_mesh(0), I, drum[i].p, 2, V3(1.1f, 1, .95f)); }
    if (train_on()) { float R[9]; gfx_rot_y(R, train_dir*PI/2); for (int i = 0; i < CARS; i++) { float x = car_x(i); if (x < -9 || x > 69 || !world_visible(V3(x, 1.5f, TRK), 6)) continue; world_lod = vlen(vsub(V3(x, 1, TRK), cam.pos))*cam.fov/52 > 18 ? 2 : 1; game_prop(train_mesh(1), R, V3(x, -.02f, TRK), 2, V3(1.1f, 1, .92f)); if (car_tall(i)) { float q[9]; memcpy(q, R, sizeof q); game_prop(train_mesh(2), q, V3(x, 0, TRK), 2, V3(1.1f, 1, .92f)); } else if (cd[i]) game_prop(train_mesh(0), I, car_drum(i), 2, V3(1.1f, 1, .95f)); } } world_lod = 0;
    nades_draw(); bool any = false; for (int i = 0; i < 4; i++) if (gr[i].on) { if (!any) { mode_lit(V3(1, 1, 1), V3(0, 0, 0)); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1))); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); any = true; } T3DMat4FP *m = gfx_mat(); float R[9]; gfx_euler(R, gr[i].down ? 0 : gr[i].spin, gr[i].spin*.7f, 0); gfx_trs(m, R, gr[i].p, 2.2f/256); t3d_matrix_push(m); rspq_block_run(m_grenade->blk[0]); t3d_matrix_pop(1); }
}
static void beam(vec3 a, vec3 b, float w, color_t c) { vec3 d = vsub(b, a), e = vsub(a, cam.pos), s = V3(d.y*e.z-d.z*e.y, d.z*e.x-d.x*e.z, d.x*e.y-d.y*e.x); float l = vlen(s); if (l < 1e-4f) return; s = vmul(s, w/l); bb_quad(vadd(a, s), vadd(b, s), vsub(a, s), vsub(b, s), c); }
void line_fx(void) {
    bool any = false; for (int j = 0; j < np; j++) { const Raider *r = &rd[pi_[j]]; if (on_ladder(r) || r->st == R_JUMP || r->st == R_RIDE || (r->st == R_DEAD && (r->t > 4 || r->carried))) continue; vec3 c = vadd(r->pos, V3(0, .025f, 0)); const float s = .5f; if (!any) { bb_begin(SP_SHADOW, BL_WALL); any = true; } bb_quad(vadd(c, V3(-s, 0, s)), vadd(c, V3(s, 0, s)), vadd(c, V3(-s, 0, -s)), vadd(c, V3(s, 0, -s)), RGBA32(0, 0, 0, 130)); } if (any) bb_end();
    any = false; for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (r->st != R_AIM || gm.over) continue; if (!any) { bb_begin(SP_TRACER, BL_ADD); any = true; } float k = CLAMPF(r->t/windup(r), 0, 1); if (r->kind == K_MARKSMAN) { k = (k-.6f)/.4f; if (k <= 0) continue; } vec3 m = muzzle(r), e = vmad(m, vsub(r->lock, m), .985f); beam(m, e, .012f+.022f*k, RGBA32(255, 40+(int)(60*k), 30, 90+(int)(150*k))); } if (any) bb_end();
    any = false; for (int i = 0; i < MAXR; i++) { const Raider *r = &rd[i]; if (!r->st || r->st == R_DEAD) continue; float d = vlen(vsub(r->pos, cam.pos)), k = r->st == R_AIM ? CLAMPF(r->t/windup(r), 0, 1) : 0, s = 0; vec3 m = muzzle(r); color_t c = RGBA32(255, 70, 40, 230);
        if (r->flash > 0) { s = .9f; c = RGBA32(255, 226, 170, 255); } else if (k > 0 && r->kind == K_MARKSMAN) { float q = fm_sinf(t*9+r->phase); q = q > 0 ? q*q*q : 0; s = (.10f+d*.0075f)*(.35f+.9f*q); c = RGBA32(255, 250, 226, 110+(int)(140*q)); m = vadd(r->pos, V3(fm_sinf(r->yaw)*.35f, 1.5f, fm_cosf(r->yaw)*.35f)); } else if (k > 0) s = (.16f+d*.006f)*(.6f+.8f*k);       // a marksman gives away no more than the sun on the lens, and the laser only at the very end
        if (s <= 0 || !world_visible(r->pos, 2)) continue; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(m, s, s, 0, c); }
    for (int i = 0; i < 4; i++) if (gr[i].on) { bool lit = !gr[i].down || ((int)(gr[i].t*10) & 1); if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } float d = vlen(vsub(gr[i].p, cam.pos)), s = gr[i].down ? .8f : .35f+d*.012f; if (lit) bb_draw(gr[i].p, s, s, 0, RGBA32(255, 90, 40, 255)); }
    for (int i = 0; i < 4; i++) if (box_t[i] <= 0 && wp.slot[0].reserve < 12 && world_visible(BOX[i], 1)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(vadd(BOX[i], V3(0, .9f, i < 2 ? -.3f : .3f)), .7f, .5f, 0, RGBA32(120, 255, 120, 120+(int)(50*fm_sinf(t*4)))); } if (any) bb_end();
}
void line_hud(void) {
    if (over && over_t > 1.6f) return; float k = sv.wide ? 1 : 4/3.f, bx = SAFEX+2, by = SCRH-SAFEY-3, rx = SCRW-SAFEX-2, cx = 160;
    txt(F_BIG, RGBA32(224, 44, 28, 255), 0, bx, by, "%d", wave ? wave : 1); float px = bx+(wave > 9 ? 40 : 23)*k; txt(F_MED, COL_YEL, 0, px, by, "%d", score); if (mult() > 1) txt(F_MED, COL_CYAN, 0, px, by-17, "X%d", mult());
    hud_gun(rx, by); hud_flush(); hud_2d();
    { float h = CLAMPF(pl.hp/player_maxhp(), 0, 1); if (h < .99f && !gm.over) { fill(bx, by+4, bx+72*k, by+8, RGBA32(40, 14, 12, 255)); fill(bx+1, by+5, bx+1+70*k*h, by+7, h < .4f ? COL_RED : COL_GREEN); } }
    if (rest > 0 && wave && !gm.over) {
        const char *b[2] = { two_pads ? "LA" : "A", two_pads ? "RA" : "B" }; if (picked < 0) for (int i = 0; i < 2; i++) { float y = 102+i*36; fill(56, y, 264, y+33, RGBA32(12, 10, 16, 200)); txt(F_MED, COL_YEL, 0, 64, y+22, "%s", b[i]); txt(F_SMALL, COL_WHITE, 0, 98, y+14, "%s", UP[offer[i]].name); txt(F_SMALL, COL_GREY, 0, 98, y+27, "%s", UP[offer[i]].what); }
    } else if (my.prompt[0] && !gm.over) { const char *p = my.prompt; if (two_pads && !strncmp(p, "A  ", 3)) txt(F_SMALL, COL_WHITE, 1, cx, 166, "LA%s", p+1); else txt(F_SMALL, COL_WHITE, 1, cx, 166, "%s", p); } else if (!gm.over) hud_low(cx, 166);
    score_pops_draw(); if (my.ban_t > 0 && (my.ban_t > .5f || frame_no & 1)) txt(F_MED, my.ban_c, 1, cx, 58, "%s", my.ban);
}
static void results(void) {
    hud_flush(); hud_2d(); fill(sv.wide ? 60 : 40, 34, sv.wide ? 260 : 280, 212, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_RED, 1, 160, 55, "WAVE %d GOT YOU", wave); txt(F_BIG, COL_YEL, 1, 160, 86, "%d", score); if (best) txt(F_SMALL, COL_GREEN, 1, 160, 103, "NEW BEST"); else txt(F_SMALL, COL_GREY, 1, 160, 103, "BEST %d   WAVE %d", sv.best_line*10, sv.best_wave);
    const char *L[] = { "KILLS", "HEADSHOTS", "LONGEST SHOT", "SHOT OFF THE TRAIN", "BEST STREAK" }; int v[] = { kills, pl.heads, longest, riders, top }; for (int i = 0; i < 5; i++) { txt(F_SMALL, COL_GREY, 0, 84, 122+i*13, "%s", L[i]); txt(F_SMALL, COL_WHITE, 2, 236, 122+i*13, i == 2 ? "%d M" : "%d", v[i]); } if (over_t > 2.2f) txt(F_SMALL, COL_YEL, 1, 160, 201, "A  AGAIN     B  MENU");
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
    wave = togo = runners = gunners = heavies = marks = rides = riders = total = score = combo = top = kills = longest = multi = 0; memset(gr, 0, sizeof gr); memset(cd, 0, sizeof cd); seen = vadd(pl.pos, V3(0, 1.25f, 0)); camp_at = pl.pos; camp = unseen = 0; lob_t = 4; picked = 0; t = over_t = gun_gap = recent = 0; rest = 2.5f; over = best = false; train_dir = horned = 0; train_t = 34;
#ifdef TEST_SCENE
    if (line_wave > 1) { wave = line_wave-1; rest = .5f; }
#endif
}
void line_bench(void) {       // wave 9 with most of them in the yard already
    line_begin(); wave = 9; rest = 0; total = 40; togo = 20; spawn_t = 99; picked = 0; for (int i = 0; i < 10; i++) { Raider *r = fresh(i == 9 ? K_HEAVY : K_RAIDER); if (r) { run_to(r, i == 9 ? 30 : COV+i*2); r->pos = wpos(r->goal); r->at = r->to = r->goal; } }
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
    if (act == 14) { line_look = skill; line_bot = -1; }
    if (act != 12) { line_run(); return; }
    for (int n = 0; ; n++) { srand(n*77+skill+from*1000); line_begin(); for (int f = 0; ; f++) { game_update(1/25.f); cam.pos = vadd(pl.pos, V3(0, 1.62f, 0)); if (f % 50 == 0) { gfx_begin(); gfx_camera(); world_see(); gfx_end(); snd_update(); } if ((over && over_t > .5f) || t > 1500) break; } }
}
#endif
