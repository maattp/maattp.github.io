// Sky, ground, road and scenery. Built once per track, then drawn from recorded command blocks.
#include "game.h"
#include <malloc.h>
#define P(...) {__VA_ARGS__}
const Theme THEMES[6] = {
  { P(30,110,214), P(104,176,240), P(196,224,240), P(120,160,176), P(92,140,120), P(74,128,52), P(116,176,76), P(66,68,76), P(120,122,130), P(255,255,255), P(236,44,48), P(250,250,250), P(120,124,140), P(255,250,235), {.45f,.75f,.35f}, 0xFFFBE0FF },      // meadow
  { P(60,44,110), P(214,96,90), P(255,180,110), P(150,82,86), P(116,60,74), P(168,96,58), P(212,140,86), P(78,62,66), P(136,112,108), P(255,240,214), P(255,150,30), P(80,40,90), P(140,104,110), P(255,206,160), {.7f,.36f,.5f}, 0xFFE8B0FF },               // desert at dusk
  { P(6,6,22), P(20,16,60), P(56,34,104), P(30,22,66), P(20,16,48), P(16,16,36), P(30,30,60), P(38,38,56), P(78,80,108), P(80,240,255), P(255,40,150), P(60,220,255), P(110,110,150), P(200,200,255), {-.4f,.8f,.3f}, 0xE8F0FFFF },                          // city at night
  { P(70,130,196), P(150,196,230), P(224,236,246), P(176,196,220), P(146,172,204), P(206,220,236), P(240,246,252), P(74,82,96), P(130,140,156), P(255,120,40), P(40,110,220), P(250,250,255), P(140,150,170), P(240,240,250), {-.5f,.6f,.5f}, 0xFFFFFFFF },          // snow
  { P(24,10,16), P(112,28,18), P(226,92,32), P(64,24,22), P(44,16,16), P(30,20,24), P(84,40,30), P(56,50,54), P(116,104,104), P(255,226,130), P(255,96,20), P(44,40,48), P(130,96,92), P(255,190,140), {.4f,.55f,.6f}, 0xFF9040FF },                       // volcano
  { P(4,2,16), P(30,8,62), P(72,22,112), P(30,8,58), P(20,4,44), P(8,4,24), P(22,10,50), P(70,62,112), P(138,124,190), P(255,255,255), P(90,255,200), P(255,80,200), P(130,120,170), P(235,225,255), {-.3f,.8f,.4f}, 0xC8A0FFFF },                            // a road in space
};
const Theme *th;
static uint16_t pal_road[16] __attribute__((aligned(16))), pal_gnd[16] __attribute__((aligned(16))), pal_boost[16] __attribute__((aligned(16))), pal_check[16] __attribute__((aligned(16)));

#define ROWS 8
#define MAXC 128
typedef struct { V3 c, pc; float r, pr_, bent, edge_; int a, b, p0, np; int16_t nt[4]; rspq_block_t *lod[4], *spec; } Chunk;
typedef struct { V3 c, out[3]; float r, edge[3]; int16_t smp; int8_t kind, nq; uint8_t own; rspq_block_t *b; bool ground, gate; } Prop;     // kind 0 beside the road, 1 on it, 2 under it, 3 sliding across it
#define MAXP 900
static Prop pr[MAXP]; static int npr;
static Chunk ch[MAXC]; static int nch;
static struct { uint8_t up, lo; V3 n; float d; } cross_[400]; static int ncross;      // pieces of road that pass over others
#define SIDES 12
static rspq_block_t *dome[SIDES], *ground, *ground2, *sun;
static void *pool[8]; static int npool; static uint8_t *ar; static int ar_left;
static void *get(int n) {               // vertex and index memory, freed all together
    n = (n+15) & ~15; if (n > ar_left) { assertf(npool < 8, "world memory"); ar = pool[npool++] = malloc_uncached_aligned(16, ar_left = 65536); }
    void *p = ar; ar += n; ar_left -= n; return p;
}
static uint32_t rs; static float rnd(void) { rs = rs*1664525+1013904223; return (rs>>8)/16777216.f; }
static uint32_t col(const uint8_t c[3], float k) { return rgba(c[0]*k, c[1]*k, c[2]*k, 255); }
static uint32_t mix(const uint8_t a[3], const uint8_t b[3], float t, float k) { return rgba(mixf(a[0], b[0], t)*k, mixf(a[1], b[1], t)*k, mixf(a[2], b[2], t)*k, 255); }

void ramp(uint16_t *p, const uint8_t a[3], const uint8_t b[3], int n) { for (int i = 0; i < n; i++) { float t = i/(n-1.f); p[i] = color_to_packed16(RGBA32((int)mixf(a[0], b[0], t), (int)mixf(a[1], b[1], t), (int)mixf(a[2], b[2], t), 255)); } }
static void pal(uint16_t *p) { data_cache_hit_writeback(p, 32); rdpq_tex_upload_tlut(p, 0, 16); }
void tex(const uint8_t *px, int w, int h, tex_format_t f, bool rep) {
    surface_t s = surface_make_linear((void *)px, f, w, h); rdpq_texparms_t t = { .s.repeats = rep ? REPEAT_INFINITE : 1, .t.repeats = rep ? REPEAT_INFINITE : 1 }; rdpq_tex_upload(TILE0, &s, &t);
}
static void record_modes(void);
static void drop(rspq_block_t **b) { if (*b) { rspq_block_free(*b); *b = NULL; } }

// ---- road
static float shade(V3 n) { return .66f+.34f*fmaxf(0, n.x*th->sund[0]+n.y*th->sund[1]+n.z*th->sund[2]); }
static V3 wu(V3 p) { return mul(p, WU); }
enum { TL, TR, STL, STR, SBL, SBR, COLS };
#define SPECIAL(f) ((f) & (F_BOOST | F_CP | F_FIN))

