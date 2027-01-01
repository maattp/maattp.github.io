// Frame set-up, per-frame pools, meshes, billboards and the few drawing modes.
// Filling pixels is what runs out first on the console, so every mode is one cycle per pixel, and ground and floor are laid down in order without the depth buffer.
#include "game.h"
T3DViewport vp; Camera cam = { .pitch = .925f, .fov = 30 }; int frame_no, stat_tris; sprite_t *spr[SP_COUNT];
#define NMAT 260
#define NVERT 1200
static T3DMat4FP *mats, *mworld; static T3DVertPacked *dyn; static int nmat, nvert, fi;
static const char *SPN[SP_COUNT] = { "glow.i8", "puff.ia8", "flame.ia8", "spark.i4", "drop.ia8", "shadow.i4", "sel.ia8", "ring.ia8", "arrow.ia8" };

sprite_t *load_spr(const char *name) { char b[48]; sprintf(b, "rom:/%s.sprite", name); return sprite_load(b); }
void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE); rdpq_init(); t3d_init((T3DInitParams){}); vp = t3d_viewport_create_buffered(FBS*2);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS); dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS); mworld = malloc_uncached(sizeof(T3DMat4FP)); T3DMat4 m; t3d_mat4_identity(&m); for (int i = 0; i < 3; i++) m.m[i][i] = RU/MU; t3d_mat4_to_fixed_3x4(mworld, &m);
    for (int i = 0; i < SP_COUNT; i++) spr[i] = load_spr(SPN[i]);
}
void gfx_begin(color_t clear) {
    static int lim = -1; int want = diag.run || !sv.cap30 ? 0 : 30; if (want != lim) { lim = want; display_set_fps_limit(want); }
    frame_no++; fi = frame_no % FBS; nmat = nvert = 0; stat_tris = 0; diag_wait(); surface_t *fb = display_get(); diag_begin(); rdpq_attach(fb, display_get_zbuf()); t3d_frame_start(); rdpq_mode_antialias(AA_NONE); if (clear.a) rdpq_clear(clear); rdpq_clear_z(ZBUF_MAX);
    if (diag.off & DG_SMALL) rdpq_set_scissor(SCRW/4, SCRH/4, SCRW*3/4, SCRH*3/4); else rdpq_set_scissor(0, 0, SCRW, SCRH);
}
float frame_dt(void) { static uint32_t last; uint32_t t = TICKS_READ(); float d = last ? TICKS_DISTANCE(last, t)/(float)TICKS_PER_SECOND : .0167f; last = t; return CLAMPF(d, .004f, .1f); }
void gfx_end(void) { pic_flush(); hud_flush(); diag_overlay(); diag_detach(); }
T3DMat4FP *gfx_mat(void) { assertf(nmat < NMAT, "matrices"); return &mats[fi*NMAT+nmat++]; }
static T3DVertPacked *gfx_verts(int n) { if (nvert+n > NVERT) return NULL; T3DVertPacked *v = &dyn[(fi*NVERT+nvert)/2]; nvert += n; return v; }
void gfx_camera(void) {
    float cp = fm_cosf(cam.pitch), sp = fm_sinf(cam.pitch), cy = fm_cosf(cam.yaw), sy = fm_sinf(cam.yaw); cam.f = V3(-sy*cp, -sp, -cy*cp); cam.r = V3(cy, 0, -sy); cam.u = V3(-sy*sp, cp, -cy*sp); cam.pos = vsub(cam.at, vmul(cam.f, cam.dist));
    float a = sv.wide ? 16.f/9 : 4.f/3, fov = 2*atanf(tanf(cam.fov*PI/360)*(16.f/9)/a); vec3 e = vmul(cam.pos, RU), t = vmul(cam.at, RU); t3d_viewport_set_perspective(&vp, fov, a, fmaxf(1, cam.dist*.35f)*RU, (cam.dist*1.5f+14)*RU); t3d_viewport_look_at(&vp, &e, &t, &cam.u); t3d_viewport_attach(&vp);
}
bool gfx_project(vec3 p, float *x, float *y) { vec3 q = vmul(p, RU); T3DVec4 o; t3d_mat4_mul_vec3(&o, &vp.matCamProj, &q); if (o.v[3] < .1f*RU) return false; *x = (o.v[0]/o.v[3]*.5f+.5f)*SCRW; *y = (.5f-o.v[1]/o.v[3]*.5f)*SCRH; return true; }
void gfx_push(vec3 p, float y, float pi, float r, float kx, float ky, float kz) {
    float cy = fm_cosf(y), sy = fm_sinf(y), cp = 1, sp = 0, cr = 1, sr = 0; if (pi != 0) { cp = fm_cosf(pi); sp = fm_sinf(pi); } if (r != 0) { cr = fm_cosf(r); sr = fm_sinf(r); }      // Ry Rx Rz
    T3DMat4 q; kx *= RU/MU; ky *= RU/MU; kz *= RU/MU; q.m[0][0] = (cy*cr+sy*sp*sr)*kx; q.m[0][1] = cp*sr*kx; q.m[0][2] = (-sy*cr+cy*sp*sr)*kx; q.m[1][0] = (-cy*sr+sy*sp*cr)*ky; q.m[1][1] = cp*cr*ky; q.m[1][2] = (sy*sr+cy*sp*cr)*ky; q.m[2][0] = sy*cp*kz; q.m[2][1] = -sp*kz; q.m[2][2] = cy*cp*kz;
    q.m[0][3] = q.m[1][3] = q.m[2][3] = 0; q.m[3][0] = p.x*RU; q.m[3][1] = p.y*RU; q.m[3][2] = p.z*RU; q.m[3][3] = 1; T3DMat4FP *m = gfx_mat(); t3d_mat4_to_fixed_3x4(m, &q); t3d_matrix_push(m);
}

