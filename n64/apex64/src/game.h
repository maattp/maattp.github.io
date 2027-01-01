#pragma once
#include <libdragon.h>
#include <t3d/t3d.h>
#include <t3d/t3dmath.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>

#define SCRW 320
#define SCRH 240
#define FBS 3
#define WU 16.0f                    // render units per metre
#define NCARS 8
#define NTRACKS 7
#define NEVENTS 11
#define MAXRACE 6
#define STEP (1.0f/120.0f)
#define ARRAY_LEN(a) ((int)(sizeof(a)/sizeof((a)[0])))
#define CLAMPF(x,a,b) ((x)<(a)?(a):(x)>(b)?(b):(x))
#ifndef PI
#define PI 3.14159265f
#endif

typedef fm_vec3_t vec3;
static inline float sqf(float x) { return x*x; }
static inline float lerpf(float a, float b, float t) { return a+(b-a)*t; }
static inline float wrapa(float a) { while (a > PI) a -= 2*PI; while (a < -PI) a += 2*PI; return a; }
static inline float frandf(void) { return (float)(rand() & 0x7fff)/32767.0f; }

// ------------------------------------------------------------------ gfx.c
enum { M_ROAD, M_CURB, M_GRASS, M_DIRT, M_WALL, M_RAIL, M_ROCK, M_WATER, M_CROWD, M_BLDG0, M_BLDG1, M_SOLID, M_CHECKER, M_CHEVRON,
       M_AD0, M_AD1, M_AD2, M_AD3, M_AD4, M_AD5, M_GARAGE, M_LINE, M_TREE, M_GLOW, M_START, M_COUNT };

typedef struct { uint32_t vert, idx; uint8_t nv, last; uint16_t ni; uint32_t pad; } Batch;
typedef struct { uint16_t mat, n; uint32_t off; } PartTab;

typedef struct {
    vec3 pos, target; float fov, roll, near;          // near plane in metres: as far out as the view allows, the depth buffer needs it
} Camera;

extern T3DViewport vp;
// The part of the screen being drawn. Alone it is the whole screen; with two players each has half, with shorter sight and coarser detail (race.c, set_view).
typedef struct { int y, h, id; bool split; float fog, far; } View;      // fog: share of the circuit's viewing distance; far: how much farther than it is a thing counts when its detail is chosen
extern View view;
extern Camera cam;
extern int frame_no, frame_idx;
extern int stat_tris; extern bool gfx_mirror; extern float HX;     // HX: horizontal squeeze of sprites and text, .75 on a 16:9 screen
extern sprite_t *spr_smoke, *spr_glow, *spr_shadow, *spr_flare, *spr_ghost, *spr_beam;

void gfx_init(void);
void gfx_wait(void); void gfx_clear_z(void); float gfx_sun_seen(float x, float y); void *gfx_spare(size_t *bytes);                        // waits for a free frame buffer; call before reading the controller
void gfx_begin(void);                       // attach, new frame
void gfx_camera(const Camera *c); extern vec3 gfx_eye;           // sets up vp with fog range of the theme
void gfx_end(void);
T3DMat4FP *gfx_mat(void);                   // per-frame matrix
T3DVertPacked *gfx_verts(int n);            // per-frame vertices (n even)
void gfx_fix_parts(void *base, const PartTab *t, int n);
void gfx_draw_part(void *base, const PartTab *t);
void gfx_cut(void);          // the RDP goes on in the next buffer
void gfx_fresh(void);        // a list of its own was just run, which does the same
void gfx_mat_trs(T3DMat4FP *m, const float R[9], vec3 pos, float s);
sprite_t *load_spr(const char *name);
bool gfx_project(vec3 p, float *x, float *y, float *w);
void quad_vert(T3DVertPacked *v, int i, vec3 p, float s, float t, uint32_t rgba);
// flat-shaded billboards; mode: 0 alpha blend, 1 glow
void bb_begin(sprite_t *s, bool decal);
void bb_draw(vec3 p, float size, color_t c);
void bb_end(void);

