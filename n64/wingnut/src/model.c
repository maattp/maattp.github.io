// Karts and their drivers, things on the road, shadows. Matrices are worked out once a frame; each view then picks how fine to draw them.
#include "game.h"
#define MU (WU/256)
typedef struct { T3DVertPacked *v; int16_t *ix; struct Bt { uint16_t v, ix; uint8_t nv, ni; } *b; const Mesh *m; } Rec;         // batches: first corner and index, how many; each way of looking at the mesh has its own, listed in m->s
static const Mesh *const KM[NBODY][3] = KART_MESH, *const WM[NBODY][2] = WHEEL_MESH, *const HM[NDRV] = HEAD_MESH, *const DM[NDRV][2] = DRV_MESH, *const ZM[8] = HAZ_MESH;
enum { R_K0, R_K1, R_K2, R_TORSO, R_D1, R_D2, R_HEAD, R_WF, R_WR, R_GLIDER, R_BALLOON, R_TINY, R_N };
static struct { Rec r[R_N]; int drv, body, pc; } rc[NKART];
enum { W_HUB, W_GREASE, W_HORNET, W_BARREL, W_KING, W_DRONE, W_HAZ, W_N }; static Rec wr[W_N]; static int haz_theme = -1; static rspq_block_t *cube, *mo_mesh, *tx_cube; static T3DVertPacked *cubev;
static void unrec(Rec *r) { if (!r->v) return; free(r->b); free_uncached(r->v); free_uncached(r->ix); memset(r, 0, sizeof *r); }
static void rec(Rec *r, const Mesh *m, const uint8_t (*pal)[3], float oy, float oz) {
    unrec(r); int nv = 0, ni = 0, nb = m->s[m->ways*3]+m->s[m->ways*3+1]; for (int q = 0; q < nb; q++) { nv += (m->b[q*4+1]+1) & ~1; ni += (m->b[q*4+3]+7) & ~7; }
    r->v = malloc_uncached_aligned(16, nv*16); r->ix = malloc_uncached_aligned(16, ni*2+32); r->b = malloc(nb*sizeof *r->b); r->m = m; assertf(r->v && r->ix && r->b, "model memory"); nv = ni = 0; int dy = lroundf(oy*256), dz = lroundf(oz*256); uint32_t kc[16]; for (int i = 0; i < 16; i++) kc[i] = rgba(pal[i][0], pal[i][1], pal[i][2], 255);
    for (int q = 0; q < nb; q++) {
        const uint16_t *b = m->b+q*4; int n = (b[1]+1) & ~1; assertf(b[3] < 256, "strip"); r->b[q] = (struct Bt){ nv/2, ni, n, b[3] };
        for (int i = 0; i < n; i++) { const int16_t *c = m->v+m->n[b[0]+(i < b[1] ? i : i-1)]*5; T3DVertPacked *v = r->v+nv/2+i/2; int16_t *p = i & 1 ? v->posB : v->posA; p[0] = c[0]; p[1] = c[1]+dy; p[2] = c[2]+dz; if (i & 1) { v->normB = c[3]; v->rgbaB = kc[c[4] & 15]; v->stB[0] = v->stB[1] = 0; } else { v->normA = c[3]; v->rgbaA = kc[c[4] & 15]; v->stA[0] = v->stA[1] = 0; } }
        for (int i = 0; i < b[3]; i++) r->ix[ni+i] = m->i[b[2]+i]; t3d_indexbuffer_convert(r->ix+ni, b[3]); nv += n; ni += (b[3]+7) & ~7;
    }
}
static void run_way(const Rec *r, int w) { const uint16_t *s = r->m->s+w*3; const struct Bt *b = r->b+s[0]; for (int i = 0; i < s[1]; i++, b++) { if (b->nv) t3d_vert_load(r->v+b->v, 0, b->nv); t3d_tri_draw_strip_and_sync(r->ix+b->ix, b->ni); } stat_tris += s[2]; }
static void run(const Rec *r) { run_way(r, r->m->ways); }
void racer_look(int s, int d, int b) {
    int pc = R.mode == M_BATTLE && R.nhuman > 1 && s < nk && K[s].human ? s-rider(0) : -1;          // with several players the balloons have the players' colours
    if (rc[s].r[0].v && rc[s].drv == d && rc[s].body == b && rc[s].pc == pc) return; rspq_wait(); rc[s].pc = pc; rc[s].drv = d; rc[s].body = b; Rec *r = rc[s].r; const KartGeo *g = &KGEO[b]; const uint8_t (*p)[3] = DPAL[d];
    for (int i = 0; i < 3; i++) rec(&r[R_K0+i], KM[b][i], p, 0, 0); rec(&r[R_TORSO], &md_torso, p, g->sy, g->sz); rec(&r[R_D1], DM[d][0], p, g->sy, g->sz); rec(&r[R_D2], DM[d][1], p, g->sy, g->sz); rec(&r[R_HEAD], HM[d], p, 0, 0);
    rec(&r[R_WF], WM[b][0], p, 0, 0); rec(&r[R_WR], WM[b][1], p, 0, 0); rec(&r[R_GLIDER], &md_glider, p, 0, 0); static uint8_t bp[16][3]; memcpy(bp, p, 48); if (p[0][0]+p[0][1]+p[0][2] < 200) memcpy(bp[0], p[1], 3); static uint8_t bb[16][3]; memcpy(bb, bp, 48); if (pc >= 0) { bb[0][0] = PC[pc & 3].r; bb[0][1] = PC[pc & 3].g; bb[0][2] = PC[pc & 3].b; } rec(&r[R_BALLOON], &md_balloon, bb, 0, 0); rec(&r[R_TINY], &md_tiny, bp, 0, 0);
}
void mode_mesh(void) { rspq_block_run(mo_mesh); uint8_t a[4] = {th->amb[0], th->amb[1], th->amb[2], 255}, s[4] = {th->sun[0], th->sun[1], th->sun[2], 255}; T3DVec3 d = {{th->sund[0], th->sund[1], th->sund[2]}}; t3d_vec3_norm(&d); t3d_light_set_ambient(a); t3d_light_set_directional(0, s, &d); t3d_light_set_count(1); t3d_fog_set_enabled(false); rdpq_set_prim_color(WHITE); }
void model_init(void) {
    static const Mesh *const m[] = {&md_hub, &md_grease, &md_hornet, &md_barrel, &md_king, &md_drone}; for (int i = 0; i < 6; i++) rec(&wr[i], m[i], DPAL[8], 0, 0);
    rspq_block_begin(); rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(true, true); rdpq_mode_combiner(RDPQ_COMBINER1((SHADE,0,PRIM,0), (0,0,0,1))); rdpq_mode_end(); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK); mo_mesh = rspq_block_end();
    cubev = malloc_uncached_aligned(16, 24*16); static const float ax[6][3] = {{1,0,0}, {-1,0,0}, {0,1,0}, {0,-1,0}, {0,0,1}, {0,0,-1}}; static const uint32_t cc[6] = {0xFFD0E0FF, 0xC0E0FFFF, 0xFFFFFFFF, 0x9090C0FF, 0xFFF0B0FF, 0xD0FFD8FF};
    for (int f = 0; f < 6; f++) { V3 n = v3(ax[f][0], ax[f][1], ax[f][2]), r = f == 2 || f == 3 ? v3(1, 0, 0) : cross(v3(0, 1, 0), n), u = cross(n, r); for (int q = 0; q < 4; q++) vert(cubev, f*4+q, mul(add(add(n, mul(r, q & 1 ? 1 : -1)), mul(u, q & 2 ? 1 : -1)), 256), q & 1 ? 32 : 0, q & 2 ? 0 : 32, cc[f]); }
    rspq_block_begin(); t3d_vert_load(cubev, 0, 24); t3d_quad_draw_unindexed(0, 6); t3d_tri_sync(); cube = rspq_block_end(); rspq_block_begin(); ci4_tex(tx_box_0, 32, 32, tx_box_p, 0, false); tx_cube = rspq_block_end();
}

