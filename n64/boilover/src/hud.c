// Text, pictures and everything flat: order cards, scores, the clock, and the bars that float over pots and boards.
#include "game.h"
#include "font_gen.h"
typedef struct { float x, y, k; uint8_t g, f; uint32_t c; } Q; static Q q[560]; static int nq; static sprite_t *pg[3][3]; static uint8_t lut[3][96];
static const Glyph *GL[3] = { fsmall_g, fmed_g, fbig_g }; static const int ASC[3] = { FSMALL_ASC, FMED_ASC, FBIG_ASC }, FH[3] = { FSMALL_H, FMED_H, FBIG_H }, SPACE[3] = { 3, 4, 8 };
static sprite_t *ic[IC_COUNT], *lg; typedef struct { float x, y, s; uint32_t c; uint8_t i; } P; static P pq[96]; static int np;
static const char *const INGN[NING] = { NULL, "tomato", "onion", "mush", "lettuce", "meat", "bun", "cheese", "potato", "fish" }, *const DISHN[NDISH] = { "salad", "tsalad", "csalad", "stom", "soni", "smus", "burger", "cburger", "lburger", "chips", "fchips" }, *const ICN[] = { "i_plate", "i_pot", "i_pan", "i_basket", "i_knife", "i_ext", "i_dirty", "i_coin", "i_star" };
void hud_init(void) {
    static const char *NM[3] = { "fsmall", "fmed", "fbig" }; static const int PN[3] = { FSMALL_PAGES, FMED_PAGES, FBIG_PAGES }, C[3] = { ARRAY_LEN(fsmall_g), ARRAY_LEN(fmed_g), ARRAY_LEN(fbig_g) }; char b[32];
    memset(lut, 255, sizeof lut); for (int f = 0; f < 3; f++) { for (int i = 0; i < PN[f]; i++) { sprintf(b, "%s%d.ia4", NM[f], i); pg[f][i] = load_spr(b); } for (int i = 0; i < C[f]; i++) lut[f][GL[f][i].c-32] = i; }
    for (int i = 1; i < NING; i++) { sprintf(b, "i_%s.rgba16", INGN[i]); ic[i] = load_spr(b); } for (int i = 0; i < NDISH; i++) { sprintf(b, "d_%s.rgba16", DISHN[i]); ic[IC_DISH+i] = load_spr(b); } for (int i = 0; i < ARRAY_LEN(ICN); i++) { sprintf(b, "%s.rgba16", ICN[i]); ic[IC_PLATE+i] = load_spr(b); } for (int i = 0; i < 8; i++) { sprintf(b, "face%d.rgba16", i); ic[IC_FACE+i] = load_spr(b); } lg = load_spr("logo.rgba16");
}
static float xk(void) { return sv.wide ? 1 : 4/3.f; }       // pictures and letters are drawn for 16:9 pixels
float txts(int f, color_t c, int al, float x, float y, float s, const char *b) {
    float k = (f == F_SMALL ? 1 : xk())*s, w = 0;      // small print stays narrow in 4:3 or it would not fit
    for (const char *p = b; *p; p++) { int ch = *p >= 'a' && *p <= 'z' ? *p-32 : *p, g = ch < 32 || ch > 127 ? 255 : lut[f][ch-32]; w += g == 255 ? SPACE[f] : GL[f][g].adv/16.f; }
    x -= al == 1 ? w*k/2 : al == 2 ? w*k : 0; if (s == 1) y = (int)y; uint32_t cc = color_to_packed32(c);
    for (const char *p = b; *p; p++) { int ch = *p >= 'a' && *p <= 'z' ? *p-32 : *p, g = ch < 32 || ch > 127 ? 255 : lut[f][ch-32]; if (g == 255) { x += SPACE[f]*k; continue; } if (nq < ARRAY_LEN(q)) q[nq++] = (Q){ (k == 1 ? (int)x : x)-k, y-ASC[f]*s, s, g, f, cc }; x += GL[f][g].adv/16.f*k; } return w*k;
}
float txt(int f, color_t c, int al, float x, float y, const char *fmt, ...) { char b[96]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a); return txts(f, c, al, x, y, 1, b); }
void hud_2d(void) { rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_zbuf(false, false); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_antialias(AA_NONE); rdpq_mode_persp(false); }
void hud_flush(void) {
    if (!nq) return; hud_2d(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,TEX0))); rdpq_mode_blender(0); rdpq_mode_alphacompare(128); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end();
    for (int f = 0; f < 3; f++) for (int p = 0; p < 3; p++) {
        float x1 = f == F_SMALL ? 1 : xk(); if (!pg[f][p]) continue; bool up = false; uint32_t c = 0; for (int i = 0; i < nq; i++) {
            const Q *a = &q[i]; if (a->f != f) continue; const Glyph *g = &GL[f][a->g]; if (g->page != p) continue; if (!up) { rdpq_sync_load(); rdpq_sync_tile(); rdpq_sync_pipe(); rdpq_sprite_upload(TILE0, pg[f][p], NULL); up = true; c = ~a->c; }
            if (a->c != c) { c = a->c; rdpq_set_prim_color(color_from_packed32(c)); } if (a->k == 1 && x1 == 1) rdpq_texture_rectangle(TILE0, a->x, a->y, a->x+g->w, a->y+FH[f], g->x, g->y); else rdpq_texture_rectangle_scaled(TILE0, a->x, a->y, a->x+g->w*a->k*x1, a->y+FH[f]*a->k, g->x, g->y, g->x+g->w, g->y+FH[f]);
        }
    } nq = 0;
}
void fill(float x0, float y0, float x1, float y1, color_t c) {
    if (x1 <= x0 || y1 <= y0) return; rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(c.a == 255 ? 0 : RDPQ_BLENDER_MULTIPLY); rdpq_mode_alphacompare(0); rdpq_mode_end(); rdpq_set_prim_color(c); rdpq_fill_rectangle(x0, y0, x1, y1);
}
void panel(float x0, float y0, float x1, float y1, color_t c) { fill(x0+2, y0, x1-2, y0+1, c); fill(x0+1, y0+1, x1-1, y0+2, c); fill(x0, y0+2, x1, y1-2, c); fill(x0+1, y1-2, x1-1, y1-1, c); fill(x0+2, y1-1, x1-2, y1, c); }
void pic(int i, float x, float y, float s, color_t c) { if (np < ARRAY_LEN(pq) && ic[i]) pq[np++] = (P){ x, y, s, color_to_packed32(c), i }; }
void pic_flush(void) {
    if (!np) return; hud_2d(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,TEX0))); rdpq_mode_blender(0); rdpq_mode_alphacompare(128); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end(); uint32_t c = 0; bool first = true;
    for (int n = 0; n < np; n++) {
        if (pq[n].i == 255) continue; int i = pq[n].i; rdpq_sync_load(); rdpq_sync_tile(); rdpq_sync_pipe(); rdpq_sprite_upload(TILE0, ic[i], NULL); int w = ic[i]->width, h = ic[i]->height;
        for (int k = n; k < np; k++) { P *p = &pq[k]; if (p->i != i) continue; p->i = 255; if (first || p->c != c) { c = p->c; first = false; rdpq_set_prim_color(color_from_packed32(c)); } float a = w*p->s*xk()/2, b = h*p->s/2, x = p->x-a, y = p->y-b; if (p->s == 1 && sv.wide) { x = (int)x; y = (int)y; } rdpq_texture_rectangle_scaled(TILE0, x, y, x+a*2, y+b*2, 0, 0, w, h); }
    } np = 0;
}
void logo(float y, float t) { hud_2d(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_alphacompare(128); rdpq_mode_blender(0); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end(); float s = 1+.012f*fm_sinf(t*2.2f); rdpq_sprite_blit(lg, 160, y+38, &(rdpq_blitparms_t){ .cx = 112, .cy = 38, .scale_x = s*xk(), .scale_y = s }); }

// ------------------------------------------------------------------ the game's own
static struct { vec3 p; float t; color_t c; char s[14]; } pop[8]; static int npop; static float bump[2], lostt[2], shown[2], slide[2][5]; static int ids[2][5];
void hud_reset(void) { memset(pop, 0, sizeof pop); memset(bump, 0, sizeof bump); memset(lostt, 0, sizeof lostt); memset(shown, 0, sizeof shown); memset(ids, 255, sizeof ids); np = nq = 0; }
void hud_pop(vec3 p, color_t c, const char *fmt, ...) { int i = npop++ & 7; va_list a; va_start(a, fmt); vsnprintf(pop[i].s, sizeof pop[i].s, fmt, a); va_end(a); pop[i].p = p; pop[i].t = 1.3f; pop[i].c = c; }
void hud_bump(int k) { bump[k] = 1; } void hud_lost(int k) { lostt[k] = .6f; }
void hud_update(float dt) {
    for (int i = 0; i < 8; i++) pop[i].t -= dt; for (int k = 0; k < 2; k++) { bump[k] = fmaxf(0, bump[k]-dt*3); lostt[k] = fmaxf(0, lostt[k]-dt); shown[k] = approach(shown[k], w.tm[k].score, dt*9); if (fabsf(shown[k]-w.tm[k].score) < 1) shown[k] = w.tm[k].score;
        int o[5]; float s[5]; memcpy(o, ids[k], sizeof o); memcpy(s, slide[k], sizeof s); for (int i = 0; i < 5; i++) { ids[k][i] = i < w.tm[k].n ? w.tm[k].ord[i].id : -1; slide[k][i] = 1; for (int j = 0; j < 5; j++) if (ids[k][i] >= 0 && o[j] == ids[k][i]) slide[k][i] = s[j]+j-i; slide[k][i] = approach(slide[k][i], 0, dt*9); } }      // cards slide up to close a gap
}
static color_t ramp(float k) { return k > .5f ? RGBA32((int)(60+(1-k)*2*190), 200, 84, 255) : RGBA32(250, (int)(70+k*2*130), 60, 255); }
static void card(int team, int i, float x, float y) {
    const Order *o = &w.tm[team].ord[i]; float k = CLAMPF(o->t/o->max, 0, 1), late = k < .25f ? fm_sinf(o->t*9)*.9f : 0; x += late; float ww = 39*xk();
    panel(x-1, y-1, x+ww+1, y+47, COL_INK); fill(x+1, y+1, x+ww-1, y+30, lostt[team] > 0 && !i ? RGBA32(250, 170, 150, 255) : RGBA32(255, 250, 236, 255)); fill(x+1, y+30, x+ww-1, y+45, RGBA32(186, 226, 244, 255)); fill(x+1, y+1, x+ww-1, y+5, RGBA32(206, 196, 190, 255)); fill(x+1, y+1, x+1+(ww-2)*k, y+5, ramp(k));
    pic(IC_DISH+o->dish, x+ww/2, y+18, 1, COL_WHITE); static const uint8_t OF[NCOMP] = { I_LETTUCE, I_TOMATO, I_CHEESE, I_BUN, I_MEAT, I_POTATO, I_FISH, I_TOMATO, I_ONION, I_MUSH }; int c[6], n = 0; for (int q = 0; q < NCOMP; q++) if (RECIPE[o->dish] & 1<<q) { c[n++] = OF[q]; if (q >= C_STOM) { c[n++] = OF[q]; c[n++] = OF[q]; } }
    float st = n > 3 ? 9.2f*xk() : 11.5f*xk(); for (int q = 0; q < n; q++) pic(c[q], x+ww/2+(q-(n-1)*.5f)*st, y+38, .8f, COL_WHITE);
}
static void bar(vec3 p, float k, color_t c) { float x, y; if (!gfx_project(p, &x, &y)) return; float a = 11*xk(); x = (int)x; y = (int)y; fill(x-a-1, y-3, x+a+1, y+3, COL_INK); fill(x-a, y-2, x-a+2*a*CLAMPF(k, 0, 1), y+2, c); }
static void clockbox(float x, float y) {
    int s = (int)ceilf(fmaxf(0, w.left)); bool hot = s <= 30; float be = hot ? 1+.10f*fmaxf(0, 1-fmodf(w.lv->time*4-w.left, 1)*3) : 1, a = 29*xk(); char b[12]; sprintf(b, "%d:%02d", s/60, s % 60); panel(x-a, y-13, x+a, y+13, COL_PANEL); float f = w.left/w.lv->time; fill(x-a+4, y+8, x+a-4, y+10, RGBA32(30, 20, 40, 255)); fill(x-a+4, y+8, x-a+4+(2*a-8)*CLAMPF(f, 0, 1), y+10, hot ? COL_RED : COL_GREEN); txts(F_MED, hot ? COL_RED : COL_WHITE, 1, x, y+4*be, 1.06f*be, b);
}
static void scorebox(int k, float x, float y, color_t c) {
    Team *t = &w.tm[k]; float a = 34*xk(), b = 1+.22f*bump[k]*bump[k]; char s[12]; sprintf(s, "%d", (int)(shown[k]+.5f)); panel(x-a, y-13, x+a, y+13, c); pic(IC_COIN, x-a+12*xk(), y, 1+.3f*bump[k], COL_WHITE); txts(F_MED, COL_WHITE, 1, x+8*xk(), y+(t->combo > 1 ? 3 : 5), 1.06f*b, s); if (t->combo > 1) { sprintf(s, "TIP X%d", t->combo); txts(F_SMALL, t->combo > 3 ? COL_YEL : COL_CYAN, 1, x+8*xk(), y+12, 1, s); }
}
void hud_game(void) {
    hud_2d(); float pu = .5f+.5f*fm_sinf(gm.clock*9);
    for (int i = 0; i < w.nst; i++) {       // what is going on in the pots
        const Station *s = &w.st[i]; const Item *it = &s->it; float x, z, sx, sy; if (s->fire > 0) { continue; } st_pos(s, &x, &z);
        if ((s->type == T_BOARD && it->kind == K_ING && it->t > 0) || (s->type == T_SINK && it->t > 0)) bar(V3(x, 1.25f, z-.2f), it->t, COL_GREEN);
        if (it->kind == K_POT && it->n && !it->burnt && s->type != T_BELT && gfx_project(V3(x, 1.5f, z-.2f), &sx, &sy)) for (int k = 0; k < 3; k++) { float X = sx+(k-1)*11*xk(); if (k < it->n) pic(it->ing, X, sy-5, .8f, COL_WHITE); else fill(X-2, sy-7, X+2, sy-3, RGBA32(255, 255, 255, 150)); }
        if ((s->type == T_STOVE || s->type == T_FRYER) && it->n && !it->burnt) {
            float need = item_need(it), over = it->t-need; if (over < 0) { bar(V3(x, 1.3f, z-.2f), it->t/need, RGBA32(250, 190, 70, 255)); continue; } if (it->kind == K_POT && it->n < 3) continue; if (!gfx_project(V3(x, 1.3f, z-.2f), &sx, &sy)) continue;
            if (over < 4.5f) { float g = 1+fmaxf(0, .5f-over)*.9f; panel(sx-9*g*xk(), sy-7*g, sx+9*g*xk(), sy+7*g, COL_GREEN); txts(F_SMALL, COL_WHITE, 1, sx, sy+4, 1, "OK"); } else { float g = 1+.16f*pu; panel(sx-9*g*xk(), sy-8*g, sx+9*g*xk(), sy+8*g, over > 7 ? COL_RED : RGBA32(250, 160, 50, 255)); txts(F_MED, COL_WHITE, 1, sx, sy+6*g, g, "!"); }
        }
    }
    for (int i = 0; i < 8; i++) if (pop[i].t > 0) { float x, y, k = 1.3f-pop[i].t; if (gfx_project(pop[i].p, &x, &y)) txts(F_MED, pop[i].c, 1, CLAMPF(x, 40, 280), CLAMPF(y-k*22, 76, 214), k < .12f ? .6f+k*5 : 1.15f-fminf(.15f, (k-.12f)), pop[i].s); }
    float cw = 42*xk(); int ncard = sv.wide ? 5 : 4; if (w.nteam == 1) { for (int i = 0; i < w.tm[0].n && i < ncard; i++) card(0, i, SAFEX+2+(i+slide[0][i])*cw, SAFEY+2-(slide[0][i] > .4f ? (slide[0][i]-.4f)*70 : 0)); scorebox(0, SAFEX+35*xk(), 211, COL_PANEL); clockbox(SCRW-SAFEX-30*xk(), 211); }
    else { int n = sv.wide ? 3 : 2; for (int i = 0; i < w.tm[0].n && i < n; i++) card(0, i, SAFEX+2+(i+slide[0][i])*cw, SAFEY+2); for (int i = 0; i < w.tm[1].n && i < n; i++) card(1, i, SCRW-SAFEX-2-(i+1+slide[1][i])*cw+3, SAFEY+2); scorebox(0, SAFEX+35*xk(), 211, RGBA32(176, 48, 46, 230)); scorebox(1, SCRW-SAFEX-35*xk(), 211, RGBA32(44, 96, 190, 230)); clockbox(160, 211); }
}