// ------------------------------------------------------------------ track.c
#define TF_CURBL 1
#define TF_CURBR 2
#define TF_TUNNEL 4
#define TF_GRAVELL 8
#define TF_GRAVELR 16
typedef struct { float x, y, z; int16_t rx, rz, bank; uint8_t w, light; uint16_t wl, wr; int16_t o, k; uint16_t flags; } Sample;

typedef struct { float x, y, z, r; uint16_t n[3], pad; uint32_t o[3]; float base; uint32_t pad2[2]; } Chunk;       // base: height of the road there; three levels of detail; 48 bytes, so the vertices after it stay aligned for DMA
typedef struct { float x, y, z; uint16_t at, pad; } TvCam;
typedef struct { char magic[4]; uint16_t ns, nc; float ds, len; uint32_t smp, cams, ncams; float w0, sun[3], w1, w2, w3; uint32_t pvs, pad; } TrackHdr;      // w: the water lies in x w0..w1, z w2..w3; all zero if it goes all the way round

typedef struct {
    const char *name, *file, *place, *desc; int laps; float len_km;
    int theme;                       // 0 park 1 alp 2 coast 3 city at night 4 city by day
    const char *tree, *line, *b0, *b1, *road; int look; color_t sea;             // look: number of the panorama and reflection pictures; sea: alpha 0 if there is none
    color_t fog, sky0, sky1, sky2, ground; float fog0, fog1;
    float amb[3], sun[3];
    color_t envlo, envhi; float refl;
} TrackInfo;
extern const TrackInfo TRACKS[NTRACKS];

typedef struct {
    const TrackInfo *inf; int id;
    TrackHdr *h; Sample *s; Chunk *c; TvCam *cams;
    int ns; float ds, len;
    vec3 sun;
} Track;
extern Track trk;

void track_load(int id);
void track_free(void);
void track_draw_sky(void);
void track_draw(void);
void track_light(float light, float glow);
void track_flare(void);

typedef struct { int i; float t, s, d; } TPos;     // sample, fraction, distance along lap, lateral (right +)
void track_locate(TPos *p, float x, float z, bool full);
bool track_sees(const TPos *p);                          // after track_draw: false if the circuit hides a car there from the camera
typedef struct { float y, slope, bank, fx, fz, rx, rz, w, wl, wr, light; int flags; } Surf;
void track_surf(const TPos *p, Surf *o);
float track_height(const Surf *s, float d);
void track_point(float s, float d, float dy, vec3 *out, float *heading);
void track_minimap(int x, int y);                       // the picture, in the instruments' mode
void track_minimap_dots(int x, int y);                  // start line and cars, in flat mode

// ------------------------------------------------------------------ car.c
#include "cars_gen.h"
enum { DRV_FF, DRV_FR, DRV_MR, DRV_4WD };
typedef struct {
    const char *id, *make, *name, *blurb;
    int drive, hp, year, mass, price, engine;        // engine: sample set
    float tq, rpm_tq, rpm_pw, redline;               // Nm, rpm
    int gears; float gear[6], final;
    float weightf, cgh, cda, down, grip;
    int tach; uint32_t paint[6], accent;
} CarSpec;
extern const CarSpec CARS[NCARS];

typedef struct { uint8_t engine, tyre, weight, susp; } Tune;

typedef struct { uint32_t from[4], shiny; } PartVis;                 // camera directions (32 bits) per distance that can see the part
typedef struct { uint8_t *data, *mesh; PartTab *parts; PartVis *vis; int nparts; uint8_t *skin[4]; } CarModel;
typedef struct {
    int car; uint16_t *pal, *palw; rspq_block_t *skin[3];
} CarLook;
CarModel *car_model(int id);
void car_models_free(void);
void car_look_init(CarLook *l, int car, uint32_t paint);
void car_look_free(CarLook *l);

