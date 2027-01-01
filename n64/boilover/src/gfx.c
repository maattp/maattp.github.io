// Frame set-up, per-frame pools, meshes, billboards and the few drawing modes.
// Filling pixels is what runs out first on the console, so every mode is one cycle per pixel, and ground and floor are laid down in order without the depth buffer.
#include "game.h"
T3DViewport vp; Camera cam = { .pitch = .925f, .fov = 30 }; int frame_no, stat_tris; sprite_t *spr[SP_COUNT];
#define NMAT 260
#define NVERT 1200
static T3DMat4FP *mats, *mworld; static T3DVertPacked *dyn; static int nmat, nvert, fi;
static const char *SPN[SP_COUNT] = { "glow.i8", "puff.ia8", "flame.ia8", "spark.i4", "drop.ia8", "shadow.i4", "sel.ia8", "ring.ia8", "arrow.ia8" };

sprite_t *load_spr(const char *name) { char b[48]; sprintf(b, "rom:/%s.sprite", name); return sprite_load(b); }
// ------------------------------------------------- the upper 4 MB
// Each megabyte of N64 memory keeps one row open at a time, and two users in the same megabyte keep closing each other's. So each picture has
// a megabyte of its own, the depth buffer and the kept picture of the room a fourth one, and the kept depth sits beside the first picture.
#define HIGH 0x80400000
#define FB_BYTES (SCRW*SCRH*2)
static surface_t zb, keep_c, keep_z;
static void high_init(void) {
    extern void *sbrk_top(int); char *p = sbrk_top(0x3F0000); assertf(p == (char *)HIGH, "upper memory at %p", p); data_cache_hit_invalidate(p, 0x3F0000); memset(UncachedAddr(p), 0, 0x3F0000);
    zb = surface_make_linear(UncachedAddr(HIGH+0x300000), FMT_RGBA16, SCRW, SCRH); keep_c = surface_make_linear(UncachedAddr(HIGH+0x340000), FMT_RGBA16, SCRW, SCRH); keep_z = surface_make_linear(UncachedAddr(HIGH+0x40000), FMT_RGBA16, SCRW, SCRH);
    surface_t *slot[FBS] = {0}; void *low[FBS] = {0};       // the display only hands out its pictures in turn, so show a few blank ones and move each as it comes round; the second time the old memory is free
    for (int k = 0; k < FBS*2+2; k++) { surface_t *f = display_get(); int i = 0; while (i < FBS-1 && slot[i] && slot[i] != f) i++; if (!slot[i]) { slot[i] = f; low[i] = f->buffer; f->buffer = UncachedAddr(HIGH+i*0x100000); f->flags &= ~SURFACE_FLAGS_OWNEDBUFFER; } else if (low[i]) { free_uncached(low[i]); low[i] = NULL; } display_show(f); }
    for (int i = 0; i < FBS; i++) assertf(slot[i] && !low[i], "picture %d", i);
}
void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE); high_init(); rdpq_init(); t3d_init((T3DInitParams){}); vp = t3d_viewport_create_buffered(FBS*2);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS); dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS); mworld = malloc_uncached(sizeof(T3DMat4FP)); T3DMat4 m; t3d_mat4_identity(&m); for (int i = 0; i < 3; i++) m.m[i][i] = RU/MU; t3d_mat4_to_fixed_3x4(mworld, &m);
    for (int i = 0; i < SP_COUNT; i++) spr[i] = load_spr(SPN[i]);
}
int test_stop, test_z; static surface_t *fb; static void scissor(void) { rdpq_set_scissor(0, 0, SCRW, SCRH); }
static uint64_t dirty;
void gfx_begin(color_t clear) {
    static int lim = -1; int want = diag.run || !sv.cap30 ? 0 : 30; if (want != lim) { lim = want; display_set_fps_limit(want); }
#ifdef TEST_SCENE
    if (test_stop > 0 && frame_no == test_stop) *DP_STATUS = 1<<3; assertf(test_stop >= 0 || frame_no != -test_stop, "test");
#endif
    frame_no++; fi = frame_no % FBS; nmat = nvert = 0; stat_tris = 0; diag_wait(); fb = display_get(); diag_begin();
    // Nothing of this picture is queued before the RDP has finished the last one. Build 2 left this out and its graphics chip stopped on a console; no emulator shows it. It costs little: the first thing drawn is the kept room.
    rdpq_fence(); rdpq_attach(fb, &zb); t3d_frame_start(); rdpq_mode_antialias(AA_NONE); if (clear.a) { rdpq_clear(clear); rdpq_clear_z(ZBUF_MAX); dirty = ~0ull; }      // a kitchen brings its own depth, see room_show
    rdpq_set_scissor(0, 0, SCRW, SCRH);
}
float frame_dt(void) { static uint32_t last; uint32_t t = TICKS_READ(); float d = last ? TICKS_DISTANCE(last, t)/(float)TICKS_PER_SECOND : .0167f; last = t; return CLAMPF(d, .004f, .1f); }
void gfx_end(void) { pic_flush(); hud_flush(); diag_overlay(); diag_detach(); }
static void mark(vec3 p, float k); static bool marking;
T3DMat4FP *gfx_mat(void) { assertf(nmat < NMAT, "matrices"); return &mats[fi*NMAT+nmat++]; }
static T3DVertPacked *gfx_verts(int n) { if (nvert+n > NVERT) return NULL; T3DVertPacked *v = &dyn[(fi*NVERT+nvert)/2]; nvert += n; return v; }
void gfx_camera(void) {
    float cp = fm_cosf(cam.pitch), sp = fm_sinf(cam.pitch), cy = fm_cosf(cam.yaw), sy = fm_sinf(cam.yaw); cam.f = V3(-sy*cp, -sp, -cy*cp); cam.r = V3(cy, 0, -sy); cam.u = V3(-sy*sp, cp, -cy*sp); cam.pos = vsub(cam.at, vmul(cam.f, cam.dist));
    float a = sv.wide ? 16.f/9 : 4.f/3, fov = 2*atanf(tanf(cam.fov*PI/360)*(16.f/9)/a); vec3 e = vmul(cam.pos, RU), t = vmul(cam.at, RU); t3d_viewport_set_perspective(&vp, fov, a, fmaxf(1, cam.dist*.35f)*RU, (cam.dist*1.5f+14)*RU); t3d_viewport_look_at(&vp, &e, &t, &cam.u); t3d_viewport_attach(&vp);
}
bool gfx_project(vec3 p, float *x, float *y) { vec3 q = vmul(p, RU); T3DVec4 o; t3d_mat4_mul_vec3(&o, &vp.matCamProj, &q); if (o.v[3] < .1f*RU) return false; *x = (o.v[0]/o.v[3]*.5f+.5f)*SCRW; *y = (.5f-o.v[1]/o.v[3]*.5f)*SCRH; return true; }
void gfx_push(vec3 p, float y, float pi, float r, float kx, float ky, float kz) {
    if (marking) mark(V3(p.x, p.y+.45f*ky, p.z), fmaxf(kx, fmaxf(ky, kz)));
    float cy = fm_cosf(y), sy = fm_sinf(y), cp = 1, sp = 0, cr = 1, sr = 0; if (pi != 0) { cp = fm_cosf(pi); sp = fm_sinf(pi); } if (r != 0) { cr = fm_cosf(r); sr = fm_sinf(r); }      // Ry Rx Rz
    T3DMat4 q; kx *= RU/MU; ky *= RU/MU; kz *= RU/MU; q.m[0][0] = (cy*cr+sy*sp*sr)*kx; q.m[0][1] = cp*sr*kx; q.m[0][2] = (-sy*cr+cy*sp*sr)*kx; q.m[1][0] = (-cy*sr+sy*sp*cr)*ky; q.m[1][1] = cp*cr*ky; q.m[1][2] = (sy*sr+cy*sp*cr)*ky; q.m[2][0] = sy*cp*kz; q.m[2][1] = -sp*kz; q.m[2][2] = cy*cp*kz;
    q.m[0][3] = q.m[1][3] = q.m[2][3] = 0; q.m[3][0] = p.x*RU; q.m[3][1] = p.y*RU; q.m[3][2] = p.z*RU; q.m[3][3] = 1; T3DMat4FP *m = gfx_mat(); t3d_mat4_to_fixed_3x4(m, &q); t3d_matrix_push(m);
}

