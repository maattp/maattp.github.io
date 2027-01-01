// Sky, ground, road and scenery. Built once per track or arena, then drawn from recorded command blocks with the depth buffer.
#include "game.h"
#include <malloc.h>
#define P(...) {__VA_ARGS__}
const Theme THEMES[8] = {       // sky top, sky middle, haze, far hills, nearer hills, tint of the scenery, kart light around, kart light from the sun, where the sun is, its glow, drift of the ground, how far the haze lets you see
  { P(40,120,224), P(110,186,246), P(200,230,246), P(120,170,190), P(92,150,120), P(255,255,255), P(150,152,166), P(150,140,120), {.45f,.75f,.35f}, 0xFFFBE0FF, 0, 1 },           // farm
  { P(20,110,214), P(90,196,240), P(206,240,246), P(90,170,180), P(60,150,140), P(255,255,255), P(158,156,160), P(150,140,118), {-.4f,.8f,.3f}, 0xFFFBE0FF, 1.2f, 1 },             // beach
  { P(56,104,190), P(214,170,140), P(250,212,164), P(200,126,96), P(170,92,70), P(255,246,236), P(156,136,130), P(168,140,104), {.6f,.5f,-.5f}, 0xFFE8B0FF, 0, 1 },                // canyon
  { P(14,10,44), P(44,26,100), P(92,52,150), P(50,34,100), P(34,24,76), P(255,250,255), P(170,160,200), P(110,110,150), {-.4f,.8f,.3f}, 0xE8E0FFFF, 0, .85f },                     // city at night
  { P(70,136,206), P(156,204,236), P(228,240,250), P(178,202,226), P(146,178,210), P(246,250,255), P(160,166,184), P(130,128,126), {-.5f,.6f,.5f}, 0xFFFFFFFF, 0, .9f },             // snow
  { P(70,150,170), P(170,214,180), P(206,226,178), P(96,140,110), P(60,110,80), P(250,255,240), P(144,152,138), P(150,146,108), {.5f,.7f,-.4f}, 0xFFF8C8FF, .7f, .85f },            // jungle
  { P(40,16,26), P(150,44,26), P(238,118,48), P(94,34,30), P(60,22,24), P(255,236,226), P(170,134,126), P(150,110,86), {.4f,.55f,.6f}, 0xFFA050FF, .8f, .85f },                      // volcano
  { P(50,70,190), P(150,140,240), P(246,206,240), P(226,206,246), P(206,190,246), P(255,255,255), P(166,160,184), P(140,130,130), {-.3f,.7f,-.5f}, 0xFFF0FFFF, 1.5f, 1.15f },        // above the clouds
};
const Theme *th = THEMES; int theme_id;
typedef struct { const uint8_t *l[3]; const uint16_t *p; } Tx;
#define T3(n, i) {{n##i##_0, n##i##_1, n##i##_2}, n##i##_p}
#define T2(n, i) {{n##i##_0, n##i##_1, n##i##_1}, n##i##_p}
#define T1(n, i) {{n##i##_0, n##i##_0, n##i##_0}, n##i##_p}
static const Tx ROAD[8] = {T3(tx_road,0), T3(tx_road,1), T3(tx_road,2), T3(tx_road,3), T3(tx_road,4), T3(tx_road,5), T3(tx_road,6), T3(tx_road,7)}, VERGE[8] = {T2(tx_verge,0), T2(tx_verge,1), T2(tx_verge,2), T2(tx_verge,3), T2(tx_verge,4), T2(tx_verge,5), T2(tx_verge,6), T2(tx_verge,7)},
    WALL[8] = {T2(tx_wall,0), T2(tx_wall,1), T2(tx_wall,2), T2(tx_wall,3), T2(tx_wall,4), T2(tx_wall,5), T2(tx_wall,6), T2(tx_wall,7)}, CLIFF[8] = {T2(tx_cliff,0), T2(tx_cliff,1), T2(tx_cliff,2), T2(tx_cliff,3), T2(tx_cliff,4), T2(tx_cliff,5), T2(tx_cliff,6), T2(tx_cliff,7)},
    GROUND[8] = {T1(tx_ground,0), T1(tx_ground,1), T1(tx_ground,2), T1(tx_ground,3), T1(tx_ground,4), T1(tx_ground,5), T1(tx_ground,6), T1(tx_ground,7)}, FLOOR[3] = {T1(tx_floor,0), T1(tx_floor,1), T1(tx_floor,2)};

static const uint8_t RC[8][6] = {{124, 84, 46, 176, 128, 74}, {120, 86, 54, 196, 158, 104}, {96, 60, 34, 150, 98, 56}, {60, 30, 110, 170, 60, 190}, {170, 190, 220, 236, 244, 255}, {84, 88, 70, 140, 144, 110}, {70, 66, 72, 130, 120, 120}, {90, 90, 90, 160, 160, 160}};          // ramps and gates of the short cuts
const uint32_t VEIL[8][2] = {{0x6FA030FF, 0xE8C850FF}, {0x4C9A40FF, 0xC8D860FF}, {0xB07840FF, 0xE0B070FF}, {0xFF40B0FF, 0x40E0FFFF}, {0xFFFFFFFF, 0xC0E4FFFF}, {0x3C8C3CFF, 0x90D050FF}, {0x606070FF, 0xFFA040FF}, {0, 0}};          // what hangs before the short cuts: corn, tarpaulin, snow, vines, steam
enum { M_ROAD, M_VERGE, M_WALL, M_CLIFF, M_SOLID, M_PROPS, M_SPEC, M_N };         // drawn in this order, one texture each
#define ROWS 8
#define MAXC 90
// The world is kept in pieces: a few strips that share corners, or a bag of loose quads. Each knows the planes of its triangles, so that the CPU, which
// has time to spare, can leave out everything that faces away before the graphics chip has to look at it.
typedef struct { V3 n; float d; } Plane;
#define NST 5
typedef struct Piece { struct Piece *next; V3 c; float r; T3DVertPacked *v; Plane *pl; uint8_t *np; int16_t *ix[NST]; uint8_t ni[NST], nt[NST], ns; int16_t nv; } Piece;      // ns 0: loose quads; np: how many planes per strip or quad
typedef struct { V3 c, pc; float r, pr, vr; Piece *b[M_N][3], *more, *post, *veil, *ring[2]; V3 rp[2]; rspq_block_t *spec; int nspec; bool big; } Chunk;          // big: a ramp or a ring, to be seen from afar with any number of players
static Chunk ch[MAXC]; static int nch;
#define SIDES 12
static rspq_block_t *dome[4][SIDES], *cloud[SIDES], *ground, *ground2, *sun; static rspq_block_t *tx_up[M_N][3], *tx_ground; static rspq_block_t *mo_tex, *mo_shade, *mo_decal, *tx_pad, *tx_chk;
static void *pool[24]; static int npool; static uint8_t *ar; static int ar_left;
static void *get(int n) {               // vertex and index memory, freed all together
    n = (n+15) & ~15; if (n > ar_left) { assertf(npool < 24, "world memory"); ar = pool[npool++] = malloc_uncached_aligned(16, ar_left = 65536); assertf(ar, "no memory"); }
    void *p = ar; ar += n; ar_left -= n; return p;
}
static void *cpool[12]; static int ncp; static uint8_t *ca; static int ca_left;
static void *keep(int n) {              // the same for what only the CPU reads
    n = (n+7) & ~7; if (n > ca_left) { assertf(ncp < 12, "plane memory"); ca = cpool[ncp++] = malloc(ca_left = 65536); assertf(ca, "no memory"); } void *p = ca; ca += n; ca_left -= n; return p;
}
static uint32_t rs; static float rn(void) { rs = rs*1664525+1013904223; return (rs>>8)/16777216.f; }
static uint32_t col(const uint8_t c[3], float k) { return rgba(c[0]*k, c[1]*k, c[2]*k, 255); }
static uint32_t mix(const uint8_t a[3], const uint8_t b[3], float t, float k) { return rgba(mixf(a[0], b[0], t)*k, mixf(a[1], b[1], t)*k, mixf(a[2], b[2], t)*k, 255); }
static V3 wu(V3 p) { return mul(p, WU); }

void ci4_tex(const uint8_t *px, int w, int h, const uint16_t *pal, int log, bool mirror) {
    rdpq_sync_load(); rdpq_sync_tile(); surface_t s = surface_make_linear((void *)px, FMT_CI4, w, h); rdpq_tex_upload(TILE0, &s, &(rdpq_texparms_t){ .s = {.repeats = REPEAT_INFINITE, .mirror = mirror, .scale_log = log}, .t = {.repeats = REPEAT_INFINITE, .scale_log = log} }); rdpq_tex_upload_tlut((uint16_t *)pal, 0, 16);
}
void i4_tex(const uint8_t *px) { rdpq_sync_load(); rdpq_sync_tile(); surface_t s = surface_make_linear((void *)px, FMT_I4, 32, 32); rdpq_tex_upload(TILE0, &s, NULL); }
#define HAZE RDPQ_BLENDER((IN_RGB, SHADE_ALPHA, FOG_RGB, INV_MUX_ALPHA))         // a blend with a fixed colour: rdpq's own fog would take a second cycle
void mode_tex(bool z, bool decal) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(z, z && !decal); if (decal) rdpq_mode_zmode(ZMODE_DECAL);
    rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,SHADE,0), (0,0,0,1))); rdpq_mode_tlut(TLUT_RGBA16); rdpq_mode_blender(HAZE); rdpq_mode_end(); t3d_state_set_drawflags(FL_PLAIN | T3D_FLAG_TEXTURED | T3D_FLAG_CULL_BACK | (z ? T3D_FLAG_DEPTH : 0));
}
void mode_shade(bool z) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(z, z); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_blender(HAZE); rdpq_mode_end(); t3d_state_set_drawflags(FL_PLAIN | T3D_FLAG_CULL_BACK | (z ? T3D_FLAG_DEPTH : 0));
}
void mode_blend(bool z, bool tx) {
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(tx); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_antialias(AA_NONE); rdpq_mode_zbuf(z, false); if (tx) rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); else rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_end();
    t3d_fog_set_enabled(false); t3d_state_set_drawflags(FL_PLAIN | (tx ? T3D_FLAG_TEXTURED : 0) | (z ? T3D_FLAG_DEPTH : 0));
}

// ---- strips: rows of corners, drawn between pairs of columns
typedef struct { T3DVertPacked *v; int rows, cols; } Grid;
static T3DVertPacked gb[40] __attribute__((aligned(16)));
static void grid_begin(Grid *g, int rows, int cols) { g->rows = rows; g->cols = cols; g->v = gb; assertf(rows*cols <= 80, "grid"); }
static const int16_t *corner(const T3DVertPacked *v, int i) { return i & 1 ? v[i>>1].posB : v[i>>1].posA; }
static V3 at_(const T3DVertPacked *v, int i) { const int16_t *p = corner(v, i); return v3(p[0], p[1], p[2]); }
static void corner_copy(T3DVertPacked *d, int j, const T3DVertPacked *s, int i) {
    s += i>>1; d += j>>1; const int16_t *p = i & 1 ? s->posB : s->posA, *t = i & 1 ? s->stB : s->stA; int16_t *q = j & 1 ? d->posB : d->posA, *u = j & 1 ? d->stB : d->stA; uint32_t c = i & 1 ? s->rgbaB : s->rgbaA;
    q[0] = p[0]; q[1] = p[1]; q[2] = p[2]; u[0] = t[0]; u[1] = t[1]; if (j & 1) { d->normB = 0; d->rgbaB = c; } else { d->normA = 0; d->rgbaA = c; }
}
static int plane(Plane *o, int n, V3 a, V3 b, V3 c) {       // adds one if it is not the same as the last
    V3 m = cross(sub(b, a), sub(c, a)); float l = len(m); if (l < .5f) return n; m = mul(m, 1/l); float d = dot(m, a)/WU; if (n && dot(o[n-1].n, m) > .9999f && fabsf(o[n-1].d-d) < .02f) return n; o[n] = (Plane){ m, d }; return n+1;
}
static void piece_ball(Piece *p) { V3 lo = at_(p->v, 0), hi = lo; for (int i = 1; i < p->nv; i++) { V3 q = at_(p->v, i); lo = v3(fminf(lo.x, q.x), fminf(lo.y, q.y), fminf(lo.z, q.z)); hi = v3(fmaxf(hi.x, q.x), fmaxf(hi.y, q.y), fmaxf(hi.z, q.z)); } p->c = mul(lerp3(lo, hi, .5f), 1/WU); p->r = len(sub(hi, lo))*.5f/WU+.1f; }
typedef struct { uint8_t l, r; const bool *skip; } Strip;      // between two columns, l on the left seen from the side that shows; rows to leave out
static void pieces(Piece **to, const Grid *g, int ns, const Strip *st) {       // neighbours that share a column belong in one call
    for (int lo = 0; lo < g->rows-1;) {
        int hi = lo+4 < g->rows-2 ? lo+4 : g->rows-1, a = 99, b = -1; for (int k = 0; k < ns; k++) for (int j = lo; j < hi; j++) if (!st[k].skip || !st[k].skip[j]) { if (j < a) a = j; if (j+1 > b) b = j+1; }
        lo = hi; if (b < 0) continue;
        Plane tmp[16]; uint8_t map[10]; int nc = 0; memset(map, 255, sizeof map); for (int k = 0; k < ns; k++) { if (map[st[k].l] == 255) map[st[k].l] = nc++; if (map[st[k].r] == 255) map[st[k].r] = nc++; }
        Piece *p = keep(sizeof *p); memset(p, 0, sizeof *p); p->nv = (b-a+1)*nc; p->v = get(((p->nv+1)/2)*32); p->np = keep(ns); for (int j = a; j <= b; j++) for (int q = 0; q < g->cols; q++) if (map[q] != 255) corner_copy(p->v, (j-a)*nc+map[q], g->v, j*g->cols+q); if (p->nv & 1) corner_copy(p->v, p->nv, p->v, p->nv-1);
        Plane all[16*NST]; int np = 0;
        for (int k = 0; k < ns; k++) {
            int16_t *ix = get((b-a+1)*8+16); int n = 0, nt = 0, m = 0; bool open = false; int l = map[st[k].l], r = map[st[k].r];
            for (int j = a; j < b; j++) { if (st[k].skip && st[k].skip[j]) { open = false; continue; } int i = (j-a)*nc; if (!open) { ix[n] = (i+l) | (n ? 0x8000 : 0); n++; ix[n++] = i+r; open = true; } ix[n++] = i+nc+l; ix[n++] = i+nc+r; nt += 2; V3 A = at_(p->v, i+l), B = at_(p->v, i+r), C_ = at_(p->v, i+nc+l), D = at_(p->v, i+nc+r); m = plane(tmp, m, A, B, C_); m = plane(tmp, m, B, D, C_); }
            if (!n || !m) continue; t3d_indexbuffer_convert(ix, n); p->ix[p->ns] = ix; p->ni[p->ns] = n; p->nt[p->ns] = nt; p->np[p->ns++] = m; memcpy(all+np, tmp, m*sizeof(Plane)); np += m;
        }
        if (!p->ns) continue; p->pl = keep(np*sizeof(Plane)); memcpy(p->pl, all, np*sizeof(Plane)); piece_ball(p); p->next = *to; *to = p;
    }
}
#define PIECES(m, ...) do { const Strip st_[] = {__VA_ARGS__}; pieces(&c->b[m][lod], &g, sizeof st_/sizeof *st_, st_); } while (0)
static void soup(Piece **to, const T3DVertPacked *v, int n) {         // loose quads, in the order of the way they face: those that show then lie together
    if (!n) return; static int16_t od[200]; static float key[200]; static Plane tmp[400]; assertf(n <= 200, "soup"); Piece *p = keep(sizeof *p); memset(p, 0, sizeof *p); p->nv = n*4; p->v = get(n*64); p->np = keep(n); int np = 0;
    for (int i = 0; i < n; i++) { V3 a = at_(v, i*4), b = at_(v, i*4+1), d = at_(v, i*4+2), e = at_(v, i*4+3), m = add(cross(sub(b, a), sub(d, a)), cross(sub(d, e), sub(b, e))); m = norm(m); key[i] = fabsf(m.y) > .8f ? (m.y > 0 ? 9 : 10) : atan2f(m.x, m.z); int k = i; while (k && key[od[k-1]] > key[i]) { od[k] = od[k-1]; k--; } od[k] = i; }
    for (int i = 0; i < n; i++) { int q = od[i]*4; for (int k = 0; k < 4; k++) corner_copy(p->v, i*4+k, v, q+k); V3 a = at_(v, q), b = at_(v, q+1), d = at_(v, q+2), e = at_(v, q+3); int m = plane(tmp+np, 0, a, b, d); m = plane(tmp+np, m, e, d, b); p->np[i] = m; np += m; }
    p->pl = keep(np*sizeof(Plane)+8); memcpy(p->pl, tmp, np*sizeof(Plane)); piece_ball(p); p->next = *to; *to = p;
}

