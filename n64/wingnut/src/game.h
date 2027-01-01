// Wingnut 64: declarations for the N64 side.
#pragma once
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>
#include "core.h"
#include "gen.h"
#define BUILD 12
#define SCRW 320
#define SCRH 240
#define FBS 3
#define WU 16.0f                // render units per metre
#define HX (sv.wide ? .75f : 1.f)       // the TV stretches the picture sideways: everything is drawn this much narrower
#define MX 20                   // televisions crop the edges: nothing that matters is closer than this
#define MY 15

// ---- gfx.c
typedef struct { V3 pos, at, up; float fov; } Camera;
typedef struct { Camera cam; int x0, y0, x1, y1, id; float asp; } View;
#define NV 4                    // up to four players, each with a view
extern View *vw; extern View views[NV]; extern int nviews, frame_no, anim_no, stat_tris; extern bool frozen;          // anim_no stands still while the game is paused
extern float detail, rush[NV];       // rush: how hard each view is being boosted, 0 to 1.4
extern float detail;       // detail 0..1: how far and how finely the world is drawn, lowered before a frame can be late
#define CAM (vw->cam)
void gfx_init(void);
int gfx_begin(void);            // waits for a free picture; returns how many 60ths of a second the game has to move on
void gfx_resync(void);          // after loading: no time has passed
void gfx_end(void);
void gfx_split(int n);          // 1 to 4 views (3 leave a quarter for the map); the cameras may be set from here on
void gfx_view(int v); void gfx_look(int v);       // start drawing view v; work out its matrices
void gfx_full(void);            // back to the whole screen for 2D
T3DMat4FP *gfx_mat(V3 left, V3 up, V3 fwd, V3 pos, float s);
T3DVertPacked *gfx_verts(int n);
void vert(T3DVertPacked *b, int i, V3 p, float s, float t, uint32_t rgba);      // p in render units
uint32_t rgba(float r, float g, float b, float a);
bool sphere_seen(V3 p, float r);
bool project(V3 p, float *x, float *y);
enum { F_SMALL, F_MED, F_NUM, F_BIG };
void hud_mode(void); void txt_flush(void);
void fill(int x0, int y0, int x1, int y1, color_t c);
void txt(int font, int align, int x, int y, color_t c, const char *fmt, ...) __attribute__((format(printf, 6, 7)));     // align 0 left, 1 middle, 2 right
void icon_c(const uint8_t *px, int x, int y, float scale, uint32_t rgba); void icon(const uint8_t *px, int x, int y, float scale);        // 32x32, already narrowed for 16:9; queued like text
#define WHITE RGBA32(255, 255, 255, 255)
#define GREY RGBA32(176, 184, 204, 255)
#define CYAN RGBA32(100, 226, 255, 255)
#define YEL RGBA32(255, 216, 60, 255)
#define RED RGBA32(255, 96, 84, 255)
#define GREEN RGBA32(120, 240, 130, 255)
#define PANEL RGBA32(16, 14, 40, 190)
char *fmt_time(char *b, float s);

// ---- world.c
typedef struct { uint8_t sky[3], mid[3], fog[3], hill[3], hill2[3], tint[3], amb[3], sun[3]; float sund[3]; uint32_t sunc; float flow, far; } Theme;
extern const Theme THEMES[8]; extern const Theme *th; extern int theme_id;
void world_load_track(int id, int nv); void world_load_arena(int id);
void world_draw(void);
void ci4_tex(const uint8_t *px, int w, int h, const uint16_t *pal, int log, bool mirror); void i4_tex(const uint8_t *px);
void mode_tex(bool z, bool decal); void mode_shade(bool z); void mode_blend(bool z, bool tex); void mode_mesh(void);       // opaque textured, opaque plain, see-through
#define FL_PLAIN (T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT)
void world_preview(int id, bool arena);         // only the little map
extern uint8_t mini_px[64*64]; void mini_pos(V3 p, float *x, float *y);          // the little map

