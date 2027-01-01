// Circuit data, sky, chunk rendering and surface queries.
#include "game.h"

#define C(r,g,b) {r,g,b,255}
const TrackInfo TRACKS[NTRACKS] = {
  { "HARTFIELD PARK", "hartfield", "ENGLAND", "Flat-out straights and big stops.", 3, 2.85f, 0, "tree0.ci4", "line0.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4", 0, {0},
    C(188,210,228), C(40,92,180), C(112,160,216), C(200,220,234), C(96,118,70), 180, 560,
    {.42f,.47f,.55f}, {.92f,.88f,.80f}, C(40,52,70), C(255,255,255), .62f },
  { "PINE RIDGE", "pineridge", "SWITZERLAND", "Narrow, fast and up in the clouds.", 2, 3.42f, 1, "tree1.ci4", "line1.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4", 1, {0},
    C(200,214,228), C(52,100,176), C(130,172,214), C(214,226,236), C(74,96,66), 150, 520,
    {.42f,.47f,.56f}, {.94f,.88f,.77f}, C(38,54,64), C(255,255,252), .60f },
  { "COSTA SOLARA", "solara", "MEDITERRANEAN", "Sunset streets above the sea.", 3, 2.95f, 2, "tree2.ci4", "line0.ci4", "bldg0.ci4", "bldg1.ci4", "road.i4", 2, C(62,84,118),
    C(244,176,128), C(58,62,128), C(190,112,128), C(255,190,116), C(150,110,96), 200, 640,
    {.50f,.42f,.52f}, {1.0f,.72f,.46f}, C(70,42,60), C(255,226,176), .66f },
  { "NEON BAY", "neonbay", "JAPAN", "Midnight expressway. Walls everywhere.", 3, 2.89f, 3, "tree2.ci4", "line0.ci4", "bldg2.ci4", "bldg3.ci4", "roadcity.i4", 3, {0},
    C(34,32,64), C(5,6,18), C(16,17,44), C(52,46,88), C(22,22,40), 150, 480,
    {.46f,.46f,.58f}, {.34f,.32f,.40f}, C(22,20,54), C(226,240,255), .85f },
  { "LAKE LOUISE", "louise", "ALBERTA, CANADA", "Round the lake below the glacier.", 3, 2.89f, 1, "tree1.ci4", "line1.ci4", "bldg6.ci4", "bldg7.ci4", "road.i4", 5, C(22,98,114),
    C(198,216,234), C(30,88,182), C(104,164,222), C(206,226,242), C(74,98,66), 170, 560,
    {.43f,.48f,.58f}, {.94f,.90f,.80f}, C(34,60,74), C(255,255,255), .66f },
  { "EMERALD CITY", "seattle", "SEATTLE, USA", "Waterfront, Needle, downtown, tunnel.", 3, 3.06f, 4, "tree1.ci4", "line0.ci4", "bldg4.ci4", "bldg5.ci4", "roadcity.i4", 6, C(44,74,98),
    C(212,212,214), C(54,98,160), C(138,172,206), C(240,220,194), C(126,130,132), 200, 620,
    {.46f,.48f,.56f}, {.98f,.84f,.64f}, C(44,54,70), C(255,244,224), .70f },
  { "SAUBLE BEACH", "sauble", "ONTARIO, CANADA", "Miles of sand, then the pines.", 3, 3.35f, 0, "tree1.ci4", "line0.ci4", "bldg8.ci4", "bldg7.ci4", "road.i4", 7, C(30,78,128),
    C(206,222,232), C(44,110,196), C(122,180,226), C(222,232,236), C(112,122,72), 180, 580,
    {.45f,.48f,.55f}, {.98f,.91f,.76f}, C(50,62,76), C(255,252,240), .66f },
};
static void *blob, *mesh; static uint8_t *pan, panrow[32];
static sprite_t *tex[M_COUNT]; static sprite_t *spr_cloud;
static T3DVertPacked *dome, *panv, *cloudv, *seav; static uint16_t *mapimg; static float mapk;
#define NFAR 12
static T3DMat4FP *mworld, *mfar; static uint8_t lodnow[2][256]; static int ffar;

static const char *mat_file(int m, const TrackInfo *t) {
    static const char *f[M_COUNT] = { 0, "curb.ci4", "grass.i4", "dirt.i4", "wall.i4", "rail.ci4", "rock.i4", "water.i4", "crowd.ci4", 0, 0, 0,
        "checker.ci4", "chevron.ci4", "ad0.ci4", "ad1.ci4", "ad2.ci4", "ad3.ci4", "ad4.ci4", "ad5.ci4", "garage.ci4", 0, 0, "glow.ia8", "checker.ci4" };
    switch (m) { case M_ROAD: return t->road; case M_BLDG0: return t->b0; case M_BLDG1: return t->b1; case M_LINE: return t->line; case M_TREE: return t->tree; case M_ROCK: if (t->look == 7) return "sauble0.ci4"; break; case M_AD5: if (t->look == 7) return "sauble1.ci4"; }
    return f[m];
}