static rspq_block_t *build_lod(Chunk *c, int step) {
    int row[ROWS+1], nr = 0, wall = 0;            // samples kept at this level of detail: always where the road changes
    for (int i = c->a; i <= c->b; i++) if (i == c->a || i == c->b || (i-c->a) % step == 0 || (T.s[i].fl & ~F_W) != (T.s[i-1].fl & ~F_W) || T.s[i].fl & F_GAP) row[nr++] = i;
    for (int i = c->a; i <= c->b; i++) wall |= (T.s[i].fl | (i ? T.s[i-1].fl : 0)) & F_W;
    T3DVertPacked *v = get(nr*COLS*16); float s0 = floorf(T.s[c->a].s/16)*16; bool high = false;
    for (int j = 0; j < nr; j++) {
        const Smp *s = &T.s[row[j]]; int fl = s->fl | (row[j] ? T.s[row[j]-1].fl : 0); float k = shade(s->n), t = (s->s-s0)*4; if (s->p.y > 3) high = true;
        V3 l = mad(s->p, s->r, -s->hw), r = mad(s->p, s->r, s->hw); float wl = fl & F_WL ? .95f : wall & F_WL ? .12f : 0, wr = fl & F_WR ? .95f : wall & F_WR ? .12f : 0;
        uint32_t c0 = fl & F_ICE ? rgba(150*k, 225*k, 255*k, 255) : fl & F_MAG ? rgba(205*k, 120*k, 255*k, 255) : rgba(255*k, 255*k, 255*k, 255), cp = rgba(255*k, 255*k, 255*k, 255), cb = rgba(70*k, 70*k, 84*k, 255);
        int b = j*COLS;
        vert(v, b+TL, wu(l), 8, t, c0); vert(v, b+TR, wu(r), 120, t, c0);
        if (!(wall & F_WL)) vert(v, b+TL, wu(mad(l, s->r, -.3f)), 0, t, c0); if (!(wall & F_WR)) vert(v, b+TR, wu(mad(r, s->r, .3f)), 128, t, c0);     // no wall: the surface runs to the edge
        vert(v, b+STL, wu(mad(mad(l, s->n, wl), s->r, -.3f)), 0, t, cp); vert(v, b+STR, wu(mad(mad(r, s->n, wr), s->r, .3f)), 128, t, cp);
        vert(v, b+SBL, wu(mad(l, s->n, -1.1f)), -7, t, cb); vert(v, b+SBR, wu(mad(r, s->n, -1.1f)), 135, t, cb);
    }
    static const uint8_t strip[6][2] = { {TL, TR}, {TR, STR}, {STL, TL}, {STR, SBR}, {SBL, STL}, {SBR, SBL} };      // drawn in this order, later on top
    int16_t *ix = get(2*6*(nr*2+2)); int n = 0, nt = 0;
    // where the road rolls over, its underside must come first or it shows through the surface
    static const uint8_t rolled[6] = {5, 3, 4, 0, 1, 2}; bool roll = false; for (int i = c->a; i < c->b; i++) if (fabsf(dot(T.s[c->a].r, T.s[i+1].n)) > .1f) roll = true;
    for (int o = 0; o < 6; o++) {
        int k = roll ? rolled[o] : o; if (k == 5 && !(high && step < 4)) continue;
        if ((k == 1 && !(wall & F_WR)) || (k == 2 && !(wall & F_WL)) || (step == 8 && k > 2 && !high)) continue;
        bool open = false;
        for (int j = 0; j < nr-1; j++) {
            int f = T.s[row[j]].fl; if (f & F_GAP || (k == 0 && SPECIAL(f))) { open = false; continue; }
            if (!open) { ix[n] = (j*COLS+strip[k][0]) | (n ? 0x8000 : 0); n++; ix[n++] = j*COLS+strip[k][1]; open = true; }
            ix[n++] = (j+1)*COLS+strip[k][0]; ix[n++] = (j+1)*COLS+strip[k][1]; nt += 2;
        }
    }
    c->nt[step == 8 ? 3 : step/2] = nt; rspq_block_begin();
    if (n) { t3d_indexbuffer_convert(ix, n); t3d_vert_load(v, 0, nr*COLS); t3d_tri_draw_strip_and_sync(ix, n); }
    return rspq_block_end();
}
static rspq_block_t *build_special(Chunk *c) {
    int n = 0; for (int i = c->a; i < c->b; i++) if (SPECIAL(T.s[i].fl)) n++;
    if (!n) return NULL;
    T3DVertPacked *v = get(n*4*16); int k = 0; rspq_block_begin(); int last = -1, from = 0;
    #define FLUSH() if (k > from) { t3d_vert_load(v+from*2, 0, (k-from)*4); t3d_quad_draw_unindexed(0, k-from); t3d_tri_sync(); from = k; }
    for (int i = c->a; i < c->b; i++) if (SPECIAL(T.s[i].fl)) {
        const Smp *s = &T.s[i]; int m = s->fl & F_BOOST ? 0 : 1;
        if (m != last) { FLUSH(); last = m; rdpq_sync_load(); rdpq_sync_tile(); if (m) { tex(tx_check, 16, 16, FMT_CI4, true); pal(pal_check); } else { tex(tx_boost, 32, 32, FMT_CI4, true); pal(pal_boost); } }
        float u = m ? 32 : 32, t0 = m ? 0 : fmodf(s->s*4, 32), t1 = t0+(s[1].s-s->s)*4;
        for (int e = 0; e < 2; e++) for (int q = 0; q < 2; q++) vert(v, k*4+e*2+q, wu(mad(s[e].p, s[e].r, q ? s[e].hw : -s[e].hw)), q ? u : 0, e ? t1 : t0, 0xFFFFFFFF);
        k++;
    }
    FLUSH(); return rspq_block_end();
}