// ---- model.c
void model_init(void);
void racer_look(int slot, int drv, int body);               // records the meshes of one racer in its colours
typedef struct { V3 p, f, up; float steer, spin, lean, pitch, yaw, squash, scale, glide, mag, flash; bool small; int slot, body; } Pose;
void pose_begin(void); void pose_kart(const Kart *k, int slot); void kart_draw_all(void);              // matrices once a frame, drawn once per view
void pose_add(const Pose *p); extern int npose; extern bool mag_any;
void things_prepare(void); void things_draw(void);        // boxes, nuts, hazards, missiles
void shadows_draw(void);

// ---- fx.c
void fx_reset(void); void fx_step(void); void fx_draw(void);
void fx_add(V3 p, V3 v, float size, float grow, float life, uint32_t col, int kind);        // kind 0 smoke, 1 glow
void fx_kart(const Kart *k); void fx_events(const Kart *k);

// ---- play.c
enum { P1, P2 };
typedef struct { int mode, track, laps, cls, nhum, n, views; Entry e[NKART]; bool cup; int leg; const int *pts; } Setup;        // drivers first, then the players
enum { END_QUIT, END_NEXT, END_AGAIN }; extern bool test_auto;
int play(const Setup *s);               // one race or battle, from the grid to the results
void demo(int track, float secs, int steps_mul, int nv, bool (*each)(void));        // the drivers race each other: menus, benchmark
void cams_reset(void); void cam_step(int v, const Kart *k, bool back); int rider(int v);
extern int place_of[NKART];
void read_input(int port, Input *in);

// ---- hud.c
void hud_race(void); extern const uint32_t VEIL[8][2]; extern int watching[NV]; bool hud_tag(int v, const Kart *k); void hud_flash(void); void hud_event(int v, const Kart *k); void hud_reset(void); void hud_map(const uint8_t *px, int x, int y, int size, bool dots); void hud_step(void); const char *ord(int n);

// ---- menu.c
void menu_run(void); extern const int CUP_PTS[NKART]; extern const color_t PC[NV];

// ---- save.c: EEPROM 4K
typedef struct { uint16_t magic; uint8_t wide, side, music, sfx, readout, rumble, drv[NV], body[NV], cls, players, cups[3][2]; uint16_t best[NTRK], lap[NTRK]; uint16_t sum; } Save;      // times in hundredths; cups: 0 nothing, 1 bronze .. 3 gold
extern Save sv; extern bool sv_ok;
void save_load(void); void save_store(void);

// ---- snd.c
enum { S_MOVE, S_OK, S_BACK, S_BEEP, S_GO, S_NUT, S_BOX, S_GOT, S_BOOST, S_TURBO, S_JUMP, S_LAND, S_BUMP, S_HIT, S_BOOM, S_THROW, S_LAP, S_WIN, S_LOSE, S_STORM, S_HORN, S_POP, S_GLIDE, S_FALL, S_WARN, S_STAR, S_SLIP, S_TAG, S_N };
void snd_init(void); void snd_update(void); void snd_play(int id, float vol); int snd_tune(void); void snd_music(int id, bool fast); void snd_kart(int v, const Kart *k); void snd_quiet(void); void snd_event(const Kart *k, float vol);

// ---- diag.c
enum { SEC_SIM, SEC_SND, SEC_SKY, SEC_TRACK, SEC_KARTS, SEC_ITEMS, SEC_FX, SEC_HUD, SEC_N };
enum { OFF_SKY = 1, OFF_SCENE = 2, OFF_KARTS = 4, OFF_ITEMS = 8, OFF_FX = 16, OFF_HUD = 32, OFF_SOUND = 64, OFF_FILL = 128, OFF_AUTO = 256, OFF_Z = 512 };
extern int off, bench; extern uint32_t sec_us[SEC_N]; extern bool diag_hide, bench_have; extern float diag_place, diag_last;
void diag_wait(void); void diag_begin(int steps); void diag_gpu(void); void diag_end(void); void diag_reset(void); void sec(int s); void bench_run(void); void bench_page(void);
void crash_init(void);
