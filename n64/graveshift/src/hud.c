// Text and the heads-up display. Letters are queued and drawn sheet by sheet with no blending.
#include "game.h"
#include "font_gen.h"
typedef struct { int16_t x, y; uint8_t g, f; uint32_t c; } Q; static Q q[640]; static int nq; static sprite_t *pg[3][3]; static uint8_t lut[3][96]; static const Glyph *GL[3] = { fsmall_g, fmed_g, fbig_g }; static const int ASC[3] = { FSMALL_ASC, FMED_ASC, FBIG_ASC }, FH[3] = { FSMALL_H, FMED_H, FBIG_H }, SPACE[3] = { 3, 5, 8 };
void hud_init(void) {
    static const char *N[3] = { "fsmall", "fmed", "fbig" }; static const int P[3] = { FSMALL_PAGES, FMED_PAGES, FBIG_PAGES }, C[3] = { ARRAY_LEN(fsmall_g), ARRAY_LEN(fmed_g), ARRAY_LEN(fbig_g) };
    memset(lut, 255, sizeof lut); for (int f = 0; f < 3; f++) { for (int i = 0; i < P[f]; i++) { char b[24]; sprintf(b, "%s%d.ia4", N[f], i); pg[f][i] = load_spr(b); } for (int i = 0; i < C[f]; i++) lut[f][GL[f][i].c-32 < 96 ? GL[f][i].c-32 : 0] = i; }
}
static float xk(void) { return sv.wide ? 1 : 4/3.f; }
void txt(int f, color_t c, int al, float x, float y, const char *fmt, ...) {
    char b[96]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a); float k = xk(), w = 0; for (char *p = b; *p; p++) { if (*p >= 'a' && *p <= 'z') *p -= 32; int g = *p < 32 || *p > 127 ? 255 : lut[f][*p-32]; w += g == 255 ? SPACE[f] : GL[f][g].adv/16.f; }
    x -= al == 1 ? w*k/2 : al == 2 ? w*k : 0; uint32_t cc = color_to_packed32(c); for (char *p = b; *p; p++) { int g = *p < 32 || *p > 127 ? 255 : lut[f][*p-32]; if (g == 255) { x += SPACE[f]*k; continue; } if (nq < ARRAY_LEN(q)) q[nq++] = (Q){ (int)x-1, (int)y-ASC[f], g, f, cc }; x += GL[f][g].adv/16.f*k; }
}
void hud_2d(void) { rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_zbuf(false, false); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_antialias(AA_NONE); rdpq_set_scissor(0, 0, SCRW, SCRH); }
void hud_flush(void) {
    if (!nq) return; hud_2d(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,TEX0))); rdpq_mode_blender(0); rdpq_mode_alphacompare(128); rdpq_mode_filter(sv.wide ? FILTER_POINT : FILTER_BILINEAR); rdpq_mode_end(); float k = xk();
    for (int f = 0; f < 3; f++) for (int p = 0; p < 3; p++) {
        if (!pg[f][p]) continue; bool up = false; uint32_t c = 0; for (int i = 0; i < nq; i++) {
            const Q *a = &q[i]; if (a->f != f) continue; const Glyph *g = &GL[f][a->g]; if (g->page != p) continue; if (!up) { rdpq_sync_load(); rdpq_sync_tile(); rdpq_sync_pipe(); rdpq_sprite_upload(TILE0, pg[f][p], NULL); up = true; c = ~a->c; }
            if (a->c != c) { c = a->c; rdpq_set_prim_color(color_from_packed32(c)); } if (sv.wide) rdpq_texture_rectangle(TILE0, a->x, a->y, a->x+g->w, a->y+FH[f], g->x, g->y); else rdpq_texture_rectangle_scaled(TILE0, a->x, a->y, a->x+g->w*k, a->y+FH[f], g->x, g->y, g->x+g->w, g->y+FH[f]);
        }
    } nq = 0;
}
void fill(float x0, float y0, float x1, float y1, color_t c) {
    if (x1 <= x0 || y1 <= y0) return; rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(c.a == 255 ? 0 : RDPQ_BLENDER_MULTIPLY); rdpq_mode_alphacompare(0); rdpq_mode_end(); rdpq_set_prim_color(c); rdpq_fill_rectangle(x0, y0, x1, y1);
}
static void sprite_mode(color_t c, bool blend) { rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (TEX0,0,PRIM,0))); rdpq_mode_blender(blend ? RDPQ_BLENDER_MULTIPLY : 0); rdpq_mode_alphacompare(blend ? 0 : 128); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_end(); rdpq_set_prim_color(c); }
void icon(int k, float x, float y, float s, color_t c) { sprite_mode(c, false); rdpq_sprite_upload(TILE0, spr[SP_ICONS], NULL); int u = k % 8*16, v = k/8*16; float w = s*.75f*xk(); rdpq_texture_rectangle_scaled(TILE0, x-w/2, y-s/2, x+w/2, y+s/2, u, v, u+16, v+16); }