static uint32_t mixc(color_t a, color_t b, float t) {
    return color_to_packed32(RGBA32((int)lerpf(a.r, b.r, t), (int)lerpf(a.g, b.g, t), (int)lerpf(a.b, b.b, t), 255));
}

// The sky is a dome of 16 sectors around the camera, in metres*32 model units scaled by half (like the track).
#define DR 400.0f
#define OCT 8                                             // the dome is drawn in eighths, only those in view
static int levels[M_COUNT];                          // smaller sizes that come with each texture
static rspq_block_t *panblk[32], *matblk[8][M_COUNT], *domeblk[OCT], *cldblk[OCT], *midblk[OCT];
static void drop(rspq_block_t **b) { if (*b) { rspq_block_free(*b); *b = NULL; } }
static vec3 sph(float az, float el, float r) { return (vec3){{fm_sinf(az)*fm_cosf(el)*r, fm_sinf(el)*r, fm_cosf(az)*fm_cosf(el)*r}}; }
#define NEL 7
static uint8_t *cloudtex; static color_t cloudc;
#define CLU(j, e) (trk.inf->theme == 3 ? (j)*64 : fm_sinf((j)*2*PI/16+.55f)/tanf(e)*52)
#define CLV(j, e) (trk.inf->theme == 3 ? ((e) < .3f ? 50 : 100) : fm_cosf((j)*2*PI/16+.55f)/tanf(e)*52)
// Clouds fade in between elevations .10 and .20 and out above .42. In between they are as thick as they get, so there sky and clouds
// are one opaque pass instead of a sky with clouds blended over it: blending reads the picture back and costs twice as much.
static void build_sky(const TrackInfo *t) {
    static const float el[NEL] = { -1.5f, -.10f, -.012f, .02f, .12f, .42f, 1.5f };
    dome = malloc_uncached(sizeof(T3DVertPacked)*12*OCT);    // 3 columns by 6 rows each and two for the cloudy band; what lies below is a plain fill
    vec3 sun = trk.sun; float saz = fm_atan2f(sun.x, sun.z);
    for (int e = 1; e < NEL; e++) for (int i = 0; i < OCT*3; i++) {
        float az = (i/3*2+i % 3)*2*PI/16;
        uint32_t c;
        float near = fmaxf(0, fm_cosf(az-saz)); near = near*near*near*(t->theme == 2 ? .55f : t->theme == 3 ? 0 : .22f);
        color_t warm = t->theme == 2 ? RGBA32(255, 214, 120, 255) : RGBA32(255, 250, 236, 255);
        color_t tmp;
        switch (e) { case 0: c = mixc(t->ground, t->ground, 0); break; case 1: c = mixc(t->ground, t->fog, .45f); break; case 2: c = mixc(t->fog, t->fog, 0); break;
            case 3: tmp = color_from_packed32(mixc(t->sky2, warm, near)); c = color_to_packed32(tmp); break;
            case 4: tmp = color_from_packed32(mixc(t->sky2, t->sky1, .55f)); c = mixc(tmp, warm, near*.8f); break;
            case 5: tmp = color_from_packed32(mixc(t->sky1, t->sky0, .45f)); c = mixc(tmp, warm, near*.25f); break; default: c = mixc(t->sky0, t->sky0, 0); }
        quad_vert(dome+i/3*12, (e-1)*3+i % 3, sph(az, el[e], DR), 0, 0, c);
        if (e == 5) {                                       // the cloudy band: its lower edge lies on the face from .12 to .42
            tmp = color_from_packed32(mixc(t->sky2, t->sky1, .55f)); uint32_t cl = mixc(tmp, warm, near*.8f); vec3 a = sph(az, .12f, DR), b = sph(az, .42f, DR), m;
            float k = (tanf(.20f)*fm_cosf(.12f)-fm_sinf(.12f))/(fm_sinf(.42f)-fm_sinf(.12f)-tanf(.20f)*(fm_cosf(.42f)-fm_cosf(.12f)));
            for (int q = 0; q < 3; q++) m.v[q] = lerpf(a.v[q], b.v[q], k);
            uint32_t cm = mixc(color_from_packed32(cl), color_from_packed32(c), k); int j = i/3*2+i % 3;
            quad_vert(dome+i/3*12, 18+i % 3, m, CLU(j, .20f), CLV(j, .20f), cm); quad_vert(dome+i/3*12, 21+i % 3, b, CLU(j, .42f), CLV(j, .42f), c);
        }
    }
    panv = malloc_uncached(sizeof(T3DVertPacked)*2*32);
    for (int i = 0; i < 32; i++) {                          // only as high as the hills in it: the rest of each picture is empty
        uint8_t *px = pan+i*2080+32; int r = 0; while (r < 62*32 && !px[r]) r++; panrow[i] = r/32 > 0 ? r/32-1 : 0; float hi = 64-panrow[i]-.5f;
        float a0 = -i*2*PI/32, a1 = -(i+1)*2*PI/32, e0 = -.018f, e1 = e0+2*PI/32;
        uint32_t w = 0xFFFFFFFF;
        vec3 b0 = sph(a0, e0, DR), b1 = sph(a1, e0, DR), t0 = sph(a0, e1, DR), t1 = sph(a1, e1, DR); t3d_vec3_lerp(&t0, &b0, &t0, hi/63.5f); t3d_vec3_lerp(&t1, &b1, &t1, hi/63.5f);
        quad_vert(panv, i*4+0, b0, 0, hi, w); quad_vert(panv, i*4+1, b1, 64, hi, w); quad_vert(panv, i*4+2, t0, 0, 0, w); quad_vert(panv, i*4+3, t1, 64, 0, w);
    }
    cloudv = malloc_uncached(sizeof(T3DVertPacked)*6*OCT);
    color_t cc = t->theme == 2 ? RGBA32(255, 186, 150, 200) : t->theme == 3 ? RGBA32(210, 220, 255, 230) : RGBA32(255, 255, 255, 235);
    // how thick the clouds are goes into the texture itself
    surface_t cs = sprite_get_pixels(spr_cloud); cloudc = cc; int nb = cs.stride*cs.height; cloudtex = malloc_uncached(nb);
    for (int i = 0; i < nb; i++) { int v = ((uint8_t *)cs.buffer)[i]; cloudtex[i] = ((v>>4)*cc.a+127)/255<<4 | ((v & 15)*cc.a+127)/255; }
    for (int i = 0; i < OCT*12; i++) {
        int e = i % 12/3, j = i/12*2+i % 3; static const float ce[4] = { .10f, .20f, .42f, 1.0f }; float az = j*2*PI/16;
        color_t q = cc; q.a = e == 0 || e == 3 ? t->theme == 3 ? 133 : 0 : 255;
        quad_vert(cloudv+i/12*6, i % 12, sph(az, ce[e], DR), t->theme == 3 ? j*64 : fm_sinf(az+.55f)/tanf(ce[e])*52, t->theme == 3 ? e*50 : fm_cosf(az+.55f)/tanf(ce[e])*52, color_to_packed32(q));
    }
    if (trk.h->w1 > trk.h->w0) {                          // a lake or a bay: a sheet of six by six points that stays where it is
        seav = malloc_uncached(sizeof(T3DVertPacked)*18);
        for (int i = 0; i < 36; i++) {
            vec3 p = {{CLAMPF(lerpf(trk.h->w0, trk.h->w1, i % 6/5.f), -1000, 1000), 0, CLAMPF(lerpf(trk.h->w2, trk.h->w3, i/6/5.f), -1000, 1000)}};
            color_t w = t->look == 7 && i % 6 == 0 ? RGBA32(84, 132, 120, 255) : t->sea;          // the sandbars off the beach
            quad_vert(seav, i, p, p.x*.9f, p.z*.9f, mixc(w, t->fog, CLAMPF((sqrtf(p.x*p.x+p.z*p.z)-420)/800, 0, .6f)));
        }
        return;
    }
    // open sea: concentric rings, texture scrolled by the camera position
    seav = malloc_uncached(sizeof(T3DVertPacked)*(17*2+2));
    static const float sr[4] = { 0, 60, 230, 900 };
    for (int i = 0; i < 17*4; i++) {
        int e = i/17; float az = (i % 17)*2*PI/16; vec3 p = {{fm_sinf(az)*sr[e], 0, fm_cosf(az)*sr[e]}};
        float near = fmaxf(0, fm_cosf(az-saz)); near = near*near*near*near;
        color_t deep = t->sea, hot = RGBA32(255, 196, 128, 255);
        color_t q = color_from_packed32(mixc(deep, hot, near*.9f)); if (e == 3) q = color_from_packed32(mixc(q, t->fog, .75f));
        quad_vert(seav, i, p, p.x*.9f, p.z*.9f, color_to_packed32(q));
    }
}

