// Rules of the kitchen: moving, carrying, chopping, cooking, serving, and everything that goes wrong.
#include "sim.h"
#include <stdlib.h>
#include "level_gen.h"
World w;
const int nlevel = NLEVEL, ncoop = NCOOP; const LevelDef *LV(int i) { return &LEVEL[i]; }
#define B(c) (1<<(c))
const uint16_t RECIPE[NDISH] = { B(C_LETTUCE), B(C_LETTUCE)|B(C_TOMATO), B(C_LETTUCE)|B(C_TOMATO)|B(C_CHEESE), B(C_STOM), B(C_SONI), B(C_SMUS), B(C_BUN)|B(C_PATTY), B(C_BUN)|B(C_PATTY)|B(C_CHEESE), B(C_BUN)|B(C_PATTY)|B(C_LETTUCE)|B(C_TOMATO), B(C_CHIPS), B(C_CHIPS)|B(C_FISH) };
const uint8_t WORTH[NDISH] = { 30, 40, 50, 50, 50, 50, 60, 70, 80, 40, 70 };
#define WALK 4.3f
#define DASH 10.5f
#define RAD .30f
#define REACH .52f
#define CHOP_T 1.5f
#define WASH_T 1.5f
#define BURN_T 10.f                    // from ready to on fire
#define CL(x,a,b) ((x)<(a)?(a):(x)>(b)?(b):(x))
static float rnd(void) { w.rng = w.rng*1664525u+1013904223u; return (w.rng>>12 & 0xFFFF)/65536.f; }
static void ev(int type, int who, float x, float z, int a) { if (w.nev < 48) w.ev[w.nev++] = (Event){ type, who, x, z, a }; }
#define WHO(c) ((int)((c)-w.ch))

// ------------------------------------------------------------------ places
static const float DX[4] = {1, -1, 0, 0}, DZ[4] = {0, 0, -1, 1};      // > < ^ v
void group_at(int g, float t, float *x, float *z) {
    *x = *z = 0; if (!g) return; const Motion *m = &w.lv->mo[g-1]; float c = 2*(m->hold+m->move), u = fmodf(t+m->phase, c), k;
    if (u < m->hold) k = 0; else if (u < m->hold+m->move) k = (u-m->hold)/m->move; else if (u < 2*m->hold+m->move) k = 1; else k = 1-(u-2*m->hold-m->move)/m->move;
    k = k*k*(3-2*k); *x = m->dx*k; *z = m->dz*k;
}
void st_pos(const Station *s, float *x, float *z) { *x = s->cx+w.gx[s->grp]; *z = s->cz+w.gz[s->grp]; }
void st_item_pos(const Station *s, float *x, float *z) { st_pos(s, x, z); if (s->type == T_BELT) { float k = s->belt-.5f; *x += DX[s->dir]*k; *z += DZ[s->dir]*k; } }
static int cell(float v) { return (int)floorf(v+.5f); }
int floor_under(float x, float z) {
    for (int g = 0; g <= w.lv->ngr; g++) { int cx = cell(x-w.gx[g]), cz = cell(z-w.gz[g]); if (cx >= 0 && cz >= 0 && cx < w.lv->w && cz < w.lv->h && w.flo[cz][cx] && w.grp[cz][cx] == g) return g; }
    return -1;
}
static int floor_near(float x, float z) { int g = floor_under(x, z); for (int i = 0; i < 4 && g < 0; i++) g = floor_under(x+DX[i]*.2f, z+DZ[i]*.2f); return g; }       // toes over the edge still count
int vent_state(int x, int z) { float u = fmodf(w.t+((x+z) & 1)*3.5f, 7); return u < 3.9f ? 0 : u < 5.4f ? 1 : 2; }
bool car_pos(int i, float ahead, float *z) {
    const Lane *c = &w.lv->car[i]; float span = w.lv->h+12, u = fmodf(w.t+ahead+c->phase, c->period), v = 8.5f; if (u*v > span) return false; *z = c->dir > 0 ? u*v-6 : w.lv->h+6-u*v; return true;
}
float clock_speed(void) { return w.left < 30 ? 1.25f : 1; }

