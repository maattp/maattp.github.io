// Ribbons of road from control points, arenas from tiles, and where a kart is on them.
#include "core.h"
Track T; uint32_t rng = 1; const ArenaDef *AR;

static float cr(float a, float b, float c, float d, const float k[4], float t) {       // Catmull-Rom with uneven knots, so close points make no loops
    #define L(p, q, i, j) (((k[j]-t)*(p)+(t-k[i])*(q))/(k[j]-k[i]))
    float a1 = L(a, b, 0, 1), a2 = L(b, c, 1, 2), a3 = L(c, d, 2, 3), b1 = L(a1, a2, 0, 2), b2 = L(a2, a3, 1, 3); return L(b1, b2, 1, 2);
}
static V3 cpv(const Cp *c) { return v3(c->x, c->y, c->z); }
static V3 curve(const V3 q[4], float u) {
    float k[4] = {0}; for (int i = 1; i < 4; i++) k[i] = k[i-1]+fmaxf(.5f, powf(len(sub(q[i], q[i-1])), .5f));
    float t = mixf(k[1], k[2], u); return v3(cr(q[0].x, q[1].x, q[2].x, q[3].x, k, t), cr(q[0].y, q[1].y, q[2].y, q[3].y, k, t), cr(q[0].z, q[1].z, q[2].z, q[3].z, k, t));
}
#define FINE 24
static bool walk(Pos *g, const Rib *r, V3 p, int steps);
static void merge(Rib *r, const Cp *c, int n, V3 *P, int e) {          // the end of a side road lies in a lane of the main road and points along it
    const Rib *M = &T.r[0]; int i = e ? n-1 : 0, k = e ? n-2 : 1; float t; const Smp *a = &M->s[rib_idx(0, e ? r->b : r->a, &t)], *b = a+1; V3 m = lerp3(a->p, b->p, t), x = norm(lerp3(a->r, b->r, t)), f = norm(lerp3(a->t, b->t, t));
    float room = fmaxf(0, mixf(a->hw, b->hw, t)-c[i].hw*.25f-.3f); P[i] = mad(m, x, dot(sub(P[k], m), x) > 0 ? room : -room);
    V3 u = sub(P[i], P[k]); P[e ? n : n+1] = add(P[i], sub(mul(f, 2*dot(u, f)), u));             // the point beyond: the last stretch mirrored, so the curve ends along f
}
static float lean[MAXS+1]; static V3 lean_n[MAXS+1];
static void level(Rib *r, int e) {             // and comes down to its surface, leaning like it, before the two touch
    const Rib *M = &T.r[0]; Pos g = {0}; g.idx = rib_idx(0, e ? r->b : r->a, &g.t);
    for (int i = e ? r->n : 0; i >= 0 && i <= r->n; i += e ? -1 : 1) {
        Smp *o = &r->s[i]; walk(&g, M, o->p, 12); const Smp *a = &M->s[g.idx]; float t = clampf(g.t, 0, 1), l, d; V3 m = lerp3(a->p, a[1].p, t), x = norm(lerp3(a->r, a[1].r, t)); l = dot(sub(o->p, m), x); d = fabsf(l)-mixf(a->hw, a[1].hw, t)-fmaxf(a->sl, a->sr);
        if (d > o->hw+14) break; float w = 1-smooth(clampf((d-o->hw)/14, 0, 1)); o->p.y = mixf(o->p.y, m.y+x.y*l, w); lean[i] = w; lean_n[i] = norm(lerp3(a->n, a[1].n, t));
    }
}
static void rib_build(Rib *r, const Cp *c, int n, bool loop) {
    V3 P[42]; if (!loop) { for (int i = 0; i < n; i++) P[i] = cpv(&c[i]); merge(r, c, n, P, 0); merge(r, c, n, P, 1); }
    static V3 fine[64*FINE+1]; static float fs[64*FINE+1]; int ns = loop ? n : n-1, m = ns*FINE;
    for (int i = 0; i < ns; i++) {
        V3 q[4]; for (int k = 0; k < 4; k++) { int j = i+k-1; if (loop) j = (j+n) % n; q[k] = loop ? cpv(&c[j]) : P[j < 0 ? n+1 : j]; }
        for (int u = 0; u < FINE; u++) fine[i*FINE+u] = curve(q, u/(float)FINE);
    }
    fine[m] = loop ? fine[0] : P[n-1]; fs[0] = 0; for (int i = 1; i <= m; i++) fs[i] = fs[i-1]+len(sub(fine[i], fine[i-1]));
    r->len = fs[m]; r->loop = loop; r->n = (int)(r->len/4+.5f); if (r->n > MAXS) r->n = MAXS;
    for (int i = 0; i < ns; i++) r->cps[i] = fs[i*FINE]; r->cps[ns] = r->len;
    for (int i = 0, j = 0; i <= r->n; i++) {
        float s = r->len*i/r->n; while (j < m-1 && fs[j+1] < s) j++; float u = (s-fs[j])/fmaxf(1e-4f, fs[j+1]-fs[j]); Smp *o = &r->s[i]; o->s = s; o->p = lerp3(fine[j], fine[j+1], u);
        float g = (j+u)/FINE; int a = (int)g; if (a >= ns) a = ns-1; g -= a; const Cp *A = &c[a], *B = &c[loop ? (a+1) % n : a+1]; float w = smooth(g);
        o->hw = mixf(A->hw, B->hw, w)*.25f; o->sl = mixf(A->sl, B->sl, w)*.25f; o->sr = mixf(A->sr, B->sr, w)*.25f; o->fl = A->fl; o->n.x = mixf(A->bank, abs(A->bank-B->bank) == 360 ? A->bank : B->bank, w)*(PI/180);          // a full roll ends where it began
    }
    memset(lean, 0, sizeof lean); if (!loop) { level(r, 0); level(r, 1); }
    for (int i = 0; i <= r->n; i++) {
        Smp *o = &r->s[i]; int a = i-1, b = i+1; if (loop) { a = i ? i-1 : r->n-1; b = i < r->n ? i+1 : 1; } else { if (a < 0) a = 0; if (b > r->n) b = r->n; }
        o->t = norm(sub(r->s[b].p, r->s[a].p)); V3 x = norm(cross(o->t, v3(0, 1, 0))), y = cross(x, o->t); float k = o->n.x; o->r = add(mul(x, cosf(k)), mul(y, -sinf(k))); o->n = add(mul(y, cosf(k)), mul(x, sinf(k))); if (lean[i] > 0) { o->n = norm(lerp3(o->n, lean_n[i], lean[i])); o->r = norm(cross(o->t, o->n)); o->n = cross(o->r, o->t); }       // positive bank lowers the right side
    }
}
static float cps_at(const Rib *r, float at) { int i = (int)at; return mixf(r->cps[i], r->cps[i+1], at-i); }
int rib_idx(int rib, float s, float *t) {
    const Rib *r = &T.r[rib]; if (r->loop) { while (s < 0) s += r->len; while (s >= r->len) s -= r->len; } else s = clampf(s, 0, r->len-.01f);
    float g = s*r->n/r->len; int i = (int)g; if (i >= r->n) i = r->n-1; if (t) *t = g-i; return i;
}
V3 rib_at(int rib, float s, float lat, float h) { float t; const Smp *a = &T.r[rib].s[rib_idx(rib, s, &t)], *b = a+1; return mad(mad(lerp3(a->p, b->p, t), lerp3(a->r, b->r, t), lat), lerp3(a->n, b->n, t), h); }