static void soup_split(Piece **to, const T3DVertPacked *v, int n) {      // in four by where they are, so that half a block can be off the picture
    static T3DVertPacked q[2*160]; V3 lo = at_(v, 0), hi = lo; for (int i = 0; i < n*4; i++) { V3 p = at_(v, i); lo = v3(fminf(lo.x, p.x), 0, fminf(lo.z, p.z)); hi = v3(fmaxf(hi.x, p.x), 0, fmaxf(hi.z, p.z)); }
    for (int k = 0; k < 4; k++) { int m = 0; for (int i = 0; i < n; i++) { V3 c = mul(add(at_(v, i*4), at_(v, i*4+3)), .5f); if ((c.x > (lo.x+hi.x)/2)+2*(c.z > (lo.z+hi.z)/2) == k) memcpy(q+2*m++, v+i*2, 64); } soup(to, q, m); }
}

// ---- free quads in plain colours, for scenery
#define MAXQ 120
static T3DVertPacked qb[MAXQ*2] __attribute__((aligned(16))); static int qn; static V3 qlo, qhi;
static void quad(V3 a, V3 b, V3 c, V3 d, uint32_t ca, uint32_t cb, uint32_t cc, uint32_t cd) {       // two edges: a-b at the bottom left to right, then c-d above it
    if (qn >= MAXQ) return; V3 p[4] = {a, b, c, d}; uint32_t k[4] = {ca, cb, cc, cd};
    for (int i = 0; i < 4; i++) { if (!qn && !i) qlo = qhi = a; qlo = v3(fminf(qlo.x, p[i].x), fminf(qlo.y, p[i].y), fminf(qlo.z, p[i].z)); qhi = v3(fmaxf(qhi.x, p[i].x), fmaxf(qhi.y, p[i].y), fmaxf(qhi.z, p[i].z)); vert(qb, qn*4+i, wu(p[i]), 0, 0, k[i]); }
    qn++;
}
static int quads_end(Piece **to) { int n = qn; soup(to, qb, n); qn = 0; return n; }
static uint32_t dim(uint32_t c, float k) { return rgba((c>>24)*k, (c>>16 & 255)*k, (c>>8 & 255)*k, c & 255); }
static void block(V3 o, V3 x, V3 y, V3 z, uint32_t lo, uint32_t hi, uint32_t top) {        // o: middle of the base; half extents x, z; full height y
    V3 e[4] = { sub(sub(o, x), z), sub(add(o, x), z), add(add(o, x), z), add(sub(o, x), z) };
    for (int i = 0; i < 4; i++) { V3 a = e[(i+1) & 3], b = e[i]; float k = i & 1 ? .74f : i ? .9f : 1; uint32_t l = dim(lo, k), h = dim(hi, k); quad(a, b, add(a, y), add(b, y), l, l, h, h); }
    if (top) quad(add(e[3], y), add(e[2], y), add(e[0], y), add(e[1], y), top, top, top, top);
}
static void spike(V3 o, float r, float h, int n, uint32_t lo, uint32_t lo2, uint32_t hi) {      // a point up (or down, h < 0), two sides to a quad
    V3 t = add(o, v3(0, h, 0)); for (int i = 0; i < n; i += 2) { V3 q[3]; for (int k = 0; k < 3; k++) { float a = (i+k+.5f)*2*PI/n; q[k] = add(o, v3(cosf(a)*r, 0, sinf(a)*r)); } uint32_t x = i & 2 ? lo2 : lo, y = i & 2 ? lo : lo2; if (h > 0) quad(q[2], q[1], t, q[0], x, y, hi, x); else quad(q[0], q[1], t, q[2], x, y, hi, x); }
}
static void cone(V3 o, float r, float h, uint32_t lo, uint32_t lo2, uint32_t hi) { spike(o, r*1.35f, h, 4, lo, lo2, hi); }
static bool far_;               // building the coarse copy, for a distance
static void drum(V3 o, float r0, float r1, float h, int n, uint32_t lo, uint32_t hi, uint32_t top) {
    if (far_) n = n > 6 ? 6 : 4; if (r1 < .25f) { spike(o, r0, h, n & ~1, lo, dim(lo, .85f), hi); return; }
    for (int i = 0; i < n; i++) { float a = i*2*PI/n, b = (i+1)*2*PI/n, k = .8f+.2f*cosf(a-1); V3 p = add(o, v3(cosf(a)*r0, 0, sinf(a)*r0)), q = add(o, v3(cosf(b)*r0, 0, sinf(b)*r0)), s = add(o, v3(cosf(a)*r1, h, sinf(a)*r1)), t = add(o, v3(cosf(b)*r1, h, sinf(b)*r1)); quad(q, p, t, s, dim(lo, k), dim(lo, k), dim(hi, k), dim(hi, k)); if (top && !(i & 1)) { float c = (i+2)*2*PI/n; V3 m = add(o, v3(0, h, 0)); quad(t, s, add(o, v3(cosf(c)*r1, h, sinf(c)*r1)), m, top, top, top, top); } }
}

// ---- what stands beside each road
static uint32_t C(int r, int g, int b) { return rgba(r, g, b, 255); }
static void palm(V3 o, float h) { V3 b = add(o, v3(rn()*2-1, h, rn()*2-1)); uint32_t t0 = C(130, 92, 60), t1 = C(190, 146, 96); quad(add(o, v3(.35f, 0, 0)), add(o, v3(-.35f, 0, 0)), add(b, v3(.2f, 0, 0)), add(b, v3(-.2f, 0, 0)), t0, t0, t1, t1); quad(add(o, v3(-.35f, 0, 0)), add(o, v3(.35f, 0, 0)), add(b, v3(-.2f, 0, 0)), add(b, v3(.2f, 0, 0)), t0, t0, t1, t1); if (!far_) { quad(add(o, v3(0, 0, .35f)), add(o, v3(0, 0, -.35f)), add(b, v3(0, 0, .2f)), add(b, v3(0, 0, -.2f)), t0, t0, t1, t1); quad(add(o, v3(0, 0, -.35f)), add(o, v3(0, 0, .35f)), add(b, v3(0, 0, -.2f)), add(b, v3(0, 0, .2f)), t0, t0, t1, t1); }
    for (int i = 0; i < 5; i++) { float a = i*2*PI/5+h; V3 d = v3(cosf(a), 0, sinf(a)), s = v3(-d.z*.8f, 0, d.x*.8f), m = add(mad(b, d, 1.9f), v3(0, .5f, 0)), e = add(mad(b, d, 3.6f), v3(0, -1.1f, 0)); uint32_t g0 = C(60, 160, 60), g1 = C(30, 110, 50); quad(add(m, s), b, e, sub(m, s), g0, g0, g1, g0); if (!far_) quad(b, add(m, s), sub(m, s), e, g1, g1, g1, g1); } }
static void stem(V3 o, float r, float h, uint32_t lo, uint32_t hi) { spike(add(o, v3(0, -.1f, 0)), r*1.7f, h*1.6f, 4, lo, hi, hi); }
static void tree(V3 o, float s) { uint32_t tr = C(104, 74, 48), a = C(44, 110, 44), b = C(84, 164, 62), c = C(150, 214, 92); stem(o, .42f*s, 2*s, dim(tr, .7f), tr);
    if (far_) { spike(add(o, v3(0, 2.6f*s, 0)), 2.7f*s, 3.6f*s, 4, b, dim(b, .85f), c); spike(add(o, v3(0, 2.6f*s, 0)), 2.7f*s, -1.2f*s, 4, b, dim(b, .8f), a); return; } drum(add(o, v3(0, 1.6f*s, 0)), 1.5f*s, 2.5f*s, 1.8f*s, 6, a, b, 0); spike(add(o, v3(0, 3.4f*s, 0)), 2.5f*s, 2.7f*s, 6, b, dim(b, .88f), c); }
static void pine(V3 o, float s, bool snow) { uint32_t a = C(36, 86, 74), b = C(58, 120, 96), w = snow ? C(244, 250, 255) : C(110, 160, 100); stem(o, .3f*s, 1.5f*s, C(80, 56, 44), C(100, 72, 54)); if (far_) { cone(add(o, v3(0, 1.2f*s, 0)), 2.2f*s, 5.8f*s, a, b, w); return; } cone(add(o, v3(0, 1.2f*s, 0)), 2.3f*s, 4.2f*s, a, b, w); cone(add(o, v3(0, 3.4f*s, 0)), 1.6f*s, 3.6f*s, a, b, w); }
static void tower(V3 o, float w, float d, float h, V3 rd) { static const uint8_t n[4][3] = {{255,60,170}, {60,210,255}, {255,190,60}, {130,255,160}}; uint32_t k = rs>>20 & 3, lit = col(n[k], .95f), lo = C(44, 38, 84), hi = C(74, 64, 130); V3 X = v3(w, 0, 0), Z = v3(0, 0, d); block(o, X, v3(0, h, 0), Z, lo, hi, C(90, 80, 150));
    V3 s = v3(-rd.z, 0, rd.x); float e = fabsf(rd.x) > .5f ? w : d, f = fabsf(rd.x) > .5f ? d : w; for (int i = 0; i < 3; i++) { float y = h*(.3f+.2f*i); V3 a = mad(mad(o, rd, e+.15f), v3(0, 1, 0), y); uint32_t c = i == 1 ? lit : C(255, 224, 150); quad(mad(a, s, f*.8f), mad(a, s, -f*.8f), add(mad(a, s, f*.8f), v3(0, 1.6f, 0)), add(mad(a, s, -f*.8f), v3(0, 1.6f, 0)), c, c, c, c); } }
static bool clear_of_road(V3 p, float r) { for (int q = 0; q < T.nrib; q++) for (int i = 0; i < T.r[q].n; i += 2) { const Smp *s = &T.r[q].s[i]; float dx = s->p.x-p.x, dz = s->p.z-p.z, d = r+s->hw+fmaxf(s->sl, s->sr); if (dx*dx+dz*dz < d*d) return false; } return true; }
static void house(V3 o, V3 x, V3 z, float h, float roof, uint32_t w0, uint32_t w1, uint32_t r0, uint32_t r1) {       // x, z: half extents; the roof's ridge runs along z
    block(o, x, v3(0, h, 0), z, w0, w1, 0); V3 a = add(o, v3(0, h, 0)), X = mul(x, 1.16f), Z = mul(z, 1.1f), t = v3(0, roof, 0);
    for (int e = -1; e <= 1; e += 2) { V3 p = mad(a, X, e); uint32_t c0 = e < 0 ? dim(r0, .8f) : r0, c1 = e < 0 ? dim(r1, .8f) : r1; quad(mad(p, Z, e), mad(p, Z, -e), add(mad(a, Z, e), t), add(mad(a, Z, -e), t), c0, c0, c1, c1); V3 g = mad(a, z, e); quad(mad(g, x, -e), mad(g, x, e), add(g, t), add(g, t), w0, w0, w1, w1); }
}
static void pane(V3 o, V3 s, V3 rd, float w, float h, uint32_t c) { if (far_) return; V3 a = mad(o, rd, .12f), y = v3(0, h, 0); quad(mad(a, s, w), mad(a, s, -w), add(mad(a, s, w), y), add(mad(a, s, -w), y), c, c, c, c); }      // a door or a window, facing the road
static float hide;        // how high the land stands between the road and what scene_prop puts down
static void cow(V3 o, V3 f, uint32_t c) { V3 s = v3(-f.z, 0, f.x), y = v3(0, 1, 0); block(mad(o, y, .8f), mul(f, 1.15f), v3(0, 1, 0), mul(s, .5f), c, c, c); block(add(mad(o, f, 1.45f), v3(0, 1.3f, 0)), mul(f, .4f), v3(0, .7f, 0), mul(s, .32f), dim(c, .9f), c, c); if (far_) return; for (int e = -1; e <= 1; e += 2) { V3 l = mad(o, f, e*.8f); uint32_t d = dim(c, .6f); quad(mad(l, s, .45f), mad(l, s, -.45f), add(mad(l, s, .45f), y), add(mad(l, s, -.45f), y), d, d, d, d); quad(mad(l, s, -.45f), mad(l, s, .45f), add(mad(l, s, -.45f), y), add(mad(l, s, .45f), y), d, d, d, d);
        V3 b = add(mad(mad(o, s, e*.53f), f, -.3f*e), v3(0, 1.1f, 0)), g = mul(f, e > 0 ? .4f : -.4f); uint32_t k = C(40, 36, 40); quad(sub(b, g), add(b, g), add(sub(b, g), v3(0, .6f, 0)), add(add(b, g), v3(0, .6f, 0)), k, k, k, k); quad(add(b, g), sub(b, g), add(add(b, g), v3(0, .6f, 0)), add(sub(b, g), v3(0, .6f, 0)), k, k, k, k); } }