// ------------------------------------------------------------------ food
bool choppable(const Item *i) { return i->kind == K_ING && !i->chopped && i->ing != I_BUN; }
int item_comp(const Item *i) {          // what this turns into on a plate, or -1
    if (i->kind == K_ING) { if (i->ing == I_BUN) return C_BUN; if (!i->chopped) return -1; return i->ing == I_LETTUCE ? C_LETTUCE : i->ing == I_TOMATO ? C_TOMATO : i->ing == I_CHEESE ? C_CHEESE : -1; }
    if (i->kind < K_POT || i->kind > K_BASKET || !i->n || i->burnt) return -1;
    return i->kind == K_POT ? (i->ing == I_TOMATO ? C_STOM : i->ing == I_ONION ? C_SONI : C_SMUS) : i->kind == K_PAN ? C_PATTY : i->ing == I_POTATO ? C_CHIPS : C_FISH;
}
float item_need(const Item *i) { return i->kind == K_POT ? 4*i->n : 7; }
bool item_done(const Item *i) { return i->kind >= K_POT && i->kind <= K_BASKET && !i->burnt && i->n >= (i->kind == K_POT ? 3 : 1) && i->t >= item_need(i); }
static bool on_menu(uint16_t m) { for (int d = 0; d < NDISH; d++) if (w.lv->menu[d] && !(m & ~RECIPE[d])) return true; return false; }
static bool plate_ok(const Item *p) { return p->kind == K_PLATE && !p->dirty && p->n == 1; }
bool can_add(const Item *v, const Item *i) {
    if (i->kind != K_ING) return false; if (plate_ok(v)) { int c = item_comp(i); return c >= 0 && !(v->comps & B(c)) && on_menu(v->comps | B(c)); }
    if (!i->chopped || v->burnt) return false;
    if (v->kind == K_POT) return v->n < 3 && (i->ing == I_TOMATO || i->ing == I_ONION || i->ing == I_MUSH) && (!v->n || v->ing == i->ing);
    if (v->kind == K_PAN) return !v->n && i->ing == I_MEAT;
    return v->kind == K_BASKET && !v->n && (i->ing == I_POTATO || i->ing == I_FISH);
}
static void add(Item *v, Item *i) { if (v->kind == K_PLATE) v->comps |= B(item_comp(i)); else { v->ing = i->ing; v->n++; } *i = (Item){0}; }
static void empty(Item *v) { v->n = 0; v->ing = 0; v->t = 0; v->burnt = 0; }
static bool can_pour(const Item *v, const Item *p) { int c = item_done(v) ? item_comp(v) : -1; return c >= 0 && plate_ok(p) && !(p->comps & B(c)) && on_menu(p->comps | B(c)); }

static void serve(Chef *c, Station *s) {
    Team *t = &w.tm[c->team]; float x, z; st_pos(s, &x, &z); int hit = -1; for (int i = 0; i < t->n; i++) if (RECIPE[t->ord[i].dish] == c->hold.comps) { hit = i; break; }
    if (hit < 0) { t->combo = 1; ev(EV_WRONG, WHO(c), x, z, 0); }
    else {
        float k = t->ord[hit].t/t->ord[hit].max; if (hit) t->combo = 1; int tip = (k > .6f ? 12 : k > .3f ? 8 : 4)*t->combo, pts = WORTH[t->ord[hit].dish]+tip; t->score += pts; t->tips += tip; t->served++; ev(EV_SERVE, WHO(c), x, z, pts | t->combo<<16);
        if (!hit && t->combo < 4) t->combo++; if (t->combo > t->best) t->best = t->combo; for (int i = hit; i < t->n-1; i++) t->ord[i] = t->ord[i+1]; t->n--; if (t->n < 2) t->spawn = fminf(t->spawn, 2.5f);
    }
    c->hold = (Item){0}; if (t->nret < 8) t->ret[t->nret++] = 6; s->pop = 1;
}
// Putting h down on a station, or into what stands there.
int drop_on(Item *h, Station *s, bool dry) {
    Item *t = &s->it; if (!h->kind || s->fire > 0) return 0;
    switch (s->type) {
    case T_WALL: case T_HATCH: case T_RETURN: return 0;
    case T_TRASH: if (h->kind == K_ING) { if (!dry) *h = (Item){0}; return EV_TRASH; } if (h->kind == K_PLATE && h->comps) { if (!dry) h->comps = 0; return EV_TRASH; } if (h->kind >= K_POT && h->kind <= K_BASKET && h->n) { if (!dry) empty(h); return EV_TRASH; } return 0;
    case T_RACK: if (!plate_ok(h) || h->comps) return 0; if (!dry) { if (t->kind) t->n++; else *t = *h; *h = (Item){0}; } return EV_PUT;
    case T_SINK: if (h->kind != K_PLATE || !h->dirty) return 0; if (!dry) { if (t->kind) t->n += h->n; else *t = *h; *h = (Item){0}; } return EV_PUT;
    case T_CRATE: if (h->kind == K_ING && h->ing == s->ing && !h->chopped && h->t <= 0) { if (!dry) *h = (Item){0}; return EV_PUT; } return 0;
    }
    if (!t->kind) {
        if (s->type == T_BOARD && h->kind != K_ING) return 0; if (s->type == T_STOVE && h->kind != K_POT && h->kind != K_PAN) return 0; if (s->type == T_FRYER && h->kind != K_BASKET) return 0;
        if (!dry) { *t = *h; *h = (Item){0}; s->belt = .5f; } return EV_PUT;
    }
    if (can_add(t, h)) { if (!dry) add(t, h); return EV_ADD; }
    if (can_add(h, t)) { if (!dry) add(h, t); return EV_ADD; }
    if (can_pour(h, t)) { if (!dry) { t->comps |= B(item_comp(h)); empty(h); } return EV_POUR; }
    if (can_pour(t, h)) { if (!dry) { h->comps |= B(item_comp(t)); empty(t); } return EV_POUR; }
    if (plate_ok(h) && plate_ok(t) && h->comps && t->comps && !(h->comps & t->comps) && on_menu(h->comps | t->comps)) { if (!dry) { t->comps |= h->comps; h->comps = 0; } return EV_ADD; }
    if (h->kind == K_PLATE && t->kind == K_PLATE && h->dirty && t->dirty) { if (!dry) { t->n += h->n; *h = (Item){0}; } return EV_PUT; }
    if (s->type == T_BOARD && choppable(h) && t->kind == K_ING && !choppable(t)) { if (!dry) { Item q = *t; *t = *h; *h = q; } return EV_PICK; }       // swap the next one in
    return 0;
}
int chef_act(Chef *c, Station *s, bool dry) {
    Item *h = &c->hold, *t = &s->it; if (s->fire > 0) return 0;
    if (s->type == T_HATCH) { if (h->kind != K_PLATE || h->dirty || !h->comps) return 0; if (!dry) serve(c, s); return EV_SERVE; }
    if (s->type == T_CRATE) {
        if (!h->kind) { if (!dry) *h = (Item){ .kind = K_ING, .ing = s->ing, .n = 1 }; return EV_PICK; }
        Item q = { .kind = K_ING, .ing = s->ing, .n = 1 }; if (can_add(h, &q)) { if (!dry) add(h, &q); return EV_ADD; }
    }
    if (h->kind) return drop_on(h, s, dry);
    if (!t->kind || s->type == T_SINK || s->type == T_WALL) return 0;
    if (!dry) { *h = *t; if (t->kind == K_PLATE && !t->dirty && t->n > 1) { h->n = 1; t->n--; } else *t = (Item){0}; } return EV_PICK;
}

