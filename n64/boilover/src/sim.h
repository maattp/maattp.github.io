// The kitchen itself: no drawing, no sound, no console calls, so tools/sim.c can run it on a PC. One step is 1/60 s. Lengths are tiles; x right, z towards the camera.
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <math.h>
#include <string.h>
#define MAXW 14
#define MAXH 8
#define MAXST 72
#define MAXCH 4
#define MAXGR 3
#define NLOOSE 12
#define NDISH 11
#define STEP (1/60.f)
typedef struct { float dx, dz, hold, move, phase; } Motion;
typedef struct { float x, dir, period, phase; } Lane;
typedef struct { const char *name, *hint; uint8_t w, h, theme, fall; float slip; int time, gap, patience, versus; uint8_t menu[NDISH]; const char *map[MAXH], *grp[MAXH]; int ngr; Motion mo[MAXGR]; int ncar; Lane car[2]; float cam[4]; } LevelDef;

enum { I_NONE, I_TOMATO, I_ONION, I_MUSH, I_LETTUCE, I_MEAT, I_BUN, I_CHEESE, I_POTATO, I_FISH, NING };
enum { C_LETTUCE, C_TOMATO, C_CHEESE, C_BUN, C_PATTY, C_CHIPS, C_FISH, C_STOM, C_SONI, C_SMUS, NCOMP };
enum { K_NONE, K_ING, K_PLATE, K_POT, K_PAN, K_BASKET, K_EXT, NKIND };
enum { T_COUNTER, T_BOARD, T_STOVE, T_FRYER, T_SINK, T_RACK, T_HATCH, T_RETURN, T_TRASH, T_CRATE, T_BELT, T_WALL };
enum { D_SALAD, D_TSALAD, D_CSALAD, D_STOM, D_SONI, D_SMUS, D_BURGER, D_CBURGER, D_LBURGER, D_CHIPS, D_FCHIPS };
// kind decides what the rest means. Ingredient: ing, chopped, t = how far chopped. Plate: comps, dirty, n = height of the stack. Pot, pan, basket: ing, n pieces, t = seconds cooked, burnt.
typedef struct { uint8_t kind, ing, chopped, n, dirty, burnt; uint16_t comps; float t; } Item;
typedef struct { uint8_t type, ing, grp, team, dir; int8_t cx, cz, next; Item it; float fire, heat, belt, pop; } Station;
typedef struct { float mx, mz; bool a, b, bh, dash; int8_t want; } Input;          // want: bots name the station they mean, +1
typedef struct {
    float x, z, vx, vz, fx, fz, dvx, dvz;      // f: facing, dv: what is left of a dash
    float dash_cd, dead, fall, act_t, pop, throw_t, hurt, hey, walk, sx, sz; Item hold; int8_t tgt, tloose, act; uint8_t team, sgrp, spray; bool onfloor;
} Chef;                                         // act: station being chopped or washed at, or -1
typedef struct { Item it; float x, y, z, sx, sz, dx, dz, t, T; bool on, fly; int8_t who, dst; } Loose;
typedef struct { uint8_t dish; float t, max; int id; } Order;
typedef struct { Order ord[5]; int n, next, score, tips, combo, served, lost, best; float spawn, ret[8]; int nret; } Team;
enum { EV_NONE, EV_PICK, EV_PUT, EV_CHOP, EV_CHOPPED, EV_ADD, EV_POUR, EV_THROW, EV_CATCH, EV_LAND, EV_DASH, EV_STEP, EV_DENY, EV_TRASH, EV_SERVE, EV_WRONG, EV_ORDER, EV_LOST, EV_DONE, EV_WARN, EV_FIRE, EV_OUT, EV_SPRAY, EV_FALL, EV_HIT, EV_BACK, EV_HONK, EV_VENT, EV_WASH, EV_WASHED, EV_PLATE, EV_HEY, EV_SPLASH };
typedef struct { uint8_t type; int8_t who; float x, z; int a; } Event;
typedef struct {
    const LevelDef *lv; int nst, nch, nteam; Station st[MAXST]; int8_t at[MAXH][MAXW]; uint8_t flo[MAXH][MAXW], grp[MAXH][MAXW]; float gx[MAXGR+1], gz[MAXGR+1], gvx[MAXGR+1], gvz[MAXGR+1];
    Chef ch[MAXCH]; Loose lo[NLOOSE]; Team tm[2]; uint8_t seq[64]; float t, left; bool sink; uint32_t rng; Event ev[48]; int nev; float handi;      // handi: order pace for the number of chefs
} World;
extern World w; extern const int nlevel, ncoop; extern const LevelDef *LV(int i);
extern const uint16_t RECIPE[NDISH]; extern const uint8_t WORTH[NDISH];
void sim_start(const LevelDef *l, int nch, uint32_t seed);
void sim_step(const Input in[MAXCH]);           // events since the last step are in w.ev
int chef_act(Chef *c, Station *s, bool dry);    // what A does: 0 = nothing
int throw_dst(const Chef *c, float fx, float fz);      // where B would send what is held, facing that way: a station, -1 a chef, -2 just the floor
int drop_on(Item *h, Station *s, bool dry);
bool item_done(const Item *i); float item_need(const Item *i); int item_comp(const Item *i);
bool can_add(const Item *v, const Item *i); bool choppable(const Item *i);
void st_pos(const Station *s, float *x, float *z); void st_item_pos(const Station *s, float *x, float *z);
int vent_state(int x, int z);                   // 0 quiet, 1 about to, 2 burning
bool car_pos(int i, float ahead, float *z);
int floor_under(float x, float z);              // -1 nothing, else the group of the floor
void group_at(int g, float t, float *x, float *z);
float clock_speed(void);
void bot_reset(void); void bot_think(int i, Input *in, float skill);