// The map is a small picture made once per race, blitted with the instruments.
#define MAPW 72
static void build_map(void) {
    float mx = 0; for (int i = 0; i < trk.ns; i += 8) mx = fmaxf(mx, fmaxf(fabsf(trk.s[i].x), fabsf(trk.s[i].z)));
    float hx = sv.opt_wide ? .75f : 1; mapk = 32/mx; mapimg = malloc_uncached(MAPW*MAPW*2); memset(mapimg, 0, MAPW*MAPW*2);
    static uint8_t ds[MAPW*MAPW]; memset(ds, 255, sizeof ds);
    for (int i = 0; i < trk.ns; i++) {
        float x = MAPW/2-trk.s[i].x*mapk*hx, y = MAPW/2-trk.s[i].z*mapk; int cx = x, cy = y;
        for (int b = cy-3; b <= cy+3; b++) for (int a = cx-3; a <= cx+3; a++) if (a >= 0 && b >= 0 && a < MAPW && b < MAPW) { float d = sqrtf(sqf((a+.5f-x)/hx)+sqf(b+.5f-y))*64; uint8_t *q = &ds[b*MAPW+a]; if (d < *q) *q = d; }
    }
    uint8_t *im = (uint8_t *)mapimg;
    for (int i = 0; i < MAPW*MAPW; i++) { float d = ds[i]/64.f, in = CLAMPF(1.35f-d, 0, 1), out = CLAMPF(2.5f-d, 0, 1); im[i] = ds[i] == 255 ? 0 : (int)(in*15)<<4 | (int)(fmaxf(in, out*.62f)*15); }
}

