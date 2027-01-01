// One against one: shields that come back, guns lying about the station, a motion tracker, and a computer opponent for whoever is alone.
#include "game.h"
enum { ST_CLASSIC, ST_SNIPERS, ST_HEADS, ST_DIP, ST_LADDER, NSTYLE }; enum { AR_ROUND, AR_HILL, AR_STATION, AR_INSIDE, NARENA };
static const char *STYLE[] = { "CLASSIC", "SNIPERS", "HEADHUNTER", "LUCKY DIP", "GUN LADDER" }, *ARENA[] = { "ROUNDHOUSE", "SIGNAL HILL", "STATION", "INSIDE STATION" }, *FOE[] = { "PLAYER 2", "EASY BOT", "NORMAL BOT", "HARD BOT" };
static const char *ABOUT[] = { "SHIELDS AND GUNS TO FIND", "LONGBOW RIFLES  SCOPES GLINT", "NO SHIELDS  ONE HEADSHOT KILLS", "A RANDOM BIG GUN EVERY LIFE", "EVERY KILL BRINGS THE NEXT GUN" };
static const int GOAL[] = { 5, 10, 15, 25 }; static int style, arena, goal = 1, foe;
// Damage to somebody with 100 of shield over 100 of health, and the spare ammunition that comes with a gun.
static const float DMG[NGUN] = { 25, 67, 15, 18, 22, 45, 20, 26, 150, 20, 75, 0 }; static const int SPARE[NGUN] = { 24, 18, 96, 21, 14, 40, 90, 60, 5, 100, 10, 6 };
static const int LADDER[] = { G_WASP, G_HALBERD, G_STAG, G_VOLK, G_RANGER, G_HAMMER, G_BRUTE, G_STORM, G_THUMPER, G_VIPER, G_LONGBOW, G_KESTREL }, DIP[] = { G_STAG, G_BRUTE, G_HAMMER, G_THUMPER, G_LONGBOW, G_STORM, G_VOLK };
#define NLADDER ARRAY_LEN(LADDER)
typedef struct { float sh, over, hit_t, flare, noise; int kills, deaths, streak, best, shots, hits, heads, rung, last; bool broke, fresh; } Man; static Man mn[2];
enum { IT_GUN, IT_SHIELD, IT_NADES };
typedef struct { int kind, gun; float x, y, z, every; } Place;
static const Place PLACES[][16] = { {
    { IT_GUN, G_THUMPER, 15, 3.2f, 13, 50 }, { IT_SHIELD, 0, 15, -2.4f, 13, 50 }, { IT_GUN, G_STORM, 3.5f, -2.4f, 12.8f, 50 }, { IT_GUN, G_HAMMER, 26.5f, -2.4f, 13.2f, 50 }, { IT_GUN, G_LONGBOW, 15, 3.2f, 2.7f, 50 }, { IT_GUN, G_VOLK, 15, 3.2f, 23.3f, 30 },
    { IT_GUN, G_STAG, 15, 0, 2.6f, 25 }, { IT_GUN, G_BRUTE, 15, 0, 23.4f, 25 }, { IT_GUN, G_WASP, 9, 0, 13, 20 }, { IT_GUN, G_VIPER, 21, 0, 13, 20 }, { IT_GUN, G_RANGER, 1.2f, 3.2f, 1.5f, 25 }, { IT_GUN, G_RANGER, 28.8f, 3.2f, 24.5f, 25 },
    { IT_NADES, 0, 1.2f, 0, 1.5f, 25 }, { IT_NADES, 0, 28.8f, 0, 24.5f, 25 }, { IT_NADES, 0, 28.8f, 3.2f, 1.5f, 25 }, { IT_NADES, 0, 1.2f, 3.2f, 24.5f, 25 } }, {
    { IT_GUN, G_LONGBOW, 4.5f, 4.4f, 17, 35 }, { IT_GUN, G_LONGBOW, 55.5f, 4.4f, 7, 35 }, { IT_SHIELD, 0, 30, 4.4f, 12, 50 }, { IT_GUN, G_THUMPER, 30, 0, 12, 60 }, { IT_GUN, G_RANGER, 4, 2.2f, 2.5f, 25 }, { IT_GUN, G_RANGER, 56, 2.2f, 21.5f, 25 },
    { IT_GUN, G_BRUTE, 30, -2, 3, 25 }, { IT_GUN, G_STAG, 30, -2, 21, 25 }, { IT_GUN, G_VIPER, 15, 0, 11.7f, 20 }, { IT_GUN, G_VIPER, 45, 0, 12.3f, 20 }, { IT_GUN, G_VOLK, 27.5f, 0, 6.5f, 30 }, { IT_GUN, G_VOLK, 32.5f, 0, 17.5f, 30 },
    { IT_NADES, 0, 18, -2, 3, 25 }, { IT_NADES, 0, 42, -2, 21, 25 }, { IT_NADES, 0, 1.5f, 0, 22.5f, 25 }, { IT_NADES, 0, 58.5f, 0, 1.5f, 25 } }, {
    { IT_GUN, G_WASP, 9.5f, 0, 2.2f, 20 }, { IT_GUN, G_RANGER, 12.5f, 4, 12, 25 }, { IT_GUN, G_STAG, 31.5f, 0, 2.5f, 25 }, { IT_GUN, G_VOLK, 30.5f, 0, 23.5f, 30 }, { IT_GUN, G_BRUTE, 17.5f, 0, 11.5f, 30 }, { IT_GUN, G_VIPER, 25.5f, 4, 8.5f, 25 },
    { IT_GUN, G_THUMPER, 2, 0, 23.5f, 60 }, { IT_GUN, G_LONGBOW, 32, 4, 2, 50 }, { IT_SHIELD, 0, 16, 0, 20, 60 }, { IT_NADES, 0, 3, 0, 9, 25 }, { IT_NADES, 0, 32, 0, 11.5f, 25 },
    { IT_GUN, G_HAMMER, 46, 0, 8.5f, 50 }, { IT_GUN, G_STORM, 53, 0, -9, 60 }, { IT_GUN, G_HALBERD, 38, 0, -3, 20 }, { IT_NADES, 0, 52, 0, 22, 25 }, { IT_SHIELD, 0, 50, 0, -2, 60 } },
};
#define PLACE PLACES[arena < 2 ? arena : 2]
#define NPLACE 16
typedef struct { int kind, gun, mag, spare; vec3 p; float t, life; bool on; } Item; static Item it[NPLACE+2];       // the last two: what each player dropped
int duel_auto; static int winner, lead; static bool first;
static const float SHIELD = 100;
bool duel_bot(void) { return gm.duel && foe; }
static bool allowed(int cell) { return cell >= 0 && (arena < AR_STATION ? cell == 0 : cell < FIRST_EXT) && (arena < AR_INSIDE || cell == C_HALL || cell == C_CAFE || cell == C_OFFICE || cell == C_PLATFORM); }
static vec3 nodep(int n) { return V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); }
static bool clear(vec3 a, vec3 b) { vec3 v = vsub(b, a), n; float l = vlen(v); return l < .1f || raycast(a, vmul(v, 1/l), l, &n) > l-.3f; }
static int target(void) { return style == ST_LADDER ? (int)NLADDER : GOAL[goal]; }
static void tell(int i, const char *s, color_t c) { Mine *m = mine(i); snprintf(m->ban, sizeof m->ban, "%s", s); m->ban_c = c; m->ban_t = 2.2f; }