static void farm(V3 o, V3 rd, int k, float z) {
    V3 s = v3(-rd.z, 0, rd.x); uint32_t W = C(250, 246, 236), D = C(70, 50, 44); if ((k == 3 || k == 4) && hide > 2) k = 0;          // nobody sees a cow behind the corn
    if (k < 3) tree(o, z*1.3f);
    else if (k == 3) { cow(o, rn() < .5f ? s : mul(s, -1), W); cow(add(o, add(mul(s, 4), mul(rd, 2))), rd, C(200, 140, 90)); }
    else if (k == 4) { uint32_t a = C(206, 160, 66), b = C(248, 214, 110), c = C(255, 234, 150); block(o, mul(s, 2), v3(0, 1.5f, 0), mul(rd, 1), a, b, c); block(add(o, v3(0, 1.5f, 0)), mul(s, 1.1f), v3(0, 1.4f, 0), mul(rd, .9f), a, b, c); }
    else if (k == 5) { house(o, mul(rd, 3.2f), mul(s, 4), 3.4f, 2.6f, C(226, 214, 190), W, C(70, 96, 130), C(110, 144, 180)); V3 f = mad(o, rd, 3.2f); pane(f, s, rd, .6f, 2.2f, D); for (int e = -1; e <= 1; e += 2) pane(add(mad(f, s, e*2.3f), v3(0, 1.3f, 0)), s, rd, .6f, 1.1f, C(90, 150, 190)); tree(add(o, mul(s, 7)), z); }
    else { house(o, mul(s, 4.2f), mul(rd, 5.5f), 4.4f, 3.4f, C(168, 40, 36), C(214, 62, 50), C(92, 86, 94), C(136, 130, 138)); V3 f = mad(o, rd, 5.5f); pane(f, s, rd, 1.8f, 3.2f, W); pane(mad(f, rd, .1f), s, rd, 1.5f, 2.9f, C(120, 30, 30)); pane(add(f, v3(0, 4.6f, 0)), s, rd, .6f, 1, W); V3 q = add(o, mul(s, 7)); drum(q, 1.9f, 1.9f, 9, 6, C(176, 180, 190), C(226, 230, 236), 0); drum(add(q, v3(0, 9, 0)), 2, .1f, 1.6f, 6, C(190, 60, 50), C(230, 90, 70), 0); }
}
static void scene_prop(V3 o, V3 rd) {          // rd: towards the road, along the nearer axis
    float z = .8f+rn()*.6f; int k = (int)(rn()*8); V3 s = v3(-rd.z, 0, rd.x);
    switch (theme_id) {
        case 0: farm(o, rd, k, z); break;
        case 1: if (k < 4) palm(o, 5+z*2); else if (k < 6) { static const uint8_t H[3][3] = {{255,150,120}, {120,220,210}, {255,220,120}}; const uint8_t *h = H[(int)(z*97) % 3]; house(o, mul(rd, 2.4f), mul(s, 3), 2.8f, 2, col(h, .8f), col(h, 1), C(176, 130, 76), C(226, 184, 116)); V3 f = mad(o, rd, 2.4f); pane(f, s, rd, .6f, 1.9f, C(90, 60, 50)); pane(add(mad(f, s, 1.8f), v3(0, 1, 0)), s, rd, .6f, .9f, C(255, 250, 230)); palm(add(o, mul(s, 5)), 6); } else if (k == 6) { drum(o, .15f, .15f, 2.6f, 4, C(240, 240, 240), C(255, 255, 255), 0); cone(add(o, v3(0, 2.1f, 0)), 1.9f, 1.1f, C(255, 90, 90), C(255, 240, 240), C(255, 255, 255)); } else block(o, v3(1.6f*z, 0, .4f), v3(.3f, 1.5f, 0), v3(-.4f, 0, 1.2f*z), C(140, 130, 120), C(180, 170, 156), C(200, 192, 176)); break;
        case 2: if (k < 5 && hide > 5) break; if (k < 3) { uint32_t g = C(60, 130, 70), h = C(110, 180, 96); block(o, v3(.45f, 0, 0), v3(0, 4*z, 0), v3(0, 0, .45f), g, h, h); block(add(mad(o, s, 1.1f), v3(0, 1.6f, 0)), v3(.3f, 0, 0), v3(0, 1.6f, 0), v3(0, 0, .3f), g, h, h); block(add(mad(o, s, .7f), v3(0, 1.5f, 0)), mul(s, .5f), v3(0, .5f, 0), mul(rd, .28f), g, h, h); } else { float w = 3+rn()*5, h = k < 5 ? 3+rn()*3 : 12+rn()*14; drum(o, w*1.25f, w, h*.6f, 6, C(166, 84, 56), C(206, 116, 76), 0); drum(add(o, v3(0, h*.6f, 0)), w, w*.82f, h*.4f, 6, C(226, 150, 104), C(236, 170, 120), C(244, 190, 140)); } break;
        case 3: tower(o, 4+rn()*4, 4+rn()*4, 10+rn()*rn()*46, rd); break;
        case 4: if (k < 6) pine(o, z*1.25f, true); else drum(o, 2.6f*z, 1.2f*z, 2*z, 6, C(150, 180, 214), C(226, 240, 252), C(250, 252, 255)); break;
        case 5: if (k < 5) { tree(o, z*1.7f); } else if (k == 5) palm(o, 7*z); else { uint32_t a = C(112, 110, 88), b = C(168, 164, 128); block(o, v3(1.3f*z, 0, 0), v3(0, 3.6f*z, 0), v3(0, 0, 1.3f*z), a, b, C(110, 160, 80)); block(add(mad(o, rd, 1.35f*z), v3(0, 1.1f*z, 0)), mul(s, .8f*z), v3(0, .5f*z, 0), mul(rd, .1f), C(50, 46, 36), C(50, 46, 36), 0); for (int e = -1; e <= 1; e += 2) block(add(mad(mad(o, rd, 1.35f*z), s, e*.6f*z), v3(0, 2.2f*z, 0)), mul(s, .3f*z), v3(0, .5f*z, 0), mul(rd, .1f), C(255, 220, 90), C(255, 220, 90), 0); } break;
        case 6: if (k < 5) cone(o, 2+rn()*3, 5+rn()*9, C(40, 28, 34), C(78, 54, 54), k < 2 ? C(255, 130, 40) : C(130, 96, 90)); else { drum(o, 1.5f, 1.2f, 9*z, 6, C(80, 76, 90), C(120, 114, 124), C(255, 150, 50)); drum(add(o, v3(0, 6*z, 0)), 1.45f, 1.4f, 1, 6, C(250, 190, 30), C(250, 190, 30), 0); } break;
        default: { static const uint8_t cr[4][3] = {{255,170,220}, {170,210,255}, {255,236,160}, {190,255,214}}; if (o.y < 0) o.y = 4+rn()*24; const uint8_t *q = cr[k & 3]; if (k < 2) { drum(add(o, v3(0, -10, 0)), 2.6f*z, 2.1f*z, 18+6*z, 6, C(206, 206, 240), C(255, 250, 255), 0); V3 t = add(o, v3(0, 8+6*z, 0)); drum(t, 2.1f*z, 2.8f*z, 1.4f, 6, C(236, 230, 250), C(255, 255, 255), 0); drum(add(t, v3(0, 1.4f, 0)), 2.8f*z, .1f, 6*z, 6, col(q, .8f), col(q, 1), 0); for (int e = 0; e < 2; e++) pane(add(mad(o, rd, 2.2f*z), v3(0, 2+5*e, 0)), s, rd, .5f, 1.4f, C(255, 224, 130)); } else if (k < 5) { drum(o, .4f*z, 2.2f*z, 1.6f*z, 6, col(q, .75f), col(q, 1), 0); drum(add(o, v3(0, 1.6f*z, 0)), 2.2f*z, .1f, 2.6f*z, 6, col(q, 1), C(255, 255, 255), 0); } else { drum(o, 3.5f*z, 4.5f*z, 1.2f*z, 6, C(226, 226, 250), C(250, 250, 255), 0); drum(add(o, v3(0, 1.2f*z, 0)), 4.5f*z, 2.4f*z, 1.5f*z, 6, C(250, 250, 255), C(255, 255, 255), C(255, 255, 255)); } } break;
    }
}
static void landmark(V3 o, V3 rd) {            // one big thing per track, near the road
    V3 s = v3(-rd.z, 0, rd.x);
    switch (theme_id) {
        case 0: drum(o, 4, 2.6f, 13, 8, C(236, 226, 206), C(255, 250, 236), 0); drum(add(o, v3(0, 13, 0)), 3, .2f, 3.6f, 8, C(190, 60, 50), C(230, 90, 70), 0); { V3 h = add(mad(o, rd, 3.4f), v3(0, 12, 0)); for (int i = 0; i < 4; i++) { float a = .5f+i*PI/2; V3 d = add(mul(s, cosf(a)), v3(0, sinf(a), 0)), p = add(mul(s, -sinf(a)), v3(0, cosf(a), 0)); V3 e = mad(h, d, 9); quad(mad(h, p, .3f), mad(h, p, -1.1f), mad(e, p, .3f), mad(e, p, -1.4f), C(255, 255, 255), C(255, 255, 255), C(230, 80, 70), C(230, 80, 70)); quad(mad(h, p, -1.1f), mad(h, p, .3f), mad(e, p, -1.4f), mad(e, p, .3f), C(255, 255, 255), C(255, 255, 255), C(230, 80, 70), C(230, 80, 70)); } } break;
        case 1: for (int i = 0; i < 4; i++) drum(add(o, v3(0, i*5.f, 0)), 3.4f-i*.35f, 3.05f-i*.35f, 5, 8, i & 1 ? C(250, 250, 250) : C(226, 60, 56), i & 1 ? C(255, 255, 255) : C(240, 76, 66), 0); drum(add(o, v3(0, 20, 0)), 2.6f, 2.6f, .6f, 8, C(60, 64, 80), C(80, 84, 100), C(90, 94, 110)); drum(add(o, v3(0, 20.6f, 0)), 1.4f, 1.4f, 2.4f, 6, C(255, 244, 160), C(255, 250, 200), 0); drum(add(o, v3(0, 23, 0)), 2, .1f, 1.8f, 6, C(226, 60, 56), C(240, 90, 80), 0); break;
        case 2: for (int e = -1; e <= 1; e += 2) { V3 b = mad(o, s, e*11.f); drum(b, 5, 3.6f, 14, 6, C(166, 84, 56), C(206, 116, 76), 0); } block(add(o, v3(0, 13, 0)), mul(s, 15), v3(0, 4.5f, 0), mul(rd, 3.4f), C(206, 116, 76), C(236, 170, 120), C(244, 190, 140)); break;
        case 3: { V3 h = add(o, v3(0, 17, 0)); for (int e = -1; e <= 1; e += 2) quad(mad(o, s, e*7.f+.6f), mad(o, s, e*7.f-.6f), mad(h, s, .6f), mad(h, s, -.6f), C(90, 80, 150), C(90, 80, 150), C(150, 140, 220), C(150, 140, 220)); for (int i = 0; i < 12; i++) { float a = i*PI/6, b = a+PI/6; static const uint8_t n[4][3] = {{255,60,170}, {60,210,255}, {255,190,60}, {130,255,160}}; V3 p = add(mul(s, cosf(a)), v3(0, sinf(a), 0)), q = add(mul(s, cosf(b)), v3(0, sinf(b), 0)); uint32_t c = col(n[i & 3], 1); quad(mad(h, q, 12.5f), mad(h, p, 12.5f), mad(h, q, 14), mad(h, p, 14), c, c, c, c); quad(mad(h, p, 12.5f), mad(h, q, 12.5f), mad(h, p, 14), mad(h, q, 14), c, c, c, c); V3 g = mad(h, p, 13.6f); g.y -= 2.4f; block(g, mul(s, 1.1f), v3(0, 1.8f, 0), mul(rd, 1.1f), c, C(255, 255, 255), c); } } break;
        case 4: for (int e = -1; e <= 1; e += 2) { V3 b = mad(o, s, e*8.f); drum(b, 3.2f, 2.8f, 15, 8, C(140, 190, 236), C(206, 232, 252), 0); drum(add(b, v3(0, 15, 0)), 3.8f, .1f, 7, 8, C(90, 140, 220), C(230, 244, 255), 0); } block(o, mul(s, 6), v3(0, 9, 0), mul(rd, 2), C(150, 200, 240), C(220, 240, 255), C(240, 250, 255)); block(mad(o, rd, 2.05f), mul(s, 1.8f), v3(0, 4.5f, 0), mul(rd, .1f), C(50, 80, 140), C(60, 96, 160), 0); break;
        case 5: for (int i = 0; i < 5; i++) { float w = 15-i*2.7f; block(add(o, v3(0, i*3.6f, 0)), v3(w, 0, 0), v3(0, 3.6f, 0), v3(0, 0, w), C(116, 114, 90), C(176, 172, 134), C(128, 164, 90)); } block(mad(o, rd, 13), mul(s, 2.2f), v3(0, 15, 0), mul(rd, 4), C(150, 146, 112), C(206, 200, 160), C(206, 200, 160)); break;
        case 6: drum(o, 26, 9, 34, 9, C(44, 30, 36), C(110, 70, 62), 0); drum(add(o, v3(0, 33, 0)), 9.6f, 8, 1.5f, 9, C(255, 120, 30), C(255, 220, 90), C(255, 200, 70)); break;
        default: o.y = 10; block(o, v3(7, 0, 0), v3(0, 9, 0), v3(0, 0, 7), C(226, 206, 250), C(255, 250, 255), C(255, 255, 255)); for (int i = 0; i < 4; i++) { V3 b = add(o, v3(i & 1 ? 7 : -7, 0, i & 2 ? 7 : -7)); drum(b, 2.6f, 2.4f, 14, 6, C(246, 226, 255), C(255, 255, 255), 0); drum(add(b, v3(0, 14, 0)), 3.2f, .1f, 6, 6, C(255, 130, 190), C(255, 200, 230), 0); } drum(add(o, v3(0, 9, 0)), 3.4f, 3, 12, 8, C(246, 226, 255), C(255, 255, 255), 0); drum(add(o, v3(0, 21, 0)), 4, .1f, 8, 8, C(110, 160, 255), C(210, 230, 255), 0); break;
    }
}

