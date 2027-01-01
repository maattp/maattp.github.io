// How a kart drives: steering, drifts and their turbos, jumps, gliding, falling off.
#include "core.h"
Kart K[NKART]; int nk;
const float CLASS_V[3] = {20.5f, 24.5f, 28.5f};
const Stat4 DRIVERS[NDRV] = { {"RUSTY", 0, 0, 0, 0}, {"RIBBIT", -1, 2, -2, 1}, {"BAO", 1, -1, 2, -2}, {"PIP", -2, 2, -2, 2}, {"GRIZZ", 2, -2, 3, -2}, {"CLEO", 0, 1, -1, 0}, {"WIDGET", 1, 0, 1, -1}, {"QUACK", -1, 1, -1, 1} };
const Stat4 BODIES[NBODY] = { {"WINGNUT GT", 0, 0, 0, 0}, {"BUMBLE", -1, 2, -1, 1}, {"ARROWHEAD", 2, -1, -1, 0}, {"MUDSLINGER", -1, 0, 1, 1}, {"HOT ROD", 2, 0, 1, -2}, {"SKYJACK", 0, 1, -1, 0} };

V3 kart_right(const Kart *k) { return cross(k->f, k->up); }
void kart_init(Kart *k, int id, int drv, int body, bool human) {
    memset(k, 0, sizeof *k); k->id = id; k->drv = drv; k->body = body; k->human = human; const Stat4 *d = &DRIVERS[drv], *b = &BODIES[body];
    k->vmax = 1+.011f*(d->spd+b->spd); k->acc = .95f+.085f*(d->acc+b->acc); k->wgt = 1+.13f*(d->wgt+b->wgt); k->hnd = 1+.035f*(d->hnd+b->hnd); k->up = v3(0, 1, 0); k->balloons = 3; k->pace = 1; k->want = -1; k->goal = -1; k->hitby = 255;
}
void kart_trick(Kart *k) { if (k->trick) return; k->trick = k->steer < -.15f ? -1 : k->steer > .15f ? 1 : k->id & 1 ? -1 : 1; k->tspin = 0; k->ev |= EV_TRICK; }          // trick: which way round
void kart_boost(Kart *k, float t) { if (k->spin > 0 || k->tumble > 0) return; if (k->boost < t) k->boost = t; k->ev |= EV_BOOST; }
bool kart_hit(Kart *k, int hard, int by, int with) {          // with: the item that did it
    if (k->star > 0 || k->rocket > 0 || k->inv > 0 || k->resp > 0 || k->out) return false;
    if (k->bubble > 0) { k->bubble = 0; k->inv = .8f; k->ev |= EV_POP; return false; }
    if (hard) { k->tumble = 1.5f; k->v = mad(mul(k->v, .25f), k->up, 11); k->gnd = false; } else { k->spin = 1.15f; k->v = mul(k->v, .55f); }
    k->drift = k->glide = false; k->charge = k->boost = k->hop = k->trick = 0; k->lvl = 0; k->inv = hard ? 3 : 2.6f; k->nuts = k->nuts > 3 ? k->nuts-3 : 0; k->held = 0; k->ev |= EV_HIT; k->hitby = by; k->hitw = with;
    if (R.mode == M_BATTLE && !R.over) { if (k->balloons > 0) k->balloons--; if (by < nk && by != k->id) K[by].score++; if (!k->balloons) { k->out = true; k->ev |= EV_OUT; } }
    return true;
}
static void fall(Kart *k) {
    k->ev |= EV_FALL; k->resp = 2.1f; k->drift = k->glide = false; k->boost = k->charge = k->star = k->rocket = k->spin = k->tumble = k->trick = k->bubble = k->cut = 0; k->lvl = 0; k->held = 0; k->nuts = k->nuts > 3 ? k->nuts-3 : 0;
    if (AR) return;
    // put back where the road goes on: beyond the gap if it was a gap
    if (k->g.rib && k->g.s < T.r[k->g.rib].cut+CUT_GAP*4+6) { const Rib *b = &T.r[k->g.rib]; k->safe = b->a+k->g.s; k->want = 0; k->ev |= EV_MISS; pos_init(&k->g, 0, k->safe); k->safe = k->g.s; return; }          // missed the jump into a short cut: back on the road, beside it
    const Rib *r = &T.r[k->g.rib]; int i = k->g.idx; for (int q = 0; q < 90 && (r->s[i].fl & (F_GAP | F_MAG) || (i < r->n && r->s[i+1].fl & F_GAP)); q++) { if (++i >= r->n) { if (r->loop) i = 0; else { i = r->n-1; break; } } }
    k->safe = r->s[i].s+1; pos_init(&k->g, k->g.rib, k->safe);
}
static void respawn(Kart *k) {
    k->resp -= DT; if (k->resp > 1.5f) return;
    if (AR) { int t = k->g.idx < 0 ? GRID*GRID/2 : k->g.idx; k->p = arena_mid(t); k->up = v3(0, 1, 0); } else { pos_init(&k->g, k->g.rib, k->safe); k->p = k->g.c; k->f = k->g.f; k->up = k->g.n; }
    k->p = mad(k->p, k->up, fmaxf(0, k->resp-.3f)*4); k->v = v3(0, 0, 0); k->gnd = k->resp < .3f; if (k->resp <= 0) { k->resp = 0; k->inv = 1.5f; k->gnd = true; } pos_find(&k->g, k->p);
}
static void wall(Kart *k, V3 in, float gap) {       // in: away from the wall; gap: how far past it
    k->p = mad(k->p, in, gap); float w = dot(k->v, in); if (w < 0) { float hard = -w; k->v = mad(k->v, in, -w*1.35f); if (hard > 5) { k->ev |= EV_WALL; k->v = mul(k->v, .82f); if (k->drift && hard > 9) { k->drift = false; k->charge = 0; k->lvl = 0; } } k->scrape = 1;
        float a = dot(k->f, in); if (a < 0) k->f = norm(mad(k->f, in, -a*.14f)); }      // and the nose comes round, so nobody stays stuck
}
float kart_leap(const Kart *k, float s, float u) {          // off the ramp of a short cut: enough to get over if the kart is at speed
    const Rib *r = &T.r[k->g.rib]; int i = rib_idx(k->g.rib, s, NULL), q = i; while (q < i+4 && !(r->s[q].fl & F_GAP)) q++; if (q == i+4 || u < CLASS_V[R.cls]*(k->shrink > 0 ? .55f : .84f)) return 0; while (r->s[q].fl & F_GAP) q++;
    V3 d = sub(r->s[q].p, k->p); float t = (sqrtf(d.x*d.x+d.z*d.z)+3)/u; return d.y/t+12.5f*t;
}
static float clear_gap(const Kart *k, float u) {           // the climb that carries a kart across the gap ahead, so that the slow class gets over too
    const Rib *r = &T.r[k->g.rib]; int i = k->g.idx, n = 0; while (r->s[i % r->n].fl & F_GAP && n++ < 30) i++; if (u < 5) return 0;
    V3 d = sub(r->s[i % r->n].p, k->p); float t = (sqrtf(d.x*d.x+d.z*d.z)+2.5f)/u; return fminf(d.y/t+12.5f*t, 16);
}
void kart_step(Kart *k) {
    Input in = k->in; k->scrape *= .85f;
    #define DOWN(x) if (k->x > 0) { k->x -= DT; if (k->x < 0) k->x = 0; }
    if (k->rocket > 0 && k->rocket <= DT && !AR && k->g.fl & (F_GAP | F_GLIDE)) { const Rib *r = &T.r[k->g.rib]; int i = k->g.idx; while (i > 0 && r->s[i].fl & F_GAP) i--; if (r->s[i].fl & F_GLIDE && k->g.fl & F_GAP) { k->rocket = 0; k->glide = true; k->ev |= EV_GLIDE; } else k->rocket = DT*1.5f; }          // it never gives out over a hole: on with the glider, or on to the road
    DOWN(boost) DOWN(star) DOWN(shrink) DOWN(bubble) DOWN(splat) DOWN(inv) DOWN(cut) DOWN(rocket) DOWN(hop) DOWN(launch) DOWN(mag)
    if (k->resp > 0) { respawn(k); return; }
    if (k->out) { k->v = mul(k->v, .95f); k->tspin += DT*4; }
    if (k->spin > 0 || k->tumble > 0 || k->out) { in.gas = in.brake = in.drift = false; in.steer = 0; k->drift = false; }
    DOWN(spin) DOWN(tumble)
    bool press = in.drift && !k->was.drift;
    V3 n = k->gnd ? k->g.n : k->up; float u = dot(k->v, k->f), cv = CLASS_V[R.cls], lim = cv*k->vmax*k->pace*(1+.006f*k->nuts);
    bool off = k->gnd && !AR && (k->g.lat < -k->g.hw-.4f || k->g.lat > k->g.hw+.4f), ice = k->g.fl & F_ICE && !AR, slow = off || (k->gnd && k->g.fl & F_MUD && !AR);
    float fast = k->star > 0 ? 1.22f : 1; if (k->boost > 0) fast = 1.34f; if (k->rocket > 0) fast = 1.62f;
    if (k->shrink > 0) lim *= .72f; if (slow && fast == 1) lim *= .58f; lim *= fast;
    k->steer += clampf(in.steer-k->steer, -9*DT, 9*DT); if (fabsf(in.steer) < .05f) k->steer *= .8f;

    // drift: hop, then choose a side
    if (press && k->gnd && !k->drift && u > 9) { k->hop = .22f; k->ev |= EV_HOP; }
    if (press && !k->gnd && k->launch > 0) kart_trick(k);
    if (in.drift && k->gnd && !k->drift && k->hop > 0 && k->hop < .12f && fabsf(in.steer) > .3f && u > 11) { k->drift = true; k->dd = in.steer > 0 ? 1 : -1; k->charge = 0; k->lvl = 0; }
    if (k->drift) {
        if (!in.drift || u < 8) {
            k->drift = false; static const float mt[4] = {0, .75f, 1.35f, 2.1f}; if (k->lvl && u >= 8) { kart_boost(k, mt[k->lvl]); k->ev |= EV_MT; } k->charge = 0; k->lvl = 0;
        } else if (k->gnd) { k->charge += DT*(.75f+.75f*clampf(k->steer*k->dd, -.4f, 1)); int l = k->charge > 3.5f ? 3 : k->charge > 2 ? 2 : k->charge > .85f ? 1 : 0; k->lvl = l; }
    }
    float w;                                         // turning, radians a second; right is positive
    if (k->drift) w = k->dd*(.78f+.66f*k->steer*k->dd); else w = k->steer*mixf(1.9f, 1.12f, clampf(fabsf(u)/24, 0, 1))*clampf(u/5, -1, 1);
    w *= k->hnd; if (ice && !k->drift) w *= .8f; if (!k->gnd) w = k->glide ? k->steer*.85f : k->steer*.5f; if (k->rocket > 0) w = k->steer*2.6f;
    k->f = turn(k->f, n, -w*DT); k->f = norm(mad(k->f, n, -dot(k->f, n)));

    if (k->gnd) {
        float vn = dot(k->v, n); V3 pl = mad(k->v, n, -vn); u = dot(pl, k->f); V3 sd = mad(pl, k->f, -u);
        float grip = k->drift ? 2.3f : 9; if (ice) grip = k->drift ? 1.5f : 2.2f; float q = expf(-grip*DT), before = len(sd); sd = mul(sd, q);
        float keep = before*(1-q); u += keep*(k->drift ? .55f : .35f)*(u > 0 ? 1 : 0);             // sliding gives most of its speed back
        float corner = k->drift ? 0 : .07f*fabsf(k->steer); lim *= 1-corner;
        if (in.gas && u < lim) u += (lim-u)*clampf((k->boost > 0 || k->rocket > 0 ? 5.5f : k->acc*(.95f+.5f*(1-u/lim)))*DT, 0, 1);
        else if (in.brake && !in.gas) u = u > 0 ? fmaxf(-.1f, u-26*DT) : fmaxf(-7, u-9*DT);
        else if (!in.gas) u -= clampf(u, -6*DT, 6*DT);
        if (u > lim) u = fmaxf(lim, u-(slow ? 34 : 13)*DT);
        if (k->spin > 0) u *= .965f;
        k->v = add(mul(k->f, u), sd);
        if (!(k->g.fl & F_MAG) || AR) k->v = mad(k->v, mad(v3(0, -1, 0), n, n.y), 7*DT);                // hills
        k->air = 0;
    } else {
        k->air += DT; bool mag = !AR && k->g.fl & F_MAG && k->g.h < 9;
        if (k->glide) {
            float h = dot(k->v, v3(0, 1, 0)), want = 2.6f+4.2f*in.pitch; V3 flat = v3(k->f.x, 0, k->f.z); flat = norm(flat); float sp = fmaxf(len(v3(k->v.x, 0, k->v.z)), 9); float top = cv*k->vmax*(k->boost > 0 ? 1.3f : 1.04f-.1f*in.pitch); sp += (top-sp)*1.6f*DT;
            float slope = k->g.f.y/fmaxf(.3f, sqrtf(1-k->g.f.y*k->g.f.y)), vy = slope*sp+clampf((want-k->g.h)*1.5f, -10, 8); if (!(k->g.fl & F_GAP)) vy = fminf(vy, -5);
            h += clampf(vy-h, -28*DT, 24*DT); V3 hv = v3(k->v.x, 0, k->v.z), dir = norm(lerp3(norm(hv), flat, 4.5f*DT)); k->v = add(mul(dir, sp), v3(0, h, 0));
            if (k->g.fl & F_GAP) { float over = k->g.lat > k->g.hw ? k->g.lat-k->g.hw : k->g.lat < -k->g.hw ? k->g.lat+k->g.hw : 0; k->v = mad(k->v, k->g.r, -over*5*DT); if (fabsf(over) > 1) k->f = norm(mad(k->f, k->g.f, 2.2f*DT)); }        // the wind keeps gliders over the landing
        } else k->v = mad(k->v, mag ? k->g.n : v3(0, 1, 0), -(k->tumble > 0 ? 30 : 25)*DT);
        if (k->rocket > 0) { float h = dot(k->v, k->up); k->v = mad(mul(k->f, lim), k->up, clampf(h, -6, 2)); }
    }
    if (k->rocket > 0 && !AR) {             // flies itself
        float s = k->g.s+13, lat = 0; V3 a; if (k->g.rib && s > T.r[k->g.rib].len) a = rib_at(0, T.r[k->g.rib].b+s-T.r[k->g.rib].len, 0, 1); else a = rib_at(k->g.rib, s, lat, 1);
        V3 d = norm(sub(a, k->p)); k->f = norm(lerp3(k->f, d, .22f)); k->v = mul(k->f, lim); k->gnd = false; k->drift = false; k->glide = false;
    }
    k->p = mad(k->p, k->v, DT); Pos old = k->g; pos_find(&k->g, k->p); Pos *g = &k->g;

    // walls
    const float rad = .95f;
    if (AR) {
        for (int d = 0; d < 4; d++) { static const float X[4] = {1, -1, 0, 0}, Z[4] = {0, 0, 1, -1}; if (arena_h(k->p.x+X[d]*rad, k->p.z+Z[d]*rad, k->p.y, NULL) > k->p.y+.95f) {
            float c = d < 2 ? k->p.x : k->p.z, e = (floorf(c/TILE)+(X[d]+Z[d] > 0 ? 1 : 0))*TILE, gap = rad-fabsf(e-c); if (gap > 0) wall(k, v3(-X[d], 0, -Z[d]), gap); } }
        pos_find(g, k->p); if (g->h < -1.2f) { V3 m = arena_mid(old.idx < 0 ? 0 : old.idx); k->p = lerp3(k->p, v3(m.x, k->p.y, m.z), .1f); pos_find(g, k->p); }
    } else {
        bool tube = k->glide || k->rocket > 0; float in = g->hw-.6f; if (g->rib && g->fl & F_GAP && fabsf(g->lat) > in) { float e = g->lat > 0 ? g->lat-in : g->lat+in; k->p = mad(k->p, g->r, -e); float w = dot(k->v, g->r); if (w*e > 0) k->v = mad(k->v, g->r, -w); pos_find(g, k->p); }          // between the posts of the gate, not round them
        if ((g->fl & F_WL || tube) && !(g->fl & F_GAP) && g->lat < -g->el+rad) { wall(k, g->r, -g->el+rad-g->lat); pos_find(g, k->p); }
        else if ((g->fl & F_WR || tube) && !(g->fl & F_GAP) && g->lat > g->er-rad) { wall(k, mul(g->r, -1), g->lat-g->er+rad); pos_find(g, k->p); }
    }
    // ground
    bool was = k->gnd; float vn = dot(k->v, g->n); if (k->rocket > 0) { if (g->road && g->h < .6f) k->p = mad(k->p, g->n, .6f-g->h); k->up = norm(lerp3(k->up, g->n, .2f)); k->was = k->in; return; }
    if (was && g->road && g->h < .5f && g->h > -2.5f) { k->p = mad(k->p, g->n, -g->h); k->v = mad(k->v, g->n, -vn); g->h = 0; }
    else if (g->road && g->h <= 0 && g->h > -2.5f && vn < 2) {
        k->p = mad(k->p, g->n, -g->h); k->v = mad(k->v, g->n, -vn); g->h = 0; k->gnd = true;
        if (k->air > .25f) { k->ev |= EV_LAND; if (k->trick) kart_boost(k, .9f); else if (k->glide) kart_boost(k, .5f); }
        k->trick = 0; k->glide = false; k->launch = 0; if (k->tumble > 0) k->v = mul(k->v, .6f);
    } else {
        k->gnd = false;
        if (was) { k->launch = .45f; if (!AR && k->hop > 0 && (g->fl & F_GAP || old.fl & F_GLIDE)) kart_trick(k);          // pressed just before the edge counts too
            if (!AR && !g->rib && g->fl & F_GAP && !(old.fl & (F_GLIDE | F_GAP))) k->v = mad(k->v, v3(0, 1, 0), fmaxf(4+.14f*u, clear_gap(k, u)-k->v.y)); if (!AR && (old.fl & F_GLIDE)) { k->glide = true; k->drift = false; k->charge = 0; k->lvl = 0; k->ev |= EV_GLIDE; } }
    }
    if (!AR && g->rib && old.rib == g->rib && HAS_VEIL(T.id)) { float q = VEIL_AT(&T.r[g->rib]); if (old.s < q && g->s >= q) k->ev |= EV_VEIL; }
    if (!AR && g->rib && g->fl & F_GAP) k->cut = 9; if (k->cut > 6 && k->gnd) { k->ev |= EV_CUT; k->cut = 0; }          // over the gap and down
    if (k->trick) k->tspin += DT;
    if (g->fl & F_MAG && !AR) k->mag = .3f;
    V3 up = k->gnd ? g->n : !AR && g->fl & F_MAG ? g->n : k->glide ? norm(add(v3(0, 1, 0), mul(kart_right(k), k->steer*.3f))) : v3(0, 1, 0); k->up = norm(lerp3(k->up, up, k->gnd ? !AR && g->fl & F_MAG ? .5f : .28f : .07f)); k->f = norm(mad(k->f, k->up, -dot(k->f, k->up)));
    if (!AR && !g->road && !k->gnd && (g->h < -9 || k->p.y < -2.5f)) { fall(k); k->was = k->in; return; }
    if (!AR && (g->h < -4 || (!T.id && g->rib && g->fl & F_GAP && g->h < -1.1f))) { fall(k);          // the creek in Sunflower Run is not deep
        k->was = k->in; return; }
    k->was = k->in;
}