// ------------------------------------------------------------------ lives
static Slot loaded(int g) { return (Slot){ g, GUNS[g].mag, SPARE[g], false }; }
static void arm(void) {
    memset(&wp, 0, sizeof wp); wp.state = WS_RAISE; wp.dur = .45f; wp.slot[1].gun = -1; pl.nades = style == ST_LADDER ? 0 : 2;
    switch (style) {
    case ST_CLASSIC: wp.slot[0] = loaded(G_HALBERD); wp.slot[1] = loaded(G_KESTREL); break;
    case ST_SNIPERS: wp.slot[0] = loaded(G_LONGBOW); wp.slot[0].reserve = 15; wp.slot[1] = loaded(G_KESTREL); break;
    case ST_HEADS: wp.slot[0] = loaded(G_RANGER); wp.slot[1] = loaded(G_VIPER); break;
    case ST_DIP: wp.slot[0] = loaded(DIP[rand() % ARRAY_LEN(DIP)]); wp.slot[0].reserve *= 2; wp.slot[1] = loaded(G_KESTREL); break;
    case ST_LADDER: wp.slot[0] = loaded(LADDER[mn[me].rung]); wp.slot[0].reserve *= 3; break;
    }
}
static void spawn(void) {       // somewhere the other one cannot see and is not close to
    const Player *e = plr(!me); const float far_ = arena == AR_HILL ? 30 : 16; int best = -1; float bc = 1e9f; vec3 eye = V3(0, 1.5f, 0);
    for (int k = 0; k < 400 && (k < 60 || best < 0); k++) {
        int n = rand() % nnode; if (!allowed(node[n].cell)) continue; vec3 p = nodep(n); float d = dist2d(p, e->pos), c = (d < far_ ? (far_-d)*4 : (d-far_)*.4f)+dist2d(p, pl.pos)*-.1f+frand()*4; if (node[n].cell == e->cell) c += 12;
        if (c < bc && floor_at(p.x, p.y+.1f, p.z) < p.y+.2f) { if (!e->down && clear(vadd(p, eye), vadd(e->pos, eye))) c += 30; if (c < bc) { bc = c; best = n; } }
    }
    Player q = pl; player_reset(); pl.kills = q.kills; pl.heads = q.heads; pl.points = 0; if (best >= 0) pl.pos = nodep(best); pl.revive_t = 1.2f; float far = -1; vec3 n; for (int k = 0; k < 8; k++) { float a = k*PI/4, t = raycast(vadd(pl.pos, eye), V3(fm_sinf(a), 0, fm_cosf(a)), 30, &n); if (t > far) { far = t; pl.yaw = wrapa(a); } }
    Man *m = &mn[me]; m->sh = style == ST_HEADS ? 0 : SHIELD; m->over = 0; m->hit_t = 9; m->flare = 0; m->broke = false; cam.roll = 0; my.out = false; arm();
}
static void say(int id) { snd_say(id, 1); }
static void leads(void) { int l = mn[0].kills > mn[1].kills ? 1 : mn[1].kills > mn[0].kills ? 2 : 0; if (l != lead && mn[0].kills+mn[1].kills > 1) for (int i = 0; i < 2; i++) { Mine *m = mine(i); if (m->ban_t < 1.9f) tell(i, !l ? "TIED" : l == i+1 ? "YOU TAKE THE LEAD" : "YOU LOST THE LEAD", l == i+1 ? COL_GREEN : COL_YEL); } lead = l; }
static void kill(int v, int a, int how, int zone, bool back, float far) {
    int was = me; ply(v); Man *m = &mn[v], *k = &mn[a]; vec3 at = pl.pos; pl.down = true; pl.dead_t = 0; pl.hp = 0; pl.sprint = false; my.last = my.rise = false; m->deaths++; m->streak = 0; m->sh = 0; snd_at(S_DIE0+(rand() & 1), at, .9f); fx_splat(vadd(at, V3(0, .01f, 0)), V3(0, 1, 0), .7f, RGBA32(112, 14, 10, 230)); input_rumble(1, .5f);
    if (style != ST_LADDER && wp.slot[wp.cur].gun >= 0) { Slot *s = &wp.slot[wp.cur]; if (s->mag+s->reserve > 0) it[NPLACE+v] = (Item){ IT_GUN, s->gun, s->mag, s->reserve, at, 0, 18, true }; }
    wp.ads = wp.flash = 0; char b[40];
    if (a == v) { if (k->kills > 0) k->kills--; if (k->rung > 0) k->rung--; tell(v, "YOUR OWN FAULT", COL_RED); snprintf(b, sizeof b, v && foe ? "THE BOT DID IT ALONE" : "PLAYER %d DID IT ALONE", v+1); tell(!v, b, COL_WHITE); ply(was); leads(); return; }
    ply(a); k->kills++; k->streak++; if (k->streak > k->best) k->best = k->streak; pl.kills++; if (zone == 2) { k->heads++; pl.heads++; } input_rumble(.6f, .15f); hud_popup(1); snd_play(S_HEAD, .6f);
    int others = k->kills; bool point = others == target()-1 && mn[v].kills < target();
    snprintf(b, sizeof b, "%s", first ? "FIRST BLOOD" : back ? "FROM BEHIND" : how == DM_MELEE ? "BEATEN DOWN" : zone == 2 && far > 22 ? "LONG SHOT" : zone == 2 ? "HEADSHOT" : how == DM_BLAST ? "BLOWN UP" : k->streak == 3 ? "THREE IN A ROW" : k->streak == 5 ? "FIVE IN A ROW" : k->streak == 10 ? "UNSTOPPABLE" : k->last > 1 ? "REVENGE" : pl.hp < 25 && !pl.down ? "CLOSE CALL" : ""); if (!b[0]) snprintf(b, sizeof b, v && foe ? "YOU GOT THE BOT" : "YOU GOT PLAYER %d", v+1); tell(a, b, COL_YEL); k->last = 0; mn[v].last++;
    if (style == ST_LADDER) { if (how == DM_MELEE && mn[v].rung > 0) { mn[v].rung--; if (mn[v].kills > 0) mn[v].kills--; } k->rung = k->kills; if (k->rung < (int)NLADDER && !pl.down) arm(); }
    if (k->kills >= target()) { gm.over = true; gm.over_t = 0; winner = a; tell(a, "YOU WIN", COL_GREEN); tell(v, "YOU LOSE", COL_RED); snd_music(-1); say(a ? S_VBLUE : S_VRED); ply(was); return; }
    if (first) { first = false; say(S_VFIRST); } else if (k->streak == 5) say(S_VSPREE); else if (point) { say(S_VPOINT); tell(v, "MATCH POINT AGAINST YOU", COL_RED); } ply(was); leads();
}
static bool hurt(int v, float d, int zone, int how, vec3 from, bool back) {       // by the current player; true: that killed them
    Player *p = plr(v); Man *m = &mn[v]; if (p->down || p->revive_t > 0 || gm.over || d <= 0) return false; int a = me, g = wp.slot[wp.cur].gun; bool sure = back; float far = vlen(vsub(p->pos, pl.pos));
    if (how == DM_BULLET && zone == 2) { bool fine = g == G_KESTREL || g == G_VIPER || g == G_RANGER || g == G_LONGBOW; if (g == G_LONGBOW || (fine && m->sh <= 0)) sure = true; else if (m->sh <= 0) d *= 1.5f; }
    if (style == ST_HEADS && how == DM_BULLET && zone != 2) d *= .8f; m->hit_t = 0; ply(v); vec3 c = vadd(pl.pos, V3(0, 1.2f, 0));
    if (m->sh > 0 && !sure) { m->sh -= d; m->flare = 1; d = 0; if (m->sh <= 0) { d = how == DM_BULLET ? 0 : -m->sh; m->sh = 0; m->broke = true; snd_at(S_SHBREAK, pl.pos, 1); fx_spark(c, 12, RGBA32(120, 200, 255, 255)); } else if (how != DM_BULLET || frame_no & 1) snd_at(S_SHHIT, pl.pos, .5f); }
    vec3 w = vsub(from, pl.pos); pl.hitdir = wrapa(atan2f(w.x, w.z)-pl.yaw); pl.hit_t = 1; pl.hurt_t = 0; pl.shake = fmaxf(pl.shake, .3f); input_rumble(.7f, .12f);
    if (sure) d = 1e4f; if (d > 0) { pl.hp -= d; pl.vig = 1; snd_play(S_HURT0+(rand() & 1), .7f); } bool dead = pl.hp <= 0; ply(a); if (dead) kill(v, a, how, zone, back, far); return dead;
}

