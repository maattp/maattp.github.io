// Frame set-up, per-frame pools, meshes, billboards and the two render modes everything uses.
// The pixel pipe is what runs out first on the console, so every mode here is one cycle per pixel: fog goes through the ordinary blender
// (it needs no read of the frame buffer) and mipmapping picks the nearest level.
#include "game.h"
struct View view = { 0, 0, SCRW, SCRH, false }; T3DViewport vp; Camera cam; int frame_no, stat_tris, stat_zdraw; sprite_t *spr[SP_COUNT];
#define NMAT 320       // two views need twice the room
#define NVERT 2800
static T3DMat4FP *mats; static T3DVertPacked *dyn; static int nmat, nvert, fi;
static const char *SPN[SP_COUNT] = { "glow.i8", "puff.ia8", "flash.ia8", "hole.ia8", "splat.ia8", "tracer.i4", "shadow.i4", "vig.i4", "chrome.i4", "clouds.i4", "skyline.i4", "logo.rgba16", "icons.ia4" };

sprite_t *load_spr(const char *name) { char b[48]; sprintf(b, "rom:/%s.sprite", name); return sprite_load(b); }
void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE);
    rdpq_init(); t3d_init((T3DInitParams){}); vp = t3d_viewport_create_buffered(FBS*4); t3d_viewport_set_area(&vp, 0, 0, SCRW, SCRH);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS); dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS);
    for (int i = 0; i < SP_CUSTOM; i++) spr[i] = load_spr(SPN[i]);
}
float gfx_aspect(void) { float a = sv.wide ? 16.f/9 : 4.f/3; return view.half ? a*2 : a; }
void view_set(int i) { view = i < 0 ? (struct View){ 0, 0, SCRW, SCRH, false } : (struct View){ 0, i*(SCRH/2), SCRW, SCRH/2, true }; rdpq_sync_pipe(); rdpq_mode_persp(true); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); scissor_full(); }       // the other player's readout was drawn without perspective

void gfx_begin(void) {
    static int cap = -1; int want = diag.run ? 60 : sv.cap ? 60 : 30; if (want != cap) { cap = want; display_set_fps_limit(want == 60 ? 0 : 30); }
    frame_no++; fi = frame_no % FBS; view = (struct View){ 0, 0, SCRW, SCRH, false }; nmat = nvert = 0; stat_tris = stat_zdraw = 0;
    // The video output's own antialiasing pass reads extra memory for every line, so it only runs when there are smoothed edges for it to use.
    static int vaa = 0; int va = sv.aa || (diag.off & DG_AA); if (va != vaa) { vaa = va; vi_write_begin(); vi_set_aa_mode(va ? VI_AA_MODE_RESAMPLE_FETCH_ALWAYS : VI_AA_MODE_RESAMPLE); vi_set_divot(va); vi_set_dedither(va); vi_write_end(); }
    diag_wait(); surface_t *fb = display_get(); diag_begin(); rdpq_attach(fb, display_get_zbuf());
    t3d_frame_start(); rdpq_mode_antialias(AA_NONE); rdpq_clear(RGBA32(104, 78, 62, 255)); rdpq_clear_z(ZBUF_MAX); scissor_full();
}
void scissor_full(void) { if (diag.off & DG_SMALL) rdpq_set_scissor(SCRW/4, SCRH/4, SCRW*3/4, SCRH*3/4); else rdpq_set_scissor(view.x, view.y, view.x+view.w, view.y+view.h); }
float frame_dt(void) { static uint32_t last; uint32_t t = TICKS_READ(); float d = last ? TICKS_DISTANCE(last, t)/(float)TICKS_PER_SECOND : .033f; last = t; return CLAMPF(d, .004f, .085f); }
void gfx_end(void) { hud_flush(); diag_overlay(); diag_detach(); }
T3DMat4FP *gfx_mat(void) { assertf(nmat < NMAT, "matrices"); return &mats[fi*NMAT+nmat++]; }
T3DVertPacked *gfx_verts(int n) { if (nvert+n > NVERT) return NULL; T3DVertPacked *v = &dyn[(fi*NVERT+nvert)/2]; nvert += n; return v; }

