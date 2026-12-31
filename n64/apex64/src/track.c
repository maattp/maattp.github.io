// Circuit data, sky, chunk rendering and surface queries.
#include "game.h"

#define C(r,g,b) {r,g,b,255}
const TrackInfo TRACKS[NTRACKS] = {
  { "HARTFIELD PARK", "hartfield", "ENGLAND", "Flat-out straights and big stops.", 3, 2.85f, 0, "tree0.ci4", "line0.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4",
    C(188,210,228), C(40,92,180), C(112,160,216), C(200,220,234), C(96,118,70), 180, 560,
    {.42f,.47f,.55f}, {.92f,.88f,.80f}, C(40,52,70), C(255,255,255), .62f },
  { "PINE RIDGE", "pineridge", "SWITZERLAND", "Narrow, fast and up in the clouds.", 2, 3.42f, 1, "tree1.ci4", "line1.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4",
    C(200,214,228), C(52,100,176), C(130,172,214), C(214,226,236), C(74,96,66), 150, 520,
    {.42f,.47f,.56f}, {.94f,.88f,.77f}, C(38,54,64), C(255,255,252), .60f },
  { "COSTA SOLARA", "solara", "MEDITERRANEAN", "Sunset streets above the sea.", 3, 2.95f, 2, "tree2.ci4", "line0.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4",
    C(244,176,128), C(58,62,128), C(190,112,128), C(255,190,116), C(150,110,96), 200, 640,
    {.50f,.42f,.52f}, {1.0f,.72f,.46f}, C(70,42,60), C(255,226,176), .66f },
  { "NEON BAY", "neonbay", "JAPAN", "Midnight expressway. Walls everywhere.", 3, 2.89f, 3, "tree2.ci4", "line0.ci4", "bldg2.ci4", "bldg3.ci4", "roadcity.i4",
    C(34,32,64), C(5,6,18), C(16,17,44), C(52,46,88), C(22,22,40), 150, 480,
    {.46f,.46f,.58f}, {.34f,.32f,.40f}, C(22,20,54), C(226,240,255), .85f },
};
static void *blob, *mesh; static uint8_t *pan;
static sprite_t *tex[M_COUNT]; static sprite_t *spr_cloud;
static T3DVertPacked *dome, *panv, *cloudv, *seav;
static T3DMat4FP *mworld;

static const char *mat_file(int m, const TrackInfo *t) {
    static const char *f[M_COUNT] = { 0, "curb.ci4", "grass.i4", "dirt.i4", "wall.i4", "rail.ci4", "rock.i4", "water.i4", "crowd.ci4", 0, 0, 0,
        "checker.ci4", "chevron.ci4", "ad0.ci4", "ad1.ci4", "ad2.ci4", "ad3.ci4", "ad4.ci4", "ad5.ci4", "garage.ci4", 0, 0, "glow.ia8" };
    switch (m) { case M_ROAD: return t->road; case M_BLDG0: return t->b0; case M_BLDG1: return t->b1; case M_LINE: return t->line; case M_TREE: return t->tree; }
    return f[m];
}

static uint32_t mixc(color_t a, color_t b, float t) {
    return color_to_packed32(RGBA32((int)lerpf(a.r, b.r, t), (int)lerpf(a.g, b.g, t), (int)lerpf(a.b, b.b, t), 255));
}

