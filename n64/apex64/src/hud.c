// Text, panels and the race instruments.
#include "game.h"
#include <stdarg.h>
#include "font64.h"                                   // the letter sheets, to draw many labels at once (see txt_flush)
static sprite_t *tach[6], *tachr[6];                   // dial and its red zone; the last three are for 16:9

static const color_t INK[] = { {250,250,252,255}, {150,154,168,255}, {240,52,44,255}, {255,206,48,255}, {24,24,30,255}, {96,226,120,255}, {110,206,255,255} };
static void style(rdpq_font_t *f) {
    for (int i = 0; i < 7; i++) rdpq_font_style(f, i, &(rdpq_fontstyle_t){ .color = INK[i], .outline_color = i == ST_DARK ? (color_t){250,250,252,255} : (color_t){8,8,14,225} });
}

void hud_init(void) {
    static const char *fn[] = { "small", "big", "med", "num", "wsmall", "wbig", "wmed", "wnum" };
    for (int i = 0; i < 8; i++) { char b[32]; sprintf(b, "rom:/%s.font64", fn[i]); rdpq_font_t *f = rdpq_font_load(b); style(f); rdpq_text_register_font(i+1, f); }
    for (int i = 0; i < 6; i++) { char b[32]; sprintf(b, "%stach%d.ia8", i < 3 ? "" : "w", 8+i % 3); tach[i] = load_spr(b); sprintf(b, "%sred%d.i4", i < 3 ? "" : "w", 8+i % 3); tachr[i] = load_spr(b); }
}