// ------------------------------------------------------------------ meshes
static rspq_block_t *part_record(const uint8_t *blob, const Batch *b, int n) {
    rspq_block_begin(); for (int i = 0; i < n; i++, b++) { if (b->nv) t3d_vert_load((T3DVertPacked *)(blob+b->vert), 0, b->nv); int16_t *ix = (int16_t *)(blob+b->idx); if (b->last) t3d_tri_draw_strip_and_sync(ix, b->ni); else t3d_tri_draw_strip(ix, b->ni); } return rspq_block_end();
}
Mesh *mesh_load(const char *name) {
    char fn[48]; sprintf(fn, "rom:/%s.msh", name); int sz; Mesh *m = calloc(1, sizeof *m); m->data = asset_load(fn, &sz); uint32_t *h = (uint32_t *)m->data; m->n = h[1]; m->blob = m->data+h[2]; m->tab = (PartTab *)(m->data+16); assertf(m->n <= 4, "%s: parts", name);
    for (int i = 0; i < m->n; i++) { Batch *b = (Batch *)(m->blob+m->tab[i].off); for (int k = 0; k < m->tab[i].n; k++) t3d_indexbuffer_convert((int16_t *)(m->blob+b[k].idx), b[k].ni); }
    data_cache_hit_writeback_invalidate(m->data, sz); for (int i = 0; i < m->n; i++) m->blk[i] = m->tab[i].n ? part_record(m->blob, (Batch *)(m->blob+m->tab[i].off), m->tab[i].n) : NULL; return m;
}
void mesh_free(Mesh *m) { rspq_wait(); for (int i = 0; i < m->n; i++) if (m->blk[i]) rspq_block_free(m->blk[i]); free(m->data); free(m); }