// ------------------------------------------------------------------ called by the guns
bool duel_ray(int shooter, vec3 o, vec3 d, float maxt, float *t, int *zone) { return !plr(!shooter)->down && duo_ray(!shooter, o, d, maxt, t, zone); }
void duel_fired(void) { mn[me].shots++; mn[me].fresh = true; mn[me].noise = .8f; pl.revive_t = 0; }
int duel_hit(int gun, int zone, vec3 at, vec3 d, float t) {
    bool sh = mn[!me].sh > 0; float k = GUNS[gun].pellets > 1 ? CLAMPF(1.2f-t/15, .1f, 1.f) : 1; if (sh) fx_spark(at, 2, RGBA32(120, 190, 255, 255)); else { fx_blood(at, d, .8f); snd_at(S_HIT, at, .5f); } if (mn[me].fresh) { mn[me].hits++; mn[me].fresh = false; }
    return hurt(!me, DMG[gun]*k*(zone ? 1 : .8f), zone, DM_BULLET, pl.pos, false) ? 3 : sh ? 1 : zone == 2 ? 2 : 1;
}
bool duel_arc(vec3 from, float wall) {
    const Player *e = plr(!me); vec3 c = vadd(e->pos, V3(0, 1.1f, 0)), v = vsub(c, cam.pos); float q = vlen(v); if (e->down || q > wall+.6f || vdot(v, cam.f)/fmaxf(q, .01f) < .975f-.10f/(q+.8f)) return false;
    fx_arc(from, c); fx_spark(c, 4, RGBA32(150, 230, 255, 255)); mn[me].hits++; hud_marker(hurt(!me, DMG[G_STORM], 1, DM_ARC, pl.pos, false) ? 3 : 1); snd_play(S_MARKER, .5f); return true;
}
bool duel_melee(void) {
    const Player *e = plr(!me); vec3 v = vsub(e->pos, pl.pos); float d = sqrtf(v.x*v.x+v.z*v.z), q = fmaxf(d, .1f); if (e->down || d > 2.3f || fabsf(v.y) > 1.4f || (v.x*fm_sinf(pl.yaw)+v.z*fm_cosf(pl.yaw))/q < .7f || !clear(cam.pos, vadd(e->pos, V3(0, 1.3f, 0)))) return false;
    bool back = (v.x*fm_sinf(e->yaw)+v.z*fm_cosf(e->yaw))/q > .55f; fx_blood(vadd(e->pos, V3(0, 1.3f, 0)), cam.f, 1.2f); snd_at(S_STAB, e->pos, .9f); hud_marker(hurt(!me, 105, 1, DM_MELEE, pl.pos, back) ? 3 : 1); input_rumble(.8f, .1f); return true;
}
void duel_blast(vec3 p, float r, float dmg) {
    (void)dmg; int a = me; float base = r > 4 ? 200 : 170; for (int i = 0; i < 2; i++) {
        vec3 c = vadd(plr(i)->pos, V3(0, 1, 0)); float q = vlen(vsub(c, p)); if (i != a && q < 12) { ply(i); pl.shake = fmaxf(pl.shake, 1.2f*(1-q/12)); input_rumble(1, .3f); ply(a); } if (q > r || (q > .9f && !clear(p, c) && !clear(p, vadd(c, V3(0, .6f, 0))))) continue;
        bool k = hurt(i, base*(1-.75f*q/r)*(i == a ? .6f : 1), 1, DM_BLAST, p, false); if (i != a) { hud_marker(k ? 3 : 1); snd_play(S_MARKER, .5f); }
    }
}
bool duel_aim(vec3 *p) { const Player *e = plr(!me); if (!gm.duel || e->down || (me && foe)) return false; *p = vadd(e->pos, V3(0, 1.25f, 0)); return true; }
float duel_flare(int i) { return gm.duel ? mn[i].flare : 0; }

