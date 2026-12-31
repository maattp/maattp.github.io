// Frames, camera, per-frame memory, letters. One graphics-chip cycle per pixel everywhere: see README, "Rendering rules".
#include "game.h"
#include <stdarg.h>
#include <malloc.h>
T3DViewport vp; Camera cam; int frame_no; float detail = 1; int stat_tris;
#define NMAT 24
#define NVERT 512
static T3DMat4FP *mats; static T3DVertPacked *dyn; static int nmat, nvert, fi;
static volatile int vis_n; static int vis_done;
static void on_vi(void) { vis_n++; }

void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE);
    rdpq_init(); t3d_init((T3DInitParams){});
    vp = t3d_viewport_create_buffered(FBS);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS); dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS);
    register_VI_handler(on_vi);
}
void gfx_resync(void) { vis_done = vis_n; }

int gfx_begin(void) {
    diag_wait(); surface_t *fb = display_get();
    int d = vis_n-vis_done, st = 1;                         // buffers let a frame start a little early or late; two behind is a missed frame
    if (d >= 2) st = d > 4 ? 4 : d;
    if (d > 6 || d < -2) vis_done = vis_n; else vis_done += st;
    diag_begin(st);
    frame_no++; fi = frame_no % FBS; nmat = nvert = 0; stat_tris = 0;
    rdpq_attach(fb, display_get_zbuf()); t3d_frame_start();
    return st;
}
void gfx_end(void) { diag_end(); }

T3DMat4FP *gfx_mat(V3 x, V3 y, V3 z, V3 pos, float s) {
    assertf(nmat < NMAT, "matrices"); T3DMat4FP *m = &mats[fi*NMAT+nmat++]; T3DMat4 q; V3 a[3] = {x, y, z};
    for (int i = 0; i < 3; i++) { q.m[i][0] = a[i].x*s; q.m[i][1] = a[i].y*s; q.m[i][2] = a[i].z*s; q.m[i][3] = 0; }
    q.m[3][0] = pos.x*WU; q.m[3][1] = pos.y*WU; q.m[3][2] = pos.z*WU; q.m[3][3] = 1;
    t3d_mat4_to_fixed_3x4(m, &q); return m;
}
T3DVertPacked *gfx_verts(int n) { n = (n+1) & ~1; assertf(nvert+n <= NVERT, "vertices"); T3DVertPacked *v = &dyn[(fi*NVERT+nvert)/2]; nvert += n; return v; }
void vert(T3DVertPacked *b, int i, V3 p, float s, float t, uint32_t c) {
    T3DVertPacked *v = &b[i>>1]; int16_t *q = i & 1 ? v->posB : v->posA; q[0] = lroundf(p.x); q[1] = lroundf(p.y); q[2] = lroundf(p.z);
    if (i & 1) { v->normB = 0; v->rgbaB = c; v->stB[0] = s*32; v->stB[1] = t*32; } else { v->normA = 0; v->rgbaA = c; v->stA[0] = s*32; v->stA[1] = t*32; }
}
uint32_t rgba(float r, float g, float b, float a) { return (uint32_t)clampf(r, 0, 255)<<24 | (uint32_t)clampf(g, 0, 255)<<16 | (uint32_t)clampf(b, 0, 255)<<8 | (uint32_t)clampf(a, 0, 255); }

void gfx_camera(void) {
    T3DVec3 e = {{cam.pos.x*WU, cam.pos.y*WU, cam.pos.z*WU}}, t = {{cam.at.x*WU, cam.at.y*WU, cam.at.z*WU}}, u = {{cam.up.x, cam.up.y, cam.up.z}};
    t3d_viewport_set_perspective(&vp, T3D_DEG_TO_RAD(cam.fov), (float)SCRW/SCRH/HX, .9f*WU, 760*WU);
    t3d_viewport_look_at(&vp, &e, &t, &u); t3d_viewport_attach(&vp);
}
bool sphere_seen(V3 p, float r) { T3DVec3 q = {{p.x*WU, p.y*WU, p.z*WU}}; return t3d_frustum_vs_sphere(&vp.viewFrustum, &q, r*WU); }

// ---- letters
static const struct { const uint8_t *px, *g; int h, pages, ol, w; } FN[] = {
    {fp_small, fg_small, small_H, small_PAGES, small_OL, small_W}, {fp_med, fg_med, med_H, med_PAGES, med_OL, med_W}, {fp_num, fg_num, num_H, num_PAGES, num_OL, num_W}, {fp_big, fg_big, big_H, big_PAGES, big_OL, big_W} };
static int cur;                 // what the graphics chip is set up for: 0 nothing, 1 flat, 2 letters
void hud_mode(void) { rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); cur = 0; }
void fill(int x0, int y0, int x1, int y1, color_t c) {
    if (cur != 1) { rdpq_mode_combiner(RDPQ_COMBINER_FLAT); cur = 1; }
    rdpq_set_prim_color(c); rdpq_fill_rectangle(x0, y0, x1, y1);
}
void txt(int f, int al, int x, int y, color_t c, const char *fmt, ...) {
    char b[80]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a);
    if (cur != 2) { rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (TEX0,0,PRIM,0))); cur = 2; }
    rdpq_set_prim_color(c);
    int w = 0; uint32_t pages = 0;
    for (char *p = b; *p; p++) { if (*p >= 'a') *p -= 32; const uint8_t *g = FN[f].g+(*p-32)*5; w += g[4]; if (g[0] < 32) pages |= 1u<<g[0]; }
    x -= FN[f].ol; if (al) x -= al == 1 ? w/2 : w;
    for (int k = 0; k < FN[f].pages; k++) if (pages>>k & 1) {
        static rspq_block_t *up[4][24];      // recorded: working out an upload costs the CPU more than doing it
        if (!up[f][k]) { surface_t s = surface_make_linear((void *)(FN[f].px+k*4096), FMT_IA8, FN[f].w, 4096/FN[f].w); rspq_block_begin(); rdpq_sync_load(); rdpq_sync_tile(); rdpq_tex_upload(TILE0, &s, NULL); up[f][k] = rspq_block_end(); }
        rspq_block_run(up[f][k]);
        int q = x; for (char *p = b; *p; p++) { const uint8_t *g = FN[f].g+(*p-32)*5; if (g[0] == k) rdpq_texture_rectangle(TILE0, q, y, q+g[3], y+FN[f].h, g[1], g[2]); q += g[4]; }
    }
}
char *fmt_time(char *b, int ms) { if (ms <= 0) return strcpy(b, "--.---"); if (ms < 60000) sprintf(b, "%d.%03d", ms/1000, ms % 1000); else sprintf(b, "%d:%02d.%03d", ms/60000, ms/1000 % 60, ms % 1000); return b; }
