// Simulation shared by the game and the PC tools (tools/sim.c): tracks, car physics, autopilot. No libdragon in here.
#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#define PI 3.14159265f
#define DT (1/60.0f)
#define PHYS_VER 3              // bump when a change makes old times unfair: it wipes saved times and ghosts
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

// ---- tracks
#define NTRK 20
#define MAXS 1000               // samples per track
enum { F_WL = 1, F_WR = 2, F_BOOST = 4, F_GAP = 8, F_CP = 16, F_ICE = 32, F_MAG = 64, F_FIN = 128, F_W = 3 };
typedef struct { uint8_t op; int16_t len, yaw, pitch, roll, w; float dy; uint8_t fl; int16_t shift; int8_t ob; } Seg;       // ob: a block across the left half (-1), the right half (1) or the middle (2), or sliding from side to side (3)
typedef struct { const char *name; uint8_t theme, stars; float y0; const Seg *seg; int nseg; } TrackDef;
typedef struct { V3 p, r, n, t; float hw, s; uint8_t fl; int8_t ob, pad[2]; } Smp;       // road centre, right, up, along; the interval i..i+1 has flags fl
extern const TrackDef TRACKS[NTRK];
typedef struct { int id, n, ncp, cp[10], start, fin; float len; Smp s[MAXS]; float vlim[MAXS]; } Track;
extern Track T;
void track_build(int id);
static inline float ob_slide(const Smp *s, int step) { return s->ob == 3 ? sinf(step*(2*PI/210)+s->s*.05f)*s->hw*.68f : 0; }      // the same every run, so it can be learned
static inline void ob_span(const Smp *s, int step, float *lo, float *hi) { if (s->ob == 3) { float m = ob_slide(s, step); *lo = m-s->hw*.3f; *hi = m+s->hw*.3f; return; } *lo = s->ob == 1 ? .5f : s->ob == 2 ? -s->hw*.38f : -s->hw; *hi = s->ob == -1 ? -.5f : s->ob == 2 ? s->hw*.38f : s->hw; }

// ---- racing lines for the autopilot, made by tools/sim.sh opt
#define NCTL 128
#define CTL_M 24.0f             // metres between control points
typedef struct { int8_t off[NCTL], spd[NCTL]; } Line;
extern const Line LINES[NTRK];
extern const uint16_t AUTHOR_CS[NTRK];      // hundredths of a second
int medal_ms(int track, int medal);         // 0 bronze 1 silver 2 gold 3 author

// ---- car
typedef struct { float steer; bool gas, brake, drift; } Input;
typedef struct {
    V3 p, v, f, n; int idx; float t, lat, h, yaw, slip, air, land, scrape, dtime, boost, steer, spin;
    bool gnd, road, drift, done, lost; int cp; int steps; float fin;       // fin: finishing time in seconds, between two steps
} Car;
void car_reset(Car *c);
int car_step(Car *c, const Input *in);      // returns EV_ flags
enum { EV_CP = 1, EV_FIN = 2, EV_LAND = 4, EV_WALL = 8, EV_BOOST = 16, EV_JUMP = 32, EV_OFF = 64 };
Input car_auto(const Car *c, const Line *l);
static inline float car_s(const Car *c) { return T.s[c->idx].s+c->t*(T.s[c->idx+1].s-T.s[c->idx].s); }
