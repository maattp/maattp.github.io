// Title, mode, drivers, tracks, options, cups.
#include "game.h"
const color_t PC[NV] = { RGBA32(255, 90, 90, 255), RGBA32(90, 170, 255, 255), RGBA32(255, 216, 60, 255), RGBA32(110, 235, 120, 255) };
const int CUP_PTS[NKART] = {15, 12, 10, 8, 6, 4, 2, 1};
static const uint8_t *const FC[NDRV] = FACES; static const char *const CLS[3] = {"50^^", "100^^", "150^^"}          /* ^: a small c */, *const CUPN[2] = {"SPROCKET CUP", "TURBINE CUP"}, *const MEDAL[4] = {"", "BRONZE", "SILVER", "GOLD"};
static joypad_buttons_t pr[NV]; static int mx[NV], my[NV]; static bool any_a, any_b;
static void keys(void) {
    joypad_poll(); any_a = any_b = false; for (int v = 0; v < NV; v++) { pr[v] = joypad_get_buttons_pressed(v); int x = joypad_get_axis_pressed(v, JOYPAD_AXIS_STICK_X), y = joypad_get_axis_pressed(v, JOYPAD_AXIS_STICK_Y); mx[v] = (pr[v].d_right || x > 0)-(pr[v].d_left || x < 0); my[v] = (pr[v].d_down || y < 0)-(pr[v].d_up || y > 0); any_a |= pr[v].a || pr[v].start; any_b |= pr[v].b; if (mx[v] || my[v]) snd_play(S_MOVE, .5f); }
    if (any_a) snd_play(S_OK, .6f); else if (any_b) snd_play(S_BACK, .6f);
}
static void box(int x0, int y0, int x1, int y1) { fill(x0, y0, x1, y1, RGBA32(14, 12, 36, 200)); fill(x0, y0, x1, y0+2, RGBA32(255, 196, 60, 255)); }
static void backdrop(void) { hud_mode(); for (int i = 0; i < 12; i++) fill(0, i*20, SCRW, i*20+20, RGBA32(26+i*3, 30+i*5, 84+i*8, 255)); int o = frame_no % 40; for (int i = -1; i < 9; i++) { fill(i*40+o, 214, i*40+o+20, 220, RGBA32(255, 255, 255, 40)); fill(i*40+o+20, 220, i*40+o+40, 226, RGBA32(255, 255, 255, 40)); } }

// ---- title, over drivers racing each other
enum { T_GP, T_VS, T_BATTLE, T_TIME, T_OPT, T_BENCH, T_N }; static int sel, demo_at;
static bool title(void) {
    if (snd_tune()) snd_music(0, false);          // with the first picture, never before the track has loaded: music over a black screen seems broken
    static const char *const o[T_N] = {"GRAND PRIX", "VS RACE", "BATTLE", "TIME TRIAL", "OPTIONS", "BENCHMARK"}; keys(); sel = (sel+my[0]+T_N) % T_N; if (sel < T_TIME && mx[0]) sv.players = (sv.players-1+mx[0]+NV) % NV+1; if (sv.players < 1 || sv.players > NV) sv.players = 1;
    txt(F_BIG, 1, 160, 20, YEL, "WINGNUT 64"); box(92, 66, 228, 212); for (int i = 0; i < T_N; i++) txt(F_MED, 1, 160, 71+i*19, i == sel ? YEL : WHITE, "%s", o[i]);
    int w = sv.players; if (sel < T_TIME) { for (int i = 0; i < NV; i++) fill(124+i*19, 189, 139+i*19, 205, i < w ? PC[i] : RGBA32(70, 70, 100, 255)); for (int i = 0; i < NV; i++) txt(F_SMALL, 1, 132+i*19, 190, i < w ? RGBA32(20, 20, 40, 255) : GREY, "%d", i+1); txt(F_SMALL, 0, 110, 190, WHITE, "-"); txt(F_SMALL, 2, 210, 190, WHITE, "+"); }
    else txt(F_SMALL, 1, 160, 190, GREY, sel == T_TIME ? "YOU AGAINST THE CLOCK" : sel == T_OPT ? "SCREEN, SOUND, FPS" : "HOW FAST IS THIS CONSOLE?");
    int miss = 0; for (int i = 0; i < w && sel < T_TIME; i++) if (!joypad_is_connected(i)) miss = i+1; if (miss) txt(F_SMALL, 1, 160, 214, RED, "PLUG IN CONTROLLER %d", miss); txt(F_SMALL, 0, 20, 214, GREY, "V%d", BUILD); if (!sv_ok) txt(F_SMALL, 2, 300, 214, RED, "NO SAVE");
    if (any_a && !miss) return false; return true;
}

