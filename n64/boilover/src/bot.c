// CPU chefs. Each plans for itself a few times a second from what it can see: what the orders still lack, who is already on it, and what it can get to.
// Places it cannot walk to are served over a counter both sides can touch. tools/sim.sh plays every kitchen with these, which is how the star scores are set.
#include "sim.h"
#include <stdlib.h>
#define NN (MAXW*MAXH)
typedef struct { int8_t st, act; int8_t job, ing; float cool, plan; uint8_t far; int8_t path[2], home, goal; float stuck, lx, lz; bool go; } Bot;      // act: 1 = A, 2 = B. job: what it is for, so that others leave it alone
static Bot bt[MAXCH]; static float planned, links_t;
static uint8_t dist[NN], comp[NN], occ[NN]; static int8_t prev[NN]; static int W, H;
static float extx[2][MAXGR+1], extz[2][MAXGR+1];
enum { J_NONE, J_FETCH, J_TAKE, J_CHOP, J_WASH, J_DROP, J_FIRE };
#define BIT(c) (1<<(c))
void bot_reset(void) { links_t = -1; planned = -1; memset(bt, 0, sizeof bt); for (int i = 0; i < MAXCH; i++) { bt[i].st = -1; bt[i].plan = .1f*i; } }

// ------------------------------------------------------------------ getting about. Moving floors count as joined to wherever they ever touch; the walker waits at the edge until they do
static void npos(int n, float *x, float *z) { int g = w.grp[n/W][n%W]; *x = n%W+w.gx[g]; *z = n/W+w.gz[g]; }
static bool joined(int a, int b) {
    int ga = w.grp[a/W][a%W], gb = w.grp[b/W][b%W]; float dx = b%W-a%W, dz = b/W-a/W; if (ga == gb) return fabsf(dx)+fabsf(dz) < 1.1f;
    for (int k = 0; k < 4; k++) { float x = dx+extx[k&1][gb]-extx[k>>1][ga], z = dz+extz[k&1][gb]-extz[k>>1][ga]; if (fabsf(x)+fabsf(z) < 1.15f) return true; } return false;
}
static int neighbours(int a, int *out) {
    int n = 0, x = a%W, z = a/W; static const int8_t D[4][2] = {{1,0},{-1,0},{0,1},{0,-1}};
    for (int i = 0; i < 4; i++) { int X = x+D[i][0], Z = z+D[i][1]; if (X < 0 || Z < 0 || X >= W || Z >= H || !w.flo[Z][X]) continue; int b = Z*W+X; if (joined(a, b)) out[n++] = b; }
    if (w.lv->ngr && w.lv->fall) { int g = w.grp[z][x]; for (int b = 0; b < W*H && n < 12; b++) if (w.flo[b/W][b%W] && w.grp[b/W][b%W] != g && abs(b%W-x)+abs(b/W-z) != 1 && abs(b%W-x) < 5 && abs(b/W-z) < 3 && joined(a, b)) out[n++] = b; }
    return n;
}
static int node_of(float x, float z) { int b = -1; float bd = 1e9f; for (int n = 0; n < W*H; n++) if (w.flo[n/W][n%W]) { float nx, nz; npos(n, &nx, &nz); float d = (nx-x)*(nx-x)+(nz-z)*(nz-z); if (d < bd) { bd = d; b = n; } } return b; }
static uint8_t nb[NN][12], nnb[NN];
static void links(void) {        // who is next to whom: once for a kitchen that stands still, ten times a second for one that moves
    if (links_t >= 0 && (!w.lv->ngr || (w.t >= links_t && w.t-links_t < .1f))) return; links_t = w.t; int q[NN], o[12], nc = 0; memset(nnb, 0, sizeof nnb); memset(comp, 0, sizeof comp);
    for (int n = 0; n < W*H; n++) if (w.flo[n/W][n%W]) { nnb[n] = neighbours(n, o); for (int i = 0; i < nnb[n]; i++) nb[n][i] = o[i]; }
    for (int s = 0; s < W*H; s++) { if (!w.flo[s/W][s%W] || comp[s]) continue; comp[s] = ++nc; int a = 0, b = 0; q[b++] = s; while (a < b) { int c = q[a++]; for (int i = 0; i < nnb[c]; i++) if (!comp[nb[c][i]]) { comp[nb[c][i]] = nc; q[b++] = nb[c][i]; } } }
}
static void graph(int me) {
    W = w.lv->w; H = w.lv->h; for (int g = 1; g <= w.lv->ngr; g++) { extx[0][g] = extz[0][g] = 0; extx[1][g] = w.lv->mo[g-1].dx; extz[1][g] = w.lv->mo[g-1].dz; }
    memset(occ, 0, sizeof occ); for (int n = 0; n < W*H; n++) { int f = w.flo[n/W][n%W]; if (f == 3) occ[n] = 2; if (f == 2) occ[n] = 1; }
    if (w.lv->ngr && !w.lv->fall) for (int i = 0; i < w.nst; i++) if (w.st[i].grp) { float x, z; st_pos(&w.st[i], &x, &z); for (int k = 0; k < 2; k++) { int X = (int)floorf(x+.15f+.7f*k), Z = (int)(z+.5f); if (X >= 0 && X < W) occ[Z*W+X] = 200; } }
    for (int i = 0; i < w.nch; i++) if (i != me) { int n = node_of(w.ch[i].x, w.ch[i].z); if (n >= 0 && occ[n] < 200) occ[n] += 3; }
    links(); memset(dist, 255, sizeof dist); memset(prev, -1, sizeof prev); int s = node_of(w.ch[me].x, w.ch[me].z); if (s < 0) return; dist[s] = 0;
    // shortest ways with a bucket for every distance: nothing is sorted or searched, which matters at 93 MHz
    static int16_t head[256], nxt[NN*12]; static uint8_t val[NN*12]; memset(head, -1, sizeof head); int m = 0; val[m] = s; nxt[m] = -1; head[0] = m++; int top = 0;
    for (int d = 0; d <= top && d < 255; d++) for (int e = head[d]; e >= 0;) { int b = val[e]; e = nxt[e]; if (dist[b] != d) continue; for (int i = 0; i < nnb[b]; i++) { int q = nb[b][i], c = occ[q]; if (c >= 200) continue; c += d+1+(w.grp[q/W][q%W] != w.grp[b/W][b%W] ? 2 : 0); if (c < dist[q] && c < 255) { dist[q] = c; prev[q] = b; val[m] = q; nxt[m] = head[c]; head[c] = m++; if (c > top) top = c; } } }
}
static int stand(int st) {      // the nearest place to reach a station from
    const Station *s = &w.st[st]; int b = -1, bd = 255; for (int i = 0; i < 4; i++) { static const int8_t D[4][2] = {{1,0},{-1,0},{0,1},{0,-1}}; int X = s->cx+D[i][0], Z = s->cz+D[i][1]; if (s->grp && !w.lv->fall) { X += (int)(w.gx[s->grp]+.5f); Z += (int)(w.gz[s->grp]+.5f); } if (X < 0 || Z < 0 || X >= W || Z >= H || !w.flo[Z][X] || (w.grp[Z][X] != s->grp && w.lv->fall)) continue; if (dist[Z*W+X] < bd) { bd = dist[Z*W+X]; b = Z*W+X; } } return b;
}
static int reach(int st) { int n = stand(st); return n < 0 ? 255 : dist[n]; }
static int sides(int st) { const Station *s = &w.st[st]; int m = 0; static const int8_t D[4][2] = {{1,0},{-1,0},{0,1},{0,-1}}; for (int i = 0; i < 4; i++) { int X = s->cx+D[i][0], Z = s->cz+D[i][1]; if (X < 0 || Z < 0 || X >= W || Z >= H || !w.flo[Z][X]) continue; m |= BIT(comp[Z*W+X] & 15); } return m; }
static int pass_to(const Item *h, int dst) {     // a counter of mine that somebody on the other side can take from
    int want = sides(dst), b = -1, bd = 255; for (int i = 0; i < w.nst; i++) { const Station *s = &w.st[i]; if ((s->type != T_COUNTER && s->type != T_BELT) || s->it.kind || s->fire > 0) continue; int e = i, k = 0; while (w.st[e].type == T_BELT && w.st[e].next >= 0 && k++ < 12) e = w.st[e].next; if (!(sides(e) & want)) continue; Item t = *h; if (!drop_on(&t, &w.st[i], true)) continue; int d = reach(i); if (d < bd) { bd = d; b = i; } } return b;
}
static bool route(int from, const Item *it, int dst) { if (reach(dst) < 255) return true; if (from >= 0) { int e = from, k = 0; while (w.st[e].type == T_BELT && w.st[e].next >= 0 && k++ < 12) e = w.st[e].next; if (sides(e) & sides(dst)) return false; } return pass_to(it, dst) >= 0; }