// One mode for everything with a picture: from nearly black to the chosen colour by the texture's brightness, blended by its alpha.
#define OUTLINE RGBA32(8, 8, 14, 225)
void hud_tex(color_t c) {
    rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER1((PRIM,ENV,TEX0,ENV), (TEX0,0,PRIM,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_end();
    rdpq_set_env_color(OUTLINE); rdpq_set_prim_color(c);
}

// libdragon draws label by label: a mode, a sheet of letters and a clear box behind it each time. Here a letter sheet is loaded once per
// frame however many labels use it, which is most of what the instruments used to cost the graphics chip.
typedef struct { atlas_t *a; const glyph_t *g; float x, y; uint8_t st; } Glyph;
static Glyph gq[320]; static int ngq; static bool held;
static void collect(const rdpq_paragraph_t *p, float x, float y) {
    x += p->x0; y += p->y0;
    for (const rdpq_paragraph_char_t *c = p->chars; c->font_id && ngq < ARRAY_LEN(gq); c++) {
        const rdpq_font_t *f = rdpq_text_get_font(c->font_id); const glyph_t *g = &f->glyphs[c->glyph];
        gq[ngq++] = (Glyph){ &f->atlases[g->natlas], g, x+(c->x+g->xoff), y+(c->y+g->yoff), c->style_id };
    }
}
void txt_hold(void) { held = true; ngq = 0; }
void txt_flush(void) {
    held = false; if (!ngq) return;
    hud_tex(INK[0]); int ink = 0;
    for (int i = 0; i < ngq; i++) {
        atlas_t *a = gq[i].a; if (!a) continue;
        bool big = !a->sprite->hslices; int tile = 0; surface_t s = sprite_get_pixels(a->sprite);      // a sheet too big for texture memory goes letter by letter
        if (big) { rdpq_set_texture_image(&s); for (int k = 0; k < 8; k++) rdpq_set_tile(TILE0+k, FMT_IA8, 0, 64, NULL); } else rdpq_tex_upload(TILE0, &s, NULL);
        for (int k = i; k < ngq; k++) if (gq[k].a == a) {
            const glyph_t *g = gq[k].g; int w = g->xoff2-g->xoff, h = g->yoff2-g->yoff; gq[k].a = NULL;
            if (gq[k].st != ink) { ink = gq[k].st; rdpq_set_prim_color(INK[ink]); }
            if (big) { tile = (tile+1) & 7; rdpq_load_tile(tile, g->s, g->t, g->s+w, g->t+h); }
            rdpq_texture_rectangle(tile, gq[k].x, gq[k].y, gq[k].x+w, gq[k].y+h, g->s, g->t);
        }
    }
    ngq = 0;
}

// align: 0 left, 1 centre, 2 right of x
// Layouts are cached, so a label that has not changed since last frame costs nothing to lay out.
void txt(int font, int st, int align, float x, float y, const char *fmt, ...) {
    typedef struct { rdpq_paragraph_t *p; uint32_t key; int used; char s[56]; } Slot; static Slot C[112];
    if (HX < 1) font += 4;                                 // the narrow cut
    char b[160]; va_list a; va_start(a, fmt); int n = vsnprintf(b, sizeof b, fmt, a); va_end(a); if (n <= 0) return;
    if (n > 159) n = 159;
    uint32_t h = 2166136261u; for (int i = 0; i < n; i++) h = (h^(uint8_t)b[i])*16777619u; h = (h^(font | st<<4 | align<<8))*16777619u;
    Slot *s = &C[0]; bool hit = false;
    for (int i = 0; i < ARRAY_LEN(C); i++) { if (C[i].p && C[i].key == h && !strncmp(C[i].s, b, 55)) { s = &C[i]; hit = true; break; } if (C[i].used < s->used) s = &C[i]; }
    if (!hit) {
        if (s->p) rdpq_paragraph_free(s->p);
        rdpq_textparms_t p = { .style_id = st, .width = align ? 320 : 0, .align = align == 1 ? ALIGN_CENTER : align == 2 ? ALIGN_RIGHT : ALIGN_LEFT };
        s->key = h; strncpy(s->s, b, 55); s->p = rdpq_paragraph_build(&p, font, b, &n);
    }
    s->used = frame_no; x = align == 1 ? x-160 : align == 2 ? x-320 : x;
    if (held && st != ST_DARK) collect(s->p, x, y); else rdpq_paragraph_render(s->p, x, y);
}

void hud_flat(color_t c) {
    rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_dithering(DITHER_NONE_NONE); rdpq_mode_end(); rdpq_set_prim_color(c);
}
void fill(int x0, int y0, int x1, int y1, color_t c) { hud_flat(c); rdpq_fill_rectangle(x0, y0, x1, y1); }
void slant(float x0, float y0, float x1, float y1, float k, color_t c) {
    hud_flat(c); float a[2] = {x0+k, y0}, b[2] = {x1+k, y0}, d[2] = {x1, y1}, e[2] = {x0, y1};
    rdpq_triangle(&TRIFMT_FILL, a, b, d); rdpq_triangle(&TRIFMT_FILL, a, d, e);
}
void hud_2d(void) { rdpq_sync_pipe(); rdpq_set_mode_standard(); }

void fmt_time(char *b, int ms) {
    if (ms <= 0) { strcpy(b, "-'--\"---"); return; }
    sprintf(b, "%d'%02d\"%03d", ms/60000, ms/1000 % 60, ms % 1000);
}

void hud_race(const Racer *me, int laps, int mode, int best, float msg_t, const char *msg) {
    const Phys *p = &me->p; const CarSpec *s = p->sp; char b[32];
    // instruments, anchored to the right edge; HX squeezes them for a 16:9 screen. 12 px all round are left to the television
    float X = 302-80*HX, Y = 138, mx = s->tach == 0 ? 8 : s->tach == 1 ? 9 : 10;
    #define AT(d) (X+(d)*HX)
    int ti = s->tach+(HX < 1 ? 3 : 0);      // three steps: pictures, then plain shapes, then all the text
    hud_tex(RGBA32(245, 245, 250, 255)); track_minimap(48, 180); rdpq_sprite_blit(tach[ti], X, Y, NULL);
    rdpq_set_prim_color(RGBA32(240, 50, 35, 255)); rdpq_sprite_blit(tachr[ti], AT(48), Y+24, NULL);
    hud_flat(RGBA32(255, 60, 40, 255)); txt_hold();
    float a = (135+CLAMPF(p->rpm/1000/mx, 0, 1.02f)*250)*PI/180, sa, ca; fm_sincosf(a, &sa, &ca);
    float cx = AT(40), cy = Y+40;
    float t0[2] = {cx+ca*33*HX, cy+sa*33}, t1[2] = {cx+(-sa*2.2f-ca*6)*HX, cy+ca*2.2f-sa*6}, t2[2] = {cx+(sa*2.2f-ca*6)*HX, cy-ca*2.2f-sa*6}; rdpq_triangle(&TRIFMT_FILL, t0, t1, t2);
    int v = fabsf(p->u)*(sv.opt_mph ? 2.23694f : 3.6f)+.5f;
    txt(F_NUM, ST_WHITE, 2, AT(58), Y+75, "%d", v);
    txt(F_SMALL, ST_GREY, 0, AT(59), Y+75, "%s", sv.opt_mph ? "mph" : "km/h");
    bool rl = p->rpm > s->redline*.93f;
    if (p->gear < 0) txt(F_NUM, ST_YEL, 1, cx+1, cy+20, "R"); else txt(F_NUM, rl ? ST_RED : ST_YEL, 1, cx+1, cy+20, "%d", p->gear);
    // pedals
    rdpq_set_prim_color(RGBA32(0, 0, 0, 130)); rdpq_fill_rectangle(AT(-8), Y+22, AT(-4), Y+72); rdpq_fill_rectangle(AT(-14), Y+22, AT(-10), Y+72); if (p->turbo > .02f) rdpq_fill_rectangle(AT(-14), Y+76, AT(10), Y+79);
    rdpq_set_prim_color(RGBA32(80, 220, 110, 230)); rdpq_fill_rectangle(AT(-8), Y+72-(int)(p->throttle*50), AT(-4), Y+72);
    rdpq_set_prim_color(RGBA32(235, 50, 40, 230)); rdpq_fill_rectangle(AT(-14), Y+72-(int)(p->brake*50), AT(-10), Y+72);
    if (p->turbo > .02f) { rdpq_set_prim_color(RGBA32(110, 206, 255, 230)); rdpq_fill_rectangle(AT(-14), Y+76, AT(-14+(int)(p->turbo*24)), Y+79); }
    // position and lap
    if (mode != MODE_TRIAL) {
        static const char *suf[] = {"", "st", "nd", "rd", "th", "th", "th"};
        int pl = me->place ? me->place : nrc;                     // on the grid nobody has a place yet: you start last
        float q = 16+(pl == 1 ? 15 : 21)*HX; txt(F_BIG, pl == 1 ? ST_YEL : ST_WHITE, 0, 16, 40, "%d", pl); txt(F_MED, pl == 1 ? ST_YEL : ST_WHITE, 0, q, 28, "%s", suf[pl]);
        txt(F_SMALL, ST_GREY, 0, q+1, 40, "/ %d", nrc);
    }
    int lap = me->lap < 0 ? 1 : me->lap+1 > laps && mode != MODE_TRIAL ? laps : me->lap+1;
    txt(F_SMALL, ST_GREY, 2, 304, 24, "LAP");
    if (mode == MODE_TRIAL) txt(F_MED, ST_WHITE, 2, 304-22*HX, 25, "%d", lap); else txt(F_MED, ST_WHITE, 2, 304-22*HX, 25, "%d/%d", lap, laps);
    static int cur; if (frame_no % 3 == 0 || me->done) cur = me->lap < 0 ? 0 : (me->done ? me->finish_ms : race_ms)-me->lap_start;     // a new layout every frame costs more than it tells
    fmt_time(b, cur > 0 ? cur : 1); txt(F_SMALL, ST_WHITE, 2, 304, 38, "%s", b);
    fmt_time(b, me->last); txt(F_SMALL, ST_GREY, 2, 304, 50, "LAST %s", b);
    fmt_time(b, best); txt(F_SMALL, ST_YEL, 2, 304, 62, "BEST %s", b);
    track_minimap_dots(48, 180);
    if (msg_t > 0 && msg) txt(F_BIG, ST_WHITE, 1, 160, 92, "%s", msg);
    txt_flush();
}

// Half a screen: place at the outer left corner (the map sits in the middle of that edge), lap and time top right, speed bottom right.
void hud_split(const Racer *me, int laps, float msg_t, const char *msg) {
    const Phys *p = &me->p; const CarSpec *s = p->sp; char b[32]; int i = view.id, y0 = view.y+(i ? 4 : 12), y1 = view.y+view.h-(i ? 12 : 4);
    static const char *suf[] = {"", "st", "nd", "rd", "th", "th", "th"}; int pl = me->place ? me->place : i+1, st = pl == 1 ? ST_YEL : ST_WHITE, y = i ? y1-2 : y0+24;
    txt(F_BIG, st, 0, 16, y, "%d", pl); txt(F_MED, st, 0, 16+(pl == 1 ? 15 : 21)*HX, y-12, "%s", suf[pl]);
    txt(F_SMALL, ST_GREY, 2, 304, y0+11, "LAP"); txt(F_MED, ST_WHITE, 2, 304-22*HX, y0+12, "%d/%d", me->lap < 0 ? 1 : me->lap+1 > laps ? laps : me->lap+1, laps);
    static int cur[2]; if (frame_no % 4 == i*2 || me->done) cur[i] = me->lap < 0 ? 0 : (me->done ? me->finish_ms : race_ms)-me->lap_start;
    fmt_time(b, cur[i] > 0 ? cur[i] : 1); txt(F_SMALL, ST_WHITE, 2, 304, y0+24, "%s", b);
    txt(F_SMALL, ST_GREY, 2, 304, y1-4, "%s", sv.opt_mph ? "mph" : "km/h"); txt(F_NUM, ST_WHITE, 2, 304-27*HX, y1-4, "%d", (int)(fabsf(p->u)*(sv.opt_mph ? 2.23694f : 3.6f)+.5f));
    float f = CLAMPF(p->rpm/(s->redline*1.05f), 0, 1); bool rl = p->rpm > s->redline*.93f; int x0 = 304-96*HX, x1 = 304;
    if (p->gear < 0) txt(F_NUM, ST_YEL, 0, x0, y1-4, "R"); else txt(F_NUM, rl ? ST_RED : ST_YEL, 0, x0, y1-4, "%d", p->gear);
    fill(x0, y1-1, x1, y1+2, RGBA32(0, 0, 0, 150)); rdpq_set_prim_color(rl ? RGBA32(240, 52, 44, 255) : RGBA32(110, 206, 255, 240)); rdpq_fill_rectangle(x0, y1-1, x0+(int)((x1-x0)*f), y1+2);
    if (msg_t > 0 && msg) txt(F_BIG, ST_WHITE, 1, 160, view.y+44, "%s", msg);
}