// The sky is a dome of 16 sectors around the camera, in metres*32 model units scaled by half (like the track).
#define DR 400.0f
static rspq_block_t *mapblk, *panblk[32], *matblk[M_COUNT], *domeblk;
static void drop(rspq_block_t **b) { if (*b) { rspq_block_free(*b); *b = NULL; } }
static vec3 sph(float az, float el, float r) { return (vec3){{fm_sinf(az)*fm_cosf(el)*r, fm_sinf(el)*r, fm_cosf(az)*fm_cosf(el)*r}}; }
#define NEL 7
static void build_sky(const TrackInfo *t) {
    static const float el[NEL] = { -1.5f, -.10f, -.012f, .02f, .12f, .42f, 1.5f };
    dome = malloc_uncached(sizeof(T3DVertPacked)*17*NEL);
    vec3 sun = trk.sun; float saz = fm_atan2f(sun.x, sun.z);
    for (int e = 0; e < NEL; e++) for (int i = 0; i < 17*2; i++) {
        float az = (i % 17)*2*PI/16;
        uint32_t c;
        float near = fmaxf(0, fm_cosf(az-saz)); near = near*near*near*(t->theme == 2 ? .55f : t->theme == 3 ? 0 : .22f);
        color_t warm = t->theme == 2 ? RGBA32(255, 214, 120, 255) : RGBA32(255, 250, 236, 255);
        color_t tmp;
        switch (e) { case 0: c = mixc(t->ground, t->ground, 0); break; case 1: c = mixc(t->ground, t->fog, .45f); break; case 2: c = mixc(t->fog, t->fog, 0); break;
            case 3: tmp = color_from_packed32(mixc(t->sky2, warm, near)); c = color_to_packed32(tmp); break;
            case 4: tmp = color_from_packed32(mixc(t->sky2, t->sky1, .55f)); c = mixc(tmp, warm, near*.8f); break;
            case 5: tmp = color_from_packed32(mixc(t->sky1, t->sky0, .45f)); c = mixc(tmp, warm, near*.25f); break; default: c = mixc(t->sky0, t->sky0, 0); }
        if (i < 17) quad_vert(dome, e*17+i, sph(az, el[e], DR), 0, 0, c);
    }
    panv = malloc_uncached(sizeof(T3DVertPacked)*2*32);
    for (int i = 0; i < 32; i++) {
        float a0 = -i*2*PI/32, a1 = -(i+1)*2*PI/32, e0 = -.018f, e1 = e0+2*PI/32;
        uint32_t w = 0xFFFFFFFF;
        quad_vert(panv, i*4+0, sph(a0, e0, DR), 0, 63.5f, w); quad_vert(panv, i*4+1, sph(a1, e0, DR), 64, 63.5f, w);
        quad_vert(panv, i*4+2, sph(a0, e1, DR), 0, 0, w); quad_vert(panv, i*4+3, sph(a1, e1, DR), 64, 0, w);
    }
    cloudv = malloc_uncached(sizeof(T3DVertPacked)*(17*2+2));
    color_t cc = t->theme == 2 ? RGBA32(255, 186, 150, 200) : t->theme == 3 ? RGBA32(210, 220, 255, 230) : RGBA32(255, 255, 255, 235);
    for (int i = 0; i < 17*4; i++) {
        int e = i/17; static const float ce[4] = { .10f, .20f, .42f, 1.0f };
        color_t q = cc; if (e == 0 || e == 3) q.a = t->theme == 3 ? 120 : 0;
        float k = t->theme == 3 ? 64 : 32;
        quad_vert(cloudv, i, sph((i % 17)*2*PI/16, ce[e], DR), t->theme == 3 ? (i % 17)*k : fm_sinf((i % 17)*2*PI/16+.55f)/tanf(ce[e])*52, t->theme == 3 ? e*50 : fm_cosf((i % 17)*2*PI/16+.55f)/tanf(ce[e])*52, color_to_packed32(q));
    }
    // sea: concentric rings, texture scrolled by the camera position
    seav = malloc_uncached(sizeof(T3DVertPacked)*(17*2+2));
    static const float sr[4] = { 0, 60, 230, 900 };
    for (int i = 0; i < 17*4; i++) {
        int e = i/17; float az = (i % 17)*2*PI/16; vec3 p = {{fm_sinf(az)*sr[e], 0, fm_cosf(az)*sr[e]}};
        float near = fmaxf(0, fm_cosf(az-saz)); near = near*near*near*near;
        color_t deep = RGBA32(62, 84, 118, 255), hot = RGBA32(255, 196, 128, 255);
        color_t q = color_from_packed32(mixc(deep, hot, near*.9f)); if (e == 3) q = color_from_packed32(mixc(q, t->fog, .75f));
        quad_vert(seav, i, p, p.x*.9f, p.z*.9f, color_to_packed32(q));
    }
}