// ------------------------------------------------------------------ what the orders still need
typedef struct { int8_t where; const Item *it; bool used; } Plate;       // where: station, or -1-chef
static struct { Plate p[24]; int np; int8_t fetch[NING]; uint16_t want[24]; int8_t dish[24]; int8_t pots[NING]; uint16_t loose; int clean, top; } nd;
static const int8_t ING_OF[NCOMP] = { I_LETTUCE, I_TOMATO, I_CHEESE, I_BUN, I_MEAT, I_POTATO, I_FISH, I_TOMATO, I_ONION, I_MUSH };
static int count_ing(int team, int ing, bool raw, bool chopped) {
    int n = 0; for (int i = 0; i < w.nst; i++) { const Station *s = &w.st[i]; if (w.nteam > 1 && s->team != team) continue; if (s->it.kind == K_ING && s->it.ing == ing && ((raw && !s->it.chopped) || (chopped && s->it.chopped))) n++; } for (int i = 0; i < w.nch; i++) { const Item *h = &w.ch[i].hold; if (w.ch[i].team == team && h->kind == K_ING && h->ing == ing && ((raw && !h->chopped) || (chopped && h->chopped))) n++; } for (int i = 0; i < NLOOSE; i++) if (w.lo[i].on && w.lo[i].it.ing == ing && raw) n++; return n;
}
static void needs(int me) {
    const Team *t = &w.tm[w.ch[me].team]; int team = w.ch[me].team; memset(&nd, 0, sizeof nd); int8_t cooked[NCOMP] = {0}, held[NCOMP] = {0};
    for (int i = 0; i < w.nst; i++) { const Station *s = &w.st[i]; if (w.nteam > 1 && s->team != team) continue; if (s->it.kind == K_PLATE && !s->it.dirty && s->type != T_SINK && nd.np < 24) { nd.p[nd.np++] = (Plate){ i, &s->it, false }; nd.clean += s->it.n; } int c = item_comp(&s->it); if (s->it.kind >= K_POT && c >= 0) cooked[c]++; }
    for (int i = 0; i < w.nch; i++) { const Chef *c = &w.ch[i]; if (c->team != team) continue; if (c->hold.kind == K_PLATE && !c->hold.dirty && nd.np < 24) { nd.p[nd.np++] = (Plate){ -1-i, &c->hold, false }; nd.clean++; } int k = item_comp(&c->hold); if (c->hold.kind >= K_POT && k >= 0) cooked[k]++; }
    for (int i = 0; i < nd.np; i++) nd.dish[i] = -1;
    for (int c = 0; c < NCOMP; c++) { int ing = ING_OF[c]; if (c >= C_STOM) held[c] = 0; else held[c] = count_ing(team, ing, true, true); if (c == C_PATTY || c == C_CHIPS || c == C_FISH) held[c] += cooked[c]; }
    int soup[NCOMP] = {0}; int no = t->n < 4 ? t->n : 4;
    for (int o = 0; o < no; o++) {
        int d = t->ord[o].dish, b = -1, bn = -1; for (int i = 0; i < nd.np; i++) { if (nd.p[i].used || (nd.p[i].it->comps & ~RECIPE[d])) continue; int n = __builtin_popcount(nd.p[i].it->comps)*4+(nd.p[i].where < 0 ? 1 : 0); if (!nd.p[i].it->comps) n = nd.p[i].where == -1-me ? 3 : nd.p[i].where < 0 ? 2 : w.st[nd.p[i].where].type == T_COUNTER; if (n > bn) { bn = n; b = i; } }
        uint16_t miss = RECIPE[d]; if (b >= 0) { if (nd.p[b].it->n <= 1) nd.p[b].used = true; nd.dish[b] = d; nd.want[b] = RECIPE[d] & ~nd.p[b].it->comps; miss = nd.want[b]; }
        for (int c = 0; c < NCOMP; c++) { if (!(miss & BIT(c))) continue; if (c >= C_STOM) { soup[c]++; continue; } if (held[c] > 0) { held[c]--; continue; } nd.fetch[ING_OF[c]]++; }
        nd.loose |= miss;
    }
    for (int c = C_STOM; c <= C_SMUS; c++) {      // soups: pots already on the way, then the pieces still missing from them
        int ing = ING_OF[c], need = soup[c], got = count_ing(team, ing, true, true); if (c == C_STOM) got -= 0; if (!need) continue; for (int i = 0; i < w.nst && need; i++) { const Item *v = &w.st[i].it; if ((w.nteam > 1 && w.st[i].team != team) || v->kind != K_POT || v->burnt || !v->n || v->ing != ing) continue; need--; int m = 3-v->n; int u = m < got ? m : got; got -= u; nd.fetch[ing] += m-u; }
        int free = 0; for (int i = 0; i < w.nst; i++) if ((w.nteam == 1 || w.st[i].team == team) && w.st[i].it.kind == K_POT && !w.st[i].it.n) free++; if (need > free) need = free; nd.pots[ing] = need; int m = need*3-got; if (m > 0) nd.fetch[ing] += m;
    }
    for (int i = 0; i < w.nch; i++) if (i != me && bt[i].go && w.ch[i].team == team && bt[i].job == J_FETCH && nd.fetch[bt[i].ing] > 0) nd.fetch[bt[i].ing]--;
}
static bool taken(int me, int st) { for (int i = 0; i < w.nch; i++) if (i != me && bt[i].go && bt[i].st == st && bt[i].job != J_DROP) return true; return false; }
static bool mine(int me, int st) { return w.nteam == 1 || w.st[st].team == w.ch[me].team; }
static int pot_for(const Item *it, int me) {     // vessel that wants this piece. Returns station or -1
    int b = -1, bd = 999; for (int i = 0; i < w.nst; i++) { const Item *v = &w.st[i].it; if (!mine(me, i) || v->kind < K_POT || v->kind > K_BASKET || w.st[i].fire > 0 || !can_add(v, it)) continue; if (v->kind == K_POT && !v->n && nd.pots[it->ing] <= 0) continue; int d = reach(i)-(v->kind == K_POT && v->n ? 60 : 0); if (d < bd) { bd = d; b = i; } } return b;
}
static int plate_for(const Item *it, int me, bool any) {  // plate on a station that wants this piece
    int c = item_comp(it), b = -1, bd = 999; if (c < 0) return -1; for (int i = 0; i < nd.np; i++) { if (nd.p[i].where < 0 || nd.dish[i] < 0 || !(nd.want[i] & BIT(c)) || !can_add(nd.p[i].it, it) || w.st[nd.p[i].where].type == T_RACK || w.st[nd.p[i].where].type == T_RETURN || w.st[nd.p[i].where].fire > 0) continue; int d = reach(nd.p[i].where)-(nd.p[i].it->comps ? 8 : 0); if (d < bd) { bd = d; b = nd.p[i].where; } } (void)any; return b;
}
static int recipient(const Item *it, int me) { int p = pot_for(it, me); if (it->ing == I_TOMATO) { int q = plate_for(it, me, false); if (q >= 0) return q; } return p >= 0 ? p : plate_for(it, me, false); }
static int nearest(int me, int type, bool (*ok)(const Station *, const Item *), const Item *h) { int b = -1, bd = 255; for (int i = 0; i < w.nst; i++) { if (w.st[i].type != type || !mine(me, i) || w.st[i].fire > 0 || (ok && !ok(&w.st[i], h)) || taken(me, i)) continue; int d = reach(i); if (d < bd) { bd = d; b = i; } } return b; }
static int nearest_any(int me, int type, bool (*ok)(const Station *, const Item *), const Item *h) { int s = nearest(me, type, ok, h); for (int i = 0; i < w.nst && s < 0; i++) if (w.st[i].type == type && mine(me, i) && w.st[i].fire <= 0 && ok(&w.st[i], h) && !taken(me, i)) s = i; return s; }
static int any_of(int me, int type) { for (int i = 0; i < w.nst; i++) if (w.st[i].type == type && mine(me, i)) return i; return -1; }
static bool empty_st(const Station *s, const Item *h) { (void)h; return !s->it.kind; }
static bool takes(const Station *s, const Item *h) { Item t = *h; return drop_on(&t, (Station *)s, true) != 0; }