static void record_all(void);
void track_load(int id) {
    const TrackInfo *t = &TRACKS[id]; char b[64]; int sz;
    trk.inf = t; trk.id = id;
    sprintf(b, "rom:/%s.trk", t->file); blob = asset_load(b, &sz);
    trk.h = blob; trk.s = (Sample *)((uint8_t *)blob+trk.h->smp); trk.cams = (TvCam *)((uint8_t *)blob+trk.h->cams);
    trk.c = (Chunk *)((uint8_t *)blob+64); trk.ns = trk.h->ns; trk.ds = trk.h->ds; trk.len = trk.h->len;
    mesh = (uint8_t *)blob+64+sizeof(Chunk)*trk.h->nc; trk.sun = (vec3){{trk.h->sun[0], trk.h->sun[1], trk.h->sun[2]}};
    for (int i = 0; i < trk.h->nc; i++) {
        for (int l = 0; l < 3; l++) gfx_fix_parts(mesh, (PartTab *)((uint8_t *)blob+trk.c[i].o[l]), trk.c[i].n[l]);
    }
    data_cache_hit_writeback_invalidate(blob, sz);
    for (int m = 0; m < M_COUNT; m++) { const char *f = mat_file(m, t); tex[m] = f ? load_spr(f) : NULL; levels[m] = 0; while (f && levels[m] < 3 && sprite_get_lod_pixels(tex[m], levels[m]+1).buffer) levels[m]++; }
    spr_cloud = load_spr(t->theme == 3 ? "stars.i4" : "clouds.i4");
    sprintf(b, "rom:/pan%d.pan", t->look); pan = asset_load(b, &sz); data_cache_hit_writeback_invalidate(pan, sz);
    build_sky(t); build_map();
    mworld = malloc_uncached(sizeof(T3DMat4FP)); mfar = malloc_uncached(sizeof(T3DMat4FP)*NFAR*FBS*2); memset(lodnow, 9, sizeof lodnow);
    float I[9] = {1,0,0, 0,1,0, 0,0,1}; gfx_mat_trs(mworld, I, (vec3){{0,0,0}}, .5f);
    record_all();
}

void track_free(void) {
    rspq_wait(); for (int i = 0; i < OCT; i++) { drop(&domeblk[i]); drop(&cldblk[i]); drop(&midblk[i]); } for (int i = 0; i < 32; i++) drop(&panblk[i]); for (int i = 0; i < M_COUNT; i++) for (int g = 0; g < 8; g++) drop(&matblk[g][i]);
    for (int m = 0; m < M_COUNT; m++) if (tex[m]) { sprite_free(tex[m]); tex[m] = NULL; }
    sprite_free(spr_cloud); free(blob); free(pan);
    free_uncached(cloudtex); free_uncached(dome); free_uncached(panv); free_uncached(cloudv); free_uncached(seav); free_uncached(mworld); free_uncached(mfar); free_uncached(mapimg);
}

