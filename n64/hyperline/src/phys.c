// The car: one point on a surface with a heading, moved in 60 Hz steps. Arcade grip, no wheels.
#include "core.h"
#define G 26.0f
#define VMAX 90.0f
#define GRIP 100.0f               // sideways m/s2: decides how tight a fast corner can be

int medal_ms(int t, int m) { static const float k[4] = {1.38f, 1.17f, 1.06f, 1}; return AUTHOR_CS[t]*10*k[m]; }

typedef struct { V3 p, n, r; float hw, lat, h, t; int idx; uint8_t fl; } Hit;
static bool at(V3 p, int i, Hit *o) {
    if (i < 0 || i >= T.n-1) return false;
    const Smp *a = &T.s[i], *b = a+1; float x = dot(sub(p, a->p), a->t), y = dot(sub(b->p, p), b->t);
    if (x < -.01f || y < -.01f) return false;
    float t = x+y > 1e-4f ? x/(x+y) : 0;
    o->idx = i; o->t = t; o->n = norm(lerp3(a->n, b->n, t)); o->r = norm(lerp3(a->r, b->r, t)); o->hw = mixf(a->hw, b->hw, t); o->p = lerp3(a->p, b->p, t); o->fl = a->fl;
    V3 d = sub(p, o->p); o->lat = dot(d, o->r); o->h = dot(d, o->n); return true;
}
static bool near_road(V3 p, int i, Hit *o) {                // follow the road from where the car was
    for (int k = 0; k < 6; k++) { if (at(p, i+k, o)) return true; if (k && at(p, i-k, o)) return true; }
    return false;
}
static bool any_road(V3 p, Hit *o) {                         // coming down from the air: whichever piece is under the wheels
    bool ok = false; float best = 9;
    for (int i = 0; i < T.n-1; i++) {
        V3 d = sub(p, T.s[i].p); if (fabsf(d.y) > 12 || dot(d, d) > 200) continue;
        Hit h; if (!(T.s[i].fl & F_GAP) && at(p, i, &h) && fabsf(h.lat) < h.hw+.6f && h.h > -1.7f && h.h < 3 && fabsf(h.h) < best) { best = fabsf(h.h); *o = h; ok = true; }
    }
    return ok;
}

static bool road_below(V3 p) {                               // still something to land on: short cuts are allowed
    for (int i = 0; i < T.n-1; i++) { const Smp *s = &T.s[i]; float x = p.x-s->p.x, z = p.z-s->p.z, w = s->hw+2; if (x*x+z*z < w*w && s->p.y < p.y+1 && !(s->fl & F_GAP)) return true; }
    return false;
}

void car_reset(Car *c) {
    memset(c, 0, sizeof *c); const Smp *s = &T.s[T.start];
    c->p = mad(s->p, s->t, -4); c->f = s->t; c->n = s->n; c->idx = T.start-1; c->gnd = c->road = true;
}

static V3 turn(V3 f, V3 n, float a) { return norm(mad(f, cross(n, f), a)); }     // small angles, positive is left
// how fast the nose can come round, radians a second: twitchy when slow, limited by grip when fast
static float yaw_max(float au, float grip) { return fminf(au/6, fminf(3.2f, grip*.97f/fmaxf(au, 1))); }
static V3 flat(V3 f, V3 n) { return norm(mad(f, n, -dot(f, n))); }