void track_build(int id) {
    const TrackDef *d = &TRACKS[id]; AR = NULL; if (T.nrib && T.id == id) return;
    T.id = id; T.nrib = 1+d->nbr; T.nobj = 0; rib_build(&T.r[0], d->cp, d->ncp, true);
    for (int b = 0; b < d->nbr; b++) {           // the first and last point of a side road are put on the main road at a and b
        static Cp c[40]; const Branch *q = &d->br[b]; Rib *r = &T.r[b+1]; int n = q->n; memcpy(c, q->cp, n*sizeof(Cp)); r->a = cps_at(&T.r[0], q->a); r->b = cps_at(&T.r[0], q->b); rib_build(r, c, n, false);
        r->cut = q->cut;
#ifdef SCAN
        r->cut = SCAN_AT;
#endif
        int g = rib_idx(b+1, r->cut, NULL); for (int i = g; i < g+CUT_GAP; i++) r->s[i].fl = F_GAP;
    }
    uint32_t keep = rng; rng = 77+id;
    for (int i = 0; i < d->nob; i++) {
        const ObjDef *o = &d->ob[i]; const Rib *r = &T.r[o->rib]; float s = cps_at(r, o->at); int n = o->n < 1 ? 1 : o->n;
        for (int k = 0; k < n && T.nobj < MAXOBJ; k++) {
            Obj *e = &T.o[T.nobj++]; float q = s, l = o->lat; if (o->kind == O_NUTS) { q += k*5; l += o->par*k; } if (o->kind == O_BOX) l = n > 1 ? mixf(-.72f, .72f, k/(n-1.f)) : l;
            if (r->loop && q >= r->len) q -= r->len; float t; e->idx = rib_idx(o->rib, q, &t); const Smp *a = &r->s[e->idx];
            e->kind = o->kind; e->rib = o->rib; e->s = q; e->lat = l*a->hw; e->par = o->par; e->ph = o->kind == O_HAZ ? k*.37f+i*.21f : rnd(); e->p = rib_at(o->rib, q, e->lat, o->kind == O_BOX ? 1.1f : o->kind == O_NUTS ? .8f : 0);
        }
    }
    for (int b = 1; b < T.nrib; b++) {          // a short cut has to be jumped into; past the gap everything in it is quick
        const Rib *r = &T.r[b]; float g = r->s[rib_idx(b, r->cut, NULL)].s, at[5] = {g-5.5f, g+CUT_GAP*4+14, g+CUT_GAP*4+44, r->len-34, g+CUT_GAP*4+28}; static const uint8_t kd[5] = {O_RAMP, O_PAD, O_PAD, O_PAD, O_BOX};
        for (int k = 0; k < 5 && T.nobj < MAXOBJ; k++) { if (k == 2 && at[2] > at[3]-20) continue; Obj *e = &T.o[T.nobj++]; *e = (Obj){ .kind = kd[k], .rib = b, .idx = rib_idx(b, at[k], NULL), .s = at[k], .p = rib_at(b, at[k], 0, k == 4 ? 1.1f : 0) }; } }
    for (int b = 1; b < T.nrib; b++) for (int k = 0; k < 4 && T.nobj < MAXOBJ; k++) { float s = T.r[b].cut-26+k*5+(k == 3)*9; Obj *e = &T.o[T.nobj++]; *e = (Obj){ .kind = O_NUTS, .rib = b, .idx = rib_idx(b, s, NULL), .s = s, .ph = rnd(), .p = rib_at(b, s, 0, k == 3 ? 3.2f : .8f) }; }          // the only hint: a few nuts that lead in
    const Rib *m = &T.r[0]; for (int i = 1; i < m->n; i++) if (m->s[i].fl & F_GAP && m->s[i-1].fl & F_GLIDE) for (int k = i+5; k+3 < m->n && m->s[k].fl & m->s[k+3].fl & F_GAP && T.nobj < MAXOBJ; k += 7) { Obj *e = &T.o[T.nobj++]; float l = dot(sub(mad(m->s[i].p, m->s[i].t, m->s[k].s-m->s[i].s), m->s[k].p), m->s[k].r); l = clampf(l, -5, 5)*(k < i+6 ? .8f : k < i+13 ? .4f : .1f); *e = (Obj){ .kind = O_RING, .idx = k, .s = m->s[k].s, .lat = l, .p = rib_at(0, m->s[k].s, l, RING_H) }; }          // the first where the ramp throws a kart, the others bending to the way;          // rings show the way through every glide
    rng = keep;
}

