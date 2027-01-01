// Grave Shift 64: shared types. Lengths are metres, angles radians, time seconds; the world is right-handed with y up.
#pragma once
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>

#define BUILD 17                    // shown on the title and diagnostics screens: bump it with every released ROM
#define SCRW 320
#define SCRH 240
extern struct View { int x, y, w, h; bool half; } view;     // the part of the screen being drawn: all of it with one player
#define HALFK .68f                  // half a screen shows more than half the height, and more to the sides
#define FBS 3
#define RU 16.0f                    // render units per metre
#define VU 64.0f                    // world vertex units per metre
#define SAFEX 20                    // televisions crop the edges
#define SAFEY 15
#define ARRAY_LEN(a) ((int)(sizeof(a)/sizeof((a)[0])))
#define CLAMPF(x,a,b) ((x)<(a)?(a):(x)>(b)?(b):(x))
#ifndef PI
#define PI 3.14159265f
#endif
typedef fm_vec3_t vec3;
#define V3(a,b,c) ((vec3){{(a),(b),(c)}})
static inline float sqf(float x) { return x*x; }
static inline float lerpf(float a, float b, float t) { return a+(b-a)*t; }
static inline float approach(float a, float b, float k) { return a+(b-a)*(k > 1 ? 1 : k); }
static inline float smooth(float t) { t = CLAMPF(t, 0.f, 1.f); return t*t*(3-2*t); }
static inline float wrapa(float a) { while (a > PI) a -= 2*PI; while (a < -PI) a += 2*PI; return a; }
static inline float frand(void) { return (rand() & 0x7fff)/32768.0f; }
static inline float srand1(void) { return frand()*2-1; }
static inline vec3 vadd(vec3 a, vec3 b) { return V3(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline vec3 vsub(vec3 a, vec3 b) { return V3(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline vec3 vmul(vec3 a, float s) { return V3(a.x*s, a.y*s, a.z*s); }
static inline vec3 vmad(vec3 a, vec3 b, float s) { return V3(a.x+b.x*s, a.y+b.y*s, a.z+b.z*s); }
static inline float vdot(vec3 a, vec3 b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
static inline float vlen(vec3 a) { return sqrtf(vdot(a, a)); }
static inline float dist2d(vec3 a, vec3 b) { return sqrtf(sqf(a.x-b.x)+sqf(a.z-b.z)); }

// ------------------------------------------------------------------ gfx.c
typedef struct { uint32_t vert, idx; uint8_t nv, last; uint16_t ni; uint32_t pad; } Batch;      // from meshlib.py
typedef struct { uint16_t mat, n; uint32_t off; } PartTab;
typedef struct { uint8_t *data, *blob; PartTab *tab; int n; rspq_block_t *blk[16]; } Mesh;
typedef struct { vec3 pos, f, r, u; float yaw, pitch, roll, fov; } Camera;                        // fov: vertical, degrees
typedef struct { float x0, y0, x1, y1; } Rect;
void view_set(int i);                           // 0 top, 1 bottom, -1 all of it
extern T3DViewport vp; extern Camera cam;
extern int frame_no, stat_tris, stat_zdraw;
enum { SP_GLOW, SP_PUFF, SP_FLASH, SP_HOLE, SP_SPLAT, SP_TRACER, SP_SHADOW, SP_VIG, SP_CHROME, SP_CLOUDS, SP_SKYLINE, SP_LOGO, SP_ICONS, SP_CUSTOM, SP_COUNT };
extern sprite_t *spr[SP_COUNT];
sprite_t *load_spr(const char *name);
void gfx_init(void); void crash_init(void);
void gfx_begin(void);
void gfx_end(void);
void gfx_look(void);                            // which way cam's yaw and pitch point
void gfx_camera(void);                          // attaches the world viewport for cam
float gfx_aspect(void);
T3DMat4FP *gfx_mat(void);
T3DVertPacked *gfx_verts(int n);
void gfx_trs(T3DMat4FP *m, const float R[9], vec3 pos, float s);     // R: images of x, y, z axes, one after another. s: metres per vertex unit
void gfx_rot_y(float R[9], float a);
void gfx_euler(float R[9], float yaw, float pitch, float roll);
Mesh *mesh_load(const char *name);
void mesh_free(Mesh *m);
rspq_block_t *part_record(const uint8_t *blob, const Batch *b, int n, int seg);
bool gfx_project(vec3 p, float *x, float *y, float *w);
void quad_vert(T3DVertPacked *v, int i, vec3 p, float s, float t, uint32_t rgba);
enum { BL_ALPHA, BL_ADD, BL_DECAL, BL_WALL };
void bb_begin(int sprite, int blend);           // batched world-space quads
void bb_draw(vec3 p, float w, float h, float rot, color_t c);
void bb_quad(vec3 a, vec3 b, vec3 c, vec3 d, color_t col);           // a b / c d with texture 0,0 1,0 / 0,1 1,1
void bb_uv(float s0, float t0, float s1, float t1);
void bb_end(void);
void scissor_full(void);
#define CB_WORLD RDPQ_COMBINER1((TEX0,0,SHADE,PRIM), (0,0,0,TEX0))      // PRIM: a little lift, set by the brightness option
float frame_dt(void);
void mode_world(void);                          // texture x baked light, fog, one cycle
void mode_lit(vec3 light, vec3 warm);           // texture x lights, for things that move
void lit_set(vec3 light);

// ------------------------------------------------------------------ world.c
typedef struct { const char *name; float x0, y0, z0, x1, y1, z1; int sky; } Cell;
typedef struct { float x0, y0, z0, x1, y1, z1; int door; } Solid;
typedef struct { float x0, z0, x1, z1, y0, y1; int xaxis, up; } Ramp;
typedef struct { int a, b, xaxis; float p, a0, a1, y0, y1; int door, win; } Portal;
typedef struct { int a, b, xaxis; float p, a0, a1, y0, y1; int price; } Door;
typedef struct { int in, out, xaxis; float p, mid; int sign, node_in, node_out; } Window;
typedef struct { int gun, price, cell; float x, y, z; int nx, nz; } WallBuy;
typedef struct { int perk, cell; float ux, uz, fx, fz, y; int nx, nz; } PerkSpot;
typedef struct { int cell; float x, y, z; int nx, nz; } BoxSpot;
typedef struct { int cell; float x, z; } Riser;
typedef struct { int cell; float x, y, z; int r, g, b; } Glow;
typedef struct { int16_t face, at; } PartFace;
#include "map_gen.h"
typedef struct { const char *file; const Cell *cell; const Solid *solid; const Ramp *ramp; const Portal *portal; const Glow *glow; const PartFace *face; int ncell, nsolid, nramp, nportal, nglow, nwin; } Level;
extern const Level *lv; enum { LV_STATION, LV_ARENA, LV_HILL, LV_LINE }; void world_use(int level);      // swaps the map in memory; the station is there unless a battle asked for the arena
typedef struct { int16_t x, y, z; int16_t nb[4]; int8_t cell; uint8_t door, r, g, b, pad; } Node;
extern Node *node; extern int nnode;
extern float door_open[NDOOR];                  // 0 shut .. 1 up
extern uint8_t door_bought[NDOOR];
extern sprite_t *matspr[M_COUNT];
void world_load(void);
void world_reset(void);
void world_see(void);                           // works out which areas are in view: before anything that asks world_visible
void world_draw(void);
extern T3DMat4FP *mworld, *mnear; bool world_hidden(vec3 lo, vec3 hi);
void world_draw_sky(void);
extern int world_lod; void world_bind(int mat);                       // texture for a world material
bool world_visible(vec3 p, float r);            // in a visible cell and on screen
int cell_at(vec3 p);
float floor_at(float x, float y, float z);      // highest standable surface not more than a step above y
bool move_circle(vec3 *p, float r, float h, float step, bool player);
float raycast(vec3 o, vec3 d, float maxt, vec3 *n);
int node_at(vec3 p);
vec3 node_light(vec3 p);
void flow_update(vec3 goal, bool finish);
bool flow_dir(int n, vec3 from, vec3 *target);
int flow_dist(int n); int node_follow(int was, vec3 p);

// ------------------------------------------------------------------ weapon.c
enum { G_KESTREL, G_VIPER, G_WASP, G_STAG, G_BRUTE, G_RANGER, G_HALBERD, G_VOLK, G_LONGBOW, G_HAMMER, G_STORM, G_THUMPER, NGUN };
typedef struct {
    const char *name, *oc; float dmg, rpm, reload, spread, kick, adsfov, adstime, move, head; int mag, reserve, pellets, pen; bool autofire, shells, boxgun; float hold[3];
} GunSpec;
extern const GunSpec GUNS[NGUN];
typedef struct { int gun, mag, reserve; bool oc; } Slot;
enum { WS_READY, WS_RELOAD, WS_LOWER, WS_RAISE, WS_MELEE, WS_THROW, WS_DRINK };
typedef struct { Slot slot[2]; int cur, state; float t, dur, cool, ads, kick, kickv, bloom, slide, flash, sprint, swayx, swayy, bob, pump; int shells_left; bool swapping_to_new; Slot incoming; float muzzlex, muzzley; } Weapon;
extern Weapon wp;
void weapon_init(void);
void weapon_reset(void);
void weapon_update(float dt);
void weapon_draw(void);
void weapon_draw_world(int gun, vec3 pos, float yaw, float scale, bool oc);
vec3 weapon_draw_held(int gun, bool oc, vec3 pos, const float R[9], float scale, vec3 l);      // in somebody's hands; returns the muzzle
void weapon_give(int gun); void weapon_set(int gun, bool oc);      // swaps in a full gun at once
void weapon_refill(void);
int weapon_mag(const Slot *s); int weapon_reserve(const Slot *s);
const char *weapon_name(const Slot *s);
bool gun_scope(int g); bool gun_dot(int g);
void explode(vec3 p, float r, float dmg);
void nades_reset(void); void nades_update(float dt); void nades_draw(void);

// ------------------------------------------------------------------ player.c
enum { PK_HIDE, PK_HANDS, PK_TAP, PK_WIND, PK_STRIDE, NPERKS };
typedef struct {
    vec3 pos, vel; float yaw, pitch, eye, hp, hurt_t, stamina, step_d, fall_v, shake, dead_t, revive_t; bool ground, sprint; float vig, hitdir, hit_t; int perks, nades, points, kills, heads, cell; bool down;
} Player;
extern Player pl;
typedef struct { float mx, my, lx, ly; bool aim, fire, fire_p, reload_p, use, use_p, swap_p, nade_p, melee_p, start_p, coast; bool up, dn, lf, rt, a, b; } Input;
extern Input in;
typedef struct { float x, y; } Stick;
// Everything else that belongs to one player. With two players, ply() swaps pl, wp, in, cam and this for the other one's, so all code
// that looks after "the player" serves both. With one player nothing is ever swapped.
typedef struct {
    int pad[2]; bool two;                                                                           // ports of the left and right hand; two: has both
    Stick keep; float age, ct, rep; bool coast; int lastd; float rum_t, rum_s; bool rum_on;         // input
    bool was_aim, wasf; int lt; float lty, ltp, turn, fwd_t, taps, ago, step_off, hb;               // player_update
    vec3 sl; float ly, lp, sx, sy;                                                                  // gun in view
    struct { float t; int v; float dx; } pop[8]; int npop; float mark_t, ban_t, shown_pts; int mark_k; char ban[40]; color_t ban_c;     // hud
    bool last, rise, out, up; Weapon kept; float bleed, mend, mended;                                // two players: down with a pistol, will get up alone, out until the next round, helped up; the guns from before, time left, help so far
    char prompt[48]; float use_t; int mending;                                                      // game.c: use
} Mine;
extern Mine my; extern int me;
#define two_pads my.two
void ply(int i); void ply_start(int n);         // makes player i the current one; a new game for n players
int ply_near(vec3 p);                           // whom a zombie at p goes for
Player *plr(int i); Mine *mine(int i);          // either one, current or not
typedef struct { Player pl; Weapon wp; Input in; Camera cam; Mine my; } Both; extern Both other[2];      // the one who is not current
void input_update(float dt);
void input_rumble(float strength, float time);
void player_reset(void);
void player_update(float dt);
void player_hurt(float dmg, vec3 from);
float player_maxhp(void);

// ------------------------------------------------------------------ zombie.c
#include "zombie_gen.h"
#define MAXZ 24
enum { ZS_FREE, ZS_RISE, ZS_WALK, ZS_TEAR, ZS_CLIMB, ZS_ATTACK, ZS_DIE };
enum { ZK_WALKER, ZK_HOUND, ZK_BOSS };
typedef struct {
    int state, kind, type, pal, anim, win, node; vec3 pos, push; float yaw, t, frame, speed, hp, maxhp, atk_t, voice_t, sink, stuck_t, round_t, rest_t, hit_t, scale, think_t; vec3 last, target; bool crawler, headless, direct, hitdone; float legdmg; uint8_t cell; vec3 light;
} Zombie;
extern Zombie zs[MAXZ];
void zombie_init(void);
void zombie_reset(void);
void zombie_update(float dt);
void zombie_draw(void);
void zombie_draw_fx(void);
int zombie_alive(void);
Zombie *zombie_spawn(int kind, float hp, float speed); Zombie *zombie_place(int kind, float hp, float speed, vec3 p, int mode, int side);
typedef struct { int z; float t; int zone; } ZHit;                // zone: 0 legs, 1 body, 2 head
int zombie_ray(vec3 o, vec3 d, float maxt, ZHit *out, int max);
void zombie_damage(Zombie *z, float dmg, int zone, vec3 at, vec3 dir, int how);      // how: DM_*
enum { DM_BULLET, DM_MELEE, DM_BLAST, DM_ARC, DM_NUKE };

// ------------------------------------------------------------------ fx.c
void fx_reset(void);
void fx_update(float dt);
void fx_draw(void);
void fx_blood(vec3 p, vec3 d, float amount);
void fx_impact(vec3 p, vec3 n);
void fx_smoke(vec3 p, float size, color_t c);
void fx_spark(vec3 p, int n, color_t c);
void fx_splat(vec3 p, vec3 n, float size, color_t c);
void fx_tracer(vec3 a, vec3 b, color_t c, float w);
void fx_arc(vec3 a, vec3 b);
void fx_explosion(vec3 p);
void fx_casing(vec3 p, vec3 v);
enum { CH_PLANK, CH_GIB };
void fx_chunk(int kind, vec3 p, vec3 v);

// ------------------------------------------------------------------ game.c
enum { PU_AMMO, PU_INSTA, PU_DOUBLE, PU_NUKE, PU_CARP, NPU };
typedef struct { int round, left, alive_cap, hounds, special; float spawn_t, inter_t, intro_t, time; bool power, over; float insta_t, double_t, over_t; int planks[NWIN]; float plank_t[NWIN], plank_a[NWIN][6]; int box_at, box_state, box_gun, box_uses; float box_t; int charger_state; Slot charger_slot; int charger_own, box_own; float charger_t; int repair_pts, drops, spawned, total, wind_buys, tool; int players; bool duel, shout, demo, range, train, line, boss_due, paused, steady; float bolt, feet; int extra, armor; /* High Line's upgrades */ float box_lid, msg_t, dt; vec3 last_drop; } Game;
extern Game gm;
extern Mesh *m_plank, *m_shutter, *m_boxbase, *m_boxlid, *m_grenade, *m_lever, *m_gib;
void game_load(void);
void game_start(void);
void game_update(float dt);
void game_draw(void);
void game_scene(void);                          // everything but the heads-up display
void game_run(bool two);                            // plays until the player quits or dies
void game_points(int n);
void game_killed(Zombie *z, int how, int zone);
void game_drop(vec3 p, int kind);
int game_plank_tear(int w, vec3 from);

void game_prop(Mesh *m, const float R[9], vec3 p, int light, vec3 l);      // light: 0 from the floor, 1 bright, 2 = l
// ------------------------------------------------------------------ duo.c: two players
extern const color_t PCOL[2];
void duo_pads(int *l, int *r); void duo_split(int s); void duo_solo(void); void duo_names(char *split, char *ports); int duo_ready(void);     // ports of the current player; how many players have a pad
void duo_begin(void);
void duo_step(float dt); void duo_draw_fx(void); void hud_name(int i, const char *s, color_t c, bool always); void coop_over(void); void coop_reset(void); void demo_begin(void); void demo_step(float dt);
void coop_player(float dt); void coop_down(void); void coop_round(void); bool coop_help(void); void coop_hud(void); void duo_draw(void);
void body_load(void); void body_free(void); void hud_gun(float rx, float by); void hud_low(float cx, float y); bool duo_ray(int i, vec3 o, vec3 d, float maxt, float *t, int *zone); bool capsule(vec3 o, vec3 d, vec3 a, vec3 b, float r, float *t);
// ------------------------------------------------------------------ duel.c: one against one
void duel_run(void); void duel_begin(void); void duel_update(float dt); int duel_menu(void); void duel_hud(void); void duel_draw(void); void duel_draw_fx(void); void duel_set(int style, int arena, int goal, int foe); void duel_keep(bool back); void duel_stat(void);
bool duel_bot(void); bool duel_aim(vec3 *p); float duel_flare(int i);        // there is a computer opponent and one view; where to aim at the other one; 0..1: shield just hit
bool duel_ray(int shooter, vec3 o, vec3 d, float maxt, float *t, int *zone); void duel_fired(void); int duel_hit(int gun, int zone, vec3 at, vec3 d, float t); bool duel_arc(vec3 from, float wall); bool duel_melee(void); void duel_blast(vec3 p, float r, float dmg);
// ------------------------------------------------------------------ train.c
#define WAGON_Y 1.25f
enum { TZ_CHASE, TZ_LEAP, TZ_ABOARD, TZ_WAIT, TZ_ROOF };        // what one of the dead is doing on the train, kept in Zombie.win
void train_load(void); void train_run(void); void train_update(float dt); void train_input(float dt); void train_draw(void); void train_hud(void); vec3 train_light(void);
bool train_platform(float x, float z); float train_floor(float x, float y, float z); float train_cast(vec3 o, vec3 d, float maxt, vec3 *n); void train_killed(Zombie *z, int how, int zone); int train_ray(vec3 o, vec3 d, float maxt, float *t, int *zone); void train_hit(int i); void train_blast(vec3 p, float r);
void score_popup(vec3 p, int v, color_t c); void score_pops_draw(void); void score_pops_update(float dt); void score_pops_reset(void);
// ------------------------------------------------------------------ line.c: the sniper mode
#define MAXPOSE 14
typedef struct { vec3 pos; float yaw, tw; int up, leg; bool dead; float big; } Pose;       // somebody in armour (duo.c): where, how the legs are turned, and which frames
bool pose_ray(const Pose *b, float fat, vec3 o, vec3 d, float maxt, float *t, int *zone); void poses_draw(const Pose *b, const uint8_t *skin, const vec3 *light, int n); vec3 pose_gun(const Pose *b, float R[9]);
void line_run(void); void line_begin(void); void line_input(float dt); void line_update(float dt); void line_draw(void); void line_bodies(void); void line_fx(void); void line_hud(void); void line_bench(void); void line_test(int act, int skill, int from); Mesh *train_mesh(int k);
int line_shot(int gun, vec3 o, vec3 d, float wall, int left, float *end); void line_blast(vec3 p, float r, float dmg); bool line_melee(void); bool line_aim(int i, vec3 *p); float line_cast(vec3 o, vec3 d, float maxt, int *ax);
// ------------------------------------------------------------------ range.c
void range_load(void); void range_run(bool practice); void range_update(float dt); void range_input(float dt); void range_draw(void); void range_hud(void); void range_shot(void);
int range_ray(vec3 o, vec3 d, float maxt, float *t, int *zone); void range_hit(int i, int zone, vec3 at); void range_blast(vec3 p, float r); bool range_arc(vec3 from); bool range_aim(int i, vec3 *p);

// ------------------------------------------------------------------ hud.c
typedef struct { uint8_t c, page, x, y, w; uint16_t adv; } Glyph;
enum { F_SMALL, F_MED, F_BIG };
#define COL_WHITE RGBA32(244, 240, 230, 255)
#define COL_GREY RGBA32(176, 172, 164, 255)
#define COL_YEL RGBA32(255, 206, 84, 255)
#define COL_RED RGBA32(232, 62, 44, 255)
#define COL_CYAN RGBA32(110, 236, 232, 255)
#define COL_GREEN RGBA32(120, 226, 110, 255)
void hud_init(void);
void hud_2d(void);
void hud_flush(void);
void txt(int font, color_t c, int align, float x, float y, const char *fmt, ...) __attribute__((format(printf, 6, 7)));    // align 0 left, 1 centre, 2 right; y = baseline
void fill(float x0, float y0, float x1, float y1, color_t c);
void icon(int k, float x, float y, float s, color_t c);
void hud_draw(void);
void hud_popup(int pts);
void hud_marker(int kind);
void hud_banner(const char *s, color_t c);
void hud_update(float dt);
void hud_reset(void);

// ------------------------------------------------------------------ audio.c
enum { S_GUN0, S_OC = S_GUN0+12, S_DRY, S_MAGOUT, S_MAGIN, S_BOLT, S_SHELL, S_PUMP, S_CASING, S_BOOM, S_HIT, S_MARKER, S_HEAD, S_SWING, S_STAB, S_IMPACT, S_STEP0, S_STEP1, S_STEP2, S_LAND, S_PIN, S_BOUNCE,
       S_GROAN0, S_ATK0 = S_GROAN0+6, S_ATK1, S_DIE0, S_DIE1, S_SCREAM, S_BOSS, S_HURT0, S_HURT1, S_HEART, S_BOARD, S_HAMMER, S_DIG, S_CASH, S_DENY, S_DOOR, S_POWER, S_BOX, S_BOXGONE, S_PERK, S_DRINK, S_DROP, S_GRAB, S_UI, S_UIOK, S_CHARGE, S_SIREN,
       S_VAMMO, S_VINSTA, S_VDOUBLE, S_VNUKE, S_VCARP, S_VOVER, S_VSHIFT, S_START, S_CLEAR, S_DING, S_HORN, S_CLACK, S_SHHIT, S_SHBREAK, S_SHUP, S_VFIGHT, S_VFIRST, S_VSPREE, S_VPOINT, S_VRED, S_VBLUE, S_COUNT };
enum { MUS_NONE = -1, MUS_MENU, MUS_AMB, MUS_HUNT, MUS_OVER };
void snd_init(void);
void snd_update(void);
void snd_play(int id, float vol);
void snd_at(int id, vec3 p, float vol);         // positioned in the world
void snd_ding(vec3 p, float pitch); void snd_say(int id, float vol);                // announcer and stingers
void snd_music(int id);
void snd_stop_all(void);

// ------------------------------------------------------------------ save.c
typedef struct { uint32_t magic; uint8_t sens, assist, invert, swap, wide, aa, diag, music, sfx, rumble, cap, autosprint, bright, best_coop; uint16_t best_train, best_round, best_range; /* tens of points */ uint32_t best_points, best_wave : 8, kills : 24, heads; uint16_t best_line, games; /* took the unused top bytes of two counters, so that older saves still fit */ uint32_t check; } Save;
extern Save sv;
void save_load(void);
void save_write(void);

// ------------------------------------------------------------------ menu.c, diag.c
void menu_title(void); bool hud_row(int i, int sel, float y, const char *l, const char *v);
int menu_pause(void);                           // draws and runs one frame of the pause menu: 0 stay, 1 resume, 2 quit
void menu_over(void);
void flyby_camera(float t);
enum { DG_ZOMBIES = 1, DG_GUN = 2, DG_FX = 4, DG_HUD = 8, DG_WORLD = 16, DG_AA = 32, DG_SMALL = 64, DG_SOUND = 128, DG_SPLIT = 256, DG_FLAT = 512 };
typedef struct { int run, total, off; const char *label; } Diag;
extern Diag diag;
enum { PR_SIM, PR_SND, PR_WORLD, PR_ZOMBIE, PR_GUN, PR_FX, PR_HUD, PR_SKY, PR_N };
extern uint32_t prof_acc[16], prof_t;
#ifdef TEST_SCENE
extern int bench_log; void rdpq_debug_log_msg(const char *s);
#define STAGE(n) if (bench_log) rdpq_debug_log_msg((const char *[]){ "STAGE 0", "STAGE 1", "STAGE 2", "STAGE 3", "STAGE 4", "STAGE 5", "STAGE 6", "STAGE 7" }[n])
void rc_mark(int m);
#define MARK(m) if (bench_log) rc_mark(m)
#else
#define STAGE(n)
#define MARK(m)
#endif
#define PROF(n) do { STAGE(n); if (diag.off & DG_SPLIT) { rdpq_fence(); rspq_wait(); } uint32_t _t = TICKS_READ(); prof_acc[n] += TICKS_DISTANCE(prof_t, _t); prof_t = _t; } while (0)
void diag_reset(void);
void diag_wait(void);
void diag_begin(void);
void diag_overlay(void);
void diag_detach(void);
void diag_bench(void);
void diag_results(void);
bool diag_have(void);
const char *diag_system(void);
void diag_mark(void);
void diag_store(void);
