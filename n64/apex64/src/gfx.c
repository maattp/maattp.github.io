// Frame setup, per-frame pools, mesh batches and billboards.
#include "game.h"

T3DViewport vp;
Camera cam;
int frame_no, frame_idx, stat_tris; bool gfx_mirror; float HX = 1;
sprite_t *spr_smoke, *spr_glow, *spr_shadow, *spr_flare, *spr_ghost, *spr_beam;

#define NMAT 128
#define NVERT 2048
static T3DMat4FP *mats; static T3DVertPacked *dyn;
static int nmat, nvert;

sprite_t *load_spr(const char *name) {
    char b[64]; sprintf(b, "rom:/%s.sprite", name); return sprite_load(b);
}

void gfx_init(void) {
    display_init(RESOLUTION_320x240, DEPTH_16_BPP, FBS, GAMMA_NONE, FILTERS_RESAMPLE_ANTIALIAS_DEDITHER);
    display_set_fps_limit(30);
    rdpq_init();
    t3d_init((T3DInitParams){});
    vp = t3d_viewport_create_buffered(FBS*2);
    mats = malloc_uncached(sizeof(T3DMat4FP)*NMAT*FBS);
    dyn = malloc_uncached(sizeof(T3DVertPacked)*NVERT/2*FBS);
    spr_smoke = load_spr("smoke.ia8"); spr_glow = load_spr("glow.ia8"); spr_shadow = load_spr("shadow.i4");
    spr_flare = load_spr("flare.ia8"); spr_ghost = load_spr("ghost.ia8"); spr_beam = load_spr("beam.i4");
}

static surface_t *fb;
void gfx_wait(void) { if (!fb) { diag_wait(); fb = display_get(); diag_begin(); } }

void gfx_begin(void) {
    gfx_wait(); HX = sv.opt_wide ? .75f : 1;
    frame_no++; frame_idx = frame_no % FBS;
    nmat = nvert = 0; stat_tris = 0;
    rdpq_attach(fb, display_get_zbuf()); fb = NULL;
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
    t3d_viewport_set_perspective(&vp, T3D_DEG_TO_RAD(c->fov), (float)SCRW/SCRH/HX, (c->near ? c->near : 1)*WU, 900.0f*WU);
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

void gfx_draw_part(void *base, const PartTab *t) {
    const Batch *b = (const Batch *)((uint8_t *)base+t->off);
    for (int i = 0; i < t->n; i++, b++) {
        if (b->nv) t3d_vert_load((T3DVertPacked *)((uint8_t *)base+b->vert), 0, b->nv);
        int16_t *ix = (int16_t *)((uint8_t *)base+b->idx);
        if (b->last) t3d_tri_draw_strip_and_sync(ix, b->ni); else t3d_tri_draw_strip(ix, b->ni);
        stat_tris += b->ni;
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
    *x = (o.v[0]/o.v[3]*.5f+.5f)*SCRW; *y = (.5f-o.v[1]/o.v[3]*.5f)*SCRH;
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
