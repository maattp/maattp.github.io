// Boilover 64: shared types for everything that draws, sounds or reads a pad. The rules are in sim.h. Lengths are tiles, angles radians, time seconds; x right, y up, z towards the camera.
#pragma once
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>
#include "sim.h"

#define BUILD 4                     // shown on the title and diagnostics screens: bump it with every released ROM
#define SCRW 320
#define SCRH 240
#define FBS 3
#define RU 16.0f                    // render units per tile
#define MU 128.0f                   // vertex units per tile in a mesh
#define SAFEX 20                    // televisions crop the edges
#define SAFEY 15
#define ARRAY_LEN(a) ((int)(sizeof(a)/sizeof((a)[0])))
#define CLAMPF(x,a,b) ((x)<(a)?(a):(x)>(b)?(b):(x))
#ifndef PI
#define PI 3.14159265f
#endif
typedef fm_vec3_t vec3;
#define V3(a,b,c) ((vec3){{(a),(b),(c)}})
static inline float lerpf(float a, float b, float t) { return a+(b-a)*t; }
static inline float approach(float a, float b, float k) { return a+(b-a)*(k > 1 ? 1 : k); }
static inline float smooth(float t) { t = CLAMPF(t, 0.f, 1.f); return t*t*(3-2*t); }
static inline float wrapa(float a) { while (a > PI) a -= 2*PI; while (a < -PI) a += 2*PI; return a; }
static inline float frand(void) { return (rand() & 0x7fff)/32768.0f; }
static inline float srand1(void) { return frand()*2-1; }
static inline vec3 vadd(vec3 a, vec3 b) { return V3(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline vec3 vsub(vec3 a, vec3 b) { return V3(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline vec3 vmul(vec3 a, float s) { return V3(a.x*s, a.y*s, a.z*s); }

// ------------------------------------------------------------------ gfx.c
typedef struct { uint32_t vert, idx; uint8_t nv, last; uint16_t ni; uint32_t pad; } Batch;      // from meshlib.py
typedef struct { uint16_t mat, n; uint32_t off; } PartTab;
typedef struct { uint8_t *data, *blob; PartTab *tab; int n; rspq_block_t *blk[4]; } Mesh;
typedef struct { vec3 at; float dist, pitch, yaw, fov; vec3 pos, r, u, f; } Camera;              // fov: vertical on a 16:9 screen, degrees. A 4:3 picture keeps the width and sees more above and below
extern T3DViewport vp; extern Camera cam; extern int frame_no, stat_tris;
enum { SP_GLOW, SP_PUFF, SP_FLAME, SP_SPARK, SP_DROP, SP_SHADOW, SP_SEL, SP_RING, SP_ARROW, SP_COUNT };
extern sprite_t *spr[SP_COUNT];
sprite_t *load_spr(const char *name);
void gfx_init(void); void crash_init(void);
void gfx_begin(color_t clear);
void gfx_end(void);
void gfx_camera(void);
float frame_dt(void);
T3DMat4FP *gfx_mat(void);
void gfx_push(vec3 p, float yaw, float pitch, float roll, float sx, float sy, float sz);          // placement for a mesh; t3d_matrix_pop(1) after
bool gfx_project(vec3 p, float *x, float *y);
Mesh *mesh_load(const char *name);
void mesh_free(Mesh *m);
void diag_page(void (*line)(const char *f, ...));      // for the crash page: how far the benchmark came
#define SV_BENCH sv.star[15]     // the benchmark row that was running, so that it is known after a power cycle; no kitchen uses this star
void mode_ground(sprite_t *tex, float s, float t, bool behind); void room_keep_begin(void), room_keep_end(void), room_show(bool holes), room_depth(void), gfx_all_dirty(void); bool room_around(int i); extern float gfx_reach;     // textured, no depth, shifted by s, t texels
void mode_solid(void);                                 // baked colours, depth
void mode_model(void);                                 // lit, tinted by the primitive colour, depth
void tint(color_t c);
void quads_begin(void); void bb_quad(vec3 a, vec3 b, vec3 c, vec3 d, color_t col);      // plain coloured four-sided shapes, ended by bb_end
void bb_begin(int s, bool depth);                       // soft-edged pictures in the world
void bb_draw(vec3 p, float w, float h, float rot, color_t c);
void bb_flat(vec3 p, float w, float h, color_t c);     // lying on the floor
void bb_end(void);

// ------------------------------------------------------------------ hud.c
typedef struct { uint8_t c, page, x, y, w; uint16_t adv; } Glyph;
enum { F_SMALL, F_MED, F_BIG };
#define COL_WHITE RGBA32(255, 252, 244, 255)
#define COL_GREY RGBA32(206, 204, 214, 255)
#define COL_INK RGBA32(66, 40, 58, 255)
#define COL_YEL RGBA32(255, 214, 74, 255)
#define COL_RED RGBA32(240, 74, 62, 255)
#define COL_CYAN RGBA32(122, 222, 250, 255)
#define COL_GREEN RGBA32(122, 222, 104, 255)
#define COL_PANEL RGBA32(58, 36, 66, 215)
enum { IC_RAW, IC_DISH = NING, IC_PLATE = IC_DISH+NDISH, IC_POT, IC_PAN, IC_BASKET, IC_KNIFE, IC_EXT, IC_DIRTY, IC_COIN, IC_STAR, IC_FACE, IC_COUNT = IC_FACE+8 };    // IC_RAW+I_x, IC_DISH+D_x
void hud_init(void);
void hud_2d(void);
void hud_flush(void);                           // letters are queued and drawn last
float txt(int font, color_t c, int align, float x, float y, const char *fmt, ...) __attribute__((format(printf, 6, 7)));    // align 0 left, 1 centre, 2 right; y = baseline. Returns the width
float txts(int font, color_t c, int align, float x, float y, float scale, const char *s);
void fill(float x0, float y0, float x1, float y1, color_t c);
void panel(float x0, float y0, float x1, float y1, color_t c);         // with cut corners
void pic(int ic, float x, float y, float s, color_t c);                // centred. Queued by pic_flush so that equal pictures share an upload
void pic_flush(void);
void logo(float y, float t);
void hud_game(void);
void hud_reset(void);
void hud_update(float dt);
void hud_pop(vec3 p, color_t c, const char *fmt, ...) __attribute__((format(printf, 3, 4)));
void hud_bump(int team); void hud_lost(int team);

// ------------------------------------------------------------------ draw.c
extern const color_t PCOL[4]; extern const char *const CHEFN[8]; extern Mesh *m_star;
typedef struct { float yaw, lean, carry, sq, blink; int who; color_t col; } Look;             // what the picture of a chef remembers between frames
extern Look look[MAXCH];
void draw_init(void);
void level_load(int i); extern int level_cur;
void draw_reset(void);
void draw_update(float dt);                     // particles and poses; once per picture
void draw_room(void);          // first thing in a picture, before the rules and the sound, so that the RDP has work meanwhile; draw_kitchen does it if nobody has
void draw_kitchen(void);
void draw_events(void);                         // sounds and sparks for what the last step did
void draw_chef_show(int who, color_t col, vec3 p, float yaw, float t, float scale, int pose);      // menus. pose: 0 stands, 1 cheers, 2 sad
void fx_puff(int sp, vec3 p, vec3 v, float life, float size, float grow, color_t c);
void fx_burst(int sp, vec3 p, int n, float speed, float size, color_t c);

// ------------------------------------------------------------------ audio.c
enum { S_PICK, S_PUT, S_ADD, S_CHOP0, S_CHOP1, S_CHOP2, S_CHOPPED, S_POUR, S_THROW, S_CATCH, S_LAND, S_DASH, S_STEP0, S_STEP1, S_DENY, S_TRASH, S_SERVE0, S_SERVE1, S_SERVE2, S_SERVE3, S_WRONG, S_ORDER, S_LOST, S_DONE, S_WARN, S_IGNITE, S_OUT, S_FALL, S_SPLASH, S_BOING, S_BACK, S_HONK, S_VENT, S_WASH, S_WASHED, S_PLATE, S_SPOUT,
       S_COUNT3, S_GO, S_TICK, S_WHISTLE, S_STAR0, S_STAR1, S_STAR2, S_MOVE, S_OK, S_CANCEL, S_JOIN, S_COIN, S_WIN, S_LOSE, S_VOICE, S_N = S_VOICE+24 };       // voices: chef*3 + 0 hey, 1 ouch, 2 yay
enum { LP_SIZZLE, LP_BOIL, LP_FIRE, LP_SPRAY, LP_N };
enum { MUS_NONE = -1, MUS_MENU, MUS_DINER, MUS_SHIP, MUS_STREET, MUS_ICE, MUS_LAVA, MUS_SPACE, MUS_N };
void snd_init(void);
void snd_update(void);
void snd_play(int id, float vol);
void snd_at(int id, float x, float vol);        // x in the kitchen, for left and right
void snd_loop(int lp, float vol);               // wanted loudness this picture; 0 stops it
void snd_music(int id, bool hurry);
void snd_duck(float to);                        // music level, 0..1
void snd_stop_all(void);

// ------------------------------------------------------------------ save.c
typedef struct { uint32_t magic; uint8_t wide, diag, cap30, music, sfx, rumble, unlock, cpu; uint8_t star[16]; uint16_t best[16]; uint32_t served; uint8_t last[4]; uint32_t check; } Save;
extern Save sv;
void save_load(void);
void save_write(void);

// ------------------------------------------------------------------ main.c: pads
typedef struct { bool on; float x, y; bool a, b, c, start, l, lf, rt, up, dn, bh, dash, swap; } Pad;
extern Pad pad[4]; extern Pad any;              // any: whichever pressed
void input_update(void);
void rumble(int p, float t);

// ------------------------------------------------------------------ game.c, menu.c
typedef struct { int level, nch; int8_t pad[MAXCH]; uint8_t who[MAXCH]; bool solo, demo; } Setup;     // pad: -1 for a CPU chef
extern Setup su; float cpu_skill(void);
typedef struct { float clock, count, over; int active[1]; bool paused; } Game;
extern Game gm;
int stars_for(int level, int nch, bool solo, int score); const short *star_table(int level, int nch, bool solo);
void game_begin(void);                          // su says who and where
void game_step(float dt, bool play);            // one picture's worth of kitchen
int game_run(void);                             // 0 back to the kitchens, 1 next kitchen, 2 again
void menu_main(void);
bool menu_options(void);                        // one picture of the options page; true when finished

// ------------------------------------------------------------------ diag.c
enum { DG_CHEFS = 1, DG_ITEMS = 2, DG_FX = 4, DG_HUD = 8, DG_ROOM = 16, DG_OLD = 32, DG_SOUND = 128, DG_SPLIT = 256 };
typedef struct { int run, total, off; const char *label; } Diag;
extern Diag diag;
enum { PR_SIM, PR_SND, PR_ROOM, PR_ITEMS, PR_CHEFS, PR_FX, PR_HUD, PR_N };
extern uint32_t prof_acc[16], prof_t;
#define PROF(n) do { if (diag.off & DG_SPLIT) { rdpq_fence(); rspq_wait(); } uint32_t _t = TICKS_READ(); prof_acc[n] += TICKS_DISTANCE(prof_t, _t); prof_t = _t; } while (0)
void diag_reset(void); void diag_wait(void); void diag_begin(void); void diag_overlay(void); void diag_detach(void);
void diag_bench(void); void diag_results(void); const char *diag_stopped(void); bool diag_have(void); void diag_mark(void); void diag_store(void);