// ---- scenery: plain coloured quads
static T3DVertPacked qbuf[34*2] __attribute__((aligned(16))), *qv = qbuf; static int qn; static bool qfull(void) { return qn >= 34; }
static void quad(V3 a, V3 b, V3 c, V3 d, uint32_t ca, uint32_t cb, uint32_t cc, uint32_t cd) {       // two edges: a-b, then c-d
    if (qfull()) return; vert(qv, qn*4, wu(a), 0, 0, ca); vert(qv, qn*4+1, wu(b), 0, 0, cb); vert(qv, qn*4+2, wu(c), 0, 0, cc); vert(qv, qn*4+3, wu(d), 0, 0, cd); qn++;
}
static void prop(Chunk *c, int kind, V3 out, float edge) {      // what was drawn since the last call becomes one object
    if (!qn || npr == MAXP) { qn = 0; return; }
    Prop *p = &pr[npr++]; V3 lo = v3(1e9f, 1e9f, 1e9f), hi = v3(-1e9f, -1e9f, -1e9f);
    for (int i = 0; i < qn*4; i++) { const int16_t *q = i & 1 ? qbuf[i>>1].posB : qbuf[i>>1].posA; V3 a = v3(q[0]/WU, q[1]/WU, q[2]/WU); lo = v3(fminf(lo.x, a.x), fminf(lo.y, a.y), fminf(lo.z, a.z)); hi = v3(fmaxf(hi.x, a.x), fmaxf(hi.y, a.y), fmaxf(hi.z, a.z)); }
    p->c = lerp3(lo, hi, .5f); p->r = len(sub(hi, lo))*.5f; p->kind = kind; p->out[0] = out; p->edge[0] = edge; p->nq = qn; p->gate = false; p->ground = lo.y < .5f; T3DVertPacked *v = get(qn*64); memcpy(v, qbuf, qn*64);
    rspq_block_begin(); for (int i = 0; i < qn; i += 17) { int n = qn-i > 17 ? 17 : qn-i; t3d_vert_load(v+i*2, 0, n*4); t3d_quad_draw_unindexed(0, n); } t3d_tri_sync(); p->b = rspq_block_end(); qn = 0; c->np++;
}
static V3 away;                 // scenery leaves out the side that faces away from the road
static void block(V3 o, V3 x, V3 y, V3 z, uint32_t lo, uint32_t hi, uint32_t top) {        // o: middle of the base; half extents x, z; full height y
    V3 e[4] = { sub(sub(o, x), z), sub(add(o, x), z), add(add(o, x), z), add(sub(o, x), z) };
    for (int i = 0; i < 4; i++) { V3 a = e[(i+1) & 3], b = e[i]; if (dot(sub(lerp3(a, b, .5f), o), away) < -.7f*len(sub(lerp3(a, b, .5f), o))) continue; float k = i & 1 ? .72f : 1; uint32_t l = rgba((lo>>24)*k, (lo>>16 & 255)*k, (lo>>8 & 255)*k, 255), h = rgba((hi>>24)*k, (hi>>16 & 255)*k, (hi>>8 & 255)*k, 255); quad(a, b, add(a, y), add(b, y), l, l, h, h); }
    if (top) quad(add(e[3], y), add(e[2], y), add(e[0], y), add(e[1], y), top, top, top, top);
}
static void cone(V3 o, float r, float h, uint32_t lo, uint32_t lo2, uint32_t hi) {
    V3 t = add(o, v3(0, h, 0)), a = add(o, v3(-r, 0, -r)), b = add(o, v3(r, 0, -r)), c = add(o, v3(r, 0, r)), d = add(o, v3(-r, 0, r));
    quad(d, c, t, b, lo, lo2, hi, lo2); quad(b, a, t, d, lo2, lo, hi, lo);
}
static bool clear_of_road(V3 p, float r) { for (int i = 0; i < T.n; i += 2) { float dx = T.s[i].p.x-p.x, dz = T.s[i].p.z-p.z, d = r+T.s[i].hw; if (dx*dx+dz*dz < d*d) return false; } return true; }

