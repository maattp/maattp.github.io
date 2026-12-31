// Sky, ground, road and scenery. Built once per track, then drawn from recorded command blocks.
#include "game.h"
#include <malloc.h>
#define P(...) {__VA_ARGS__}
const Theme THEMES[4] = {
  { P(30,110,214), P(104,176,240), P(196,224,240), P(120,160,176), P(92,140,120), P(74,128,52), P(116,176,76), P(66,68,76), P(120,122,130), P(255,255,255), P(236,44,48), P(250,250,250), P(120,124,140), P(255,250,235), {.45f,.75f,.35f}, 0xFFFBE0FF },      // meadow
  { P(60,44,110), P(214,96,90), P(255,180,110), P(150,82,86), P(116,60,74), P(168,96,58), P(212,140,86), P(78,62,66), P(136,112,108), P(255,240,214), P(255,150,30), P(80,40,90), P(140,104,110), P(255,206,160), {.7f,.36f,.5f}, 0xFFE8B0FF },               // desert at dusk
  { P(6,6,22), P(20,16,60), P(56,34,104), P(30,22,66), P(20,16,48), P(16,16,36), P(30,30,60), P(38,38,56), P(78,80,108), P(80,240,255), P(255,40,150), P(60,220,255), P(110,110,150), P(200,200,255), {-.4f,.8f,.3f}, 0xE8F0FFFF },                          // city at night
  { P(70,130,196), P(150,196,230), P(224,236,246), P(176,196,220), P(146,172,204), P(206,220,236), P(240,246,252), P(74,82,96), P(130,140,156), P(255,120,40), P(40,110,220), P(250,250,255), P(140,150,170), P(240,240,250), {-.5f,.6f,.5f}, 0xFFFFFFFF },          // snow
};
const Theme *th;
static uint16_t pal_road[16] __attribute__((aligned(16))), pal_gnd[16] __attribute__((aligned(16))), pal_boost[16] __attribute__((aligned(16))), pal_check[16] __attribute__((aligned(16)));

#define ROWS 8
#define MAXC 128
typedef struct { V3 c; float r; int a, b; bool special; rspq_block_t *lod[3], *spec, *scene; } Chunk;
static Chunk ch[MAXC]; static int nch;
#define SIDES 12
static rspq_block_t *dome[SIDES], *ground, *sun;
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
static void drop(rspq_block_t **b) { if (*b) { rspq_block_free(*b); *b = NULL; } }

// ---- road
static float shade(V3 n) { return .66f+.34f*fmaxf(0, n.x*th->sund[0]+n.y*th->sund[1]+n.z*th->sund[2]); }
static V3 wu(V3 p) { return mul(p, WU); }
enum { TL, TR, STL, STR, SBL, SBR, COLS };
#define SPECIAL(f) ((f) & (F_BOOST | F_CP | F_FIN))