// ------------------------------------------------------------------
static struct { float t; int v; float dx; } pop[8]; static int npop; static float mark_t, ban_t; static int mark_k; static char ban[40]; static color_t ban_c; static float shown_pts;
void hud_reset(void) { memset(pop, 0, sizeof pop); mark_t = ban_t = 0; shown_pts = 0; }
void hud_popup(int v) {
    if (npop) { int l = (npop-1) & 7; if (pop[l].t > .72f && (pop[l].v > 0) == (v > 0)) { pop[l].v += v; return; } }       // one number for hits that land together
    pop[npop & 7].t = .9f; pop[npop & 7].v = v; pop[npop++ & 7].dx = frand()*14; }
void hud_marker(int k) { mark_t = k == 3 ? .30f : .16f; mark_k = k; }
void hud_banner(const char *s, color_t c) { snprintf(ban, sizeof ban, "%s", s); ban_c = c; ban_t = 2.8f; }
void hud_update(float dt) { for (int i = 0; i < 8; i++) pop[i].t -= dt; mark_t -= dt; ban_t -= dt; shown_pts = approach(shown_pts, pl.points, dt*14); if (fabsf(shown_pts-pl.points) < 2) shown_pts = pl.points; }

// numbers that float up from where the points were won
static struct { vec3 p; float t; int v; color_t c; } sp[8]; static int nsp;
void score_popup(vec3 p, int v, color_t c) { sp[nsp].p = p; sp[nsp].t = .8f; sp[nsp].v = v; sp[nsp].c = c; nsp = (nsp+1) & 7; }
void score_pops_reset(void) { memset(sp, 0, sizeof sp); } void score_pops_update(float dt) { for (int i = 0; i < 8; i++) sp[i].t -= dt; }
void score_pops_draw(void) { for (int i = 0; i < 8; i++) if (sp[i].t > 0) { float x, y, w; if (gfx_project(sp[i].p, &x, &y, &w)) txt(F_MED, sp[i].c, 1, CLAMPF(x, 40, 280), CLAMPF(y-8-(.8f-sp[i].t)*30, 40, 200), "%+d", sp[i].v); } }

