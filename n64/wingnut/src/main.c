#include "game.h"
int test_skip;
#ifdef TEST_SCENE
// Test ROM: tools/shoot.sh patches "mode track skip osd players" into rom:/test.cfg.
extern int cnt[8]; static int osd; static bool each(void) { if (frame_no % 30 == 0) debugf("AT %.0f tri %d detail %.2f gpu %.1f\n", diag_place, stat_tris, detail, diag_last); { static int n; if (++n == 60) { debugf("TRI/FRAME"); for (int i = 0; i < 8; i++) { debugf(" %s %d", (char *[]){"road", "verge", "wall", "cliff", "solid", "props", "near", "models"}[i], cnt[i]/60); cnt[i] = 0; } debugf("\n"); n = 0; } } return true; }
static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL); int m = 0, t = 0, s = 0, n = 1, to = 99; sscanf(strchr(b, ':')+1, "%d %d %d %d %d %d", &m, &t, &s, &osd, &n, &to); if (osd & 1) rdpq_debug_start(); if (osd & 2) sv.readout = 2; sv.side = !!(osd & 128); if (osd & 64) sv.wide = 0; if (osd & 8) off = OFF_AUTO; if (osd & 256) { off = OFF_AUTO; detail = 0; } test_auto = osd & 16; sv.players = n;
    extern int bench_from, bench_to; extern float bench_secs; extern bool grand_prix(int, int);
    if (m == 1) { bench = osd & 32 ? 2 : osd & 4 ? 0 : 1; for (;;) demo(t, 100, 1, n, each); }
    if (m == 2) { bench_from = s; bench_to = to; if (t) bench_secs = t; bench_run(); debugf("END\n"); for (;;) { gfx_begin(); hud_mode(); bench_page(); gfx_end(); } }
    if (m == 3) { test_skip = s; Setup q = { .mode = t >= 100 ? M_BATTLE : M_RACE, .track = t % 100, .laps = 3, .cls = 1, .nhum = n, .n = NKART }; for (int i = 0; i < NKART; i++) q.e[i] = (Entry){ (i+3) % NDRV, (i+4) % NBODY, i >= NKART-n }; for (;;) play(&q); }
    if (m == 4) { test_skip = s; grand_prix(t, n); debugf("CUP DONE\n"); }
}
#endif
int main(void) {
    debug_init_emulog(); crash_init(); dfs_init(DFS_DEFAULT_LOCATION); joypad_init(); timer_init(); save_load(); gfx_init(); snd_init(); model_init();
#ifdef TEST_SCENE
    test_run();
#endif
    menu_run();
}
