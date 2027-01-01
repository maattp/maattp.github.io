// Soft puffs that always face the camera: dust, drift sparks, flames, blasts, sparkles.
#include "game.h"
#define NFX 150
static struct { V3 p, v; float size, grow, t, life; uint32_t c; uint8_t kind; } fx[NFX]; static int nf;
void fx_reset(void) { for (int i = 0; i < NFX; i++) fx[i].t = 1e9f; }
void fx_add(V3 p, V3 v, float size, float grow, float life, uint32_t c, int kind) { int i = nf++ % NFX; fx[i].p = p; fx[i].v = v; fx[i].size = size; fx[i].grow = grow; fx[i].t = 0; fx[i].life = life; fx[i].c = c; fx[i].kind = kind; }
void fx_step(void) { for (int i = 0; i < NFX; i++) if (fx[i].t < fx[i].life) { fx[i].t += DT*2; fx[i].p = mad(fx[i].p, fx[i].v, DT*2); } }
static float r1(void) { static uint32_t s = 1; s = s*1664525+1013904223; return (s>>8)/8388608.f-1; }
static bool near_eye(V3 p, float r) { for (int v = 0; v < nviews; v++) { V3 d = sub(p, views[v].cam.pos); if (dot(d, d) < r*r) return true; } return false; }
static const uint32_t LV[4] = {0xF0E0C0B0, 0x50B0FFFF, 0xFFA030FF, 0xE060FFFF};
void fx_kart(const Kart *k) {           // once a frame
    if (off & OFF_FX || k->resp > 0 || !near_eye(k->p, nviews > 2 ? 30 : 55)) return; const KartGeo *g = &KGEO[k->body]; V3 r = kart_right(k), back = mad(k->p, k->f, g->rz-.15f); float u = len(k->v);
    if (k->drift && k->gnd) for (int s = -1; s <= 1; s += 2) { V3 w = mad(back, r, s*g->rx); if (k->lvl) { V3 v = add(mul(k->v, .55f), add(mul(r, s*2+r1()*2), mul(k->up, 2.5f+r1()*2))); fx_add(mad(w, k->up, .2f), v, .16f+.05f*k->lvl, -.3f, .26f, LV[k->lvl], 1); fx_add(mad(w, k->up, .15f), mul(k->v, .9f), .34f, 0, .07f, LV[k->lvl], 1); } else if (anim_no & 1) fx_add(mad(w, k->up, .2f), add(mul(k->v, .4f), mul(k->up, .8f)), .22f, 1.2f, .35f, 0xFFFFFF70, 0); }
    if ((k->boost > 0 || k->rocket > 0) && k->glide == 0) for (int s = -1; s <= 1; s += 2) { V3 w = mad(mad(back, r, s*.28f), k->up, .42f); fx_add(w, add(mul(k->v, .8f), mul(r, r1())), .34f, -.8f, .2f, 0xFFB040F0, 1); if (anim_no & 1) fx_add(w, mul(k->v, .85f), .2f, -.4f, .12f, 0xFFF8C0FF, 1); }
    if (!AR && k->gnd && u > 7 && (k->g.fl & F_MUD || fabsf(k->g.lat) > k->g.hw+.4f) && (anim_no+k->id) & 1) { static const uint32_t D[8] = {0xB89060A0, 0xF0E0B0A0, 0xE0A070A0, 0xA0A0C080, 0xFFFFFFB0, 0x90A060A0, 0x80706090, 0xFFFFFFB0}; fx_add(mad(back, r, r1()*.6f), add(mul(k->v, .25f), mul(k->up, 2)), .3f, 1.6f, .45f, D[theme_id], 0); }
    if (k->spin > 0 && k->hitw == IT_GREASE && k->gnd) for (int s = -1; s <= 1; s += 2) fx_add(mad(mad(back, r, s*.6f), k->up, .05f), v3(0, .3f, 0), .3f, .25f, .7f, 0x1C1430E0, 0);          // and streaks of it behind the spinning kart
    if (k->star > 0) fx_add(add(k->p, v3(r1(), 1+r1()*.8f, r1())), mul(k->v, .6f), .24f, -.4f, .4f, 0xFFF090FF, 1);
    if (k->shrink > 0 && !(anim_no & 7)) fx_add(mad(k->p, k->up, 1), v3(0, 1, 0), .2f, 0, .3f, 0xB0A0FFC0, 1);
    if (k->mag > 0 && (anim_no & 1)) fx_add(mad(mad(back, r, r1()*.8f), k->up, .1f), mul(k->v, .7f), .3f, -.5f, .22f, 0x90A0FFB0, 1);
    if (k->slip > .4f && !(anim_no & 1)) fx_add(mad(mad(mad(k->p, k->f, 1.5f), r, r1()*1.2f), k->up, .6f+r1()*.5f), mul(k->v, .2f), .14f, 0, .25f, 0xFFFFFFA0, 1);
    if (k->trick && !k->gnd && k->tspin < TRICK_T) {          // a ring of stars as the kart starts its turn, then a light trail from two corners going round with it
        if (k->tspin <= DT*1.5f) for (int i = 0; i < (nviews > 2 ? 6 : 10); i++) { float a = i*2*PI/(nviews > 2 ? 6 : 10); fx_add(mad(k->p, k->up, .5f), add(k->v, add(mul(r, fm_sinf(a)*6), mad(mul(k->f, fm_cosf(a)*6), k->up, 1.5f))), .24f, -.3f, .4f, i & 1 ? 0xFFE070FF : 0xFFFFFFFF, 1); }
        float x = k->tspin/TRICK_T, a = -k->trick*x*(1.5f-.5f*x)*2*PI; V3 o = add(mul(r, fm_sinf(a)*1.2f), mul(k->f, fm_cosf(a)*1.2f)); for (int e = -1; e <= 1; e += 2) fx_add(mad(mad(k->p, o, e), k->up, .6f), mul(k->v, .9f), .26f, -.5f, .3f, 0xFFE8A0FF, 1); }
}
static const uint32_t FALL[8] = {0xD0F0FFD0, 0xD0F0FFD0, 0xD8A878D0, 0xB0A0FFD0, 0xFFFFFFE0, 0xC0F0E0D0, 0xFF8030FF, 0xFFFFFFC0};          // splash, dust, snow, lava
void fx_events(const Kart *k) {          // every step
    if (off & OFF_FX || !(k->ev) || !near_eye(k->p, 70)) return; V3 c = mad(k->p, k->up, .6f);
    if (k->ev & EV_HIT && k->hitw == IT_GREASE) for (int i = 0; i < 16; i++) { float a = i*PI/8; fx_add(mad(k->p, k->up, .2f), add(mul(k->v, .5f), v3(fm_sinf(a)*(3+(i & 3)), 3+(i*7 & 3), fm_cosf(a)*(3+(i & 3)))), .32f, .5f, .6f, i & 3 ? 0x1C1430FF : 0x7A5CC0FF, 0); }          // oil all round
    if (k->ev & EV_VEIL) for (int i = 0; i < 18; i++) fx_add(mad(mad(mad(c, kart_right(k), r1()*2.2f), k->up, r1()+1), k->f, 1.5f), add(mul(k->v, .55f+.25f*r1()), v3(r1()*5, 1+r1()*4, r1()*5)), .24f, 0, .8f, VEIL[theme_id][i & 1], 0);          // through the curtain
    if (k->ev & EV_HIT) for (int i = 0; i < 9; i++) fx_add(c, v3(r1()*6, 3+r1()*4, r1()*6), .3f, .4f, .5f, i & 1 ? 0xFFF0A0FF : 0xFF9040FF, 1);
    if (k->ev & EV_LAND) for (int i = 0; i < 6; i++) fx_add(k->p, add(mul(k->v, .4f), v3(r1()*4, 1, r1()*4)), .3f, 1.5f, .35f, 0xFFFFFF90, 0);
    if (k->ev & EV_MT) for (int i = 0; i < 5; i++) fx_add(mad(k->p, k->f, -1), add(mul(k->v, .6f), v3(r1()*4, 2+r1()*2, r1()*4)), .35f, -.4f, .3f, 0xFFC050FF, 1);
    if (k->ev & EV_BOX) for (int i = 0; i < 7; i++) { static const uint32_t C[4] = {0xFF70B0FF, 0x70D0FFFF, 0xFFE060FF, 0x90FF90FF}; fx_add(mad(c, k->f, 1), add(mul(k->v, .7f), v3(r1()*6, r1()*5+2, r1()*6)), .2f, -.1f, .45f, C[i & 3], 1); }
    if (k->ev & EV_NUT) for (int i = 0; i < 2; i++) fx_add(c, add(k->v, v3(r1()*3, 2, r1()*3)), .2f, -.3f, .3f, 0xFFE060FF, 1);
    if (k->ev & (EV_WALL | EV_BUMP)) for (int i = 0; i < 4; i++) fx_add(mad(c, kart_right(k), k->g.lat > 0 ? .8f : -.8f), add(mul(k->v, .7f), v3(r1()*4, 2+r1()*3, r1()*4)), .13f, 0, .3f, 0xFFF0A0FF, 1);
    if (k->ev & (EV_POP | EV_BLOCK | EV_OUT)) for (int i = 0; i < 10; i++) fx_add(c, v3(r1()*5, r1()*5+1, r1()*5), .25f, .3f, .4f, 0x90F0FFE0, 1);
    if (k->ev & EV_FALL) for (int i = 0; i < 6; i++) fx_add(k->p, v3(r1()*3, 6+r1()*3, r1()*3), .8f, 2, .7f, FALL[theme_id], 0);
}
static void batch(int kind) {
    int lim = nviews > 2 ? 30 : nviews > 1 ? 44 : 80, n = 0, tot = 0; float far = nviews > 2 ? 30 : 60; V3 f = norm(sub(CAM.at, CAM.pos)), r = norm(cross(f, CAM.up)), u = cross(r, f), org = v3(floorf(CAM.pos.x), floorf(CAM.pos.y), floorf(CAM.pos.z)); T3DVertPacked *v = NULL; bool on = false;
    #define FLUSH if (n) { if (!on) { on = true; i4_tex(kind ? tx_glow : tx_smoke); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), org, WU/64)); } t3d_vert_load(v, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync(); stat_tris += n*2; n = 0; v = NULL; }
    #define PUT(P, Z, C) { V3 d = sub(P, org); float z_ = (Z); for (int q = 0; q < 4; q++) vert(v, n*4+q, mul(add(d, add(mul(r, q & 1 ? z_ : -z_), mul(u, q & 2 ? z_ : -z_))), 64), q & 1 ? 32 : 0, q & 2 ? 0 : 32, C); if (++n == 16) FLUSH }
    for (int i = 0; i < NFX && tot < lim; i++) if (fx[i].t < fx[i].life && fx[i].kind == kind) { V3 d = sub(fx[i].p, CAM.pos); float a = dot(d, f); if (a < 1 || a > far) continue; if (!v && !(v = gfx_verts(64))) break; float k = fx[i].t/fx[i].life, z = fmaxf(.03f, fx[i].size+fx[i].grow*fx[i].t); tot++; PUT(fx[i].p, z, (fx[i].c & 0xFFFFFF00) | (int)((fx[i].c & 255)*(1-k*k))) }
    if (kind) {
        for (int i = 0; i < nk; i++) { const Kart *k = &K[i]; if (k->bubble <= 0 || (k->bubble < 2 && anim_no & 2)) continue; V3 c = mad(k->p, k->up, .7f), d = sub(c, CAM.pos); float a = dot(d, f); if (a < 1.5f || a > far) continue; if (!v && !(v = gfx_verts(64))) break; PUT(c, 1.75f, 0x60D0FFB0)
            for (int j = 0; j < 9; j++) { float b = j*2*PI/9+anim_no*.03f; if (!v && !(v = gfx_verts(64))) break; PUT(mad(mad(c, r, fm_sinf(b)*1.5f), u, fm_cosf(b)*1.35f), .36f, j ? 0x90F0FFE0 : 0xFFFFFFFF) } }          // its rim
        for (int i = 0; i < NENT; i++) if (E[i].kind == E_BLAST) { const Ent *e = &E[i]; V3 d = sub(e->p, CAM.pos); float a = dot(d, f); if (a < -2 || a > far*2) continue; float t = fminf(1, e->age/.5f), z = e->rad*(.3f+.9f*sqrtf(t)); uint32_t al = 255*(1-t); if (!v && !(v = gfx_verts(64))) break; PUT(add(e->p, v3(0, 1, 0)), z, (e->armed ? 0xFF802000 : 0x60C0FF00) | (al*3/4)) if (!v && !(v = gfx_verts(64))) break; PUT(add(e->p, v3(0, 1, 0)), z*.6f, 0xFFF0B000 | al) }
    }
    float ru = kind ? rush[vw->id] : 0; if (ru > .1f) {          // a boost: streaks along the way of looking, round the edge of the picture, over the road
        int ns = nviews > 2 ? 4 : nviews > 1 ? 7 : 12; float ty = tanf(CAM.fov*(PI/360)), tx = ty*vw->asp; for (int i = 0; i < ns; i++) {
            float h = i*.618034f, a = (-.12f+1.24f*(h-floorf(h)))*PI, t = (anim_no%64)*.0625f*(1+(i & 1))+i*.377f, z = 15-12.5f*(t-floorf(t)), R = 5.6f+(i%3)*.8f; if (!v && !(v = gfx_verts(64))) break;
            V3 o = add(mul(r, cosf(a)*R*tx), mul(u, sinf(a)*R*ty*1.05f)), w = mul(norm(cross(o, f)), .06f+.008f*z), p = add(sub(CAM.pos, org), o); uint32_t c = 0xFFFFFF00 | (int)(fminf(1, ru)*fminf(190, (15-z)*30));
            V3 q0 = mad(p, f, z), q1 = mad(p, f, z+4.5f); vert(v, n*4, mul(sub(q0, w), 64), 0, 32, c); vert(v, n*4+1, mul(add(q0, w), 64), 32, 32, c); vert(v, n*4+2, mul(sub(q1, w), 64), 0, 0, c); vert(v, n*4+3, mul(add(q1, w), 64), 32, 0, c); if (++n == 16) FLUSH }
    }
    FLUSH if (on) t3d_matrix_pop(1);
}
void fx_draw(void) { if (off & OFF_FX) return; mode_blend(true, true); batch(0); rdpq_sync_pipe(); batch(1); }
