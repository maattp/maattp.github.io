// Frame setup, per-frame pools, mesh batches and billboards.
#include "game.h"

T3DViewport vp;
Camera cam;
View view = { 0, SCRH, 0, false, 1, 1 };
int frame_no, frame_idx, stat_tris; bool gfx_mirror; float HX = 1;
sprite_t *spr_smoke, *spr_glow, *spr_shadow, *spr_flare, *spr_ghost, *spr_beam;

#define NMAT 128
#define NVERT 2048
static T3DMat4FP *mats; static T3DVertPacked *dyn;
static int nmat, nvert;

sprite_t *load_spr(const char *name) {
    char b[64]; sprintf(b, "rom:/%s.sprite", name); return sprite_load(b);
}

static void high_init(void), move_pictures(void);
void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE_ANTIALIAS_DEDITHER);
    high_init(); move_pictures(); display_set_fps_limit(30);
    rdpq_init();
    t3d_init((T3DInitParams){});
    vp = t3d_viewport_create_buffered(FBS*2);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS);
    dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS);
    spr_smoke = load_spr("smoke.ia8"); spr_glow = load_spr("glow.ia8"); spr_shadow = load_spr("shadow.i4");
    spr_flare = load_spr("flare.ia8"); spr_ghost = load_spr("ghost.ia8"); spr_beam = load_spr("beam.i4");
}

// ------------------------------------------------- the upper 4 MB
// Each megabyte of N64 memory keeps one row open at a time, and two users in the same megabyte keep closing each other's. So the
// three pictures get a megabyte each, the depth buffers the last one, and everything else stays in the lower four.
#define HIGH 0x80400000
#define FB_BYTES (SCRW*SCRH*2)
static surface_t zb[2], *slot[FBS]; static void *low[FBS];
static void high_init(void) {
    extern void *sbrk_top(int); char *p = sbrk_top(0x3F0000); assertf(p == (char *)HIGH, "upper memory at %p", p);
    data_cache_hit_invalidate(p, 0x3F0000);
    memset(UncachedAddr(p), 0, 0x3F0000);
    for (int i = 0; i < 2; i++) zb[i] = surface_make_linear(UncachedAddr(HIGH+0x300000+i*0x28000), FMT_RGBA16, SCRW, SCRH);
}
void *gfx_spare(size_t *n) { *n = 0x100000-0x28000; return (void *)(HIGH+0x28000); }       // beside the first picture, for what is rarely touched

static surface_t *fb;
// The display only hands out its pictures in turn, so show a few blank ones, moving each as it comes round; the second time the old memory is free.
static void move_pictures(void) {
    for (int k = 0; k < FBS*2+2; k++) {
        surface_t *f = display_get(); int i = 0; while (i < FBS-1 && slot[i] && slot[i] != f) i++;
        if (!slot[i]) { slot[i] = f; low[i] = f->buffer; f->buffer = UncachedAddr(HIGH+i*0x100000); }
        else if (low[i]) { free_uncached(low[i]); low[i] = NULL; }
        display_show(f);
    }
    for (int i = 0; i < FBS; i++) assertf(slot[i] && !low[i], "picture %d", i);
}
// libdragon's crash screen closes the display, which frees the pictures. These did not come from malloc, and freeing them was a second
// crash that left the screen black. display_get marks them as owned every time, so catch the call itself (--wrap in the Makefile).
void __real_surface_free(surface_t *s);
void __wrap_surface_free(surface_t *s) { if (PhysicalAddr(s->buffer) >= PhysicalAddr((void *)HIGH)) s->flags &= ~SURFACE_FLAGS_OWNEDBUFFER; __real_surface_free(s); }
void gfx_wait(void) { if (!fb) { diag_wait(); fb = display_get(); diag_begin(); } }

