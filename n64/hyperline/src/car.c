// The car, its shadow, and sparks, smoke and flames.
#include "game.h"
#define NFAR (CAR_BODY+CAR_TREAD+CAR_FACE*2)   // first quad of the far-away car
#define NQ (NFAR+CAR_FAR)
#define CU 64.0f                // model units per metre
static int nback[2]; static T3DVertPacked *model[3]; static rspq_block_t *body[3], *far_car[3], *back[3][2], *wheel[3][2];

const uint8_t PAINT[NPAINT][3] = { {235, 30, 44}, {30, 110, 255}, {40, 190, 80}, {255, 140, 20}, {150, 60, 230}, {250, 250, 250}, {30, 30, 40}, {255, 200, 40} };
const char *const PAINTN[NPAINT] = { "RED", "BLUE", "GREEN", "ORANGE", "VIOLET", "WHITE", "BLACK", "GOLD" };
void car_paint(int k) {          // only the player's car
    rspq_wait(); for (int i = 0; i < NQ; i++) { const CarQuad *q = &car_quads[i]; if (q->c[0] != 255 || q->c[1] || q->c[2] != 255) continue;
        uint32_t c = rgba(PAINT[k][0], PAINT[k][1], PAINT[k][2], 255); for (int j = 0; j < 4; j++) { T3DVertPacked *v = &model[0][(i*4+j)>>1]; if (j & 1) v->rgbaB = c; else v->rgbaA = c; } }
}
void car_init(void) {
    static const uint8_t paint[3][3] = { {235, 30, 44}, {255, 196, 30}, {60, 190, 255} };
    for (int k = 0; k < 3; k++) {
        model[k] = malloc_uncached_aligned(16, NQ*4*16);
        for (int i = 0; i < NQ; i++) {
            const CarQuad *q = &car_quads[i]; T3DVec3 nv = {{q->n[0]/127.f, q->n[1]/127.f, q->n[2]/127.f}}; uint16_t nn = t3d_vert_pack_normal(&nv); bool pt = q->c[0] == 255 && !q->c[1] && q->c[2] == 255; const uint8_t *c = pt ? paint[k] : q->c;
            static const uint8_t o[4] = {0, 1, 3, 2};        // corners in order round the quad -> 0,1,2 / 3,2,1
            for (int j = 0; j < 4; j++) { const int16_t *p = q->p[o[j]]; vert(model[k], i*4+j, v3(p[0]*CU/1000, p[1]*CU/1000, p[2]*CU/1000), 0, 0, rgba(c[0], c[1], c[2], 255)); T3DVertPacked *v = &model[k][(i*4+j)>>1]; if (j & 1) v->normB = nn; else v->normA = nn; }
        }
        rspq_block_begin(); for (int i = 0; i < CAR_BODY; i += 17) { int n = CAR_BODY-i > 17 ? 17 : CAR_BODY-i; t3d_vert_load(model[k]+i*2, 0, n*4); t3d_quad_draw_unindexed(0, n); } t3d_tri_sync(); body[k] = rspq_block_end();
        // seen from behind: nothing that faces forward, and on half a screen nothing smaller than a pixel or two
        for (int h = 0; h < 2; h++) {
            static uint8_t pick[CAR_BODY+20]; const int c_ = k; int m = 0; for (int i = 0; i < CAR_BODY; i++) { const CarQuad *q = &car_quads[i]; V3 a = v3(q->p[2][0]-q->p[0][0], q->p[2][1]-q->p[0][1], q->p[2][2]-q->p[0][2]), b = v3(q->p[3][0]-q->p[1][0], q->p[3][1]-q->p[1][1], q->p[3][2]-q->p[1][2]); float area = len(cross(a, b))*.5e-6f; if (q->n[2] > 112 || (h && area < .022f && !(q->c[0] == 255 && q->c[1] < 200 && q->c[1]))) continue; pick[m++] = i; }
            if (h) for (int i = NQ-20; i < NQ; i++) if (car_quads[i].n[2] < 112) pick[m++] = i;        // the far car's wheels, part of the body: eight matrices less
            rspq_block_begin(); for (int i = 0; i < m; ) { int n = 0, k = i; while (n < 17 && k < m) { int run = 1; while (k+run < m && pick[k+run] == pick[k]+run && n+run < 17) run++; t3d_vert_load(model[c_]+pick[k]*2, n*4, run*4); n += run; k += run; } t3d_quad_draw_unindexed(0, n); i = k; } t3d_tri_sync(); back[c_][h] = rspq_block_end(); nback[h] = m;
        }
        rspq_block_begin(); for (int i = 0; i < CAR_FAR; i += 16) { int n = CAR_FAR-i > 16 ? 16 : CAR_FAR-i; t3d_vert_load(model[k]+(NFAR+i)*2, 0, n*4); t3d_quad_draw_unindexed(0, n); } t3d_tri_sync(); far_car[k] = rspq_block_end();
        for (int s = 0; s < 2; s++) { rspq_block_begin(); t3d_vert_load(model[k]+CAR_BODY*2, 0, CAR_TREAD*4); t3d_vert_load(model[k]+(CAR_BODY+CAR_TREAD+s*CAR_FACE)*2, CAR_TREAD*4, CAR_FACE*4); t3d_quad_draw_unindexed(0, CAR_TREAD+CAR_FACE); t3d_tri_sync(); wheel[k][s] = rspq_block_end(); }
    }
    debugf("car from behind: %d quads, %d on half a screen\n", nback[0], nback[1]); car_paint(sv.paint);
}
bool car_mine;
static V3 rot(V3 v, V3 a, float s, float c) { return add(mul(v, c), mul(cross(a, v), s)); }    // v at right angles to a

