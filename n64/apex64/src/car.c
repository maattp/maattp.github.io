// Car data, skins and drawing.
#include "game.h"

// the generator's palette layout
static const float RAMP[8] = { .20f, .38f, .54f, .68f, .80f, .90f, 1.0f, 1.14f };
static const uint8_t FIXED[7][3] = { {10,10,13}, {24,31,42}, {66,84,104}, {122,124,130}, {238,240,244}, {206,18,22}, {246,146,20} };

static CarModel models[NCARS];
static sprite_t *env[5];
static int env_theme; static float env_scroll;

CarModel *car_model(int id) {
    CarModel *m = &models[id];
    if (m->data) return m;
    char b[48]; int sz; sprintf(b, "rom:/%s.car", CARS[id].id);
    m->data = asset_load(b, &sz);
    uint32_t *h = (uint32_t *)m->data; m->nparts = h[1];
    for (int i = 0; i < 4; i++) m->skin[i] = m->data+h[2+i];
    m->parts = (PartTab *)&h[6];
    m->mesh = m->data+((24+8*m->nparts+15) & ~15);
    gfx_fix_parts(m->mesh, m->parts, m->nparts);
    data_cache_hit_writeback_invalidate(m->data, sz);
    return m;
}

void car_models_free(void) {
    rspq_wait();
    for (int i = 0; i < NCARS; i++) if (models[i].data) { free(models[i].data); memset(&models[i], 0, sizeof(CarModel)); }
}

static uint16_t c16(float r, float g, float b) {
    return color_to_packed16(RGBA32((int)CLAMPF(r, 0, 255), (int)CLAMPF(g, 0, 255), (int)CLAMPF(b, 0, 255), 255));
}

static void look_drop(CarLook *l) {
    for (int i = 0; i < 3; i++) { rspq_block_t **b[3] = {&l->body[i], &l->shell[i], &l->wheel[i]}; for (int k = 0; k < 3; k++) if (*b[k]) { rspq_block_free(*b[k]); *b[k] = NULL; } }
}

static void look_record(CarLook *l, int lod);

// the RSP must be idle and the old model still loaded or already forgotten
void car_look_init(CarLook *l, int car, uint32_t paint) {
    look_drop(l);
    if (!l->pal) { l->pal = malloc_uncached(32); l->palw = malloc_uncached(32); }
    l->car = car;
    float r = (paint>>16) & 255, g = (paint>>8) & 255, b = paint & 255;
    for (int i = 0; i < 8; i++) { float k = RAMP[i], w = i == 7 ? 26 : 0; l->pal[i] = c16(r*k+w, g*k+w, b*k+w); }
    for (int i = 0; i < 7; i++) l->pal[8+i] = c16(FIXED[i][0], FIXED[i][1], FIXED[i][2]);
    uint32_t a = CARS[car].accent; l->pal[15] = c16((a>>16) & 255, (a>>8) & 255, a & 255);
    for (int i = 0; i < 16; i++) { float v = i*17; l->palw[i] = c16(v, v, v*1.02f); }
}

void car_look_free(CarLook *l) { look_drop(l); if (l->pal) { free_uncached(l->pal); free_uncached(l->palw); l->pal = l->palw = NULL; } }

void car_env(int theme, float scroll) {
    if (!env[theme]) { char b[16]; sprintf(b, "env%d.ia16", theme); env[theme] = load_spr(b); }
    env_theme = theme; env_scroll = scroll-32*floorf(scroll/32);
}

void car_basis(float yaw, float pitch, float roll, float R[9]) {
    float sy, cy, sp, cp, sr, cr; fm_sincosf(yaw, &sy, &cy); fm_sincosf(pitch, &sp, &cp); fm_sincosf(roll, &sr, &cr);
    float f[3] = { sy*cp, sp, cy*cp }, l[3] = { cy, 0, -sy };
    float u[3] = { f[1]*l[2]-f[2]*l[1], f[2]*l[0]-f[0]*l[2], f[0]*l[1]-f[1]*l[0] };
    for (int i = 0; i < 3; i++) { R[i] = l[i]*cr+u[i]*sr; R[3+i] = u[i]*cr-l[i]*sr; R[6+i] = f[i]; }
}

static PartTab *find(CarModel *m, int key) { for (int i = 0; i < m->nparts; i++) if (m->parts[i].mat == key) return &m->parts[i]; return NULL; }