void gfx_look(void) {
    float cp = fm_cosf(cam.pitch), sp = fm_sinf(cam.pitch), cy = fm_cosf(cam.yaw), sy = fm_sinf(cam.yaw);
    cam.f = V3(sy*cp, sp, cy*cp); vec3 r = V3(-cy, 0, sy), u = V3(-sy*sp, cp, -cy*sp); float c = fm_cosf(cam.roll), s = fm_sinf(cam.roll);
    cam.r = vadd(vmul(r, c), vmul(u, s)); cam.u = vsub(vmul(u, c), vmul(r, s));
}
void gfx_camera(void) {
    gfx_look(); vec3 e = vmul(cam.pos, RU), t = vmad(e, cam.f, RU);
    float f = cam.fov*PI/180; if (view.half) f = 2*atanf(tanf(f/2)*HALFK); t3d_viewport_set_area(&vp, view.x, view.y, view.w, view.h);
    t3d_viewport_set_perspective(&vp, f, gfx_aspect(), (gm.line ? .22f : .14f)*RU, (gm.line ? 110 : 78)*RU); t3d_viewport_look_at(&vp, &e, &t, &cam.u); t3d_viewport_attach(&vp);
}
bool gfx_project(vec3 p, float *x, float *y, float *w) {
    vec3 q = vmul(p, RU); T3DVec4 o; t3d_mat4_mul_vec3(&o, &vp.matCamProj, &q); *w = o.v[3]/RU; if (o.v[3] < .1f*RU) return false;
    *x = view.x+(o.v[0]/o.v[3]*.5f+.5f)*view.w; *y = view.y+(.5f-o.v[1]/o.v[3]*.5f)*view.h; return true;
}
void gfx_rot_y(float R[9], float a) { float c = fm_cosf(a), s = fm_sinf(a); R[0] = c; R[1] = 0; R[2] = -s; R[3] = 0; R[4] = 1; R[5] = 0; R[6] = s; R[7] = 0; R[8] = c; }
void gfx_euler(float R[9], float y, float p, float r) {
    float cy = fm_cosf(y), sy = fm_sinf(y), cp = fm_cosf(p), sp = fm_sinf(p), cr = fm_cosf(r), sr = fm_sinf(r);      // R = Ry * Rx * Rz
    R[0] = cy*cr+sy*sp*sr; R[1] = cp*sr; R[2] = -sy*cr+cy*sp*sr; R[3] = -cy*sr+sy*sp*cr; R[4] = cp*cr; R[5] = sy*sr+cy*sp*cr; R[6] = sy*cp; R[7] = -sp; R[8] = cy*cp;
}
void gfx_trs(T3DMat4FP *m, const float R[9], vec3 pos, float s) {
    T3DMat4 q; s *= RU; for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) q.m[i][j] = R[i*3+j]*s; q.m[i][3] = 0; }
    q.m[3][0] = pos.x*RU; q.m[3][1] = pos.y*RU; q.m[3][2] = pos.z*RU; q.m[3][3] = 1; t3d_mat4_to_fixed_3x4(m, &q);
}

// ------------------------------------------------------------------ meshes
rspq_block_t *part_record(const uint8_t *blob, const Batch *b, int n, int seg) {
    rspq_block_begin();
    for (int i = 0; i < n; i++, b++) {
        if (b->nv) t3d_vert_load(seg ? (T3DVertPacked *)((uint8_t *)t3d_segment_placeholder(seg)+b->vert) : (T3DVertPacked *)(blob+b->vert), 0, b->nv);
        int16_t *ix = (int16_t *)(blob+b->idx); if (b->last) t3d_tri_draw_strip_and_sync(ix, b->ni); else t3d_tri_draw_strip(ix, b->ni);
    }
    return rspq_block_end();
}
Mesh *mesh_load(const char *name) {
    char fn[48]; sprintf(fn, "rom:/%s.msh", name); int sz; Mesh *m = calloc(1, sizeof *m); m->data = asset_load(fn, &sz); uint32_t *h = (uint32_t *)m->data;
    m->n = h[1]; m->blob = m->data+h[2]; m->tab = (PartTab *)(m->data+16); assertf(m->n <= 16, "%s: parts", name);
    for (int i = 0; i < m->n; i++) { Batch *b = (Batch *)(m->blob+m->tab[i].off); for (int k = 0; k < m->tab[i].n; k++) t3d_indexbuffer_convert((int16_t *)(m->blob+b[k].idx), b[k].ni); }
    data_cache_hit_writeback_invalidate(m->data, sz);
    for (int i = 0; i < m->n; i++) m->blk[i] = part_record(m->blob, (Batch *)(m->blob+m->tab[i].off), m->tab[i].n, 0);
    return m;
}
void mesh_free(Mesh *m) { rspq_wait(); for (int i = 0; i < m->n; i++) rspq_block_free(m->blk[i]); free(m->data); free(m); }