// Every list is recorded while loading. Recording one in the middle of a picture, when a direction or a material first came into view,
// meant allocating and writing memory while both chips were drawing.
static void record_sky(void) {
    for (int i = 0; i < OCT; i++) {
        if (!domeblk[i]) { rspq_block_begin(); t3d_vert_load(dome+i*12, 0, 24);
            static const uint8_t row[5][2] = { {0, 3}, {3, 6}, {6, 9}, {9, 18}, {12, 15} };
            for (int e = 0; e < 5; e++) for (int k = 0; k < 2; k++) { int a = row[e][0]+k, b = row[e][1]+k; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); } t3d_tri_sync(); domeblk[i] = rspq_block_end(); }
        if (!midblk[i]) { rspq_block_begin(); t3d_vert_load(dome+i*12+9, 0, 6); for (int k = 0; k < 2; k++) { t3d_tri_draw(k, k+3, k+1); t3d_tri_draw(k+1, k+3, k+4); } t3d_tri_sync(); midblk[i] = rspq_block_end(); }
        if (!cldblk[i]) { rspq_block_begin(); t3d_vert_load(cloudv+i*6, 0, 12); for (int e = 0; e < 3; e += 2) for (int k = 0; k < 2; k++) { int a = e*3+k, b = a+3; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); } t3d_tri_sync(); cldblk[i] = rspq_block_end(); }
    }
    for (int i = 0; i < 32; i++) {
        uint8_t *p = pan+i*2080; if (!((uint32_t *)p)[0] && !((uint32_t *)p)[1]) continue;
        if (!panblk[i]) {
            rspq_block_begin(); surface_t sf = surface_make_linear(p+32+panrow[i]*32, FMT_CI4, 64, 64-panrow[i]);
            rdpq_tex_upload(TILE0, &sf, NULL); rdpq_tex_upload_tlut((uint16_t *)p, 0, 16);
            t3d_vert_load(panv+i*2, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync(); panblk[i] = rspq_block_end();
        }
    }
}

void track_draw_sky(void) {
    const TrackInfo *t = trk.inf;
    T3DMat4FP *m = gfx_mat(); float I[9] = {1,0,0, 0,1,0, 0,0,1};
    gfx_mat_trs(m, I, cam.pos, .5f);
    t3d_fog_set_enabled(false);
    float fx = cam.target.x-cam.pos.x, fz = cam.target.z-cam.pos.z, l = sqrtf(fx*fx+fz*fz)+1e-4f; fx /= l; fz /= l;
    float half = atanf(tanf(cam.fov*(PI/360))*SCRW/view.h/HX);
    // everything under the horizon, in one flat rectangle: most of it is about to be covered by the track
    // It starts where the dome ends, at elevation -.10, and an open sea covers all of it.
    bool open = t->sea.a && trk.h->w1 <= trk.h->w0;
    vec3 hz = {{cam.pos.x+fx*300, cam.pos.y-300*.1003f, cam.pos.z+fz*300}}; float hzx, hzy, hzw; int y0 = gfx_project(hz, &hzx, &hzy, &hzw) ? CLAMPF(hzy-4-fabsf(cam.roll)*200, view.y, view.y+view.h) : view.y;
    if (!open && y0 < view.y+view.h && !(diag.off & DG_GROUND)) { rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_set_prim_color(t->ground); rdpq_fill_rectangle(0, y0, SCRW, view.y+view.h); }
    t3d_matrix_push(m);
    rdpq_sync_pipe();
    rdpq_mode_begin();
    rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR);
    rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(false, false);
    rdpq_mode_end();
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    bool see[OCT]; float lo = fm_cosf(fminf(PI, half+PI/8+.10f+fabsf(cam.roll)*.5f)), steep = fabsf(cam.target.y-cam.pos.y)/l;
    for (int i = 0; i < OCT; i++) { float a = (i*2+1)*2*PI/16; see[i] = steep > .5f || fm_sinf(a)*fx+fm_cosf(a)*fz > lo; }
    for (int i = 0; i < OCT; i++) if (see[i]) {
        rspq_block_run(domeblk[i]);
    }
    // clouds or stars
    rdpq_sync_pipe();
    rdpq_mode_combiner(RDPQ_COMBINER1((PRIM,SHADE,TEX0,SHADE), (0,0,0,1))); rdpq_set_prim_color(cloudc);
    surface_t cs = surface_make_linear(cloudtex, FMT_I4, spr_cloud->width, spr_cloud->height);
    rdpq_tex_upload(TILE0, &cs, &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE });
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
    for (int i = 0; i < OCT; i++) if (see[i]) {
        rspq_block_run(midblk[i]);
    }
    rdpq_sync_pipe();
    rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_end();
    for (int i = 0; i < OCT; i++) if (see[i]) {
        rspq_block_run(cldblk[i]);
    }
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
    t3d_state_set_drawflags(T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
    float lim = fm_cosf(fminf(1.4f, half+.13f));
    for (int i = 0; i < 32; i++) {
        float a = -(i+.5f)*2*PI/32;
        if (fm_sinf(a)*fx+fm_cosf(a)*fz < lim) continue;
        if (!panblk[i]) continue;                            // nothing but sky there
        rspq_block_run(panblk[i]);
    }
    t3d_matrix_pop(1);
    if (t->sea.a) {                                         // the sea sits at height zero, under everything else
        T3DMat4FP *s = gfx_mat(); bool sheet = trk.h->w1 > trk.h->w0; gfx_mat_trs(s, I, sheet ? (vec3){{0, 0, 0}} : (vec3){{cam.pos.x, 0, cam.pos.z}}, .5f);
        t3d_matrix_push(s); rdpq_sync_pipe();
        rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,SHADE), (0,0,0,1))); rdpq_mode_alphacompare(0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_end();
        int wl = levels[M_WATER] ? 1 : 0; surface_t ws = wl ? sprite_get_lod_pixels(tex[M_WATER], 1) : sprite_get_pixels(tex[M_WATER]);
        rdpq_tex_upload(TILE0, &ws, &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE, .s.scale_log = wl, .t.scale_log = wl });
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED);
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_UV_OFFSET, sheet ? 0 : (int)(cam.pos.x*.9f*32) & 2047, ((sheet ? 0 : (int)(cam.pos.z*.9f*32))+frame_no*(sheet ? 5 : 12)) & 2047);
        if (sheet) {
            t3d_vert_load(seav, 0, 36);
            for (int i = 0; i < 25; i++) { int a = i/5*6+i % 5, b = a+6; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); }
            t3d_tri_sync();
        } else for (int e = 0; e < 3; e++) {
            t3d_vert_load(seav+(e*17)/2, 0, 36); int o = (e*17) & 1;
            for (int i = 0; i < 16; i++) { int a = o+i, b = a+17; t3d_tri_draw(a, b, a+1); t3d_tri_draw(a+1, b, b+1); }
            t3d_tri_sync();
        }
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
        t3d_matrix_pop(1);
    }
}