void track_load(int id) {
    const TrackInfo *t = &TRACKS[id]; char b[64]; int sz;
    trk.inf = t; trk.id = id;
    sprintf(b, "rom:/%s.trk", t->file); blob = asset_load(b, &sz);
    trk.h = blob; trk.s = (Sample *)((uint8_t *)blob+trk.h->smp); trk.cams = (TvCam *)((uint8_t *)blob+trk.h->cams);
    trk.c = (Chunk *)((uint8_t *)blob+64); trk.ns = trk.h->ns; trk.ds = trk.h->ds; trk.len = trk.h->len;
    mesh = (uint8_t *)blob+64+32*trk.h->nc; trk.sun = (vec3){{trk.h->sun[0], trk.h->sun[1], trk.h->sun[2]}};
    for (int i = 0; i < trk.h->nc; i++) {
        gfx_fix_parts(mesh, (PartTab *)((uint8_t *)blob+trk.c[i].o0), trk.c[i].n0);
        gfx_fix_parts(mesh, (PartTab *)((uint8_t *)blob+trk.c[i].o1), trk.c[i].n1);
    }
    data_cache_hit_writeback_invalidate(blob, sz);
    for (int m = 0; m < M_COUNT; m++) { const char *f = mat_file(m, t); tex[m] = f ? load_spr(f) : NULL; }
    spr_cloud = load_spr(t->theme == 3 ? "stars.i4" : "clouds.i4");
    sprintf(b, "rom:/pan%d.pan", t->theme); pan = asset_load(b, &sz); data_cache_hit_writeback_invalidate(pan, sz);
    build_sky(t);
    mworld = malloc_uncached(sizeof(T3DMat4FP));
    float I[9] = {1,0,0, 0,1,0, 0,0,1}; gfx_mat_trs(mworld, I, (vec3){{0,0,0}}, .5f);
}

void track_free(void) {
    rspq_wait(); drop(&mapblk); drop(&domeblk); for (int i = 0; i < 32; i++) drop(&panblk[i]); for (int i = 0; i < M_COUNT; i++) drop(&matblk[i]);
    for (int m = 0; m < M_COUNT; m++) if (tex[m]) { sprite_free(tex[m]); tex[m] = NULL; }
    sprite_free(spr_cloud); free(blob); free(pan);
    free_uncached(dome); free_uncached(panv); free_uncached(cloudv); free_uncached(seav); free_uncached(mworld);
}

