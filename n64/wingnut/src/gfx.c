// Frames, views, per-frame memory, letters. One graphics-chip cycle per pixel everywhere: see README, "Drawing laws".
#include "game.h"
#include <stdarg.h>
static T3DViewport vps[NV]; View views[NV], *vw = views; int nviews = 1, frame_no, anim_no; bool frozen; int stat_tris; float detail = 1;
#define NMAT 420
#define NVERT 4800
static T3DMat4FP *mats; static T3DVertPacked *dyn; static int nmat, nvert, fi;
static volatile int vis_n; static int vis_done;
static void on_vi(void) { vis_n++; }
static void letters_init(void);
void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE); display_set_fps_limit(30);
    rdpq_init(); t3d_init((T3DInitParams){}); for (int i = 0; i < NV; i++) { vps[i] = t3d_viewport_create_buffered(FBS); views[i].id = i; }
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS); dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS); register_VI_handler(on_vi); letters_init(); gfx_split(1);
}
void gfx_resync(void) { vis_done = vis_n; }

int gfx_begin(void) {
    diag_wait(); surface_t *fb = display_get();
    int d = vis_n-vis_done, st = 2;                         // three pictures let a frame start a little early or late; two fields behind is a missed frame
    if (d >= 4) st = d > 8 ? 8 : d;
    if (d > 10 || d < -4) vis_done = vis_n; else vis_done += st;
    diag_begin(st); frame_no++; anim_no += !frozen; fi = frame_no % FBS; nmat = nvert = 0; stat_tris = 0;
    // fill mode only here, before anything else in the frame: the depth buffer
    surface_t *z = display_get_zbuf(); rdpq_attach(fb, z); rdpq_sync_pipe(); rdpq_set_color_image(z); rdpq_set_mode_fill(color_from_packed16(0xFFFC)); rdpq_fill_rectangle(0, 0, SCRW, SCRH); rdpq_sync_pipe(); rdpq_set_color_image(fb);
    t3d_frame_start(); diag_gpu(); return st;
}
void gfx_end(void) { diag_end(); }

T3DMat4FP *gfx_mat(V3 x, V3 y, V3 z, V3 pos, float s) {
    if (nmat >= NMAT) nmat = NMAT-1;
    T3DMat4FP *m = &mats[fi*NMAT+nmat++]; T3DMat4 q; V3 a[3] = {x, y, z};
    for (int i = 0; i < 3; i++) { q.m[i][0] = a[i].x*s; q.m[i][1] = a[i].y*s; q.m[i][2] = a[i].z*s; q.m[i][3] = 0; }
    q.m[3][0] = pos.x*WU; q.m[3][1] = pos.y*WU; q.m[3][2] = pos.z*WU; q.m[3][3] = 1; t3d_mat4_to_fixed_3x4(m, &q); return m;
}
T3DVertPacked *gfx_verts(int n) { n = (n+1) & ~1; if (nvert+n > NVERT) return NULL; T3DVertPacked *v = &dyn[(fi*NVERT+nvert)/2]; nvert += n; return v; }
void vert(T3DVertPacked *b, int i, V3 p, float s, float t, uint32_t c) {
    T3DVertPacked *v = &b[i>>1]; int16_t *q = i & 1 ? v->posB : v->posA; q[0] = lroundf(p.x); q[1] = lroundf(p.y); q[2] = lroundf(p.z);
    if (i & 1) { v->normB = 0; v->rgbaB = c; v->stB[0] = s*32; v->stB[1] = t*32; } else { v->normA = 0; v->rgbaA = c; v->stA[0] = s*32; v->stA[1] = t*32; }
}
uint32_t rgba(float r, float g, float b, float a) { return (uint32_t)clampf(r, 0, 255)<<24 | (uint32_t)clampf(g, 0, 255)<<16 | (uint32_t)clampf(b, 0, 255)<<8 | (uint32_t)clampf(a, 0, 255); }

void gfx_split(int n) {
    nviews = n;
    for (int v = 0; v < n; v++) {
        View *w = &views[v]; bool left = n > 2 || (n == 2 && sv.side), top = n > 2 || (n == 2 && !sv.side); int c = n > 2 ? v & 1 : v, r = n > 2 ? v>>1 : v;
        w->x0 = left && c ? SCRW/2+1 : 0; w->x1 = left && !c ? SCRW/2-1 : SCRW; w->y0 = top && r ? SCRH/2+1 : 0; w->y1 = top && !r ? SCRH/2-1 : SCRH;
        w->asp = (float)(w->x1-w->x0)/(w->y1-w->y0)/HX; t3d_viewport_set_area(&vps[v], w->x0, w->y0, w->x1-w->x0, w->y1-w->y0);
    }
}
void gfx_look(int v) {
    View *w = &views[v]; Camera *c = &w->cam; T3DVec3 e = {{c->pos.x*WU, c->pos.y*WU, c->pos.z*WU}}, t = {{c->at.x*WU, c->at.y*WU, c->at.z*WU}}, u = {{c->up.x, c->up.y, c->up.z}};
    t3d_viewport_set_perspective(&vps[v], T3D_DEG_TO_RAD(c->fov), w->asp, .6f*WU, 620*WU); t3d_viewport_look_at(&vps[v], &e, &t, &u);
}
void gfx_view(int v) { vw = &views[v]; t3d_viewport_attach(&vps[v]); if (off & OFF_FILL) rdpq_set_scissor(80, 60, 240, 180); }
void gfx_full(void) { rdpq_sync_pipe(); rdpq_set_scissor(0, 0, SCRW, SCRH); }
bool sphere_seen(V3 p, float r) { T3DVec3 q = {{p.x*WU, p.y*WU, p.z*WU}}; return t3d_frustum_vs_sphere(&vps[vw->id].viewFrustum, &q, r*WU); }
bool project(V3 p, float *x, float *y) { V3 f = norm(sub(CAM.at, CAM.pos)); if (dot(sub(p, CAM.pos), f) < 1) return false; T3DVec3 a = {{p.x*WU, p.y*WU, p.z*WU}}, o; t3d_viewport_calc_viewspace_pos(&vps[vw->id], &o, &a); *x = o.v[0]; *y = o.v[1]; return true; }