// ---- poses
static struct { Pose q; T3DMat4FP *m, *head, *w[4], *gl, *bal[3], *held; int hk; V3 c, l, u, f, hc, hl, hf, wc[4], wx[4]; } ps[NKART+2]; int npose; bool mag_any;
static V3 rot2(V3 a, V3 b, float s, float c) { return add(mul(a, c), mul(b, s)); }
static float wheel[NKART], headt[NKART], glid[NKART], magt[NKART];
void pose_begin(void) { npose = 0; mag_any = false; }
void pose_add(const Pose *q) {
    if (npose >= NKART+2) return; __typeof__(ps[0]) *o = &ps[npose++]; o->q = *q; const KartGeo *g = &KGEO[q->body];
    V3 F = q->f, U = q->up, L = norm(cross(U, F)); float s, c; U = cross(F, L);
    s = fm_sinf(q->yaw); c = fm_cosf(q->yaw); V3 f = rot2(F, L, s, c), l = rot2(L, F, -s, c); F = f; L = l;                 // yaw to the left
    s = fm_sinf(q->pitch); c = fm_cosf(q->pitch); f = rot2(F, U, s, c); V3 u = rot2(U, F, -s, c); F = f; U = u;              // nose up
    s = fm_sinf(q->lean); c = fm_cosf(q->lean); l = rot2(L, U, s, c); u = rot2(U, L, -s, c); L = l; U = u;                  // leans to the right
    float z = q->scale, k = MU*z; V3 P = q->p, B = mad(P, U, q->mag*.28f); o->c = mad(P, q->up, .7f); o->l = L; o->u = U; o->f = F; if (q->mag > .05f) mag_any = true;
    o->m = gfx_mat(L, mul(U, q->squash), F, B, k); float hs = fm_sinf(-q->steer*.5f), hc = fm_cosf(q->steer*.5f); V3 hp = mad(mad(B, U, (g->sy+.46f)*z*q->squash), F, g->sz*z);
    o->hl = rot2(L, F, -hs, hc); o->hf = rot2(F, L, hs, hc); o->hc = mad(hp, U, .35f); o->head = gfx_mat(o->hl, U, o->hf, hp, k);
    for (int i = 0; i < 4; i++) {
        bool re = i & 2; float sx = i & 1 ? -1 : 1, x = re ? g->rx : g->fx, r = re ? g->rr : g->fr; V3 a = L, fw = F, up = U; if (!re) { float ss = fm_sinf(-q->steer*.42f), cc = fm_cosf(q->steer*.42f); a = rot2(L, F, -ss, cc); fw = rot2(F, L, ss, cc); }
        if (q->mag > .02f) { float t = q->mag*(PI/2)*sx, ss = fm_sinf(t), cc = fm_cosf(t); V3 a2 = rot2(a, up, ss, cc); up = rot2(up, a, -ss, cc); a = a2; }       // wheels lie flat where the road holds you
        float sp = q->spin, ss = fm_sinf(sp), cc = fm_cosf(sp); V3 y = rot2(up, fw, ss, cc), zz = rot2(fw, up, -ss, cc); V3 at = add(add(B, mul(L, sx*(x+q->mag*.1f)*z)), add(mul(U, r*z), mul(F, (re ? g->rz : g->fz)*z)));
        if (sx < 0) { a = mul(a, -1); zz = mul(zz, -1); } o->wc[i] = at; o->wx[i] = a; o->w[i] = gfx_mat(a, y, zz, at, k);
    }
    o->gl = q->glide > .02f ? gfx_mat(mul(L, q->glide), mul(U, .4f+.6f*q->glide), F, mad(B, U, .25f), k*1.15f) : NULL; o->held = NULL; o->bal[0] = o->bal[1] = o->bal[2] = NULL;
}
void pose_kart(const Kart *k, int slot) {
    Pose q = { .p = k->p, .f = k->f, .up = k->up, .steer = k->steer, .squash = 1, .scale = 1, .slot = slot, .body = k->body }; float u = dot(k->v, k->f);
    wheel[slot] = fmodf(wheel[slot]+(frozen ? 0 : u*DT*2/.34f), 2*PI); q.spin = wheel[slot]; headt[slot] += (k->steer-headt[slot])*.25f; q.steer = headt[slot];
    glid[slot] += ((k->glide ? 1 : 0)-glid[slot])*.25f; q.glide = glid[slot]; magt[slot] += ((k->mag > 0 ? 1 : 0)-magt[slot])*.2f; q.mag = magt[slot];
    q.lean = k->steer*(k->glide ? .35f : .05f)*(k->drift ? 0 : 1); if (k->drift) { q.yaw = -k->dd*(.24f+.1f*k->steer*k->dd); q.lean = -k->dd*.07f; }
    if (k->hop > 0) { float t = k->hop/.22f; q.p = mad(q.p, k->up, fm_sinf(t*PI)*.42f); }
    if (k->spin > 0) q.yaw += (1.15f-k->spin)/1.15f*4*PI; if (k->tumble > 0) { q.pitch = -(1.5f-k->tumble)/1.5f*4*PI; q.p = mad(q.p, k->up, .5f); }
    // A trick: one flat turn. This runs once a picture and the game steps twice in that time, so look at whether the trick is new, never at how old it is: until build 9 only tricks begun in the second step
    // were shown, and a player's press always falls in the first. It runs to its end even if the kart lands early; a glider opens after it.
    static float tk[NKART], td[NKART]; static bool had[NKART]; if (k->trick && !had[slot]) { tk[slot] = TRICK_T; td[slot] = k->trick; } had[slot] = k->trick; float hold = tk[slot];
    if (tk[slot] > 0) { float x = 1-tk[slot]/TRICK_T, y = x*(1.5f-.5f*x), up = fm_sinf(x*PI); tk[slot] = fmaxf(0, tk[slot]-2*DT); q.yaw += td[slot]*y*2*PI; q.lean += td[slot]*up*.25f; q.p = mad(q.p, k->up, up*.5f); q.scale = 1+.12f*up; q.glide = glid[slot] = 0; if (frozen) tk[slot] = hold; }
    if (k->boost > 0 && k->gnd) q.pitch += .05f*fminf(1, k->boost*2); if (k->ev & EV_LAND) q.squash = .8f;
    if (k->shrink > 0) q.scale = .58f; if (k->star > 0) q.flash = 1+k->star; if (k->inv > 0 && k->spin <= 0 && k->tumble <= 0 && (anim_no & 3) < 1) q.flash = -1; if (k->rocket > 0) q.p = mad(q.p, k->up, .3f); if (!AR && k->gnd && k->g.fl & F_MAG) { const Smp *m = &T.r[k->g.rib].s[k->g.idx]; q.p = mad(q.p, k->up, fminf(.5f, 1.4f*(1-dot(m->n, m[1].n))*fabsf(k->g.lat)+.02f*fabsf(k->g.lat))); }          // the drawn road is flat triangles, the real one twists
    q.p = mad(q.p, k->up, k->gnd ? .012f*((anim_no+slot) & 1)*fminf(1, fabsf(u)/15) : 0); pose_add(&q); __typeof__(ps[0]) *o = &ps[npose-1];
    if (k->held) { V3 t = mad(mad(k->p, k->f, -1.9f), k->up, k->held == IT_GREASE ? .2f : .6f); o->hk = k->held == IT_GREASE ? W_GREASE : k->held == IT_HORNET ? W_HORNET : k->held == IT_BARREL ? W_BARREL : W_HUB; o->held = gfx_mat(o->l, k->up, o->f, t, MU*(o->hk == W_GREASE ? .7f : 1)); }
    if (R.mode == M_BATTLE) for (int i = 0; i < k->balloons && i < 3; i++) { float a = anim_no*.06f+i*2+slot; V3 b = add(add(mad(k->p, o->f, -.55f-.1f*i), mul(o->l, (i-1)*.5f)), v3(fm_sinf(a)*.08f, 2.0f+fm_cosf(a*1.3f)*.07f+(i == 1 ? .25f : 0), 0)); o->bal[i] = gfx_mat(o->l, v3(0, 1, 0), o->f, b, MU*.62f); }
    if (k->resp > 0 && k->resp < 1.5f) { o->held = gfx_mat(o->l, k->up, o->f, mad(k->p, k->up, 2.1f), MU); o->hk = W_DRONE; }
}
static int around(V3 e, V3 l, V3 u, V3 f) {             // e: from the thing to the camera. One of the 8 ways tools/gen.py prepared, or 8 for all of it
    float x = dot(e, l), y = dot(e, u), z = dot(e, f), h = sqrtf(x*x+z*z); if (y > 1.03f*h || y < -.21f*h || h < 3.6f) return 8; return (int)(atan2f(x, z)*(4/PI)+8.5f) & 7;
}
void kart_draw_all(void) {
    if (off & OFF_KARTS) return; mode_mesh(); t3d_matrix_push_pos(1); bool tint = false; float a = (nviews > 2 ? .1f : nviews > 1 ? 6.3f : 7+2*detail), b = (nviews > 2 ? 6.5f+3*detail : nviews > 1 ? 8+5*detail : 11+7*detail), c = nviews > 2 ? 7.5f+10*detail : nviews > 1 ? 12+13*detail : 20+18*detail, far = nviews > 2 ? 120 : 260;
    for (int i = 0; i < npose; i++) {
        __typeof__(ps[0]) *o = &ps[i]; const Kart *k = &K[o->q.slot]; float d = len(sub(o->c, CAM.pos)); if (d > far || (d < 3.8f && o->q.slot != rider(vw->id)) || !sphere_seen(o->c, 2.6f)) continue; if (k->resp > 1.5f && !AR && npose == nk) continue; if (o->q.flash < 0) continue;
        Rec *r = rc[o->q.slot].r; V3 e = sub(CAM.pos, o->c); int w = around(e, o->l, o->u, o->f); if (o->q.flash > 0) { float h = anim_no*.45f; rdpq_set_prim_color(RGBA32(155+100*fm_sinf(h), 155+100*fm_sinf(h+2), 155+100*fm_sinf(h+4), 255)); tint = true; } else if (tint) { rdpq_set_prim_color(WHITE); tint = false; }
        t3d_matrix_set(o->m, true); if (d < a) { run_way(&r[R_K0], w); run_way(&r[R_TORSO], w); t3d_matrix_set(o->head, true); run_way(&r[R_HEAD], around(sub(CAM.pos, o->hc), o->hl, o->u, o->hf)); for (int q = 0; q < 4; q++) { t3d_matrix_set(o->w[q], true); run_way(&r[q & 2 ? R_WR : R_WF], dot(sub(CAM.pos, o->wc[q]), o->wx[q]) < 0); } }
        else if (d < b) { run_way(&r[nviews > 2 && detail < .5f ? R_K2 : R_K1], w); run_way(&r[R_D1], w); } else if (d < c) { run_way(&r[R_K2], w); run_way(&r[R_D2], w); } else run_way(&r[R_TINY], w);
        if (o->gl) { t3d_matrix_set(o->gl, true); run(&r[R_GLIDER]); } if (d < (nviews > 2 ? 32 : 70) && d > 3.8f) for (int q = 0; q < 3; q++) if (o->bal[q]) { t3d_matrix_set(o->bal[q], true); run(&r[R_BALLOON]); }
        if (o->held && d < 60) { t3d_matrix_set(o->held, true); run(&wr[o->hk]); }
    }
    t3d_matrix_pop(1);
}