// ---- chunks of road
static float shade(V3 n) { return .7f+.32f*fmaxf(0, n.x*th->sund[0]+n.y*th->sund[1]+n.z*th->sund[2]); }
static bool inside(int rib, V3 p) {             // does this point lie on another road?
    for (int q = 0; q < T.nrib; q++) { if (q == rib) continue; const Rib *r = &T.r[q]; for (int i = 0; i < r->n; i++) { const Smp *s = &r->s[i]; if (s->fl & F_GAP) continue; V3 d = sub(p, s->p); if (fabsf(d.y) > 2.5f || d.x*d.x+d.z*d.z > 400) continue; float a = dot(d, s->t), l = dot(d, s->r); if (a >= -.5f && a < s[1].s-s->s+.5f && l > -s->hw-s->sl-.1f && l < s->hw+s->sr+.1f) return true; } }
    return false;
}
static bool on_tarmac(int rib, V3 p) {        // of the main road, for a side road
    const Rib *r = &T.r[0]; if (rib) for (int i = 0; i < r->n; i++) { const Smp *s = &r->s[i]; V3 d = sub(p, s->p); if (s->fl & F_GAP || fabsf(d.y) > 1.5f || d.x*d.x+d.z*d.z > 400) continue; float a = dot(d, s->t); if (a >= -.5f && a < s[1].s-s->s+.5f && fabsf(dot(d, s->r)) < s->hw) return true; } return false;
}
static uint8_t dip[2][MAXS+1], in_a[NRIB][MAXS+1], in_l[NRIB][MAXS+1], in_r[NRIB][MAXS+1], in_c[NRIB][MAXS+1];
// Land: what rises from the edge of the road on both sides, so that a track runs through a place and not across a plain. Along each side three lines are kept: the
// edge, a top w metres out and h up, and where it is back on the ground at b. Corn is a wall with a flat top, a canyon is steep and high, a hill is wide and low.
typedef struct { float w, h, b, o, c; uint8_t on, rock; } Land;          // o: gap to the edge; c: how yellow (corn); rock: cliff texture, or that of the verge
static Land ld[NRIB][2][MAXS+1];
static int lean;          // 0 one player, 1 two, 2 three or four. Tall walls next to the camera have to be cut up by the graphics chip, in every view
static float hash_(int a, int b, int c) { uint32_t x = a*73856093u^b*19349663u^c*83492791u; x ^= x>>13; x *= 0x5bd1e995; x ^= x>>15; return (x & 0xFFFF)/65536.f; }
#define STEEP(L) ((L)->on && (L)->w < 3.2f && (L)->h > 3.5f)
static void land_plan(int rib) {
    const Rib *R_ = &T.r[rib]; int n = R_->n, id = T.id*7+rib; if (theme_id == 7) return;
    int far_i = 0; for (int i = 0; i < T.r[0].n; i++) if (T.r[0].s[i].p.x > T.r[0].s[far_i].p.x) far_i = i; int out = T.r[0].s[far_i].r.x > 0;       // which side looks away from the middle of the track
    for (int e = 0; e < 2; e++) {
        Land *l = ld[rib][e]; for (int i = 0; i <= n; i++) {
            const Smp *s = &R_->s[i]; float k = hash_(id, e, i/12), v = .5f+.3f*sinf(s->s*.043f+e*2+id)+.2f*sinf(s->s*.13f+e+id); Land q = { .rock = 1 };
            switch (theme_id) {
                case 0: if (k < .45f) q = (Land){ .25f, 3.1f, 20, .7f, 1, 0, 1 }; else q = (Land){ 9+4*v, 2.5f+5.5f*v, 28, 0, 0, 0, 0 }; break;
                case 1: if (e != out) q = (Land){ 2, 5+8*v, 15, 0, 0, 0, 1 }; else q = (Land){ 7, k < .4f ? 2.6f : 0, 15, 0, 0, 0, 0 }; break;
                case 2: q = k < .14f ? (Land){ 2.5f, 4, 14, 0, 0, 0, 1 } : (Land){ 1.8f, 9+10*v, 16, 0, 0, 0, 1 }; break;
                case 3: q = (Land){ .1f, 8+floorf(hash_(id, e, i/ROWS)*3)*4, 9, .35f, 0, 0, 1 }; if (hash_(id+5, e, i/ROWS) < .13f) q.h = 0; break;
                case 4: if (k < .45f) q = (Land){ 2.2f, 7+8*v, 15, 0, 0, 0, 1 }; else q = (Land){ 7, 3+3.5f*v, 20, 0, 0, 0, 0 }; break;
                case 5: if (k < .72f) q = (Land){ 2.6f, 5+7*v, 15, 0, 0, 0, 1 }; else q = (Land){ 7, 3, 18, 0, 0, 0, 0 }; break;
                default: q = (Land){ 2.6f, k < .2f ? 0 : 5+9*v, 14, 0, 0, 0, 1 }; break;
            }
            if (s->fl & (e ? F_CLR : F_CLL) && !q.rock) q = (Land){ 1.8f, 10+4*v, 15, 0, 0, 0, 1 }; if (rib && theme_id != 3) q.h *= .75f; q.on = !(s->fl & (F_BRIDGE | F_MAG | F_TUN | F_GAP)) && s->n.y > .8f && !(e ? in_r : in_l)[rib][i]; l[i] = q;
        }
        if (theme_id != 3) for (int pass = 0; pass < 2; pass++) { static Land t[MAXS+1]; memcpy(t, l, sizeof(Land)*(n+1)); for (int i = 0; i <= n; i++) { float w = 0, h = 0, b = 0, o = 0, c = 0; for (int d = -1; d <= 1; d++) { int k = i+d; if (R_->loop) k = (k+n) % n; else k = k < 0 ? 0 : k > n ? n : k; w += t[k].w; h += t[k].h; b += t[k].b; o += t[k].o; c += t[k].c; } l[i].w = w/3; l[i].h = h/3; l[i].b = b/3; l[i].o = o/3; l[i].c = c/3; } }
        for (int i = 0; i <= n; i++) {          // room for other roads; lower where karts come flying in; and down to nothing at the ends
            const Smp *s = &R_->s[i]; V3 h = mul(norm(v3(s->r.x, 0, s->r.z)), e ? 1 : -1), b = mad(s->p, s->r, e ? s->hw+s->sr : -s->hw-s->sl); float room = 99; if (!(i & 15)) snd_update();
            for (int q = 0; q < T.nrib; q++) for (int k = 0; k <= T.r[q].n; k++) { int g = abs(k-i); if (T.r[q].loop && g > T.r[q].n/2) g = T.r[q].n-g; if (q == rib && g < 12) continue; const Smp *o = &T.r[q].s[k]; V3 d = sub(o->p, b); if (d.x*d.x+d.z*d.z > 1600 || d.y > l[i].h+2) continue;
                float w = dot(d, h), al = dot(d, s->t); if (w > -o->hw && fabsf(al) < 4) room = fminf(room, w-o->hw-fmaxf(o->sl, o->sr)-1); }
            if (theme_id == 3) { if (room < 5) l[i].on = 0; if (rib) for (int d = 0; d < 6; d++) if (i-d >= 0 && R_->s[i-d].fl & F_GAP) l[i].on = 0; } else { if (room < 2.5f) l[i].on = 0; l[i].w = fminf(l[i].w, fmaxf(.5f, room-1.5f)); l[i].h = fminf(l[i].h, 1.5f+room*.9f); } l[i].b = fminf(l[i].b, fmaxf(2, room));
            int gap = 99, end = 99; for (int d = -16; d <= 16; d++) { int k = i+d; if (R_->loop) k = (k+n) % n; else if (k < 0 || k > n) continue; if (R_->s[k].fl & F_GAP && abs(d) < gap) gap = abs(d); if (!l[k].on && abs(d) < end && abs(d) < 5) end = abs(d); } if (gap < 15) l[i].h = fminf(l[i].h, 1+gap*.8f);
            if (lean) { static const float CAP[2][2] = {{9, 11}, {5.5f, 7}}; l[i].h = fminf(l[i].h, CAP[lean-1][theme_id == 3]); } if (theme_id != 3) { if (l[i].h > 5) l[i].h *= .9f+.2f*hash_(id, e, i*3+1); } if (l[i].h < .9f) l[i].on = 0;
        }
        if (theme_id != 3) { static uint8_t on[MAXS+1]; for (int i = 0; i <= n; i++) on[i] = l[i].on; for (int i = 0; i <= n; i++) { int end = 4; for (int d = -3; d <= 3; d++) { int k = i+d; if (R_->loop) k = (k+n) % n; else if (k < 0 || k > n) continue; if (!on[k] && abs(d) < end) end = abs(d); } if (end < 4) l[i].h *= end*.28f; } }
        if (R_->loop) l[n] = l[0];
    }
}
static float land_y(int rib, int i, int e, float w) {        // how high the ground is w metres from the edge of the road
    const Smp *s = &T.r[rib].s[i]; const Land *l = &ld[rib][e][i]; float y = s->p.y-.3f; if (!l->on) { float sk = 2+s->p.y*.55f; return s->fl & (F_BRIDGE | F_MAG | F_GAP | F_TUN) || w > sk ? -.5f : fmaxf(-.5f, s->p.y*(1-w/sk)-.8f); }
    w -= l->o; return w < l->w ? y+l->h*fmaxf(0, w)/fmaxf(.1f, l->w) : w > l->b ? -.6f : l->c > .5f ? y+l->h*(1-(w-l->w)/(l->b-l->w)) : mixf(y+l->h, -.6f, (w-l->w)/(l->b-l->w))-.3f;
}
static void chunk_lod(Chunk *c, int rib, int a, int b, int lod) {
    const Rib *R_ = &T.r[rib]; const Land *LD0 = ld[rib][0], *LD1 = ld[rib][1]; int row[ROWS+1], nr = 0, step = 1<<lod; float foot = -.6f;
    for (int i = a; i <= b; i++) if (i == a || i == b || (i-a) % step == 0 || (i > a && ((R_->s[i].fl ^ R_->s[i-1].fl) & (F_GAP | F_W | F_TUN | F_CL | F_BRIDGE | F_MAG))) || in_l[rib][i] != in_l[rib][i-1] || in_r[rib][i] != in_r[rib][i-1] || (i && (LD0[i].on != LD0[i-1].on || LD1[i].on != LD1[i-1].on || LD0[i].rock != LD0[i-1].rock || LD1[i].rock != LD1[i-1].rock)) || (!rib && i && (dip[0][i] != dip[0][i-1] || dip[1][i] != dip[1][i-1]))) row[nr++] = i;
    bool gap[ROWS+1], gapr[ROWS+1], nowl[ROWS+1], nowr[ROWS+1], nob[ROWS+1], ncl[ROWS+1], ncr[ROWS+1], nkl[ROWS+1], nkr[ROWS+1], ntun[ROWS+1], nsl[ROWS+1], nsr[ROWS+1], nvl[ROWS+1], nvr[ROWS+1]; bool anyw = false, anyc = false, anyt = false, anyb = false;
    for (int j = 0; j < nr; j++) {
        int i = row[j], f = R_->s[i].fl; gap[j] = f & F_GAP || (rib && in_c[rib][i] && in_c[rib][i+1 <= R_->n ? i+1 : i]); bool G = gap[j]; gapr[j] = f & F_GAP || (in_a[rib][i] == 3 && in_a[rib][i+1 <= R_->n ? i+1 : i] == 3);
        int q = row[j < nr-1 ? j+1 : j]; bool L0 = LD0[i].on && LD0[q].on, L1 = LD1[i].on && LD1[q].on; ncl[j] = G || !L0 || !LD0[i].rock; ncr[j] = G || !L1 || !LD1[i].rock; nkl[j] = G || !L0 || LD0[i].rock; nkr[j] = G || !L1 || LD1[i].rock;
        nowl[j] = G || !(f & F_WL) || f & F_TUN || in_l[rib][i] || in_l[rib][q] || (theme_id != 3 && L0 && STEEP(&LD0[i]) && STEEP(&LD0[q])); nowr[j] = G || !(f & F_WR) || f & F_TUN || in_r[rib][i] || in_r[rib][q] || (theme_id != 3 && L1 && STEEP(&LD1[i]) && STEEP(&LD1[q])); nob[j] = G || !(f & (F_BRIDGE | F_MAG)); ntun[j] = G || !(f & F_TUN);
        nvl[j] = G || R_->s[i].sl < .3f; nvr[j] = G || R_->s[i].sr < .3f; nsl[j] = G || L0 || (lod && !nowl[j]) || f & (F_BRIDGE | F_MAG | F_TUN); nsr[j] = G || L1 || (lod && !nowr[j]) || f & (F_BRIDGE | F_MAG | F_TUN);
        if (j < nr-1) { anyw |= !nowl[j] || !nowr[j]; anyc |= L0 || L1; anyt |= !ntun[j]; anyb |= !nob[j]; }
    }
    Grid g; float s0 = floorf(R_->s[a].s/16)*16;
    #define EACH for (int j = 0; j < nr; j++) { const Smp *s = &R_->s[row[j]]; float k = shade(s->n), t = (s->s-s0)*4, sink = rib && (in_l[rib][row[j]] || in_r[rib][row[j]] || in_c[rib][row[j]]) ? -.09f : 0, el = s->hw+s->sl, er = s->hw+s->sr; (void)t; (void)k; (void)el; (void)er; bool tun = !ntun[j] || (j && !ntun[j-1]); if (tun) k *= row[j] & 2 ? .95f : .62f; int b_ = j*g.cols; V3 p0 = mad(s->p, s->n, sink);
    #define AT(l, h) wu(mad(mad(p0, s->r, l), s->n, h))
    grid_begin(&g, nr, 2); EACH int f = s->fl | (row[j] ? R_->s[row[j]-1].fl : 0); uint32_t q = f & F_MAG ? rgba(190*k, 150*k, 255*k, 255) : f & F_ICE ? rgba(150*k, 220*k, 255*k, 255) : f & F_MUD ? rgba(170*k, 130*k, 90*k, 255) : rgba(255*k, 255*k, 255*k, 255); uint8_t A = in_a[rib][row[j]]; bool path = rib && s->s < R_->cut+2; if (path) { static const uint8_t PT[8][3] = {{170, 140, 84}, {225, 205, 165}, {225, 215, 205}, {130, 110, 170}, {225, 235, 250}, {150, 165, 120}, {175, 140, 125}, {255, 255, 255}}; const uint8_t *m = PT[theme_id]; q = rgba(m[0]*k, m[1]*k, m[2]*k, 255); }          /* up to its jump a short cut is a track without kerbs or paint */ p0 = s->p; vert(g.v, b_, AT(-s->hw, A & 1 ? -.09f : 0), path ? 20 : 0, t, q); vert(g.v, b_+1, AT(s->hw, A & 2 ? -.09f : 0), path ? 50 : 128, t, q); }
    PIECES(M_ROAD, {0, 1, gapr});
    grid_begin(&g, nr, 6); EACH uint32_t q = rgba(th->tint[0]*k, th->tint[1]*k, th->tint[2]*k, 255), d = dim(q, .72f); V3 h = norm(v3(s->r.x, 0, s->r.z)); float hl = mad(s->p, s->r, -el).y-foot, hr = mad(s->p, s->r, er).y-foot;
        int I = row[j]; float ll = !rib && dip[0][I] ? -.25f : 0, lr = !rib && dip[1][I] ? -.25f : 0;       // the verge dips where a side road comes in, so its tarmac shows right up to the kerb
        vert(g.v, b_, AT(-el, ll), -el*4, t, q); vert(g.v, b_+1, AT(-s->hw, ll*.5f), -s->hw*4, t, q); vert(g.v, b_+2, AT(s->hw, lr*.5f), s->hw*4, t, q); vert(g.v, b_+3, AT(er, lr), er*4, t, q);
        V3 l = mad(p0, s->r, -el), r = mad(p0, s->r, er); l = mad(l, h, -2-hl*.55f); l.y = foot; r = mad(r, h, 2+hr*.55f); r.y = foot; vert(g.v, b_+4, wu(l), -el*4-hl*4-8, t, d); vert(g.v, b_+5, wu(r), er*4+hr*4+8, t, d); }
    PIECES(M_VERGE, {0, 1, nvl}, {4, 0, nsl}); PIECES(M_VERGE, {2, 3, nvr}, {3, 5, nsr});
    if (anyw) { grid_begin(&g, nr, 6); EACH uint32_t q = rgba(255*k, 255*k, 255*k, 255), d = dim(q, .8f); vert(g.v, b_, AT(-el, -.1f), t*.5f, 32, d); vert(g.v, b_+1, AT(-el-.15f, 1.15f), t*.5f, 0, q); vert(g.v, b_+2, AT(-el-.6f, -.3f), t*.5f, 32, d); vert(g.v, b_+3, AT(er, -.1f), t*.5f, 32, d); vert(g.v, b_+4, AT(er+.15f, 1.15f), t*.5f, 0, q); vert(g.v, b_+5, AT(er+.6f, -.3f), t*.5f, 32, d); }
        if (lod) { PIECES(M_WALL, {1, 0, nowl}); PIECES(M_WALL, {3, 4, nowr}); } else { PIECES(M_WALL, {1, 0, nowl}, {2, 1, nowl}); PIECES(M_WALL, {3, 4, nowr}, {4, 5, nowr}); } }
    if (anyc) { grid_begin(&g, nr, 6); EACH V3 h = norm(v3(s->r.x, 0, s->r.z)), Y = v3(0, 1, 0); for (int e = 0; e < 2; e++) {
            Land l = ld[rib][e][row[j]]; if (theme_id == 3) { const Land *c0 = &ld[rib][e][a]; l.h = c0->h; } V3 p = mad(mad(p0, s->r, e ? er : -el), h, e ? l.o : -l.o), m = mad(mad(p, h, e ? l.w : -l.w), Y, l.h), q = mad(p, h, e ? fmaxf(l.b, l.w+.5f) : -fmaxf(l.b, l.w+.5f)); if (l.c > .5f) q.y = p.y+l.h-1; else q.y = foot;
            uint32_t lo, hi, bk; if (l.rock) { float u = theme_id == 3 ? 1 : .74f+.1f*hash_(row[j], e, 3); lo = rgba(th->tint[0]*u, th->tint[1]*u, th->tint[2]*u, 255); hi = rgba(th->tint[0], th->tint[1], th->tint[2], 255); bk = theme_id ? lo : hi; } else { float u = .8f+.14f*hash_(row[j], e, 3), c = l.c; lo = rgba(mixf(th->tint[0], 205, c)*u, mixf(th->tint[1], 160, c)*u, mixf(th->tint[2], 110, c)*u, 255); hi = rgba(mixf(th->tint[0], 255, c), mixf(th->tint[1], 232, c), mixf(th->tint[2], 130, c), 255); bk = lo; }
            float v0 = l.rock ? 0 : (e ? er : el)*4, v1 = v0+sqrtf(l.h*l.h+l.w*l.w)*4, v2 = v1+fminf(60, len(sub(q, m))*4); if (l.rock && !theme_id) { v1 = 31; v2 = 26; } vert(g.v, b_+e*3, wu(mad(p, Y, -.4f)), t, v0, lo); vert(g.v, b_+e*3+1, wu(m), t, v1, hi); vert(g.v, b_+e*3+2, wu(q), t, v2, bk); } }
        PIECES(M_CLIFF, {1, 0, ncl}, {2, 1, ncl}); PIECES(M_CLIFF, {3, 4, ncr}, {4, 5, ncr}); PIECES(M_VERGE, {1, 0, nkl}, {2, 1, nkl}); PIECES(M_VERGE, {3, 4, nkr}, {4, 5, nkr}); }
    if (anyt) {       // six corners inside, four outside, and a face between them at each end
        static const float ix[6] = {-1, -1, -.55f, .55f, 1, 1}, iy[6] = {-.2f, 4.2f, 7, 7, 4.2f, -.2f}; grid_begin(&g, nr, 6); EACH float q = row[j] & 2 ? 235 : 130; for (int i = 0; i < 6; i++) vert(g.v, b_+i, AT(ix[i]*(ix[i] < 0 ? el : er), iy[i]), t, i*18, rgba(q*(theme_id == 4 ? .8f : 1), q*.94f, q*(theme_id == 4 ? 1 : .84f), 255)); }
        PIECES(M_CLIFF, {1, 0, ntun}, {2, 1, ntun}, {3, 2, ntun}, {4, 3, ntun}, {5, 4, ntun});
        grid_begin(&g, nr, 4); EACH V3 h = norm(v3(s->r.x, 0, s->r.z)); uint32_t q = rgba(th->tint[0], th->tint[1], th->tint[2], 255), d = dim(q, .7f); V3 l = mad(p0, h, -el-9), r = mad(p0, h, er+9); l.y = r.y = foot; vert(g.v, b_, wu(l), t, 0, d); vert(g.v, b_+1, AT(-el*.6f, 10), t, 50, q); vert(g.v, b_+2, AT(er*.6f, 10), t, 90, q); vert(g.v, b_+3, wu(r), t, 140, d); }
        PIECES(M_CLIFF, {0, 1, ntun}, {1, 2, ntun}, {2, 3, ntun});
        for (int e = 0; e < 2; e++) { int i = -1; for (int j = 0; j < nr; j++) { bool T0 = R_->s[row[j]].fl & F_TUN, T1 = (row[j] ? R_->s[row[j]-1].fl : 0) & F_TUN; if (e ? !T0 && T1 : T0 && !T1) i = row[j]; } if (i < 0) continue; const Smp *s = &R_->s[i]; float el = s->hw+s->sl, er = s->hw+s->sr; V3 p0 = s->p, h = norm(v3(s->r.x, 0, s->r.z)); static const float ox[6] = {0, -1.25f, -.6f, .6f, 1.25f, 0}, oy[6] = {0, 6.2f, 10, 10, 6.2f, 0};
            grid_begin(&g, 6, 2); for (int q = 0; q < 6; q++) { V3 o = q == 0 ? mad(p0, h, -el-9) : q == 5 ? mad(p0, h, er+9) : mad(mad(p0, s->r, ox[q]*(ox[q] < 0 ? el : er)), s->n, oy[q]); if (q == 0 || q == 5) o.y = foot; vert(g.v, q*2, AT(ix[q]*(ix[q] < 0 ? el : er), iy[q]), q*22, 0, rgba(200, 196, 190, 255)); vert(g.v, q*2+1, wu(o), q*22, 30, rgba(255, 250, 240, 255)); } if (e) PIECES(M_CLIFF, {0, 1}); else PIECES(M_CLIFF, {1, 0}); } }
    if (anyb) { grid_begin(&g, nr, 4); EACH uint32_t q = theme_id == 7 ? rgba(200, 210, 255, 255) : s->fl & F_MAG ? rgba(150, 90, 230, 255) : theme_id == 1 || theme_id == 5 ? rgba(150, 110, 70, 255) : rgba(140, 136, 150, 255); vert(g.v, b_, AT(-el-.5f, -.1f), 0, 0, q); vert(g.v, b_+1, AT(-el+.6f, -1.3f), 0, 0, dim(q, .55f)); vert(g.v, b_+2, AT(er-.6f, -1.3f), 0, 0, dim(q, .55f)); vert(g.v, b_+3, AT(er+.5f, -.1f), 0, 0, q); }
        if (lod < 2) PIECES(M_SOLID, {1, 0, nob}, {2, 1, nob}, {3, 2, nob}); else { PIECES(M_SOLID, {1, 0, nob}); PIECES(M_SOLID, {3, 2, nob}); } }
}
#define BEND(i) (dot(sub(R_->s[(i)+1].t, R_->s[(i)-1].t), R_->s[i].r)/(R_->s[(i)+1].s-R_->s[(i)-1].s))
static void pole(V3 o, const Smp *s, float e, float w, float h, uint32_t lo, uint32_t hi) {        // the three sides that can be seen from the road
    V3 R = mul(s->r, w), F = mul(s->t, w), y = mul(s->n, h), I = mul(R, -e), a[3] = { sub(sub(o, R), F), add(add(o, R), F), add(add(o, I), mul(F, e)) }, b[3] = { sub(add(o, R), F), add(sub(o, R), F), sub(add(o, I), mul(F, e)) };
    for (int i = 0; i < 3; i++) { float k = i == 2 ? .8f : 1; uint32_t l = dim(lo, k), t = dim(hi, k); quad(a[i], b[i], add(a[i], y), add(b[i], y), l, l, t, t); }
}
static bool road_over(V3 p, int rib, int at) {         // does another road, or this one further on, pass here?
    for (int q = 0; q < T.nrib; q++) for (int i = 0; i < T.r[q].n; i++) { int g = abs(i-at); if (T.r[q].loop && g > T.r[q].n/2) g = T.r[q].n-g; if (q == rib && g < 7) continue; const Smp *s = &T.r[q].s[i]; V3 d = sub(p, s->p); float w = s->hw+fmaxf(s->sl, s->sr)+.7f; if (fabsf(d.y) < 9 && d.x*d.x+d.z*d.z < w*w) return true; } return false;
}
static void chunk_posts(Chunk *c, int rib, int a, int b) {       // evenly spaced, right at the edge of the road: what goes past close by is what makes speed show
    static const uint8_t K_[8][9] = { {236,236,240, 255,255,255, 226,50,44}, {150,108,66, 206,160,104, 70,220,210}, {120,70,44, 176,110,70, 255,210,60}, {40,36,70, 74,66,120, 70,230,255}, {214,40,48, 240,70,70, 255,255,255}, {112,108,90, 176,170,136, 255,206,80}, {44,40,48, 84,78,88, 255,200,40}, {206,200,250, 250,250,255, 255,150,220} };
    const Rib *R_ = &T.r[rib]; const uint8_t *q = K_[theme_id]; uint32_t lo = C(q[0], q[1], q[2]), hi = C(q[3], q[4], q[5]), cap = C(q[6], q[7], q[8]); qn = 0;
    for (int i = a; i < b; i++) { if (i & 1 || i < 2 || i > R_->n-3 || (rib && R_->s[i].s < R_->cut)) continue; const Smp *s = &R_->s[i]; if (s->n.y < .8f || (s->fl | s[1].fl | s[-1].fl) & (F_GAP | F_TUN | F_MAG)) continue;
        for (int e = -1; e <= 1; e += 2) {
            if ((e < 0 ? in_l : in_r)[rib][i]) continue; float k = BEND(i); if (i % 3 == 0 && fabsf(k) > .019f && (k > 0) == (e < 0)) continue;        // an arrow stands there
            const Land *L = &ld[rib][e > 0][i]; bool st = STEEP(L); if (st && theme_id != 3) continue;
            V3 o = mad(mad(s->p, s->r, e*(s->hw+(e < 0 ? s->sl : s->sr)+(st ? .1f : .8f))), s->n, -.5f); if (road_over(o, rib, i)) continue; bool tall = (i/2+(e > 0)*2) % 4 == 0; uint32_t cp = theme_id == 3 && i & 2 ? C(255, 70, 190) : cap; if (qn > MAXQ-12) break;
            float h = tall ? 5 : 2.3f; pole(o, s, e, tall ? .17f : .2f, h, lo, hi); pole(mad(o, s->n, h), s, e, .26f, tall ? .3f : .5f, cp, cp);
            if (tall) { V3 l = mad(mad(o, s->n, h+.1f), s->r, -e*1.15f), x = mul(s->r, 1), y = mul(s->n, .3f), z = mul(s->t, .22f), p = sub(sub(l, x), z), r = sub(add(l, x), z), m = add(sub(l, x), z), n = add(add(l, x), z); quad(p, r, add(p, y), add(r, y), hi, hi, cp, cp); quad(n, m, add(n, y), add(m, y), hi, hi, cp, cp); quad(m, n, p, r, cp, cp, cp, cp); } } }
    if (qn) soup(&c->post, qb, qn); qn = 0;
}
static void chunk_scene(Chunk *c, int rib, int a, int b) {
    const Rib *R_ = &T.r[rib]; qn = 0; rs = a*7919+rib*99991+T.id*104729+17; for (int i = 0; i < 4; i++) rn();
    for (int i = a; i < b; i++) {
        const Smp *s = &R_->s[i]; V3 up = s->n;
        if (!rib && i == 0) { uint32_t w = C(250, 250, 250), d = C(230, 50, 60); for (int e = -1; e <= 1; e += 2) block(mad(s->p, s->r, e*(s->hw+(e < 0 ? s->sl : s->sr)+.8f)), mul(s->r, .5f), mul(up, 7.6f), mul(s->t, .5f), w, d, 0); float m = (s->sr-s->sl)/2, h = s->hw+(s->sl+s->sr)/2+1.3f; block(mad(mad(s->p, s->r, m), up, 6), mul(s->r, h), mul(up, 1.9f), mul(s->t, .6f), d, C(255, 110, 90), w);
            for (int q = 0; q < 10; q++) { V3 o = mad(mad(mad(s->p, s->r, m+(q-4.5f)*h*.19f), up, 6.3f+(q & 1)*.65f), s->t, -.68f); quad(mad(o, s->r, -.095f*h), mad(o, s->r, .095f*h), mad(mad(o, s->r, -.095f*h), up, .65f), mad(mad(o, s->r, .095f*h), up, .65f), w, w, w, w); } }
        if (s->fl & (F_BRIDGE) && !(s->fl & F_GAP) && i % 6 == 3 && s->n.y > .85f && s->p.y > 3 && theme_id != 7) { bool under = false; for (int q = 0; q < T.nrib; q++) for (int k = 0; k < T.r[q].n; k++) { V3 d = sub(s->p, T.r[q].s[k].p); if (d.y > 3 && d.x*d.x+d.z*d.z < 160) under = true; } if (!under) { V3 h = norm(v3(s->t.x, 0, s->t.z)); block(v3(s->p.x, -.6f, s->p.z), v3(-h.z*1.1f, 0, h.x*1.1f), v3(0, s->p.y-.6f, 0), mul(h, .9f), theme_id == 2 ? C(84, 52, 30) : C(90, 84, 90), theme_id == 2 ? C(150, 98, 56) : C(170, 162, 160), 0); } }
        if (!rib && i+1 <= R_->n && R_->s[i+1].fl & F_GAP && !(s->fl & F_GAP)) for (int e = -1; e <= 1; e += 2) { V3 o = mad(s[1].p, s->r, e*(s->hw+.2f)); uint32_t y = C(255, 210, 50); block(o, mul(s->r, .25f), mul(up, 4.5f), mul(s->t, .25f), C(60, 50, 80), y, y); V3 f = mad(o, up, 3); V3 r = mul(s->r, e*2.2f);          /* away from the road, or the camera flies through them */ quad(e < 0 ? add(f, r) : f, e < 0 ? f : add(f, r), e < 0 ? add(mad(f, up, 1.3f), r) : mad(f, up, 1.3f), e < 0 ? mad(f, up, 1.3f) : add(mad(f, up, 1.3f), r), y, C(255, 120, 40), y, C(255, 120, 40)); }
        if (i > 2 && i < R_->n-2 && i % 3 == 0 && !(rib && s->s < R_->cut) && !(s->fl & (F_GAP | F_TUN)) && s->n.y > .8f) { float k = BEND(i); if (fabsf(k) > .019f && !in_l[rib][i] && !in_r[rib][i]) {         // arrows on the outside of a hard bend
            float sd = k > 0 ? -1 : 1, d = -sd; V3 o = mad(mad(s->p, s->r, sd*(s->hw+(sd < 0 ? s->sl : s->sr)+(!STEEP(&ld[rib][sd > 0][i]) ? 2.9f : (sd < 0 ? s->sl : s->sr) > 3 ? -.9f : 2.9f))), up, 1.1f); uint32_t dk = C(40, 36, 64), ye = C(255, 220, 50);
            #define BA(x, y) mad(mad(o, s->r, x), up, y)
            quad(BA(-1.5f, 0), BA(1.5f, 0), BA(-1.5f, 2), BA(1.5f, 2), dk, dk, dk, dk); o = mad(o, s->t, -.07f); float x0 = -d*.6f, x1 = d*.7f, w = .45f; quad(BA(x0-w, .25f), BA(x0+w, .25f), BA(x1-w, 1), BA(x1+w, 1), ye, ye, ye, ye); quad(BA(x1-w, 1), BA(x1+w, 1), BA(x0-w, 1.75f), BA(x0+w, 1.75f), ye, ye, ye, ye); } }
    }
    for (int i = a; i < b; i++) for (int q = 0; q < T.nobj; q++) if (T.o[q].kind == O_RAMP && T.o[q].rib == rib && T.o[q].idx == i) { const Obj *o = &T.o[q]; V3 p[4]; for (int k = 0; k < 4; k++) p[k] = rib_at(rib, o->s+(k & 2 ? 4.2f : 0), o->lat+(k & 1 ? 2.1f : -2.1f), k & 2 ? 1.15f : .02f); c->big = true; V3 l2 = rib_at(rib, o->s+4.2f, o->lat-2.1f, -.1f), r2 = rib_at(rib, o->s+4.2f, o->lat+2.1f, -.1f); const uint8_t *m = RC[theme_id]; uint32_t x = o->rib ? C(m[0], m[1], m[2]) : C(60, 150, 255), y = o->rib ? C(m[3], m[4], m[5]) : C(190, 240, 255);          /* those into short cuts do not shout */ quad(p[0], p[1], p[2], p[3], x, x, y, y); for (int k = 0; k < 2; k++) { V3 A = lerp3(p[0], p[2], .25f+k*.38f), B = lerp3(p[1], p[3], .25f+k*.38f), D = lerp3(p[0], p[2], .42f+k*.38f), F = lerp3(p[1], p[3], .42f+k*.38f); V3 n = mul(T.r[rib].s[i].n, .06f); uint32_t st = o->rib ? dim(x, .75f) : C(255, 255, 255); quad(add(A, n), add(B, n), add(D, n), add(F, n), st, st, st, st); } quad(l2, p[0], p[2], p[0], x, x, y, x); quad(p[1], r2, p[1], p[3], x, x, x, y); quad(r2, l2, p[3], p[2], dim(x, .6f), dim(x, .6f), dim(y, .6f), dim(y, .6f)); }
    if (rib && theme_id == 0) for (int i = a; i < b; i++) if (R_->s[i].fl & F_GAP) { c->big = true; static const uint32_t W[3] = {0x3C96DCFF, 0x58B4ECFF, 0x3488CCFF};          // a creek to jump, in strips that look like ripples
        for (int m = 0; m < 3; m++) for (int n = 0; n < 3; n++) { V3 p[4]; for (int j = 0; j < 4; j++) { float v = (m+(j >> 1))/3.f, h = (n+(j & 1))*2/3.f-1; const Smp *s = &R_->s[i]; V3 q = lerp3(s->p, s[1].p, v); p[j] = mad(q, s->r, h*(s->hw+5)); p[j].y -= .45f; } uint32_t q = W[(m*2+n+i*3) % 3], u = C(q>>24, q>>16 & 255, q>>8 & 255), w = C(150, 214, 250); quad(p[0], p[1], p[2], p[3], u, u, (m+n+i) & 1 ? w : u, u); } }
    if (!rib && theme_id == 2) for (int i = a; i < b; i++) if (i % 11 == 5 && i+1 < R_->n && !((R_->s[i].fl | R_->s[i+1].fl | R_->s[i-1].fl) & (F_GAP | F_TUN | F_BRIDGE | F_MAG)) && R_->s[i].sl+R_->s[i].sr < 12 && !in_l[rib][i] && !in_r[rib][i] && qn < MAXQ-30) {          // timber frames over the road, like a mine's
        const Smp *s = &R_->s[i]; V3 up = v3(0, 1, 0), h = norm(v3(s->t.x, 0, s->t.z)), x = v3(-h.z, 0, h.x); if (dot(x, s->r) < 0) x = mul(x, -1); uint32_t d = C(84, 52, 30), u = C(170, 112, 62); float L = s->hw+s->sl+.7f, Q = s->hw+s->sr+.7f;
        block(add(mad(s->p, x, -L), v3(0, -1, 0)), mul(x, .3f), mul(up, 7.4f), mul(h, .3f), d, u, u); block(add(mad(s->p, x, Q), v3(0, -1, 0)), mul(x, .3f), mul(up, 7.4f), mul(h, .3f), d, u, u); block(add(mad(s->p, x, (Q-L)*.5f), v3(0, 5.6f, 0)), mul(x, (L+Q)*.5f+.9f), mul(up, .6f), mul(h, .35f), d, u, u); block(add(mad(s->p, x, (Q-L)*.5f), v3(0, 4.6f, 0)), mul(x, .25f), mul(up, .8f), mul(h, .25f), C(255, 170, 60), C(255, 240, 150), d); }          // with a lamp
    if (rib && HAS_VEIL(T.id)) { float at = VEIL_AT(R_), t; int i = rib_idx(rib, at, &t); if (i >= a && i < b) { c->big = true; const Smp *s = &R_->s[i]; float w = s->hw+1.5f; { V3 up = v3(0, 1, 0), h = norm(v3(s->t.x, 0, s->t.z)), x = v3(-h.z, 0, h.x), o = rib_at(rib, at+.3f, 0, 0); const uint8_t *m = RC[theme_id]; uint32_t d = C(m[0]*.7f, m[1]*.7f, m[2]*.7f), l = C(m[3], m[4], m[5]); for (int e = -1; e <= 1; e += 2) block(add(mad(o, x, e*(w+.5f)), v3(0, -3-fminf(6, o.y*.5f), 0)), mul(x, .55f), mul(up, 10.2f+fminf(6, o.y*.5f)), mul(h, .55f), d, l, l); block(add(o, mul(up, 6.3f)), mul(x, w+1.5f), mul(up, 1), mul(h, .7f), d, l, l); }          /* the gate it hangs from */ } }
    for (int q = 0; q < T.nobj && qn < MAXQ-12; q++) if (T.o[q].kind == O_RING && T.o[q].rib == rib && T.o[q].idx >= a && T.o[q].idx < b) { c->big = true;          // a ring to fly through, and an arrow on top of it where the next one lies to the side
        const Obj *o = &T.o[q]; int q0 = qn; const Smp *s = &R_->s[o->idx], *z = &R_->s[o->idx+7 < R_->n ? o->idx+7 : R_->n]; V3 up = v3(0, 1, 0), rt = norm(v3(s->r.x, 0, s->r.z)); uint32_t g = C(255, 200, 40), y = C(255, 246, 170), og = C(255, 120, 30);
        #define RP(r, t) mad(mad(o->p, rt, (r)*cosf(t)), up, (r)*sinf(t))
        for (int k = 0; k < 8; k++) { float t0 = k*PI/4, t1 = t0+PI/4; quad(RP(4.2f, t0), RP(5, t0), RP(4.2f, t1), RP(5, t1), k & 1 ? y : g, k & 1 ? g : og, k & 1 ? g : y, k & 1 ? og : g); }
        float side = dot(sub(z->p, s->p), rt); if (fabsf(side) > 2.5f) { float d = side > 0 ? 1 : -1; V3 c0 = mad(mad(o->p, up, 5.3f), s->t, -.05f); uint32_t dk = C(40, 36, 64), ye = C(255, 220, 50);
            #define RA(x, h) mad(mad(c0, rt, x), up, h)
            quad(RA(-2.6f, 0), RA(2.6f, 0), RA(-2.6f, 2.6f), RA(2.6f, 2.6f), dk, dk, dk, dk); c0 = mad(c0, s->t, -.1f);
            for (int k = -1; k <= 1; k += 2) { float m = k*1.15f, x0 = m-d*.5f, x1 = m+d*.5f, w = .45f; quad(RA(x0-w, .3f), RA(x0+w, .3f), RA(x1-w, 1.3f), RA(x1+w, 1.3f), ye, ye, ye, ye); quad(RA(x1-w, 1.3f), RA(x1+w, 1.3f), RA(x0-w, 2.3f), RA(x0+w, 2.3f), ye, ye, ye, ye); } }
        int m = c->ring[0] ? 1 : 0; soup(&c->ring[m], qb+q0*2, qn-q0); c->rp[m] = o->p; qn = q0;          // by itself, so that it can be left out while the camera is in it
    }
    int nn = quads_end(&c->b[M_PROPS][0]); if (nn) { c->pc = lerp3(qlo, qhi, .5f); c->pr = len(sub(qhi, qlo))*.5f; } V3 lo = qlo, hi = qhi; bool had = nn;
    if (rib && HAS_VEIL(T.id)) { float at = VEIL_AT(R_), t; int i = rib_idx(rib, at, &t); if (i >= a && i < b) { c->big = true; const Smp *s = &R_->s[i]; float w = s->hw+1.5f;          // two rows of strips that end in points, the back one darker
        for (int k = 0; k < 17; k++) { bool fr = k < 9; float n = fr ? 9 : 8, x = -w+((fr ? k : k-9)+.5f)*2*w/n, h = w/n*(fr ? 1.05f : 1.25f), lo = fr ? .1f+1.5f*(k*5%7)/7 : -.6f, hi = 6.2f+.9f*(k*3%5)/5, z = fr ? 0 : .5f; uint32_t u = VEIL[theme_id][fr ? k & 1 : 0], v = VEIL[theme_id][0]; float q = fr ? 1 : .55f;
            #define VC(c, m) C(((c)>>24)*(m), ((c)>>16 & 255)*(m), ((c)>>8 & 255)*(m))
            quad(rib_at(rib, at+z, x-h*.35f, lo), rib_at(rib, at+z, x+h*.35f, lo), rib_at(rib, at+z, x-h, lo+1.6f), rib_at(rib, at+z, x+h, lo+1.6f), VC(v, q*.5f), VC(v, q*.5f), VC(u, q), VC(v, q*.8f));
            quad(rib_at(rib, at+z, x-h, lo+1.6f), rib_at(rib, at+z, x+h, lo+1.6f), rib_at(rib, at+z, x-h, hi), rib_at(rib, at+z, x+h, hi), VC(u, q), VC(v, q*.8f), VC(v, q*.7f), VC(v, q*.55f)); } } } quads_end(&c->veil);
    uint32_t seed = rs; for (int pass = 0; pass < 2; pass++) { rs = seed; far_ = pass;
    static const uint8_t WANT[8] = {4, 6, 4, 5, 5, 5, 4, 5}; int want = rib ? 2 : WANT[theme_id];
    for (int k = 0; k < want*5 && want && qn < MAXQ-24; k++) {
        int at = a+(int)(rn()*(b-a)); const Smp *s = &R_->s[at]; float side = rn() < .5f ? -1 : 1, w = 6+rn()*rn()*52; const Land *L = &ld[rib][side > 0][at];
        if (STEEP(L)) { if (theme_id == 2 || theme_id == 3) w = L->b+2+rn()*26; else w = L->w+1+rn()*3; } else if (L->on) w = L->c > .5f ? 8+rn()*30 : 4+rn()*rn()*40; float d = s->hw+(side < 0 ? s->sl : s->sr)+w;
        hide = L->on && (L->c > .5f || ((theme_id == 2 || theme_id == 3) && STEEP(L))) ? L->h : 0;
        V3 h = norm(v3(-s->t.z, 0, s->t.x)); if (dot(h, s->r) < 0) h = mul(h, -1); V3 o = mad(s->p, h, side*d); o.y = theme_id == 7 ? s->p.y-5+rn()*9 : land_y(rib, at, side > 0, w); if (s->fl & F_TUN && d < s->hw+20) continue;
        if (!clear_of_road(o, theme_id == 3 ? 11 : theme_id == 2 ? 16 : 3.5f)) continue;
        V3 q = mul(h, -side); q = fabsf(q.x) > fabsf(q.z) ? v3(q.x > 0 ? 1 : -1, 0, 0) : v3(0, 0, q.z > 0 ? 1 : -1); scene_prop(o, q); want--;
    }
    nn = qn; if (qn) soup_split(&c->b[M_PROPS][1+pass], qb, qn); qn = 0; if (nn && !pass) { if (had) { qlo = v3(fminf(lo.x, qlo.x), fminf(lo.y, qlo.y), fminf(lo.z, qlo.z)); qhi = v3(fmaxf(hi.x, qhi.x), fmaxf(hi.y, qhi.y), fmaxf(hi.z, qhi.z)); } c->pc = lerp3(qlo, qhi, .5f); c->pr = len(sub(qhi, qlo))*.5f; }
    }
    hide = 0; static const uint8_t MORE[8] = {7, 6, 5, 6, 8, 9, 5, 4}; for (int k = 0, want = rib ? 0 : MORE[theme_id]; k < 40 && want && qn < MAXQ-24; k++) {          // a second row behind, always coarse, for when there is time to draw it
        const Smp *s = &R_->s[a+(int)(rn()*(b-a))]; float side = rn() < .5f ? -1 : 1; V3 h = norm(v3(-s->t.z, 0, s->t.x)), o = mad(s->p, h, side*(s->hw+s->sl+34+rn()*50)); o.y = -.5f; if (!clear_of_road(o, 12)) continue; V3 q = mul(h, -side); q = fabsf(q.x) > fabsf(q.z) ? v3(q.x > 0 ? 1 : -1, 0, 0) : v3(0, 0, q.z > 0 ? 1 : -1); scene_prop(o, q); want--;
    }
    for (int m = 0; m < 2; m++) if (c->ring[m]) { if (c->pr <= 0) c->pc = c->rp[m]; c->pr = fmaxf(c->pr, len(sub(c->rp[m], c->pc))+9); }
    if (qn) soup_split(&c->more, qb, qn); qn = 0; far_ = false;
}
static void pad_block(Chunk *c, int rib, int a, int b) {
    T3DVertPacked *v = get(16*68); int n = 0, chk = 0; const Rib *R_ = &T.r[rib];          // a pad bends where the road does, or the road shows through it
    for (int q = 0; q < T.nobj; q++) { const Obj *o = &T.o[q]; if (o->kind != O_PAD || o->rib != rib || o->idx < a || o->idx >= b) continue;
        float s0 = o->s, e = s0+5; for (int i = o->idx+1; s0 < e-.05f && n < 16; i++) { float s1 = i <= R_->n && R_->s[i].s < e ? R_->s[i].s : e; if (s1 > s0+.05f) { for (int k = 0; k < 4; k++) { float at = k & 2 ? s1 : s0; vert(v, n*4+k, wu(rib_at(rib, at, o->lat+(k & 1 ? 2 : -2), .05f)), k & 1 ? 32 : 0, (at-o->s)*9.6f, 0xFFFFFFFF); } n++; } s0 = s1; } }
    if (!rib && a == 0) { const Smp *s = &T.r[0].s[0]; for (int k = 0; k < 4; k++) vert(v, 64+k, wu(mad(mad(mad(s->p, s->r, k & 1 ? s->hw-.9f : -s->hw+.9f), s->t, k & 2 ? 2 : 0), s->n, .03f)), k & 1 ? 128 : 0, k & 2 ? 16 : 0, 0xFFFFFFFF); chk = 1; }
    if (!n && !chk) return; rspq_block_begin(); if (n) { rspq_block_run(tx_pad); t3d_vert_load(v, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync(); } if (chk) { rspq_block_run(tx_chk); t3d_vert_load(v+32, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync(); } c->spec = rspq_block_end(); c->nspec = (n+chk)*2;
}

// ---- sky and ground
static void build_sky(void) {
    float top = 0; if (AR) top = 8; else for (int i = 0; i < T.r[0].n; i++) top = fmaxf(top, T.r[0].s[i].p.y);
    float el[] = {-fmaxf(4, atanf((top+14)/470)*(180/PI)+1), 6, 24, 88}, D = 420; uint32_t c[4] = { col(th->fog, 1), mix(th->fog, th->mid, .7f, 1), mix(th->mid, th->sky, .5f, 1), col(th->sky, 1) };
    float hill[SIDES*4+1]; rs = 99+theme_id; for (int i = 0; i < SIDES*4; i++) hill[i] = 1+rn()*rn()*(theme_id == 7 ? 5 : 9)*(i & 1 ? 1 : .35f); hill[SIDES*4] = hill[0];
    for (int i = 0; i < SIDES; i++) {
        T3DVertPacked *v = get(64*16); int n = 0; float a0 = i*2*PI/SIDES, a1 = (i+1)*2*PI/SIDES;
        for (int r = 0; r < 4; r++) for (int k = 0; k < 2; k++) { float a = k ? a1 : a0, e = el[r]*(PI/180); vert(v, n++, wu(v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D)), 0, 0, c[r]); }
        for (int k = 0; k < 4; k++) for (int q = 0; q < 4; q++) { float a = a0+(a1-a0)*(k+(q & 1))/4, e = (q & 2 ? hill[i*4+k+(q & 1)] : -.8f)*(PI/180); vert(v, n++, wu(v3(sinf(a)*D, tanf(e)*D, cosf(a)*D)), 0, 0, q & 2 ? mix(th->fog, th->hill, .85f, 1) : mix(th->fog, th->hill2, .5f, 1)); }
        int ex = 0;
        if (theme_id == 3) for (; ex < 5; ex++) { float a = a0+(a1-a0)*rn(), e = .2f+rn()*.9f, z = .7f+rn()*.6f; V3 o = v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D), x = v3(cosf(a)*z, 0, -sinf(a)*z), y = v3(0, z, 0); for (int q = 0; q < 4; q++) vert(v, n++, wu(add(o, add(mul(x, q & 1 ? 1 : -1), mul(y, q & 2 ? 1 : -1)))), 0, 0, 0xFFF4D0FF); }
        else if (theme_id != 6) for (; ex < 3; ex++) { float a = a0+(a1-a0)*(ex+rn())/3, e = .16f+rn()*.3f, w = 22+rn()*26, h = 3+rn()*4; V3 o = v3(sinf(a)*cosf(e)*D, sinf(e)*D, cosf(a)*cosf(e)*D), x = v3(cosf(a), 0, -sinf(a)); uint32_t lo = mix(th->mid, (uint8_t[]){255,255,255}, .45f, 1), hi = mix(th->mid, (uint8_t[]){255,255,255}, theme_id == 2 ? .6f : .9f, 1); vert(v, n++, wu(mad(o, x, -w)), 0, 0, lo); vert(v, n++, wu(mad(o, x, w)), 0, 0, lo); vert(v, n++, wu(add(mad(o, x, -w*.5f), v3(0, h*2, 0))), 0, 0, hi); vert(v, n++, wu(add(mad(o, x, w*.6f), v3(0, h*1.6f, 0))), 0, 0, hi); }
        for (int m = 0; m < 4; m++) {          // m & 1: half the hills, for 3 and 4 players; m & 2: without the top, which seldom shows
            rspq_block_begin(); t3d_vert_load(v, 0, 24); for (int r = 0; r < (m & 2 ? 2 : 3); r++) { int a = r*2; t3d_tri_draw(a, a+1, a+2); t3d_tri_draw(a+2, a+1, a+3); }
            if (m & 1) for (int k = 8; k < 24; k += 8) { t3d_tri_draw(k, k+5, k+2); t3d_tri_draw(k+2, k+5, k+7); } else t3d_quad_draw_unindexed(8, 4); t3d_tri_sync(); dome[m][i] = rspq_block_end(); }
        if (ex) { rspq_block_begin(); t3d_vert_load(v+12, 0, ex*4); t3d_quad_draw_unindexed(0, ex); t3d_tri_sync(); cloud[i] = rspq_block_end(); }
    }
    for (int z = 0; z < 2; z++) {          // moves with the camera, so its haze can be painted on; z: coarser, for quarter screens
        static const float G[2][6] = {{-470, -140, -32, 32, 140, 470}, {-470, -60, 60, 470}}; const float *g = G[z]; const int N = z ? 4 : 6; T3DVertPacked *v = get(36*16); int16_t *ix = get(2*5*16+16); int n = 0;
        for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float d = sqrtf(g[i]*g[i]+g[j]*g[j]); vert(v, j*N+i, wu(v3(g[i], 0, g[j])), g[i]*2, g[j]*2, 0xFFFFFF00 | (int)(255*(1-smooth((d-30)/300)))); }
        rspq_block_begin(); t3d_vert_load(v, 0, N*N); for (int j = 0; j < N-1; j++) { int m = n; for (int i = 0; i < N; i++) { ix[n++] = j*N+i; ix[n++] = (j+1)*N+i; } t3d_indexbuffer_convert(ix+m, N*2); t3d_tri_draw_strip(ix+m, N*2); n = (n+3) & ~3; } t3d_tri_sync(); if (z) ground2 = rspq_block_end(); else ground = rspq_block_end();
    }
    V3 s = norm(v3(th->sund[0], th->sund[1]*.55f, th->sund[2])), x = norm(cross(s, v3(0, 1, 0))), y = cross(x, s); T3DVertPacked *v = get(8*16);
    for (int q = 0; q < 8; q++) { float z = q < 4 ? 70 : 30; vert(v, q, wu(add(mul(s, D), add(mul(x, q & 1 ? z : -z), mul(y, q & 2 ? z : -z)))), q & 1 ? 32 : 0, q & 2 ? 0 : 32, q < 4 ? (th->sunc & 0xFFFFFF00) | 150 : 0xFFFFFFFF); }
    rspq_block_begin(); t3d_vert_load(v, 0, 8); t3d_quad_draw_unindexed(0, 2); t3d_tri_sync(); sun = rspq_block_end();
}
static void drop(rspq_block_t **b) { if (*b) { rspq_block_free(*b); *b = NULL; } }
static int loaded = -1;          // the track, and for how many players: the land is lower in a split screen
static void clear_world(void) {
    rspq_wait(); for (int i = 0; i < nch; i++) drop(&ch[i].spec);
    for (int i = 0; i < SIDES; i++) drop(&dome[0][i]), drop(&dome[1][i]), drop(&dome[2][i]), drop(&dome[3][i]), drop(&cloud[i]); drop(&ground); drop(&ground2); drop(&sun); for (int m = 0; m < M_N; m++) for (int l = 0; l < 3; l++) drop(&tx_up[m][l]); drop(&tx_ground);
    for (int i = 0; i < npool; i++) free_uncached(pool[i]); for (int i = 0; i < ncp; i++) free(cpool[i]); ncp = ca_left = npool = ar_left = nch = 0; memset(ch, 0, sizeof ch);
    if (!mo_tex) { rspq_block_begin(); mode_tex(true, false); mo_tex = rspq_block_end(); rspq_block_begin(); mode_shade(true); mo_shade = rspq_block_end(); rspq_block_begin(); mode_tex(true, true); mo_decal = rspq_block_end(); rspq_block_begin(); ci4_tex(tx_boost_0, 32, 32, tx_boost_p, 0, false); tx_pad = rspq_block_end(); rspq_block_begin(); ci4_tex(tx_check_0, 32, 32, tx_check_p, 0, false); tx_chk = rspq_block_end(); }
}
static void textures(void) {
    for (int l = 0; l < 3; l++) { rspq_block_begin(); if (AR) ci4_tex(FLOOR[R.track % 3].l[0], 32, 32, FLOOR[R.track % 3].p, 0, false); else ci4_tex(ROAD[theme_id].l[l], 64>>l, 64>>l, ROAD[theme_id].p, l, true); tx_up[M_ROAD][l] = rspq_block_end();
        int k = l > 1 ? 1 : l; rspq_block_begin(); if (AR) ci4_tex(tx_ramp_0, 32, 32, tx_ramp_p, 0, false); else ci4_tex(VERGE[theme_id].l[k], 32>>k, 32>>k, VERGE[theme_id].p, k, false); tx_up[M_VERGE][l] = rspq_block_end(); rspq_block_begin(); if (AR && AR->tint) ci4_tex(FLOOR[0].l[0], 32, 32, FLOOR[0].p, 0, false); else ci4_tex(WALL[theme_id].l[k], 32>>k, 32>>k, WALL[theme_id].p, k, false); tx_up[M_WALL][l] = rspq_block_end(); rspq_block_begin(); ci4_tex(CLIFF[theme_id].l[k], 32>>k, 32>>k, CLIFF[theme_id].p, k, false); tx_up[M_CLIFF][l] = rspq_block_end(); }
    rspq_block_begin(); ci4_tex(GROUND[theme_id].l[0], 32, 32, GROUND[theme_id].p, 0, false); tx_ground = rspq_block_end();
}
static float mnx, mnz, mnk; uint8_t mini_px[64*64] __attribute__((aligned(16)));
void mini_pos(V3 p, float *x, float *y) { *x = (p.x-mnx)*mnk+4; *y = (p.z-mnz)*mnk+4; }
static void mini_build(void) {
    float a = 1e9f, b = -1e9f, c = 1e9f, d = -1e9f; memset(mini_px, 0, sizeof mini_px);
    if (AR) { a = c = -GRID*TILE/2; b = d = -a; } else for (int q = 0; q < T.nrib; q++) for (int i = 0; i < T.r[q].n; i++) { V3 p = T.r[q].s[i].p; a = fminf(a, p.x); b = fmaxf(b, p.x); c = fminf(c, p.z); d = fmaxf(d, p.z); }
    float e = fmaxf(b-a, d-c); mnk = 55/e; mnx = (a+b)/2-e/2; mnz = (c+d)/2-e/2;
    if (AR) { for (int t = 0; t < GRID*GRID; t++) { float x, y; V3 m = arena_mid(arena_deck(t) > 0 ? t+GRID*GRID : t); mini_pos(m, &x, &y); int h = m.y/STOREY+.5f; for (int i = -2; i < 2; i++) for (int j = -2; j < 2; j++) if (x+i >= 0 && x+i < 64 && y+j >= 0 && y+j < 64) mini_px[(int)(y+j)*64+(int)(x+i)] = (6+h*4 > 15 ? 15 : 6+h*4)<<4 | 9; } }
    else for (int pass = 0; pass < 2; pass++) for (int q = 0; q < 1; q++) for (int i = 0; i < T.r[q].n*4; i++)          /* the short cuts are not on it: find them */ { const Smp *s = &T.r[q].s[i>>2]; float x, y; mini_pos(lerp3(s->p, s[1].p, (i & 3)/4.f), &x, &y); int r = pass ? 1 : 2; for (int u = -r; u <= r-(pass ? 1 : 0); u++) for (int w = -r; w <= r-(pass ? 1 : 0); w++) { int X = x+u, Y_ = y+w; if (X < 0 || Y_ < 0 || X > 63 || Y_ > 63) continue; if (!pass) { if (!mini_px[Y_*64+X]) mini_px[Y_*64+X] = 0x1C; } else mini_px[Y_*64+X] = s->fl & F_GAP ? 0x7F : q ? 0xAF : 0xFF; } }
    data_cache_hit_writeback(mini_px, sizeof mini_px);
}
void world_preview(int id, bool a) { rspq_wait(); if (a) arena_build(id); else track_build(id); mini_build(); }
void world_load_track(int id, int nv) {
    int ln = nv > 2 ? 2 : nv > 1, key = id+1000*ln; if (loaded == key && !AR) { track_build(id); mini_build(); return; } loaded = key; lean = ln; clear_world(); track_build(id); theme_id = TRACKS[id].theme; th = &THEMES[theme_id]; textures();
    for (int q = 0; q < T.nrib; q++) for (int i = 0; i <= T.r[q].n; i++) { const Smp *s = &T.r[q].s[i]; in_l[q][i] = T.nrib > 1 && inside(q, mad(s->p, s->r, -s->hw-s->sl-.3f)); in_r[q][i] = T.nrib > 1 && inside(q, mad(s->p, s->r, s->hw+s->sr+.3f)); in_c[q][i] = q && in_l[q][i] && in_r[q][i] && inside(q, s->p); in_a[q][i] = on_tarmac(q, mad(s->p, s->r, -s->hw))+2*on_tarmac(q, mad(s->p, s->r, s->hw)); }
    memset(ld, 0, sizeof ld); for (int q = 0; q < T.nrib; q++) { snd_update(); land_plan(q); }
    memset(dip, 0, sizeof dip); if (T.nrib > 1) for (int i = 0; i <= T.r[0].n; i++) for (int e = 0; e < 2; e++) { const Smp *s = &T.r[0].s[i]; float w = e ? s->sr : s->sl; if (w > 1 && !(s->fl & F_GAP)) for (int k = 1; k < 5; k++) if (inside(0, mad(s->p, s->r, (e ? 1 : -1)*(s->hw+w*k/4)))) for (int j = i ? i-1 : 0; j <= i+1 && j <= T.r[0].n; j++) dip[e][j] = 1; }
    int mark = T.r[0].n*(theme_id == 5 ? .30f : theme_id == 6 ? .42f : .1f);
    for (int q = 0; q < T.nrib; q++) for (int i = 0; i < T.r[q].n; i += ROWS) {
        snd_update(); assertf(nch < MAXC, "chunks"); Chunk *c = &ch[nch++]; int b = i+ROWS < T.r[q].n ? i+ROWS : T.r[q].n; V3 lo = T.r[q].s[i].p, hi = lo; float w = 0; for (int j = i; j <= b; j++) { const Smp *s = &T.r[q].s[j]; lo = v3(fminf(lo.x, s->p.x), fminf(lo.y, s->p.y), fminf(lo.z, s->p.z)); hi = v3(fmaxf(hi.x, s->p.x), fmaxf(hi.y, s->p.y), fmaxf(hi.z, s->p.z)); w = fmaxf(w, s->hw+fmaxf(s->sl, s->sr)+(s->fl & (F_TUN | F_CL) ? 16 : 4)); }
        c->c = lerp3(lo, hi, .5f); c->r = len(sub(hi, lo))*.5f+w; c->pc = c->c; c->vr = c->r+(theme_id == 7 ? 0 : theme_id == 3 ? 34 : 16); for (int l = 0; l < 3; l++) chunk_lod(c, q, i, b, l); chunk_scene(c, q, i, b); chunk_posts(c, q, i, b); pad_block(c, q, i, b);
        if (!q && mark >= i && mark < b) {          // the landmark gets a chunk of its own
            Chunk *m = &ch[nch]; const Smp *s = &T.r[0].s[mark]; V3 h = norm(v3(-s->t.z, 0, s->t.x)), o; bool ok = false; float cl = theme_id == 6 ? 30 : theme_id == 2 ? 26 : theme_id == 5 ? 17 : 12; for (int k = 0; k < 24 && !ok; k++) { o = mad(s->p, h, (k & 1 ? 1 : -1)*(22+k*3.f)); o.y = -.5f; ok = clear_of_road(o, cl); }
            if (ok && nch < MAXC) { V3 f = mul(sub(s->p, o), 1); f.y = 0; qn = 0; landmark(o, norm(f)); quads_end(&m->b[M_PROPS][1]); m->c = m->pc = lerp3(qlo, qhi, .5f); m->r = m->pr = len(sub(qhi, qlo))*.5f; nch++; }
        }
    }
    build_sky(); mini_build(); rspq_flush(); struct mallinfo mi = mallinfo(); debugf("track %d: %d chunks, heap %d K\n", id, nch, mi.uordblks/1024);
}
static void toy_blocks(V3 o) {          // a pile of giant toy blocks, for the fort that is made of them
    static const uint8_t B[5][3] = {{236, 70, 60}, {60, 130, 250}, {70, 200, 80}, {255, 200, 50}, {180, 90, 230}}; int n = 1+(int)(rn()*3); float z = 5+rn()*3; o.y = -2;
    for (int k = 0; k < n; k++) { const uint8_t *b = B[(int)(rn()*5) % 5]; float a = rn()*1.5f, s = sinf(a)*z, c = cosf(a)*z; block(o, v3(c, 0, s), v3(0, 2*z, 0), v3(-s, 0, c), C(b[0]*.72f, b[1]*.72f, b[2]*.72f), C(b[0], b[1], b[2]), C(255, 250, 236)); o.y += 2*z; z *= .78f; }
}
void world_load_arena(int id) {
    if (loaded == 100+id && AR) { arena_build(id); mini_build(); return; } loaded = 100+id; clear_world(); arena_build(id); theme_id = AR->theme; th = &THEMES[theme_id]; textures();
    for (int cz = 0; cz < 4; cz++) for (int cx = 0; cx < 4; cx++) {
        snd_update(); Chunk *c = &ch[nch++]; static T3DVertPacked v[2*32], w[2*160], u_[2*16]; int nu = 0; T3DVertPacked *e = get(64*20); int nw = 0, n = 0, ne = 0;
        for (int j = cz*4; j < cz*4+4; j++) for (int i = cx*4; i < cx*4+4; i++) {
            int t = j*GRID+i; V3 m = arena_mid(t); float h = TILE/2, in = TILE*.498f; char k = AR->k[j][i]; V3 nn; arena_h(m.x, m.z, -99, &nn); float sh = shade(nn)*(.86f+.07f*(AR->h[j][i]-'0')); static const float TINT[5][3] = {{1, 1, 1}, {1, .5f, .44f}, {.46f, .68f, 1}, {.52f, .95f, .5f}, {1, .86f, .38f}}; const float *tn = TINT[AR->tint && AR->h[j][i] > '0' ? 1+(i >= GRID/2)+2*(j >= GRID/2) : 0]; static const float LEV[5][3] = {{1, 1, 1}, {1, .92f, .6f}, {1, .6f, .36f}, {1, .6f, .36f}, {1, .6f, .36f}}; const float *fl = AR->tint ? LEV[AR->h[j][i]-'0'] : tn; uint32_t q = rgba(255*sh*fl[0], 255*sh*fl[1], 255*sh*fl[2], 255);          // floors by height, like the bridges; the walls say which fort
            #define CY(ax, az) arena_h(m.x+(ax)*in, m.z+(az)*in, -99, NULL)
            // corners, left to right away from the eye: -x is left when looking along -z
            V3 p[4] = { v3(m.x-h, CY(-1, 1), m.z+h), v3(m.x+h, CY(1, 1), m.z+h), v3(m.x-h, CY(-1, -1), m.z-h), v3(m.x+h, CY(1, -1), m.z-h) }; for (int a = 0; a < 4; a++) vert(v, n*4+a, wu(p[a]), a & 1 ? 64 : 0, a & 2 ? 0 : 64, q); n++;
            if (k == '<' || k == '>' || k == '^' || k == 'v') {          // a ramp, with arrows that point up it
                n--; for (int a = 0; a < 4; a++) { int x = a & 1, z = !(a & 2), up = k == '>' ? x : k == '<' ? !x : k == 'v' ? z : !z, side = k == '<' || k == '>' ? z : x; float l = fminf(1, .55f+.45f*sh); vert(u_, nu*4+a, wu(p[a]), side*32, up ? 0 : 32, rgba(255*l, 255*l, 255*l, 255)); } nu++; }
            static const int DX[] = {1, -1, 0, 0}, DZ[] = {0, 0, 1, -1};
            for (int d = 0; d < 4; d++) {          // where the neighbour is lower there is a face, and round the outside a wall
                int x = i+DX[d], z = j+DZ[d]; V3 s = v3(DZ[d] ? DZ[d] : 0, 0, DX[d] ? -DX[d] : 0);       // to the right, seen from outside looking in
                V3 a = add(add(m, v3(DX[d]*h, 0, DZ[d]*h)), mul(s, -h)), b = add(add(m, v3(DX[d]*h, 0, DZ[d]*h)), mul(s, h)); V3 ai = add(add(m, v3(DX[d]*in, 0, DZ[d]*in)), mul(s, -in)), bi = add(add(m, v3(DX[d]*in, 0, DZ[d]*in)), mul(s, in)); float ya = arena_h(ai.x, ai.z, -99, NULL), yb = arena_h(bi.x, bi.z, -99, NULL), la, lb; float k2 = d < 2 ? .78f : .95f; uint32_t f = rgba(255*k2*tn[0], 255*k2*tn[1], 255*k2*tn[2], 255); assertf(nw < 158, "walls");
                if (x < 0 || z < 0 || x >= GRID || z >= GRID) { V3 a0 = v3(a.x, ya, a.z), b0 = v3(b.x, yb, b.z), u = v3(0, 4.5f, 0); vert(w, nw*4, wu(b0), 0, 32, f); vert(w, nw*4+1, wu(a0), 64, 32, f); vert(w, nw*4+2, wu(add(b0, u)), 0, 0, f); vert(w, nw*4+3, wu(add(a0, u)), 64, 0, f); nw++; continue; }
                V3 ao = add(ai, v3(DX[d]*.1f, 0, DZ[d]*.1f)), bo = add(bi, v3(DX[d]*.1f, 0, DZ[d]*.1f)); la = arena_h(ao.x, ao.z, -99, NULL); lb = arena_h(bo.x, bo.z, -99, NULL); if (ya-la < .15f && yb-lb < .15f) continue; la = fminf(la, ya); lb = fminf(lb, yb);
                vert(w, nw*4, wu(v3(a.x, la, a.z)), 0, (ya-la)*8, f); vert(w, nw*4+1, wu(v3(b.x, lb, b.z)), 64, (yb-lb)*8, f); vert(w, nw*4+2, wu(v3(a.x, ya, a.z)), 0, 0, f); vert(w, nw*4+3, wu(v3(b.x, yb, b.z)), 64, 0, f); nw++;
            }
            float dk = arena_deck(t); if (dk < 0) continue; const float TH = .5f; uint32_t lit = AR->tint ? dk > 1.5f*STOREY ? rgba(255, 150, 90, 255) : rgba(255, 232, 150, 255) : dk > 1.5f*STOREY ? rgba(150, 232, 236, 255) : rgba(255, 214, 140, 255), und = rgba(96, 98, 118, 255);          // a deck: top, underside, and an edge where it ends
            for (int a = 0; a < 4; a++) { V3 o = v3(m.x+(a & 1 ? h : -h), dk, m.z+(a & 2 ? -h : h)); vert(v, n*4+a, wu(o), a & 1 ? 64 : 0, a & 2 ? 0 : 64, lit); vert(w, nw*4+a, wu(v3(o.x, dk-TH, m.z+(a & 2 ? h : -h))), a & 1 ? 64 : 0, a & 2 ? 0 : 64, und); } n++; nw++;
            if (arena_lanes(t)) for (int l = -1; l <= 1; l += 2) { V3 f = arena_along(t) ? v3(l, 0, 0) : v3(0, 0, l), r = v3(-f.z, 0, f.x), o = add(v3(m.x, dk+.05f, m.z), mul(r, h*.45f)); for (int a = 0; a < 4; a++) vert(e, ne*4+a, wu(add(o, add(mul(r, (a & 1 ? 1 : -1)*h*.34f), mul(f, (a & 2 ? 1 : -1)*h*.6f)))), a & 1 ? 32 : 0, a & 2 ? 32 : 0, 0xFFFFFFFF); ne++; }
            for (int d = 0; d < 4; d++) {
                int x = i+DX[d], z = j+DZ[d]; if (x < 0 || z < 0 || x >= GRID || z >= GRID || fabsf(arena_deck(z*GRID+x)-dk) < .1f) continue; V3 s = v3(DZ[d] ? DZ[d] : 0, 0, DX[d] ? -DX[d] : 0), c0 = v3(m.x+DX[d]*h, dk, m.z+DZ[d]*h); V3 oo = add(c0, v3(DX[d]*.1f, 0, DZ[d]*.1f)); if (fabsf(arena_h(oo.x, oo.z, -99, NULL)-dk) < .3f) continue;
                V3 a = mad(c0, s, -h), b = mad(c0, s, h), u = v3(0, -TH, 0); uint32_t f = AR->tint ? dk > 1.5f*STOREY ? rgba(255, 120, 60, 255) : rgba(255, 210, 90, 255) : rgba(255, 190, 90, 255); vert(w, nw*4, wu(add(a, u)), 0, 6, f); vert(w, nw*4+1, wu(add(b, u)), 64, 6, f); vert(w, nw*4+2, wu(a), 0, 0, f); vert(w, nw*4+3, wu(b), 64, 0, f); nw++;
            }
        }
        soup_split(&c->b[M_ROAD][0], v, n); soup_split(&c->b[M_WALL][0], w, nw); soup(&c->b[M_VERGE][0], u_, nu); for (int l = 1; l < 3; l++) { c->b[M_VERGE][l] = c->b[M_VERGE][0]; c->b[M_ROAD][l] = c->b[M_ROAD][0]; c->b[M_WALL][l] = c->b[M_WALL][0]; }
        if (ne) { rspq_block_begin(); rspq_block_run(tx_pad); t3d_vert_load(e, 0, ne*4); t3d_quad_draw_unindexed(0, ne); t3d_tri_sync(); c->spec = rspq_block_end(); c->nspec = ne*2; }
        c->c = v3((cx-1.5f)*4*TILE, 4, (cz-1.5f)*4*TILE); c->r = 3.2f*TILE; rs = cz*77+cx*13+id*991+5; rn(); rn(); rn(); qn = 0; if (cx == 0 || cx == 3 || cz == 0 || cz == 3) for (int k = 0; k < 2; k++) { V3 o = v3((cx-1.5f)*4*TILE, -.5f, (cz-1.5f)*4*TILE), d = norm(v3(cx == 0 ? -1 : cx == 3 ? 1 : 0, 0, cz == 0 ? -1 : cz == 3 ? 1 : 0)); o = add(mad(o, d, 4*TILE+4+rn()*16), v3((rn()-.5f)*24, 0, (rn()-.5f)*24)); if (fabsf(o.x) < 8*TILE+12 && fabsf(o.z) < 8*TILE+12) continue; V3 q = fabsf(d.x) > .5f ? v3(-d.x, 0, 0) : v3(0, 0, -d.z); if (AR->tint) toy_blocks(o); else scene_prop(o, norm(q)); }
        int nt = quads_end(&c->b[M_PROPS][1]); if (nt) { c->pc = lerp3(qlo, qhi, .5f); c->pr = len(sub(qhi, qlo))*.5f; }
    }
    build_sky(); mini_build(); rspq_flush();
}

