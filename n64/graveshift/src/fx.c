// Blood, smoke, sparks, tracers, marks on walls, bits that fly about. Everything here is short lived and small on screen.
#include "game.h"
typedef struct { vec3 p, v; float t, life, s0, s1, grav; color_t c; uint8_t add; } Part;
typedef struct { vec3 p, n; float s, rot, t; color_t c; } Mark;
typedef struct { vec3 a, b; float t, life, w; color_t c; uint8_t arc; } Line;
typedef struct { vec3 p, v; float t, a, b, sa, sb, len; uint8_t kind, rest; } Bit;
#define NP 72
#define NM 28
#define NL 24
#define NBIT 14
static Part ps[NP]; static Mark mh[NM], ms[NM]; static Line ln[NL]; static Bit bt[NBIT]; static int ip, ih, is, il, ib; static struct { vec3 p; float t; } boom[3]; static int iboom;
void fx_reset(void) { memset(ps, 0, sizeof ps); memset(mh, 0, sizeof mh); memset(ms, 0, sizeof ms); memset(ln, 0, sizeof ln); memset(bt, 0, sizeof bt); memset(boom, 0, sizeof boom); }
static Part *pnew(vec3 p, vec3 v, float life, float s0, float s1, color_t c, bool add, float g) { Part *q = &ps[ip++ % NP]; *q = (Part){ p, v, life, life, s0, s1, g, c, add }; return q; }
static color_t fade(color_t c, float k) { c.a = CLAMPF(c.a*k, 0, 255); return c; }
void fx_smoke(vec3 p, float s, color_t c) { for (int i = 0; i < 3; i++) pnew(vadd(p, V3(srand1()*s*.4f, frand()*s*.3f, srand1()*s*.4f)), V3(srand1()*.6f, .5f+frand()*.7f, srand1()*.6f), .7f+frand()*.4f, s*.35f, s*.9f, c, false, 0); }
void fx_blood(vec3 p, vec3 d, float a) {
    pnew(p, vadd(vmul(d, .8f), V3(0, .4f, 0)), .28f, .06f*a+.04f, .20f*a+.08f, RGBA32(150, 16, 10, 235), false, 1.5f); int n = a > 1.4f ? 5 : 2; for (int i = 0; i < n; i++) pnew(p, V3(d.x*2+srand1()*1.6f, 1+frand()*2, d.z*2+srand1()*1.6f), .42f, .045f, .03f, RGBA32(126, 10, 8, 255), false, 9);
    vec3 nn; if (a >= 1 && frand() < .5f) { float t = raycast(p, d, 2.6f, &nn); if (t < 2.6f) fx_splat(vmad(p, d, t), nn, .22f+.22f*frand(), RGBA32(112, 12, 9, 220)); }
}
void fx_splat(vec3 p, vec3 n, float s, color_t c) { if (n.x == 0 && n.y == 0 && n.z == 0) return; ms[is++ % NM] = (Mark){ p, n, s, frand()*6.28f, 20, c }; }
void fx_impact(vec3 p, vec3 n) { if (n.x == 0 && n.y == 0 && n.z == 0) return; mh[ih++ % NM] = (Mark){ p, n, .045f, frand()*6.28f, 14, RGBA32(255, 255, 255, 235) }; pnew(vmad(p, n, .05f), vadd(vmul(n, .9f), V3(0, .4f, 0)), .34f, .05f, .22f, RGBA32(196, 180, 160, 170), false, 0); fx_spark(p, 2, RGBA32(255, 214, 130, 255)); }
void fx_spark(vec3 p, int n, color_t c) { for (int i = 0; i < n; i++) pnew(p, V3(srand1()*3, 1+frand()*2.6f, srand1()*3), .22f+frand()*.18f, .035f, .015f, c, true, 9); }
static Line *lnew(void) { return &ln[il++ % NL]; }
void fx_tracer(vec3 a, vec3 b, color_t c, float w) { vec3 d = vsub(b, a); float l = vlen(d); if (l < 1.2f) return; *lnew() = (Line){ vmad(a, d, .7f/l), b, .06f, .06f, w, c, 0 }; }
void fx_arc(vec3 a, vec3 b) {
    vec3 d = vsub(b, a); vec3 p = a; int n = 4; for (int i = 1; i <= n; i++) { vec3 q = vmad(a, d, i/(float)n); if (i < n) q = vadd(q, V3(srand1()*.28f, srand1()*.28f, srand1()*.28f)); *lnew() = (Line){ p, q, .20f, .20f, .05f, RGBA32(140, 226, 255, 255), 1 }; p = q; }
}
void fx_explosion(vec3 p) {
    boom[iboom % 3].p = p; boom[iboom++ % 3].t = .30f; for (int i = 0; i < 6; i++) pnew(vadd(p, V3(srand1()*.7f, frand()*.7f, srand1()*.7f)), V3(srand1()*2.2f, 1+frand()*2, srand1()*2.2f), .7f+frand()*.5f, .5f, 1.5f, i < 3 ? RGBA32(255, 150, 60, 230) : RGBA32(96, 84, 76, 220), false, 0);
    fx_spark(p, 9, RGBA32(255, 206, 110, 255)); vec3 n; float t = raycast(vadd(p, V3(0, .2f, 0)), V3(0, -1, 0), 2, &n); if (t < 2) fx_splat(V3(p.x, p.y+.2f-t, p.z), V3(0, 1, 0), 1.3f, RGBA32(26, 22, 20, 210));
}
void fx_casing(vec3 p, vec3 v) { bt[ib++ % NBIT] = (Bit){ p, vadd(v, vmul(pl.vel, .8f)), 1.2f, frand()*6, frand()*6, 16, 11, 0, 2, 0 }; }
void fx_chunk(int k, vec3 p, vec3 v) { bt[ib++ % NBIT] = (Bit){ p, v, k == CH_PLANK ? 2.2f : 2.6f, frand()*6, frand()*6, srand1()*8, srand1()*9, 0, k, 0 }; }