int car_step(Car *c, const Input *in) {
    int ev = 0; float dt = DT; V3 old = c->p;
    float st = clampf(in->steer, -1, 1); c->steer += clampf(st-c->steer, -dt*18, dt*18); st = c->steer;
    uint8_t fl = c->road ? T.s[c->idx].fl : 0; c->boost = fmaxf(0, c->boost-dt); c->scrape = fmaxf(0, c->scrape-dt*4);
    c->land = fmaxf(0, c->land-dt*3);
    if (c->gnd) {
        V3 r = cross(c->f, c->n); float u = dot(c->v, c->f), w = dot(c->v, r), au = fabsf(u);
        float grip = !c->road ? 26 : fl & F_ICE ? 42 : GRIP;
        // a drift starts with a dab of brake (or Z) in a corner and lasts until the car has gripped again
        if ((in->drift || (in->brake && in->gas)) && fabsf(st) > .3f && u > 22) { if (!c->drift) c->dtime = 0; c->drift = true; }
        else if (c->drift && c->dtime > .12f && (fabsf(w) < 3 || u < 14) && !in->drift) c->drift = false;
        c->dtime += dt;
        float rate = yaw_max(au, grip), lat = grip;
        if (c->drift) { rate = fminf(au/5, fminf(3.6f, grip*mixf(2.3f, .8f, clampf(fabsf(w)/fmaxf(au, 1)/.6f, 0, 1))/fmaxf(au, 1))); lat = grip*1.22f; }      // the wider the slide, the slower it opens: it settles, it does not spin
        c->yaw += clampf(-st*rate*(u < 0 ? -1 : 1)-c->yaw, -dt*34, dt*34);
        float a = 0;
        if (in->gas) a += u < 0 ? 34 : u < VMAX ? 30*(1-u/VMAX)+1.2f : 0; else a -= clampf(u, -1, 1)*3;
        if (u > VMAX) a -= (u-VMAX)*.22f;
        if (in->brake && !(c->drift && in->gas)) a -= u > .5f ? (fl & F_ICE ? 14 : 44) : u > -11 ? 14 : 0;
        a -= .034f*fabsf(st)*fminf(u*fabsf(c->yaw), grip)*(u > 0);
        if (c->drift && in->gas && u > 1) {     // a clean slide carries its speed through the corner, a wild one scrubs it off
            float sp = len(c->v), ang = fabsf(w)/u, good = 1-smooth((ang-.4f)/.4f); a += fminf(fabsf(w)*10, lat)*fabsf(w)/sp*(.15f+.6f*good)+good*1.5f*smooth((ang-.04f)/.08f);
        }
        if (!c->road && au > 24) a -= (u-24)*1.5f;
        if (fl & F_BOOST && c->road && fabsf(c->lat) < T.s[c->idx].hw) { if (u < 128) a += 85; if (c->boost <= 0) ev |= EV_BOOST; c->boost = .9f; }
        float dw = clampf(-w*10*dt, -lat*dt, lat*dt);
        if (fabsf(u+a*dt) < .12f && !in->gas && !in->brake) a = -u/dt;
        c->v = add(c->v, add(mul(c->f, a*dt), mul(r, dw))); c->slip = w;
        c->v.y -= G*dt;
        c->f = turn(c->f, c->n, c->yaw*dt);
    } else {
        c->v.y -= G*dt; c->air += dt; c->slip = 0; c->drift = false;
        if (in->brake) st = 0;                                           // braking in the air stops the turn and levels the car
        c->yaw += clampf(-st*2.2f-c->yaw, -dt*(in->brake ? 24 : 12), dt*(in->brake ? 24 : 12));
        c->f = turn(c->f, c->n, c->yaw*dt);
        V3 r = cross(c->f, c->n); c->v = mad(c->v, r, st*12*dt);           // a little steering in the air
        float sp = len(c->v); if (sp > 8) c->f = norm(mad(c->f, c->v, 1.6f*dt/sp));
        c->n = flat(add(c->n, v3(0, (in->brake ? 5 : 1.8f)*dt, 0)), c->f);
    }
    c->p = mad(c->p, c->v, dt); c->spin += dot(c->v, c->f)*dt;

    Hit h; bool hit = false;
    if (c->road || !c->gnd) hit = near_road(c->p, c->idx, &h);
    bool along = hit;
    if (hit && !(h.fl & F_GAP) && h.h < 1.2f && h.h > -1.7f && fabsf(h.lat) > h.hw-.95f && fabsf(h.lat) < h.hw+1.5f && h.fl & (h.lat > 0 ? F_WR : F_WL)) {      // barrier
        float sd = h.lat > 0 ? 1 : -1, over = fabsf(h.lat)-(h.hw-.95f), vo = dot(c->v, h.r)*sd;
        c->p = mad(c->p, h.r, -sd*over); h.lat -= sd*over;
        if (vo > 0) { c->v = mad(c->v, h.r, -sd*vo*1.25f); c->v = mul(c->v, 1-clampf(vo*.012f, .002f, .25f)); if (vo > 2.5f) { ev |= EV_WALL; c->scrape = 1; } else c->scrape = fmaxf(c->scrape, .5f);
            V3 al = flat(c->v, c->n); if (dot(c->f, h.r)*sd > 0 && c->gnd) c->f = flat(lerp3(c->f, al, .35f), c->n); }
    }
    for (int i = c->idx-1; hit && c->gnd && i <= h.idx+1; i++) if (i >= 0 && T.s[i].ob) {       // a block across part of the road
        const Smp *b = &T.s[i]; float z = dot(sub(c->p, b->p), b->t), x = dot(sub(c->p, b->p), b->r), lo, hi; ob_span(b, c->steps, &lo, &hi);
        if (z < -1.6f || z > 3 || x < lo-.9f || x > hi+.9f) continue;
        float l = x-(lo-.9f), g = hi+.9f-x, vt = dot(c->v, b->t); bool in_l = lo > -b->hw+.1f, in_g = hi < b->hw-.1f;     // slip past the end that is open and nearer
        float m = !in_l || (in_g && g < l) ? g : -l;
        if (fabsf(m) < 1.1f || vt < 0) { c->p = mad(c->p, b->r, m); h.lat += m; c->v = mul(c->v, .97f); c->scrape = 1; }
        else { c->p = mad(c->p, b->t, -1.6f-z); c->v = add(mul(b->t, -.18f*vt), mul(b->r, m > 0 ? 9 : -9)); ev |= EV_WALL; c->scrape = 1; c->drift = false; hit = near_road(c->p, c->idx, &h); }
    }
    if (hit && (h.fl & F_GAP || fabsf(h.lat) > h.hw+.6f || h.h < -1.7f)) hit = false;
    if (!hit && (!c->gnd || !c->road)) hit = any_road(c->p, &h);
    if (along || hit) { c->idx = h.idx; c->t = h.t; }
    bool was = c->gnd; float fell = -c->v.y;
    if (hit) {
        float vn = dot(c->v, h.n), hold = (G*h.n.y+(h.fl & F_MAG ? 160 : 15))*dt;
        if (was ? c->road ? vn <= fmaxf(hold, 0) && (h.n.y > -.2f || h.fl & F_MAG || hold > 0 || vn <= 0) : h.h < .6f : h.h <= 0 && vn < 0) {
            float sp = len(c->v); c->p = mad(c->p, h.n, -h.h); c->v = mad(c->v, h.n, -vn);
            if (was && fabsf(vn) < sp*.14f) { float q = len(c->v); if (q > 1) c->v = mul(c->v, sp/q); }      // the road bends the car's path without slowing it
            if (!was) { ev |= EV_LAND; c->land = clampf(-vn/18, 0, 1); }
            c->n = was ? norm(lerp3(c->n, h.n, .8f)) : h.n; c->f = flat(c->f, c->n); c->gnd = c->road = true; c->lat = h.lat; c->h = 0; c->air = 0;
        } else hit = false;
    }
    if (!hit) {
        c->road = false; c->gnd = false; c->h = 1;
        if (c->p.y <= 0.02f || (was && c->p.y < .3f && c->v.y < 1)) {                                // the ground is always there to land on
            c->p.y = 0; if (c->v.y < 0) c->v.y = 0;
            if (!was) { ev |= EV_LAND; c->land = clampf(fell/18, 0, 1); float k = 1-clampf(fell*.012f, 0, .5f); c->v.x *= k; c->v.z *= k; }
            c->n = norm(lerp3(c->n, v3(0, 1, 0), .4f)); c->f = flat(c->f, c->n); c->gnd = true; c->air = 0;
        } else if (was) ev |= EV_JUMP;
    }

    // off the track: on the ground beside it, or already well below it
    const Smp *q = &T.s[c->idx]; if (!c->done && !c->lost && !c->road && (c->gnd || (c->p.y < q->p.y-fabsf(q->r.y)*q->hw-3.5f && !road_below(c->p)))) { c->lost = true; ev |= EV_OFF; }

    // gates: a checkpoint counts anywhere within a few metres above its road
    int g = c->cp < T.ncp ? T.cp[c->cp] : T.fin; const Smp *s = &T.s[g]; float d0 = dot(sub(old, s->p), s->t), d1 = dot(sub(c->p, s->p), s->t); V3 e = sub(c->p, s->p);
    if (!c->done && !c->lost) {
        if (d0 < 0 && d1 >= 0 && fabsf(dot(e, s->r)) < s->hw+2 && fabsf(dot(e, s->n)) < 9) {
            if (g == T.fin) { c->done = true; c->fin = (c->steps-d0/(d1-d0))*DT; ev |= EV_FIN; } else { c->cp++; ev |= EV_CP; }
        }
        c->steps++;
    }
    return ev;
}