// ------------------------------------------------------------------ modes
static void base(rdpq_combiner_t cb, rdpq_blender_t bl, bool zc, bool zw, bool tex) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(cb); rdpq_mode_blender(bl); rdpq_mode_fog(0); rdpq_mode_zbuf(zc, zw); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_persp(tex); rdpq_mode_end();
    t3d_fog_set_enabled(false); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
}
void mode_ground(sprite_t *tex, float s, float t) {
    base(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1)), 0, false, false, true); rdpq_texparms_t p = { .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE, .s.translate = s, .t.translate = t }; rdpq_sync_tile(); rdpq_sync_load(); rdpq_mode_tlut(TLUT_RGBA16); rdpq_sprite_upload(TILE0, tex, &p); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT);
}
void mode_solid(void) { base(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1)), 0, true, true, false); rdpq_mode_tlut(TLUT_NONE); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT); }
void mode_model(void) {      // the same sun as tools/shape.py bakes with
    base(RDPQ_COMBINER1((SHADE,0,PRIM,0), (0,0,0,1)), 0, true, true, false); rdpq_mode_tlut(TLUT_NONE); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); t3d_light_set_ambient((uint8_t[]){146, 143, 150, 255}); t3d_light_set_directional(0, (uint8_t[]){136, 133, 126, 255}, &(T3DVec3){{-.419f, .799f, .429f}}); t3d_light_set_count(1); tint(COL_WHITE);
}
void tint(color_t c) { rdpq_set_prim_color(c); }

// ------------------------------------------------------------------ billboards
static void quad_vert(T3DVertPacked *vb, int i, vec3 p, float s, float t, uint32_t rgba) {
    T3DVertPacked *v = &vb[i>>1]; int16_t *q = i & 1 ? v->posB : v->posA; q[0] = (int16_t)(p.x*MU); q[1] = (int16_t)(p.y*MU); q[2] = (int16_t)(p.z*MU); if (i & 1) { v->normB = 0; v->rgbaB = rgba; v->stB[0] = s*32; v->stB[1] = t*32; } else { v->normA = 0; v->rgbaA = rgba; v->stA[0] = s*32; v->stA[1] = t*32; }
}
static T3DVertPacked *bbv; static int bbn; static float bbs, bbt; static bool bbnone;
static void bb_flush(void) { if (bbn) { t3d_vert_load(bbv, 0, bbn*4); t3d_quad_draw_unindexed(0, bbn); t3d_tri_sync(); } bbn = 0; bbv = NULL; }
void bb_begin(int s, bool depth) {
    bool ia = sprite_get_format(spr[s]) == FMT_IA8; bbs = spr[s]->width; bbt = spr[s]->height; bbnone = false; base(ia ? RDPQ_COMBINER1((TEX0,0,SHADE,0), (TEX0,0,SHADE,0)) : RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0)), RDPQ_BLENDER_MULTIPLY, depth, false, true); rdpq_mode_tlut(TLUT_NONE);
    rdpq_sync_tile(); rdpq_sync_load(); rdpq_sprite_upload(TILE0, spr[s], NULL); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | (depth ? T3D_FLAG_DEPTH : 0)); bbn = 0; bbv = NULL; t3d_matrix_push(mworld);
}
static void bb_quad(vec3 a, vec3 b, vec3 c, vec3 d, color_t col) {
    if (bbnone || (!bbv && !(bbv = gfx_verts(56)))) { bbnone = true; return; } uint32_t k = color_to_packed32(col); int i = bbn*4; quad_vert(bbv, i, a, 0, 0, k); quad_vert(bbv, i+1, b, bbs, 0, k); quad_vert(bbv, i+2, c, 0, bbt, k); quad_vert(bbv, i+3, d, bbs, bbt, k); if (++bbn == 14) bb_flush();
}
void bb_draw(vec3 p, float w, float h, float rot, color_t c) { vec3 r = cam.r, u = cam.u; if (rot != 0) { float k = fm_cosf(rot), s = fm_sinf(rot); vec3 q = vadd(vmul(r, k), vmul(u, s)); u = vsub(vmul(u, k), vmul(r, s)); r = q; } r = vmul(r, w); u = vmul(u, h); bb_quad(vadd(vsub(p, r), u), vadd(vadd(p, r), u), vsub(vsub(p, r), u), vsub(vadd(p, r), u), c); }
void bb_flat(vec3 p, float w, float h, color_t c) { bb_quad(V3(p.x-w, p.y, p.z-h), V3(p.x+w, p.y, p.z-h), V3(p.x-w, p.y, p.z+h), V3(p.x+w, p.y, p.z+h), c); }
void bb_end(void) { bb_flush(); t3d_matrix_pop(1); }