// ------------------------------------------------------------------ throwing
static Loose *loose_new(void) { for (int i = 0; i < NLOOSE; i++) if (!w.lo[i].on) return &w.lo[i]; Loose *b = &w.lo[0]; for (int i = 1; i < NLOOSE; i++) if (!w.lo[i].fly && w.lo[i].t > b->t) b = &w.lo[i]; return b; }
static bool throw_aim(const Chef *c, float *ax, float *az, int *ad) {       // helped towards an open pair of hands, a board, a pot, a plate or a free counter near the line of the throw
    float bs = 1e9f, tx = 0, tz = 0; int dst = -1; bool got = false;
    for (int i = 0; i < w.nch; i++) { Chef *o = &w.ch[i]; if (o == c || (o->x == c->x && o->z == c->z) || o->hold.kind || o->dead > 0 || o->team != c->team) continue; float dx = o->x-c->x, dz = o->z-c->z, d = sqrtf(dx*dx+dz*dz); if (d < 1 || d > 7.5f) continue; float cs = (dx*c->fx+dz*c->fz)/d; if (cs < .90f) continue; float s = d*.2f+(1-cs)*14-1; if (s < bs) { bs = s; tx = o->x+o->vx*.25f; tz = o->z+o->vz*.25f; dst = -1; got = true; } }
    for (int i = 0; i < w.nst; i++) {
        Station *s = &w.st[i]; if (s->type == T_TRASH || s->type == T_CRATE || !drop_on((Item *)&c->hold, s, true)) continue; float x, z; st_pos(s, &x, &z); float dx = x-c->x, dz = z-c->z, d = sqrtf(dx*dx+dz*dz); if (d < 1.3f || d > 7) continue; float cs = (dx*c->fx+dz*c->fz)/d; if (cs < .93f) continue;
        float v = d*.2f+(1-cs)*16-(s->it.kind ? 1.2f : s->type == T_BOARD && choppable(&c->hold) ? .9f : 0); if (v < bs) { bs = v; tx = x; tz = z; dst = i; got = true; }
    }
    *ax = tx; *az = tz; *ad = dst; return got;
}
int throw_dst(const Chef *c, float fx, float fz) { Chef k = *c; k.fx = fx; k.fz = fz; k.x = c->x; float x, z; int d; return throw_aim(&k, &x, &z, &d) ? d : -2; }
static void throw_item(Chef *c) {
    float tx, tz; int dst, me = WHO(c); bool got = throw_aim(c, &tx, &tz, &dst);
    if (!got) { float r = 4.2f; for (float q = .5f; q <= 4.2f; q += .25f) { int cx = cell(c->x+c->fx*q), cz = cell(c->z+c->fz*q); if (cx < 0 || cz < 0 || cx >= w.lv->w || cz >= w.lv->h) { if (!w.lv->fall) { r = q-.75f; break; } } else if (w.at[cz][cx] >= 0 && w.st[w.at[cz][cx]].type == T_WALL) { r = q-.75f; break; } } tx = c->x+c->fx*r; tz = c->z+c->fz*r; }
    Loose *l = loose_new(); float dx = tx-c->x, dz = tz-c->z, d = sqrtf(dx*dx+dz*dz); *l = (Loose){ .it = c->hold, .on = true, .fly = true, .who = me, .dst = dst, .sx = c->x+c->fx*.3f, .sz = c->z+c->fz*.3f, .dx = tx, .dz = tz, .T = .16f+d*.075f }; l->x = l->sx; l->z = l->sz; l->y = .8f; c->hold = (Item){0}; c->throw_t = .25f; ev(EV_THROW, me, c->x, c->z, 0);
}
static void loose_step(Loose *l) {
    l->t += STEP;
    if (!l->fly) { int g = floor_under(l->x, l->z); if (g < 0 && w.lv->fall) { l->on = false; ev(EV_SPLASH, -1, l->x, l->z, 0); } else if (g > 0) { l->x += w.gvx[g]*STEP; l->z += w.gvz[g]*STEP; } return; }
    if (l->dst >= 0) st_pos(&w.st[l->dst], &l->dx, &l->dz);
    float k = fminf(1, l->t/l->T), d = l->T*3; l->x = l->sx+(l->dx-l->sx)*k; l->z = l->sz+(l->dz-l->sz)*k; l->y = .8f+(l->dst >= 0 ? .1f*k : -.75f*k*k)+d*k*(1-k)*.9f;
    for (int i = 0; i < w.nch; i++) { Chef *c = &w.ch[i]; if (i == l->who || c->hold.kind || c->dead > 0 || l->t < .1f) continue; float dx = c->x-l->x, dz = c->z-l->z; if (dx*dx+dz*dz < .32f && l->y < 1.8f && (l->dst < 0 || k < .75f)) { c->hold = l->it; c->pop = 1; l->on = false; ev(EV_CATCH, i, c->x, c->z, l->who); return; } }
    if (k < 1) return;
    if (l->dst >= 0) { Station *s = &w.st[l->dst]; int e = drop_on(&l->it, s, false); if (e) { s->pop = 1; l->on = false; ev(e == EV_ADD ? EV_ADD : EV_LAND, l->who, l->x, l->z, 0); return; } }
    int cx = cell(l->x), cz = cell(l->z); Station *s = cx >= 0 && cz >= 0 && cx < w.lv->w && cz < w.lv->h && w.at[cz][cx] >= 0 && !w.grp[cz][cx] ? &w.st[w.at[cz][cx]] : NULL;
    if (s && s->type != T_TRASH && drop_on(&l->it, s, false)) { s->pop = 1; l->on = false; ev(EV_LAND, l->who, l->x, l->z, 0); return; }
    if (floor_under(l->x, l->z) >= 0) { l->fly = false; l->y = 0; l->t = 0; ev(EV_LAND, l->who, l->x, l->z, 1); return; }
    if (s || !w.lv->fall) {     // came down on something full: hop to the nearest bit of floor
        float b = 1e9f; for (int z = 0; z < w.lv->h; z++) for (int x = 0; x < w.lv->w; x++) if (w.flo[z][x] && !w.grp[z][x]) { float q = (x-l->x)*(x-l->x)+(z-l->z)*(z-l->z); if (q < b) { b = q; l->dx = x; l->dz = z; } } l->sx = l->x; l->sz = l->z; l->t = 0; l->T = .25f; l->dst = -1; l->who = -1; return; }
    l->on = false; ev(EV_SPLASH, -1, l->x, l->z, 0);
}