void fx_update(float dt) {
    for (int i = 0; i < NP; i++) { Part *q = &ps[i]; if (q->t <= 0) continue; q->t -= dt; q->v.y -= q->grav*dt; q->p = vmad(q->p, q->v, dt); }
    for (int i = 0; i < NM; i++) { mh[i].t -= dt; ms[i].t -= dt; } for (int i = 0; i < NL; i++) ln[i].t -= dt; for (int i = 0; i < 3; i++) boom[i].t -= dt;
    for (int i = 0; i < NBIT; i++) { Bit *b = &bt[i]; if (b->t <= 0) continue; b->t -= dt; if (b->rest) continue; b->v.y -= 12*dt; b->a += b->sa*dt; b->b += b->sb*dt; vec3 q = vmad(b->p, b->v, dt); float fl = floor_at(q.x, q.y+.3f, q.z)+(b->kind == CH_PLANK ? .05f : .03f); if (q.y < fl) { q.y = fl; if (b->v.y < -2.2f) { b->v.y *= -.34f; b->v.x *= .6f; b->v.z *= .6f; b->sa *= .5f; if (b->kind == 2) snd_at(S_CASING, q, .30f); } else { b->rest = 1; b->a = 0; b->b = b->kind == CH_PLANK ? PI/2 : 0; } } b->p = q; }
}
static void marks(Mark *m, int spr_) {
    bool any = false; for (int i = 0; i < NM; i++) {
        Mark *q = &m[i]; if (q->t <= 0) continue; vec3 d = vsub(q->p, cam.pos); if (vdot(d, cam.f) < 0 || vdot(d, q->n) > 0 || vdot(d, d) > fminf(400, q->s*(view.half ? 1100 : 2200)) || !world_visible(q->p, q->s)) continue; if (!any) { bb_begin(spr_, BL_WALL); any = true; }
        vec3 u = fabsf(q->n.y) > .5f ? V3(1, 0, 0) : V3(0, 1, 0), r = V3(u.y*q->n.z-u.z*q->n.y, u.z*q->n.x-u.x*q->n.z, u.x*q->n.y-u.y*q->n.x); float c = fm_cosf(q->rot)*q->s, s = fm_sinf(q->rot)*q->s; vec3 a = vadd(vmul(u, c), vmul(r, s)), b = vsub(vmul(r, c), vmul(u, s)), o = vmad(q->p, q->n, .012f); color_t k = fade(q->c, fminf(1, q->t*.5f)); bb_quad(vadd(vsub(o, b), a), vadd(vadd(o, b), a), vsub(vsub(o, b), a), vsub(vadd(o, b), a), k);
    } if (any) bb_end();
}
static void line(vec3 a, vec3 b, float w, color_t c) { vec3 d = vsub(b, a), e = vsub(a, cam.pos), s = V3(d.y*e.z-d.z*e.y, d.z*e.x-d.x*e.z, d.x*e.y-d.y*e.x); float l = vlen(s); if (l < 1e-4f) return; s = vmul(s, w/l); bb_quad(vadd(a, s), vadd(b, s), vsub(a, s), vsub(b, s), c); }
void fx_draw(void) {
    if (diag.off & DG_FX) return; bool any = false;
    for (int i = 0; i < NBIT; i++) {
        Bit *b = &bt[i]; if (b->t <= 0 || !world_visible(b->p, .3f)) continue; if (b->kind != 2) { vec3 e = vsub(b->p, cam.pos); if (vdot(e, e) < 1.7f) continue; } if (!any) { mode_lit(node_light(b->p), V3(0, 0, 0)); any = true; }
        rdpq_sync_pipe(); if (b->kind == CH_PLANK) t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); else t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); if (b->kind == CH_PLANK) { rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,TEX0))); world_bind(M_PLANKS); } else if (b->kind == CH_GIB) rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1))); else { rdpq_set_prim_color(RGBA32(255, 196, 90, 255)); rdpq_mode_combiner(RDPQ_COMBINER1((PRIM,0,SHADE,0), (0,0,0,1))); }
        T3DMat4FP *m = gfx_mat(); float R[9]; gfx_euler(R, b->a, b->b, 0); gfx_trs(m, R, b->p, (b->kind == CH_PLANK ? .55f : b->kind == CH_GIB ? 1.1f : .19f)/256); t3d_matrix_push(m); rspq_block_run((b->kind == CH_PLANK ? m_plank : m_gib)->blk[0]); t3d_matrix_pop(1);
    }
    marks(ms, SP_SPLAT); marks(mh, SP_HOLE);
    any = false; for (int i = 0; i < NP; i++) { Part *q = &ps[i]; if (q->t <= 0 || q->add) continue; if (!any) { bb_begin(SP_PUFF, BL_ALPHA); any = true; } float k = 1-q->t/q->life, s = lerpf(q->s0, q->s1, k); { float e = vdot(vsub(q->p, cam.pos), cam.f); if (e < .5f) continue; if (e < 1.8f) s *= e/1.8f; } bb_draw(q->p, s, s, i, fade(q->c, 1-k*k)); } if (any) bb_end();
    any = false; for (int i = 0; i < NP; i++) { Part *q = &ps[i]; if (q->t <= 0 || !q->add) continue; if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } float k = 1-q->t/q->life, s = lerpf(q->s0, q->s1, k); bb_draw(q->p, s, s, 0, fade(q->c, 1-k*.6f)); }
    for (int i = 0; i < 3; i++) if (boom[i].t > 0) { if (!any) { bb_begin(SP_GLOW, BL_ADD); any = true; } float k = boom[i].t/.30f, s = 2.6f-1.4f*k; bb_draw(vadd(boom[i].p, V3(0, .4f, 0)), s, s, 0, RGBA32(255, 170, 80, (int)(255*k))); bb_draw(vadd(boom[i].p, V3(0, .4f, 0)), s*.5f, s*.5f, 0, RGBA32(255, 240, 200, (int)(255*k))); } if (any) bb_end();
    any = false; for (int i = 0; i < NL; i++) { Line *l = &ln[i]; if (l->t <= 0) continue; if (!any) { bb_begin(SP_TRACER, BL_ADD); any = true; } float k = l->t/l->life; line(l->a, l->b, l->w*(l->arc ? .5f+k*.6f : 1), fade(l->c, l->arc ? k : 1)); if (l->arc) line(l->a, l->b, l->w*.3f, RGBA32(255, 255, 255, (int)(255*k))); } if (any) bb_end();
}