static void look_record(CarLook *l, int lod) {
    CarModel *m = car_model(l->car); static const int sw[3] = {128, 128, 64}, sh[3] = {32, 32, 64};
    rspq_block_begin();
    for (int k = 0; k < 3; k++) {
        PartTab *t = find(m, lod*8+k); if (!t) continue;
        surface_t s = surface_make_linear(m->skin[k], FMT_CI4, sw[k], sh[k]);
        rdpq_sync_pipe(); rdpq_tex_upload(TILE0, &s, NULL); if (k == 0) rdpq_tex_upload_tlut(l->pal, 0, 16);
        gfx_draw_part(m->mesh, t);
    }
    l->body[lod] = rspq_block_end();
    rspq_block_begin(); for (int q = 0; q < 3; q++) { PartTab *z = find(m, lod*8+q); if (z) gfx_draw_part(m->mesh, z); } l->shell[lod] = rspq_block_end();
    rspq_block_begin(); gfx_draw_part(m->mesh, find(m, lod*8+3)); l->wheel[lod] = rspq_block_end();
}

static void lights(const uint8_t amb[4], const uint8_t sun[4], float k) {
    uint8_t a[4], s[4]; for (int i = 0; i < 3; i++) { a[i] = CLAMPF(amb[i]*(.35f+.65f*k), 0, 255); s[i] = CLAMPF(sun[i]*k, 0, 255); }
    a[3] = 255; s[3] = 0;
    t3d_light_set_ambient(a); t3d_light_set_directional(0, s, &trk.sun); t3d_light_set_count(1);
}

void car_draw(const CarLook *l, const CarPose *p, int lod, bool reflect, const uint8_t amb[4], const uint8_t sun[4], bool fog, bool wheels) {
    CarModel *m = car_model(l->car); const CarGeo *g = &CAR_GEO[l->car];
    float R[9], G[9]; car_basis(p->yaw, p->pitch, p->roll, R); car_basis(p->yaw, p->ground_n[0], p->ground_n[1], G);
    T3DMat4FP *body = gfx_mat();
    vec3 bp = p->pos; bp.y += p->ground_n[2]; gfx_mat_trs(body, R, bp, WU/256);
    lights(amb, sun, p->light);
    rdpq_sync_pipe();
    rdpq_mode_begin();
    rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1)));
    rdpq_mode_fog(0); rdpq_mode_blender(fog ? RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA)) : 0);          // plain blend: rdpq's own fog takes a second cycle
    rdpq_mode_alphacompare(0); rdpq_mode_tlut(TLUT_RGBA16);
    rdpq_mode_zbuf(true, true); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(fog ? AA_NONE : AA_ON);
    rdpq_mode_end();
    t3d_fog_set_enabled(fog);
    const uint32_t fl = T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | (gfx_mirror ? T3D_FLAG_CULL_FRONT : T3D_FLAG_CULL_BACK);
    if (!l->body[lod]) look_record((CarLook *)l, lod);
    t3d_state_set_drawflags(fl); t3d_matrix_push(body); rspq_block_run(l->body[lod]); t3d_matrix_pop(1);
    if (!wheels) return;
    // wheels sit on the road, not on the body
    float wv = fabsf(p->speed)/g->tyre; bool blur = wv > 26;
    surface_t ws = surface_make(m->skin[3]+(blur ? 16 : 0), FMT_CI4, 32, 32, 32);
    rdpq_sync_pipe(); rdpq_tex_upload(TILE0, &ws, NULL); rdpq_tex_upload_tlut(l->palw, 0, 16);
    t3d_state_set_drawflags(fl);
    for (int w = 0; w < 4; w++) {
        float sx = w & 1 ? -1 : 1, wz = w < 2 ? g->wb*.5f : -g->wb*.5f;             // 0 FL, 1 FR, 2 RL, 3 RR
        float hw = (g->wid*.5f-g->tw*.5f-.035f)*sx, st = w < 2 ? p->steer : 0;
        float ss, cs, sa, ca; fm_sincosf(st, &ss, &cs); fm_sincosf(p->spin[w], &sa, &ca);
        float ax[3], fw[3], W[9];
        for (int i = 0; i < 3; i++) { ax[i] = G[i]*cs-G[6+i]*ss; fw[i] = G[6+i]*cs+G[i]*ss; }
        for (int i = 0; i < 3; i++) { W[i] = ax[i]*sx; W[3+i] = G[3+i]*ca+fw[i]*sa; W[6+i] = (fw[i]*ca-G[3+i]*sa)*sx; }
        vec3 q = p->pos; for (int i = 0; i < 3; i++) q.v[i] += G[i]*hw+G[3+i]*(g->tyre+p->drop[w])+G[6+i]*wz;
        T3DMat4FP *wm = gfx_mat(); gfx_mat_trs(wm, W, q, WU/256);
        t3d_matrix_push(wm); rspq_block_run(l->wheel[lod]); t3d_matrix_pop(1);
    }
    if (reflect && !(diag.off & DG_REFLECT)) {
        // sky and horizon sliding over the paint: spherical mapping, strength in vertex alpha
        const TrackInfo *t = trk.inf; float k = .35f+.65f*p->light;
        color_t hi = env_theme == 4 ? RGBA32(255,255,255,255) : t->envhi, lo = env_theme == 4 ? RGBA32(30,34,44,255) : t->envlo;
        rdpq_sync_pipe();
        rdpq_mode_begin();
        rdpq_mode_combiner(RDPQ_COMBINER1((PRIM,ENV,TEX0,ENV), (TEX0,0,SHADE,0))); rdpq_mode_tlut(TLUT_NONE);
        rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_fog(0); rdpq_mode_zbuf(true, false); rdpq_mode_zmode(ZMODE_DECAL); rdpq_mode_antialias(AA_NONE);
        rdpq_mode_end();
        rdpq_set_prim_color(RGBA32((int)(hi.r*k), (int)(hi.g*k), (int)(hi.b*k), 255)); rdpq_set_env_color(RGBA32((int)(lo.r*k), (int)(lo.g*k), (int)(lo.b*k), 255));
        rdpq_sprite_upload(TILE0, env[env_theme], &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .s.translate = env_scroll });
        uint8_t w[4] = {255,255,255,255}; t3d_light_set_ambient(w); t3d_light_set_count(0);
        t3d_fog_set_enabled(false);
        t3d_state_set_drawflags(fl);
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_SPHERICAL_UV, 32, 32);
        t3d_matrix_push(body);
        rspq_block_run(l->shell[lod]);
        t3d_matrix_pop(1);
        t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
        t3d_fog_set_enabled(true);
    }
}