static V3 vf, vr, vu; static float tx, ty, kx, ky;
static inline bool seen(V3 d, float r) { float z = dot(d, vf); return z > -r && fabsf(dot(d, vr)) < z*tx+r*kx && fabsf(dot(d, vu)) < z*ty+r*ky; }         // is a ball in the picture? d is from the camera
static void piece_draw(const Piece *p) {
    for (; p; p = p->next) {
        const V3 e = CAM.pos; if (!seen(sub(p->c, e), p->r)) continue; const Plane *q = p->pl;
        #define SHOWS(a) (dot((a).n, e) > (a).d)
        if (p->ns) { bool up = false; for (int k = 0; k < p->ns; k++) { int n = p->np[k], i = 0; while (i < n && !SHOWS(q[i])) i++; q += n; if (i == n) continue; if (!up) { up = true; t3d_vert_load(p->v, 0, (p->nv+1) & ~1); } t3d_tri_draw_strip_and_sync(p->ix[k], p->ni[k]); stat_tris += p->nt[k]; } continue; }
        int n = p->nv/4, a = -1, b = 0; for (int i = 0; i <= n; i++) {
            bool on = false; if (i < n) { int m = p->np[i]; on = m && (SHOWS(q[0]) || (m > 1 && SHOWS(q[1]))); q += m; }
            if (a >= 0 && (i == n || i-b >= 2 || (on && i-a >= 17))) { t3d_vert_load(p->v+a*2, 0, (b-a+1)*4); t3d_quad_draw_unindexed(0, b-a+1); stat_tris += (b-a+1)*2; a = -1; } if (on) { if (a < 0) a = i; b = i; }
        }
    }
}
// The ground cut to what the camera sees: a few rows from the bottom of the picture to the horizon. A plain grid passes under and beside the camera, and every triangle that does has to be cut up
// by the graphics chip: that was a third of all the cutting. Where the camera leans more than a little (walls, upside down) the grid is drawn.
static bool ground_fit(V3 f, float fh, float t, float ta, V3 O) {
    float H = CAM.pos.y-O.y, dn = -f.y+t*fh, up = fh+t*f.y; if (dn <= .01f) return true; if (up <= .02f) return false; float d = H*up/dn*.97f; if (d > 460) return true; if (d*fh-H*f.y < .7f) return false;
    static const float ROW[2][6] = {{30, 75, 150, 330, 470}, {60, 180, 330, 470}}; const float *row = ROW[nviews > 2]; V3 h = v3(f.x/fh, 0, f.z/fh), r = v3(-h.z, 0, h.x), c = v3(CAM.pos.x-O.x, 0, CAM.pos.z-O.z);
    T3DVertPacked *v = gfx_verts(12); if (!v) return false; int n = 0;
    for (int i = -1; i < 5 && (i < 0 || row[i] > 0); i++) { if (i >= 0) { if (row[i] < d*1.15f) continue; d = row[i]; } float w = ta*(d*fh-H*f.y)*1.04f; uint32_t k = 0xFFFFFF00 | (int)(255*(1-smooth((d*1.06f-30)/300))); bool tex = d < 400;
        for (int e = 0; e < 2; e++) { V3 p = add(mad(c, h, d), mul(r, e ? w : -w)); vert(v, n++, wu(mul(p, .5f)), tex ? p.x*2 : 0, tex ? p.z*2 : 0, k); } }
    t3d_vert_load(v, 0, n); for (int i = 0; i+3 < n; i += 2) { t3d_tri_draw(i, i+1, i+2); t3d_tri_draw(i+2, i+1, i+3); stat_tris += 2; } t3d_tri_sync(); return true;
}
void world_draw(void) {
    V3 X = v3(1, 0, 0), Y = v3(0, 1, 0), Z = v3(0, 0, 1), f = norm(sub(CAM.at, CAM.pos)); bool sp = nviews > 1; float far = (nviews > 2 ? mixf(theme_id == 7 ? 64 : 54, theme_id == 7 ? 185 : 165, detail) : sp ? mixf(100, 250, detail) : mixf(180, 420, detail))*th->far, ls = nviews > 2 ? .32f : sp ? .62f : 1;
    if (!(off & OFF_SKY)) {
        rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_zbuf(false, false); rdpq_mode_end(); t3d_fog_set_enabled(false); t3d_state_set_drawflags(FL_PLAIN); t3d_matrix_push(gfx_mat(X, Y, Z, CAM.pos, 1));
        float fh = sqrtf(f.x*f.x+f.z*f.z), lim = fh > .9f && CAM.up.y > .85f ? cosf(fminf(PI, atanf(tanf(CAM.fov*(PI/360))*vw->asp)*1.12f+PI/SIDES+.06f)) : -2;
        float th_ = tanf(CAM.fov*(PI/360)); float ln = fabsf(norm(cross(f, CAM.up)).y), tw = th_*(1+ln*vw->asp), ta = th_*(vw->asp+ln); bool level = ln < .2f && CAM.up.y > 0 && fh > .3f; int dm = (nviews > 2)+(level && atan2f(f.y, fh)+atanf(tw) < .4f ? 2 : 0);          // ln: how far the camera leans; tw, ta: the picture's half height and width with that
        for (int i = 0; i < SIDES; i++) { float a = (i+.5f)*2*PI/SIDES; if (fm_sinf(a)*f.x+fm_cosf(a)*f.z >= lim*fh) { rspq_block_run(dome[dm][i]); stat_tris += 14-(dm & 1 ? 4 : 0)-(dm & 2); if (cloud[i] && nviews < 3) { rspq_block_run(cloud[i]); stat_tris += 6; } } }
        V3 sd = norm(v3(th->sund[0], th->sund[1]*.55f, th->sund[2])); if (dot(sd, f) > .35f) { mode_blend(false, true); i4_tex(tx_glow); rspq_block_run(sun); }
        float fl = anim_no*(1/30.f)*th->flow; V3 O = v3(floorf(CAM.pos.x/16)*16+fmodf(fl, 16), -.3f, floorf(CAM.pos.z/16)*16+fmodf(fl*.6f, 16)); bool fit = level && CAM.pos.y > .5f; t3d_matrix_set(gfx_mat(X, Y, Z, O, fit ? 2 : 1), true); rdpq_set_fog_color(RGBA32(th->fog[0], th->fog[1], th->fog[2], 255)); mode_tex(false, false); t3d_fog_set_enabled(false); rspq_block_run(tx_ground); if (!fit || !ground_fit(f, fh, tw, ta, O)) { if (fit) t3d_matrix_set(gfx_mat(X, Y, Z, O, 1), true); rspq_block_run(nviews > 2 ? ground2 : ground); stat_tris += nviews > 2 ? 18 : 50; } t3d_matrix_pop(1);
    } else { gfx_full(); gfx_view(vw->id); hud_mode(); fill(vw->x0, vw->y0, vw->x1, vw->y1, RGBA32(th->fog[0], th->fog[1], th->fog[2], 255)); rdpq_set_fog_color(RGBA32(th->fog[0], th->fog[1], th->fog[2], 255)); }
    sec(SEC_SKY);
    rspq_flush(); vf = f; vr = norm(cross(f, CAM.up)); vu = cross(vr, f); ty = tanf(CAM.fov*(PI/360)); tx = ty*vw->asp; kx = sqrtf(1+tx*tx); ky = sqrtf(1+ty*ty);
    static struct { float d; int16_t i; uint8_t l, road, prop; } it[MAXC]; int n = 0; float pfar = nviews > 2 ? 3+(theme_id == 7 ? 62 : theme_id ? 44 : 32)*detail : far*(nviews > 1 ? .25f+.42f*detail : .42f+.36f*detail);
    for (int i = 0; i < nch; i++) {
        Chunk *c = &ch[i]; V3 d = sub(c->c, CAM.pos); float q = sqrtf(dot(d, d)); if (q > far+c->r+40) continue; bool road = q < far+c->r && seen(d, fmaxf(c->r, c->vr)); int prop = 0; if (!(off & OFF_SCENE) && c->pr > 0 && ((nviews > 2 ? q-14 : q-c->r) < pfar || (c->big && q-c->r < (nviews > 2 ? 42 : 60))) && seen(sub(c->pc, CAM.pos), c->pr)) prop = (q-c->pr < (nviews > 2 ? -30 : (14+56*detail)*ls) || !c->b[M_PROPS][2] ? 2 : 4) | (q-c->r < 70*ls || c->big); if (!road && !prop) continue;
        float e = fmaxf(0, q-c->r); it[n].d = q; it[n].i = i; it[n].l = e < (12+28*detail)*ls ? 0 : e < (40+75*detail)*ls ? 1 : 2; it[n].road = road; it[n++].prop = prop;
    }
    for (int i = 1; i < n; i++) { __typeof__(it[0]) a = it[i]; int k = i; while (k && it[k-1].d > a.d) { it[k] = it[k-1]; k--; } it[k] = a; }        // near first: what is hidden costs less
    t3d_fog_set_range(far*.45f*WU, far*.97f*WU); T3DMat4FP *m0 = gfx_mat(X, Y, Z, v3(0, 0, 0), 1); t3d_matrix_push(m0); rspq_block_run(mo_tex); t3d_fog_set_enabled(true);
    for (int m = 0; m < M_SOLID; m++) { int last = -1; for (int k = 0; k < n; k++) { Chunk *c = &ch[it[k].i]; int l = it[k].l; if (!it[k].road || !c->b[m][l]) continue; if (l != last) { t3d_tri_sync(); rspq_block_run(tx_up[m][l]); last = l; } piece_draw(c->b[m][l]); } }
    t3d_tri_sync(); rspq_block_run(mo_shade); bool posts = nviews < 3 && !(off & OFF_SCENE), more = nviews == 1 && !(off & OFF_SCENE) && detail > .4f;
    for (int k = 0; k < n; k++) { Chunk *c = &ch[it[k].i]; if (it[k].road) piece_draw(c->b[M_SOLID][it[k].l]); if (it[k].prop & 2) piece_draw(c->b[M_PROPS][1]); if (it[k].prop & 4) piece_draw(c->b[M_PROPS][2]); if (it[k].prop & 1) piece_draw(c->b[M_PROPS][0]); for (int m = 0; m < 2; m++) if (c->ring[m] && it[k].prop) { V3 d = sub(c->rp[m], CAM.pos); if (fabsf(dot(d, vf)) > 2.2f || dot(d, d) > 90) piece_draw(c->ring[m]); } if (c->veil && it[k].prop & 1) { const Kart *q = &K[rider(vw->id)]; if (!q->g.rib || q->g.s < VEIL_AT(&T.r[q->g.rib])-1.5f) piece_draw(c->veil); }          /* gone once the kart is through, so that it never fills the picture */ if (more && it[k].d < pfar) piece_draw(c->more); if (posts && it[k].road && it[k].d-c->r < (nviews > 1 ? 26 : 32+26*detail)) piece_draw(c->post); }
    t3d_tri_sync();
    rspq_block_run(mo_decal); for (int k = 0; k < n; k++) { Chunk *c = &ch[it[k].i]; if (it[k].road && c->spec && it[k].d < far*.6f) { rspq_block_run(c->spec); stat_tris += c->nspec; } }
    t3d_matrix_pop(1); sec(SEC_TRACK);
}
