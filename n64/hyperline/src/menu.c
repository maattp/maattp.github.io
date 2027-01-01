// Title, track list, options.
#include "game.h"
extern bool bench_have; static int page, sel, track, want; static joypad_buttons_t pr; static int mx, my;
static int medal(int t) { int m = -1; for (int i = 0; i < 4; i++) if (sv.best[t] > 0 && sv.best[t] <= medal_ms(t, i)) m = i; return m; }
#define MC MEDC
#define MN MEDN
static int cup; static bool two;
enum { P_TITLE, P_TRACK, P_OPT, P_RESULT, P_CUP }; enum { W_NONE, W_RACE, W_CUP, W_BENCH, W_LOAD };
static void keys(void) {
    joypad_poll(); pr = joypad_get_buttons_pressed(JOYPAD_PORT_1); int sx = joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_X), sy = joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_Y);
    mx = (pr.d_right || sx > 0)-(pr.d_left || sx < 0); my = (pr.d_down || sy < 0)-(pr.d_up || sy > 0); if (mx || my) snd_play(S_MOVE, .6f); if (pr.a || pr.start) snd_play(S_OK, .6f); if (pr.b) snd_play(S_BACK, .6f);
}
static bool title(void) {
    static const char *o[] = {"RACE", "CUPS", "2 PLAYERS", "OPTIONS", "BENCHMARK"}; sel = (sel+my+5) % 5;
    fill(0, 34, 320, 82, RGBA32(6, 8, 20, 150)); txt(F_BIG, 1, 160, 38, WHITE, "HYPERLINE"); txt(F_SMALL, 1, 160, 84, CYAN, "TIME TRIALS AT 60 FRAMES A SECOND");
    fill(110, 102, 210, 208, RGBA32(6, 8, 20, 170)); for (int i = 0; i < 5; i++) txt(F_MED, 1, 160, 105+i*20, i == sel ? YEL : WHITE, "%s", o[i]);
    txt(F_SMALL, 0, 16, 212, GREY, "BUILD %d", BUILD); if (!sv_ok) txt(F_SMALL, 2, 304, 212, RED, "NO SAVE MEMORY");
    if (pr.a || pr.start) { two = sel == 2; if (sel == 0) page = P_TRACK; else if (two) { page = P_TRACK; duel_wins[0] = duel_wins[1] = 0; } else if (sel == 1) page = P_CUP; else if (sel == 3) { page = P_OPT; sel = 0; } else { want = W_BENCH; return false; } }
    return true;
}
static bool tracks(void) {
    char b[24]; int n = (track+(mx ? mx : my)+NTRK) % NTRK; const TrackDef *d = &TRACKS[track];
    fill(0, 18, 320, 62, RGBA32(6, 8, 20, 165)); txt(F_SMALL, 0, 20, 22, CYAN, "TRACK %d / %d", track+1, NTRK); txt(F_MED, 0, 20, 36, WHITE, "%s", d->name); txt(F_MED, 2, 300, 36, YEL, "< >"); for (int i = 0; i < 5; i++) fill(232+i*14, 24, 242+i*14, 31, i < d->stars ? RGBA32(255, 90, 60, 255) : RGBA32(60, 64, 84, 255));
    fill(0, 146, 320, 226, RGBA32(6, 8, 20, 175)); int m = medal(track); txt(F_SMALL, 0, 20, 152, GREY, "YOUR BEST"); txt(F_NUM, 0, 20, 164, WHITE, "%s", fmt_time(b, sv.best[track])); if (m >= 0) { fill(20, 194, 90, 208, MC[m]); txt(F_SMALL, 1, 55, 194, WHITE, "%s", MN[m]); }
    for (int i = 3; i >= 0; i--) { int y = 152+(3-i)*13; txt(F_SMALL, 0, 178, y, MC[i], "%s", MN[i]); txt(F_SMALL, 2, 300, y, m >= i ? WHITE : GREY, "%s", fmt_time(b, medal_ms(track, i))); }
    txt(F_SMALL, 2, 300, 208, YEL, "A  START");
    int pt = points(), nx = 0; while (nx < NPAINT && pt >= PAINT_AT[nx]) nx++; int dc = pr.c_right-pr.c_left; if (dc) { sv.paint = (sv.paint+dc+nx) % nx; car_paint(sv.paint); snd_play(S_MOVE, .6f); }
    const uint8_t *c = PAINT[sv.paint]; fill(18, 66, 30, 76, WHITE); fill(19, 67, 29, 75, RGBA32(c[0], c[1], c[2], 255)); txt(F_SMALL, 0, 35, 64, WHITE, "C< >  %s", PAINTN[sv.paint]); if (nx < NPAINT) txt(F_SMALL, 2, 300, 64, WHITE, "%d MEDAL POINTS, NEXT PAINT AT %d", pt, PAINT_AT[nx]); else txt(F_SMALL, 2, 300, 64, WHITE, "%d MEDAL POINTS", pt);
    bool ok = !two || joypad_is_connected(JOYPAD_PORT_2); if (two) { fill(100, 84, 220, 100, RGBA32(6, 8, 20, 190)); txt(F_SMALL, 1, 160, 85, ok ? CYAN : RED, ok ? "2 PLAYERS" : "PLUG IN CONTROLLER 2"); }
    if (pr.b) { page = P_TITLE; sel = two ? 2 : 0; } if ((pr.a || pr.start) && ok) { want = W_RACE; return false; }
    if (n != track) { track = n; want = W_LOAD; return false; }
    return true;
}
static bool cups(void) {
    char b[24]; cup = (cup+my+NCUP) % NCUP; fill(24, 22, 296, 218, RGBA32(6, 8, 20, 190)); txt(F_MED, 0, 40, 27, CYAN, "CUPS"); txt(F_SMALL, 2, 280, 27, GREY, "4 TRACKS IN A ROW"); txt(F_SMALL, 2, 280, 40, GREY, "THE CLOCK NEVER RESETS");
    for (int i = 0; i < NCUP; i++) { int y = 60+i*19, m = cup_medal(i, sv.cup[i]); txt(F_SMALL, 0, 40, y, i == cup ? YEL : WHITE, "%s", CUPS[i]); txt(F_SMALL, 2, 280, y, m >= 0 ? MC[m] : GREY, "%s", fmt_time(b, sv.cup[i])); if (m >= 0) txt(F_SMALL, 2, 210, y, MC[m], "%s", MN[m]); }
    for (int i = 0; i < 4; i++) txt(F_SMALL, i & 1 ? 2 : 0, i & 1 ? 280 : 40, 160+(i>>1)*13, GREY, "%s", TRACKS[cup*4+i].name);
    int m = cup_medal(cup, sv.cup[cup]), n = m < 3 ? m+1 : 3; txt(F_SMALL, 0, 40, 196, MC[n], "%s  %s", MN[n], fmt_time(b, cup_ms(cup, n))); txt(F_SMALL, 2, 280, 196, YEL, "A  START");
    if (pr.b) { page = P_TITLE; sel = 1; } if (pr.a || pr.start) { want = W_CUP; return false; }
    return true;
}
static bool options(void) {
    static const char *o[] = {"SCREEN", "MUSIC", "EFFECTS", "GHOSTS", "SHOW FRAME RATE", "BENCHMARK RESULTS"}, *g[] = {"OFF", "MEDAL", "YOUR BEST", "BOTH"}, *r[] = {"OFF", "FPS", "FULL"}; sel = (sel+my+6) % 6;
    if (mx) { if (sel == 0) sv.wide ^= 1; if (sel == 1) sv.music = clampf(sv.music+mx, 0, 10); if (sel == 2) sv.sfx = clampf(sv.sfx+mx, 0, 10); if (sel == 3) sv.ghost = (sv.ghost+mx+4) % 4; if (sel == 4) sv.readout = (sv.readout+mx+3) % 3; snd_music(0); }
    fill(40, 30, 280, 206, RGBA32(6, 8, 20, 190)); txt(F_MED, 1, 160, 36, CYAN, "OPTIONS");
    for (int i = 0; i < 6; i++) { int y = 66+i*21; color_t c = i == sel ? YEL : WHITE; txt(F_SMALL, 0, 56, y, c, "%s", o[i]); if (i == 0) txt(F_SMALL, 2, 264, y, c, sv.wide ? "16:9" : "4:3"); else if (i < 3) txt(F_SMALL, 2, 264, y, c, "%d", i == 1 ? sv.music : sv.sfx); else if (i < 5) txt(F_SMALL, 2, 264, y, c, "%s", i == 3 ? g[sv.ghost & 3] : r[sv.readout % 3]); else txt(F_SMALL, 2, 264, y, c, bench_have ? "A" : "NOT RUN YET"); }
    if (sel == 5 && pr.a && bench_have) page = P_RESULT; else if (pr.b || pr.start) { page = P_TITLE; sel = 3; save_store(); }
    return true;
}
extern bool diag_hide;
static bool each(void) {
    keys(); hud_mode(); int p = page; diag_hide = p == P_OPT || p == P_CUP || p == P_RESULT; bool r = p == P_TITLE ? title() : p == P_TRACK ? tracks() : p == P_OPT ? options() : p == P_CUP ? cups() : false; return r && page != P_RESULT;
}
void menu_run(void) {
    track = sv.track % NTRK;
    for (;;) {
        if (page == P_RESULT) {         // a page of its own, with no world behind it: together they took so long that the music ran dry
            snd_quiet(); snd_music(0); diag_hide = true; gfx_resync();
            while (page == P_RESULT) { gfx_begin(); snd_update(); keys(); diag_gpu(); hud_mode(); bench_page(); gfx_end(); if (pr.b || pr.a || pr.start) page = P_OPT; }
            gfx_resync();
        }
        want = W_NONE; snd_music(0); show_run(track, 120, 1, each);
        if (want == W_BENCH) { bench_run(); page = P_RESULT; }
        if (want == W_RACE) { sv.track = track; save_store(); while ((two ? race_duel(track) : race_play(track)) == R_NEXT) track++; page = P_TRACK; }
        if (want == W_CUP) { tour = (Tour){ true, cup, 0, 0 }; while (race_play(cup*4+tour.leg) == R_NEXT && ++tour.leg < 4) {} tour.on = false; page = P_CUP; }
    }
}