static void scene_prop(V3 o, float s, V3 rd) {       // rd: towards the road, along the nearer axis
    away = rd;
    int k = rs>>20 & 3; float h = (.8f+rnd()*.7f)*s;
    if (th == &THEMES[0]) { static const uint8_t g0[3] = {28,72,34}, g1[3] = {92,160,64}, tr[3] = {84,60,40}; if (k == 0) block(o, v3(.35f, 0, 0), v3(0, 1.6f, 0), v3(0, 0, .35f), col(tr, .7f), col(tr, 1), 0); cone(add(o, v3(0, 1.2f, 0)), 2.6f*s, 8*h, col(g0, .8f), col(g0, 1.2f), col(g1, 1)); }
    else if (th == &THEMES[1]) { static const uint8_t r0[3] = {120,58,44}, r1[3] = {226,140,88}; float w = (2+rnd()*5)*s; block(o, v3(w, 0, w*.2f), v3(rnd()*2, h*(k ? 5 : 16), 0), v3(-w*.2f, 0, w), col(r0, 1), col(r1, .9f), col(r1, 1.1f)); }
    else if (th == &THEMES[2]) {
        static const uint8_t n0[3][3] = {{255,60,170}, {60,210,255}, {255,190,60}}; float w = 5+rnd()*5; uint32_t lit = col(n0[k % 3], .75f), dark = rgba(20, 18, 44, 255);
        V3 X = v3(w, 0, 0), Z = v3(0, 0, w); h = (14+rnd()*40)*s; block(o, X, v3(0, h, 0), Z, dark, rgba(44, 38, 90, 255), h < 30 ? lit : 0); V3 a = mad(mad(o, rd, w*1.04f), v3(0, 1, 0), h*.72f), s2 = mul(v3(-rd.z, 0, rd.x), w), u = v3(0, 1.4f, 0); quad(add(a, s2), sub(a, s2), add(add(a, s2), u), add(sub(a, s2), u), lit, lit, lit, lit);
    } else if (th == &THEMES[4]) {       // black rock, some of it still glowing
        uint32_t dk = rgba(26, 18, 22, 255), md = rgba(74, 48, 46, 255), hot = k < 2 ? rgba(255, 130, 30, 255) : rgba(120, 84, 78, 255); cone(o, (3+rnd()*4)*s, (k ? 7 : 19)*h, dk, md, hot);
    } else if (th == &THEMES[5]) {       // crystals hanging in the dark
        static const uint8_t cr[4][3] = {{90,255,210}, {255,90,210}, {120,140,255}, {255,220,110}}; o.y = rnd()*70; float w = (1.5f+rnd()*2)*s, l = (5+rnd()*7)*s; cone(o, w, l, col(cr[k], .8f), col(cr[k], .5f), col(cr[k], 1)); V3 b = v3(o.x, o.y-l*.6f, o.z), e[4] = { add(o, v3(-w, 0, -w)), add(o, v3(w, 0, -w)), add(o, v3(w, 0, w)), add(o, v3(-w, 0, w)) };
        uint32_t c0 = col(cr[k], .8f), c1 = col(cr[k], .45f), c2 = col(cr[k], .25f); quad(b, e[2], e[3], e[3], c2, c0, c1, c1); quad(b, e[3], e[0], e[0], c2, c1, c0, c0); quad(b, e[0], e[1], e[1], c2, c0, c1, c1); quad(b, e[1], e[2], e[2], c2, c1, c0, c0);
    } else { static const uint8_t g0[3] = {50,92,96}, w[3] = {244,250,255}; cone(add(o, v3(0, 1, 0)), 2.8f*s, 9*h, col(g0, .8f), col(g0, 1.1f), col(w, 1)); }
}
static void board(const Smp *s, float side) {        // an arrow board on the outside of a bend, facing the traffic
    V3 u = s->n, x = mul(s->r, side), o = mad(mad(s->p, x, s->hw+2.6f), u, 1.2f), f = mul(s->t, -.06f); uint32_t dk = rgba(24, 24, 32, 255), ye = th == &THEMES[2] || th == &THEMES[5] ? rgba(255, 70, 170, 255) : rgba(255, 214, 40, 255); V3 R0 = s->r;
    #define AT(a, b) mad(mad(o, R0, a), u, b)
    quad(AT(-1.9f, 0), AT(1.9f, 0), AT(-1.9f, 2.6f), AT(1.9f, 2.6f), dk, dk, dk, dk);
    float d = -side;                                 // points the way the road goes
    for (int k = 0; k < 2; k++) { float a = -d*1.1f+d*k*1.3f, tip = a+d*.9f, w = .55f; V3 lo0 = AT(a-w*.5f, .3f), lo1 = AT(a+w*.5f, .3f), mi0 = AT(tip-w*.5f, 1.3f), mi1 = AT(tip+w*.5f, 1.3f), hi0 = AT(a-w*.5f, 2.3f), hi1 = AT(a+w*.5f, 2.3f);
        quad(add(lo0, f), add(lo1, f), add(mi0, f), add(mi1, f), ye, ye, ye, ye); quad(add(mi0, f), add(mi1, f), add(hi0, f), add(hi1, f), ye, ye, ye, ye); }
}
static void build_scene(Chunk *c, int id) {
    const V3 none = v3(0, 0, 0); c->p0 = npr; c->np = 0; qn = 0; rs = id*7919+T.id*104729+17; for (int i = 0; i < 4; i++) rnd();
    for (int i = c->a; i < c->b; i++) {                                     // gates
        const Smp *s = &T.s[i]; int kind = i == T.fin ? 2 : i == T.start ? 1 : i > 0 && s->fl & F_CP ? 3 : 0; if (!kind) continue;
        uint32_t a = kind == 3 ? rgba(40, 190, 255, 255) : kind == 2 ? rgba(255, 50, 50, 255) : rgba(60, 220, 90, 255), w = rgba(250, 250, 250, 255); V3 up = s->n, fw = mul(s->t, .5f);
        for (int e = -1; e <= 1; e += 2) block(mad(mad(s->p, s->r, e*(s->hw+1)), up, -1), mul(s->r, .5f), mul(up, 8.6f), fw, w, a, 0);
        prop(c, 2, none, 0); pr[npr-1].gate = true;
        block(mad(s->p, up, 6.6f), mul(s->r, s->hw+1.6f), mul(up, 1.7f), mul(fw, 1.3f), a, a, w); prop(c, 1, none, 0); pr[npr-1].gate = true;
    }
    for (int i = c->a; i < c->b; i++) if (T.s[i].ob) {                      // blocks on the road
        const Smp *s = &T.s[i]; float lo, hi; bool mv = s->ob == 3; ob_span(s, 0, &lo, &hi); uint32_t a = mv ? rgba(0, 150, 230, 255) : rgba(255, 60, 30, 255), b = mv ? rgba(120, 255, 255, 255) : rgba(255, 190, 40, 255), w = rgba(250, 250, 250, 255);
        if (mv) { hi = (hi-lo)*.5f; lo = -hi; }        // drawn in the middle, moved when shown
        block(mad(s->p, s->r, (lo+hi)*.5f), mul(s->r, (hi-lo)*.5f), mul(s->n, 1.7f), mul(s->t, .7f), a, b, w); prop(c, mv ? 3 : 1, none, 0); pr[npr-1].smp = i;
    }
    for (int i = c->a; i < c->b; i++) if (i > T.start+3 && i < T.fin-2) {   // arrows where the road starts to bend hard
        #define BEND(i) (dot(sub(T.s[(i)+1].t, T.s[(i)-1].t), T.s[i].r)/(T.s[(i)+1].s-T.s[(i)-1].s))
        float k = BEND(i); int run = 0; if (fabsf(k) < .0125f || T.s[i].n.y < .75f || T.s[i].fl & F_GAP) continue;
        while (run < 7 && i-run > 2 && fabsf(BEND(i-run-1)) >= .0125f && BEND(i-run-1)*k > 0) run++;
        if (run % 3 || run > 6) continue;
        const Smp *s = &T.s[i]; float sd = k > 0 ? -1 : 1; board(s, sd); V3 h = norm(v3(s->r.x*sd, 0, s->r.z*sd)); prop(c, 0, h, dot(s->p, h)+s->hw);
    }
    for (int i = c->a+2; i < c->b && th != &THEMES[5]; i += 5) {                                // supports
        const Smp *s = &T.s[i]; if (s->p.y < 5 || s->n.y < .55f || s->fl & F_GAP) continue;
        bool under = false; for (int j = 0; j < T.n; j++) if (T.s[j].p.y < s->p.y-3) { float dx = T.s[j].p.x-s->p.x, dz = T.s[j].p.z-s->p.z; if (dx*dx+dz*dz < 110) { under = true; break; } }
        if (!under) { V3 h = norm(v3(s->t.x, 0, s->t.z)); block(v3(s->p.x, 0, s->p.z), v3(-h.z*.9f, 0, h.x*.9f), v3(0, s->p.y-1.2f, 0), mul(h, .9f), rgba(70, 72, 84, 255), rgba(170, 172, 184, 255), 0); prop(c, 2, none, 0); }
    }
    float run = T.s[c->b].s-T.s[c->a].s; int want = lroundf(run/42*(th == &THEMES[2] ? 2 : th == &THEMES[1] || th >= &THEMES[4] ? 3 : 5)); if (T.s[c->a].n.y < .4f || T.s[c->b].n.y < .4f) want = 0;
    for (int k = 0; k < want*4 && want; k++) {
        const Smp *s = &T.s[c->a+(int)(rnd()*(c->b-c->a))]; float side = rnd() < .5f ? -1 : 1, d = s->hw+9+rnd()*rnd()*75; V3 h = norm(v3(s->t.z, 0, -s->t.x)), o = mad(s->p, h, side*d); o.y = 0;
        if (!clear_of_road(o, th == &THEMES[2] ? 17 : th == &THEMES[1] || th == &THEMES[4] ? 10 : 6)) continue;
        V3 q = mul(h, -side); q = fabsf(q.x) > fabsf(q.z) ? v3(q.x > 0 ? 1 : -1, 0, 0) : v3(0, 0, q.z > 0 ? 1 : -1); V3 out = mul(h, side); scene_prop(o, .8f+rnd()*.6f, q); away = none; prop(c, 0, out, dot(s->p, out)+s->hw); want--;
    }
}