// ---- letters and icons, collected and drawn together so each picture page is sent to the graphics chip once
static const struct { const uint8_t *px, *g; int h, pages, ol, w; } FN[] = {
    {fp_small, fg_small, small_H, small_PAGES, small_OL, small_W}, {fp_med, fg_med, med_H, med_PAGES, med_OL, med_W}, {fp_num, fg_num, num_H, num_PAGES, num_OL, num_W}, {fp_big, fg_big, big_H, big_PAGES, big_OL, big_W} };
#define NGL 900
static struct { int16_t x, y; uint8_t f, k, s, t, w; uint32_t c; } gl[NGL]; static int ngl; static bool flat;
static struct { const uint8_t *px; int16_t x, y; float s; uint32_t c; } ic[40]; static int nic;
static rspq_block_t *up[4][24];
static void letters_init(void) {        // recorded: working out an upload costs the CPU more than doing it
    for (int f = 0; f < 4; f++) for (int k = 0; k < FN[f].pages; k++) { surface_t s = surface_make_linear((void *)(FN[f].px+k*4096), FMT_IA8, FN[f].w, 4096/FN[f].w); rspq_block_begin(); rdpq_sync_load(); rdpq_sync_tile(); rdpq_tex_upload(TILE0, &s, NULL); up[f][k] = rspq_block_end(); }
}
void txt_flush(void) {
    if (nic) {
        rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,TEX0))); rdpq_mode_alphacompare(1); rdpq_mode_filter(FILTER_BILINEAR); flat = false;
        for (int i = 0; i < nic; i++) { rdpq_set_prim_color(color_from_packed32(ic[i].c)); surface_t s = surface_make_linear((void *)ic[i].px, FMT_RGBA16, 32, 32); rdpq_sync_load(); rdpq_sync_tile(); rdpq_tex_upload(TILE0, &s, NULL); float w = 32*ic[i].s*(sv.wide ? .8f : 1), h = 32*ic[i].s; rdpq_texture_rectangle_scaled(TILE0, ic[i].x-w/2, ic[i].y-h/2, ic[i].x+w/2, ic[i].y+h/2, 0, 0, 32, 32); }
        nic = 0; rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    }
    if (!ngl) return; uint32_t need[4] = {0}, c = 0; for (int i = 0; i < ngl; i++) need[gl[i].f] |= 1u<<gl[i].k;
    rdpq_sync_pipe(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (TEX0,0,PRIM,0))); flat = false; bool first = true;
    for (int f = 0; f < 4; f++) for (int k = 0; k < FN[f].pages; k++) if (need[f]>>k & 1) {
        rspq_block_run(up[f][k]);
        for (int i = 0; i < ngl; i++) if (gl[i].f == f && gl[i].k == k) { if (first || gl[i].c != c) { first = false; c = gl[i].c; rdpq_set_prim_color(color_from_packed32(c)); } rdpq_texture_rectangle(TILE0, gl[i].x, gl[i].y, gl[i].x+gl[i].w, gl[i].y+FN[f].h, gl[i].s, gl[i].t); }
    }
    ngl = 0;
}
void hud_mode(void) { txt_flush(); rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); flat = false; }
void fill(int x0, int y0, int x1, int y1, color_t c) {
    if (!flat) { rdpq_mode_combiner(RDPQ_COMBINER_FLAT); flat = true; }
    rdpq_set_prim_color(c); rdpq_fill_rectangle(x0, y0, x1, y1);
}
void icon_c(const uint8_t *px, int x, int y, float s, uint32_t c) { if (nic < 40) { ic[nic].px = px; ic[nic].x = x; ic[nic].y = y; ic[nic].c = c; ic[nic++].s = s; } }
void icon(const uint8_t *px, int x, int y, float s) { icon_c(px, x, y, s, 0xFFFFFFFF); }
void txt(int f, int al, int x, int y, color_t c, const char *fmt, ...) {        // lands on top of every fill() up to the next hud_mode()
    char b[80]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a); int w = 0; uint32_t pc = color_to_packed32(c);
    for (char *p = b; *p; p++) { if (*p >= 'a' && *p <= 'z') *p -= 32; if (*p < 32 || *p > 95) *p = ' '; w += FN[f].g[(*p-32)*5+4]; }
    x -= FN[f].ol; if (al) x -= al == 1 ? w/2 : w;
    for (char *p = b; *p; p++) { const uint8_t *g = FN[f].g+(*p-32)*5; if (g[0] < 32 && ngl < NGL) { gl[ngl].x = x; gl[ngl].y = y; gl[ngl].f = f; gl[ngl].k = g[0]; gl[ngl].s = g[1]; gl[ngl].t = g[2]; gl[ngl].w = g[3]; gl[ngl++].c = pc; } x += g[4]; }
}
char *fmt_time(char *b, float s) { if (s <= 0) return strcpy(b, "-:--.--"); int c = (int)(s*100); sprintf(b, "%d:%02d.%02d", c/6000, c/100 % 60, c % 100); return b; }