// ---- drivers and karts: every player picks at the same time
static void bar(int x, int y, int w, const char *n, int v, bool small) { if (!small) txt(F_SMALL, 0, x, y-4, GREY, "%s", n); int a = small ? x : x+36; fill(a, y, x+w, y+5, RGBA32(0, 0, 0, 120)); fill(a, y, a+(x+w-a)*clampf((v+6)/12.f, .06f, 1), y+5, v > 1 ? GREEN : v < -2 ? RED : YEL); }
static bool pick(int n) {
    bool rdy[NV] = {0}; int bot = 0; gfx_split(n); memset(K, 0, sizeof K); nk = 0; AR = NULL; th = &THEMES[0]; float a = 0; snd_music(0, false); for (int i = 0; i < n; i++) { for (int j = 0; j < i; j++) while (sv.drv[i] == sv.drv[j]) { sv.drv[i] = (sv.drv[i]+1) % NDRV; j = 0; } sv.body[i] %= NBODY; racer_look(i, sv.drv[i], sv.body[i]); } gfx_resync(); diag_hide = true;
    for (int wait = 0;;) {
        gfx_begin(); keys(); snd_update(); a += .035f; bool all = true;
        for (int i = 0; i < n; i++) {
            if (rdy[i]) { if (pr[i].b) rdy[i] = false; } else {
                if (pr[i].b) { diag_hide = false; gfx_split(1); gfx_end(); return false; } bool ch = mx[i] || my[i]; if (mx[i]) { bool tk; do { sv.drv[i] = (sv.drv[i]+mx[i]+NDRV) % NDRV; tk = false; for (int j = 0; j < n; j++) tk |= j != i && sv.drv[j] == sv.drv[i]; } while (tk); } if (my[i]) sv.body[i] = (sv.body[i]+my[i]+NBODY) % NBODY;
                if (ch) racer_look(i, sv.drv[i], sv.body[i]); if (pr[i].a || pr[i].start) rdy[i] = true; }
            all &= rdy[i]; }
        hud_mode(); if (n > 1) fill(0, 0, SCRW, SCRH, RGBA32(0, 0, 0, 255)); for (int i = 0; i < n; i++) { View *w = &views[i]; const uint8_t *c = DPAL[sv.drv[i]][0]; for (int q = 0; q < 6; q++) { float k = .25f+.11f*q; int h = w->y1-w->y0; fill(w->x0, w->y0+h*q/6, w->x1, w->y0+h*(q+1)/6, RGBA32((int)(c[0]*k*.6f+30), (int)(c[1]*k*.6f+30), (int)(c[2]*k*.6f+50), 255)); } } if (n == 3) fill(161, 121, 320, 240, RGBA32(20, 18, 50, 255));
        bool wide = n == 2 && !sv.side; pose_begin(); for (int i = 0; i < n; i++) { float sh = n == 1 || wide ? 1.2f : 0, d = wide ? 4.3f : 5.0f; views[i].cam = (Camera){ v3(-sh, 1.7f, -d), v3(-sh, wide ? .62f : .55f, 0), v3(0, 1, 0), wide ? 32 : 36 }; gfx_look(i); Pose q = { .p = v3(0, rdy[i] ? fabsf(sinf(a*4))*.15f : 0, 0), .f = v3(sinf(a+i), 0, cosf(a+i)), .up = v3(0, 1, 0), .steer = sinf(a*1.7f+i)*.8f, .squash = 1, .scale = 1, .slot = i, .body = sv.body[i], .spin = a*3 }; pose_add(&q); }
        int keep = npose; for (int i = 0; i < n; i++) { gfx_view(i); extern void kart_draw_one(int); kart_draw_one(i); } npose = keep; gfx_full(); rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); hud_mode();
        for (int i = 0; i < n; i++) {
            View *w = &views[i]; bool sm = n > 2; int x = w->x0 ? w->x0+8 : MX, xr = w->x1 < SCRW ? w->x1-8 : SCRW-MX, y = w->y0 ? w->y0+6 : MY, yb = w->y1 < SCRH ? w->y1-5 : SCRH-MY; const Stat4 *d = &DRIVERS[sv.drv[i]], *b = &BODIES[sv.body[i]];
            txt(n == 1 ? F_BIG : F_MED, 0, x, y-(n == 1 ? 4 : 2), PC[i], n == 1 ? "P%d" : "P%d", i+1); icon(FC[sv.drv[i]], x+(n == 1 ? 64 : 34), y+8, n == 1 ? .8f : .7f);
            if (n == 1 || wide) { int bx = xr-112, by = n == 1 ? 92 : y+18; fill(bx-6, by-40+(wide ? 20 : 0), xr+4, by+62+(wide ? 10 : 0), RGBA32(10, 8, 30, 130)); txt(F_MED, 0, bx, by-37+(wide ? 20 : 0), WHITE, "%s", d->name); txt(F_SMALL, 0, bx, by-17+(wide ? 19 : 0), CYAN, "%s", b->name); by += wide ? 18 : 6; bar(bx, by, 108, "SPEED", d->spd+b->spd, false); bar(bx, by+13, 108, "ACCEL", d->acc+b->acc, false); bar(bx, by+26, 108, "WEIGHT", d->wgt+b->wgt, false); bar(bx, by+39, 108, "GRIP", d->hnd+b->hnd, false); }
            else { txt(F_SMALL, 2, xr, y-1, WHITE, "%s", d->name); txt(F_SMALL, 2, xr, y+11, CYAN, "%s", b->name); int q = (xr-x-9)/4, by = yb-7-(sm ? 0 : 20); static const char *const S4[4] = {"SPD", "ACC", "WGT", "GRP"}; int V4[4] = {d->spd+b->spd, d->acc+b->acc, d->wgt+b->wgt, d->hnd+b->hnd}; for (int k = 0; k < 4; k++) { bar(x+k*(q+3), by, q, "", V4[k], true); txt(F_SMALL, 0, x+k*(q+3), by-13, GREY, "%s", S4[k]); } }
            if (rdy[i]) txt(F_MED, 1, (w->x0+w->x1)/2-(wide || n == 1 ? 50 : 0), yb-(sm ? 46 : 38), YEL, "READY!"); }
        if (n == 1) txt(F_SMALL, 0, MX, 212, WHITE, "LEFT, RIGHT: DRIVER    UP, DOWN: KART    A: GO"); if (n == 3) { txt(F_SMALL, 1, 240, 160, WHITE, "LEFT, RIGHT: DRIVER"); txt(F_SMALL, 1, 240, 174, WHITE, "UP, DOWN: KART"); txt(F_SMALL, 1, 240, 188, WHITE, "A: READY"); }
        gfx_end(); (void)bot; if (all && ++wait > 14) { save_store(); gfx_split(1); diag_hide = false; return true; } if (!all) wait = 0;
    }
}
// ---- where
#define FIELD(n) ((n) > 2 ? 6 : NKART)            // smaller races with three or four players: every racer is drawn that many times
static int where, bots = -1;
static bool place(int mode, int n, bool gp) {       // false: go back
    int cnt = mode == M_BATTLE ? NARENA : gp ? 2 : NTRK, was = -1; where %= cnt; static int for_n; if (bots < 0 || for_n != n) bots = FIELD(n)-n; for_n = n; if (mode == M_BATTLE && n+bots < 2) bots = 1; int prev = 0; char b[24]; snd_music(0, false);
    for (;;) {
        if (where != was) { was = where; prev = gp ? where*4 : where; world_preview(prev, mode == M_BATTLE); gfx_resync(); }
        gfx_begin(); keys(); snd_update(); backdrop(); if (gp && frame_no % 45 == 0) { prev = where*4+(prev+1) % 4; world_preview(prev, false); }
        txt(F_MED, 0, MX, MY, YEL, "%s", mode == M_BATTLE ? "BATTLE" : gp ? "GRAND PRIX" : mode == M_TRIAL ? "TIME TRIAL" : "VS RACE"); if (n > 1) txt(F_MED, 2, 300, MY, CYAN, "%d PLAYERS", n);
        box(MX-4, 38, 178, 190); box(184, 38, 304, 190);
        if (gp) { for (int c = 0; c < 2; c++) { int y = 46+c*72, m = sv.cups[sv.cls][c]; txt(F_MED, 0, 26, y, c == where ? YEL : WHITE, "%s", CUPN[c]); if (m) { static const uint8_t *const CU[3] = {ic_cup0, ic_cup1, ic_cup2}; icon(CU[3-m], 164, y+9, .6f); } for (int i = 0; i < 4; i++) txt(F_SMALL, 0, 34, y+19+i*12, c == where ? (c*4+i == prev ? CYAN : WHITE) : GREY, "%s", TRACKS[c*4+i].name); } }
        else for (int i = 0; i < cnt; i++) txt(mode == M_BATTLE ? F_MED : F_SMALL, 0, 26, 47+i*(mode == M_BATTLE ? 24 : 17), i == where ? YEL : WHITE, "%s", mode == M_BATTLE ? ARENAS[i].name : TRACKS[i].name);
        hud_map(mini_px, 244-(sv.wide ? 42 : 54), 44, 108, false); if (mode != M_BATTLE && !gp) { txt(F_SMALL, 0, 192, 158, GREY, "BEST"); txt(F_SMALL, 2, 296, 158, WHITE, "%s", fmt_time(b, sv.best[where]/100.f)); txt(F_SMALL, 0, 192, 171, GREY, "LAP"); txt(F_SMALL, 2, 296, 171, WHITE, "%s", fmt_time(b, sv.lap[where]/100.f)); } else if (gp) txt(F_SMALL, 1, 244, 166, WHITE, "%s", TRACKS[prev].name);
        txt(F_SMALL, 0, MX, 197, WHITE, "CLASS"); txt(F_MED, 0, MX+42, 193, CYAN, "< %s >", CLS[sv.cls % 3]); if (mode != M_TRIAL && !gp) { txt(F_SMALL, 2, 300, 197, WHITE, "C: RIVALS  %d", bots); int d = 0; for (int v = 0; v < n; v++) d += pr[v].c_right-pr[v].c_left; if (d) { bots = clampf(bots+d, n < 2 ? 1 : 0, NKART-n); snd_play(S_MOVE, .5f); } }
        txt(F_SMALL, 2, 300, 212, YEL, "A  START"); gfx_end(); int dy = 0, dx = 0; for (int v = 0; v < n; v++) { dy += my[v]; dx += mx[v]; } where = (where+dy+cnt*4) % cnt; sv.cls = (sv.cls+dx+12) % 3; if (any_b) return false; if (any_a) { save_store(); return true; }
    }
}
static void entries(Setup *s, int n, int nb) {
    s->nhum = n; s->n = n+nb; uint32_t used_ = 0; for (int i = 0; i < n; i++) used_ |= 1u<<sv.drv[i]; rng ^= TICKS_READ();
    for (int i = 0; i < nb; i++) { int d; do d = (int)(rnd()*NDRV) % NDRV; while (used_>>d & 1); used_ |= 1u<<d; s->e[i] = (Entry){ d, (int)(rnd()*NBODY) % NBODY, false }; } for (int i = 0; i < n; i++) s->e[nb+i] = (Entry){ sv.drv[i], sv.body[i], true };
}
static void podium(const Setup *s, const int *pts) {       // the three best, and the trophy
    int ord_[NKART]; for (int i = 0; i < s->n; i++) { int j = i; while (j && pts[ord_[j-1]] < pts[i]) { ord_[j] = ord_[j-1]; j--; } ord_[j] = i; } int best = 9; for (int r = 0; r < s->n; r++) if (s->e[ord_[r]].human) { best = r; break; }
    int c = s->track/4; if (best < 3 && !test_auto && sv.cups[s->cls][c] < 3-best) { sv.cups[s->cls][c] = 3-best; save_store(); } gfx_split(1); memset(K, 0, sizeof K); nk = 0; AR = NULL; th = &THEMES[0]; snd_music(0, false); snd_play(best < 3 ? S_WIN : S_LOSE, 1); gfx_resync(); diag_hide = true; fx_reset();
    for (float t = 0;; t += 1/30.f) {
        gfx_begin(); keys(); snd_update(); backdrop(); views[0].cam = (Camera){ v3(0, 2.9f, -9.6f), v3(0, 1.3f, 0), v3(0, 1, 0), 38 }; gfx_look(0); pose_begin(); static const float X[3] = {0, 2.9f, -2.9f}, H[3] = {1.1f, .6f, .25f};
        for (int r = 0; r < 3 && r < s->n; r++) { const Entry *e = &s->e[ord_[r]]; Pose q = { .p = v3(X[r], H[r]+(r == 0 ? fabsf(sinf(t*5))*.25f : 0), 0), .f = v3(sinf(PI+.5f*sinf(t+r)), 0, cosf(PI+.5f*sinf(t+r))), .up = v3(0, 1, 0), .steer = sinf(t*3+r), .squash = 1, .scale = 1, .slot = ord_[r], .body = e->body }; pose_add(&q); }
        gfx_view(0); extern void kart_draw_one(int); for (int r = 0; r < npose; r++) kart_draw_one(r); if (best < 3 && (frame_no & 1)) { static const uint32_t C[4] = {0xFF70B0FF, 0x70D0FFFF, 0xFFE060FF, 0x90FF90FF}; fx_add(v3((rnd()-.5f)*9, 5, (rnd()-.5f)*3), v3((rnd()-.5f)*2, -2, 0), .12f, 0, 2.5f, C[frame_no>>1 & 3], 1); } fx_step(); fx_draw(); gfx_full(); rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); hud_mode();
        for (int r = 0; r < 3 && r < s->n; r++) { float px, py; project(v3(X[r], H[r]-.15f, 0), &px, &py); fill(px-34, py, px+34, 200, r == 0 ? RGBA32(240, 190, 50, 255) : r == 1 ? RGBA32(180, 190, 210, 255) : RGBA32(200, 130, 80, 255)); txt(F_MED, 1, px, py+2, WHITE, "%d", r+1); txt(F_SMALL, 1, px, py+19, s->e[ord_[r]].human ? YEL : WHITE, "%s", DRIVERS[s->e[ord_[r]].drv].name); txt(F_SMALL, 1, px, py+31, WHITE, "%d PTS", pts[ord_[r]]); }
        txt(F_MED, 1, 160, 16, YEL, "%s", CUPN[c]); if (best < 3) { static const uint8_t *const CU[3] = {ic_cup0, ic_cup1, ic_cup2}; icon(CU[best], 42, 40, 1.3f); txt(F_MED, 1, 160, 36, WHITE, "%s TROPHY!", MEDAL[3-best]); } else txt(F_MED, 1, 160, 36, WHITE, "YOU CAME %d%s", best+1, ord(best+1));
        txt(F_SMALL, 2, 300, 212, WHITE, "A"); gfx_end(); if ((any_a && t > 1) || (test_auto && t > 6)) break;
    }
    diag_hide = false;
}
bool grand_prix(int cup, int n) {
    Setup s = { .mode = M_RACE, .cls = sv.cls, .cup = true }; int pts[NKART] = {0}; entries(&s, n, FIELD(n)-n); s.pts = pts;
    for (int leg = 0; leg < 4; leg++) { s.track = cup*4+leg; s.leg = leg; extern int test_laps; s.laps = test_laps ? test_laps : s.track == 7 ? 2 : 3; int r; while ((r = play(&s)) == END_AGAIN) {} if (r == END_QUIT) return false; for (int i = 0; i < s.n; i++) pts[i] += CUP_PTS[place_of[i]-1]; }
    podium(&s, pts); return true;
}
static void options(void) {
    enum { O_SCREEN, O_SPLIT, O_MUSIC, O_SFX, O_RUMBLE, O_FPS, O_BENCH, O_N }; static const char *const o[] = {"SCREEN", "2 PLAYER SPLIT", "MUSIC", "EFFECTS", "RUMBLE", "SHOW FPS", "BENCHMARK RESULTS"}, *const r[] = {"OFF", "FPS", "FULL"}; int s = 0; bool page = false; gfx_resync();
    for (;;) {
        gfx_begin(); keys(); snd_update(); if (page) { hud_mode(); diag_hide = true; bench_page(); gfx_end(); if (any_a || any_b) { page = false; diag_hide = false; } continue; }
        s = (s+my[0]+O_N) % O_N; int x = mx[0]; if (x) { if (s == O_SCREEN) sv.wide ^= 1; if (s == O_SPLIT) sv.side ^= 1; if (s == O_MUSIC) sv.music = clampf(sv.music+x, 0, 10); if (s == O_SFX) sv.sfx = clampf(sv.sfx+x, 0, 10); if (s == O_RUMBLE) sv.rumble ^= 1; if (s == O_FPS) sv.readout = (sv.readout+x+3) % 3; snd_music(0, false); gfx_split(1); }
        backdrop(); box(44, 20, 276, 204); txt(F_MED, 1, 160, 26, YEL, "OPTIONS"); char n[8];
        for (int i = 0; i < O_N; i++) { sprintf(n, "%d", i == O_MUSIC ? sv.music : sv.sfx); const char *v = i == O_SCREEN ? sv.wide ? "16:9" : "4:3" : i == O_SPLIT ? sv.side ? "SIDE BY SIDE" : "TOP AND BOTTOM" : i == O_RUMBLE ? sv.rumble ? "ON" : "OFF" : i == O_FPS ? r[sv.readout % 3] : i == O_BENCH ? bench_have ? "A" : "NOT RUN YET" : n; int y = 54+i*20; color_t c = i == s ? YEL : WHITE; txt(F_SMALL, 0, 60, y, c, "%s", o[i]); txt(F_SMALL, 2, 260, y, c, i == s && i != O_BENCH ? "<  %s  >" : "%s", v); }
        gfx_end(); if (any_a && s == O_BENCH && bench_have) page = true; else if (any_b || pr[0].start) { save_store(); return; }
    }
}
void menu_run(void) {
    for (;;) {
        if (snd_tune()) snd_music(-1, false); demo(demo_at++ % NTRK, 1e6f, 1, 1, title); int n = sel == T_TIME ? 1 : sv.players;
        if (sel == T_OPT) { options(); demo_at--; continue; }
        if (sel == T_BENCH) { bench_run(); gfx_resync(); diag_hide = true; for (;;) { gfx_begin(); keys(); snd_update(); hud_mode(); bench_page(); gfx_end(); if (any_a || any_b) break; } diag_hide = false; continue; }
        int mode = sel == T_BATTLE ? M_BATTLE : sel == T_TIME ? M_TRIAL : M_RACE; bool gp = sel == T_GP;
        while (pick(n)) while (place(mode, n, gp)) {
            if (gp) { grand_prix(where, n); continue; } Setup s = { .mode = mode, .track = where, .cls = sv.cls, .laps = where == 7 ? 2 : 3 }; do entries(&s, n, mode == M_TRIAL ? 0 : bots); while (play(&s) == END_AGAIN); }
    }
}