// ---- sky and ground
static void build_sky(void) {
    float top = 0; for (int i = 0; i < T.n; i++) top = fmaxf(top, T.s[i].p.y);
    float el[] = {-fmaxf(4, atanf((top+14)/470)*(180/PI)+1), 7, 24, 88}, D = 420; /* from a high road the ground ends below the horizon */ uint32_t c[4] = { col(th->fog, 1), mix(th->fog, th->mid, .75f, 1), mix(th->mid, th->sky, .45f, 1), col(th->sky, 1) };
    float hill[SIDES*4+1]; rs = 99+T.id; for (int i = 0; i < SIDES*4; i++) hill[i] = 1+rnd()*rnd()*9*(i & 1 ? 1 : .35f); hill[SIDES*4] = hill[0];
    for (int i = 0; i < SIDES; i++) {
        T3DVertPacked *v = get(64*16); int n = 0; float a0 = i*2*PI/SIDES, a1 = (i+1)*2*PI/SIDES;
        for (int r = 0; r < 4; r++) for (int k = 0; k < 2; k++) { float a = k ? a1 : a0, e = el[r]*(PI/180); vert(v, n++, wu(v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D)), 0, 0, c[r]); }
        for (int k = 0; k < 4; k++) for (int q = 0; q < 4; q++) {                  // a range of hills, 4 quads a side
            float a = a0+(a1-a0)*(k+(q & 1))/4, e = (q & 2 ? hill[i*4+k+(q & 1)] : -.6f)*(PI/180); vert(v, n++, wu(v3(sinf(a)*D, tanf(e)*D, cosf(a)*D)), 0, 0, q & 2 ? mix(th->fog, th->hill, .85f, 1) : mix(th->fog, th->hill2, .5f, 1)); }
        int stars = 0;
        if (th == &THEMES[2] || th == &THEMES[5]) for (; stars < (th == &THEMES[5] ? 6 : 4); stars++) { float a = a0+(a1-a0)*rnd(), e = .16f+rnd()*.9f, z = .7f+rnd()*.7f; V3 o = v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D), x = v3(cosf(a)*z, 0, -sinf(a)*z), y = v3(0, z, 0); for (int q = 0; q < 4; q++) vert(v, n++, wu(add(o, add(mul(x, q & 1 ? 1 : -1), mul(y, q & 2 ? 1 : -1)))), 0, 0, 0xE0E8FFFF); }
        rspq_block_begin(); t3d_vert_load(v, 0, n);
        for (int r = 0; r < 3; r++) { int a = r*2; t3d_tri_draw(a, a+1, a+2); t3d_tri_draw(a+2, a+1, a+3); }
        t3d_quad_draw_unindexed(8, 4+stars); t3d_tri_sync(); dome[i] = rspq_block_end();
    }
    // the ground moves with the camera, so its haze can be painted on
    static const float g[6] = {-480, -144, -32, 32, 144, 480}; T3DVertPacked *v = get(36*16); int16_t *ix = get(2*5*16+16); int n = 0;
    for (int j = 0; j < 6; j++) for (int i = 0; i < 6; i++) { float d = sqrtf(g[i]*g[i]+g[j]*g[j]); vert(v, j*6+i, wu(v3(g[i], 0, g[j])), g[i]*2, g[j]*2, 0xFFFFFF00 | (int)(255*(1-smooth((d-40)/430)))); }
    rspq_block_begin(); t3d_vert_load(v, 0, 36);
    for (int j = 0; j < 5; j++) { int m = n; for (int i = 0; i < 6; i++) { ix[n++] = j*6+i; ix[n++] = (j+1)*6+i; } t3d_indexbuffer_convert(ix+m, 12); t3d_tri_draw_strip(ix+m, 12); n = (n+3) & ~3; }
    t3d_tri_sync(); ground = rspq_block_end();
    static const float g2[5] = {-480, -150, 0, 150, 480}; v = get(25*16); ix = get(2*4*16+16); n = 0;       // half a screen gets by with fewer
    for (int j = 0; j < 5; j++) for (int i = 0; i < 5; i++) { float d = sqrtf(g2[i]*g2[i]+g2[j]*g2[j]); vert(v, j*5+i, wu(v3(g2[i], 0, g2[j])), g2[i]*2, g2[j]*2, 0xFFFFFF00 | (int)(255*(1-smooth((d-40)/430)))); }
    rspq_block_begin(); t3d_vert_load(v, 0, 25);
    for (int j = 0; j < 4; j++) { int m = n; for (int i = 0; i < 5; i++) { ix[n++] = j*5+i; ix[n++] = (j+1)*5+i; } t3d_indexbuffer_convert(ix+m, 10); t3d_tri_draw_strip(ix+m, 10); n = (n+3) & ~3; }
    t3d_tri_sync(); ground2 = rspq_block_end();
    V3 s = norm(v3(th->sund[0], th->sund[1]*.55f, th->sund[2])), x = norm(cross(s, v3(0, 1, 0))), y = cross(x, s); v = get(8*16);
    for (int q = 0; q < 8; q++) { float z = q < 4 ? 62 : 26; vert(v, q, wu(add(mul(s, D), add(mul(x, q & 1 ? z : -z), mul(y, q & 2 ? z : -z)))), q & 1 ? 32 : 0, q & 2 ? 0 : 32, q < 4 ? (th->sunc & 0xFFFFFF00) | 150 : 0xFFFFFFFF); }
    rspq_block_begin(); t3d_vert_load(v, 0, 8); t3d_quad_draw_unindexed(0, 2); t3d_tri_sync(); sun = rspq_block_end();
}