void car_draw(const Pose *p, int look, float alpha) {
    if (off & OFF_CARS) return;
    bool gh = alpha < 1; const float s = WU/CU*1.07f;
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(!gh || zworld, !gh);
    if (gh) { rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,PRIM))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_set_prim_color(RGBA32(255, 255, 255, (int)(alpha*255))); } else rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    rdpq_mode_end();
    uint8_t amb[4] = {th->amb[0], th->amb[1], th->amb[2], 255}, sn[4] = {th->sun[0], th->sun[1], th->sun[2], 255}; T3DVec3 d = {{th->sund[0], th->sund[1], th->sund[2]}}; t3d_vec3_norm(&d);
    t3d_light_set_ambient(amb); t3d_light_set_directional(0, sn, &d); t3d_light_set_count(1); t3d_fog_set_enabled(false);
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_CULL_BACK | (!gh || zworld ? T3D_FLAG_DEPTH : 0));
    V3 l = cross(p->n, p->f), n = rot(p->n, p->f, fm_sinf(p->lean), fm_cosf(p->lean)), l2 = cross(n, p->f), f = rot(p->f, l2, fm_sinf(p->pitch), fm_cosf(p->pitch)); n = cross(f, l2);
    V3 to = sub(p->p, cam.pos); float near = split ? 12 : 16;
    if (dot(to, to) > near*near) { t3d_matrix_push(gfx_mat(l2, n, f, p->p, s)); rspq_block_run(far_car[look]); stat_tris += CAR_FAR*2; t3d_matrix_pop(1); return; }     // a car costs 3 ms on a console, and from here nobody can tell
    t3d_matrix_push(gfx_mat(l2, n, f, p->p, s)); if (car_mine) { rspq_block_run(back[look][split]); stat_tris += nback[split]*2; } else { rspq_block_run(body[look]); stat_tris += CAR_BODY*2; }
    if (car_mine && split) { t3d_matrix_pop(1); return; }
    for (int i = 0; i < 4; i++) {
        bool rear = i & 2; float sx = i & 1 ? -1 : 1, z = rear ? -1.48f : 1.52f, fat = rear ? 1.55f : 1.05f, big = rear ? 1.18f : 1, st = i & 2 ? 0 : p->steer*-.38f; V3 o = add(add(p->p, mul(l, sx*(rear ? .84f : .86f))), add(mul(p->f, z), mul(p->n, .385f*big)));
        V3 wf = rot(p->f, p->n, fm_sinf(st), fm_cosf(st)), wl = cross(p->n, wf); float c = fm_cosf(p->spin), q = fm_sinf(p->spin);
        t3d_matrix_set(gfx_mat(mul(wl, fat), mul(sub(mul(p->n, c), mul(wf, -q)), big), mul(sub(mul(wf, c), mul(p->n, q)), big), o, s), true); rspq_block_run(wheel[look][i & 1]); stat_tris += (CAR_TREAD+CAR_FACE)*2;
    }
    t3d_matrix_pop(1);
}

