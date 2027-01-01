// Tracks are lists of road pieces, turned into evenly spaced cross-sections when a track is loaded.
#include "core.h"
Track T;
enum { OP_ROAD, OP_HILL, OP_LOOP, OP_GAP };
// yaw: degrees to the right; pitch: degrees up; roll: the bank at the end of the piece, positive leans into a right turn
#define ST(l, ...) { .op = OP_ROAD, .len = l, __VA_ARGS__ }
#define RT(l, a, ...) { .op = OP_ROAD, .len = l, .yaw = a, __VA_ARGS__ }
#define LT(l, a, ...) { .op = OP_ROAD, .len = l, .yaw = -(a), __VA_ARGS__ }
#define UP(l, h, ...) { .op = OP_HILL, .len = l, .dy = h, __VA_ARGS__ }
#define KICK(l, a, ...) { .op = OP_ROAD, .len = l, .pitch = a, __VA_ARGS__ }
#define LOOP(r, sh, ...) { .op = OP_LOOP, .len = r, .shift = sh, __VA_ARGS__ }
#define GAP(l, h, ...) { .op = OP_GAP, .len = l, .dy = h, __VA_ARGS__ }      // the road starts again l metres on, h higher, level
#define BST .fl = F_BOOST
#define CP .fl = F_CP
#define WALLS .fl = F_W

#define TUBE .fl = F_MAG | F_W
#define BL .ob = -1
#define BR .ob = 1
#define BM .ob = 2
#define BS .ob = 3