// ------------------------------------------------------------------ things to pick up
static void items(float dt) {
    my.prompt[0] = 0; if (pl.down) return; Man *m = &mn[me];
    for (int i = 0; i < ARRAY_LEN(it); i++) {
        Item *q = &it[i]; if (!q->on || dist2d(q->p, pl.pos) > 1.15f || fabsf(q->p.y-pl.pos.y) > 1.2f) continue; bool took = false;
        if (q->kind == IT_SHIELD) { if (m->sh < SHIELD*1.5f) { took = true; m->sh = SHIELD*2; m->over = 12; hud_banner("DOUBLE SHIELD", COL_CYAN); snd_play(S_SHUP, .9f); } }
        else if (q->kind == IT_NADES) { if (pl.nades < 4) { took = true; pl.nades = pl.nades+2 > 4 ? 4 : pl.nades+2; snd_play(S_GRAB, .5f); } }
        else {
            Slot *s = wp.slot[0].gun == q->gun ? &wp.slot[0] : wp.slot[1].gun == q->gun ? &wp.slot[1] : NULL;
            if (s) { int most = SPARE[q->gun]*2, n = q->mag+q->spare; if (s->reserve < most) { s->reserve = s->reserve+n > most ? most : s->reserve+n; took = true; snd_play(S_MAGIN, .7f); } }
            else { snprintf(my.prompt, sizeof my.prompt, "A  TAKE %s", GUNS[q->gun].name); if (in.use_p && (wp.state == WS_READY || wp.state == WS_RELOAD)) {
                in.reload_p = in.use_p = false; Slot n = { q->gun, q->mag, q->spare, false }, old = wp.slot[wp.cur]; if (wp.slot[1].gun < 0) { wp.slot[1] = n; wp.cur = 1; old.gun = -1; } else wp.slot[wp.cur] = n; wp.state = WS_RAISE; wp.t = 0; wp.dur = .4f; wp.pump = 0; snd_play(S_BOLT, .8f); took = true;
                if (old.gun >= 0 && old.mag+old.reserve > 0) { if (i >= (int)NPLACE) { *q = (Item){ IT_GUN, old.gun, old.mag, old.reserve, q->p, 0, 18, true }; took = false; } else it[NPLACE+me] = (Item){ IT_GUN, old.gun, old.mag, old.reserve, vadd(pl.pos, V3(-fm_sinf(pl.yaw)*1.3f, 0, -fm_cosf(pl.yaw)*1.3f)), 0, 18, true }; } } }
        }
        if (took) { q->on = false; if (i < (int)NPLACE) q->t = PLACE[i].every; }
    } (void)dt;
}
static void items_step(float dt) {
    for (int i = 0; i < ARRAY_LEN(it); i++) { Item *q = &it[i]; if (i >= (int)NPLACE) { if (q->on && (q->life -= dt) <= 0) q->on = false; continue; } if (q->on || q->t <= 0) continue; q->t -= dt; if (q->t <= 0) { q->on = true; snd_at(S_DROP, q->p, .6f); } }
}
static bool near_view(const Item *q) { return q->on && vlen(vsub(q->p, cam.pos)) < 32*52/cam.fov && world_visible(vadd(q->p, V3(0, .7f, 0)), .7f) && !world_hidden(V3(q->p.x-.6f, q->p.y, q->p.z-.6f), V3(q->p.x+.6f, q->p.y+1.2f, q->p.z+.6f)); }
void duel_draw(void) { for (int i = 0; i < ARRAY_LEN(it); i++) if (it[i].kind == IT_GUN && near_view(&it[i])) { if (it[i].life > 0 && it[i].life < 4 && frame_no & 4) continue; weapon_draw_world(it[i].gun, vadd(it[i].p, V3(0, i < (int)NPLACE ? .75f+.05f*fm_sinf(gm.time*2+i) : .25f, 0)), i < (int)NPLACE ? gm.time*1.4f+i : i, 1.3f, false); } }
void duel_draw_fx(void) {
    bool any = false; for (int i = 0; i < ARRAY_LEN(it); i++) if (near_view(&it[i])) { const Item *q = &it[i]; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bool big = q->kind == IT_SHIELD; bb_draw(vadd(q->p, V3(0, .75f, 0)), big ? 1.1f : .8f, big ? 1.1f : .5f, 0, big ? RGBA32(70, 170, 255, 200) : q->kind ? RGBA32(120, 255, 120, 110) : i < (int)NPLACE && PLACE[i].every > 45 ? RGBA32(255, 120, 60, 130) : RGBA32(255, 220, 130, 70)); }
    const Player *e = plr(!me); const Weapon *w = &other[!me].wp; if (!e->down && w->ads > .9f && w->slot[w->cur].gun >= 0 && gun_scope(w->slot[w->cur].gun)) {
        vec3 h = vadd(e->pos, V3(0, 1.62f, 0)), v = vsub(cam.pos, h); float d = vlen(v), k = (v.x*fm_sinf(e->yaw)+v.z*fm_cosf(e->yaw))/fmaxf(d, 1); if (d > 8 && k > .94f && clear(cam.pos, h)) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } float s = (.25f+d*.012f)*(.8f+.2f*fm_sinf(gm.time*13)); bb_draw(vmad(h, v, .6f/d), s, s, 0, RGBA32(255, 246, 214, 255)); } }
    for (int i = 0; i < 2; i++) if (mn[i].flare > 0 && i != me && !plr(i)->down) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } bb_draw(vadd(plr(i)->pos, V3(0, 1.05f, 0)), .95f, 1.35f, 0, RGBA32(90, 170, 255, (int)(170*mn[i].flare))); } if (any) bb_end();
    any = false; for (int i = 0; i < ARRAY_LEN(it); i++) if (it[i].kind != IT_GUN && near_view(&it[i])) { if (!any) { bb_begin(SP_ICONS, BL_ALPHA); any = true; } int k = it[i].kind == IT_SHIELD ? 0 : 10; bb_uv(k % 8*16, k/8*16, k % 8*16+15.5f, k/8*16+15.5f); float w = fabsf(fm_cosf(gm.time*2.5f+i)*.32f); bb_draw(vadd(it[i].p, V3(0, .75f+.06f*fm_sinf(gm.time*3+i), 0)), w < .05f ? .05f : w, .32f, 0, k ? RGBA32(214, 240, 190, 255) : RGBA32(210, 236, 255, 255)); } if (any) bb_end();
}