static bool is_cut(int m) { return m == M_RAIL || m == M_LINE || m == M_TREE || (trk.inf->look == 7 && (m == M_ROCK || m == M_AD5)); }        // the letters of the Sauble Beach sign

// Everything here must stay in one-cycle mode: two cycles halve the console's fill rate, and an emulator does not show it.
// So no hardware mipmaps (they always take two): each chunk uses the texture size its distance calls for. And fog is a plain
// blend with the fog colour, which reads no memory, instead of rdpq's extra fog pass.
static int mat_key(int m, int lvl, bool fog) {
    if (m == M_BLDG0 || m == M_BLDG1) lvl--;                      // keep the windows
    return CLAMPF(lvl, 0, levels[m])+(fog && m != M_GLOW && m != M_START ? 4 : 0);
}
static void record_mat(int m, int key) {
    rspq_block_t **mb = &matblk[key][m]; if (*mb) return;
    bool fog = key & 4; int lvl = key & 3;
    rspq_block_begin();
    rdpq_sync_pipe();
    int kind = m == M_SOLID ? 1 : is_cut(m) ? 2 : m == M_GLOW ? 3 : m == M_START ? 4 : 0;
    rdpq_mode_begin();
    rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(tex[m] && sprite_get_format(tex[m]) == FMT_CI4 ? TLUT_RGBA16 : TLUT_NONE);
    rdpq_mode_alphacompare(kind == 2 ? 120 : 0);
    rdpq_mode_zbuf(kind != 4, kind < 3); rdpq_mode_zmode(ZMODE_STANDARD);                 // the start line is painted straight on the road
    rdpq_mode_fog(0); rdpq_mode_blender(kind == 3 ? RDPQ_BLENDER_MULTIPLY : fog ? RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA)) : 0);
    rdpq_mode_antialias(kind == 3 || fog ? AA_NONE : AA_LAND);
    if (kind == 1) rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1)));
    else if (kind == 2 || kind == 3) rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,TEX0)));
    else rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1)));
    rdpq_mode_end();
    if (tex[m]) {
        rdpq_texparms_t p = { .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE, .s.scale_log = lvl, .t.scale_log = lvl };
        if (m == M_LINE || m == M_RAIL) p.t.repeats = 1;
        if (m == M_TREE || m == M_GLOW) p.s.repeats = p.t.repeats = 1;
        surface_t s = lvl ? sprite_get_lod_pixels(tex[m], lvl) : sprite_get_pixels(tex[m]);
        rdpq_tex_upload(TILE0, &s, &p);
        if (sprite_get_format(tex[m]) == FMT_CI4) rdpq_tex_upload_tlut(sprite_get_palette(tex[m]), 0, 16);
    }
    t3d_state_set_drawflags((tex[m] ? T3D_FLAG_TEXTURED : 0) | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT | (m == M_TREE || m == M_LINE ? 0 : T3D_FLAG_CULL_BACK));
    t3d_fog_set_enabled(fog);
    *mb = rspq_block_end();
}
static void set_mat(int m, int key) { record_mat(m, key); rspq_block_run(matblk[key][m]); gfx_fresh(); }
static void record_all(void) {
    record_sky();
    for (int m = 0; m < M_COUNT; m++) if (tex[m] || m == M_SOLID) for (int l = 0; l <= levels[m]; l++) for (int fog = 0; fog < 2; fog++) record_mat(m, mat_key(m, l+(m == M_BLDG0 || m == M_BLDG1), fog));
}

