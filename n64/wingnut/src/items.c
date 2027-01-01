// Boxes, nuts, and everything that can be thrown, dropped or let loose.
#include "core.h"
Ent E[NENT]; float box_t[MAXOBJ]; ABox abox[24]; int nabox;
const char *const ITEMS[IT_N] = {"", "TURBO CAN", "TURBO CANS", "OIL SLICK", "HUBCAP", "HUBCAPS", "HORNET", "BOOM BARREL", "BUBBLE SHIELD", "PAINT BOMB", "AIR HORN", "SUPER STAR", "LIGHTNING", "KING HORNET", "ROCKET"};
//                                 turbo x3  gre hub x3  hor bar bub spl horn star storm king rocket     out of 100, by how far back you are
static const uint8_t ODDS[5][IT_N] = {
    {0, 12, 0, 34, 24, 0, 0, 6, 12, 0, 12, 0, 0, 0, 0}, {0, 18, 4, 14, 16, 8, 18, 10, 8, 2, 2, 0, 0, 0, 0}, {0, 16, 16, 4, 6, 14, 22, 8, 4, 6, 0, 3, 0, 1, 0},
    {0, 6, 32, 0, 0, 10, 16, 6, 0, 8, 0, 12, 4, 4, 2}, {0, 0, 32, 0, 0, 0, 6, 0, 0, 4, 0, 26, 12, 6, 14} };
static const uint8_t BODDS[IT_N] = {0, 0, 0, 15, 15, 12, 22, 16, 0, 0, 8, 7, 5, 0, 0};