// ------------------------------------------------------------------ chefs
static float st_dist(const Station *s, float x, float z) { float sx, sz; st_pos(s, &sx, &sz); float dx = fmaxf(0, fabsf(x-sx)-.5f), dz = fmaxf(0, fabsf(z-sz)-.5f); return sqrtf(dx*dx+dz*dz); }
static void target(Chef *c, int want) {
    c->tgt = c->tloose = -1; float b = 1e9f;
    for (int i = 0; i < w.nst; i++) {
        Station *s = &w.st[i]; if (s->type == T_WALL) continue; float d = st_dist(s, c->x, c->z); if (d > REACH) continue; if (want && i == want-1) { c->tgt = i; return; } float sx, sz; st_pos(s, &sx, &sz); float dx = sx-c->x, dz = sz-c->z, l = sqrtf(dx*dx+dz*dz)+1e-3f, cs = (dx*c->fx+dz*c->fz)/l; if (cs < .35f) continue;
        float v = d*1.2f+(1-cs)*1.6f; if (chef_act(c, s, true)) v -= .28f; else if (!c->hold.kind && ((s->type == T_BOARD && choppable(&s->it)) || (s->type == T_SINK && s->it.kind))) v -= .28f; if (v < b) { b = v; c->tgt = i; }
    }
    if (c->hold.kind) return; float lb = .95f*.95f; for (int i = 0; i < NLOOSE; i++) { Loose *l = &w.lo[i]; if (!l->on || l->fly) continue; float dx = l->x-c->x, dz = l->z-c->z, q = dx*dx+dz*dz; if (q > .09f && dx*c->fx+dz*c->fz < 0) q += .5f; if (q < lb) { lb = q; c->tloose = i; } }
    if (c->tloose >= 0 && c->tgt >= 0 && chef_act(c, &w.st[c->tgt], true) && lb > .3f) c->tloose = -1;
}
static void knock(Chef *c, int why) {   // plates and pans are never lost: they come back in the chef's hands, without the food
    ev(why, WHO(c), c->x, c->z, 0); c->dead = 2.2f; c->fall = why == EV_FALL ? 1 : 2; c->act = -1; c->dvx = c->dvz = 0;
    if (c->hold.kind == K_ING) c->hold = (Item){0}; else if (c->hold.kind == K_PLATE) c->hold.comps = 0; else if (c->hold.kind >= K_POT && c->hold.kind <= K_BASKET) empty(&c->hold);
}
static void chef_step(Chef *c, const Input *in) {
    float m = sqrtf(in->mx*in->mx+in->mz*in->mz), k = m > 1 ? 1/m : 1, mx = in->mx*k, mz = in->mz*k; if (m > 1) m = 1;
    c->pop = fmaxf(0, c->pop-STEP*5); c->throw_t -= STEP; c->dash_cd -= STEP; c->hey -= STEP; c->hurt -= STEP; c->spray = 0;
    if (c->dead > 0) {
        c->dead -= STEP; if (c->fall == 2) { c->x += c->vx*STEP; c->z += c->vz*STEP; c->vx *= .97f; c->vz *= .97f; }
        if (c->dead <= 0) { c->x = c->sx+w.gx[c->sgrp]; c->z = c->sz+w.gz[c->sgrp]; c->vx = c->vz = 0; c->fx = 0; c->fz = 1; c->fall = 0; c->hurt = 1.2f; c->tgt = c->tloose = -1; ev(EV_BACK, WHO(c), c->x, c->z, 0); } return;
    }
    // moving. Turning is instant, which is what makes it feel sharp; ice only changes how fast speed follows
    if (m > .12f) { c->fx = mx/m; c->fz = mz/m; if (c->act >= 0 && m > .35f) c->act = -1; }
    float slip = w.lv->slip, sp = c->act >= 0 ? 0 : WALK, q = (m > .12f ? 17 : 22)*(1-slip)+(m > .12f ? 3.4f : 1.7f)*slip; q = fminf(1, q*STEP); c->vx += (mx*sp-c->vx)*q; c->vz += (mz*sp-c->vz)*q;
    if (in->dash && c->dash_cd <= 0) { c->dvx = c->fx*DASH; c->dvz = c->fz*DASH; c->dash_cd = .42f; c->act = -1; ev(EV_DASH, WHO(c), c->x, c->z, 0); } c->dvx *= .855f; c->dvz *= .855f;
    int g = floor_near(c->x, c->z); float ox = c->x, oz = c->z; c->x += (c->vx+c->dvx+(g > 0 ? w.gvx[g] : 0))*STEP; c->z += (c->vz+c->dvz+(g > 0 ? w.gvz[g] : 0))*STEP;
    float v = sqrtf(c->vx*c->vx+c->vz*c->vz); int st = (int)(c->walk*.9f); c->walk += v*STEP; if (m > .2f && (int)(c->walk*.9f) != st) ev(EV_STEP, WHO(c), c->x, c->z, 0);
    for (int p = 0; p < 2; p++) for (int gr = 0; gr <= w.lv->ngr; gr++) {     // out of the counters
        float lx = c->x-w.gx[gr], lz = c->z-w.gz[gr]; int cx = cell(lx), cz = cell(lz);
        for (int z = cz-1; z <= cz+1; z++) for (int x = cx-1; x <= cx+1; x++) {
            if (x < 0 || z < 0 || x >= w.lv->w || z >= w.lv->h || w.at[z][x] < 0 || w.grp[z][x] != gr) continue;
            float nx = CL(lx, x-.5f, x+.5f), nz = CL(lz, z-.5f, z+.5f), dx = lx-nx, dz = lz-nz, d = dx*dx+dz*dz; if (d >= RAD*RAD) continue;
            if (d > 1e-6f) { d = sqrtf(d); float u = (RAD-d)/d; lx += dx*u; lz += dz*u; } else if (fabsf(lx-x) > fabsf(lz-z)) lx = x+(lx > x ? 1 : -1)*(.5f+RAD); else lz = z+(lz > z ? 1 : -1)*(.5f+RAD);
        }
        c->x = lx+w.gx[gr]; c->z = lz+w.gz[gr];
    }
    g = floor_near(c->x, c->z); if (g < 0) { if (w.lv->fall) { knock(c, EV_FALL); return; } if (floor_under(c->x, oz) >= 0) c->z = oz; else if (floor_under(ox, c->z) >= 0) c->x = ox; else { c->x = ox; c->z = oz; } }
    for (int i = 0; i < w.lv->ncar && c->hurt <= 0; i++) { float z; if (car_pos(i, 0, &z) && fabsf(c->x-w.lv->car[i].x) < .84f && fabsf(c->z-z) < 1.4f) { c->vx = (c->x < w.lv->car[i].x ? -2 : 2); c->vz = w.lv->car[i].dir*6; knock(c, EV_HIT); return; } }
    { int cx = cell(c->x), cz = cell(c->z); if (c->hurt <= 0 && cx >= 0 && cz >= 0 && cx < w.lv->w && cz < w.lv->h && w.flo[cz][cx] == 3 && vent_state(cx, cz) == 2 && fabsf(c->x-cx) < .42f && fabsf(c->z-cz) < .42f) { c->vx = c->vz = 0; knock(c, EV_HIT); return; } }

    target(c, in->want);
    if (in->a) {
        if (c->tloose >= 0) { c->hold = w.lo[c->tloose].it; w.lo[c->tloose].on = false; c->pop = 1; ev(EV_PICK, WHO(c), c->x, c->z, 0); }
        else if (c->tgt >= 0) { Station *s = &w.st[c->tgt]; float x, z; st_pos(s, &x, &z); int e = chef_act(c, s, false); if (e) { c->act = -1; c->pop = 1; if (e != EV_SERVE) { ev(e, WHO(c), x, z, c->tgt); if (e == EV_PUT || e == EV_ADD || e == EV_POUR) s->pop = 1; } } else if (c->hold.kind || s->fire > 0) ev(EV_DENY, WHO(c), x, z, 0); }
        else if (c->hold.kind == K_ING) { Loose *l = loose_new(); *l = (Loose){ .it = c->hold, .on = true, .x = c->x+c->fx*.35f, .z = c->z+c->fz*.35f, .dst = -1 }; if (floor_under(l->x, l->z) < 0) { l->x = c->x; l->z = c->z; } c->hold = (Item){0}; ev(EV_PUT, WHO(c), c->x, c->z, -1); }
        target(c, in->want);
    }
    if (in->b) {
        int b = -1; float bd = REACH; if (!c->hold.kind) for (int i = 0; i < w.nst; i++) { Station *s = &w.st[i]; if (s->fire > 0 || !((s->type == T_BOARD && choppable(&s->it)) || (s->type == T_SINK && s->it.kind))) continue; float d = st_dist(s, c->x, c->z), x, z; st_pos(s, &x, &z); if ((x-c->x)*c->fx+(z-c->z)*c->fz < 0) d += .25f; if (i == c->tgt) d -= .3f; if (d < bd) { bd = d; b = i; } }
        if (b >= 0) { if (c->act != b) { c->act = b; c->act_t = 0; } } else if (c->hold.kind == K_ING) throw_item(c); else if (!c->hold.kind) { if (c->hey <= 0) { c->hey = 1.1f; ev(EV_HEY, WHO(c), c->x, c->z, 0); } } else if (c->hold.kind != K_EXT) ev(EV_DENY, WHO(c), c->x, c->z, 0);
    }
    if (c->act >= 0) {
        Station *s = &w.st[c->act]; float x, z; st_pos(s, &x, &z); bool ok = st_dist(s, c->x, c->z) < REACH+.15f && s->fire <= 0 && !c->hold.kind; float l = sqrtf((x-c->x)*(x-c->x)+(z-c->z)*(z-c->z)); if (ok && l > .01f) { c->fx = (x-c->x)/l; c->fz = (z-c->z)/l; }
        float o = c->act_t; c->act_t += STEP;
        if (ok && s->type == T_BOARD && choppable(&s->it)) { if ((int)(o*5.2f) != (int)(c->act_t*5.2f)) ev(EV_CHOP, WHO(c), x, z, s->it.ing); s->it.t += STEP/CHOP_T; if (s->it.t >= 1) { s->it.chopped = 1; s->it.t = 0; s->pop = 1; c->act = -1; ev(EV_CHOPPED, WHO(c), x, z, s->it.ing); } }
        else if (ok && s->type == T_SINK && s->it.kind && s->next >= 0) { if ((int)(o*3) != (int)(c->act_t*3)) ev(EV_WASH, WHO(c), x, z, 0); s->it.t += STEP/WASH_T; if (s->it.t >= 1) { s->it.t = 0; Station *r = &w.st[s->next]; if (r->it.kind) r->it.n++; else r->it = (Item){ .kind = K_PLATE, .n = 1 }; r->pop = 1; if (--s->it.n == 0) { s->it = (Item){0}; c->act = -1; } ev(EV_WASHED, WHO(c), x, z, 0); } }
        else c->act = -1;
    }
    if (c->hold.kind == K_EXT && in->bh) {
        c->spray = 1; if ((int)(w.t*8) != (int)((w.t-STEP)*8)) ev(EV_SPRAY, WHO(c), c->x+c->fx*.5f, c->z+c->fz*.5f, 0);
        for (int i = 0; i < w.nst; i++) { Station *s = &w.st[i]; if (s->fire <= 0) continue; float x, z; st_pos(s, &x, &z); float dx = x-c->x, dz = z-c->z, d = sqrtf(dx*dx+dz*dz); if (d > 2.7f || (dx*c->fx+dz*c->fz)/d < .6f) continue; s->fire -= STEP*1.3f; if (s->fire <= 0) { s->fire = 0; ev(EV_OUT, WHO(c), x, z, 0); } }
    }
}
static void chefs_apart(void) {
    for (int i = 0; i < w.nch; i++) for (int j = i+1; j < w.nch; j++) { Chef *a = &w.ch[i], *b = &w.ch[j]; if (a->dead > 0 || b->dead > 0) continue; float dx = b->x-a->x, dz = b->z-a->z, d = dx*dx+dz*dz; if (d >= .52f*.52f) continue; if (d < 1e-4f) { dx = .01f; d = 1e-4f; } d = sqrtf(d); float u = (.52f-d)/d*.5f, da = a->dvx*dx+a->dvz*dz, db = b->dvx*dx+b->dvz*dz; a->x -= dx*u; a->z -= dz*u; b->x += dx*u; b->z += dz*u; if (da > 1) { b->dvx = a->dvx*.8f; b->dvz = a->dvz*.8f; a->dvx *= .3f; a->dvz *= .3f; } else if (db < -1) { a->dvx = b->dvx*.8f; a->dvz = b->dvz*.8f; b->dvx *= .3f; b->dvz *= .3f; } }
}