// Clears by RSP, like rdpq_clear_z, which first waits for the RDP to finish the whole previous frame. With two depth buffers there
// is nothing to wait for: of three pictures one is free and one is on screen, so the frame before last is finished.
static surface_t *zbuf(void) { return &zb[frame_no & 1]; }
static int sun[2] = {-1, -1}; static float sun_seen;
float gfx_sun_seen(float x, float y) { sun[zbuf()-zb] = (int)y*SCRW+(int)x; return sun_seen; }       // share of the sun in view; x, y at least 3 inside the picture
void gfx_clear_z(void) {
    static uint8_t tmp[1280] __attribute__((aligned(16))); static_assert(FB_BYTES % 4096 == 2048 && FB_BYTES % 2048 == 0);
    // what is about to be wiped is the finished picture of two frames ago: see there whether anything hid the sun
    int q = zbuf()-zb; volatile uint16_t *z = zb[q].buffer; sun_seen = 0;
    if (sun[q] >= 0) for (int k = 0; k < 5; k++) { static const int o[5] = {0, -3, 3, -3*SCRW, 3*SCRW}; sun_seen += z[sun[q]+o[k]] >= 0xFFF0 ? .2f : 0; }
    sun[q] = -1;
    rspq_write(RDPQ_OVL_ID, RDPQ_CMD_CLEAR_ZBUFFER, PhysicalAddr(zbuf()->buffer), (FB_BYTES/2048-1)<<12 | 2047, PhysicalAddr(tmp), ZBUF_MAX);
}

void gfx_begin(void) {
    gfx_wait(); HX = sv.opt_wide ? .75f : 1;
    frame_no++; frame_idx = frame_no % FBS;
    nmat = nvert = 0; stat_tris = 0;
    rdpq_attach(fb, zbuf()); fb = NULL;
    t3d_frame_start();
}

void gfx_end(void) { diag_end(); diag_show(); }

T3DMat4FP *gfx_mat(void) { assertf(nmat < NMAT, "matrices"); return &mats[frame_idx*NMAT+nmat++]; }

T3DVertPacked *gfx_verts(int n) {
    assertf(nvert+n <= NVERT, "verts");
    T3DVertPacked *v = &dyn[(frame_idx*NVERT+nvert)/2]; nvert += n; return v;
}

vec3 gfx_eye;
void gfx_camera(const Camera *c) {
    gfx_eye = c->pos;
    vec3 e = {{c->pos.x*WU, c->pos.y*WU, c->pos.z*WU}}, t = {{c->target.x*WU, c->target.y*WU, c->target.z*WU}};
    vec3 up = {{0, 1, 0}};
    if (c->roll != 0) {
        vec3 f; t3d_vec3_diff(&f, &t, &e); t3d_vec3_norm(&f);
        vec3 r; t3d_vec3_cross(&r, &f, &up); t3d_vec3_norm(&r);
        for (int i = 0; i < 3; i++) up.v[i] = up.v[i]*fm_cosf(c->roll)+r.v[i]*fm_sinf(c->roll);
    }
    t3d_viewport_set_area(&vp, 0, view.y, SCRW, view.h);
    t3d_viewport_set_perspective(&vp, T3D_DEG_TO_RAD(c->fov), (float)SCRW/view.h/HX, (c->near ? c->near : 1)*WU, 900.0f*WU);
    t3d_viewport_look_at(&vp, &e, &t, &up);
    t3d_viewport_attach(&vp);
}

// -------------------------------------------------- meshes
void gfx_fix_parts(void *base, const PartTab *t, int n) {
    for (int p = 0; p < n; p++) {
        Batch *b = (Batch *)((uint8_t *)base+t[p].off);
        for (int i = 0; i < t[p].n; i++) t3d_indexbuffer_convert((int16_t *)((uint8_t *)base+b[i].idx), b[i].ni);
    }
}

// libdragon hands the RDP its commands in two buffers. Ours are larger than the 64K it was made for, so that the RSP seldom waits, but
// an unbroken run longer than that is something nobody has tried on a console: break them up well before.
#define RUN_TRIS 240
static int run_tris;
void gfx_fresh(void) { run_tris = 0; }
void gfx_cut(void) { rspq_write(0, 9, 0, 0, 0); run_tris = 0; }      // RSPQ_CMD_RDP_SET_BUFFER with nothing: on to the next buffer
void gfx_draw_part(void *base, const PartTab *t) {
    const Batch *b = (const Batch *)((uint8_t *)base+t->off);
    for (int i = 0; i < t->n; i++, b++) {
        if (b->nv) t3d_vert_load((T3DVertPacked *)((uint8_t *)base+b->vert), 0, b->nv);
        int16_t *ix = (int16_t *)((uint8_t *)base+b->idx);
        if (b->last) t3d_tri_draw_strip_and_sync(ix, b->ni); else t3d_tri_draw_strip(ix, b->ni);
        stat_tris += b->ni; run_tris += b->ni; if (b->last && run_tris > RUN_TRIS) gfx_cut();
    }
}