// soft contact shadow laid on the road plane
void car_shadow(const CarLook *l, const CarPose *p, int alpha) {
    const CarGeo *g = &CAR_GEO[l->car]; float G[9]; car_basis(p->yaw, p->ground_n[0], p->ground_n[1], G);
    T3DVertPacked *v = gfx_verts(4); float hx = g->wid*.5f+.16f, hz = g->len*.5f+.18f, oz = g->wb*.5f+g->fo-g->len*.5f;
    vec3 off = {{-trk.sun.x*.22f, 0, -trk.sun.z*.22f}};
    for (int k = 0; k < 4; k++) {
        float a = k & 1 ? hx : -hx, b = (k & 2 ? hz : -hz)+oz; vec3 q;
        for (int i = 0; i < 3; i++) q.v[i] = p->pos.v[i]+off.v[i]+G[i]*a+G[3+i]*.025f+G[6+i]*b;
        quad_vert(v, k, q, k & 1 ? 32 : 0, k & 2 ? 0 : 64, (uint32_t)alpha);
    }
    t3d_vert_load(v, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync();
}

// tail and head light glows; call between bb_begin/bb_end with the glow sprite
void car_lights(const CarLook *l, const CarPose *p, bool night, bool replay) {
    const CarGeo *g = &CAR_GEO[l->car]; float R[9]; car_basis(p->yaw, p->pitch, p->roll, R);
    float zf = g->wb*.5f+g->fo, zr = zf-g->len; vec3 to; t3d_vec3_diff(&to, &cam.pos, &p->pos); t3d_vec3_norm(&to);
    float face = to.x*R[6]+to.y*R[7]+to.z*R[8];
    (void)replay;
    for (int s = -1; s <= 1; s += 2) {
        if (face < .1f && (night || p->brake)) {
            vec3 q; for (int i = 0; i < 3; i++) q.v[i] = p->pos.v[i]+R[i]*s*g->tailx+R[3+i]*g->taily+R[6+i]*(zr-.06f);
            bb_draw(q, p->brake ? .42f : .26f, RGBA32(255, 36, 24, p->brake ? 235 : 150));
            if (p->brake) bb_draw(q, .15f, RGBA32(255, 190, 170, 230));
        }
        if (face > .15f && night) {
            vec3 q; for (int i = 0; i < 3; i++) q.v[i] = p->pos.v[i]+R[i]*s*g->headx+R[3+i]*g->heady+R[6+i]*(zf+.05f);
            bb_draw(q, .55f+face*.6f, RGBA32(255, 246, 214, (int)(90+130*face)));
        }
    }
}