void items_reset(void) {
    memset(E, 0, sizeof E); memset(box_t, 0, sizeof box_t); nabox = 0;
    if (AR) for (int t = 0; t < GRID*GRID && nabox < 24; t++) if (AR->k[t/GRID][t % GRID] == 'o') { abox[nabox].p = add(arena_mid(t), v3(0, 1.1f, 0)); abox[nabox++].t = 0; }
    if (AR) for (int t = 0; t < GRID*GRID && nabox < 24; t++) if (AR->d[t/GRID][t % GRID] >= 'a') { abox[nabox].p = add(arena_mid(t+GRID*GRID), v3(0, 1.1f, 0)); abox[nabox++].t = 0; }
}
V3 haz_pos(const Obj *o, V3 *vel) {
    if (o->par <= 0) { if (vel) *vel = v3(0, 0, 0); return o->p; }
    const Smp *s = &T.r[o->rib].s[o->idx]; float a = (R.clock/o->par+o->ph)*2*PI, w = s->hw-1.6f; if (vel) *vel = mul(s->r, cosf(a)*w*2*PI/o->par);
    return rib_at(o->rib, o->s, sinf(a)*w, 0);
}
bool item_used(int it) { return R.mode != M_BATTLE || BODDS[it]; }          // can it come out of a box here?
static Ent *spawn(int kind, int owner, V3 p, const Pos *g) {
    Ent *b = &E[0]; for (int i = 0; i < NENT; i++) { if (!E[i].kind) { b = &E[i]; break; } if (E[i].age > b->age) b = &E[i]; }
    memset(b, 0, sizeof *b); b->kind = kind; b->owner = owner; b->target = -1; b->p = p; b->g = *g; b->rad = 1.5f; return b;
}
static void blast(V3 p, int owner, const Pos *g, float rad, int with) { Ent *e = spawn(E_BLAST, owner, p, g); e->life = .7f; e->target = with; e->rad = rad; e->armed = true; }
void item_give(Kart *k) {
    int s = !k->item[0] ? 0 : !k->item[1] ? 1 : -1; if (s < 0 || k->out) return; const uint8_t *od = BODDS;
    if (R.mode != M_BATTLE) {           // the gap to the leader matters as much as the place
        int lead = 0; for (int i = 0; i < nk; i++) if (K[i].rank == 1) lead = i; float gap = K[lead].dist-k->dist, f = nk > 1 ? (k->rank-1.f)/(nk-1) : 0; float q = f*2.4f+clampf(gap/110, 0, 1.8f); int b = k->rank == 1 ? 0 : 1+(int)clampf(q, 0, 3); od = ODDS[b];
    }
    int tot = 0, it = 1; for (int i = 1; i < IT_N; i++) tot += od[i]; int r = (int)(rnd()*tot); for (it = 1; it < IT_N-1; it++) { r -= od[it]; if (r < 0) break; }
    k->item[s] = it; k->cnt[s] = it == IT_TURBO3 || it == IT_HUB3 ? 3 : 1; if (!s) k->roul = 1.1f; k->ev |= EV_BOX;
}
static void used(Kart *k) { if (--k->cnt[0] <= 0) { k->item[0] = k->item[1]; k->cnt[0] = k->cnt[1]; k->item[1] = k->cnt[1] = 0; } }
static bool throwable(int it) { return it == IT_GREASE || it == IT_HUB || it == IT_HUB3 || it == IT_HORNET || it == IT_BARREL; }
static void throw_it(Kart *k, int it) {
    bool back = it == IT_GREASE ? k->in.pitch > -.5f : k->in.pitch > .5f; float u = dot(k->v, k->f); V3 dir = mul(k->f, back ? -1 : 1), at = add(mad(k->p, dir, 2.6f), mul(k->up, .6f)); k->ev |= EV_THROW;
    if (it == IT_GREASE) { Ent *e = spawn(E_GREASE, k->id, at, &k->g); e->v = back ? v3(0, 0, 0) : add(mul(k->f, u+14), mul(k->up, 8)); e->life = 60; }
    else if (it == IT_BARREL) { Ent *e = spawn(E_BARREL, k->id, at, &k->g); e->v = add(mul(k->f, back ? 0 : u+13), mul(k->up, back ? 2 : 9)); e->life = back ? 2.2f : 1.7f; }
    else if (it == IT_HORNET) { Ent *e = spawn(E_HORNET, k->id, at, &k->g); e->life = 12; e->v = mul(dir, CLASS_V[R.cls]*1.5f); float best = 1e9f;
        for (int i = 0; i < nk; i++) { Kart *q = &K[i]; if (q == k || q->out || q->done || q->resp > 0) continue; if (R.mode == M_BATTLE) { V3 d = sub(q->p, k->p); float l = len(d)*(dot(d, k->f) > 0 ? 1 : 2.5f); if (l < best) { best = l; e->target = i; } } else if (q->rank == k->rank-1 && !back) e->target = i; } }
    else { Ent *e = spawn(E_HUB, k->id, at, &k->g); e->life = 9; e->v = mul(dir, CLASS_V[R.cls]*1.55f); }
}
static void zap(Kart *k, int by, int with) { k->ev |= EV_ZAP; k->hitby = by; k->hitw = with; }
void item_use(Kart *k) {
    int it = k->item[0]; if (!it || k->roul > 0) return;
    switch (it) {
        case IT_TURBO: case IT_TURBO3: kart_boost(k, 1.15f); break;
        case IT_BUBBLE: k->bubble = 12; k->ev |= EV_GOT; break;
        case IT_SPLAT: k->ev |= EV_SPLAT; for (int i = 0; i < nk; i++) if (K[i].rank < k->rank && !K[i].done && K[i].star <= 0 && K[i].splat <= 0) { K[i].splat = 4; zap(&K[i], k->id, IT_SPLAT); } break;
        case IT_HORN: k->ev |= EV_HORN; for (int i = 0; i < nk; i++) if (&K[i] != k && len(sub(K[i].p, k->p)) < 11) kart_hit(&K[i], 1, k->id, IT_HORN); for (int i = 0; i < NENT; i++) if (E[i].kind && E[i].kind != E_BLAST && len(sub(E[i].p, k->p)) < 15) E[i].kind = 0; { Ent *e = spawn(E_BLAST, k->id, k->p, &k->g); e->life = .5f; e->rad = 11; e->armed = false; } break;
        case IT_STAR: k->star = 7.5f; k->spin = k->tumble = k->shrink = 0; k->ev |= EV_STAR; break;
        case IT_STORM: k->ev |= EV_STORM; for (int i = 0; i < nk; i++) { Kart *q = &K[i]; if (q == k || q->done) continue; if (q->star > 0 || q->rocket > 0) continue; if (AR) { if (q->out || q->inv > 0) continue; if (q->bubble > 0) { q->bubble = 0; q->ev |= EV_POP; continue; } q->shrink = 7; q->boost = 0; zap(q, k->id, IT_STORM); continue; }          // in a battle it only makes small, and then they can be run over
            if (kart_hit(q, 0, k->id, IT_STORM)) q->shrink = 4+4.f*(nk-q->rank)/nk; } break;
        case IT_KING: { Ent *e = spawn(E_KING, k->id, mad(k->p, k->up, 3), &k->g); e->life = 30; k->ev |= EV_KING; break; }
        case IT_ROCKET: k->rocket = 4.5f; k->glide = false; k->spin = k->tumble = k->shrink = 0; k->ev |= EV_ROCKET; break;
        default: throw_it(k, it);
    }
    used(k);
}
static void kart_items(Kart *k) {
    if (k->roul > 0) { k->roul -= DT; if (k->roul <= 0) k->ev |= EV_GOT; }
    if (k->spin > 0 || k->tumble > 0 || k->resp > 0 || k->out || k->rocket > 0) { k->held = 0; k->itwas = k->in.item; return; }
    bool dn = k->in.item, was = k->itwas; k->itwas = dn; int it = k->item[0];
    if (k->held) { k->held_t += DT; if (!dn) { k->held = 0; item_use(k); } return; }
    if (dn && !was && it && k->roul <= 0) { if (throwable(it)) { k->held = it; k->held_t = 0; } else item_use(k); }
}
static V3 tail(const Kart *k) { return mad(mad(k->p, k->f, -1.9f), k->up, .5f); }
static void end(Ent *e) { e->kind = 0; }
static void ent_step(Ent *e) {
    e->age += DT; e->life -= DT; if (e->life <= 0) { if (e->kind == E_BARREL) { V3 p = e->p; int o = e->owner; Pos g = e->g; end(e); blast(p, o, &g, 7, IT_BARREL); return; } end(e); return; }
    float cv = CLASS_V[R.cls]; Pos *g = &e->g;
    switch (e->kind) {
        case E_GREASE: case E_BARREL:
            if (!e->armed || e->kind == E_BARREL) { e->v.y -= 25*DT; e->p = mad(e->p, e->v, DT); pos_find(g, e->p); float fl = e->kind == E_GREASE ? .05f : .6f; if (g->road && g->h < fl && g->h > -3) { e->p = mad(e->p, g->n, fl-g->h); e->v = e->kind == E_GREASE ? v3(0, 0, 0) : mad(mul(e->v, .96f), g->n, -dot(e->v, g->n)); e->armed = true; } else if (g->h < -6 || (!AR && e->p.y < -2)) { end(e); return; } }
            break;
        case E_HUB: case E_HORNET: {
            const Kart *t = e->kind == E_HORNET && e->target >= 0 ? &K[e->target] : NULL; float sp = cv*(e->kind == E_HUB ? 1.55f : 1.5f);
            if (t) {
                V3 d = sub(t->p, e->p); float l = len(d); V3 want;
                if (AR || l < 26) want = norm(d); else { V3 a = rib_at(g->rib, g->s+9, clampf(g->lat*.8f, -g->hw+2, g->hw-2), .6f); if (g->rib && g->s+9 > T.r[g->rib].len) a = rib_at(0, T.r[g->rib].b+9, 0, .6f); want = norm(sub(a, e->p)); }
                e->v = mul(norm(lerp3(norm(e->v), want, AR ? .06f : .14f)), sp); if (t->out || t->resp > 0) e->target = -1;
            }
            e->p = mad(e->p, e->v, DT); pos_find(g, e->p); float ride = .55f;
            if (AR && t && (arena_h(e->p.x+(e->v.x > 0 ? .8f : -.8f), e->p.z, e->p.y, NULL) > e->p.y+.6f || arena_h(e->p.x, e->p.z+(e->v.z > 0 ? .8f : -.8f), e->p.y, NULL) > e->p.y+.6f)) { e->p = mad(e->p, e->v, -DT); e->p.y += 14*DT; pos_find(g, e->p); break; }          // a hornet after somebody flies up a wall
            if (AR) { bool hit = false; if (arena_h(e->p.x+(e->v.x > 0 ? .6f : -.6f), e->p.z, e->p.y, NULL) > e->p.y+1.2f) { e->v.x *= -1; hit = true; } if (arena_h(e->p.x, e->p.z+(e->v.z > 0 ? .6f : -.6f), e->p.y, NULL) > e->p.y+1.2f) { e->v.z *= -1; hit = true; } if (hit) { if (e->kind == E_HORNET || ++e->armed > 6) { end(e); return; } e->p = mad(e->p, e->v, DT*2); } if (g->h > ride) e->p.y -= fminf(g->h-ride, 14*DT); else e->p.y += fminf(ride-g->h, .8f); }
            else {
                if (g->lat < -g->el+.6f || g->lat > g->er-.6f) { float s = g->lat < 0 ? 1 : -1; if (!(g->fl & (s > 0 ? F_WL : F_WR)) && !(g->fl & F_GAP)) { end(e); return; } float w = dot(e->v, g->r); if (w*s < 0) { e->v = mad(e->v, g->r, -2*w); if (e->kind == E_HORNET && e->target < 0) { end(e); return; } } e->p = mad(e->p, g->r, s*.3f); e->life -= .5f; }
                e->p = mad(e->p, g->n, clampf(ride-g->h, -14*DT, 1)); float vn = dot(e->v, g->n); e->v = mul(norm(mad(e->v, g->n, -vn)), sp);
            }
            break; }
        case E_KING: {
            int lead = -1; for (int i = 0; i < nk; i++) if (K[i].rank == 1) lead = i; for (int r = 2; lead >= 0 && K[lead].done && r <= nk; r++) for (int i = 0; i < nk; i++) if (K[i].rank == r && !K[i].done) { lead = i; r = 99; } if (lead < 0) { end(e); return; }
            Kart *t = &K[lead]; V3 d = sub(mad(t->p, t->up, 1), e->p); float l = len(d); if (l < 2.2f) { V3 p = t->p; int o = e->owner; Pos pg = t->g; end(e); blast(p, o, &pg, 8, IT_KING); return; }
            if (l < 30) e->p = mad(e->p, mul(d, 1/l), cv*2.2f*DT); else { float s = pos_main(g)+14; V3 a = rib_at(0, s, 0, 3.2f); g->rib = 0; e->p = mad(e->p, norm(sub(a, e->p)), cv*2.5f*DT); }
            e->v = d; if (g->rib) pos_init(g, 0, pos_main(g)); pos_find(g, e->p); if (e->age > 26) end(e);
            return; }
        case E_BLAST: if (e->armed && e->age > .05f && e->age < .3f) for (int i = 0; i < nk; i++) if (i != e->owner && len(sub(K[i].p, e->p)) < e->rad*.8f) kart_hit(&K[i], 1, e->owner, e->target); return;
    }
    for (int i = 0; i < nk; i++) {          // what it runs into
        Kart *k = &K[i]; if (k->resp > 0 || k->out || (i == e->owner && e->age < .6f)) continue; V3 d = sub(mad(k->p, k->up, .5f), e->p); float r = k->star > 0 ? 2.2f : e->kind == E_GREASE ? 1.25f : 1.5f;
        if (k->held && e->kind != E_GREASE && len(sub(tail(k), e->p)) < 1.5f) { k->held = 0; used(k); k->ev |= EV_BLOCK; if (e->kind == E_BARREL) e->life = 0; else end(e); return; }
        if (dot(d, d) > r*r) continue;
        if (e->kind == E_BARREL) { if (e->age > .25f) e->life = .001f; return; }
        kart_hit(k, 0, e->owner, e->kind == E_GREASE ? IT_GREASE : e->kind == E_HORNET ? IT_HORNET : IT_HUB); end(e); return;
    }
    if (e->kind == E_HUB || e->kind == E_HORNET) for (int i = 0; i < NENT; i++) { Ent *q = &E[i]; if (q == e || !q->kind || q->kind > E_BARREL) continue; if (len(sub(q->p, e->p)) < 1.3f) { if (q->kind == E_BARREL) q->life = .001f; else end(q); end(e); return; } }
}
void items_step(void) {
    for (int i = 0; i < nk; i++) kart_items(&K[i]);
    for (int i = 0; i < NENT; i++) if (E[i].kind) ent_step(&E[i]);
    for (int i = 0; i < T.nobj; i++) if (box_t[i] > 0) box_t[i] -= DT;
    for (int i = 0; i < nabox; i++) { if (abox[i].t > 0) { abox[i].t -= DT; continue; } for (int q = 0; q < nk; q++) if (!K[q].out && len(sub(K[q].p, abox[i].p)) < 2) { item_give(&K[q]); abox[i].t = R.clock > BATTLE_SECS ? 1.5f : 4; break; } }
    for (int q = 0; q < nk; q++) {
        Kart *k = &K[q]; if (k->resp > 0) continue;
        if (AR) { int t = k->g.idx-GRID*GRID; if (t >= 0 && k->gnd && k->boost < .5f && arena_lanes(t)) { V3 m = arena_mid(t+GRID*GRID), d = sub(k->p, m); bool x = arena_along(t); float s = x ? d.z : -d.x; if (fabsf(s) > .5f && dot(k->f, x ? v3(s, 0, 0) : v3(0, 0, s)) > .5f*fabsf(s)) kart_boost(k, .9f); } continue; }          // keep to the right: each lane boosts one way only
        for (int i = 0; i < T.nobj; i++) {
            const Obj *o = &T.o[i]; if (o->rib != k->g.rib) continue; int di = o->idx-k->g.idx; if (di > 2 || di < -2) { if (T.r[o->rib].loop && abs(di) > T.r[o->rib].n-3) {} else continue; }
            if (o->kind == O_RING) { float ds = k->g.s-o->s; if (!k->gnd && ds >= 0 && ds < 2.5f && fabsf(k->g.lat-o->lat) < 5 && fabsf(k->g.h+.5f-RING_H) < 5 && k->boost < .5f) { kart_boost(k, .8f); k->ev |= EV_NUT; } continue; }
            if (o->kind == O_PAD || o->kind == O_RAMP) {
                float ds = k->g.s-o->s; if (ds < 0 || ds > 5 || fabsf(k->g.lat-o->lat) > 2.3f || !k->gnd) continue;
                if (o->kind == O_PAD) { if (k->boost < .5f) kart_boost(k, o->rib ? 1.7f : 1); } else if (k->launch <= 0) { float u = dot(k->v, k->f); if (u > 6) { float up = 3+u*.27f; if (o->rib) up = fmaxf(up, kart_leap(k, o->s, u)); k->v = mad(k->v, k->g.n, up); k->p = mad(k->p, k->g.n, .3f); k->gnd = false; k->launch = .5f; if (k->hop > 0) kart_trick(k); k->drift = false; k->charge = 0; k->lvl = 0; } }
                continue;
            }
            if (box_t[i] > 0) continue;
            if (o->kind == O_HAZ) { V3 d = sub(haz_pos(o, NULL), k->p); if (dot(d, d) < 2.1f*2.1f) { if (k->star > 0 || k->rocket > 0) box_t[i] = 5; else kart_hit(k, 0, 255, 0); } continue; }
            V3 d = sub(o->p, k->p); float r = o->kind == O_BOX ? 2 : 1.9f; if (dot(d, d) > r*r+(k->glide ? 4 : 0)) continue;
            if (o->kind == O_BOX) { box_t[i] = 1.5f; item_give(k); } else { box_t[i] = 9; if (k->nuts < 10) k->nuts++; k->ev |= EV_NUT; if (k->boost < .12f) k->boost = .12f; }
        }
    }
}