void world_load(int track) {
    if (T.n && T.id == track && nch) return;
    rspq_wait(); for (int i = 0; i < nch; i++) { for (int l = 0; l < 4; l++) drop(&ch[i].lod[l]); drop(&ch[i].spec); } for (int i = 0; i < npr; i++) drop(&pr[i].b); for (int i = 0; i < SIDES; i++) drop(&dome[i]); drop(&ground); drop(&ground2); drop(&sun);
    for (int i = 0; i < npool; i++) free_uncached(pool[i]);
    npool = ar_left = nch = npr = 0; track_build(track); th = &THEMES[TRACKS[track].theme];
    uint16_t *p = pal_road; const uint8_t dash[3] = {235,235,235};
    #define ONE(i, c) p[i] = color_to_packed16(RGBA32((c)[0], (c)[1], (c)[2], 255))
    ONE(0, th->panel); ONE(1, th->panel); ONE(2, th->panel2); ONE(3, th->panel2); for (int i = 4; i < 7; i++) ONE(i, th->line); ramp(p+7, th->tar0, th->tar1, 8); ONE(15, th == &THEMES[2] ? th->line : dash);
    ramp(pal_gnd, th->gnd0, th->gnd1, 16); ramp(pal_boost, (uint8_t[]){130, 24, 0}, (uint8_t[]){255, 214, 30}, 16); ramp(pal_check, (uint8_t[]){14, 14, 18}, (uint8_t[]){255, 255, 255}, 16);
    data_cache_hit_writeback(pal_road, 32); record_modes();
    for (int i = 0; i < T.n-1; i += ROWS) {
        assertf(nch < MAXC, "chunks"); Chunk *c = &ch[nch]; c->a = i; c->b = i+ROWS < T.n-1 ? i+ROWS : T.n-1; V3 lo = T.s[i].p, hi = lo;
        for (int j = i; j <= c->b; j++) { V3 q = T.s[j].p; lo = v3(fminf(lo.x, q.x), fminf(lo.y, q.y), fminf(lo.z, q.z)); hi = v3(fmaxf(hi.x, q.x), fmaxf(hi.y, q.y), fmaxf(hi.z, q.z)); }
        c->c = lerp3(lo, hi, .5f); c->r = len(sub(hi, lo))*.5f+10; V3 ab = sub(T.s[c->b].p, T.s[c->a].p); c->bent = c->edge_ = 0;      // how far one straight piece would cut the corner
        for (int k = c->a; k <= c->b; k++) { V3 o = mad(T.s[c->a].p, ab, (float)(k-c->a)/(c->b-c->a)); c->bent = fmaxf(c->bent, len(sub(T.s[k].p, o))); const Smp *A = &T.s[c->a], *B = &T.s[c->b], *K = &T.s[k]; float w = (float)(k-c->a)/(c->b-c->a);
            for (int e = -1; e <= 1; e += 2) c->edge_ = fmaxf(c->edge_, len(sub(mad(K->p, K->r, e*K->hw), lerp3(mad(A->p, A->r, e*A->hw), mad(B->p, B->r, e*B->hw), w)))); }
        for (int l = 0; l < 4; l++) c->lod[l] = build_lod(c, 1<<l); c->spec = build_special(c); build_scene(c, nch); c->pr_ = 0; c->pc = c->c;
        if (c->np) { V3 m = v3(0, 0, 0); for (int k = 0; k < c->np; k++) m = mad(m, pr[c->p0+k].c, 1.f/c->np); c->pc = m; for (int k = 0; k < c->np; k++) c->pr_ = fmaxf(c->pr_, len(sub(pr[c->p0+k].c, m))+pr[c->p0+k].r); }
        nch++;
    }
    ncross = 0; for (int i = 0; i < nch; i++) for (int j = 0; j < nch; j++) if (abs(i-j) > 2 && ch[i].c.y > ch[j].c.y+3 && T.s[(ch[i].a+ch[i].b)/2].n.y > .6f && T.s[(ch[j].a+ch[j].b)/2].n.y > .6f && ncross < 400) {
        V3 d = sub(ch[i].c, ch[j].c); float r = ch[i].r+ch[j].r-20; if (d.x*d.x+d.z*d.z < r*r) { cross_[ncross].up = i; cross_[ncross].lo = j; cross_[ncross++].n = v3(0, 0, 0); } }
    for (int i = 0; i < nch; i++) for (int j = i+3; j < nch && ncross < 400; j++) {         // side by side: a plane between them decides
        const Smp *a = &T.s[(ch[i].a+ch[i].b)/2], *b = &T.s[(ch[j].a+ch[j].b)/2]; V3 d = sub(ch[j].c, ch[i].c); float r = ch[i].r+ch[j].r-14, x = dot(d, a->r); if (dot(d, d) > r*r || fabsf(x) < (a->hw+b->hw)*.9f || fabsf(dot(a->r, b->r)) < .9f) continue;
        V3 n = mul(a->r, x > 0 ? -1 : 1); cross_[ncross].up = i; cross_[ncross].lo = j; cross_[ncross].n = n; cross_[ncross++].d = dot(n, lerp3(ch[i].c, ch[j].c, .5f)); }
    for (int i = 0; i < npr; i++) if (!pr[i].kind) {            // an object beside the road belongs to the nearest piece of it
        Prop *p = &pr[i]; float best = 1e9f; int b = 0; for (int k = 0; k < T.n; k++) { V3 d = sub(p->c, T.s[k].p); float q = d.x*d.x+d.z*d.z; if (q < best) { best = q; b = k; } }
        p->own = b/ROWS < nch ? b/ROWS : nch-1; V3 h;
        for (int q = 0; q < 3; q++) {            // where its own piece of road ends and where the two beside it do
            int w = p->own+(q == 1 ? -1 : q == 2 ? 1 : 0), m = b; p->out[q] = v3(0, 0, 0); p->edge[q] = 0; if (w < 0 || w >= nch) continue;
            if (q) { best = 1e9f; for (int k = ch[w].a; k <= ch[w].b; k++) { V3 d = sub(p->c, T.s[k].p); float g = d.x*d.x+d.z*d.z; if (g < best) { best = g; m = k; } } }
            h = sub(p->c, T.s[m].p); h.y = 0; p->out[q] = norm(h); p->edge[q] = dot(T.s[m].p, p->out[q])+T.s[m].hw;
        } }
    build_sky(); rspq_flush();
}

static void mode_solid(bool textured, bool z) {     // no reads from the frame buffer: fog is a blend with a fixed colour
    rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(textured); rdpq_mode_filter(textured ? FILTER_BILINEAR : FILTER_POINT); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(z, z);
    if (textured) rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1))); else rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    rdpq_mode_tlut(textured ? TLUT_RGBA16 : TLUT_NONE); rdpq_mode_blender(RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA))); rdpq_mode_end();
}