// What can be seen from each section was worked out beforehand (tools/pvs.c), for eyes between the walls and .7 to 2.9 m up.
// From anywhere else, or through a longer lens, everything in the picture is drawn.
static const uint32_t *pvs;
static void pvs_find(void) {
    static TPos at[2]; TPos *p = &at[view.id]; pvs = NULL; if (!trk.h->pvs || (!view.split && cam.fov < 46)) return;
    if (p->i >= trk.ns) p->i = 0;
    for (int k = 0; k < 2; k++) {
        track_locate(p, cam.pos.x, cam.pos.z, k); Surf s; track_surf(p, &s); float h = cam.pos.y-track_height(&s, p->d); Sample *a = &trk.s[p->i];
        if (p->d < .3f-s.wl || p->d > s.wr-.3f || sqf(cam.pos.x-a->x)+sqf(cam.pos.z-a->z) > sqf(fabsf(p->d)+trk.ds*1.5f)) continue;      // not on this part of the road: search the whole circuit once
        if (h > .7f && h < 2.9f) pvs = (uint32_t *)((uint8_t *)blob+trk.h->pvs)+((view.split ? trk.h->nc : 0)+p->i/12)*trk.h->nc;
        return;
    }
}
bool track_sees(const TPos *p) {
    if (!pvs) return true;
    int n = trk.ns; return (pvs[(p->i+n-1) % n/12] | pvs[(p->i+2) % n/12])>>31;
}