static rspq_block_t *build_lod(Chunk *c, int step) {
    int row[ROWS+1], nr = 0;            // samples kept at this level of detail: always where the road changes
    for (int i = c->a; i <= c->b; i++) if (i == c->a || i == c->b || (i-c->a) % step == 0 || (T.s[i].fl & ~F_W) != (T.s[i-1].fl & ~F_W) || T.s[i].fl & F_GAP) row[nr++] = i;
    T3DVertPacked *v = get(nr*COLS*16); float s0 = floorf(T.s[c->a].s/16)*16; bool high = false;
    for (int j = 0; j < nr; j++) {
        const Smp *s = &T.s[row[j]]; int fl = s->fl | (row[j] ? T.s[row[j]-1].fl : 0); float k = shade(s->n), t = (s->s-s0)*4; if (s->p.y > 3) high = true;
        V3 l = mad(s->p, s->r, -s->hw), r = mad(s->p, s->r, s->hw); float wl = fl & F_WL ? .95f : .12f, wr = fl & F_WR ? .95f : .12f;
        uint32_t c0 = fl & F_ICE ? rgba(150*k, 225*k, 255*k, 255) : fl & F_MAG ? rgba(205*k, 120*k, 255*k, 255) : rgba(255*k, 255*k, 255*k, 255), cp = rgba(255*k, 255*k, 255*k, 255), cb = rgba(70*k, 70*k, 84*k, 255);
        int b = j*COLS;
        vert(v, b+TL, wu(l), 8, t, c0); vert(v, b+TR, wu(r), 120, t, c0);
        vert(v, b+STL, wu(mad(mad(l, s->n, wl), s->r, -.3f)), 0, t, cp); vert(v, b+STR, wu(mad(mad(r, s->n, wr), s->r, .3f)), 128, t, cp);
        vert(v, b+SBL, wu(mad(l, s->n, -1.1f)), -7, t, cb); vert(v, b+SBR, wu(mad(r, s->n, -1.1f)), 135, t, cb);
    }
    static const uint8_t strip[6][2] = { {TL, TR}, {STR, SBR}, {SBL, STL}, {TR, STR}, {STL, TL}, {SBR, SBL} };
    int16_t *ix = get(2*6*(nr*2+2)); int n = 0;
    for (int k = 0; k < (high && step < 4 ? 6 : 5); k++) {
        if (step == 4 && k > 2) break;
        bool open = false;
        for (int j = 0; j < nr-1; j++) {
            int f = T.s[row[j]].fl; if (f & F_GAP || (k == 0 && SPECIAL(f))) { open = false; continue; }
            if (!open) { ix[n] = (j*COLS+strip[k][0]) | (n ? 0x8000 : 0); n++; ix[n++] = j*COLS+strip[k][1]; open = true; }
            ix[n++] = (j+1)*COLS+strip[k][0]; ix[n++] = (j+1)*COLS+strip[k][1];
        }
    }
    rspq_block_begin();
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
static T3DVertPacked *qv; static int qn; static bool qfull(void) { return qn >= 34; }
static void quad(V3 a, V3 b, V3 c, V3 d, uint32_t ca, uint32_t cb, uint32_t cc, uint32_t cd) {       // two edges: a-b, then c-d
    if (qfull()) return; vert(qv, qn*4, wu(a), 0, 0, ca); vert(qv, qn*4+1, wu(b), 0, 0, cb); vert(qv, qn*4+2, wu(c), 0, 0, cc); vert(qv, qn*4+3, wu(d), 0, 0, cd); qn++;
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
    if (th == &THEMES[0]) { static const uint8_t g0[3] = {28,72,34}, g1[3] = {92,160,64}, tr[3] = {84,60,40}; cone(add(o, v3(0, 1.2f, 0)), 2.6f*s, 8*h, col(g0, .8f), col(g0, 1.2f), col(g1, 1)); if (k == 0) block(o, v3(.35f, 0, 0), v3(0, 1.6f, 0), v3(0, 0, .35f), col(tr, .7f), col(tr, 1), 0); }
    else if (th == &THEMES[1]) { static const uint8_t r0[3] = {120,58,44}, r1[3] = {226,140,88}; float w = (2+rnd()*5)*s; block(o, v3(w, 0, w*.2f), v3(rnd()*2, h*(k ? 5 : 16), 0), v3(-w*.2f, 0, w), col(r0, 1), col(r1, .9f), col(r1, 1.1f)); }
    else if (th == &THEMES[2]) {
        static const uint8_t n0[3][3] = {{255,60,170}, {60,210,255}, {255,190,60}}; float w = 5+rnd()*5; uint32_t lit = col(n0[k % 3], .75f), dark = rgba(20, 18, 44, 255);
        V3 X = v3(w, 0, 0), Z = v3(0, 0, w); h = (14+rnd()*40)*s; block(o, X, v3(0, h, 0), Z, dark, rgba(44, 38, 90, 255), lit); V3 a = mad(mad(o, rd, w*1.04f), v3(0, 1, 0), h*.72f), s2 = mul(v3(-rd.z, 0, rd.x), w), u = v3(0, 1.4f, 0); quad(add(a, s2), sub(a, s2), add(add(a, s2), u), add(sub(a, s2), u), lit, lit, lit, lit);
    } else { static const uint8_t g0[3] = {50,92,96}, w[3] = {244,250,255}; cone(add(o, v3(0, 1, 0)), 2.8f*s, 9*h, col(g0, .8f), col(g0, 1.1f), col(w, 1)); }
}
static rspq_block_t *build_scene(Chunk *c, int id) {
    qv = get(34*4*16); qn = 0; rs = id*7919+T.id*104729+17; for (int i = 0; i < 4; i++) rnd();
    for (int i = c->a; i < c->b; i++) {                                     // gates
        const Smp *s = &T.s[i]; int kind = i == T.fin ? 2 : i == T.start ? 1 : i > 0 && s->fl & F_CP ? 3 : 0; if (!kind) continue;
        uint32_t a = kind == 3 ? rgba(40, 190, 255, 255) : kind == 2 ? rgba(255, 50, 50, 255) : rgba(60, 220, 90, 255), w = rgba(250, 250, 250, 255); V3 up = s->n, fw = mul(s->t, .5f);
        for (int e = -1; e <= 1; e += 2) block(mad(mad(s->p, s->r, e*(s->hw+1)), up, -1), mul(s->r, .5f), mul(up, 8.6f), fw, w, a, 0);
        block(mad(s->p, up, 6.6f), mul(s->r, s->hw+1.6f), mul(up, 1.7f), mul(fw, 1.3f), a, a, w);
    }
    for (int i = c->a+2; i < c->b; i += 5) {                                // supports
        const Smp *s = &T.s[i]; if (s->p.y < 5 || s->n.y < .55f || s->fl & F_GAP) continue;
        bool under = false; for (int j = 0; j < T.n; j++) if (T.s[j].p.y < s->p.y-3) { float dx = T.s[j].p.x-s->p.x, dz = T.s[j].p.z-s->p.z; if (dx*dx+dz*dz < 110) { under = true; break; } }
        if (!under) { V3 h = norm(v3(s->t.x, 0, s->t.z)); block(v3(s->p.x, 0, s->p.z), v3(-h.z*.9f, 0, h.x*.9f), v3(0, s->p.y-1.2f, 0), mul(h, .9f), rgba(70, 72, 84, 255), rgba(170, 172, 184, 255), 0); }
    }
    float run = T.s[c->b].s-T.s[c->a].s; int want = lroundf(run/42*(th == &THEMES[2] ? 2 : th == &THEMES[1] ? 3 : 5)); if (T.s[c->a].n.y < .4f || T.s[c->b].n.y < .4f) want = 0;
    for (int k = 0; k < want*4 && want; k++) {
        const Smp *s = &T.s[c->a+(int)(rnd()*(c->b-c->a))]; float side = rnd() < .5f ? -1 : 1, d = s->hw+9+rnd()*rnd()*75; V3 h = norm(v3(s->t.z, 0, -s->t.x)), o = mad(s->p, h, side*d); o.y = 0;
        if (!clear_of_road(o, th == &THEMES[2] ? 17 : th == &THEMES[1] ? 10 : 6)) continue;
        V3 q = mul(h, -side); q = fabsf(q.x) > fabsf(q.z) ? v3(q.x > 0 ? 1 : -1, 0, 0) : v3(0, 0, q.z > 0 ? 1 : -1); scene_prop(o, .8f+rnd()*.6f, q); away = v3(0, 0, 0); want--;
    }
    if (!qn) return NULL;
    rspq_block_begin(); for (int i = 0; i < qn; i += 17) { int n = qn-i > 17 ? 17 : qn-i; t3d_vert_load(qv+i*2, 0, n*4); t3d_quad_draw_unindexed(0, n); } t3d_tri_sync(); return rspq_block_end();
}

// ---- sky and ground
static void build_sky(void) {
    static const float el[] = {-8, 0, 7, 24, 88}; float D = 420; uint32_t c[5] = { col(th->fog, 1), col(th->fog, 1), mix(th->fog, th->mid, .75f, 1), mix(th->mid, th->sky, .45f, 1), col(th->sky, 1) };
    float hill[SIDES*4+1]; rs = 99+T.id; for (int i = 0; i < SIDES*4; i++) hill[i] = 1+rnd()*rnd()*9*(i & 1 ? 1 : .35f); hill[SIDES*4] = hill[0];
    for (int i = 0; i < SIDES; i++) {
        T3DVertPacked *v = get(64*16); int n = 0; float a0 = i*2*PI/SIDES, a1 = (i+1)*2*PI/SIDES;
        for (int r = 0; r < 5; r++) for (int k = 0; k < 2; k++) { float a = k ? a1 : a0, e = el[r]*(PI/180); vert(v, n++, wu(v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D)), 0, 0, c[r]); }
        for (int k = 0; k < 4; k++) for (int q = 0; q < 4; q++) {                  // a range of hills, 4 quads a side
            float a = a0+(a1-a0)*(k+(q & 1))/4, e = (q & 2 ? hill[i*4+k+(q & 1)] : -.6f)*(PI/180); vert(v, n++, wu(v3(sinf(a)*D, tanf(e)*D, cosf(a)*D)), 0, 0, q & 2 ? mix(th->fog, th->hill, .85f, 1) : mix(th->fog, th->hill2, .5f, 1)); }
        int stars = 0;
        if (th == &THEMES[2]) for (; stars < 5; stars++) { float a = a0+(a1-a0)*rnd(), e = .16f+rnd()*.9f, z = .7f+rnd()*.7f; V3 o = v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D), x = v3(cosf(a)*z, 0, -sinf(a)*z), y = v3(0, z, 0); for (int q = 0; q < 4; q++) vert(v, n++, wu(add(o, add(mul(x, q & 1 ? 1 : -1), mul(y, q & 2 ? 1 : -1)))), 0, 0, 0xE0E8FFFF); }
        rspq_block_begin(); t3d_vert_load(v, 0, n);
        for (int r = 0; r < 4; r++) { int a = r*2; t3d_tri_draw(a, a+1, a+2); t3d_tri_draw(a+2, a+1, a+3); }
        t3d_quad_draw_unindexed(10, 4+stars); t3d_tri_sync(); dome[i] = rspq_block_end();
    }
    // the ground moves with the camera, so its haze can be painted on
    static const float g[6] = {-480, -144, -32, 32, 144, 480}; T3DVertPacked *v = get(36*16); int16_t *ix = get(2*5*16+16); int n = 0;
    for (int j = 0; j < 6; j++) for (int i = 0; i < 6; i++) { float d = sqrtf(g[i]*g[i]+g[j]*g[j]); vert(v, j*6+i, wu(v3(g[i], 0, g[j])), g[i]*2, g[j]*2, 0xFFFFFF00 | (int)(255*(1-smooth((d-40)/430)))); }
    rspq_block_begin(); t3d_vert_load(v, 0, 36);
    for (int j = 0; j < 5; j++) { int m = n; for (int i = 0; i < 6; i++) { ix[n++] = j*6+i; ix[n++] = (j+1)*6+i; } t3d_indexbuffer_convert(ix+m, 12); t3d_tri_draw_strip(ix+m, 12); n = (n+3) & ~3; }
    t3d_tri_sync(); ground = rspq_block_end();
    V3 s = norm(v3(th->sund[0], th->sund[1]*.55f, th->sund[2])), x = norm(cross(s, v3(0, 1, 0))), y = cross(x, s); v = get(8*16);
    for (int q = 0; q < 8; q++) { float z = q < 4 ? 95 : 30; vert(v, q, wu(add(mul(s, D), add(mul(x, q & 1 ? z : -z), mul(y, q & 2 ? z : -z)))), q & 1 ? 32 : 0, q & 2 ? 0 : 32, q < 4 ? (th->sunc & 0xFFFFFF00) | 150 : 0xFFFFFFFF); }
    rspq_block_begin(); t3d_vert_load(v, 0, 8); t3d_quad_draw_unindexed(0, 2); t3d_tri_sync(); sun = rspq_block_end();
}