static float ctl(const int8_t *a, float s) { float x = clampf(s/CTL_M, 0, NCTL-1.01f); int i = x; x -= i; return a[i]+(a[i+1]-a[i])*x; }

Input car_auto(const Car *c, const Line *l) {
    Input in = {0}; float u = dot(c->v, c->f), s = car_s(c), look = 9+fabsf(u)*.34f; int i = c->idx;
    while (i < T.n-2 && T.s[i+1].s < s+look) i++;
    const Smp *a = &T.s[i], *b = a+1; float t = clampf((s+look-a->s)/(b->s-a->s), 0, 1), hw = mixf(a->hw, b->hw, t)-1.6f;
    V3 p = mad(lerp3(a->p, b->p, t), a->r, ctl(l->off, s+look-T.s[T.start].s+CTL_M)*(1/100.f)*hw), d = sub(p, c->p), r = cross(c->f, c->n);
    float x = dot(d, r), z = dot(d, c->f); if (c->idx >= T.fin+2) { in.brake = u > 1; }
    float grip = T.s[c->idx].fl & F_ICE ? 42 : GRIP;
    in.steer = c->gnd ? clampf(2*fabsf(u)*x/fmaxf(x*x+z*z, 1)/fmaxf(yaw_max(fabsf(u), grip), .1f)*1.25f, -1, 1) : clampf(atan2f(x, fmaxf(z, .1f))*2, -1, 1);
    float v = T.vlim[c->idx]*(1+ctl(l->spd, s-T.s[T.start].s+CTL_M)*.01f);
    in.gas = u < v && !in.brake; if (u > v+2.5f) in.brake = true;
    return in;
}
