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

static const Seg t0[] = { ST(120), ST(15, BST), ST(60), RT(150, 70, .roll = 12, WALLS), ST(80), LT(170, 95, .roll = -14, WALLS), ST(60), ST(5, CP),
    UP(120, 10), ST(40, .roll = 0), UP(120, -10), ST(20, BST), ST(100), LT(190, 120, .roll = -20, WALLS), ST(60), RT(110, 60, .roll = 10), ST(5, CP),
    RT(110, 60, .roll = 10), ST(60), ST(20, BST), UP(100, 6), KICK(20, 9), GAP(44, -1.4f), UP(120, -6), LT(140, 80, .roll = -12, WALLS), ST(150) };
static const Seg t1[] = { ST(100), UP(140, 18), ST(20, BST), LT(150, 90, .roll = -16), ST(50), RT(80, 80, .roll = 12), ST(60), ST(5, CP),
    RT(80, 80, .roll = 12), ST(40), LT(70, 85, .w = 11), ST(60), ST(20, BST), ST(40, .w = 14), KICK(25, 10), GAP(55, 0), ST(80), ST(5, CP), LT(150, 100, .roll = -18, .w = 13),
    UP(120, -10), RT(70, 90, .roll = 8), ST(60), RT(70, 90, .roll = 8), ST(5, CP), ST(60), UP(110, -6), LT(130, 90, .roll = -14, WALLS), ST(130) };
static const Seg t2[] = { ST(120), ST(20, BST), ST(60), LOOP(20, 20), ST(80), ST(5, CP), RT(150, 110, .roll = 18, WALLS), ST(60), ST(20, BST), ST(40), LOOP(22, -20), ST(5, CP), ST(40),
    LT(160, 130, .roll = -24, WALLS), UP(110, 12), ST(20, BST), UP(110, -12), ST(5, CP), ST(20, BST), ST(30), LOOP(18, 19), LOOP(18, 19), ST(60), RT(150, 90, .roll = 14, WALLS), ST(120) };
static const Seg t3[] = { ST(110), ST(25, BST), UP(90, 8), KICK(22, 14), GAP(80, 0), ST(110), ST(5, CP), RT(160, 90, .roll = 16, WALLS), ST(60), ST(20, BST), ST(40), KICK(25, 16), GAP(95, 6), ST(120), UP(120, -8), ST(5, CP),
    LT(140, 100, .roll = -18, WALLS), ST(30, BST), ST(60), UP(80, 14), KICK(20, 8), GAP(80, -12), ST(130), ST(5, CP), LT(150, 80, .roll = -14, WALLS), ST(25, BST), ST(60), KICK(30, 20), GAP(120, 0, .w = 18), ST(170, .w = 14) };
static const Seg t4[] = { ST(120), ST(25, BST), ST(40), RT(60, 20, .roll = 60, WALLS), RT(150, 140, .roll = 70, WALLS), RT(60, 20, .roll = 0, WALLS), ST(130), ST(5, CP), ST(20, BST), LT(60, 20, .roll = -60, WALLS), LT(190, 180, .roll = -75, WALLS), LT(60, 20, .roll = 0, WALLS),
    ST(50), ST(5, CP), UP(120, 21), ST(25, BST), RT(60, 20, .roll = 65, WALLS), RT(100, 80, .roll = 70, WALLS), LT(110, 0, .roll = -70, WALLS), LT(100, 80, .roll = -70, WALLS), LT(60, 20, .roll = 0, WALLS), ST(5, CP), UP(150, -21), ST(20, BST), RT(180, 120, .roll = 40, WALLS), ST(60, .roll = 0), ST(110) };
static const Seg t5[] = { ST(100), RT(90, 60, .roll = 10, WALLS), ST(50), ST(5, .fl = F_ICE), ST(60, .fl = F_ICE), LT(170, 90, .roll = -20, .w = 20, .fl = F_ICE | F_W), ST(60, .w = 16), ST(5, CP), ST(20, BST), UP(120, 12, .fl = F_ICE), RT(170, 100, .roll = 22, .w = 20, .fl = F_ICE | F_W), ST(60, .fl = F_ICE | F_W), LT(150, 80, .roll = -18, .fl = F_ICE | F_W),
    ST(50, .w = 14), ST(5, CP), LT(60, 80), ST(50), RT(60, 80), ST(20, BST), ST(50), KICK(22, 10), GAP(55, -4), ST(100, .fl = F_ICE | F_W, .w = 18), ST(5, CP), UP(100, -8, .fl = F_ICE | F_W), RT(190, 120, .roll = 25, .w = 20, .fl = F_ICE | F_W), ST(60, .w = 14, WALLS), ST(110) };
static const Seg t6[] = { ST(100), ST(25, BST), UP(110, 14), ST(20, .fl = F_MAG), ST(180, .roll = 360, .fl = F_MAG), ST(40, .fl = F_MAG), ST(5, CP), RT(140, 90, .roll = 16), ST(30), ST(20, BST), ST(20, .fl = F_MAG), LT(90, 40, .roll = -100, .fl = F_MAG), LT(120, 90, .roll = -110, .fl = F_MAG), LT(90, 40, .roll = 0, .fl = F_MAG), ST(50), ST(5, CP),
    UP(110, 10), ST(25, BST), ST(20, .fl = F_MAG), RT(150, 60, .roll = 180, .fl = F_MAG), RT(120, 60, .roll = 180, .fl = F_MAG), RT(150, 60, .roll = 360, .fl = F_MAG), ST(40, .fl = F_MAG), ST(5, CP), UP(160, -20), ST(40), LOOP(20, -20), RT(120, 70, .roll = 12, WALLS), ST(120) };