void world_load(int track) {
    if (T.n && T.id == track && nch) return;
    rspq_wait(); for (int i = 0; i < nch; i++) { for (int l = 0; l < 3; l++) drop(&ch[i].lod[l]); drop(&ch[i].spec); drop(&ch[i].scene); } for (int i = 0; i < SIDES; i++) drop(&dome[i]); drop(&ground); drop(&sun);
    for (int i = 0; i < npool; i++) free_uncached(pool[i]);
    npool = ar_left = nch = 0; track_build(track); th = &THEMES[TRACKS[track].theme];
    uint16_t *p = pal_road; const uint8_t dash[3] = {235,235,235};
    #define ONE(i, c) p[i] = color_to_packed16(RGBA32((c)[0], (c)[1], (c)[2], 255))
    ONE(0, th->panel); ONE(1, th->panel); ONE(2, th->panel2); ONE(3, th->panel2); for (int i = 4; i < 7; i++) ONE(i, th->line); ramp(p+7, th->tar0, th->tar1, 8); ONE(15, th == &THEMES[2] ? th->line : dash);
    ramp(pal_gnd, th->gnd0, th->gnd1, 16); ramp(pal_boost, (uint8_t[]){130, 24, 0}, (uint8_t[]){255, 214, 30}, 16); ramp(pal_check, (uint8_t[]){14, 14, 18}, (uint8_t[]){255, 255, 255}, 16);
    for (int i = 0; i < T.n-1; i += ROWS) {
        assertf(nch < MAXC, "chunks"); Chunk *c = &ch[nch]; c->a = i; c->b = i+ROWS < T.n-1 ? i+ROWS : T.n-1; V3 lo = T.s[i].p, hi = lo;
        for (int j = i; j <= c->b; j++) { V3 q = T.s[j].p; lo = v3(fminf(lo.x, q.x), fminf(lo.y, q.y), fminf(lo.z, q.z)); hi = v3(fmaxf(hi.x, q.x), fmaxf(hi.y, q.y), fmaxf(hi.z, q.z)); }
        c->c = lerp3(lo, hi, .5f); c->r = len(sub(hi, lo))*.5f+10; for (int l = 0; l < 3; l++) c->lod[l] = build_lod(c, 1<<l); c->spec = build_special(c); c->scene = build_scene(c, nch); nch++;
    }
    build_sky(); rspq_flush();
}

