#include "game.h"
int dbg_n, dbg_sw;
#ifdef TEST_SCENE
// Test ROM: tools/shoot.sh patches "mode track seconds osd view" into rom:/test.cfg. mode 0 game, 1 autopilot, 2 benchmark.
static int t_osd; static bool each(void) { extern float diag_last; if (diag_last > 11.5f) debugf("SLOW %.1f at %.0f tri %d items %d sw %d view %.2f\n", diag_last, ({ extern float diag_place; diag_place; }), stat_tris, dbg_n, dbg_sw, detail); extern float diag_place; hud_mode(); if (frame_no % 30 == 0) debugf("AT %.0f tri %d detail %.2f items %d switches %d\n", diag_place, stat_tris, detail, dbg_n, dbg_sw);
    if (bench == 2) { static uint32_t p[SEC_N]; static int n; if (++n == 60) { char *nm[] = {"sim", "snd", "clear", "sky", "ground", "track", "scene", "car", "hud"}; debugf("SPLIT at %.0f", diag_place); for (int i = 0; i < SEC_N; i++) { debugf(" %s %.2f", nm[i], TICKS_TO_US(sec_us[i]-p[i])/60000.f); p[i] = sec_us[i]; } debugf(" ms\n"); n = 0; } } return true; }
static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL); int m = 0, t = 0, s = 0; sscanf(strchr(b, ':')+1, "%d %d %d %d", &m, &t, &s, &t_osd); if (t_osd & 1) rdpq_debug_start(); if (t_osd & 2) sv.readout = 2; if (t_osd & 128) sv.side = 1; test_low = t_osd & 256; if (t_osd & 512) test_slow = 1.65f;
    if (t_osd & 8) off = OFF_AUTO;
    extern int test_skip, bench_from; test_skip = m == 2 ? 0 : s; bench_from = s; extern bool test_auto; test_auto = t_osd & 16;
    if (m == 1) { bench = t_osd & 4 ? 0 : t_osd & 32 ? 2 : 1; for (;;) show_run(t, 100, 1, each); }
    if (m == 4) {           // draw every place twice, without and with the depth buffer, and count the pixels that differ. t: first track, s: how many
        extern void test_place(int track, int steps, bool first); static uint16_t one[SCRW*SCRH];
        for (int k = t; k < t+s && k < NTRK; k++) { int sum = 0, top = 0, at = 0, cnt = 0; for (int n = 0; ; n += 24) {
            extern bool test_end; int bad = 0; for (int z = 0; z < 2; z++) { zworld = z; gfx_begin(); test_place(k, z ? 0 : n ? 24 : 1, !n && !z); surface_t *fb = (surface_t *)rdpq_get_attached(); gfx_end(); rspq_wait(); uint16_t *px = fb->buffer; data_cache_hit_invalidate(px, SCRW*SCRH*2);
                if (!z) memcpy(one, px, sizeof one); else for (int i = 0; i < SCRW*SCRH; i++) { int a = one[i], b = px[i]; bad += abs((a>>11)-(b>>11))+abs((a>>6 & 31)-(b>>6 & 31))+abs((a>>1 & 31)-(b>>1 & 31)) > 8; } }
            sum += bad; cnt++; if (bad > top) { top = bad; at = n; } if (bad > 700) debugf("DIFF %s step %d: %d\n", TRACKS[k].name, n, bad); if (test_end) break; }
            debugf("SUM %s mean %d worst %d at step %d\n", TRACKS[k].name, sum/cnt, top, at); }
        debugf("END\n"); for (;;) {}
    }
    if (m == 6) {           // every autopilot lap with the console's own arithmetic
        for (int k = 0; k < NTRK; k++) { track_build(k); Car c; car_reset(&c); while (!c.done && !c.lost && c.steps < 4000) { Input in = car_auto(&c, &LINES[k]); car_step(&c, &in); } debugf("LAP %-14s %s %.2f author %.2f\n", TRACKS[k].name, c.done ? "ok" : "FELL", c.done ? c.fin : car_s(&c), AUTHOR_CS[k]/100.f); }
        debugf("END\n"); for (;;) {}
    }
    if (m == 5) { extern void test_place(int, int, bool); zworld = t_osd & 64; for (int n = 0;; n++) { gfx_begin(); test_place(t, n ? 0 : s, !n); gfx_end(); } }       // stand still at step s
    if (m == 7) { extern bool test_a; test_a = test_auto = true; tour = (Tour){ true, t, 0, 0 }; do test_skip = s; while (race_play(t*4+tour.leg) == R_NEXT && ++tour.leg < 4); debugf("CUP %s %d ms, saved %d, points %d\n", CUPS[t], tour.ms, (int)sv.cup[t], points()); tour.on = false; menu_run(); }      // a whole cup by autopilot
    if (m == 8) { extern int test_fall; test_fall = s; test_skip = 0; test_auto = true; for (;;) race_duel(t); }      // two autopilots; the second falls off at step s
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