// ---- positions on a track
static void fill(Pos *g, const Rib *r, V3 p) {
    const Smp *a = &r->s[g->idx], *b = a+1; float t = g->t; g->c = lerp3(a->p, b->p, t); g->r = norm(lerp3(a->r, b->r, t)); g->n = norm(lerp3(a->n, b->n, t)); g->f = norm(lerp3(a->t, b->t, t)); g->s = mixf(a->s, b->s, t);
    V3 d = sub(p, g->c); g->lat = dot(d, g->r); g->h = dot(d, g->n); g->hw = mixf(a->hw, b->hw, t); g->el = g->hw+mixf(a->sl, b->sl, t); g->er = g->hw+mixf(a->sr, b->sr, t); g->fl = a->fl;
    g->road = !(g->fl & F_GAP) && g->lat > -g->el && g->lat < g->er;
}
static bool walk(Pos *g, const Rib *r, V3 p, int steps) {       // false when p lies past either end
    for (int k = 0; k < steps; k++) {
        const Smp *s = &r->s[g->idx]; float a = dot(sub(p, s->p), s->t), b;
        if (a < 0) { if (--g->idx < 0) { if (r->loop) g->idx = r->n-1; else { g->idx = 0; g->t = 0; return false; } } continue; }
        b = dot(sub(p, s[1].p), s[1].t); if (b >= 0) { if (++g->idx >= r->n) { if (r->loop) g->idx = 0; else { g->idx = r->n-1; g->t = 1; return false; } } continue; }
        g->t = a/(a-b); return true;
    }
    return true;
}
void pos_init(Pos *g, int rib, float s) { g->rib = rib; g->idx = rib_idx(rib, s, &g->t); fill(g, &T.r[rib], rib_at(rib, s, 0, 0)); }
float pos_main(const Pos *g) { if (!g->rib || AR) return g->s; const Rib *r = &T.r[g->rib]; float b = r->b; if (b < r->a) b += T.r[0].len; float s = mixf(r->a, b, g->s/r->len); return s >= T.r[0].len ? s-T.r[0].len : s; }
static bool try_rib(const Pos *g, int q, V3 p, Pos *o) {
    const Rib *r = &T.r[q]; float s = pos_main(g); if (q) { float b = r->b, L = T.r[0].len; if (b < r->a) { b += L; if (s < r->a-40) s += L; } if (s < r->a-12 || s > b+12) return false; s = (s-r->a)/(b-r->a)*r->len; }
    *o = *g; o->rib = q; o->idx = rib_idx(q, s, &o->t); bool in = walk(o, r, p, 24); fill(o, r, p); return in && o->road && o->lat > -o->el+.9f && o->lat < o->er-.9f && o->h > -1.6f && o->h < 30;
}
void pos_find(Pos *g, V3 p) {
    if (AR) {
        V3 n; float y = arena_h(p.x, p.z, p.y, &n); g->h = p.y-y; g->n = n; g->fl = F_W; g->road = true; g->lat = 0; g->c = v3(p.x, y, p.z); g->r = v3(1, 0, 0); g->f = v3(0, 0, 1); g->el = g->er = g->hw = 100; g->s = 0; g->idx = arena_node(p); return;
    }
    const Rib *r = &T.r[g->rib]; bool in = walk(g, r, p, 12); fill(g, r, p);
    if (T.nrib > 1 && in && g->road && fabsf(g->lat) > g->hw) { Pos o; for (int q = 0; q < T.nrib; q++) if (q != g->rib && try_rib(g, q, p, &o) && fabsf(o.lat) < o.hw && fabsf(o.h-g->h) < .5f) { *g = o; return; } }        // off this road's tarmac but on another's
    if (T.nrib > 1 && (!in || !g->road || g->h < -1.6f || g->lat < -g->el+1.2f || g->lat > g->er-1.2f)) {
        Pos o; for (int q = 0; q < T.nrib; q++) if (q != g->rib && try_rib(g, q, p, &o)) { *g = o; return; }
        if (!in && g->rib) { float s = pos_main(g); g->rib = 0; g->idx = rib_idx(0, s, &g->t); walk(g, &T.r[0], p, 24); fill(g, &T.r[0], p); }
    }
}

