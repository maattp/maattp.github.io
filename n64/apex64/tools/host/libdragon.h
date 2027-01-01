// Just enough of libdragon and tiny3d for src/{phys,road,ai}.c to run on a PC (see tools/sim.c).
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <math.h>
typedef union { struct { float x, y, z; }; float v[3]; } fm_vec3_t;
typedef struct { uint8_t r, g, b, a; } color_t;
typedef struct sprite_s sprite_t; typedef struct rspq_block_s rspq_block_t; typedef struct { int x; } surface_t;
#define fm_sinf sinf
#define fm_cosf cosf
#define fm_atan2f atan2f
#define fm_fmodf fmodf
static inline void fm_sincosf(float a, float *s, float *c) { *s = sinf(a); *c = cosf(a); }