typedef struct {
    vec3 pos; float yaw, pitch, roll;                 // body attitude in the world
    float steer, spin[4], drop[4];                    // wheel state (drop: wheel height relative to the body)
    float speed, rpm, light, throttle, skid; bool brake, reverse; float ground_n[3];
} CarPose;
void car_basis(float yaw, float pitch, float roll, float R[9]);
void car_draw(const CarLook *l, const CarPose *p, int lod, bool reflect, const uint8_t amb[4], const uint8_t sun[4], bool fog, bool wheels);
void car_shadow(const CarLook *l, const CarPose *p, int alpha);
void car_lights(const CarLook *l, const CarPose *p, bool night, bool replay);
void car_env(int theme, float scroll);                // selects the reflection map

// ------------------------------------------------------------------ phys.c
typedef struct { float steer, throttle, brake; bool handbrake; int shift; } Ctrl;
typedef struct {
    const CarSpec *sp; const CarGeo *g; Tune tune;
    float mass, inertia, power, grip, cda, down, final;
    float x, z, yaw, vx, vz, r;                       // world velocity, yaw rate
    float u, v;                                       // body frame speed: forward, left
    float ax, ay, steer, w[4], ang[4], slip[4], sat[4];
    float rpm, clutch_t, shift_t, turbo; int gear;
    float pitch, roll, pv, rv, y, heave;
    bool autobox, abs, tcs, assist; float throttle, brake, pthr, pbrk;     // p...: pedal positions
    TPos tp; Surf sf; float skid, rough; int offroad; float hit; float draft;
    CarPose pose;
} Phys;
#define STEER_OVER .175f                              // full stick, radians beyond the angle the corner needs
void phys_init(Phys *p, int car, Tune t, float s, float d);
void phys_step(Phys *p, const Ctrl *c, float DT);
void phys_pose(Phys *p);
void phys_collide(Phys *a, Phys *b);
float phys_torque(const CarSpec *s, float rpm);
int phys_hp(int car, Tune t);
int phys_mass(int car, Tune t);
int phys_rating(int car, Tune t);

// ------------------------------------------------------------------ race.c
enum { MODE_RACE, MODE_TRIAL, MODE_CAREER, MODE_ATTRACT };
typedef struct {
    int mode, track, laps, car, ncars; uint32_t paint; Tune tune; float skill; int rivals[MAXRACE]; int pool, players;       // players 2: split screen, rivals[0] is the second player's car
    uint32_t paint2;
    const char *title;
} RaceSetup;
typedef struct { int pos; int time_ms, best_ms; bool newbest, quit; } RaceResult;
typedef struct {
    Phys p; CarLook look; bool ai, done; float prog; int lap; int finish_ms, lap_start, best, last; int place; float aggr, off, spd; uint16_t *prof;
    float stuck; const char *name; int car; uint32_t paint;
} Racer;
extern Racer rc[MAXRACE]; extern int nrc, race_ms, humans;
RaceResult race_run(const RaceSetup *s);
void build_profile(Racer *r, float skill);
float line_at(float s);
void ai_drive(Racer *r, Ctrl *c, float dt);
void fmt_time(char *b, int ms);

// ------------------------------------------------------------------ fx.c
void fx_reset(void);
void fx_update(float dt);
void fx_smoke(vec3 p, vec3 v, float size, float life, color_t c);
void fx_skid(int car, int wheel, vec3 p, vec3 side, float a);
void fx_draw(void);