// ------------------------------------------------------------------ the computer's player: sees, turns and aims at a human pace
typedef struct { float see, lost, side, side_t, goal_t, ex, ey, err_t, burst, stuck; vec3 goal, last, way; bool ok; } Brain; static Brain br[2];
static void bot(float dt, int skill) {
    static const float REACT[] = { .75f, .42f, .22f }, TURN[] = { 3.0f, 5.0f, 8.0f }, ERR[] = { .115f, .062f, .030f }; int k = skill-1; Brain *b = &br[me]; const Player *e = plr(!me); memset(&in, 0, sizeof in); if (pl.down || gm.over) { in.fire_p = pl.dead_t > 2; return; }
    vec3 c = vadd(e->pos, V3(0, 1.28f, 0)), v = vsub(vmad(c, e->vel, .06f), cam.pos); float d = vlen(v), yaw = atan2f(v.x, v.z), pitch = asinf(CLAMPF(v.y/fmaxf(d, .1f), -1.f, 1.f)); bool los = !e->down && d < 62 && (fabsf(wrapa(yaw-pl.yaw)) < 1.3f || b->see > 0 || pl.hurt_t < 1 || (d < 9 && mn[!me].noise > 0)) && clear(cam.pos, c);
    if (los) { b->see += dt; b->lost = 0; } else { b->lost += dt; if (b->lost > .8f) b->see = 0; } Slot *s = &wp.slot[wp.cur]; const GunSpec *g = &GUNS[s->gun]; if (s->mag+s->reserve == 0) s->reserve = g->mag; float want = pl.yaw, wp_ = 0; vec3 go = V3(0, 0, 0);
    b->err_t -= dt; if (b->err_t <= 0) { b->err_t = .25f+frand()*.35f; b->ex = srand1()*ERR[k]; b->ey = srand1()*ERR[k]*.6f; } b->side_t -= dt; if (b->side_t <= 0) { b->side_t = .5f+frand()*1.1f; b->side = frand() < .2f ? 0 : frand() < .5f ? -1 : 1; }
    if (los && b->see > REACT[k]) {
        want = yaw+b->ex; wp_ = pitch+b->ey-(s->gun == G_THUMPER ? .03f : 0); float off = fabsf(wrapa(yaw-pl.yaw)), near = g->pellets > 1 ? 5 : s->gun == G_LONGBOW ? 18 : 10, f = d > near+3 ? 1 : d < near*.6f ? -.7f : 0; go = V3(v.x/d*f-v.z/d*b->side, 0, v.z/d*f+v.x/d*b->side);
        in.aim = d > 9; if (off < .05f+.5f/d && (g->pellets < 2 || d < 14)) { b->burst += dt; bool hold = fmodf(b->burst, .9f) < .62f; in.fire = hold; in.fire_p = wp.cool <= 0 && (!gun_scope(s->gun) || wp.ads > .95f) && frand() < (k == 2 ? .35f : k ? .2f : .12f); }
        if (d < 2) in.melee_p = frand() < .1f; else if (pl.nades > 0 && d > 7 && d < 17 && frand() < dt*(.10f+.08f*k)) { in.nade_p = true; wp_ += .12f; }
        if (!s->mag && !s->reserve) in.swap_p = true; else if (!s->mag && wp.slot[!wp.cur].gun >= 0 && wp.slot[!wp.cur].mag > 0 && d < 10) in.swap_p = true;
    } else {
        b->goal_t -= dt; if (b->goal_t <= 0 || dist2d(b->goal, pl.pos) < 1.2f) { b->goal_t = 7; bool weak = mn[me].sh < 50 && style != ST_HEADS; int i = rand() % NPLACE; b->goal = e->pos; if (weak || frand() < .45f) for (int q = 0; q < (int)NPLACE; q++, i = (i+1) % NPLACE) if (it[i].on && !(it[i].kind == IT_SHIELD && mn[me].sh > 150)) { b->goal = it[i].p; break; } b->ok = false; }
        int n = node_at(pl.pos); bool two = gm.tool;        // two of them share the one field, so each works it out in turn
        if (!b->ok || !two || frame_no % 6 == me*3) { flow_update(b->goal, !b->ok || two); b->ok = n >= 0 && flow_dir(n, pl.pos, &b->way); } if (b->ok) { go = vsub(b->way, pl.pos); go.y = 0; float l = vlen(go); if (l > .05f) { go = vmul(go, 1/l); want = atan2f(go.x, go.z); } } else b->goal_t = 0;
        if (los) want = yaw; if (s->mag < weapon_mag(s)*.6f && s->reserve > 0) in.reload_p = true; else if (wp.slot[wp.cur].gun == G_KESTREL && wp.slot[!wp.cur].gun >= 0 && wp.slot[!wp.cur].mag+wp.slot[!wp.cur].reserve > 0) in.swap_p = true;
        b->stuck += dt; if (b->stuck > 1.5f) { b->stuck = 0; if (dist2d(b->last, pl.pos) < .5f) { b->goal_t = 0; if (n >= 0) pl.pos = nodep(n); } b->last = pl.pos; }
    }
    float m = TURN[k]*dt, dy = wrapa(want-pl.yaw); pl.yaw = wrapa(pl.yaw+CLAMPF(dy*fminf(1, dt*20), -m, m)); pl.pitch += CLAMPF((wp_-pl.pitch)*fminf(1, dt*20), -m, m); float sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); in.my = CLAMPF(go.x*sy+go.z*cy, -1.f, 1.f); in.mx = CLAMPF(-go.x*cy+go.z*sy, -1.f, 1.f);
    if (my.prompt[0] == 'A' && frand() < .05f) in.use_p = true;
}