static const color_t PKC[NPERKS] = { {214, 66, 52, 255}, {86, 196, 96, 255}, {240, 170, 60, 255}, {88, 190, 236, 255}, {238, 222, 90, 255} };
static void scope(void) {
    for (int y = 0; y < SCRH; y += 4) { float d = y+2-SCRH/2, r = 104*104-d*d, w = r > 0 ? sqrtf(r)*.75f*xk() : 0; if (w <= 0) fill(0, y, SCRW, y+4, RGBA32(0, 0, 0, 255)); else { fill(0, y, 160-w, y+4, RGBA32(0, 0, 0, 255)); fill(160+w, y, SCRW, y+4, RGBA32(0, 0, 0, 255)); } }
    color_t k = RGBA32(14, 14, 16, 255); fill(84, 120, 150, 121, k); fill(171, 120, 237, 121, k); fill(160, 18, 161, 110, k); fill(160, 131, 161, 222, k); fill(154, 120, 167, 121, RGBA32(230, 40, 24, 255)); fill(160, 114, 161, 127, RGBA32(230, 40, 24, 255));
}
void hud_draw(void) {
    if (diag.off & DG_HUD) return; hud_2d(); const Slot *s = &wp.slot[wp.cur]; const GunSpec *g = &GUNS[s->gun]; float cx = SCRW/2, cy = SCRH/2, kx = xk()*.75f;
    bool sc = gun_scope(s->gun) && wp.ads > .97f;     if (pl.vig > .03f && !(diag.off & DG_FX)) { sprite_mode(RGBA32(190, 20, 10, (int)(CLAMPF(pl.vig, 0, 1)*200)), true); rdpq_sprite_upload(TILE0, spr[SP_VIG], NULL); rdpq_texture_rectangle_scaled(TILE0, 0, 0, SCRW, SCRH, 0, 0, 32, 32); }
    if (sc) scope();
    // sights
    if (!pl.down) {
        if (wp.ads < .5f && !pl.sprint) { float e = 4+(g->spread+wp.bloom*.03f)*SCRH/2/tanf(cam.fov*PI/360)+wp.swayx*1.5f; color_t w = RGBA32(236, 240, 232, 255), b = RGBA32(20, 20, 20, 255); float a = e*kx; for (int p = 0; p < 2; p++) { color_t c = p ? w : b; int o = p ? 0 : 1; fill(cx-a-4-o, cy-o, cx-a+o, cy+1+o, c); fill(cx+a+1-o, cy-o, cx+a+5+o, cy+1+o, c); fill(cx-o, cy-e-5-o, cx+1+o, cy-e+o, c); fill(cx-o, cy+e+1-o, cx+1+o, cy+e+6+o, c); } }
        if (gun_dot(s->gun) && wp.ads > .85f && wp.state <= WS_RELOAD && wp.state != WS_RELOAD) { float y = cy-wp.kick*3; fill(cx-1, y-1, cx+2, y+2, RGBA32(255, 50, 30, 255)); fill(cx, y, cx+1, y+1, RGBA32(255, 210, 180, 255)); }
    }
    if (mark_t > 0) { color_t c = mark_k == 3 ? RGBA32(255, 60, 40, 255) : mark_k == 2 ? RGBA32(255, 200, 70, 255) : RGBA32(255, 255, 255, 255); for (int i = 0; i < 5; i++) { float a = 5+i, x = a*kx*1.1f; fill(cx-x-1, cy-a, cx-x+1, cy-a+1, c); fill(cx+x, cy-a, cx+x+2, cy-a+1, c); fill(cx-x-1, cy+a, cx-x+1, cy+a+1, c); fill(cx+x, cy+a, cx+x+2, cy+a+1, c); } }
    if (pl.hit_t > 0) { rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(0); rdpq_mode_end(); rdpq_set_prim_color(RGBA32(240, 40, 24, 255)); float a = pl.hitdir, sn = -sinf(a), cs = -cosf(a), r0 = 46, r1 = 56; float v[3][2] = { {cx+(sn*r1)*kx, cy+cs*r1}, {cx+(sn*r0-cs*13)*kx, cy+cs*r0+sn*13}, {cx+(sn*r0+cs*13)*kx, cy+cs*r0-sn*13} }; rdpq_triangle(&TRIFMT_FILL, v[0], v[1], v[2]); }
    if (gm.range) { range_hud(); return; }
    if (gm.train) { train_hud(); if (ban_t > 0 && (ban_t > .5f || frame_no & 1)) txt(F_MED, ban_c, 1, cx, 62, "%s", ban); return; }
    // left: round, points, perks
    float bx = SAFEX+2, by = SCRH-SAFEY-3; txt(F_BIG, gm.intro_t > 0 && frame_no/6 % 2 ? COL_WHITE : RGBA32(224, 44, 28, 255), 0, bx, by, "%d", gm.round ? gm.round : 1); float px = bx+(gm.round > 9 ? 40 : 23)*xk();
    txt(F_MED, COL_YEL, 0, px, by, "%d", (int)shown_pts); for (int i = 0; i < 8; i++) if (pop[i].t > 0) { float k = 1-pop[i].t/.9f; txt(F_SMALL, pop[i].v > 0 ? RGBA32(255, 226, 120, 255) : RGBA32(255, 90, 70, 255), 0, px+44+k*22+pop[i].dx, by-6-k*22, "%+d", pop[i].v); }
    int n = 0; for (int i = 0; i < NPERKS; i++) if (pl.perks >> i & 1) { float x = bx+7+n++*17; fill(x-7, by-45, x+7, by-28, PKC[i]); fill(x-6, by-44, x+6, by-29, RGBA32(28, 24, 26, 255)); icon(i, x, by-36.5f, 14, RGBA32(255, 250, 236, 255)); }
    // right: gun
    float rx = SCRW-SAFEX-2; int low = s->mag*4 <= weapon_mag(s); txt(F_SMALL, s->oc ? COL_CYAN : COL_WHITE, 2, rx, by-18, "%s", weapon_name(s)); txt(F_SMALL, s->reserve ? COL_GREY : COL_RED, 2, rx, by, "%d", s->reserve); txt(F_MED, low ? COL_RED : COL_WHITE, 2, rx-(s->reserve > 99 ? 22 : 16)*xk(), by, "%d", s->mag);
    for (int i = 0; i < pl.nades; i++) icon(10, rx-5-i*10, by-35, 12, RGBA32(214, 226, 190, 255));
    // centre: timers, prompts, banner
    int nt = (gm.insta_t > 0)+(gm.double_t > 0); float tx = cx-(nt-1)*18; if (gm.insta_t > 0) { if (gm.insta_t > 5 || frame_no & 4) icon(6, tx, by-20, 20, COL_YEL); txt(F_SMALL, COL_WHITE, 1, tx, by, "%d", (int)gm.insta_t+1); tx += 36; } if (gm.double_t > 0) { if (gm.double_t > 5 || frame_no & 4) icon(7, tx, by-20, 20, COL_YEL); txt(F_SMALL, COL_WHITE, 1, tx, by, "%d", (int)gm.double_t+1); }
    if (gm.prompt[0] && !pl.down) { const char *p = gm.prompt; bool h = !strncmp(p, "HOLD A ", 7), t = h || !strncmp(p, "A  ", 3); if (two_pads && t) txt(F_SMALL, COL_WHITE, 1, cx, 162, "%sLB%s", h ? "HOLD " : "", h ? p+6 : p+1); else txt(F_SMALL, COL_WHITE, 1, cx, 162, "%s", p); } else if (!pl.down && s->mag == 0 && s->reserve > 0 && wp.state == WS_READY) txt(F_SMALL, COL_RED, 1, cx, 162, two_pads ? "RB  RELOAD" : "RELOAD"); else if (s->mag+s->reserve == 0) txt(F_SMALL, COL_RED, 1, cx, 162, "NO AMMO");
    if (pl.down && !gm.over) { txt(F_MED, COL_CYAN, 1, cx, 92, "GETTING UP"); float w = CLAMPF(pl.dead_t/5.5f, 0, 1)*80; fill(cx-41, 99, cx+41, 105, RGBA32(20, 24, 28, 255)); fill(cx-40, 100, cx-40+w, 104, COL_CYAN); }
    if (ban_t > 0 && (ban_t > .5f || frame_no & 1)) txt(F_MED, ban_c, 1, cx, 62, "%s", ban);
    if (pl.stamina < .98f) { float w = 40*pl.stamina; fill(cx-21, 182, cx+21, 185, RGBA32(20, 20, 20, 255)); fill(cx-20, 183, cx-20+w, 184, COL_WHITE); }
}