// A bend of 90 degrees is flat out at about 160 m, a lift at 100, a drift at 60. Every track has one idea and one moment to remember.
static const Seg t0[] = { ST(90), ST(15, BST), ST(40), RT(125, 80, .roll = 14, WALLS), ST(50), LT(125, 90, .roll = -16, WALLS), ST(5, CP), UP(90, 10), ST(20, BST), ST(30), KICK(18, 9), GAP(50, -3), ST(70), ST(5, CP), LT(110, 90, .roll = -14, WALLS), ST(50), RT(80, 70, .roll = 10, WALLS), ST(20, BST), ST(90) };
static const Seg t1[] = { ST(80), RT(50, 45, .w = 16), LT(85, 90), RT(85, 90), LT(50, 45), ST(5, CP), ST(20, BST), ST(40), ST(55, BL), ST(55, BR), ST(55, BL), ST(30), RT(75, 90, .roll = 8), ST(5, CP), ST(40), LT(55, 60), RT(55, 60), LT(55, 60), ST(20, BST), ST(50), ST(60, BM), ST(90) };
static const Seg t2[] = { ST(90), UP(110, 18), ST(20, BST), LT(110, 90, .roll = -14), ST(40), RT(65, 85, .roll = 10), ST(5, CP), ST(40), LT(60, 85, .w = 12), ST(20, BST), ST(50, .w = 14), KICK(22, 10), GAP(60, 0), ST(60), ST(5, CP), LT(120, 110, .roll = -18), UP(90, -10), RT(60, 90, .roll = 10), ST(40), UP(80, -6), ST(20, BST), ST(100) };
static const Seg t3[] = { ST(100), ST(25, BST), ST(30), LOOP(18, 20), ST(50), ST(5, CP), RT(120, 110, .roll = 24, WALLS), ST(20, BST), ST(30), LOOP(20, -20), LOOP(20, -20), ST(5, CP), ST(30), LT(130, 130, .roll = -28, WALLS), ST(20, BST), UP(90, 12), KICK(18, 8), GAP(70, -12), ST(80), LT(70, 60, .roll = -10), ST(100) };
static const Seg t4[] = { ST(90), ST(25, BST), UP(80, 8), KICK(20, 13), GAP(80, 0), ST(80), ST(5, CP), RT(110, 90, .roll = 16, WALLS), ST(25, BST), ST(30), KICK(22, 15), GAP(90, 6), ST(60), KICK(18, 8), GAP(70, -14), ST(80), ST(5, CP), LT(110, 100, .roll = -18, WALLS), ST(30, BST), ST(50), KICK(28, 20), GAP(125, 0, .w = 18), ST(140, .w = 14) };
static const Seg t5[] = { ST(90, .w = 18), RT(75, 120, WALLS), ST(60), LT(75, 130, WALLS), ST(5, CP), ST(20, BST), ST(60), RT(95, 180, .roll = 8, WALLS), ST(5, CP), ST(70), LT(65, 90, WALLS), RT(65, 90, WALLS), LT(65, 90, WALLS), ST(5, CP), ST(20, BST), ST(70), LT(90, 120, .roll = -10, WALLS), ST(110, .w = 14) };
static const Seg t6[] = { ST(80), RT(80, 70, .roll = 12, WALLS), ST(40, .fl = F_ICE), LT(130, 90, .roll = -20, .w = 20, .fl = F_ICE | F_W), ST(40, .w = 16), ST(5, CP), ST(20, BST), UP(100, 12, .fl = F_ICE), RT(130, 100, .roll = 22, .w = 20, .fl = F_ICE | F_W), LT(120, 90, .roll = -20, .fl = F_ICE | F_W), ST(5, CP), ST(40, .w = 14), LT(50, 70), RT(50, 70), ST(20, BST), ST(40), KICK(20, 10), GAP(60, -4), ST(80, .fl = F_ICE | F_W, .w = 18), RT(150, 120, .roll = 25, .w = 20, .fl = F_ICE | F_W), UP(70, -8, WALLS, .w = 14), ST(90) };
static const Seg t7[] = { ST(60, WALLS, .w = 11), ST(25, .fl = F_BOOST | F_W), UP(140, 30, TUBE), RT(110, 100, .roll = 60, TUBE), LT(120, 130, .roll = -65, TUBE), ST(5, .fl = F_CP | F_MAG | F_W), UP(90, -8, TUBE, .roll = 0), ST(25, .fl = F_BOOST | F_W), RT(130, 160, .roll = 72, TUBE), LT(120, 90, .roll = -60, TUBE), ST(5, .fl = F_CP | F_MAG | F_W), UP(80, -10, TUBE, .roll = 0), LT(140, 170, .roll = -75, TUBE), RT(110, 80, .roll = 50, TUBE), UP(100, -12, TUBE, .roll = 0), ST(25, .fl = F_BOOST | F_W), ST(90, WALLS, .w = 14) };
static const Seg t8[] = { ST(70), UP(120, 26), RT(55, 80, .w = 12), ST(50), LT(50, 80), ST(30, .w = 10), RT(45, 60), LT(45, 60), ST(5, CP), ST(20, BST), ST(40), KICK(16, 7), GAP(45, 0, .w = 14), ST(60, .w = 12), LT(65, 120), ST(5, CP), ST(50, BR), ST(45, BL), UP(70, 6), LT(60, 55), ST(30, .w = 9), ST(40), ST(20, BST), ST(30), KICK(16, 6), GAP(140, -32, .w = 18), ST(170, .w = 14) };
static const Seg t9[] = { ST(90), ST(25, BST), UP(100, 14), ST(15, .fl = F_MAG), ST(150, .roll = 360, .fl = F_MAG), ST(20, .fl = F_MAG), ST(5, CP), RT(100, 90, .roll = 18), ST(20, BST), ST(20, .fl = F_MAG), LT(80, 40, .roll = -100, .fl = F_MAG), LT(100, 90, .roll = -110, .fl = F_MAG), LT(80, 40, .roll = 0, .fl = F_MAG), ST(5, CP), ST(40), UP(90, 10),
    ST(25, BST), ST(20, .fl = F_MAG), RT(130, 60, .roll = 180, .fl = F_MAG), RT(100, 60, .roll = 180, .fl = F_MAG), RT(130, 60, .roll = 360, .fl = F_MAG), ST(5, CP), UP(130, -20), ST(30), LOOP(20, -20), ST(110) };