static const Seg t7[] = { ST(90), RT(55, 85, .w = 12), ST(60), LT(55, 85), ST(40), LT(55, 90), ST(70), RT(60, 100), ST(5, CP), ST(60), ST(15, BST), UP(100, 10), RT(50, 90), RT(50, 90), ST(80), LT(50, 90), LT(50, 90), ST(5, CP), UP(110, -10), ST(60, .w = 10), RT(60, 45), LT(60, 90), RT(60, 90), LT(60, 45), ST(20, BST), ST(50, .w = 12), ST(5, CP), RT(65, 130), ST(80), LT(65, 100), ST(60), RT(55, 70), ST(110) };
static const Seg t8[] = { ST(90), UP(150, 24), RT(80, 80, .roll = 12), ST(5, CP), ST(20, BST), ST(50), KICK(20, 9), GAP(60, -4), ST(70), LT(120, 160, .roll = -25), ST(50), ST(5, CP), UP(130, 14), RT(75, 90, .roll = 10), ST(20, BST), ST(30), RT(75, 90, .roll = 10), ST(40), UP(150, -20), ST(5, CP),
    ST(20, BST), ST(40), LOOP(20, 20), ST(30), LT(150, 110, .roll = -30, WALLS), ST(40, .roll = 0), ST(5, CP), RT(60, 70, .w = 11), LT(60, 70), ST(20, BST), ST(60), KICK(25, 13), GAP(75, -10, .w = 16), UP(120, -4), ST(120, .w = 14) };
static const Seg t9[] = { ST(100), ST(20, BST), LOOP(20, 20), ST(20, BST), UP(110, 16), RT(150, 120, .roll = 40, WALLS), ST(40, .roll = 0), ST(5, CP), KICK(25, 13), GAP(64, 1), ST(90), LT(60, 90, .w = 12), ST(50), LT(60, 90), ST(20, BST), ST(20, .fl = F_MAG, .w = 14), ST(170, .roll = -360, .fl = F_MAG), ST(5, CP),
    UP(140, -14), ST(60, .fl = F_ICE), RT(170, 100, .roll = 22, .w = 20, .fl = F_ICE | F_W), ST(50, .w = 14), ST(5, CP), ST(25, BST), LT(60, 20, .roll = -60, WALLS), LT(170, 160, .roll = -72, WALLS), LT(60, 20, .roll = 0, WALLS), ST(5, CP), RT(60, 80, .w = 11), LT(60, 80), ST(25, BST), ST(50, .w = 14), LOOP(19, -20), ST(20, BST), UP(80, 10), KICK(22, 12), GAP(90, -8, .w = 18), UP(130, -10), ST(120, .w = 14) };
#define TR(n, th, st, y, s) { n, th, st, y, s, sizeof(s)/sizeof(Seg) }
const TrackDef TRACKS[NTRK] = {
    TR("FIRST GEAR", 0, 1, .25f, t0), TR("HIGH ROAD", 0, 2, .25f, t1), TR("LOOPER", 1, 2, .25f, t2), TR("AIR MAIL", 1, 2, .25f, t3), TR("WALL OF DUST", 1, 3, .25f, t4),
    TR("COLD SNAP", 3, 3, .25f, t5), TR("MAGNETICA", 2, 3, .25f, t6), TR("SWITCHBLADE", 0, 4, .25f, t7), TR("NIGHT SHIFT", 2, 4, .25f, t8), TR("HYPERLINE", 2, 5, .25f, t9),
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
    Smp *s = &T.s[T.n++]; s->p = q->p; if (!(fl & F_MAG)) s->p.y += fabsf(sinf(q->roll))*q->hw; dirs(q, &s->t, &s->r, &s->n); s->hw = q->hw; s->s = q->s; s->fl = fl;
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
        float L = g->op == OP_LOOP ? 2*PI*g->len : g->len, r0 = q.roll, r1 = g->roll*(PI/180), w0 = q.hw, w1 = g->w ? g->w*.5f : q.hw, y0 = q.yaw, p0 = q.pitch, a = g->op == OP_LOOP ? .06f : .22f;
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
            put(&q, g->fl & ~(k ? F_CP : 0));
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
            const Smp *a = &T.s[i-1], *b = &T.s[i+1]; float ds = b->s-a->s, k = dot(sub(b->t, a->t), T.s[i].r)/ds, g = -26*T.s[i].r.y*(k > 0 ? 1 : -1), G = (T.s[i].fl & F_ICE ? 22 : 52)+g;
            if (fabsf(k) > .001f) v = sqrtf(fmaxf(G, 8)/fabsf(k));
        }
        if (i < T.n-1) v = fminf(v, sqrtf(T.vlim[i+1]*T.vlim[i+1]+2*(T.s[i].fl & (F_ICE | F_GAP) ? 10 : 38)*(T.s[i+1].s-T.s[i].s)));
        T.vlim[i] = v;
    }
}