// ------------------------------------------------------------------ a frame
void duel_update(float dt) {
    gm.dt = dt; gm.time += dt; if (gm.over) gm.over_t += dt; bool hold = gm.inter_t > 0; if (hold) { int a = (int)ceilf(gm.inter_t); gm.inter_t -= dt; int b = (int)ceilf(gm.inter_t); if (b != a) { if (b > 0) snd_play(S_UI, .9f); else { say(S_VFIGHT); for (int i = 0; i < 2; i++) tell(i, "FIGHT", COL_RED); } } }
    for (int i = 0; i < 2; i++) {
        ply(i); if (i && foe) bot(dt, foe); else if (gm.tool) bot(dt, gm.tool); if (hold) { Input k = in; memset(&in, 0, sizeof in); in.lx = k.lx; in.ly = k.ly; in.start_p = k.start_p; }
        Man *m = &mn[i]; m->flare = fmaxf(0, m->flare-dt*3.5f); m->noise -= dt; m->hit_t += dt; if (pl.down && !gm.over && (pl.dead_t > 3 || (pl.dead_t > 1.4f && in.fire_p))) spawn();
        if (!pl.down && style != ST_HEADS) { if (m->over > 0) m->over -= dt; else if (m->sh > SHIELD) m->sh = fmaxf(SHIELD, m->sh-dt*12); if (m->sh < SHIELD && m->hit_t > 4.2f) { if (m->hit_t-dt <= 4.2f) snd_play(S_SHUP, .6f); m->sh = fminf(SHIELD, m->sh+dt*60); m->broke = false; } }
        bool rl = in.reload_p; items(dt); if (two_pads) in.reload_p = rl; player_update(dt); if (gm.tool || (i && foe)) gfx_look(); weapon_update(dt);
    }
    duo_step(dt); items_step(dt); ply(0); nades_update(dt); fx_update(dt); for (int i = 0; i < 2; i++) { ply(i); hud_update(dt); } ply(0);
}