// ------------------------------------------------------------------ modes
#define BLEND_FOG RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA))
static void base_mode(void) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(CB_WORLD); { int b = sv.bright*13; rdpq_set_prim_color(RGBA32(b, b, b, 255)); } rdpq_mode_blender(BLEND_FOG); rdpq_mode_fog(0); rdpq_set_fog_color(RGBA32(236, 176, 136, 255));
    rdpq_mode_zbuf(true, true); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(sv.aa || (diag.off & DG_AA) ? AA_REDUCED : AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end();
    t3d_fog_set_enabled(true); t3d_fog_set_range((gm.line ? 24 : 16)*RU, (gm.line ? 150 : 92)*RU); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
}
void mode_world(void) { base_mode(); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT); }
void mode_lit(vec3 l, vec3 w) {
    base_mode(); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); (void)w; lit_set(l);
}
void lit_set(vec3 l) {
    uint8_t a[4] = { CLAMPF(l.x*150, 0, 255), CLAMPF(l.y*150, 0, 255), CLAMPF(l.z*160, 0, 255), 255 }, d[4] = { CLAMPF(l.x*205, 0, 255), CLAMPF(l.y*180, 0, 255), CLAMPF(l.z*150, 0, 255), 255 };
    t3d_light_set_ambient(a); t3d_light_set_directional(0, d, &(T3DVec3){{-.55f, .70f, -.45f}}); t3d_light_set_count(1);
}

// ------------------------------------------------------------------ billboards
void quad_vert(T3DVertPacked *vb, int i, vec3 p, float s, float t, uint32_t rgba) {
    T3DVertPacked *v = &vb[i>>1]; int16_t *q = i & 1 ? v->posB : v->posA; q[0] = (int16_t)(p.x*VU); q[1] = (int16_t)(p.y*VU); q[2] = (int16_t)(p.z*VU);
    if (i & 1) { v->normB = 0; v->rgbaB = rgba; v->stB[0] = s*32; v->stB[1] = t*32; } else { v->normA = 0; v->rgbaA = rgba; v->stA[0] = s*32; v->stA[1] = t*32; }
}
static T3DVertPacked *bbv; static int bbn; static float bbs, bbt, bbs0, bbt0; static bool bbnone;
static void bb_flush(void) { if (bbn) { t3d_vert_load(bbv, 0, bbn*4); t3d_quad_draw_unindexed(0, bbn); t3d_tri_sync(); stat_tris += bbn*2; } bbn = 0; bbv = NULL; }
// True adding wraps round on this chip when the sum passes white, so glows are mixed in instead.
void bb_begin(int s, int blend) {
    bool ia = sprite_get_format(spr[s]) == FMT_IA8 || sprite_get_format(spr[s]) == FMT_IA4; bbs = spr[s]->width; bbt = spr[s]->height; bbs0 = bbt0 = 0; bbnone = false;
    rdpq_sync_pipe(); rdpq_mode_begin();
    if (ia) rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (TEX0,0,SHADE,0))); else rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0)));
    rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_fog(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE);
    rdpq_mode_zbuf(true, false); rdpq_mode_zmode(blend == BL_DECAL ? ZMODE_DECAL : ZMODE_STANDARD); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_end();
    rdpq_sprite_upload(TILE0, spr[s], NULL); t3d_fog_set_enabled(false); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT); bbn = 0; bbv = NULL; t3d_matrix_push(blend == BL_WALL ? mnear : mworld);
}
void bb_quad(vec3 a, vec3 b, vec3 c, vec3 d, color_t col) {
    if (bbnone || (!bbv && !(bbv = gfx_verts(56)))) { bbnone = true; return; }
    uint32_t k = color_to_packed32(col); int i = bbn*4; quad_vert(bbv, i, a, bbs0, bbt0, k); quad_vert(bbv, i+1, b, bbs, bbt0, k); quad_vert(bbv, i+2, c, bbs0, bbt, k); quad_vert(bbv, i+3, d, bbs, bbt, k);
    if (++bbn == 14) bb_flush();
}
void bb_draw(vec3 p, float w, float h, float rot, color_t c) {
    vec3 r = cam.r, u = cam.u; if (rot != 0) { float k = fm_cosf(rot), s = fm_sinf(rot); vec3 q = vadd(vmul(r, k), vmul(u, s)); u = vsub(vmul(u, k), vmul(r, s)); r = q; }
    r = vmul(r, w); u = vmul(u, h); bb_quad(vadd(vsub(p, r), u), vadd(vadd(p, r), u), vsub(vsub(p, r), u), vsub(vadd(p, r), u), c);
}
void bb_uv(float a, float b, float c, float d) { bbs0 = a; bbt0 = b; bbs = c; bbt = d; }
void bb_end(void) { bb_flush(); t3d_matrix_pop(1); }