// The world is painted from far to near without the depth buffer, which costs this console three times as much per pixel as plain drawing.
// Only the player's car needs it, so only the car's part of it is cleared. zworld (test ROM) draws everything with depth, to compare.
bool zworld; int world_step; static struct { int x0, y0, x1, y1; } zr[4]; static int nzr; static struct { Pose p; int look; float a; } gq[2]; static int ngq;
void world_ghost(const Pose *p, int look, float a) { if (ngq < 2) { gq[ngq].p = *p; gq[ngq].look = look; gq[ngq++].a = a; } }
void world_car(const Pose *p) {          // where on the screen the depth buffer has to be clean this frame
    if (!p || nzr == 4) return;
    V3 l = cross(p->n, p->f), f = norm(sub(cam.at, cam.pos)); float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    for (int i = 0; i < 8; i++) {
        V3 q = mad(mad(mad(p->p, l, i & 1 ? 1.4f : -1.4f), p->n, i & 2 ? 1.65f : -.3f), p->f, i & 4 ? 2.9f : -2.9f); T3DVec3 a = {{q.x*WU, q.y*WU, q.z*WU}}, o;
        if (dot(sub(q, cam.pos), f) < 1) { x0 = view_x0; y0 = view_y0; x1 = view_x1; y1 = view_y1; break; }
        t3d_viewport_calc_viewspace_pos(&vp, &o, &a); x0 = fminf(x0, o.v[0]); x1 = fmaxf(x1, o.v[0]); y0 = fminf(y0, o.v[1]); y1 = fmaxf(y1, o.v[1]);
    }
    zr[nzr].x0 = clampf(x0-4, view_x0, view_x1); zr[nzr].y0 = clampf(y0-4, view_y0, view_y1); zr[nzr].x1 = clampf(x1+5, view_x0, view_x1); zr[nzr].y1 = clampf(y1+5, view_y0, view_y1); if (zr[nzr].x1 > zr[nzr].x0 && zr[nzr].y1 > zr[nzr].y0) nzr++;
}
void world_clear(void) {             // the only fill-mode drawing, before anything else in the frame
    if (zworld) { zr[0].x0 = zr[0].y0 = 0; zr[0].x1 = SCRW; zr[0].y1 = SCRH; nzr = 1; } if (!nzr) return;
    rdpq_sync_pipe(); rdpq_set_color_image(display_get_zbuf()); rdpq_set_mode_fill(color_from_packed16(0xFFFC)); for (int i = 0; i < nzr; i++) rdpq_fill_rectangle(zr[i].x0 & ~3, zr[i].y0, (zr[i].x1+3) & ~3, zr[i].y1); nzr = 0; rdpq_sync_pipe(); rdpq_set_color_image(rdpq_get_attached());
    if (off & OFF_FILL) rdpq_set_scissor(80, 60, 240, 180);
}