static const Seg t10[] = { ST(90), ST(25, BST), ST(20), RT(50, 20, .roll = 60, WALLS), RT(130, 150, .roll = 72, WALLS), RT(50, 20, .roll = 0, WALLS), ST(60), ST(5, CP), ST(20, BST), LT(50, 20, .roll = -60, WALLS), LT(150, 180, .roll = -76, WALLS), LT(50, 20, .roll = 0, WALLS), ST(5, CP), UP(100, 21), ST(25, BST), RT(50, 20, .roll = 65, WALLS), RT(90, 80, .roll = 70, WALLS), LT(100, 0, .roll = -70, WALLS), LT(90, 80, .roll = -70, WALLS), LT(50, 20, .roll = 0, WALLS), KICK(16, 6), GAP(110, -21), ST(110) };
static const Seg t11[] = { ST(80), UP(120, 24), RT(65, 80, .roll = 12), ST(5, CP), ST(20, BST), ST(40), KICK(18, 9), GAP(60, -4), ST(50), LT(90, 160, .roll = -28), ST(5, CP), ST(45, BL), ST(45, BR), UP(100, 14), RT(60, 90, .roll = 10), ST(20, BST), RT(60, 90, .roll = 10), UP(110, -20), ST(5, CP), ST(20, BST), ST(30), LOOP(19, 20), ST(30), LT(120, 110, .roll = -30, WALLS), ST(50, .roll = 0, WALLS), RT(50, 70), LT(50, 70), ST(20, BST), ST(40), KICK(22, 10), GAP(98, -12, .w = 16), ST(160, .w = 14) };
static const Seg t12[] = { ST(70), RT(45, 85, .w = 13), ST(40), LT(45, 85), LT(45, 90), ST(50), RT(50, 100), ST(5, CP), ST(15, BST), UP(80, 10), RT(42, 90), RT(42, 90), ST(60), LT(42, 90), LT(42, 90), ST(5, CP), ST(45, BM), ST(40, BL), UP(80, -10), RT(45, 45), LT(50, 90), RT(50, 90), LT(45, 45), ST(20, BST), ST(5, CP), RT(55, 130), ST(60), LT(55, 100), ST(40), RT(45, 70), ST(90) };
static const Seg t13[] = { ST(80), ST(25, BST), UP(180, 28), ST(30, BST), KICK(16, 6), GAP(165, -24, .w = 20), ST(100, .w = 16), ST(5, CP), RT(90, 90, .roll = 14, WALLS), ST(25, BST), UP(150, 20), KICK(24, 18), GAP(130, 0, .w = 18), ST(50), ST(5, CP), LT(90, 90, .roll = -14, WALLS), ST(25, BST), KICK(20, 12), GAP(75, 4), ST(25, BST), KICK(20, 12), GAP(90, -8), ST(50), ST(5, CP), LT(100, 90, .roll = -16, WALLS), ST(30, BST), ST(40), KICK(28, 22), GAP(225, -26, .w = 22), ST(190, .w = 14) };
static const Seg t14[] = { ST(90), ST(20, BST), LOOP(19, 20), ST(20, BST), UP(100, 16), RT(120, 120, .roll = 40, WALLS), ST(30, .roll = 0), ST(5, CP), KICK(22, 12), GAP(64, 1), ST(60), LT(50, 90, .w = 12), ST(35), LT(50, 90), ST(20, BST), ST(20, .fl = F_MAG, .w = 14), ST(150, .roll = -360, .fl = F_MAG), ST(5, CP),
    UP(110, -14), RT(130, 100, .roll = 22, .w = 20, .fl = F_ICE | F_W), ST(5, CP), ST(45, BL, .w = 14), ST(45, BR), ST(25, BST), LT(50, 20, .roll = -60, WALLS), LT(140, 160, .roll = -74, WALLS), LT(50, 20, .roll = 0, WALLS), ST(5, CP), RT(50, 80, .w = 12), LT(50, 80), ST(25, BST), ST(30, .w = 14), LOOP(19, -20), ST(20, BST), UP(70, 10), KICK(22, 12), GAP(110, -17, .w = 18), ST(130, .w = 14) };
