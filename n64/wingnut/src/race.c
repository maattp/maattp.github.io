// The rules: start, laps, places, bumps, balloons.
#include "core.h"
Race R;
void race_init(int mode, int track, int laps, int cls, const Entry *e, int n, uint32_t seed) {
    memset(&R, 0, sizeof R); R.mode = mode; R.track = track; R.laps = laps; R.cls = cls; R.count = 255; R.seed = rng = seed*2654435761u+12345; nk = n;
    if (mode == M_BATTLE) arena_build(track); else track_build(track);
    int st[16], ns = 0; if (AR) { for (int t = 0; t < GRID*GRID && ns < 16; t++) if (AR->k[t/GRID][t % GRID] == 's') st[ns++] = t; }
    if (ns) { int o[16], m = 0; for (int p = 0; p < 2; p++) for (int i = p; i < ns/2; i += 2) { o[m++] = st[i]; o[m++] = st[ns-1-i]; } if (ns & 1) o[m++] = st[ns/2]; memcpy(st, o, sizeof st); }          // in pairs, across from each other
    for (int i = 0; i < n; i++) {
        Kart *k = &K[i]; kart_init(k, i, e[i].drv, e[i].body, e[i].human); R.nhuman += e[i].human; k->skill = e[i].human ? 1 : rnd(); k->rank = i+1;
        if (AR) { k->p = arena_mid(st[i % ns]); V3 c = sub(v3(0, k->p.y, 0), k->p); if (fabsf(c.x) > 7*TILE) c.x = fabsf(c.z) > 7*TILE ? c.x : 0; if (fabsf(c.z) > 7*TILE) c.z = 0; k->f = norm(c);          // along the outer wall, not at a fort
            pos_find(&k->g, k->p); }
        else { float L = T.r[0].len; pos_init(&k->g, 0, L-7-i*3.6f); k->p = rib_at(0, L-7-i*3.6f, (i & 1 ? .45f : -.45f)*T.r[0].s[0].hw, 0); pos_find(&k->g, k->p); k->f = k->g.f; k->up = k->g.n; k->dist = -7-i*3.6f; k->last = k->g.s; }
        k->gnd = true; if (mode == M_TRIAL) { k->item[0] = IT_TURBO3; k->cnt[0] = 3; }
    }
    items_reset();
}
static void bumps(void) {
    for (int i = 0; i < nk; i++) for (int j = i+1; j < nk; j++) {
        Kart *a = &K[i], *b = &K[j]; if (a->resp > 0 || b->resp > 0 || a->out || b->out) continue; V3 d = sub(b->p, a->p); float q = dot(d, d); if (q > 3.8f || q < 1e-4f) continue;
        float l = sqrtf(q), gap = 1.95f-l, ma = a->wgt*(a->shrink > 0 ? .5f : 1), mb = b->wgt*(b->shrink > 0 ? .5f : 1); V3 n = mul(d, 1/l);
        bool sa = a->star > 0 || a->rocket > 0, sb = b->star > 0 || b->rocket > 0; if (sa && !sb) { kart_hit(b, 0, i, IT_STAR); continue; } if (sb && !sa) { kart_hit(a, 0, j, IT_STAR); continue; } if (a->shrink > 0 && b->shrink <= 0 && kart_hit(a, 0, j, IT_STORM)) continue; if (b->shrink > 0 && a->shrink <= 0 && kart_hit(b, 0, i, IT_STORM)) continue;          // the small are run over
        V3 up = add(a->up, b->up); up = norm(up); n = mad(n, up, -dot(n, up)); l = len(n); if (l < .05f) continue; n = mul(n, 1/l);
        a->p = mad(a->p, n, -gap*mb/(ma+mb)); b->p = mad(b->p, n, gap*ma/(ma+mb)); float v = dot(sub(b->v, a->v), n); if (v < 0) { float im = -1.35f*v+1.2f; a->v = mad(a->v, n, -im*mb/(ma+mb)); b->v = mad(b->v, n, im*ma/(ma+mb)); if (v < -2) { a->ev |= EV_BUMP; b->ev |= EV_BUMP; } }
    }
}
static void slip(Kart *k) {
    bool in = false; float u = dot(k->v, k->f); if (k->gnd && u > CLASS_V[R.cls]*.75f && k->boost <= 0) for (int i = 0; i < nk; i++) { const Kart *q = &K[i]; if (q == k || q->resp > 0) continue; V3 d = sub(q->p, k->p); float a = dot(d, k->f); if (a > 3 && a < 15 && fabsf(dot(d, kart_right(k))) < 1.4f && dot(q->v, k->f) > 12) in = true; }
    if (in) { k->slip += DT; if (k->slip > 1.5f) { k->slip = 0; kart_boost(k, .9f); k->ev |= EV_SLIP; } } else k->slip = fmaxf(0, k->slip-DT*2);
}
static void places(void) {
    for (int i = 0; i < nk; i++) { int r = 1; const Kart *a = &K[i]; for (int j = 0; j < nk; j++) { if (i == j) continue; const Kart *b = &K[j]; bool up;
        if (R.mode == M_BATTLE) { int x = a->balloons*100+a->score, y = b->balloons*100+b->score; if (a->out != b->out) up = a->out; else if (a->out && fabsf(a->fin-b->fin) > .01f) up = b->fin > a->fin; else up = y > x || (y == x && (b->human > a->human || (b->human == a->human && j < i))); }
        else if (a->done || b->done) up = b->done && (!a->done || b->fin < a->fin || (b->fin == a->fin && j < i)); else up = b->dist > a->dist || (b->dist == a->dist && j < i);
        r += up; } K[i].rank = r; }
}
void race_step(const Input *human) {
    R.steps++; int h = 0;
    for (int i = 0; i < nk; i++) K[i].ev = 0;
    for (int i = 0; i < nk; i++) { Kart *k = &K[i]; Input in = {0}; if (k->human && !k->done) in = human[h++]; else { if (k->human) h++; if (R.count <= 0 || AR) in = ai_drive(k); } k->in = in; }
    if (R.count > 0) {          // the grid: gas held from the right moment gives a flying start
        R.count--; for (int i = 0; i < nk; i++) { Kart *k = &K[i]; if (k->in.gas) k->rev += DT; else k->rev = 0; if (!R.count) { if (k->human) { if (k->rev > .45f && k->rev < 1.35f) kart_boost(k, 1.2f); else if (k->rev >= 1.9f) { k->spin = .7f; k->ev |= EV_HIT; } } else if (rnd() < .3f) kart_boost(k, .7f); k->rev = 0; } k->was = k->in; }
        return;
    }
    R.clock += DT; for (int i = 0; i < nk; i++) { kart_step(&K[i]); }
    bumps(); items_step();
    if (!AR) for (int i = 0; i < nk; i++) {
        Kart *k = &K[i]; slip(k); float L = T.r[0].len, s = pos_main(&k->g), d = s-k->last; if (d < -L/2) d += L; if (d > L/2) d -= L; k->last = s; k->dist += d;
        int lap = k->dist < 0 ? 0 : (int)(k->dist/L); if (lap > k->lap) { k->lap = lap; float t = R.clock-k->lap0; k->lap0 = R.clock; if (k->best == 0 || t < k->best) k->best = t; if (lap >= R.laps && !k->done) { k->done = true; k->fin = R.clock-(k->dist-L*lap)/fmaxf(5, len(k->v)); k->ev |= EV_FIN; } else k->ev |= EV_LAP; k->want = -1; }
    }
    places();
    if (R.mode == M_BATTLE) {
        int alive = 0, hum = 0; for (int i = 0; i < nk; i++) { alive += !K[i].out; hum += K[i].human && !K[i].out; if (!K[i].out) K[i].fin = R.clock; }
        if (!R.last && R.clock > BATTLE_SECS-40) { R.last = true; for (int i = 0; i < nk; i++) if (K[i].balloons > 1) K[i].balloons = 1; }          // so that somebody wins
        if (alive <= 1 || (!hum && R.nhuman) || R.clock > BATTLE_SECS+60) R.over = true;
    } else { int left = 0, any = 0; for (int i = 0; i < nk; i++) { left += K[i].human && !K[i].done; any += !K[i].done; } if (R.nhuman ? !left : !any) R.over = true; }
}