// ------------------------------------------------------------------ the room, drawn once and kept
// The camera stands still and so does the room: on the console it cost 13 ms a frame as triangles. So it is drawn once into a picture with its depth, and both are
// laid down at the start of every frame. That also replaces clearing the depth, for which the RSP had to wait until the previous picture was finished.
// Depth values survive the trip through a 16-bit texture but for the lowest bit, which only says how steep a surface is.
static uint64_t has_col; static int hx0, hy0, hx1, hy1;      // tiles with anything in them; the largest rectangle the room hides completely
// Only tiles something drew depth into since need their depth back: every gfx_push while depth is written marks the tiles its model can reach. Tiles are sent
// one by one, not as recorded blocks: the RSP waits for the RDP at every change of block, and the sound would wait with it.
static uint64_t dirty = ~0ull; float gfx_reach = .8f;
void gfx_all_dirty(void) { dirty = ~0ull; }
static void mark(vec3 p, float k) {
    vec3 q = vmul(p, RU); T3DVec4 o; t3d_mat4_mul_vec3(&o, &vp.matCamProj, &q); if (o.v[3] < .1f*RU) { dirty = ~0ull; return; } float iw = 1/o.v[3], r = gfx_reach*fmaxf(k, 1)*RU*iw, rx = r*fabsf(vp.matProj.m[0][0])*.5f*SCRW, ry = r*fabsf(vp.matProj.m[1][1])*.5f*SCRH, x = (o.v[0]*iw*.5f+.5f)*SCRW, y = (.5f-o.v[1]*iw*.5f)*SCRH;
    int x0 = (int)CLAMPF((x-rx)/64, 0, 5), x1 = (int)CLAMPF((x+rx)/64, -1, 4), y0 = (int)CLAMPF((y-ry)/32, 0, 8), y1 = (int)CLAMPF((y+ry)/32, -1, 7); if (x+rx < 0 || y+ry < 0) return; for (int j = y0; j <= y1; j++) for (int i = x0; i <= x1; i++) dirty |= 1ull << (j*5+i);
}
static void tiles(const surface_t *s, uint64_t which) {
    rdpq_set_texture_image(s); rdpq_set_tile(TILE0, FMT_RGBA16, 0, 128, NULL);      // once; rdpq_tex_upload_sub would do it for every tile, at 25 us of CPU each
    for (int i = 0; i < 40; i++) { if (!(which >> i & 1)) continue; int x = i % 5*64, y = i/5*32, h = y+32 > SCRH ? SCRH-y : 32; rdpq_load_tile(TILE0, x, y, x+64, y+h); rdpq_texture_rectangle(TILE0, x, y, x+64, y+h, x, y); }
}
void room_keep_begin(void) { rspq_wait(); memset(keep_c.buffer, 0, FB_BYTES); uint32_t *z = keep_z.buffer; for (int i = 0; i < SCRW*SCRH/2; i++) z[i] = ZBUF_MAX<<16 | ZBUF_MAX; rdpq_set_color_image(&keep_c); rdpq_set_z_image(&keep_z); rdpq_set_scissor(0, 0, SCRW, SCRH); }
void room_keep_end(void) {
    rdpq_sync_pipe(); rdpq_fence(); rspq_wait(); has_col = 0; static uint8_t up[41]; memset(up, 0, sizeof up); int best = 0; hx0 = hx1 = hy0 = hy1 = 0; const uint32_t *c = keep_c.buffer;
    for (int y = 0; y < SCRH; y += 8) {       // cells of 8x8; up[] is how many full cells there are in a column above and including this row
        for (int x = 0; x < SCRW; x += 8) { uint32_t any = 0, all = 0x00010001; for (int j = 0; j < 8; j++) for (int i = 0; i < 4; i++) { uint32_t v = c[((y+j)*SCRW+x)/2+i]; any |= v; all &= v; } if (any & 0x00010001) has_col |= 1ull << (y/32*5+x/64); up[x/8] = all == 0x00010001 ? up[x/8]+1 : 0; }
        for (int i = 0; i < 40; i++) for (int j = i, h = 99; j < 40 && up[j]; j++) { if (up[j] < h) h = up[j]; if ((j-i+1)*h > best) { best = (j-i+1)*h; hx0 = i*8; hx1 = (j+1)*8; hy1 = y+8; hy0 = hy1-h*8; } }
    }
    dirty = ~0ull; rdpq_set_color_image(fb); rdpq_set_z_image(&zb); scissor();
}
bool room_around(int i) {       // the four strips around what the room hides, for the moving ground below it
    const int r[4][4] = { {0, 0, SCRW, hy0}, {0, hy1, SCRW, SCRH}, {0, hy0, hx0, hy1}, {hx1, hy0, SCRW, hy1} }; if (i == 4) { rdpq_sync_pipe(); scissor(); return false; }
    if (r[i][2] <= r[i][0] || r[i][3] <= r[i][1]) return false; rdpq_sync_pipe(); rdpq_set_scissor(r[i][0], r[i][1], r[i][2], r[i][3]); return true;
}
static void copy_mode(bool holes) { rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_blender(0); rdpq_mode_dithering(DITHER_NONE_NONE); rdpq_mode_zbuf(false, false); rdpq_mode_antialias(AA_NONE); rdpq_mode_persp(false); rdpq_mode_filter(FILTER_POINT); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_alphacompare(holes ? 128 : 0); rdpq_mode_end(); }
void room_show(bool holes) { copy_mode(holes); tiles(&keep_c, has_col); }
void room_depth(void) { copy_mode(false); rdpq_set_color_image(&zb); scissor(); tiles(&keep_z, dirty); rdpq_sync_pipe(); rdpq_set_color_image(fb); scissor();
#ifdef TEST_SCENE
    if (test_z) { extern int level_cur; rdpq_fence(); rspq_wait(); int bad = 0, n = __builtin_popcountll(dirty); uint16_t *a = zb.buffer, *b = keep_z.buffer; for (int i = 0; i < SCRW*SCRH; i++) bad += (a[i]^b[i])>>1 != 0; static int f, tot, tn; tot += bad; tn += n; if (++f % 30 == 0) { debugf("DEPTH level %d: %d pixels wrong, %d of 40 tiles a picture\n", level_cur, tot, tn/30); tot = tn = 0; } }
#endif
    dirty = 0;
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
    marking = zw; rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(cb); rdpq_mode_blender(bl); rdpq_mode_fog(0); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(zc, zw); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_persp(tex); rdpq_mode_end();
    t3d_fog_set_enabled(false); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
}
void mode_ground(sprite_t *tex, float s, float t, bool behind) {     // behind: hidden by what has depth already
    base(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1)), 0, behind, false, true); rdpq_texparms_t p = { .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE, .s.translate = s, .t.translate = t }; rdpq_sync_tile(); rdpq_sync_load(); rdpq_mode_tlut(TLUT_RGBA16); rdpq_sprite_upload(TILE0, tex, &p); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT | (behind ? T3D_FLAG_DEPTH : 0));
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
void bb_quad(vec3 a, vec3 b, vec3 c, vec3 d, color_t col) {
    if (bbnone || (!bbv && !(bbv = gfx_verts(56)))) { bbnone = true; return; } uint32_t k = color_to_packed32(col); int i = bbn*4; quad_vert(bbv, i, a, 0, 0, k); quad_vert(bbv, i+1, b, bbs, 0, k); quad_vert(bbv, i+2, c, 0, bbt, k); quad_vert(bbv, i+3, d, bbs, bbt, k); if (++bbn == 14) bb_flush();
}
void quads_begin(void) { base(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1)), 0, true, false, false); rdpq_mode_tlut(TLUT_NONE); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_DEPTH); bbn = 0; bbv = NULL; bbnone = false; t3d_matrix_push(mworld); }
void bb_draw(vec3 p, float w, float h, float rot, color_t c) { vec3 r = cam.r, u = cam.u; if (rot != 0) { float k = fm_cosf(rot), s = fm_sinf(rot); vec3 q = vadd(vmul(r, k), vmul(u, s)); u = vsub(vmul(u, k), vmul(r, s)); r = q; } r = vmul(r, w); u = vmul(u, h); bb_quad(vadd(vsub(p, r), u), vadd(vadd(p, r), u), vsub(vsub(p, r), u), vsub(vadd(p, r), u), c); }
void bb_flat(vec3 p, float w, float h, color_t c) { bb_quad(V3(p.x-w, p.y, p.z-h), V3(p.x+w, p.y, p.z-h), V3(p.x-w, p.y, p.z+h), V3(p.x+w, p.y, p.z+h), c); }
void bb_end(void) { bb_flush(); t3d_matrix_pop(1); }