// ---- arenas
static int hq(int x, int z) { return x < 0 || z < 0 || x >= GRID || z >= GRID ? 9 : AR->h[z][x]-'0'; }
int arena_tile(float x, float z) { int i = (int)floorf(x/TILE+GRID/2), j = (int)floorf(z/TILE+GRID/2); return i < 0 || j < 0 || i >= GRID || j >= GRID ? -1 : j*GRID+i; }
float arena_deck(int t) { if (t < 0) return -99; char c = AR->d[t/GRID][t % GRID]; return c == '.' ? -99 : (c >= 'a' ? c-'a'+1 : c >= 'A' ? c-'A'+1 : c-'0')*STOREY; }
#define UNDER .95f            // a deck less than this above the feet is the floor, a higher one is a ceiling
int arena_node(V3 p) { int t = arena_tile(p.x, p.z); float d = arena_deck(t); return d > 0 && p.y+UNDER >= d ? t+GRID*GRID : t; }
V3 arena_mid(int t) { int c = t % (GRID*GRID); float x = (c % GRID-GRID/2+.5f)*TILE, z = (c/GRID-GRID/2+.5f)*TILE; return v3(x, t >= GRID*GRID ? arena_deck(c) : arena_h(x, z, -99, NULL), z); }
float arena_h(float x, float z, float y, V3 *n) {
    int t = arena_tile(x, z); if (n) *n = v3(0, 1, 0); if (t < 0) return 9*STOREY; float d = arena_deck(t); if (d > 0 && y+UNDER >= d) return d;
    int i = t % GRID, j = t/GRID; float u = x/TILE+GRID/2-i, w = z/TILE+GRID/2-j, h = hq(i, j); char k = AR->k[j][i]; const float q = STOREY/TILE;
    V3 m = v3(0, 1, 0); if (k == '>') { h += u; m.x = -q; } else if (k == '<') { h += 1-u; m.x = q; } else if (k == 'v') { h += w; m.z = -q; } else if (k == '^') { h += 1-w; m.z = q; }
    if (n) *n = norm(m); return h*STOREY;
}
int arena_step(int t, int d) {          // downhill is always possible, uphill only by ramp
    static const int dx[] = {1, -1, 0, 0}, dz[] = {0, 0, 1, -1}; int c = t % (GRID*GRID), i = c % GRID+dx[d], j = c/GRID+dz[d]; if (hq(i, j) == 9) return -1;
    V3 a = arena_mid(t); a.x += dx[d]*TILE*.49f; a.z += dz[d]*TILE*.49f; a.y = arena_h(a.x, a.z, a.y, NULL); V3 b = add(a, v3(dx[d]*TILE*.02f, 0, dz[d]*TILE*.02f)); return arena_h(b.x, b.z, a.y, NULL) < a.y+.6f ? arena_node(b) : -1;
}
bool arena_lanes(int t) { return AR->d[t/GRID][t % GRID] >= 'A' && AR->d[t/GRID][t % GRID] <= 'D'; }
bool arena_along(int t) { return t % GRID && arena_deck(t-1) == arena_deck(t); }           // does this bridge run along x?
void arena_build(int id) { AR = &ARENAS[id]; T.nobj = 0; T.nrib = 0; }