// ------------------------------------------------------------------ stations
static void station_step(Station *s) {
    Item *i = &s->it; float x, z; s->pop = fmaxf(0, s->pop-STEP*5);
    if (s->fire > 0) {
        s->fire = fminf(1, s->fire+STEP*.25f); s->heat += STEP; if (i->kind == K_ING) *i = (Item){0}; if (i->kind == K_PLATE && !i->dirty) i->comps = 0; if (i->kind >= K_POT && i->kind <= K_BASKET && i->n) i->burnt = 1;
        if (s->heat > 7) { s->heat = 0; int d = (int)(rnd()*4); int cx = s->cx+(int)DX[d], cz = s->cz+(int)DZ[d]; if (cx >= 0 && cz >= 0 && cx < w.lv->w && cz < w.lv->h && w.at[cz][cx] >= 0) { Station *o = &w.st[w.at[cz][cx]]; if (o->fire <= 0 && o->type != T_WALL && o->type != T_SINK && o->type != T_HATCH && o->it.kind != K_EXT && o->grp == s->grp) { o->fire = .3f; o->heat = 0; st_pos(o, &x, &z); ev(EV_FIRE, -1, x, z, 1); } } }
        return;
    }
    if (((s->type == T_STOVE && (i->kind == K_POT || i->kind == K_PAN)) || (s->type == T_FRYER && i->kind == K_BASKET)) && i->n && !i->burnt) {
        float need = item_need(i), o = i->t; bool full = i->kind != K_POT || i->n == 3; i->t += STEP; if (!full) i->t = fminf(i->t, need);
        if (full && o < need && i->t >= need) { st_pos(s, &x, &z); s->pop = 1; ev(EV_DONE, -1, x, z, 0); }
        if (full && i->t > need+BURN_T*.5f && (int)((i->t-need)*2.5f) != (int)((o-need)*2.5f)) { st_pos(s, &x, &z); ev(EV_WARN, -1, x, z, 0); }
        if (full && i->t > need+BURN_T) { i->burnt = 1; s->fire = .6f; s->heat = 0; st_pos(s, &x, &z); ev(EV_FIRE, -1, x, z, 0); }
    }
    if (s->type == T_BELT && i->kind) { bool last = s->next < 0; if (last && s->belt < .5f) s->belt = fminf(.5f, s->belt+STEP*1.2f); else if (!last) { Station *n = &w.st[s->next]; if (s->belt < 1) s->belt += STEP*1.2f; if (s->belt > .7f && (n->it.kind || n->fire > 0)) s->belt = fminf(s->belt, .7f); if (s->belt >= 1) { n->it = *i; n->belt = 0; *i = (Item){0}; } } }
}
static void team_step(int k) {
    Team *t = &w.tm[k]; if (w.left <= 0) return;
    for (int i = 0; i < t->n; i++) { t->ord[i].t -= STEP; if (t->ord[i].t <= 0) { ev(EV_LOST, k, 0, 0, i); t->lost++; t->combo = 1; t->score -= 15; if (t->score < 0) t->score = 0; for (int j = i; j < t->n-1; j++) t->ord[j] = t->ord[j+1]; t->n--; i--; } }
    t->spawn -= STEP; if (t->n < (w.nch/w.nteam > 2 ? 3 : 2)) t->spawn = fminf(t->spawn, t->n ? 3.f : 1.2f);      // there is always more than one thing to cook
    if (t->spawn <= 0) { if (t->n < (w.nteam > 1 ? 3 : 5)) { float p = w.lv->patience*(.94f+.06f*w.handi)*(t->next < 2 ? 1.15f : 1); t->ord[t->n++] = (Order){ w.seq[t->next & 63], p, p, t->next }; t->next++; ev(EV_ORDER, k, 0, 0, 0); } t->spawn = w.lv->gap*w.handi; }
    for (int i = 0; i < t->nret; i++) { t->ret[i] -= STEP; if (t->ret[i] > 0) continue; for (int j = i; j < t->nret-1; j++) t->ret[j] = t->ret[j+1]; t->nret--; i--;
        for (int j = 0; j < w.nst; j++) { Station *s = &w.st[j]; if (s->type != T_RETURN || s->team != k) continue; if (s->it.kind) s->it.n++; else s->it = (Item){ .kind = K_PLATE, .n = 1, .dirty = w.sink }; s->pop = 1; float x, z; st_pos(s, &x, &z); ev(EV_PLATE, -1, x, z, 0); break; } }
}
void sim_step(const Input in[MAXCH]) {
    w.nev = 0; w.t += STEP; w.left -= STEP; for (int g = 1; g <= w.lv->ngr; g++) { float x = w.gx[g], z = w.gz[g]; group_at(g, w.t, &w.gx[g], &w.gz[g]); w.gvx[g] = (w.gx[g]-x)/STEP; w.gvz[g] = (w.gz[g]-z)/STEP; }
    for (int i = 0; i < w.nch; i++) chef_step(&w.ch[i], &in[i]);
    chefs_apart(); for (int i = 0; i < NLOOSE; i++) if (w.lo[i].on) loose_step(&w.lo[i]);
    for (int i = 0; i < w.nst; i++) station_step(&w.st[i]); for (int k = 0; k < w.nteam; k++) team_step(k);
    for (int i = 0; i < w.lv->ncar; i++) { const Lane *c = &w.lv->car[i]; if (fmodf(w.t+c->phase, c->period) < STEP) ev(EV_HONK, -1, c->x, 0, 0); }
    if (w.lv->theme == 4) for (int p = 0; p < 2; p++) { float u = fmodf(w.t+p*3.5f, 7); if (u >= 5.4f && u < 5.4f+STEP) for (int z = 0; z < w.lv->h; z++) for (int x = 0; x < w.lv->w; x++) if (w.flo[z][x] == 3 && ((x+z) & 1) == p) { ev(EV_VENT, -1, x, z, 0); z = 99; break; } }
}
void sim_start(const LevelDef *l, int nch, uint32_t seed) {
    memset(&w, 0, sizeof w); w.lv = l; w.nch = nch; w.nteam = l->versus ? 2 : 1; w.rng = seed*2654435761u+12345; w.left = l->time; w.handi = (float[]){ 1.45f, 1.18f, .95f, .8f }[l->versus ? (nch-1)/2 : nch-1]; memset(w.at, -1, sizeof w.at);
    static const char C[] = " tnmlebcpf"; int nsp = 0;
    for (int z = 0; z < l->h; z++) for (int x = 0; x < l->w; x++) {
        char c = l->map[z][x], g = l->grp[z][x]; w.grp[z][x] = g >= 'a' ? g-'a'+1 : 0; if (c == ' ') continue; if (strchr(".1234=*", c)) { w.flo[z][x] = c == '=' ? 2 : c == '*' ? 3 : 1; if (c >= '1' && c <= '4' && c-'1' < nch) { Chef *h = &w.ch[c-'1']; h->sx = x; h->sz = z; h->sgrp = w.grp[z][x]; nsp++; } continue; }
        Station *s = &w.st[w.nst]; w.at[z][x] = w.nst++; s->cx = x; s->cz = z; s->grp = w.grp[z][x]; s->next = -1; s->team = l->versus && x > l->w/2; const char *q;
        switch (c) {
        case 'O': s->it = (Item){ .kind = K_PLATE, .n = 1 }; break; case 'E': s->it = (Item){ .kind = K_EXT, .n = 1 }; break; case 'B': s->type = T_BOARD; break; case 'S': s->type = T_STOVE; s->it.kind = K_POT; break; case 'P': s->type = T_STOVE; s->it.kind = K_PAN; break; case 'F': s->type = T_FRYER; s->it.kind = K_BASKET; break;
        case 'K': s->type = T_SINK; w.sink = true; break; case 'R': s->type = T_RACK; break; case 'H': s->type = T_HATCH; break; case 'D': s->type = T_RETURN; break; case 'X': s->type = T_TRASH; break; case 'W': s->type = T_WALL; break;
        case '>': s->type = T_BELT; s->dir = 0; break; case '<': s->type = T_BELT; s->dir = 1; break; case '^': s->type = T_BELT; s->dir = 2; break; case 'v': s->type = T_BELT; s->dir = 3; break;
        default: if ((q = strchr(C, c))) { s->type = T_CRATE; s->ing = q-C; } }
    }
    for (int i = 0; i < w.nst; i++) { Station *s = &w.st[i]; if (s->type == T_BELT) { int x = s->cx+(int)DX[s->dir], z = s->cz+(int)DZ[s->dir]; if (x >= 0 && z >= 0 && x < l->w && z < l->h && w.at[z][x] >= 0 && w.st[w.at[z][x]].type == T_BELT) s->next = w.at[z][x]; } if (s->type == T_SINK) { int b = 1000; for (int j = 0; j < w.nst; j++) if (w.st[j].type == T_RACK) { int d = abs(w.st[j].cx-s->cx)+abs(w.st[j].cz-s->cz); if (d < b) { b = d; s->next = j; } } } }
    for (int g = 1; g <= l->ngr; g++) group_at(g, 0, &w.gx[g], &w.gz[g]);
    for (int i = 0; i < nch; i++) { Chef *c = &w.ch[i]; c->x = c->sx+w.gx[c->sgrp]; c->z = c->sz+w.gz[c->sgrp]; c->fz = 1; c->act = c->tgt = c->tloose = -1; c->team = l->versus ? i & 1 : 0; }
    int tot = 0, pr[2] = {-1, -1}; for (int d = 0; d < NDISH; d++) tot += l->menu[d]; for (int i = 0; i < 64; i++) { int d; for (;;) { int r = (int)(rnd()*tot); for (d = 0; r >= l->menu[d]; d++) r -= l->menu[d]; if (d != pr[0] || d != pr[1]) break; } w.seq[i] = d; pr[i & 1] = d; }
    for (int k = 0; k < w.nteam; k++) { w.tm[k].combo = 1; w.tm[k].spawn = .6f; }
    bot_reset();
}