void track_draw(void) {
    const TrackInfo *t = trk.inf; float f0 = t->fog0*view.fog, f1 = t->fog1*view.fog, zoom = view.split ? view.far : fminf(1, cam.fov/50); uint8_t *ln = lodnow[view.id]; pvs_find();
    static struct { int c, lod, lvl; bool fog; float d, rise; } vis[96]; int nv = 0;
    for (int i = 0; i < trk.h->nc; i++) {
        Chunk *c = &trk.c[i]; vec3 p = {{c->x*WU, c->y*WU, c->z*WU}};
        float dr = sqrtf(sqf(c->x-cam.pos.x)+sqf(c->z-cam.pos.z)), d = dr*zoom;     // a zoomed TV camera sees detail farther off; widening with speed must not move the limits
        float rise = CLAMPF((f1+20-(dr-c->r))/110, 0, 1); if (rise <= .02f || (pvs && rise == 1 && !pvs[i])) continue;    // comes up out of the haze instead of appearing
        if (!t3d_frustum_vs_sphere(&vp.viewFrustum, &p, c->r*WU)) continue;
        if (nv == 96) break;
        int k = nv++; while (k > 0 && vis[k-1].d > d) { vis[k] = vis[k-1]; k--; }     // near to far, so hidden pixels are cheap
        vis[k].c = i; int l = d > 160 ? 2 : d > 62; if (ln[i] < 3 && l != ln[i] && fabsf(d-(l+ln[i] > 1 ? 160 : 62)) < 6) l = ln[i];
        ln[i] = l; vis[k].lod = l; vis[k].lvl = d < 34 ? 0 : d < 72 ? 1 : d < 165 ? 2 : 3; vis[k].rise = rise; vis[k].d = d; vis[k].fog = dr+c->r*.8f > f0;
    }
    rdpq_mode_begin();
    rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_dithering(DITHER_SQUARE_SQUARE);
    rdpq_mode_antialias(AA_LAND); rdpq_mode_zbuf(true, true);
    rdpq_mode_end();
    rdpq_set_fog_color(t->fog);
    t3d_fog_set_range(f0*WU, f1*WU);
    t3d_matrix_push(mworld);
    // Deal every piece into a list per material and texture size, so that each texture is loaded once however many sections use it.
    // Sections still rising out of the haze need a matrix of their own: they go to the end of the lists, a matrix being far cheaper than a texture.
    static struct { PartTab *p; int16_t next, m; } item[1000]; static int16_t head[M_START*8], tail[M_START*8]; int ni = 0, nu = 0; PartTab *line = NULL; T3DMat4FP *mup[NFAR];
    memset(head, -1, sizeof head); ffar = (ffar+1) % (FBS*2);
    for (int up = 0; up < 2; up++)
        for (int i = 0; i < nv; i++) {
            if ((vis[i].rise < 1) != up) continue;
            int mi = -1;
            if (up && nu < NFAR) {
                float k = vis[i].rise, y = trk.c[vis[i].c].base, R[9] = {1,0,0, 0,k,0, 0,0,1}; mi = nu++; mup[mi] = &mfar[ffar*NFAR+mi];
                gfx_mat_trs(mup[mi], R, (vec3){{0, y*(1-k), 0}}, .5f);
            }
            Chunk *c = &trk.c[vis[i].c]; int l = vis[i].lod; PartTab *p = (PartTab *)((uint8_t *)blob+c->o[l]), *e = p+c->n[l];
            uint32_t see = pvs && !up ? pvs[vis[i].c] : ~0u;
            for (; p < e && ni < 1000; p++) {
                if (p->mat == M_START) { if (!up) line = p; continue; }
                if (!(see>>p->mat & 1)) continue;
                if (diag.off & DG_TREES && (p->mat == M_TREE || p->mat == M_LINE)) continue;
                int b = p->mat*8+mat_key(p->mat, vis[i].lvl, vis[i].fog); item[ni].p = p; item[ni].next = -1; item[ni].m = mi;
                if (head[b] < 0) head[b] = ni; else item[tail[b]].next = ni;
                tail[b] = ni++;
            }
        }
    for (int b = 0, now = -1; b < M_START*8; b++) {
        if (b == M_ROAD*8+8 && line) { if (now >= 0) t3d_matrix_set(mworld, true); now = -1; set_mat(M_START, 0); gfx_draw_part(mesh, line); }
        if (head[b] < 0) continue;
        set_mat(b>>3, b & 7);
        for (int k = head[b]; k >= 0; k = item[k].next) {
            if (item[k].m != now) { now = item[k].m; t3d_matrix_set(now < 0 ? mworld : mup[now], true); }
            gfx_draw_part(mesh, item[k].p);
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
    if (gfx_project(s, &x, &y, &w) && x >= 3 && y >= 3 && x < SCRW-3 && y < SCRH-3) want = gfx_sun_seen(x, y);
    vis += (want-vis)*.35f; if (vis < .03f || want == 0) return;
    rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,PRIM), (TEX0,0,PRIM,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    float cx = SCRW/2-x, cy = SCRH/2-y;
    rdpq_set_prim_color(RGBA32(255, 244, 214, (int)(vis*150)));
    rdpq_sprite_blit(spr_flare, x, y, &(rdpq_blitparms_t){ .cx = 16, .cy = 16, .scale_x = 4.2f*HX, .scale_y = 4.2f });
    static const struct { float t, z; uint8_t r, g, b, a; } G[] = { {.5f,.7f,255,220,150,54}, {.85f,1.1f,150,230,255,44}, {1.25f,.6f,255,170,120,60}, {1.6f,1.9f,170,255,200,36}, {1.95f,.9f,255,200,255,48} };
    for (int i = 0; i < ARRAY_LEN(G); i++) {
        rdpq_set_prim_color(RGBA32(G[i].r, G[i].g, G[i].b, (int)(G[i].a*vis)));
        rdpq_sprite_blit(spr_ghost, x+cx*G[i].t, y+cy*G[i].t, &(rdpq_blitparms_t){ .cx = 16, .cy = 16, .scale_x = G[i].z*HX, .scale_y = G[i].z });
    }
}

void track_minimap(int x, int y) {
    surface_t s = surface_make_linear(mapimg, FMT_IA8, MAPW, MAPW);
    rdpq_tex_blit(&s, x-MAPW/2, y-MAPW/2, NULL);
}
void track_minimap_dots(int x, int y) {
    #define PX(v) (x-(v)*mapk*HX)
    #define PY(v) (y-(v)*mapk)
    float sx = PX(trk.s[0].x), sy = PY(trk.s[0].z);
    #define BOX(c, x0, y0, x1, y1) (rdpq_set_prim_color(c), rdpq_fill_rectangle((int)(x0), (int)(y0), (int)(x1), (int)(y1)))
    BOX(RGBA32(220, 30, 30, 255), sx-3, sy, sx+4, sy+1);
    for (int i = nrc-1; i >= 0; i--) {
        int px = PX(rc[i].p.x), py = PY(rc[i].p.z), z = i >= humans ? 1 : 2, zx = HX < 1 ? 1 : z;
        BOX(RGBA32(0, 0, 0, 255), px-zx-1, py-z-1, px+zx+2, py+z+2);
        BOX(i >= humans && humans > 1 ? RGBA32(190, 190, 200, 255) : i ? RGBA32(70, 170, 255, 255) : RGBA32(255, 210, 40, 255), px-zx, py-z, px+zx+1, py+z+1);
    }
}
