// Simulation shared by the game and the PC tools (tools/sim.c): tracks, arenas, karts, items, drivers. No libdragon in here.
#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define PI 3.14159265f
#define DT (1/60.0f)
typedef struct { float x, y, z; } V3;
static inline V3 v3(float x, float y, float z) { return (V3){x, y, z}; }
static inline V3 add(V3 a, V3 b) { return (V3){a.x+b.x, a.y+b.y, a.z+b.z}; }
static inline V3 sub(V3 a, V3 b) { return (V3){a.x-b.x, a.y-b.y, a.z-b.z}; }
static inline V3 mul(V3 a, float k) { return (V3){a.x*k, a.y*k, a.z*k}; }
static inline V3 mad(V3 a, V3 b, float k) { return (V3){a.x+b.x*k, a.y+b.y*k, a.z+b.z*k}; }
static inline float dot(V3 a, V3 b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
static inline V3 cross(V3 a, V3 b) { return (V3){a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }
static inline float len(V3 a) { return sqrtf(dot(a, a)); }
static inline V3 norm(V3 a) { float l = len(a); return l > 1e-6f ? mul(a, 1/l) : v3(0, 1, 0); }
static inline V3 lerp3(V3 a, V3 b, float t) { return mad(a, sub(b, a), t); }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float mixf(float a, float b, float t) { return a+(b-a)*t; }
static inline float smooth(float t) { t = clampf(t, 0, 1); return t*t*(3-2*t); }
static inline V3 turn(V3 v, V3 n, float a) { float s = sinf(a), c = cosf(a); return add(add(mul(v, c), mul(cross(n, v), s)), mul(n, dot(n, v)*(1-c))); }     // about a unit axis
extern uint32_t rng; static inline float rnd(void) { rng = rng*1664525+1013904223; return (rng>>8)/16777216.f; }

// ---- tracks: a closed road plus side roads, each a ribbon of cross-sections about 4 m apart
enum { F_WL = 1, F_WR = 2, F_GAP = 4, F_GLIDE = 8, F_MAG = 16, F_ICE = 32, F_TUN = 64, F_BRIDGE = 128, F_CLL = 256, F_CLR = 512, F_MUD = 1024, F_W = 3, F_CL = 768 };   // wall left, right; no road; glider launch; road that holds you; slippery; tunnel; no hillside below; cliff left, right; slow
typedef struct { int16_t x, z, y; uint8_t hw; int16_t bank; uint8_t sl, sr; uint16_t fl; } Cp;       // control point: half width and shoulders in quarter metres, flags hold until the next one
enum { O_PAD, O_RAMP, O_RING, O_BOX, O_NUTS, O_HAZ, O_KINDS };
typedef struct { uint8_t kind, rib; float at, lat; int8_t n; float par; } ObjDef;     // at: control point number and fraction; lat: -1..1 across the road; n: how many; par: hazards: seconds per sweep, 0 stands still
typedef struct { const Cp *cp; int n; float a, b, cut; } Branch;            // leaves the main road at control point a, returns at b
typedef struct { const char *name; uint8_t theme, music; const Cp *cp; int ncp; Branch br[2]; int nbr; const ObjDef *ob; int nob; } TrackDef;
#define NTRK 8
#define NRIB 3
#define MAXS 400
typedef struct { V3 p, r, n, t; float s, hw, sl, sr; uint16_t fl; } Smp;                // centre, right, up, along
typedef struct { int n; bool loop; float len, a, b, cut; Smp s[MAXS+1]; float cps[64]; } Rib;            // a, b: where on the main road this one starts and ends, metres
extern const TrackDef TRACKS[NTRK];
typedef struct { uint8_t kind, rib; int16_t idx; float s, lat, par, ph; V3 p; } Obj;              // placed objects, metres
#define RING_H 3.2f
#define CUT_GAP 4        // samples: the gap at the start of a short cut, which only its ramp gets a kart across
#define VEIL_AT(r) ((r)->cut+CUT_GAP*4-1.5f)          // on the far side of that gap hangs a curtain of leaves, snow or steam that hides the road behind it. Karts fly through it
#define HAS_VEIL(id) (0x7F>>(id) & 1)
#define MAXOBJ 220
typedef struct { int id, nrib, nobj; Rib r[NRIB]; Obj o[MAXOBJ]; } Track;
extern Track T;
void track_build(int id);

// ---- arenas: a grid of square tiles with heights and ramps
#define NARENA 4
#define GRID 16
#define TILE ((float)AR->tile)        // metres
#define STOREY 3.6f
#define NODES (GRID*GRID*2)         // a place to stand: the ground of a tile, or GRID*GRID more for the deck above it
typedef struct { const char *name; uint8_t theme, tint, tile; const char *h[GRID], *k[GRID], *d[GRID]; } ArenaDef;     // h: height 0-4; k: '.' floor, ^ v < > ramp up to the next storey, o item box, x nothing, s start, d: a deck one can drive on and under, 1-4 its height, a-d the same with an item box, A-D with a boost lane in each direction
extern const ArenaDef ARENAS[NARENA]; extern const ArenaDef *AR;              // AR: the arena in use, or NULL on a track
float arena_h(float x, float z, float y, V3 *n); // height of the floor for somebody at height y (below a deck or on it; -99 the ground); n may be NULL
float arena_deck(int tile);                      // height of the deck over a tile, or -99
int arena_tile(float x, float z);                // index or -1
int arena_node(V3 p); bool arena_lanes(int t), arena_along(int t);
V3 arena_mid(int node);
int arena_step(int node, int dir);               // where a kart gets by driving to the next tile (0 +x, 1 -x, 2 +z, 3 -z), or -1
void arena_build(int id);

// where something is
typedef struct { int8_t rib; int16_t idx; float t, lat, h, s, hw, el, er; V3 c, r, n, f; uint16_t fl; bool road; } Pos;       // h: above the surface; road: there is a surface here; el, er: distance to the edges
void pos_init(Pos *g, int rib, float s);          // s: metres along that ribbon
void pos_find(Pos *g, V3 p);                     // follows p from where it was
float pos_main(const Pos *g);                    // metres along the main road
V3 rib_at(int rib, float s, float lat, float h);        // a point in the world
int rib_idx(int rib, float s, float *t);

// ---- karts
#define NKART 8
#define NDRV 8
#define NBODY 6
typedef struct { const char *name; int8_t spd, acc, wgt, hnd; } Stat4; extern const Stat4 DRIVERS[NDRV], BODIES[NBODY];
enum { IT_NONE, IT_TURBO, IT_TURBO3, IT_GREASE, IT_HUB, IT_HUB3, IT_HORNET, IT_BARREL, IT_BUBBLE, IT_SPLAT, IT_HORN, IT_STAR, IT_STORM, IT_KING, IT_ROCKET, IT_N };
extern const char *const ITEMS[IT_N];
typedef struct { float steer, pitch; bool gas, brake, drift, item, look; } Input;       // pitch: stick, +1 pulled back
enum { EV_HOP = 1, EV_MT = 2, EV_BOOST = 4, EV_LAND = 8, EV_WALL = 16, EV_BUMP = 32, EV_TRICK = 64, EV_GLIDE = 128, EV_HIT = 256, EV_NUT = 512, EV_BOX = 1024, EV_THROW = 2048, EV_FALL = 4096, EV_LAP = 8192, EV_FIN = 16384, EV_BLOCK = 32768, EV_POP = 65536, EV_SPLAT = 1<<17, EV_STORM = 1<<18, EV_STAR = 1<<19, EV_HORN = 1<<20, EV_ROCKET = 1<<21, EV_OUT = 1<<22, EV_GOT = 1<<23, EV_SLIP = 1<<24, EV_KING = 1<<25, EV_CUT = 1<<26, EV_ZAP = 1<<27, EV_VEIL = 1<<28, EV_MISS = 1<<29 };          // ZAP: made small or painted, but not hit
typedef struct {
    Pos g; V3 p, v, f, up; Input in, was; uint32_t ev; uint8_t id, drv, body; bool human, gnd, drift, glide, out, itwas; int8_t dd;        // dd: which way the drift goes
    float vmax, acc, wgt, hnd, steer, charge, boost, air, trick, hop, tspin, spin, tumble, star, shrink, bubble, rocket, splat, inv, cut, resp, slip, launch, roll, mag, scrape, held_t, roul; int lvl;
    int nuts, lap, rank, balloons, score; float dist, safe, best, last, lap0, fin; bool done; uint8_t item[2], cnt[2], held, hitby, hitw;
    // drivers' brains
    float pace, lane, lane_t, ai_t, skill, stuck, rev, use_t, calm; int8_t want; int16_t goal;
} Kart;
extern Kart K[NKART]; extern int nk;
void kart_init(Kart *k, int id, int drv, int body, bool human);
void kart_step(Kart *k);
float kart_leap(const Kart *k, float s, float u); bool kart_hit(Kart *k, int hard, int by, int with);          // 0 spin, 1 blown up; false if it did nothing
void kart_boost(Kart *k, float secs); void kart_trick(Kart *k);
#define TRICK_T .6f          // how long the turn in the air takes
V3 kart_right(const Kart *k);

// ---- loose things on the road
enum { E_FREE, E_GREASE, E_HUB, E_HORNET, E_BARREL, E_KING, E_BLAST };
typedef struct { uint8_t kind, owner; int8_t target; uint8_t armed; float life, age, rad; V3 p, v; Pos g; } Ent;
#define NENT 48
extern Ent E[NENT]; extern float box_t[MAXOBJ]; V3 haz_pos(const Obj *o, V3 *vel);          // box_t: seconds until a box or nut is back
typedef struct { V3 p; float t; } ABox; extern ABox abox[24]; extern int nabox;             // arena boxes
void items_reset(void); void items_step(void); void item_use(Kart *k); void item_give(Kart *k); bool item_used(int it);

// ---- the race
enum { M_RACE, M_TRIAL, M_BATTLE };
typedef struct { int mode, track, laps, cls, steps, count; float clock; bool over, last; int nhuman; uint32_t seed; } Race;     // count: 60ths until the start
extern Race R;
typedef struct { uint8_t drv, body; bool human; } Entry;
void race_init(int mode, int track, int laps, int cls, const Entry *e, int n, uint32_t seed);
void race_step(const Input *human);              // one 60th of a second; input for each human kart
Input ai_drive(Kart *k);
extern const float CLASS_V[3];
#define BATTLE_SECS 150
