// Boot, pads, and the scenes tools/shoot.sh can start a test build in.
#include "game.h"
#include <malloc.h>
Pad pad[4], any; static float rum[4]; static bool ron[4];
void rumble(int p, float t) { if (sv.rumble && p >= 0 && p < 4 && t > rum[p]) rum[p] = t; }
void input_update(void) {
    joypad_poll(); static float last_x[4], last_y[4]; static uint32_t rt; uint32_t now = TICKS_READ(); float dt = CLAMPF(TICKS_DISTANCE(rt, now)/(float)TICKS_PER_SECOND, 0.f, .1f); rt = now; memset(&any, 0, sizeof any);
    for (int i = 0; i < 4; i++) {
        Pad *p = &pad[i]; static float reach[4] = {62, 62, 62, 62}; memset(p, 0, sizeof *p); p->on = joypad_is_connected(i); if (rum[i] > 0) rum[i] -= dt; bool on = rum[i] > 0; if (on != ron[i]) { ron[i] = on; if (joypad_get_rumble_supported(i)) joypad_set_rumble_active(i, on); } if (!p->on) { last_x[i] = last_y[i] = 0; continue; }
        joypad_inputs_t j = joypad_get_inputs(i); joypad_buttons_t d = joypad_get_buttons_pressed(i), h = j.btn; float x = j.stick_x, y = -j.stick_y, l = sqrtf(x*x+y*y); if (l > reach[i]) reach[i] = fminf(l, 84);      // learns how far a worn stick goes
        if (l < 9) x = y = 0; else { float k = fminf(1, (l-9)/(reach[i]*.82f-9))/l; x *= k; y *= k; } if (h.d_left || h.d_right || h.d_up || h.d_down) { x = h.d_right-h.d_left; y = h.d_down-h.d_up; if (x && y) { x *= .707f; y *= .707f; } }
        p->x = x; p->y = y; p->a = d.a; p->b = d.b; p->bh = h.b; p->c = d.c_left | d.c_right | d.c_up | d.c_down; p->start = d.start; p->dash = d.z | d.r; p->l = d.l; p->swap = p->c | d.l; p->lf = x < -.55f && last_x[i] >= -.55f; p->rt = x > .55f && last_x[i] <= .55f; p->up = y < -.55f && last_y[i] >= -.55f; p->dn = y > .55f && last_y[i] <= .55f; last_x[i] = x; last_y[i] = y;
        any.a |= p->a; any.b |= p->b; any.c |= p->c; any.start |= p->start; any.dash |= p->dash; any.lf |= p->lf; any.rt |= p->rt; any.up |= p->up; any.dn |= p->dn;
    }
}
#ifdef TEST_SCENE
// rom:/test.cfg is patched by tools/shoot.sh:  mode level chefs seconds flags [seed]
// mode: boot, play (CPU chefs, after so many seconds skipped), still, solo, over (the end of a round), bench, loop, menu N.   flags: 1 fps, 2 full readout, 4 validator, 8 4:3, 16 30 fps, 32 crash, 64 everything unlocked with stars, 128 set a fire, 256 pads 1.. steer instead of the CPU, 512 the room drawn the old way, 2048 the RDP is stopped after 120 pictures, 4096 a check fails then, 8192 as if the last benchmark had stopped, 16384 check the kept depth, 1024 time stands still
extern int snd_dry, test_stop, test_z; static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL), *q = strchr(b, ':')+1; char mode[16] = ""; int lv = 0, nc = 4, fl = 0, seed = 1; float skip = 0; sscanf(q, "%15s %d %d %f %d %d", mode, &lv, &nc, &skip, &fl, &seed); debugf("TEST %s\n", q);
    test_stop = fl & 2048 ? 120 : fl & 4096 ? -120 : 0; if (fl & 4) rdpq_debug_start(); if (fl & 1) sv.diag = 1; if (fl & 2) sv.diag = 2; if (fl & 8) sv.wide = 0; if (fl & 16) sv.cap30 = 1; if (fl & 64) { sv.unlock = 1; for (int i = 0; i < 12; i++) { sv.star[i] = i < 9 ? 1+(i*7+2) % 3 : 0; sv.best[i] = i < 9 ? 300+i*57 : 0; } } test_z = fl & 16384; if (fl & 8192) SV_BENCH = 13; if (!strcmp(mode, "boot")) return; if (!strcmp(mode, "bench")) { extern float bench_len; bench_len = skip > 0 ? skip : 2; extern int bench_from; bench_from = lv; diag_bench(); diag_results(); return; }
    if (!strcmp(mode, "loop")) for (int n = 1;; n++) { su = (Setup){ .level = rand() % nlevel, .pad = {-1, -1, -1, -1}, .who = {0, 1, 2, 3} }; su.nch = LV(su.level)->versus ? 4 : 2+rand() % 3; game_begin(); gm.count = 0; snd_music(rand() % MUS_N, rand() & 1); diag_reset(); for (int f = 0, m = 2+rand() % 8; f < m; f++) { gfx_begin(RGBA32(0, 0, 0, 0)); input_update(); for (int k = 0; k < 3; k++) snd_play(rand() % S_N, .8f); game_step(1/60.f, true); snd_update(); gfx_camera(); draw_kitchen(); hud_game(); gfx_end(); } snd_stop_all(); if (n % 50 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("LOOP %d heap=%d\n", n, h.used); } }
    su = (Setup){ .level = lv, .nch = nc, .pad = {-1, -1, -1, -1}, .who = {0, 2, 4, 6} }; if (fl & 256) for (int i = 0; i < 4; i++) su.pad[i] = i; if (!strcmp(mode, "solo")) { su.solo = true; su.pad[0] = su.pad[1] = 0; su.nch = 2; }
    if (!strcmp(mode, "run")) { game_run(); return; } game_begin(); gm.count = 0; sim_start(LV(lv), su.nch, seed*7919); srand(seed); draw_reset(); for (int f = 0; f < skip*60 && w.left > 1; f++) { Input in[MAXCH]; for (int k = 0; k < su.nch; k++) bot_think(k, &in[k], .8f); sim_step(in); } if (!strcmp(mode, "over")) w.left = .5f; if (fl & 128) for (int i = 0, n = 0; i < w.nst && n < 2; i++) if (w.st[i].type == T_STOVE || w.st[i].type == T_FRYER) { w.st[i].fire = 1; n++; }
    if (fl & 512) diag.off |= DG_OLD; diag_reset(); frame_dt(); int f = 0; uint32_t t0 = TICKS_READ(); snd_music(MUS_DINER+w.lv->theme, false); draw_reset();
    for (;;) {
        gfx_begin(RGBA32(0, 0, 0, 0)); prof_t = TICKS_READ(); if (!(fl & 1024)) { draw_room(); PROF(PR_ROOM); } float dt = frame_dt(); input_update(); f++; game_step(fl & 1024 ? 0 : dt, strcmp(mode, "still")); PROF(PR_SIM); snd_update(); PROF(PR_SND); draw_kitchen(); hud_game(); PROF(PR_HUD); gfx_end(); if ((fl & 32) && f == 60) ((void (*)(void))0)(); if (gm.over > 2) { su.demo = false; extern int results(void); results(); return; }
        if (f % 120 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("T %.1f ms=%.1f score=%d served=%d lost=%d left=%.0f heap=%d/%d dry=%d\n", gm.clock, TICKS_TO_MS(TICKS_SINCE(t0))/120.f, w.tm[0].score, w.tm[0].served, w.tm[0].lost, w.left, h.used/1024, h.total/1024, snd_dry); t0 = TICKS_READ(); }
    }
}
#endif
int main(void) {
#ifndef TEST_SCENE
    C1_WRITE_FCR31(C1_FCR31() & ~(C1_ENABLE_DIV_BY_0 | C1_ENABLE_OVERFLOW | C1_ENABLE_INVALID_OP));        // a player's game goes on after a stray division by zero; the test build stops, so that it gets found
#endif
    assert_memory_expanded(); debug_init_isviewer(); asset_init_compression(2); dfs_init(DFS_DEFAULT_LOCATION); joypad_init(); save_load(); gfx_init(); crash_init(); hud_init(); snd_init(); draw_init(); srand(TICKS_READ());
#ifdef TEST_SCENE
    test_run();
#endif
    for (;;) menu_main();
}