// R is column vectors: right-handed basis (left, up, forward) as rows of 3
void gfx_mat_trs(T3DMat4FP *m, const float R[9], vec3 pos, float s) {
    T3DMat4 q;
    for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) q.m[i][j] = R[i*3+j]*s; q.m[i][3] = 0; }
    q.m[3][0] = pos.x*WU; q.m[3][1] = pos.y*WU; q.m[3][2] = pos.z*WU; q.m[3][3] = 1;
    if (gfx_mirror) for (int i = 0; i < 4; i++) q.m[i][1] = -q.m[i][1];      // reflection in the plane y = 0
    t3d_mat4_to_fixed_3x4(m, &q);
}

bool gfx_project(vec3 p, float *x, float *y, float *w) {
    vec3 q = {{p.x*WU, p.y*WU, p.z*WU}}; T3DVec4 o;
    t3d_mat4_mul_vec3(&o, &vp.matCamProj, &q);
    *w = o.v[3]; if (o.v[3] < 1) return false;
    *x = (o.v[0]/o.v[3]*.5f+.5f)*SCRW; *y = view.y+(.5f-o.v[1]/o.v[3]*.5f)*view.h;
    return true;
}

// -------------------------------------------------- dynamic quads
void quad_vert(T3DVertPacked *vb, int i, vec3 p, float s, float t, uint32_t rgba) {
    T3DVertPacked *v = &vb[i>>1];
    int16_t *q = i & 1 ? v->posB : v->posA;
    q[0] = (int16_t)(p.x*32); q[1] = (int16_t)(p.y*32); q[2] = (int16_t)(p.z*32);
    if (i & 1) { v->normB = 0; v->rgbaB = rgba; v->stB[0] = s*32; v->stB[1] = t*32; }
    else { v->normA = 0; v->rgbaA = rgba; v->stA[0] = s*32; v->stA[1] = t*32; }
}

static T3DVertPacked *bbv; static int bbn; static vec3 bbr, bbu;

static void bb_flush(void) {
    if (!bbn) return;
    t3d_vert_load(bbv, 0, bbn*4); t3d_quad_draw_unindexed(0, bbn); t3d_tri_sync();
    bbn = 0; bbv = NULL;
}

void bb_begin(sprite_t *s, bool decal) {
    rdpq_sync_pipe();
    rdpq_mode_begin();
    rdpq_mode_combiner(RDPQ_COMBINER1((SHADE,0,TEX0,0), (TEX0,0,SHADE,0)));
    rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    rdpq_mode_fog(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE);
    rdpq_mode_zbuf(true, false); rdpq_mode_zmode(decal ? ZMODE_DECAL : ZMODE_STANDARD);
    rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0);
    rdpq_mode_end();
    rdpq_sprite_upload(TILE0, s, NULL);
    t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT);
    vec3 f; t3d_vec3_diff(&f, &cam.target, &cam.pos); t3d_vec3_norm(&f);
    vec3 up = {{0, 1, 0}}; t3d_vec3_cross(&bbr, &f, &up); t3d_vec3_norm(&bbr); t3d_vec3_cross(&bbu, &bbr, &f);
    bbn = 0; bbv = NULL;
}

// quads for t3d_quad_draw_unindexed: 0,1,2 / 3,2,1
void bb_draw(vec3 p, float z, color_t c) {
    if (!bbv) { bbv = gfx_verts(56); }
    uint32_t col = color_to_packed32(c);
    for (int k = 0; k < 4; k++) {
        float a = (k & 1 ? z : -z), b = (k & 2 ? z : -z);
        vec3 q = {{p.x+bbr.x*a+bbu.x*b, p.y+bbr.y*a+bbu.y*b, p.z+bbr.z*a+bbu.z*b}};
        quad_vert(bbv, bbn*4+k, q, k & 1 ? 32 : 0, k & 2 ? 0 : 32, col);
    }
    if (++bbn == 14) bb_flush();
}

void bb_end(void) { bb_flush(); }
