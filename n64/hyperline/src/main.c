#include "game.h"
#ifdef TEST_SCENE
// Test ROM: tools/shoot.sh patches "mode track seconds osd view" into rom:/test.cfg. mode 0 game, 1 autopilot, 2 benchmark.
static int t_osd; static bool each(void) { extern float diag_place; hud_mode(); if (frame_no % 30 == 0) debugf("AT %.0f tri %d detail %.2f\n", diag_place, stat_tris, detail);
    if (bench == 2) { static uint32_t p[SEC_N]; static int n; if (++n == 60) { char *nm[] = {"sim", "snd", "clear", "sky", "ground", "track", "scene", "car", "hud"}; debugf("SPLIT at %.0f", diag_place); for (int i = 0; i < SEC_N; i++) { debugf(" %s %.2f", nm[i], TICKS_TO_US(sec_us[i]-p[i])/60000.f); p[i] = sec_us[i]; } debugf(" ms\n"); n = 0; } } return true; }
static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL); int m = 0, t = 0, s = 0; sscanf(strchr(b, ':')+1, "%d %d %d %d", &m, &t, &s, &t_osd); if (t_osd & 1) rdpq_debug_start(); if (t_osd & 2) sv.readout = 2;
    if (t_osd & 8) off = OFF_AUTO;
    extern int test_skip, bench_from; test_skip = m == 2 ? 0 : s; bench_from = s; extern bool test_auto; test_auto = t_osd & 16;
    if (m == 1) { bench = t_osd & 4 ? 0 : t_osd & 32 ? 2 : 1; for (;;) show_run(t, 100, 1, each); }
    if (m == 3) for (;;) race_play(t);
    if (m == 2) { bench_run(); for (;;) { gfx_begin(); hud_mode(); bench_page(); gfx_end(); } }
}
#endif
int main(void) {
    debug_init_isviewer(); debug_init_usblog(); dfs_init(DFS_DEFAULT_LOCATION); joypad_init(); timer_init(); gfx_init(); save_load(); snd_init(); car_init();
#ifdef TEST_SCENE
    test_run();
#endif
    menu_run();
}