void track_draw_sky(void) {
    const TrackInfo *t = trk.inf;
    T3DMat4FP *m = gfx_mat(); float I[9] = {1,0,0, 0,1,0, 0,0,1};
    gfx_mat_trs(m, I, cam.pos, .5f);
    t3d_fog_set_enabled(false);
    t3d_matrix_push(m);
    if (!domeblk) { rspq_block_begin();
    rdpq_sync_pipe();
    rdpq_mode_begin();
    rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR);
    rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(false, false);
    rdpq_mode_end();
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    for (int e = 0; e < NEL-1; e++) {
        // vertices are packed in pairs, so odd rows start inside a pair
        t3d_vert_load(dome+(e*17)/2, 0, 36); int o = (e*17) & 1;
        for (int i = 0; i < 16; i++) { int a = o+i, b = a+17; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); }
        t3d_tri_sync();
    }
    // clouds or stars
    rdpq_sync_pipe();
    rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_end();
    rdpq_sprite_upload(TILE0, spr_cloud, &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE });
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
    for (int e = 0; e < 3; e++) {
        t3d_vert_load(cloudv+(e*17)/2, 0, 36); int o = (e*17) & 1;
        for (int i = 0; i < 16; i++) { int a = o+i, b = a+17; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); }
        t3d_tri_sync();
    }
    domeblk = rspq_block_end(); }
    rspq_block_run(domeblk);
    // sun or moon
    if (t->theme != 3) {
        rdpq_sync_pipe();
        T3DVertPacked *v = gfx_verts(8);
        vec3 s = trk.sun, u = {{0, 1, 0}}, r; t3d_vec3_cross(&r, &s, &u); t3d_vec3_norm(&r); t3d_vec3_cross(&u, &r, &s);
        float z0 = t->theme == 2 ? 150 : 110, z1 = t->theme == 2 ? 40 : 26;
        uint32_t c0 = t->theme == 2 ? 0xFFB46CB0 : 0xFFF8E090, c1 = t->theme == 2 ? 0xFFF4D0FF : 0xFFFFFFFF;
        for (int k = 0; k < 8; k++) {
            float z = k < 4 ? z0 : z1, a = k & 1 ? z : -z, b = k & 2 ? z : -z;
            quad_vert(v, k, (vec3){{s.x*DR+r.x*a+u.x*b, s.y*DR+r.y*a+u.y*b, s.z*DR+r.z*a+u.z*b}}, k & 1 ? 32 : 0, k & 2 ? 0 : 32, k < 4 ? c0 : c1);
        }
        rdpq_sprite_upload(TILE0, spr_glow, NULL);
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
        t3d_vert_load(v, 0, 8); t3d_quad_draw_unindexed(0, 2); t3d_tri_sync();
    }
    // panorama
    rdpq_sync_pipe();
    rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_blender(0); rdpq_mode_alphacompare(110); rdpq_mode_tlut(TLUT_RGBA16); rdpq_mode_end();
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
    float fx = cam.target.x-cam.pos.x, fz = cam.target.z-cam.pos.z, l = sqrtf(fx*fx+fz*fz); fx /= l; fz /= l;
    float lim = fm_cosf(fminf(1.2f, cam.fov*.0174f*.72f+.22f));
    for (int i = 0; i < 32; i++) {
        float a = -(i+.5f)*2*PI/32;
        if (fm_sinf(a)*fx+fm_cosf(a)*fz < lim) continue;
        uint8_t *p = pan+i*2080; if (!((uint32_t *)p)[0] && !((uint32_t *)p)[1]) continue;
        if (!panblk[i]) {
            rspq_block_begin(); surface_t sf = surface_make_linear(p+32, FMT_CI4, 64, 64);
            rdpq_tex_upload(TILE0, &sf, NULL); rdpq_tex_upload_tlut((uint16_t *)p, 0, 16);
            t3d_vert_load(panv+i*2, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync(); panblk[i] = rspq_block_end();
        }
        rspq_block_run(panblk[i]);
    }
    t3d_matrix_pop(1);
    if (t->theme == 2) {                                    // the sea sits at height zero, under everything else
        T3DMat4FP *s = gfx_mat(); gfx_mat_trs(s, I, (vec3){{cam.pos.x, 0, cam.pos.z}}, .5f);
        t3d_matrix_push(s); rdpq_sync_pipe();
        rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,SHADE), (0,0,0,1))); rdpq_mode_alphacompare(0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_end();
        rdpq_sprite_upload(TILE0, tex[M_WATER], &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE });
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_UV_OFFSET, (int)(cam.pos.x*.9f*32) & 2047, ((int)(cam.pos.z*.9f*32)+frame_no*12) & 2047);
        for (int e = 0; e < 3; e++) {
            t3d_vert_load(seav+(e*17)/2, 0, 36); int o = (e*17) & 1;
            for (int i = 0; i < 16; i++) { int a = o+i, b = a+17; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); }
            t3d_tri_sync();
        }
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
        t3d_matrix_pop(1);
    }
}

static bool is_cut(int m) { return m == M_RAIL || m == M_LINE || m == M_TREE; }