static void mode_solid(bool textured, bool z) {     // no reads from the frame buffer: fog is a blend with a fixed colour
    rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(textured); rdpq_mode_filter(textured ? FILTER_BILINEAR : FILTER_POINT); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(z, z);
    if (textured) rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1))); else rdpq_mode_combiner(RDPQ_COMBINER_SHADE);
    rdpq_mode_tlut(textured ? TLUT_RGBA16 : TLUT_NONE); rdpq_mode_blender(RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA))); rdpq_mode_end();
}

void world_draw(void) {
    V3 X = v3(1, 0, 0), Y = v3(0, 1, 0), Z = v3(0, 0, 1), f = norm(sub(cam.at, cam.pos)); float far = mixf(230, 620, detail);
    t3d_screen_clear_depth();                                   // the only fill-mode drawing, before anything else in the frame
    sec(SEC_CLEAR);
    // sky: only the sides in view, nothing behind it is cleared first
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(false, false); rdpq_mode_end();
    t3d_fog_set_enabled(false); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT);
    t3d_matrix_push(gfx_mat(X, Y, Z, cam.pos, 1));
    float fh = sqrtf(f.x*f.x+f.z*f.z), lim = fh > .9f && cam.up.y > .85f ? fm_cosf(fminf(PI, atanf(tanf(cam.fov*(PI/360))*SCRW/SCRH/HX)*1.12f+PI/SIDES+.06f)) : -2;
    for (int i = 0; i < SIDES; i++) { float a = (i+.5f)*2*PI/SIDES; if ((fm_sinf(a)*f.x+fm_cosf(a)*f.z) < lim*fh) continue; V3 d = v3(fm_sinf(a), 0, fm_cosf(a)); if (sphere_seen(add(mad(cam.pos, d, 300), v3(0, 140, 0)), 290)) { rspq_block_run(dome[i]); stat_tris += 16; } }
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
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED | T3D_FLAG_CULL_BACK); rspq_block_run(ground); stat_tris += 50;
    }
    sec(SEC_GROUND);
    // road, near to far so that hidden pixels stop at the depth test
    static struct { Chunk *c; float d; } vis[MAXC]; int nv = 0;
    for (int i = 0; i < nch; i++) {
        V3 d = sub(ch[i].c, cam.pos); float q = dot(d, d), lim = far+ch[i].r; if (q > lim*lim || !sphere_seen(ch[i].c, ch[i].r)) continue;
        q = fmaxf(0, sqrtf(q)-ch[i].r); int k = nv++; while (k > 0 && vis[k-1].d > q) { vis[k] = vis[k-1]; k--; } vis[k].c = &ch[i]; vis[k].d = q;
    }
    t3d_fog_set_enabled(true); t3d_fog_set_range(far*.42f*WU, far*.97f*WU);
    t3d_matrix_set(gfx_mat(X, Y, Z, v3(0, 0, 0), 1), true);
    rdpq_sync_pipe(); mode_solid(true, true); pal(pal_road);
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK);
    static const uint8_t *RT[3]; RT[0] = tx_road0; RT[1] = tx_road1; RT[2] = tx_road2; int last = -1;
    for (int i = 0; i < nv; i++) {
        int m = vis[i].d < 45 ? 0 : vis[i].d < 130 ? 1 : 2, l = vis[i].d < 15+25*detail ? 0 : vis[i].d < 40+100*detail ? 1 : 2;
        if (m != last) {
            last = m; surface_t s = surface_make_linear((void *)RT[m], FMT_CI4, 64>>m, 64>>m); rdpq_sync_load(); rdpq_sync_tile();
            rdpq_tex_upload(TILE0, &s, &(rdpq_texparms_t){ .s = {.repeats = REPEAT_INFINITE, .mirror = true, .scale_log = m}, .t = {.repeats = REPEAT_INFINITE, .scale_log = m} });
        }
        rspq_block_run(vis[i].c->lod[l]); stat_tris += (vis[i].c->b-vis[i].c->a)*10>>l;
    }
    for (int i = 0; i < nv; i++) if (vis[i].c->spec) { rdpq_sync_pipe(); rspq_block_run(vis[i].c->spec); stat_tris += 4; }
    sec(SEC_TRACK);
    if (!(off & OFF_SCENE)) {
        rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_persp(false); rdpq_mode_filter(FILTER_POINT); rdpq_mode_end();
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK);
        for (int i = 0; i < nv; i++) if (vis[i].c->scene && vis[i].d < far*(.35f+.35f*detail)) { rspq_block_run(vis[i].c->scene); stat_tris += 30; }
    }
    t3d_matrix_pop(1); sec(SEC_SCENE);
}
