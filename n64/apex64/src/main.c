#include "game.h"
#include <malloc.h>
#ifdef TEST_SCENE
// Test build: a scene description patched into the ROM (rom:/test.cfg) by tools/shoot.sh picks what to boot into.
int test_auto, test_at = -1, test_osd, test_nohud, test_phase;
void test_overlay(void) {
    static uint32_t l; uint32_t n = TICKS_READ(); static float f; f += (TICKS_DISTANCE(l, n)/(float)TICKS_PER_SECOND-f)*.1f; l = n; static float k, mx; mx = fmaxf(mx, f);
    if (frame_no % 30 == 0) k = f;
    if (test_osd & 1) txt(F_SMALL, ST_CYAN, 0, 90, 236, "%.1f ms t%d s%.0f d%.1f %.0f r%.2f g%d", k*1000, stat_tris, rc[0].p.tp.s, rc[0].p.tp.d, rc[0].p.u*3.6f, rc[0].p.r, rc[0].p.gear);
    if (frame_no % (test_osd & 2 ? 25 : 60) == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("T %d ms=%.1f tri=%d s=%.0f d=%.1f u=%.0f lap=%d off=%d heap=%d/%d | sim %.0f snd %.0f wait %.0f world %.0f hud %.0f end %.0f sky %.0f track %.0f | shadow %.0f cars %.0f fx %.0f us\n", race_ms, k*1000, stat_tris, rc[0].p.tp.s, rc[0].p.tp.d, rc[0].p.u*3.6f, rc[0].lap, rc[0].p.offroad, h.used/1024, h.total/1024, prof_us[0], prof_us[1], prof_us[2], prof_us[3], prof_us[4], prof_us[5], prof_us[6], prof_us[7], prof_us[8], prof_us[9], prof_us[10]); }
    static uint32_t p0[16]; static int tr; tr += stat_tris; if (frame_no == 20) { memcpy(p0, prof_acc, sizeof p0); tr = 0; }
    if (frame_no == 120) { debugf("MEAN s %.0f tri %d", rc[0].p.tp.s, tr/100); for (int i = 0; i < 16; i++) debugf(" %.0f", TICKS_TO_US((uint64_t)(prof_acc[i]-p0[i]))/100.f); debugf("\n"); }
    static int last[MAXRACE]; for (int i = 0; i < nrc; i++) if (rc[i].last != last[i]) { last[i] = rc[i].last; debugf("LAP car%d(%s) lap%d %d.%03d place %d\n", i, CARS[rc[i].car].id, rc[i].lap, last[i]/1000, last[i] % 1000, rc[i].place); }
}
static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL); int mode, track, car, laps, n; float skill; char *q = strchr(b, ':')+1;
    sscanf(q, "%d %d %d %d %d %f %d %d %d %d %d", &mode, &track, &car, &laps, &n, &skill, &test_auto, &test_at, &test_osd, &test_nohud, &test_phase);
    debugf("TEST %s\n", q); if (test_osd & 4) rdpq_debug_start(); if (test_osd & 8) sv.opt_diag = 2; sv.opt_wide = test_osd & 16 ? 1 : 0; if (mode < 0) return;
    if (mode == 5) { diag_bench(); for (;;) diag_results(); }
    RaceSetup s = { .mode = mode == 6 ? MODE_RACE : mode, .players = mode == 6 ? 2 : 1, .paint2 = CARS[(car+1) % NCARS].paint[1], .track = track, .laps = laps, .car = car, .ncars = n, .paint = CARS[car].paint[0], .skill = skill }; for (int i = 0; i < 5; i++) s.rivals[i] = (car+1+i) % NCARS; for (;;) race_run(&s);
}
#endif
int main(void) {
    debug_init_isviewer(); debug_init_usblog(); assert_memory_expanded(); asset_init_compression(2); dfs_init(DFS_DEFAULT_LOCATION);
    joypad_init(); gfx_init(); hud_init(); save_load(); snd_init();
#ifdef TEST_SCENE
    test_run();
#endif
    menu_run();
}