static const Seg t15[] = { ST(90), ST(20, BST), ST(50), ST(60, BS), ST(30), RT(110, 90, .roll = 14, WALLS), ST(40), ST(60, BS, .w = 16), ST(30), ST(5, CP), LT(80, 100, WALLS), ST(20, BST), ST(60), ST(60, BS), ST(60, BS), ST(30), RT(75, 90, .roll = 8, WALLS), ST(5, CP), UP(90, 12), ST(20, BST), ST(30), KICK(18, 9), GAP(60, -6), ST(90, .w = 18), ST(60, BS), ST(30), LT(110, 90, .roll = -14, WALLS), ST(100, .w = 14) };
static const Seg t16[] = { ST(80), ST(20, BST), RT(65, 90), UP(100, -12), LT(65, 100), ST(40), ST(5, CP), UP(120, -16), RT(130, 180, .roll = 30, WALLS), ST(20, BST, .roll = 0), KICK(16, 6), GAP(60, -10, .w = 18), ST(90, .w = 14), ST(5, CP), LT(60, 90), RT(60, 90), ST(50), ST(60, BS), UP(90, -6), ST(20, BST), LT(110, 100, .roll = -16, WALLS), ST(100) };
static const Seg t17[] = { ST(90), ST(25, BST), UP(140, 34), LT(90, 90, .roll = -14, WALLS), ST(25, BST), KICK(24, 16), GAP(120, -10, .w = 18), ST(100, .w = 14), ST(5, CP), LOOP(19, 20), ST(50), RT(50, 20, .roll = 60, WALLS), RT(130, 150, .roll = 72, WALLS), RT(50, 20, .roll = 0, WALLS), ST(25, BST), ST(50), ST(60, BS), ST(40), ST(5, CP),
    LT(55, 90), RT(55, 90), ST(20, BST), KICK(20, 10), GAP(90, -14, .w = 18), ST(90, .w = 14), LOOP(20, -20), ST(20, BST), LT(120, 100, .roll = -20, WALLS), ST(100) };
static const Seg t18[] = { ST(90), ST(25, BST), ST(20, .fl = F_MAG), ST(150, .roll = 360, .fl = F_MAG), ST(20, .fl = F_MAG), ST(5, CP), RT(110, 100, .roll = 18, WALLS), ST(20, BST), KICK(18, 9), GAP(70, 0, .w = 18), ST(70, .w = 14), ST(5, CP), LT(120, 120, .roll = -24, WALLS), ST(40), ST(60, BS), UP(110, 16), ST(20, BST), RT(60, 90), ST(20, .fl = F_MAG), ST(150, .roll = -360, .fl = F_MAG), ST(20, .fl = F_MAG), ST(5, CP), LT(100, 90, .roll = -16, WALLS), ST(110) };
static const Seg t19[] = { ST(80), ST(25, BST), KICK(24, 16), GAP(120, 0, .w = 18), ST(80, .w = 14), ST(5, .fl = F_CP | F_W), RT(110, 100, .roll = 60, TUBE), LT(120, 130, .roll = -65, TUBE), UP(90, -10, TUBE, .roll = 0), ST(25, .fl = F_BOOST | F_W), LOOP(20, 20), ST(40), ST(5, CP), ST(20, .fl = F_MAG), RT(130, 60, .roll = 180, .fl = F_MAG), RT(100, 60, .roll = 180, .fl = F_MAG), RT(130, 60, .roll = 360, .fl = F_MAG), ST(30), ST(5, CP),
    ST(25, BST), LT(90, 90, .roll = -12, WALLS), ST(40), ST(55, BS), ST(30), ST(20, BST), KICK(20, 12), GAP(100, -20, .w = 18), ST(130, .w = 14) };