static void set_mat(int m) {
    if (matblk[m]) { rspq_block_run(matblk[m]); return; }
    rspq_block_begin();
    rdpq_sync_pipe();
    int kind = m == M_SOLID ? 1 : is_cut(m) ? 2 : m == M_GLOW ? 3 : m == M_CHECKER ? 4 : 0;
    {
        rdpq_mode_begin();
        rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE);
        rdpq_mode_alphacompare(kind == 2 ? 120 : 0);
        rdpq_mode_zbuf(true, kind != 3); rdpq_mode_zmode(kind == 4 ? ZMODE_DECAL : ZMODE_STANDARD);
        rdpq_mode_blender(kind == 3 ? RDPQ_BLENDER_MULTIPLY : 0);
        rdpq_mode_fog(kind == 3 ? 0 : RDPQ_FOG_STANDARD);
        rdpq_mode_antialias(kind == 3 ? AA_NONE : AA_STANDARD);
        if (kind == 1) rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1)));
        else if (kind == 2 || kind == 3) rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,TEX0)));
        else rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1)));
        rdpq_mode_end();
    }
    if (tex[m]) {
        rdpq_texparms_t p = { .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE };
        if (m == M_LINE || m == M_RAIL) p.t.repeats = 1;
        if (m == M_TREE || m == M_GLOW) p.s.repeats = p.t.repeats = 1;
        rdpq_sprite_upload(TILE0, tex[m], &p);
        if (kind == 2 || kind == 3) rdpq_mode_mipmap(MIPMAP_NONE, 0);
    }
    t3d_state_set_drawflags((tex[m] ? T3D_FLAG_TEXTURED : 0) | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT | T3D_FLAG_CULL_BACK);
    matblk[m] = rspq_block_end(); rspq_block_run(matblk[m]);
}

void track_draw(void) {
    const TrackInfo *t = trk.inf;
    static struct { int c, lod; float d; } vis[96]; int nv = 0;
    for (int i = 0; i < trk.h->nc; i++) {
        Chunk *c = &trk.c[i]; vec3 p = {{c->x*WU, c->y*WU, c->z*WU}};
        float d = sqrtf(sqf(c->x-cam.pos.x)+sqf(c->z-cam.pos.z))*(cam.fov/62.0f);
        if (d-c->r > t->fog1+30) continue;
        if (!t3d_frustum_vs_sphere(&vp.viewFrustum, &p, c->r*WU)) continue;
        if (nv < 96) { vis[nv].c = i; vis[nv].lod = d > 60; vis[nv].d = d; nv++; }
    }
    rdpq_mode_begin();
    rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_dithering(DITHER_SQUARE_SQUARE);
    rdpq_mode_antialias(AA_STANDARD); rdpq_mode_zbuf(true, true);
    rdpq_mode_end();
    rdpq_set_fog_color(t->fog);
    t3d_fog_set_range(t->fog0*WU, t->fog1*WU); t3d_fog_set_enabled(true);
    t3d_matrix_push(mworld);
    static PartTab *pt[96]; PartTab *end[96];
    for (int i = 0; i < nv; i++) { Chunk *c = &trk.c[vis[i].c]; pt[i] = (PartTab *)((uint8_t *)blob+(vis[i].lod ? c->o1 : c->o0)); end[i] = pt[i]+(vis[i].lod ? c->n1 : c->n0); }
    for (int m = 0; m < M_COUNT; m++) {
        bool set = false;
        for (int i = 0; i < nv; i++) if (pt[i] < end[i] && pt[i]->mat == m) {
            if (!set) { if (m == M_GLOW) t3d_fog_set_enabled(false); set_mat(m); set = true; }
            gfx_draw_part(mesh, pt[i]); pt[i]++;
        }
    }
    t3d_fog_set_enabled(true);
    t3d_matrix_pop(1);
}