// ---- boxes, nuts, hazards, missiles
#define NTH 90
static struct { V3 p; T3DMat4FP *m; int8_t k; float r; } tg[NTH]; static int ntg; static V3 nut[110]; static int nnut;
static bool close_(V3 p, float r) { for (int v = 0; v < nviews; v++) { V3 d = sub(p, views[v].cam.pos); if (dot(d, d) < r*r) return true; } return false; }
void things_prepare(void) {
    ntg = nnut = 0; if (off & OFF_ITEMS) return; if (!AR && haz_theme != theme_id) { rspq_wait(); haz_theme = theme_id; rec(&wr[W_HAZ], ZM[theme_id], DPAL[8], 0, 0); }
    float a = anim_no*.07f, s = fm_sinf(a), c = fm_cosf(a), far = nviews > 2 ? 60 : nviews > 1 ? 80 : 130; V3 l = v3(c, 0, -s), f = v3(s, 0, c), u = v3(0, 1, 0), t = norm(v3(s*.5f, 1, c*.5f)), tl = norm(cross(t, f)), tf = cross(tl, t);
    #define ADD(pt, mat, kd, rad) do { if (ntg < NTH) { tg[ntg].p = pt; tg[ntg].m = mat; tg[ntg].k = kd; tg[ntg++].r = rad; } } while (0)
    for (int i = 0; i < nabox; i++) if (AR && abox[i].t <= 0 && close_(abox[i].p, far)) ADD(abox[i].p, gfx_mat(tl, t, tf, abox[i].p, MU*.72f), -1, 1.3f);
    if (!AR) for (int i = 0; i < T.nobj; i++) {
        const Obj *o = &T.o[i]; if (o->kind < O_BOX || box_t[i] > 0) continue; if (o->kind == O_HAZ) { V3 v, p = haz_pos(o, &v); if (!close_(p, far*1.5f)) continue; const Smp *q = &T.r[o->rib].s[o->idx]; V3 n = q->n, fw = mul(q->t, -1), lf = cross(n, fw); if (theme_id == 2 || theme_id == 5) { float w = sinf((R.clock/fmaxf(.1f, o->par)+o->ph)*2*PI)*q->hw/1.2f, sn = fm_sinf(w), cs = fm_cosf(w); V3 C = mad(p, n, 1.2f), x = rot2(lf, n, sn, cs), y = rot2(n, lf, -sn, cs); ADD(p, gfx_mat(x, y, fw, mad(C, y, -1.2f), MU), W_HAZ, 2.5f); } else ADD(p, gfx_mat(lf, n, fw, theme_id == 6 || theme_id == 7 ? mad(p, n, .3f+.3f*s) : p, MU*1.1f), W_HAZ, 2.5f); continue; }
        if (!close_(o->p, far)) continue; if (o->kind == O_BOX) ADD(o->p, gfx_mat(tl, t, tf, o->p, MU*.72f), -1, 1.3f); else if (nnut < 110) nut[nnut++] = o->p;
    }
    for (int i = 0; i < NENT; i++) { const Ent *e = &E[i]; if (!e->kind || e->kind == E_BLAST || !close_(e->p, far*1.4f)) continue; V3 n = e->g.n, fw = e->v; if (AR || n.y > .9f) n = u; fw = mad(fw, n, -dot(fw, n)); fw = dot(fw, fw) > .1f ? norm(fw) : f; V3 lf = cross(n, fw);
        static const int8_t M[] = {0, W_GREASE, W_HUB, W_HORNET, W_BARREL, W_KING}; if (e->kind == E_HUB) { lf = l; fw = f; n = u; } if (e->kind == E_BARREL && e->life < 1 && anim_no & 2) { lf = mul(lf, 1.15f); } ADD(e->p, gfx_mat(lf, n, fw, e->p, MU*(e->kind == E_KING ? 2 : 1.15f)), M[e->kind], 2); }
}
void things_draw(void) {
    float far = nviews > 2 ? 60 : nviews > 1 ? 80 : 130; bool any = false; t3d_matrix_push_pos(1);
    for (int i = 0; i < ntg; i++) { V3 d = sub(tg[i].p, CAM.pos); if (tg[i].k != -1 || dot(d, d) > far*far || !sphere_seen(tg[i].p, tg[i].r)) continue; if (!any) { any = true; mode_tex(true, false); t3d_fog_set_enabled(false); rspq_block_run(tx_cube); } t3d_matrix_set(tg[i].m, true); rspq_block_run(cube); stat_tris += 12; }
    any = false; for (int i = 0; i < ntg; i++) { V3 d = sub(tg[i].p, CAM.pos); if (tg[i].k == -1 || dot(d, d) > far*far*2 || !sphere_seen(tg[i].p, tg[i].r)) continue; if (!any) { any = true; mode_mesh(); } t3d_matrix_set(tg[i].m, true); run(&wr[(int)tg[i].k]); }
    t3d_matrix_pop(1);
    if (nnut) {
        V3 f = norm(sub(CAM.at, CAM.pos)), r = norm(cross(f, CAM.up)), u = cross(r, f); float sq = fabsf(fm_cosf(anim_no*.1f))*.35f+.65f; T3DVertPacked *v = NULL; int n = 0; r = mul(r, .55f*sq); u = mul(u, .55f);
        for (int i = 0; i < nnut && n < 16; i++) { V3 d = sub(nut[i], CAM.pos); float q = dot(d, d); if (q > far*far*.7f || dot(d, f) < 1 || !sphere_seen(nut[i], .6f)) continue; if (!v && !(v = gfx_verts(64))) break; for (int k = 0; k < 4; k++) vert(v, n*4+k, mul(add(nut[i], add(mul(r, k & 1 ? 1 : -1), mul(u, k & 2 ? 1 : -1))), WU), k & 1 ? 32 : 0, k & 2 ? 0 : 32, 0xFFFFFFFF); n++; }
        if (n) {
            rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(true, true); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,TEX0), (0,0,0,TEX0))); rdpq_mode_alphacompare(1); rdpq_mode_end(); rdpq_sync_load(); rdpq_sync_tile(); surface_t s = surface_make_linear((void *)ic_nut, FMT_RGBA16, 32, 32); rdpq_tex_upload(TILE0, &s, NULL);
            t3d_fog_set_enabled(false); t3d_state_set_drawflags(T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED | T3D_FLAG_DEPTH); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), v3(0, 0, 0), 1)); t3d_vert_load(v, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync(); t3d_matrix_pop(1); stat_tris += n*2;
        }
    }
}
void shadows_draw(void) {        // dark patches on the road, in finer units near the camera
    if (off & OFF_KARTS) return; T3DVertPacked *v = NULL; int n = 0; V3 org = v3(floorf(CAM.pos.x), floorf(CAM.pos.y), floorf(CAM.pos.z)); float far = nviews > 2 ? 35 : nviews > 1 ? 50 : 80;
    for (int i = 0; i < npose && n < 16; i++) { const Kart *k = &K[ps[i].q.slot]; if (!k->g.road || k->g.h > 14 || k->g.h < -1 || k->resp > 1.5f) continue; V3 N = k->g.n, c = mad(k->p, N, -k->g.h), d = sub(c, CAM.pos); if (dot(d, d) > far*far || !sphere_seen(c, 1.5f)) continue; if (!v && !(v = gfx_verts(64))) return;
        V3 f = norm(mad(ps[i].f, N, -dot(ps[i].f, N))), r = cross(f, N); float z = ps[i].q.scale*(1+.05f*fmaxf(0, k->g.h)), a = 170*(1-clampf(k->g.h/14, 0, 1)); for (int q = 0; q < 4; q++) vert(v, n*4+q, mul(sub(mad(add(add(c, mul(r, q & 1 ? 1.15f*z : -1.15f*z)), mul(f, q & 2 ? 1.25f*z : -1.3f*z)), N, .07f), org), 64), q & 1 ? 32 : 0, q & 2 ? 32 : 0, rgba(0, 0, 20, a)); n++; }
    if (!n) return; mode_blend(true, true); i4_tex(tx_shadow); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), org, WU/64)); t3d_vert_load(v, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync(); t3d_matrix_pop(1); stat_tris += n*2;
}
void kart_draw_one(int i) {        // a big one, for the menus
    mode_mesh(); t3d_matrix_push_pos(1); __typeof__(ps[0]) *o = &ps[i]; Rec *r = rc[o->q.slot].r; t3d_matrix_set(o->m, true); run(&r[R_K0]); run(&r[R_TORSO]); t3d_matrix_set(o->head, true); run(&r[R_HEAD]); for (int w = 0; w < 4; w++) { t3d_matrix_set(o->w[w], true); run(&r[w & 2 ? R_WR : R_WF]); } t3d_matrix_pop(1);
}