// Switching between road and objects happens many times a frame: recorded once, because working it out costs the CPU more than doing it.
static rspq_block_t *to_road[2], *to_obj[2], *road_tex[3];
static void record_modes(void) {
    if (to_road[0]) return;
    const uint8_t *RT[3] = {tx_road0, tx_road1, tx_road2};
    for (int z = 0; z < 2; z++) {
        int zf = z ? T3D_FLAG_DEPTH : 0;
        rspq_block_begin(); rdpq_sync_pipe(); mode_solid(true, z); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED | T3D_FLAG_CULL_BACK | zf); to_road[z] = rspq_block_end();
        rspq_block_begin(); rdpq_sync_pipe(); mode_solid(false, z); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_CULL_BACK | zf); to_obj[z] = rspq_block_end();
    }
    for (int m = 0; m < 3; m++) {
        rspq_block_begin(); surface_t s = surface_make_linear((void *)RT[m], FMT_CI4, 64>>m, 64>>m); rdpq_sync_load(); rdpq_sync_tile(); pal(pal_road);
        rdpq_tex_upload(TILE0, &s, &(rdpq_texparms_t){ .s = {.repeats = REPEAT_INFINITE, .mirror = true, .scale_log = m}, .t = {.repeats = REPEAT_INFINITE, .scale_log = m} }); road_tex[m] = rspq_block_end();
    }
}
typedef struct { float d; int16_t type, i; int8_t k; } Item;       // k: an object that is still growing, in sixteenths of its size       // type 0 road, 1 object, 2 ghost
// Is a ball in the picture? Cheaper than asking about six planes: d is from the camera.
static V3 vf, vr, vu; static float tx, ty, kx, ky;
static inline bool seen(V3 d, float r) { float z = dot(d, vf); return z > -r && fabsf(dot(d, vr)) < z*tx+r*kx && fabsf(dot(d, vu)) < z*ty+r*ky; }
void world_draw(void) {
    V3 X = v3(1, 0, 0), Y = v3(0, 1, 0), Z = v3(0, 0, 1), f = norm(sub(cam.at, cam.pos)); float far = split ? mixf(120, 420, detail) : mixf(230, 620, detail), ls = split ? sv.side ? .8f : .6f : 1;        // half the picture: things look smaller
    if (!split) world_clear();
    sec(SEC_CLEAR);
    // sky: only the sides in view, nothing behind it is cleared first
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(false, false); rdpq_mode_end();
    t3d_fog_set_enabled(false); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    t3d_matrix_push(gfx_mat(X, Y, Z, cam.pos, 1));
    float fh = sqrtf(f.x*f.x+f.z*f.z), lim = fh > .9f && cam.up.y > .85f ? fm_cosf(fminf(PI, atanf(tanf(cam.fov*(PI/360))*asp)*1.12f+PI/SIDES+.06f)) : -2;
    for (int i = 0; i < SIDES; i++) { float a = (i+.5f)*2*PI/SIDES; if ((fm_sinf(a)*f.x+fm_cosf(a)*f.z) < lim*fh) continue; V3 d = v3(fm_sinf(a), 0, fm_cosf(a)); if (sphere_seen(add(mad(cam.pos, d, 300), v3(0, 140, 0)), 290)) { rspq_block_run(dome[i]); stat_tris += 14; } }
    V3 sd = norm(v3(th->sund[0], th->sund[1]*.55f, th->sund[2]));
    if (dot(sd, f) > .35f) {
        rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_persp(true); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_end();
        tex(tx_glow, 32, 32, FMT_I4, false); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED); rspq_block_run(sun);
    }
    sec(SEC_SKY);
    rdpq_set_fog_color(RGBA32(th->fog[0], th->fog[1], th->fog[2], 255)); t3d_fog_set_enabled(false);
    if (!(off & OFF_GROUND)) {
        t3d_matrix_set(gfx_mat(X, Y, Z, v3(floorf(cam.pos.x/16)*16, 0, floorf(cam.pos.z/16)*16), 1), true);
        rdpq_sync_pipe(); mode_solid(true, false); tex(tx_ground, 32, 32, FMT_CI4, true); pal(pal_gnd);
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED | T3D_FLAG_CULL_BACK); rspq_block_run(split ? ground2 : ground); stat_tris += split ? 32 : 50;
    }
    sec(SEC_GROUND);
    // everything in sight, farthest first. The chip starts on sky and ground meanwhile
    rspq_flush(); vf = f; vr = norm(cross(f, cam.up)); vu = cross(vr, f); ty = tanf(cam.fov*(PI/360)); tx = ty*asp; kx = sqrtf(1+tx*tx); ky = sqrtf(1+ty*ty);
    static Item it[MAXC+MAXP+2]; int n = 0; float pfar = far*(.5f+.15f*detail);
    static float key[MAXC]; for (int i = 0; i < nch; i++) { V3 d = sub(ch[i].c, cam.pos); key[i] = sqrtf(dot(d, d)); }
    for (int i = 0; i < ncross; i++) {              // of two crossing pieces the one on the camera's side comes later
        int u = cross_[i].up, l = cross_[i].lo; if (key[u] > far+60) continue; bool over = dot(cross_[i].n, cross_[i].n) > .5f ? dot(cross_[i].n, cam.pos) > cross_[i].d : dot(sub(cam.pos, ch[u].c), T.s[(ch[u].a+ch[u].b)/2].n) > 0;
        if (over && key[l] < key[u]+.03f) key[l] = key[u]+.03f; else if (!over && key[u] < key[l]+.03f) key[u] = key[l]+.03f;
    }
    for (int i = 0; i < nch; i++) {
        float q = key[i]; if (q > far+ch[i].r+60) continue;
        if (q < far+ch[i].r && seen(sub(ch[i].c, cam.pos), ch[i].r)) it[n++] = (Item){ q, 0, i };
        if (off & OFF_SCENE || !ch[i].np) continue;
        V3 pd = sub(ch[i].pc, cam.pos); float pl = far+ch[i].pr_; if (dot(pd, pd) > pl*pl || !seen(pd, ch[i].pr_)) continue;
        for (int k = ch[i].p0; k < ch[i].p0+ch[i].np; k++) {
            Prop *p = &pr[k]; V3 d = sub(p->c, cam.pos); if (p->kind == 3) d = mad(d, T.s[p->smp].r, ob_slide(&T.s[p->smp], world_step)); if (!seen(d, p->r)) continue;
            float e = sqrtf(dot(d, d)), lim = p->gate ? far*.95f : fminf(p->r*(46+58*detail)*ls, fminf(far*.9f, p->kind == 2 ? far*(.35f+.27f*detail) : pfar*clampf(p->r/9, 1, 1.25f))); if (e > lim) continue;      // too small to matter
            int grow = p->gate || p->kind ? 16 : 1+(int)((lim-e)/lim*56); if (grow > 16) grow = 16;       // nothing appears at full size: it grows over the next quarter of the way
            if (p->kind & 1) e = fminf(e, q-.02f); else if (p->kind == 2) e = q+.02f; else {
                if (dot(cam.pos, p->out[0]) >= p->edge[0]) e = fminf(e, key[p->own]-.01f); else e = fmaxf(e, key[p->own]+.01f);
                if (p->edge[1] && p->own && dot(cam.pos, p->out[1]) < p->edge[1]) e = fmaxf(e, key[p->own-1]+.01f);
                if (p->edge[2] && p->own < nch-1 && dot(cam.pos, p->out[2]) < p->edge[2]) e = fmaxf(e, key[p->own+1]+.01f);
            }        // its own piece of road: whichever is on the camera's side of the edge goes on top
            it[n++] = (Item){ e, 1, k, grow };
        }
    }
    for (int i = 0; i < ngq; i++) it[n++] = (Item){ len(sub(gq[i].p.p, cam.pos))-14, 2, i };
    for (int g = n > 40 ? 13 : 1; g; g = g == 13 ? 4 : g == 4 ? 1 : 0) for (int i = g; i < n; i++) { Item a = it[i]; int k = i; while (k >= g && it[k-g].d < a.d) { it[k] = it[k-g]; k -= g; } it[k] = a; }
    t3d_fog_set_range(far*.42f*WU, far*.97f*WU); T3DMat4FP *flat_ = gfx_mat(X, Y, Z, v3(0, 0, 0), 1); t3d_matrix_set(flat_, true);
    int mode = -1, last = -1, sw = 0, own = 0; T3DMat4FP *low[16] = {0}, *cur = flat_; sec(SEC_SCENE);
    for (int k = 0; k < n; k++) {
        const Item *a = &it[k];
        if (a->type == 0) {
            if (cur != flat_) t3d_matrix_set(cur = flat_, true);
            const Chunk *c = &ch[a->i]; float d = fmaxf(0, a->d-c->r); int m = d < 45 ? 0 : d < 130 ? 1 : 2, l = d < (15+25*detail)*ls ? 0 : d < (40+100*detail)*ls ? 1 : d < (80+120*detail)*ls || c->bent > d*.004f ? 2 : 3;      // 3 only if it cuts corners by less than a pixel
            if (l < 2) {             // straight road needs no more corners near by than far away
                float ok = .005f*fmaxf(d, 6); while (l < 2 && c->edge_*(float)((2<<l)*(2<<l))/(ROWS*ROWS) < ok) l++;
                if (l == 2 && dot(sub(cam.pos, c->c), T.s[(c->a+c->b)/2].n) < 0) l = 1;      // seen from below: the coarse one has no underside
            }
            if (mode != 0) { sw++; if (mode < 0 || mode == 2) t3d_fog_set_enabled(true); rspq_block_run(to_road[zworld]); }
            if (m != last) { last = m; rspq_block_run(road_tex[m]); }
            mode = 0; rspq_block_run(c->lod[l]); stat_tris += c->nt[l];
            if (c->spec) { rdpq_sync_pipe(); rspq_block_run(c->spec); stat_tris += 4; last = -1; }
        } else if (a->type == 1) {
            if (mode != 1) { if (mode < 0 || mode == 2) t3d_fog_set_enabled(true); rspq_block_run(to_obj[zworld]); mode = 1; }
            const Prop *p = &pr[a->i]; T3DMat4FP *want = flat_;
            if (p->kind == 3) { const Smp *s = &T.s[p->smp]; want = gfx_mat(X, Y, Z, mul(s->r, ob_slide(s, world_step)), 1); }
            else if (a->k < 16 && p->ground) { if (!low[a->k]) low[a->k] = gfx_mat(X, v3(0, a->k/16.f, 0), Z, v3(0, 0, 0), 1); want = low[a->k]; }        // out of the ground: one matrix per height, shared
            else if (a->k < 16 && own < 8) { own++; float s = a->k/16.f; want = gfx_mat(X, Y, Z, mul(p->c, 1-s), s); }                          // in the air: around its own middle
            if (want != cur) t3d_matrix_set(cur = want, true);
            rspq_block_run(p->b);
            stat_tris += pr[a->i].nq*2;
        } else { if (cur != flat_) t3d_matrix_set(cur = flat_, true); car_draw(&gq[a->i].p, gq[a->i].look, gq[a->i].a); mode = 2; }
    }
    extern int dbg_n, dbg_sw; dbg_n = n; dbg_sw = sw; ngq = 0; sec(SEC_TRACK); t3d_matrix_pop(1); sec(SEC_SCENE);
}
