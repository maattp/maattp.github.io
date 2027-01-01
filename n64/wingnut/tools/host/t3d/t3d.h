#pragma once
#include <libdragon.h>
typedef struct { int16_t posA[3]; uint16_t normA; int16_t posB[3]; uint16_t normB; uint32_t rgbaA, rgbaB; int16_t stA[2], stB[2]; } T3DVertPacked;
typedef struct { float m[4][3]; } T3DMat4FP; typedef struct { float v[3]; } T3DVec3;
enum { T3D_FLAG_DEPTH = 1, T3D_FLAG_TEXTURED = 2, T3D_FLAG_SHADED = 4, T3D_FLAG_CULL_FRONT = 8, T3D_FLAG_CULL_BACK = 16, T3D_FLAG_NO_LIGHT = 1<<16 };
void t3d_vert_load(const T3DVertPacked *v, uint32_t off, uint32_t n); void t3d_tri_draw(uint32_t a, uint32_t b, uint32_t c); void t3d_quad_draw_unindexed(uint32_t base, uint32_t n); void t3d_tri_draw_strip(int16_t *ix, int n); void t3d_matrix_set(const T3DMat4FP *m, bool mulit); void t3d_matrix_push(const T3DMat4FP *m); void t3d_matrix_push_pos(int n); void t3d_matrix_pop(int n); void t3d_state_set_drawflags(uint32_t f);
#define t3d_tri_draw_strip_and_sync t3d_tri_draw_strip
#define t3d_tri_sync() ((void)0)
#define t3d_indexbuffer_convert(i, n) ((void)0)
#define t3d_fog_set_enabled(x) ((void)0)
#define t3d_fog_set_range(a, b) ((void)0)
#define t3d_light_set_ambient(a) ((void)(a))
#define t3d_light_set_directional(i, c, d) ((void)(c), (void)(d))
#define t3d_light_set_count(n) ((void)0)
#define t3d_vec3_norm(v) ((void)(v))