// ------------------------------------------------------------------ on screen
static void tracker(float x, float y, float r) {
    float kx = sv.wide ? .75f : 1, sy = fm_sinf(pl.yaw), cy = fm_cosf(pl.yaw); for (int k = 0; k < 20; k++) { float h = r/10, q = -r+h*(k+.5f), w = sqrtf(r*r-q*q)*kx, e = fabsf(q) < r-2 ? sqrtf(sqf(r-2)-q*q)*kx : 0; if (e < w-.5f) { color_t c = RGBA32(110, 170, 190, 170); fill(x-w, y-r+h*k, x-e, y-r+h*(k+1), c); fill(x+e, y-r+h*k, x+w, y-r+h*(k+1), c); } if (e > 0) fill(x-e, y-r+h*k, x+e, y-r+h*(k+1), RGBA32(14, 34, 46, 130)); } fill(x-1, y-1, x+1, y+1, PCOL[me]);
    const Player *e = plr(!me); vec3 v = vsub(e->pos, pl.pos); float d = sqrtf(v.x*v.x+v.z*v.z); bool on = !e->down && d < 22 && (mn[!me].noise > 0 || sqf(e->vel.x)+sqf(e->vel.z) > 4.5f); if (!on || (fabsf(v.y) > 2.2f && frame_no & 8)) return;
    float u = r/22, a = (-v.x*cy+v.z*sy)*u*kx, b = -(v.x*sy+v.z*cy)*u; fill(x+a-2, y+b-2, x+a+2, y+b+2, RGBA32(255, 60, 40, 255));
}
void duel_hud(void) {
    const Man *m = &mn[me], *o = &mn[!me]; float cx = view.x+view.w/2, cy = view.y+view.h/2, bx = SAFEX+2, by = fminf(view.y+view.h-5, SCRH-SAFEY-3), rx = SCRW-SAFEX-2, ty = fmaxf(view.y+12, SAFEY+10);
    txt(F_MED, PCOL[me], 0, bx, ty+3, "%d", m->kills); txt(F_SMALL, PCOL[!me], 0, bx+(m->kills > 9 ? 27 : 17), ty+2, "%d", o->kills); txt(F_SMALL, COL_GREY, 0, bx, ty+14, "TO %d", target());
    if (style != ST_HEADS && !pl.down) {
        float w = 46, k = fminf(1, m->sh/SHIELD), e = CLAMPF(m->sh/SHIELD-1, 0, 1); bool warn = m->sh <= 0 && frame_no & 8; fill(cx-w-1, ty-6, cx+w+1, ty, warn ? RGBA32(170, 30, 20, 220) : RGBA32(16, 26, 40, 170)); if (k > 0) fill(cx-w*k, ty-5, cx+w*k, ty-1, m->flare > .3f ? RGBA32(220, 244, 255, 255) : RGBA32(84, 170, 255, 255)); if (e > 0) fill(cx-w*e, ty-5, cx+w*e, ty-1, RGBA32(110, 255, 150, 255));
        if (m->sh <= 0 && my.ban_t <= 0) txt(F_SMALL, warn ? COL_RED : COL_WHITE, 1, cx, ty+20, "SHIELD DOWN");
    } if (!pl.down && pl.hp < 99) { float w = 46*fmaxf(0, pl.hp)/100; fill(cx-47, ty+1, cx+47, ty+5, RGBA32(40, 14, 12, 190)); fill(cx-w, ty+2, cx+w, ty+4, pl.hp < 40 ? RGBA32(255, 60, 40, 255) : RGBA32(255, 190, 90, 255)); }
    if (style != ST_HEADS && style != ST_SNIPERS) tracker(bx+17, by-20, 20); if (!pl.down) hud_gun(rx, by); if (style == ST_LADDER) txt(F_SMALL, COL_YEL, 2, rx, ty+2, "GUN %d/%d", m->rung+1, (int)NLADDER);
    float py = cy+34; if (gm.inter_t > 0) { txt(F_BIG, COL_YEL, 1, cx, cy-8, "%d", (int)ceilf(gm.inter_t)); txt(F_SMALL, COL_WHITE, 1, cx, py, "%s  FIRST TO %d", STYLE[style], target()); }
    else if (gm.over) { txt(F_MED, winner == me ? COL_GREEN : COL_RED, 1, cx, cy+6, winner == me ? "YOU WIN" : "YOU LOSE"); return; }
    else if (pl.down) { float t = 3-pl.dead_t; txt(F_SMALL, COL_WHITE, 1, cx, py, pl.dead_t > 1.4f ? "BACK IN %d   FIRE TO SKIP" : "BACK IN %d", (int)ceilf(fmaxf(0, t))); }
    else if (my.prompt[0]) txt(F_SMALL, COL_WHITE, 1, cx, py, "%s%s", two_pads ? "LA" : "A", my.prompt+1); else hud_low(cx, py);
    if (my.ban_t > 0 && (my.ban_t > .5f || frame_no & 1)) txt(F_MED, my.ban_c, 1, cx, view.half ? cy-22 : 62, "%s", my.ban);
}

