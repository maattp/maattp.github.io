// Just enough of libdragon and Tiny3D to run the drawing code on a PC: tools/cost.c records what would be sent to the graphics chip.
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <assert.h>
#include <malloc.h>
typedef struct { uint8_t r, g, b, a; } color_t;
#define RGBA32(r, g, b, a) ((color_t){(uint8_t)(r), (uint8_t)(g), (uint8_t)(b), (uint8_t)(a)})
typedef struct Block rspq_block_t; typedef struct { const void *buffer; int w, h, fmt; } surface_t;
typedef struct { struct { float translate; int scale_log; float repeats; bool mirror; } s, t; } rdpq_texparms_t;
typedef struct { uint32_t a:1, b:1, start:1, d_up:1, d_down:1, d_left:1, d_right:1, z:1, l:1, r:1, c_up:1, c_down:1, c_left:1, c_right:1; } joypad_buttons_t; typedef struct { int stick_x, stick_y; joypad_buttons_t btn; } joypad_inputs_t;
#define assertf(x, ...) do { if (!(x)) { printf(__VA_ARGS__); puts(" assert"); abort(); } } while (0)
#define debugf printf
#define TICKS_READ() 12345u
#define data_cache_hit_writeback(a, n) ((void)0)
#define fm_sinf sinf
#define fm_cosf cosf
#define malloc_uncached_aligned(a, n) memalign(a, n)
#define malloc_uncached malloc
#define free_uncached free
void rspq_block_begin(void); rspq_block_t *rspq_block_end(void); void rspq_block_run(rspq_block_t *b); void rspq_block_free(rspq_block_t *b); void rdpq_tex_upload(int t, const surface_t *s, const rdpq_texparms_t *p); void host_mode(int what, int v); void host_prim(color_t c);
#define rspq_wait() ((void)0)
#define rspq_flush() ((void)0)
#define surface_make_linear(p, f, w, h) ((surface_t){(p), (w), (h), (f)})
#define NOP(...) ((void)0)
#define rdpq_sync_pipe NOP
#define rdpq_sync_load NOP
#define rdpq_sync_tile NOP
#define rdpq_mode_begin NOP
#define rdpq_mode_end NOP
#define rdpq_set_mode_standard() host_mode(0, 0)
#define rdpq_mode_dithering NOP
#define rdpq_mode_antialias NOP
#define rdpq_mode_filter NOP
#define rdpq_mode_persp NOP
#define rdpq_mode_tlut NOP
#define rdpq_mode_alphacompare NOP
#define rdpq_mode_zmode(m) host_mode(3, 1)
#define rdpq_mode_zbuf(c, w) host_mode(1, (c) | (w)<<1)
#define rdpq_mode_combiner(c) host_mode(2, c)
#define rdpq_mode_blender(b) host_mode(4, b)
#define rdpq_tex_upload_tlut NOP
#define rdpq_set_fog_color NOP
#define rdpq_set_prim_color(c) host_prim(c)
#define rdpq_set_scissor NOP
#define rdpq_texture_rectangle_scaled NOP
#define rdpq_mode_zoverride NOP
#define RDPQ_COMBINER_SHADE 1
#define RDPQ_COMBINER1(a, b) 2
#define RDPQ_COMBINER_FLAT 3
#define RDPQ_BLENDER(x) 1
#define RDPQ_BLENDER_MULTIPLY 2
enum { TILE0, FMT_CI4, FMT_I4, FMT_IA8, FMT_RGBA16, FILTER_BILINEAR, AA_NONE, DITHER_SQUARE_SQUARE, TLUT_RGBA16, TLUT_NONE, ZMODE_DECAL, JOYPAD_AXIS_STICK_Y }; 
#define REPEAT_INFINITE 1e9f
#define joypad_poll NOP
#define joypad_get_inputs(p) ((joypad_inputs_t){0})
#define joypad_get_buttons_pressed(p) ((joypad_buttons_t){0})
#define joypad_get_axis_pressed(p, a) 0
#define joypad_is_connected(p) true
#define joypad_get_rumble_supported(p) false
#define joypad_set_rumble_active NOP