#define TR(n, th, st, y, s) { n, th, st, y, s, sizeof(s)/sizeof(Seg) }
const TrackDef TRACKS[NTRK] = {        // four in a row make a cup. Themes: meadow, desert, night, snow, volcano, space
    TR("FIRST GEAR", 0, 1, .25f, t0), TR("ZIGZAG", 0, 1, .25f, t1), TR("HIGH ROAD", 0, 1, .25f, t2), TR("LOOPER", 1, 2, .25f, t3),
    TR("AIR MAIL", 1, 2, .25f, t4), TR("DRIFT SCHOOL", 1, 2, .25f, t5), TR("COLD SNAP", 3, 2, .25f, t6), TR("PENDULUM", 4, 3, .25f, t15),
    TR("BOBSLED", 3, 3, .25f, t7), TR("CLIFFHANGER", 0, 3, .25f, t8), TR("WALL OF DUST", 1, 3, .25f, t10), TR("EMBER FALLS", 4, 3, 48, t16),
    TR("MAGNETICA", 2, 4, .25f, t9), TR("NIGHT SHIFT", 2, 4, .25f, t11), TR("STARGAZER", 5, 4, 40, t18), TR("SWITCHBLADE", 0, 4, .25f, t12),
    TR("LEAP OF FAITH", 3, 5, .25f, t13), TR("ERUPTION", 4, 5, .25f, t17), TR("ZERO G", 5, 5, 60, t19), TR("HYPERLINE", 2, 5, .25f, t14),
};

typedef struct { V3 p; float yaw, pitch, roll, hw, s; } Turtle;
static void dirs(const Turtle *q, V3 *t, V3 *r, V3 *n) {
    float cp = cosf(q->pitch), sp = sinf(q->pitch), cy = cosf(q->yaw), sy = sinf(q->yaw);
    *t = v3(cp*sy, sp, cp*cy); V3 u = v3(-sp*sy, cp, -sp*cy), rr = cross(*t, u);
    float c = cosf(q->roll), s = sinf(q->roll);         // a right bank drops the right side
    *r = mad(mul(rr, c), u, -s); *n = mad(mul(u, c), rr, s);
}
static void put(const Turtle *q, int fl) {
    if (T.n >= MAXS) return;
    Smp *s = &T.s[T.n++]; s->p = q->p; if (!(fl & F_MAG)) s->p.y += fabsf(sinf(q->roll))*q->hw; dirs(q, &s->t, &s->r, &s->n); s->hw = q->hw; s->s = q->s; s->fl = fl; s->ob = 0;
}