// ------------------------------------------------------------------ hud.c
enum { F_SMALL = 1, F_BIG, F_MED, F_NUM };
enum { ST_WHITE, ST_GREY, ST_RED, ST_YEL, ST_DARK, ST_GREEN, ST_CYAN };
void hud_init(void);
void txt(int font, int style, int align, float x, float y, const char *fmt, ...) __attribute__((format(printf, 6, 7)));
void fill(int x0, int y0, int x1, int y1, color_t c);
void slant(float x0, float y0, float x1, float y1, float k, color_t c);
void hud_race(const Racer *me, int laps, int mode, int best_ms, float msg_t, const char *msg);
void hud_split(const Racer *me, int laps, float msg_t, const char *msg);      // half a screen: the current view
void hud_2d(void), hud_flat(color_t c), hud_tex(color_t c);
void txt_hold(void), txt_flush(void);                  // in between, txt() only collects: everything is then drawn sheet by sheet

// ------------------------------------------------------------------ audio.c
enum { SFX_MOVE, SFX_OK, SFX_BACK, SFX_BEEP, SFX_GO, SFX_HIT, SFX_SHIFT, SFX_BLOW, SFX_CASH, SFX_COUNT };
void snd_init(void);
void snd_update(void);
void snd_sfx(int id, float vol);
void snd_music(int id);                               // -1 off, 0 menu, 1.. race tracks, 9 results
void snd_engine_start(int engine, int rival_engine, bool duel);
void snd_second(float rpm, float throttle, float vol, float redline);    // the other player's engine, on the rival's channel
void snd_engine(float rpm, float throttle, float vol, float redline);
void snd_rival(float rpm, float thr, float vol, float pan);
void snd_loops(float skid, float wind, float rough);
void snd_engine_stop(void);

// ------------------------------------------------------------------ save.c
typedef struct {
    uint32_t magic, credits;
    uint8_t owned, cur, opt_auto, opt_abs, opt_tcs, opt_assist, opt_music, opt_sfx, opt_mph, opt_cam;
    uint8_t paint[NCARS]; Tune tune[NCARS];
    uint8_t cup[8];                                   // best finishing place per event
    uint8_t opt_diag, opt_wide;                         // were padding, always 0 in older saves
    int best[4]; uint8_t bestcar[4];                    // the circuits of the first releases; use save_best()
    uint16_t wins, races; uint32_t check;
} Save;
typedef struct { uint32_t magic; int best[NTRACKS-4]; uint8_t bestcar[NTRACKS-4], cup[NEVENTS-8], pad[6]; uint32_t check; } SaveMore;
extern Save sv;
int *save_best(int track); uint8_t *save_bestcar(int track), *save_cup(int event);
void save_load(void);
void save_write(void);

// ------------------------------------------------------------------ menu.c
void menu_run(void);

// ------------------------------------------------------------------ diag.c
#define BUILD 13                                      // shown in the readout: bump with every ROM that is released
enum { DG_SKY = 1, DG_TREES = 2, DG_HUD = 4, DG_FILL = 8, DG_SPLIT = 16, DG_REFLECT = 32, DG_GROUND = 64, DG_NARROW = 128 };   // SPLIT is not a saving: it finishes each part before starting the next, to time them apart
typedef struct { int run, total, off; bool race; const char *label; } Diag;      // run > 0: benchmark in progress; off: DG_ things switched off
extern Diag diag; extern uint32_t prof_t, prof_acc[16]; extern float prof_us[16];
void diag_reset(void);
void diag_wait(void);
void diag_begin(void);
void diag_end(void);
void diag_show(void);
void diag_mark(void);
void diag_store(void);
bool diag_bench(void);
bool diag_have(void);
void diag_results(void);
const char *diag_system(void);
#define AA_ON AA_STANDARD
#define AA_LAND AA_REDUCED      // smooths outlines only and does not read the picture back
#ifdef TEST_SCENE
extern int test_osd;
#else
enum { test_osd = 0 };
#endif
#define PROF_SYNC() do { if (test_osd & 2 || diag.off & DG_SPLIT) rspq_wait(); } while (0)
#define PROF_START() (prof_t = TICKS_READ())
#define PROF(i) do { PROF_SYNC(); uint32_t n_ = TICKS_READ(); prof_acc[i] += TICKS_DISTANCE(prof_t, n_); prof_t = n_; } while (0)