static void set(Bot *b, int st, int act, int job, int ing) { b->st = st; b->act = act; b->job = job; b->ing = ing; b->go = st >= 0; }
static void deliver(Bot *b, const Item *h, int dst) { if (dst < 0) return; b->goal = dst; b->far = reach(dst); if (reach(dst) < 255) set(b, dst, 1, J_DROP, 0); else { int p = pass_to(h, dst); if (p >= 0) set(b, p, 1, J_DROP, 0); } }
static void park(int me, Bot *b, const Item *h) { int c = nearest(me, T_COUNTER, empty_st, h); if (c >= 0) set(b, c, 1, J_DROP, 0); }

static bool hot(const Item *v, float over) { return v->kind >= K_POT && v->kind <= K_BASKET && !v->burnt && v->n && (v->kind != K_POT || v->n > 2) && v->t > item_need(v)+over; }       // done, and will burn if it stays on
static void plan(int me) {
    Bot *b = &bt[me]; Chef *c = &w.ch[me]; const Item *h = &c->hold; graph(me); needs(me); set(b, -1, 0, J_NONE, 0); b->home = b->goal = -1; int fire = -1, fd = 255; for (int i = 0; i < w.nst; i++) if (w.st[i].fire > 0 && mine(me, i)) { int d = reach(i); if (fire < 0 || d < fd) { fd = d; fire = i; } }
    if (h->kind == K_EXT) { if (fire >= 0) set(b, fire, 3, J_FIRE, 0); else park(me, b, h); return; }
    if (h->kind == K_ING) {
        if (choppable(h)) { int s = nearest(me, T_BOARD, takes, h); if (s < 0) for (int i = 0; i < w.nst && s < 0; i++) if (w.st[i].type == T_BOARD && mine(me, i) && takes(&w.st[i], h)) s = i; if (s >= 0) { deliver(b, h, s); if (b->go) return; } park(me, b, h); return; }
        int r = recipient(h, me); if (r >= 0) { deliver(b, h, r); if (b->go) return; }
        if (!(nd.loose & BIT(item_comp(h) < 0 ? 15 : item_comp(h))) && item_comp(h) >= 0 && nearest(me, T_COUNTER, empty_st, h) < 0) { deliver(b, h, any_of(me, T_TRASH)); return; }
        park(me, b, h); return;
    }
    if (h->kind == K_PLATE && h->dirty) { deliver(b, h, any_of(me, T_SINK)); if (!b->go) park(me, b, h); return; }
    if (h->kind >= K_POT && h->kind <= K_BASKET) { if (h->burnt) { deliver(b, h, any_of(me, T_TRASH)); if (b->go) return; } if (hot(h, 2)) { park(me, b, h); if (b->go) return; } int s = nearest_any(me, h->kind == K_BASKET ? T_FRYER : T_STOVE, takes, h); if (s >= 0) deliver(b, h, s); if (!b->go) park(me, b, h); return; }
    if (h->kind == K_PLATE) {
        int k = -1; for (int i = 0; i < nd.np; i++) if (nd.p[i].where == -1-me) k = i;
        if (h->comps) { const Team *t = &w.tm[c->team]; for (int o = 0; o < t->n; o++) if (RECIPE[t->ord[o].dish] == h->comps) { deliver(b, h, any_of(me, T_HATCH)); if (b->go) return; } }
        uint16_t want = k >= 0 && nd.dish[k] >= 0 ? nd.want[k] : 0; int best = -1, bd = 999;
        for (int i = 0; i < w.nst && want; i++) { const Station *s = &w.st[i]; if (!mine(me, i) || s->fire > 0) continue; int q; if (s->type == T_CRATE && s->ing == I_BUN && (want & BIT(C_BUN))) q = 3; else { int cc = item_comp(&s->it); if (cc < 0 || !(want & BIT(cc))) continue; if (s->it.kind >= K_POT) { float l = item_need(&s->it)-s->it.t; if (s->it.kind == K_POT && s->it.n < 3) continue; if (l > 3) continue; q = l < 0 ? -10 : 0; } else q = 0; } int d = reach(i); if (d < 255 && d+q < bd) { bd = d+q; best = i; } }
        if (best >= 0) { set(b, best, 1, J_TAKE, 0); return; }
        for (int i = 0; i < w.nst && want; i++) { int cc = item_comp(&w.st[i].it); if (mine(me, i) && cc >= 0 && (want & BIT(cc)) && w.st[i].it.kind >= K_POT) { deliver(b, h, i); if (b->go && b->st != i) return; set(b, -1, 0, J_NONE, 0); } }
        if (!h->comps && !want && w.sink) { int r = nearest(me, T_RACK, takes, h); if (r >= 0 && reach(r) < 255) { set(b, r, 1, J_DROP, 0); return; } }
        // leave it where the missing pieces can be brought to it
        park(me, b, h); return;
    }
    // empty hands
    if (fire >= 0) { bool on = false; for (int i = 0; i < w.nch; i++) on |= w.ch[i].hold.kind == K_EXT; if (!on) for (int i = 0; i < w.nst; i++) if (w.st[i].it.kind == K_EXT && reach(i) < 255 && !taken(me, i)) { set(b, i, 1, J_TAKE, 0); return; } }
    int bs = -1, ba = 0, bj = 0, bi = 0; float bv = -1e9f;
#define TRY(st_, v_, a_, j_, i_) do { int r_ = reach(st_); if (r_ < 255 && !taken(me, st_)) { float q_ = (v_)-r_*1.6f; if (q_ > bv) { bv = q_; bs = st_; ba = a_; bj = j_; bi = i_; } } } while (0)
    const Team *t = &w.tm[c->team]; int dirty = 0; for (int i = 0; i < w.nst; i++) if (mine(me, i) && w.st[i].it.kind == K_PLATE && w.st[i].it.dirty) dirty += w.st[i].it.n;
    for (int i = 0; i < w.nst; i++) {
        const Station *s = &w.st[i]; const Item *it = &s->it; if (!mine(me, i) || s->fire > 0) continue;
        if (s->type == T_BOARD && choppable(it)) { bool on = false; for (int j = 0; j < w.nch; j++) on |= j != me && w.ch[j].act == i; if (!on) TRY(i, 62, 2, J_CHOP, 0); }
        else if (it->kind == K_ING && !choppable(it)) { int r = recipient(it, me); if (r >= 0 && r != i && route(i, it, r)) TRY(i, 72, 1, J_TAKE, 0); else if (s->type == T_BOARD) { int b2 = 0; for (int j = 0; j < w.nst; j++) b2 += w.st[j].type == T_BOARD && !w.st[j].it.kind && mine(me, j); if (!b2) TRY(i, 30, 1, J_TAKE, 0); } }
        else if (it->kind == K_ING) { int bd = nearest(me, T_BOARD, takes, it); if (bd < 0) for (int j = 0; j < w.nst; j++) if (w.st[j].type == T_BOARD && !w.st[j].it.kind && mine(me, j)) bd = j; if (bd >= 0 && route(i, it, bd)) TRY(i, 52, 1, J_TAKE, 0); }
        else if (it->kind >= K_POT && it->kind <= K_BASKET) { int tr = any_of(me, T_TRASH); if (it->burnt && tr >= 0 && route(i, it, tr)) TRY(i, 70, 1, J_TAKE, 0); else if (hot(it, 3.5f) && (s->type == T_STOVE || s->type == T_FRYER)) { if (nearest(me, T_COUNTER, empty_st, it) >= 0) TRY(i, 105, 1, J_TAKE, 0); } else if (!it->burnt && !hot(it, 2) && s->type != T_STOVE && s->type != T_FRYER) { int r = nearest_any(me, it->kind == K_BASKET ? T_FRYER : T_STOVE, takes, it); if (r >= 0 && route(i, it, r)) TRY(i, 50, 1, J_TAKE, 0); } }
        if (s->type == T_SINK && it->kind) TRY(i, nd.clean < 2 ? 78 : nd.clean < 4 ? 44 : 24, 2, J_WASH, 0);
        if (it->kind == K_PLATE && it->dirty && s->type != T_SINK) { int k = any_of(me, T_SINK); if (k >= 0 && route(i, it, k)) TRY(i, nd.clean < 2 ? 76 : 40, 1, J_TAKE, 0); }
    }
    for (int i = 0; i < nd.np; i++) {
        int st = nd.p[i].where; if (st < 0 || nd.dish[i] < 0 || w.st[st].fire > 0) continue; const Item *it = nd.p[i].it; int hs = any_of(me, T_HATCH);
        if (!nd.want[i]) { if (route(st, it, hs)) TRY(st, 110, 1, J_TAKE, 0); continue; }
        for (int j = 0; j < w.nst; j++) {        // something cooked that belongs on it
            const Item *v = &w.st[j].it; int cc = item_comp(v); if (!mine(me, j) || v->kind < K_POT || cc < 0 || !(nd.want[i] & BIT(cc)) || (v->kind == K_POT && v->n < 3)) continue; float l = item_need(v)-v->t; if (l > 3.5f) continue; bool other = false; for (int k = 0; k < w.nch; k++) other |= k != me && w.ch[k].team == c->team && w.ch[k].hold.kind == K_PLATE && !w.ch[k].hold.dirty && can_add(&w.ch[k].hold, &(Item){0}) ; if (route(st, it, j)) TRY(st, (l < 0 ? 100 : 84)-(other ? 5 : 0), 1, J_TAKE, 0); }
        if ((nd.want[i] & BIT(C_BUN)) && it->comps) { int cr = -1; for (int j = 0; j < w.nst; j++) if (w.st[j].type == T_CRATE && w.st[j].ing == I_BUN && mine(me, j)) cr = j; if (cr >= 0 && route(st, it, cr)) TRY(st, 66, 1, J_TAKE, I_BUN); }
        if ((w.st[st].type == T_RACK || w.st[st].type == T_RETURN) && nd.want[i]) { int out = 0; for (int j = 0; j < nd.np; j++) out += nd.p[j].where >= 0 && w.st[nd.p[j].where].type == T_COUNTER; if (out < 3) TRY(st, 46, 1, J_TAKE, 0); }
    }
    { int busy = 0, boards = 0; for (int i = 0; i < w.nst; i++) if (w.st[i].type == T_BOARD && mine(me, i)) { boards++; busy += choppable(&w.st[i].it); } for (int i = 0; i < w.nch; i++) busy += w.ch[i].team == c->team && choppable(&w.ch[i].hold);
      for (int i = 0; i < w.nst; i++) { const Station *s = &w.st[i]; if (s->type != T_CRATE || !mine(me, i) || nd.fetch[s->ing] <= 0) continue; if (s->ing != I_BUN && busy >= boards+1) continue; if (s->ing == I_BUN) { bool pl = false; for (int k = 0; k < nd.np; k++) pl |= nd.p[k].where >= 0 && (nd.want[k] & BIT(C_BUN)) && nd.dish[k] >= 0; if (!pl) continue; } int r_ = reach(i); if (r_ < 255) { float q = 56-r_*1.6f+(s->ing == I_MEAT ? 4 : 0)-(taken(me, i) ? 6 : 0); if (q > bv) { bv = q; bs = i; ba = 1; bj = J_FETCH; bi = s->ing; } } } }
    (void)t; (void)dirty; set(b, bs, ba, bj, bi); if (bs >= 0) return;
    // nothing to do: stand clear of the others and of where they are going
    float hv = -1e9f; for (int n = 0; n < W*H; n++) if (dist[n] < 9 && occ[n] < 2) { float x, z, q = -dist[n]*.35f; npos(n, &x, &z); for (int j = 0; j < w.nch; j++) if (j != me) { float d = fabsf(x-w.ch[j].x)+fabsf(z-w.ch[j].z); if (d < 2.2f) q -= (2.2f-d)*3; if (bt[j].go && bt[j].path[1] == n) q -= 6; } int k = 0; int nb[12]; k = neighbours(n, nb); q += k*.3f; if (q > hv) { hv = q; b->home = n; } }
}
static bool danger(float x, float z, float ahead) {
    int cx = (int)(x+.5f), cz = (int)(z+.5f); for (int i = 0; i < w.lv->ncar; i++) if (fabsf(x-w.lv->car[i].x) < 1.05f) for (float a = 0; a <= ahead; a += .1f) { float q; if (car_pos(i, a, &q) && fabsf(q-z) < 1.9f) return true; }
    if (cx >= 0 && cz >= 0 && cx < w.lv->w && cz < w.lv->h && w.flo[cz][cx] == 3 && vent_state(cx, cz)) return true; return false;
}
void bot_think(int i, Input *in, float skill) {      // skill 0..1: how long it dithers
    Bot *b = &bt[i]; Chef *c = &w.ch[i]; memset(in, 0, sizeof *in); if (c->dead > 0) { b->plan = 0; b->go = false; return; } b->cool -= STEP; b->plan -= STEP;
    if (c->act >= 0) { b->cool = .05f; return; } if (b->cool > 0) return;
    if (b->plan <= 0 && planned != w.t) { planned = w.t; plan(i); b->plan = .22f+.02f*i; b->path[0] = b->path[1] = -1; if (b->go || b->home >= 0) { int n = b->go ? stand(b->st) : b->home; b->path[1] = n; int k = 0; while (n >= 0 && prev[n] >= 0 && k++ < NN) { if (prev[prev[n]] < 0) break; b->path[1] = n; n = prev[n]; } b->path[0] = n; } }
    float sx = 0, sz = 0, d = 9; Station *s = NULL; if (!b->go) { if (b->path[0] < 0) return; if (danger(c->x, c->z, .8f)) { in->mx = c->x < w.lv->w/2 ? -1 : 1; return; } } else {
    s = &w.st[b->st]; st_pos(s, &sx, &sz); float ddx = fmaxf(0, fabsf(c->x-sx)-.5f), ddz = fmaxf(0, fabsf(c->z-sz)-.5f); d = sqrtf(ddx*ddx+ddz*ddz);
    if (b->goal >= 0 && c->hold.kind == K_ING && skill > .3f) {      // a good throw saves the walk
        float tx, tz; st_pos(&w.st[b->goal], &tx, &tz); float ux = tx-c->x, uz = tz-c->z, q = sqrtf(ux*ux+uz*uz); int far = b->far;
        if (q > 1.9f && q < 6.2f && far > q+2.5f && throw_dst(c, ux/q, uz/q) == b->goal) { in->mx = ux/q*.3f; in->mz = uz/q*.3f; in->b = true; b->plan = 0; b->go = false; b->cool = .2f; return; } }
    if (b->job == J_FIRE) { float l = sqrtf((sx-c->x)*(sx-c->x)+(sz-c->z)*(sz-c->z)); if (l < 2.2f) { in->mx = (sx-c->x)/l*.3f; in->mz = (sz-c->z)/l*.3f; in->bh = true; return; } }
    else if (d < .47f && ddx*ddz < .02f) {
        in->want = b->st+1; if (c->tgt == b->st || b->act == 2) { if (b->act == 1 && !chef_act(c, s, true)) { b->cool = .15f; b->plan = 0; return; } if (b->act == 2) { float l = sqrtf((sx-c->x)*(sx-c->x)+(sz-c->z)*(sz-c->z)); in->mx = (sx-c->x)/l*.2f; in->mz = (sz-c->z)/l*.2f; in->b = true; } else in->a = true; b->cool = .10f+.30f*(1-skill); b->plan = 0; b->go = false; }
        else { float l = sqrtf((sx-c->x)*(sx-c->x)+(sz-c->z)*(sz-c->z)); in->mx = (sx-c->x)/l*.3f; in->mz = (sz-c->z)/l*.3f; } return;
    }
    }
    int n = b->path[0]; if (n < 0) return; float nx, nz; npos(n, &nx, &nz); if (fabsf(nx-c->x)+fabsf(nz-c->z) < .22f && b->path[1] >= 0 && b->path[1] != n) { n = b->path[1]; npos(n, &nx, &nz); }
    if (n == b->path[1] && b->job != J_FIRE && fabsf(nx-c->x)+fabsf(nz-c->z) < .2f && d < .8f) { nx = sx; nz = sz; }       // last step: right up to it
    float dx = nx-c->x, dz = nz-c->z, l = sqrtf(dx*dx+dz*dz); int g = w.grp[n/W][n%W], here = floor_under(c->x, c->z);
    if (w.lv->fall && here >= 0 && g != here) {      // on or off something that moves: wait until it is alongside and not about to leave
        float ax, az, bx, bz, t = .55f; group_at(g, w.t+t, &ax, &az); group_at(here, w.t+t, &bx, &bz); float fx = (n%W+ax)-(c->x-w.gx[here]+bx), fz = (n/W+az)-(c->z-w.gz[here]+bz); if (l > 1.32f || sqrtf(fx*fx+fz*fz) > 1.5f) { int m = node_of(c->x, c->z); npos(m, &nx, &nz); dx = nx-c->x; dz = nz-c->z; l = sqrtf(dx*dx+dz*dz); if (l < .1f) { b->plan = fminf(b->plan, .1f); return; } } }
    if (danger(nx, nz, 1.0f) && !danger(c->x, c->z, .8f)) return;
    if (l > .02f) { float k = w.lv->slip, ux = dx/l, uz = dz/l; if (k > 0) { float tx = dx*3.2f-(c->vx)*.55f*k, tz = dz*3.2f-(c->vz)*.55f*k, q = sqrtf(tx*tx+tz*tz)+1e-3f; ux = tx/q; uz = tz/q; if (q < 1) { ux *= q; uz *= q; } } else if (l < .12f) { ux *= l*8; uz *= l*8; } float v = .80f+.20f*skill; in->mx = ux*v; in->mz = uz*v; }
    // two chefs nose to nose in a corridor: one of them gives way
    if (fabsf(c->x-b->lx)+fabsf(c->z-b->lz) < .01f) b->stuck += STEP; else b->stuck = 0; b->lx = c->x; b->lz = c->z; if (b->stuck > .5f+.35f*i) { b->stuck = 0; in->mx = (i & 1 ? 1 : -1)*(dz != 0); in->mz = (i & 1 ? -1 : 1)*(dx != 0); b->cool = 0; b->plan = .3f; }
}
