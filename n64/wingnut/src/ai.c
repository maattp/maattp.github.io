// The other drivers. They press the same buttons as a player does.
#include "core.h"
static int next_tile(int from, int goal) {          // breadth first from the goal back to us
    static int16_t nx[NODES][4], q[NODES]; static uint8_t seen[NODES]; static const ArenaDef *done; if (done != AR) { done = AR; for (int t = 0; t < NODES; t++) for (int d = 0; d < 4; d++) nx[t][d] = t < GRID*GRID || arena_deck(t-GRID*GRID) > 0 ? arena_step(t, d) : -1; }
    static const int8_t STEP[4] = {1, -1, GRID, -GRID}; memset(seen, 0, sizeof seen); int a = 0, b = 0; q[b++] = goal; seen[goal] = 5;
    while (a < b) { int c = q[a++], t = c % (GRID*GRID); if (c == from) { int r = from; for (int k = 0; k < 2 && seen[r] < 5; k++) { if (k && seen[r] != seen[from]) break; r = nx[r][seen[r]-1]; } return r; }
        for (int d = 0; d < 4; d++) { int p = t-STEP[d]; if (p < 0 || p >= GRID*GRID || (d < 2 && p/GRID != t/GRID)) continue; for (int l = 0; l < 2; l++, p += GRID*GRID) if (!seen[p] && nx[p][d] == c) { seen[p] = d+1; q[b++] = p; } } }
    return goal;
}
static float aim(const Kart *k, V3 at) { V3 d = sub(at, k->p); d = mad(d, k->up, -dot(d, k->up)); return atan2f(dot(d, kart_right(k)), dot(d, k->f)); }       // right is positive
static void use_items(Kart *k, Input *in) {
    if (k->held) { in->item = k->held_t < k->use_t; if (!in->item && k->held == IT_GREASE) in->pitch = 0; return; }
    if (!k->item[0] || k->roul > 0 || k->ai_t > 0) return; int it = k->item[0]; bool go = false; float near = 1e9f, behind = 1e9f;
    for (int i = 0; i < nk; i++) { const Kart *q = &K[i]; if (q == k || q->out || q->resp > 0) continue; V3 d = sub(q->p, k->p); float l = len(d), a = aim(k, q->p); if (fabsf(a) < .2f && l < near && fabsf(dot(d, k->up)) < 2) near = l; if (fabsf(a) > 2.8f && l < behind) behind = l; if (it == IT_HORN && l < 9) go = true; }
    if (it == IT_TURBO || it == IT_TURBO3) go = k->gnd && fabsf(k->steer) < .3f && k->boost <= 0; else if (it == IT_GREASE) go = behind < 22; else if (it == IT_HUB || it == IT_HUB3 || it == IT_BARREL) go = near < (it == IT_BARREL ? 24 : 34); else if (it == IT_HORNET) go = k->rank > 1 || behind < 15;
    else if (it != IT_HORN) go = it != IT_KING || k->rank > 1;
    k->use_t = it == IT_GREASE || it == IT_HORNET ? .5f+rnd()*2 : .15f; if (go) { in->item = !k->itwas; k->ai_t = AR ? .3f+rnd()*.5f : .6f+rnd()*(k->cnt[0] > 1 ? .8f : 2); }
}
static float since[8];
static Input battle(Kart *k) {
    Input in = {0}; k->lane_t -= DT; int here = k->g.idx; if (here < 0) return in; V3 to; const Kart *foe = NULL; float fd = 1e9f;
    for (int i = 0; i < nk; i++) if (&K[i] != k && !K[i].out && K[i].resp <= 0) { float l = len(sub(K[i].p, k->p)); if (l < fd) { fd = l; foe = &K[i]; } }
    if (k->lane_t <= 0 || here == k->goal) {
        k->lane_t = .35f+rnd()*.3f; int goal = -1; static int bx[8], fo[8]; static float till[8]; int I = k->id; if (R.clock < 1) { till[I] = 0; bx[I] = fo[I] = -1; }          // where it is off to: kept for a while, and not always the nearest, or nobody ever goes upstairs
        bool need = !k->item[0] || !foe;
        if (need) { if (bx[I] < 0 || bx[I] >= nabox || abox[bx[I]].t > .7f || R.clock > till[I]) { bx[I] = -1; float best = 1e9f; for (int i = 0; i < nabox; i++) { if (abox[i].t > .7f) continue; float l = (20+len(sub(abox[i].p, k->p)))*(.4f+rnd()*1.6f); if (l < best) { best = l; bx[I] = i; } } till[I] = R.clock+9; } fo[I] = -1; if (bx[I] >= 0) goal = arena_node(abox[bx[I]].p); }
        else { bx[I] = -1; if (fo[I] < 0 || K[fo[I]].out || K[fo[I]].resp > 0 || R.clock > till[I]) { float best = 1e9f; for (int i = 0; i < nk; i++) { if (i == I || K[i].out) continue; float l = (15+len(sub(K[i].p, k->p)))*(.4f+rnd()*1.6f); if (l < best) { best = l; fo[I] = i; } } till[I] = R.clock+8; } goal = K[fo[I]].g.idx; }
        if (since[I] > 5) { goal = -1; since[I] = 0; bx[I] = fo[I] = -1; till[I] = 0; }          // getting nowhere: off to somewhere else
        if (goal < 0) goal = (int)(rnd()*GRID*GRID); k->goal = next_tile(here, goal);
    }
    to = arena_mid(k->goal < 0 ? here : k->goal); if (foe && k->item[0] && fd < 16 && fabsf(foe->p.y-k->p.y) < 1) to = foe->p;
    float a = aim(k, to); in.steer = clampf(a*2, -1, 1); float u = dot(k->v, k->f); float l = len(sub(to, k->p)), want = fabsf(a) < .6f ? 99 : l < 9 ? 4.5f : 10; if (fabsf(a) > 1.1f && l < 7) { in.steer = 0; want = 12; } in.gas = u < want; in.brake = u > want+1.5f;          // too near to turn to: drive on first, rather than round and round it
    static V3 spot[8]; if (R.clock < 1 || len(sub(spot[k->id], k->p)) > 9) { spot[k->id] = k->p; since[k->id] = 0; } else since[k->id] += DT; if (since[k->id] > 4 && k->item[0]) in.item = (int)(R.clock*8) & 1;
    if (u < 3 && k->rev <= 0 && k->resp <= 0 && k->spin <= 0 && k->tumble <= 0) { k->stuck += DT; if (k->stuck > .5f) { k->rev = .7f; k->stuck = 0; } } else k->stuck = 0;
    if (k->rev > 0) { k->rev -= DT; in.gas = false; in.brake = true; in.steer = -in.steer; }
    use_items(k, &in); return in;
}
static V3 ahead(const Kart *k, int want, float d, float lane) {         // a point further along the way this driver wants to go
    const Rib *M = &T.r[0]; int rb = k->g.rib; float s = k->g.s+d;
    if (rb) { const Rib *r = &T.r[rb]; if (s < r->len) { const Smp *q = &r->s[rib_idx(rb, s, NULL)]; return rib_at(rb, s, lane*(q->hw-1.4f), 0); } s = r->b+(s-r->len); }
    else if (want > 0) { const Rib *r = &T.r[want]; float q = s-r->a; if (q > M->len/2) q -= M->len; if (q < -M->len/2) q += M->len; if (q > 0 && q < 70) { float e = fminf(q, r->len-1); const Smp *p = &r->s[rib_idx(want, e, NULL)]; return rib_at(want, e, lane*.5f*(p->hw-1.4f), 0); } }
    const Smp *q = &M->s[rib_idx(0, s, NULL)]; return rib_at(0, s, lane*(q->hw-1.5f), 0);
}
static void think(Kart *k) {            // a few times a second: which line to take
    float hw = k->g.hw; k->lane_t -= DT*8; if (k->lane_t <= 0) { k->lane_t = 1.5f+rnd()*3; k->lane = (rnd()*2-1)*.7f; } float lane = k->lane;
    int rb = k->g.rib, me = k->g.idx, N = T.r[rb].n; float best = 99;
    for (int i = 0; i < T.nobj; i++) {
        const Obj *o = &T.o[i]; if (o->rib != rb) continue; int di = o->idx-me; if (T.r[rb].loop && di < 0) di += N; if (di < 1 || di > 9 || box_t[i] > 0) continue;
        if (o->kind == O_HAZ) { float l = dot(sub(haz_pos(o, NULL), rib_at(rb, o->s, 0, 0)), T.r[rb].s[o->idx].r); if (di < 7 && fabsf(l-k->g.lat) < 3.2f) lane = (l > 0 ? l-4.5f : l+4.5f)/hw, best = -1; continue; }
        float w = o->kind == O_PAD ? 1 : o->kind == O_BOX && !k->item[1] ? 1.5f : o->kind == O_RAMP ? 2 : o->kind == O_NUTS ? 3 : 99; if (w > 50) continue; float q = fabsf(o->lat-k->g.lat)*w+di*.3f; if (q < best && fabsf(o->lat-k->g.lat) < di*1.7f) { best = q; lane = o->lat/fmaxf(3, hw-1.5f); }
    }
    for (int i = 0; i < NENT; i++) if (E[i].kind == E_GREASE || E[i].kind == E_BARREL) { int di = E[i].g.idx-me; if (T.r[rb].loop && di < 0) di += N; if (E[i].g.rib != rb || di > 6) continue; float l = E[i].g.lat; if (fabsf(l-k->g.lat) < 2 && k->skill > .3f) lane = (l > 0 ? l-3.5f : l+3.5f)/hw; }
    k->lane += (clampf(lane, -.95f, .95f)-k->lane)*.5f;
    if (k->shrink > 0 && !k->g.rib) k->want = 0; if (k->want < 0) k->want = T.nrib > 1 && rnd() < .3f ? 1+(int)(rnd()*(T.nrib-1)) : 0;
    if (k->g.fl & F_GAP && !rb) k->lane *= .6f;
    float front = -1e9f; for (int i = 0; i < nk; i++) if (K[i].human) front = fmaxf(front, K[i].dist);          // nobody gets lost at the front or the back
    float p = k->human ? 1 : .95f+.05f*k->skill; if (front > -1e8f && !k->human) { float d = k->dist-front; p *= d > 0 ? 1-.05f*clampf((d-15)/60, 0, 1) : 1+.05f*clampf((-d-30)/90, 0, 1); } if (!k->human) p *= R.cls == 0 ? .945f : R.cls == 1 ? .975f : 1; k->pace = p;
}
Input ai_drive(Kart *k) {
    if (k->ai_t > 0) k->ai_t -= DT; if (AR) return battle(k);
    Input in = {0}; if ((R.steps+k->id) % 8 == 0) think(k);
    float u = dot(k->v, k->f), look = 7+fmaxf(u, 8)*.5f; V3 a = ahead(k, k->want, look, k->lane); float e = aim(k, a), w = e*3.1f, top = mixf(1.9f, 1.12f, clampf(u/24, 0, 1))*k->hnd; in.gas = true;
    V3 t0 = norm(sub(ahead(k, k->want, 15, 0), ahead(k, k->want, 8, 0))), t1 = norm(sub(ahead(k, k->want, 41, 0), ahead(k, k->want, 34, 0))); float bend = atan2f(dot(t1, cross(t0, v3(0, 1, 0))), dot(t1, t0));
    if (k->calm > 0) k->calm -= DT;
    if (k->drift) { k->calm = 1.6f; float x = (w*k->dd/k->hnd-.78f)/.66f; in.steer = k->dd*clampf(x, -1, 1); in.drift = x > -2.3f && !(k->lvl >= 1 && bend*k->dd < .16f) && !(k->lvl == 0 && bend*k->dd < -.1f); }
    else { in.steer = clampf(w/top, -1, 1); bool go = fabsf(bend) > .5f && u > 15 && k->gnd && !(T.r[k->g.rib].s[k->g.idx].fl & F_ICE); if (k->hop > 0) { k->calm = 1.6f; in.drift = true; in.steer = bend > 0 ? 1 : -1; } else if (go && w*(bend > 0 ? 1 : -1) > .5f && k->calm <= 0 && k->skill > .15f) in.drift = !k->was.drift; }
    if (!k->gnd && k->launch > 0 && !k->trick && k->launch < .3f+.1f*k->skill) in.drift = !k->was.drift;
    if (fabsf(e) > .95f && u > 13) { in.gas = false; in.brake = fabsf(e) > 1.2f; }
    if (fabsf(u) < 2.5f && k->resp <= 0 && k->spin <= 0 && k->tumble <= 0 && R.count <= 0) { k->stuck += DT; if (k->stuck > 1.1f) { k->rev = .9f; k->stuck = .4f; } } else if (k->stuck > 0) k->stuck -= DT*.5f;
    if (k->rev > 0) { k->rev -= DT; in.gas = in.drift = false; in.brake = true; in.steer = -in.steer; }
    use_items(k, &in); return in;
}