// ---- soft pictures: shadow, smoke, sparks, flames
static void soft(const uint8_t *px) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_zbuf(false, false);
    rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_end();
    tex(px, 32, 32, FMT_I4, false); t3d_fog_set_enabled(false); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_TEXTURED | T3D_FLAG_NO_LIGHT);
}
#define ORG V3 org = v3(floorf(cam.pos.x), floorf(cam.pos.y), floorf(cam.pos.z)); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), org, WU/64))   // finer units near the camera
#define NEAR(q) mul(sub(q, org), 64)
void shadow_draw(const Pose *p, float h) {      // p sits on the surface below the car
    if (off & OFF_CARS || h > 25) return;
    ORG; soft(tx_shadow); V3 l = cross(p->n, p->f); float a = 190*(1-h/25), z = 1+h*.03f; T3DVertPacked *v = gfx_verts(4);
    for (int i = 0; i < 4; i++) vert(v, i, NEAR(mad(add(add(p->p, mul(l, i & 1 ? 1.25f*z : -1.25f*z)), mul(p->f, i & 2 ? 2.7f*z : -2.7f*z)), p->n, .03f)), i & 1 ? 32 : 0, i & 2 ? 32 : 0, rgba(0, 0, 10, a));
    t3d_vert_load(v, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync(); t3d_matrix_pop(1);
}
#define NFX 14
static struct { V3 p, v; float size, t, life; uint32_t c; } fx[NFX]; static int nf;
void fx_reset(void) { for (int i = 0; i < NFX; i++) fx[i].t = 1e9f; }
void fx_add(V3 p, V3 v, float size, float life, uint32_t c) { int i = nf++ % NFX; fx[i].p = p; fx[i].v = v; fx[i].size = size; fx[i].t = 0; fx[i].life = life; fx[i].c = c; }
void fx_step(void) { for (int i = 0; i < NFX; i++) if (fx[i].t < fx[i].life) { fx[i].t += DT; fx[i].p = mad(fx[i].p, fx[i].v, DT); } }
void fx_draw(void) {
    int n = 0; T3DVertPacked *v = NULL; V3 f = norm(sub(cam.at, cam.pos)), r = norm(cross(f, cam.up)), u = cross(r, f); V3 org = v3(floorf(cam.pos.x), floorf(cam.pos.y), floorf(cam.pos.z));
    for (int i = 0; i < NFX; i++) if (fx[i].t < fx[i].life) {
        V3 d = sub(fx[i].p, cam.pos); if (dot(d, f) < 1.5f || dot(d, d) > 14400) continue;
        if (!v) v = gfx_verts(NFX*4);
        float k = fx[i].t/fx[i].life, z = fx[i].size*(.6f+k), a = (fx[i].c & 255)*(1-k);
        for (int q = 0; q < 4; q++) vert(v, n*4+q, NEAR(add(fx[i].p, add(mul(r, q & 1 ? z : -z), mul(u, q & 2 ? z : -z)))), q & 1 ? 32 : 0, q & 2 ? 32 : 0, (fx[i].c & 0xFFFFFF00) | (int)a);
        n++;
    }
    if (!n) return;
    t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), org, WU/64)); soft(tx_glow); t3d_vert_load(v, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync(); t3d_matrix_pop(1); stat_tris += n*2;
}