// -------------------------------------------------- lens flare and map
void track_flare(void) {
    if (trk.inf->theme == 3) return;
    vec3 s = {{cam.pos.x+trk.sun.x*500, cam.pos.y+trk.sun.y*500, cam.pos.z+trk.sun.z*500}}; float x, y, w; static float vis;
    float want = 0;
    if (gfx_project(s, &x, &y, &w) && x > 2 && y > 2 && x < SCRW-3 && y < SCRH-3) {
        // last frame's depth buffer tells whether something hides the sun
        volatile uint16_t *z = (uint16_t *)UncachedAddr(display_get_zbuf()->buffer); int hit = 0;
        for (int k = 0; k < 5; k++) { static const int8_t ox[5] = {0,-3,3,0,0}, oy[5] = {0,0,0,-3,3}; hit += z[((int)y+oy[k])*SCRW+(int)x+ox[k]] >= 0xFFF0; }
        want = hit/5.0f;
    }
    vis += (want-vis)*.35f; if (vis < .03f || want == 0) return;
    rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,PRIM), (TEX0,0,PRIM,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    float cx = SCRW/2-x, cy = SCRH/2-y;
    rdpq_set_prim_color(RGBA32(255, 244, 214, (int)(vis*150)));
    rdpq_sprite_blit(spr_flare, x, y, &(rdpq_blitparms_t){ .cx = 16, .cy = 16, .scale_x = 4.2f, .scale_y = 4.2f });
    static const struct { float t, z; uint8_t r, g, b, a; } G[] = { {.5f,.7f,255,220,150,54}, {.85f,1.1f,150,230,255,44}, {1.25f,.6f,255,170,120,60}, {1.6f,1.9f,170,255,200,36}, {1.95f,.9f,255,200,255,48} };
    for (int i = 0; i < ARRAY_LEN(G); i++) {
        rdpq_set_prim_color(RGBA32(G[i].r, G[i].g, G[i].b, (int)(G[i].a*vis)));
        rdpq_sprite_blit(spr_ghost, x+cx*G[i].t, y+cy*G[i].t, &(rdpq_blitparms_t){ .cx = 16, .cy = 16, .scale_x = G[i].z, .scale_y = G[i].z });
    }
}

void track_minimap(int x, int y, int size) {
    static float mx; if (!mapblk) for (int i = mx = 0; i < trk.ns; i += 8) { mx = fmaxf(mx, fmaxf(fabsf(trk.s[i].x), fabsf(trk.s[i].z))); }
    float k = size*.5f/mx;
    #define PX(i) (x-trk.s[(i) % trk.ns].x*k)
    #define PY(i) (y-trk.s[(i) % trk.ns].z*k)
    rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    static int bx, by, bs; int st = 6;
    if (mapblk && (bx != x || by != y || bs != size)) { rspq_wait(); rspq_block_free(mapblk); mapblk = NULL; }
    if (!mapblk) { bx = x; by = y; bs = size; rspq_block_begin();
    for (int pass = 0; pass < 2; pass++) {
        float w = pass ? .9f : 1.9f; rdpq_set_prim_color(pass ? RGBA32(240, 242, 248, 255) : RGBA32(0, 0, 0, 130));
        float pl[2], pr[2];
        for (int i = 0; i <= trk.ns; i += st) {
            int a = (i+trk.ns-3) % trk.ns, b = (i+3) % trk.ns; float dx = PX(b)-PX(a), dy = PY(b)-PY(a), l = sqrtf(dx*dx+dy*dy)+.001f; dx *= w/l; dy *= w/l;
            float L[2] = { PX(i)-dy, PY(i)+dx }, R[2] = { PX(i)+dy, PY(i)-dx };
            if (i) { rdpq_triangle(&TRIFMT_FILL, pl, pr, L); rdpq_triangle(&TRIFMT_FILL, pr, L, R); }
            memcpy(pl, L, 8); memcpy(pr, R, 8);
        }
    }
    mapblk = rspq_block_end(); }
    rspq_block_run(mapblk);
    rdpq_set_mode_fill(RGBA32(220, 30, 30, 255)); rdpq_fill_rectangle(PX(0)-3, PY(0), PX(0)+4, PY(0)+1);
    for (int i = nrc-1; i >= 0; i--) {
        float px = x-rc[i].p.x*k, py = y-rc[i].p.z*k; int z = i ? 1 : 2;
        rdpq_set_fill_color(RGBA32(0, 0, 0, 255)); rdpq_fill_rectangle(px-z-1, py-z-1, px+z+2, py+z+2);
        rdpq_set_fill_color(i ? RGBA32(70, 170, 255, 255) : RGBA32(255, 210, 40, 255)); rdpq_fill_rectangle(px-z, py-z, px+z+1, py+z+1);
    }
}