void track_build(int id) {
    const TrackDef *d = &TRACKS[id]; Turtle q = {{0, d->y0, 0}, 0, 0, 0, 7, 0};
    T.id = id; T.n = T.ncp = 0;
    put(&q, F_W);
    for (int k = 0; k < 6; k++) { q.p.z += 5; q.s += 5; put(&q, 0); }      // a stretch behind the start line
    T.start = T.n-1;
    for (int i = 0; i < d->nseg; i++) {
        Seg seg = d->seg[i], *g = &seg; if (g->op == OP_LOOP) g->fl |= F_W; T.s[T.n-1].fl = g->fl;
        if (g->fl & F_CP) T.cp[T.ncp++] = T.n-1;
        float L = g->op == OP_LOOP ? 2*PI*g->len : g->len, r0 = q.roll, r1 = g->fl & F_CP ? r0 : g->roll*(PI/180), w0 = q.hw, w1 = g->w ? g->w*.5f : q.hw, y0 = q.yaw, p0 = q.pitch, a = g->op == OP_LOOP ? .06f : .22f;
        if (g->op == OP_GAP) {
            V3 t = v3(sinf(q.yaw), 0, cosf(q.yaw)), from = q.p; int n = ceilf(L/6);
            float sl = tanf(q.pitch)*L;                                  // the flight path: leaves along the ramp, comes down level with the landing
            T.s[T.n-1].fl = F_GAP;
            for (int k = 1; k <= n; k++) {
                float u = (float)k/n; q.p = mad(from, t, L*u); q.p.y = from.y+sl*u+(g->dy-sl)*u*u; q.s += L/n;
                q.pitch = k == n ? 0 : atanf((sl+2*(g->dy-sl)*u)/L); q.hw = mixf(w0, w1, u); put(&q, k == n ? 0 : F_GAP);
            }
            q.pitch = 0; continue;
        }
        bool bend = g->yaw || g->pitch || g->op != OP_ROAD || r1 != r0;
        int n = ceilf(L/(g->op == OP_LOOP ? 3 : bend ? 4.5f : 7)); if (n < 1) n = 1;
        float dy = -g->yaw*(PI/180), dp = g->op == OP_LOOP ? 2*PI : g->pitch*(PI/180), ds = L/n/8;
        for (int k = 0; k < n; k++) {
            for (int j = 0; j < 8; j++) {
                float u = (k+(j+.5f)/8)/n, e = u < a ? u*u/(2*a) : u > 1-a ? 1-a-(1-u)*(1-u)/(2*a) : u-a/2; e /= 1-a;      // eased curvature
                q.yaw = y0+dy*e; float st = ds;
                if (g->op == OP_HILL) { float sl = g->dy*6*u*(1-u)/L; q.pitch = atanf(sl); st = ds*sqrtf(1+sl*sl); } else q.pitch = p0+dp*e;
                q.roll = 0; V3 t, r, nn; dirs(&q, &t, &r, &nn);
                q.p = mad(mad(q.p, t, st), r, g->shift*(1/(float)(n*8))); q.s += st;
            }
            float u = (k+1.f)/n; q.roll = mixf(r0, r1, smooth(u)); q.hw = mixf(w0, w1, smooth(u));
            if (k == n-1) { q.yaw = y0+dy; q.pitch = g->op == OP_HILL || g->op == OP_LOOP ? 0 : p0+dp; }
            put(&q, g->fl & ~(k ? F_CP : 0)); if (k == n-1 && g->ob) T.s[T.n-1].ob = g->ob;
        }
        if (fabsf(q.roll) > 6.2f) q.roll = 0;
        if (g->fl & F_CP) T.s[T.n-1].fl = 0;
    }
    int fin = T.n-10; for (int k = 0; k < 22; k++) { V3 d, r, n; dirs(&q, &d, &r, &n); q.p = mad(q.p, d, 7); q.s += 7; put(&q, F_W); }    // the finish line, then room to stop
    // banks turn about their low edge, which moves the middle: put the directions and distances right
    for (int i = 0; i < T.n; i++) {
        int a = i && !(T.s[i-1].fl & F_GAP && !(T.s[i].fl & F_GAP)) ? i-1 : i, b = i < T.n-1 && !(T.s[i].fl & F_GAP && !(i && T.s[i-1].fl & F_GAP)) ? i+1 : i;
        Smp *s = &T.s[i]; s->t = norm(sub(T.s[b].p, T.s[a].p)); s->r = norm(mad(s->r, s->t, -dot(s->r, s->t))); s->n = cross(s->r, s->t);
        s->s = i ? T.s[i-1].s+len(sub(s->p, T.s[i-1].p)) : 0;
    }
    float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f;                   // centred, because the graphics chip has few bits for positions
    for (int i = 0; i < T.n; i++) { V3 p = T.s[i].p; x0 = fminf(x0, p.x); x1 = fmaxf(x1, p.x); z0 = fminf(z0, p.z); z1 = fmaxf(z1, p.z); }
    for (int i = 0; i < T.n; i++) { T.s[i].p.x -= (x0+x1)*.5f; T.s[i].p.z -= (z0+z1)*.5f; }
    T.fin = fin;
    T.s[T.fin].fl = F_FIN | F_W; for (int i = T.fin+1; i < T.n; i++) T.s[i].fl = F_W;
    T.len = T.s[T.fin].s-T.s[T.start].s;
    // how fast each place can be taken, then backwards so that braking starts early enough
    for (int i = T.n-1; i >= 0; i--) {
        float v = 200;
        if (i < T.n-1 && i > 0 && !(T.s[i].fl & F_GAP)) {
            const Smp *a = &T.s[i-1], *b = &T.s[i+1]; float ds = b->s-a->s, k = dot(sub(b->t, a->t), T.s[i].r)/ds, g = -26*T.s[i].r.y*(k > 0 ? 1 : -1), G = (T.s[i].fl & F_ICE ? 38 : 92)+g;
            if (fabsf(k) > .001f) v = sqrtf(fmaxf(G, 8)/fabsf(k));
        }
        if (i < T.n-1) v = fminf(v, sqrtf(T.vlim[i+1]*T.vlim[i+1]+2*(T.s[i].fl & (F_ICE | F_GAP) ? 10 : 38)*(T.s[i+1].s-T.s[i].s)));
        T.vlim[i] = v;
    }
}