// ------------------------------------------------------------------ a match
void duel_begin(void) {
    world_use(arena == AR_ROUND ? LV_ARENA : arena == AR_HILL ? LV_HILL : LV_STATION); game_start(); if (duel_auto) gm.tool = 3; gm.duel = true; gm.power = true; gm.round = 1; memset(mn, 0, sizeof mn); memset(it, 0, sizeof it); memset(br, 0, sizeof br); first = true; lead = winner = 0; if (duel_auto > 1) mn[0].kills = mn[1].kills = target()-1; for (int i = 0; i < NDOOR; i++) { bool on = arena < AR_INSIDE || (allowed(DOOR[i].a) && allowed(DOOR[i].b)); door_open[i] = on; door_bought[i] = on; }
    for (int i = 0; i < (int)NPLACE; i++) { const Place *q = &PLACE[i]; Item *t = &it[i]; *t = (Item){ q->kind, q->gun, GUNS[q->gun].mag, SPARE[q->gun], V3(q->x, q->y, q->z), 0, 0, false }; int n = node_at(vadd(t->p, V3(0, .2f, 0))); if (n < 0 || !allowed(node[n].cell)) continue; t->p = nodep(n); if ((style == ST_LADDER || style == ST_SNIPERS) && q->kind == IT_GUN && !(style == ST_SNIPERS && (q->gun == G_LONGBOW || q->gun == G_VIPER))) continue; if (style == ST_HEADS && q->kind == IT_SHIELD) continue; t->on = q->every < 45; t->t = t->on ? 0 : 15; }
    body_load(); duo_begin(); if (foe) duo_solo(); for (int i = 0; i < 2; i++) { ply(i); spawn(); my.ban_t = 0; } ply(0); gm.inter_t = 3; if (foe || gm.tool) flow_update(pl.pos, true);
}
static bool results(void) {       // true: again
    int w = winner; snd_stop_all(); snd_music(MUS_OVER); world_use(LV_STATION); Man r[2] = { mn[0], mn[1] }; demo_begin(); float t = 0;
    for (;;) {
        gfx_begin(); float dt = frame_dt(); t += dt; input_update(dt); demo_step(dt); snd_update(); game_draw(); hud_2d(); fill(sv.wide ? 46 : 26, 36, sv.wide ? 274 : 294, 212, RGBA32(12, 10, 16, 190)); txt(F_MED, PCOL[w], 1, 160, 58, w && foe ? "THE BOT WINS" : "PLAYER %d WINS", w+1); txt(F_SMALL, COL_GREY, 1, 160, 74, "%s   %s", STYLE[style], ARENA[arena]);
        static const char *N[] = { "KILLS", "DEATHS", "HEADSHOTS", "BEST RUN", "ACCURACY" }; for (int i = 0; i < 2; i++) txt(F_SMALL, PCOL[i], 2, 196+i*56, 94, i && foe ? "BOT" : "PLAYER %d", i+1);
        for (int j = 0; j < 5; j++) { int v[2]; for (int i = 0; i < 2; i++) { const Man *m = &r[i]; v[i] = j == 0 ? m->kills : j == 1 ? m->deaths : j == 2 ? m->heads : j == 3 ? m->best : m->shots ? m->hits*100/m->shots : 0; } txt(F_SMALL, COL_GREY, 0, 68, 112+j*14, "%s", N[j]); for (int i = 0; i < 2; i++) txt(F_SMALL, (j == 1 ? v[i] < v[!i] : v[i] > v[!i]) ? COL_YEL : COL_WHITE, 2, 196+i*56, 112+j*14, j == 4 ? "%d%%" : "%d", v[i]); }
        if (t > 1.2f) txt(F_SMALL, COL_YEL, 1, 160, 202, "A  PLAY AGAIN     B  MENU"); gfx_end(); snd_update(); if (t > 1.2f && (in.a || in.start_p)) return true; if (t > 1.2f && in.b) return false; if (duel_auto && t > 3) { heap_stats_t h; sys_get_heap_stats(&h); duel_stat(); debugf("MATCH heap=%d/%d\n", h.used/1024, h.total/1024); return true; }
    }
}
void duel_run(void) {
    for (bool again = true; again; ) {
        duel_begin(); snd_music(MUS_HUNT); diag_reset(); frame_dt(); int pause = 0; again = false;
        for (;;) {
            gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); ply(0); input_update(dt); if (!foe) { ply(1); input_update(dt); ply(0); }
            if (!pause) { int who = in.start_p ? 0 : !foe && other[1].in.start_p ? 1 : -1; duel_update(dt); if (who >= 0 && !gm.over) { pause = who+1; ply(who); in.start_p = in.a = false; snd_play(S_UI, .8f); } } PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw();
            if (pause) { ply(pause-1); int r = menu_pause(); ply(0); if (r == 1) pause = 0; if (r == 2) { gfx_end(); break; } }
            gfx_end(); if (gm.over && gm.over_t > 4) { again = results(); break; }
        }
    } snd_stop_all(); gm.players = 1; gm.duel = false; ply(0); body_free(); world_use(LV_STATION);
}
int duel_menu(void) {     // 0 stay, 1 go, 2 back
    static int q; int n = duo_ready(); static const char *L[] = { "STYLE", "ARENA", "KILLS TO WIN", "AGAINST" }; char b[8]; snprintf(b, sizeof b, "%d", target()); const char *V[] = { STYLE[style], ARENA[arena], b, FOE[foe] }; bool ok = foe || n > 1;
    for (int i = 0; i < 4; i++) hud_row(i, q, 106+i*16, L[i], V[i]); hud_row(4, q, 174, "START", NULL); hud_row(5, q, 191, "BACK", NULL); txt(F_SMALL, ok ? COL_GREY : COL_YEL, 1, 160, 212, "%s", ok ? ABOUT[style] : "PLUG IN A SECOND CONTROLLER OR PICK A BOT");
    if (in.up) { q = (q+5) % 6; snd_play(S_UI, .6f); } if (in.dn) { q = (q+1) % 6; snd_play(S_UI, .6f); } int s = in.rt ? 1 : in.lf ? -1 : 0; if (in.a && q < 4) s = 1;
    if (s && q < 4) { snd_play(S_UI, .8f); if (q == 0) style = (style+s+NSTYLE) % NSTYLE; if (q == 1) arena = (arena+s+NARENA) % NARENA; if (q == 2 && style != ST_LADDER) goal = (goal+s+4) % 4; if (q == 3) foe = (foe+s+4) % 4; }
    if (in.b) return 2; if (in.start_p || (in.a && q > 3)) { if (q == 5) return 2; if (!ok) { snd_play(S_DENY, .5f); return 0; } snd_play(S_UIOK, .8f); return 1; } return 0;
}
void duel_set(int s, int a, int g, int f) { style = s; arena = a; goal = g; foe = f; }
void duel_keep(bool back) { static int k[4]; if (back) duel_set(k[0], k[1], k[2], k[3]); else { k[0] = style; k[1] = arena; k[2] = goal; k[3] = foe; } }        // the choices in the menu, while the benchmark makes its own
void duel_stat(void) { for (int i = 0; i < 2; i++) if (plr(i)->pos.y < -5) debugf("FELL OUT %d\n", i+1); debugf("DUEL t=%.0f %d:%d deaths %d:%d acc %d%%:%d%% heads %d:%d best %d:%d\n", gm.time, mn[0].kills, mn[1].kills, mn[0].deaths, mn[1].deaths, mn[0].hits*100/(mn[0].shots+1), mn[1].hits*100/(mn[1].shots+1), mn[0].heads, mn[1].heads, mn[0].best, mn[1].best);
    for (int i = 0; i < 2; i++) { const Player *p = plr(i); const Weapon *w = i == me ? &wp : &other[i].wp; const Brain *b = &br[i]; const Input *q = i == me ? &in : &other[i].in; debugf("  P%d %.1f %.1f %.1f yaw %.2f pitch %.2f hp %.0f sh %.0f down %d gun %d %d/%d state %d see %.1f lost %.1f goal %.1f,%.1f,%.1f t %.1f in %.1f,%.1f fire %d\n", i+1, p->pos.x, p->pos.y, p->pos.z, p->yaw, p->pitch, p->hp, mn[i].sh, p->down, w->slot[w->cur].gun, w->slot[w->cur].mag, w->slot[w->cur].reserve, w->state, b->see, b->lost, b->goal.x, b->goal.y, b->goal.z, b->goal_t, q->mx, q->my, q->fire); }
}
