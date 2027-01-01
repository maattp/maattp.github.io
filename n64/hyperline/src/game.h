// Hyperline 64: shared declarations.
#pragma once
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>
#include "core.h"
#include "gen.h"
#define BUILD 8
#define SCRW 320
#define SCRH 240
#define FBS 3
#define WU 16.0f                // render units per metre
#define HX (sv.wide ? .75f : 1.f)

// ---- gfx.c
extern T3DViewport *vpp;
#define vp (*vpp)
extern float asp; extern int view_x0, view_x1, view_y0, view_y1; extern bool split;      // the part of the screen being drawn: all of it, or half for each of two players
void gfx_view(int v);           // 0 everything, 1 top or left half, 2 bottom or right half (sv.side)
void gfx_look(void); void gfx_attach(void);
extern bool test_low; extern float test_slow; extern int frame_no; extern float detail;       // detail 0..1 shrinks the view before a frame can be missed
typedef struct { V3 pos, at, up; float fov; } Camera;
extern Camera cam;
void gfx_init(void);
int gfx_begin(void);            // waits for a free frame buffer; returns how many 60 Hz steps the game has to move on
void gfx_resync(void);          // after loading: time has not passed
void gfx_end(void);
void gfx_camera(void);
T3DMat4FP *gfx_mat(V3 x, V3 y, V3 z, V3 pos, float s);
T3DVertPacked *gfx_verts(int n);
void vert(T3DVertPacked *b, int i, V3 p, float s, float t, uint32_t rgba);  // p in render units
uint32_t rgba(float r, float g, float b, float a);
bool sphere_seen(V3 p, float r);
enum { F_SMALL, F_MED, F_NUM, F_BIG };
void hud_mode(void); void txt_flush(void);
void fill(int x0, int y0, int x1, int y1, color_t c);
void txt(int font, int align, int x, int y, color_t c, const char *fmt, ...) __attribute__((format(printf, 6, 7)));     // align 0 left, 1 middle, 2 right
#define WHITE RGBA32(255, 255, 255, 255)
#define GREY RGBA32(170, 178, 196, 255)
#define CYAN RGBA32(90, 225, 255, 255)
#define YEL RGBA32(255, 214, 60, 255)
#define RED RGBA32(255, 90, 80, 255)
#define GREEN RGBA32(110, 240, 130, 255)
char *fmt_time(char *b, int ms);

// ---- world.c
typedef struct { V3 p, f, n; float steer, spin, lean, pitch; } Pose;
typedef struct { uint8_t sky[3], mid[3], fog[3], hill[3], hill2[3], gnd0[3], gnd1[3], tar0[3], tar1[3], line[3], panel[3], panel2[3], amb[3], sun[3]; float sund[3]; uint32_t sunc; } Theme;
extern const Theme THEMES[6]; extern const Theme *th;
void world_load(int track);
void world_draw(void); void world_clear(void); void world_ghost(const Pose *p, int look, float alpha); void world_car(const Pose *p); extern bool zworld; extern int world_step;
void tex(const uint8_t *px, int w, int h, tex_format_t f, bool rep);
void ramp(uint16_t *pal, const uint8_t a[3], const uint8_t b[3], int n);
extern int stat_tris;

// ---- car.c
void car_init(void); void car_paint(int k); extern const uint8_t PAINT[][3]; extern const char *const PAINTN[];
extern bool car_mine;        // the car being followed, always seen from behind
void car_draw(const Pose *p, int look, float alpha);        // look 0 player, 1 author, 2 best run
void shadow_draw(const Pose *p, float h);
void fx_reset(void); void fx_add(V3 p, V3 v, float size, float life, uint32_t col); void fx_step(void); void fx_draw(void);

// ---- race.c
enum { R_MENU, R_NEXT };
int race_play(int track); int race_duel(int track); extern int duel_wins[2]; extern bool bench_two;
typedef struct { bool on; int cup, leg, ms; } Tour;       // a cup: four tracks in a row, and the clock counts every attempt
extern Tour tour; extern const char *const CUPS[];
int medal_of(int track, int ms), cup_ms(int cup, int medal), cup_medal(int cup, int ms), points(void);
#define NPAINT 8
extern const uint8_t PAINT_AT[NPAINT];      // medal points that open each paint
extern const color_t MEDC[5]; extern const char *const MEDN[4];
void show_run(int track, float secs, int steps_mul, bool (*each)(void));       // the autopilot drives: title screen and benchmark

// ---- save.c
#define NCUP (NTRK/4)
typedef struct { int16_t p[3]; int8_t f[2], n[2]; } GSmp;
#define GMAX 159
typedef struct { uint16_t n, stride; GSmp s[GMAX]; } Ghost;
typedef struct { uint32_t magic; uint8_t wide, music, sfx, ghost, readout, track, paint, side; int32_t best[NTRK], cup[NCUP]; uint16_t split[NTRK][5]; } Save;
extern Save sv; extern bool sv_ok;
void save_load(void); void save_store(void); void ghost_load(int track, Ghost *g); void ghost_store(int track, const Ghost *g);

// ---- snd.c
enum { S_MOVE, S_OK, S_BACK, S_BEEP, S_GO, S_GATE, S_FINISH, S_MEDAL, S_BOOST, S_LAND, S_HIT, S_N };
void snd_init(void); void snd_update(void); void snd_play(int id, float vol); void snd_music(int id); void snd_car(const Car *c, bool gas); void snd_quiet(void);

// ---- menu.c
void menu_run(void);

// ---- diag.c
enum { SEC_SIM, SEC_SND, SEC_CLEAR, SEC_SKY, SEC_GROUND, SEC_TRACK, SEC_SCENE, SEC_CAR, SEC_HUD, SEC_N };
enum { OFF_GROUND = 1, OFF_SCENE = 2, OFF_FILL = 4, OFF_HUD = 8, OFF_SOUND = 16, OFF_CARS = 32, OFF_AUTO = 64 };
extern int off, bench; extern uint32_t sec_us[SEC_N];
void diag_wait(void); void diag_begin(int steps); void diag_gpu(void); void diag_end(void); void sec(int s); void bench_run(void); void bench_page(void);
