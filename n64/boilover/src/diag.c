// Frame timing, the on-screen readout and the benchmark. Built into every ROM so numbers can come from a real console.
#include "game.h"
#include <malloc.h>
Diag diag; uint32_t prof_t, prof_acc[16];
typedef struct { int n, slow; float ms, worst, cpu, gpu, pipe, busy, sec[16]; } Stat;    // milliseconds per frame
static struct { int n, slow; float t, worst, wait; uint32_t gpu, pipe, busy, gn; uint32_t prof[16]; } acc;
static Stat now; static uint32_t t_prev, t_before; float test_ms;

// Written from the end-of-frame interrupt: integers only.
static volatile uint32_t g_gpu, g_pipe, g_busy, g_n, beg[8], g_w, g_r, g_last, l_pipe, l_busy;
static void frame_done(void *surf) {
    uint32_t t = TICKS_READ(), b = beg[g_r++ & 7]; if (TICKS_DISTANCE(b, g_last) > 0) b = g_last;    // it could not start before the previous frame ended
    g_gpu += TICKS_DISTANCE(b, t); g_last = t; g_n++; uint32_t p = *DP_PIPE_BUSY, c = *DP_BUSY; g_pipe += (p-l_pipe) & 0xFFFFFF; g_busy += (c-l_busy) & 0xFFFFFF; l_pipe = p; l_busy = c; display_show(surf);
}
static void clear(void) { memset(&acc, 0, sizeof acc); disable_interrupts(); acc.gpu = g_gpu; acc.pipe = g_pipe; acc.busy = g_busy; acc.gn = g_n; enable_interrupts(); memcpy(acc.prof, prof_acc, sizeof acc.prof); }
static Stat stat(void) {
    Stat s = {0}; if (!acc.n) return s; disable_interrupts(); uint32_t a = g_gpu-acc.gpu, b = g_pipe-acc.pipe, c = g_busy-acc.busy, n = g_n-acc.gn; enable_interrupts(); if (!n) n = 1;
    s.n = acc.n; s.slow = acc.slow; s.worst = acc.worst; s.ms = acc.t/acc.n; s.cpu = (acc.t-acc.wait)/acc.n; s.gpu = TICKS_TO_US((uint64_t)a)/1000.f/n; s.pipe = b/62500.f/n; s.busy = c/62500.f/n; for (int i = 0; i < 16; i++) s.sec[i] = TICKS_TO_US((uint64_t)(prof_acc[i]-acc.prof[i]))/1000.f/acc.n; return s;
}
void diag_reset(void) { clear(); t_prev = 0; }                 // after a load, which is not a slow frame
void diag_mark(void) { clear(); }
void diag_wait(void) { t_before = TICKS_READ(); }
void diag_begin(void) {
    uint32_t t = TICKS_READ(); beg[g_w++ & 7] = t;
    if (t_prev) { float ms = TICKS_DISTANCE(t_prev, t)*1000.f/TICKS_PER_SECOND; acc.n++; acc.t += ms; acc.wait += TICKS_DISTANCE(t_before, t)*1000.f/TICKS_PER_SECOND; acc.worst = fmaxf(acc.worst, ms); if (ms > 25) acc.slow++; }
    t_prev = t; if (acc.t > 1000 && !diag.run) { now = stat(); clear(); }
}
void diag_overlay(void) {
    if (diag.run) { hud_2d(); fill(0, 210, SCRW, SCRH, RGBA32(0, 0, 0, 255)); hud_2d(); txt(F_SMALL, COL_CYAN, 1, 160, 223, "BENCHMARK %d/%d   %s   B STOP", diag.run, diag.total, diag.label); }
    else if (sv.diag && now.n) {
        const Stat *s = &now; hud_2d(); float fps = 1000/fmaxf(1, s->ms); color_t st = fps > 50 ? COL_GREEN : fps > 20 ? COL_YEL : COL_RED;
        if (sv.diag == 1) { fill(SAFEX, SAFEY+52, SAFEX+54, SAFEY+65, RGBA32(0, 0, 0, 255)); txt(F_SMALL, st, 0, SAFEX+4, SAFEY+62, "%.1f FPS", fps); }
        else {
            heap_stats_t h; sys_get_heap_stats(&h); int y = SAFEY+63; fill(SAFEX, SAFEY+52, SAFEX+118, SAFEY+144, RGBA32(0, 0, 0, 255));
#define ROW(c, ...) txt(F_SMALL, c, 0, SAFEX+4, y, __VA_ARGS__), y += 11
            ROW(st, "%.1f FPS  MAX %.0f MS", fps, s->worst); ROW(COL_WHITE, "CPU %.1f  GPU %.1f", s->cpu, s->gpu); ROW(COL_WHITE, "RDP %.1f / %.1f", s->pipe, s->busy); ROW(COL_GREY, "SIM %.1f  SND %.1f", s->sec[PR_SIM], s->sec[PR_SND]); ROW(COL_GREY, "ROOM %.1f  ITEMS %.1f", s->sec[PR_ROOM], s->sec[PR_ITEMS]); ROW(COL_GREY, "CHEFS %.1f  FX %.1f", s->sec[PR_CHEFS], s->sec[PR_FX]); ROW(COL_GREY, "HUD %.1f  B%d", s->sec[PR_HUD], BUILD); ROW(COL_GREY, "RAM %d/%dK", h.used/1024, h.total/1024);
        }
    } hud_flush();
}
void diag_detach(void) { rdpq_detach_cb(frame_done, (void *)rdpq_get_attached()); }

// ------------------------------------------------------------------ benchmark
// One kitchen of each kind with four chefs at work, then the busiest again with one thing left out at a time: the row that gains most is what is slow.
static const struct { const char *name; int lv, off; } RUN[] = { {"DINER", 1, 0}, {"SHIP", 3, 0}, {"STREET", 5, 0}, {"ICE", 7, 0}, {"LAVA", 10, 0}, {"SPACE", 11, 0}, {"NO CHEFS", 10, DG_CHEFS}, {"NO FOOD", 10, DG_ITEMS}, {"NO EFFECTS", 10, DG_FX}, {"NO HUD", 10, DG_HUD}, {"NO SOUND", 10, DG_SOUND}, {"NO ROOM", 10, DG_ROOM}, {"ROOM THE OLD WAY", 10, DG_OLD}, {"TIMED APART", 10, DG_SPLIT} };
#define NRUN ARRAY_LEN(RUN)
float bench_len = 6.5f; int bench_from; static Stat res[NRUN]; static bool have; bool diag_have(void) { return have; } void diag_store(void) { res[diag.run-1] = stat(); }
void diag_bench(void) {
    memset(res, 0, sizeof res); diag.total = NRUN; bool stop = false; Setup keep = su; su = (Setup){ .nch = 4, .pad = {-1, -1, -1, -1}, .who = {0, 2, 4, 6} };
    for (int i = bench_from; i < NRUN && !stop; i++) {
        SV_BENCH = diag.run = i+1; diag.off = 0; diag.label = RUN[i].name; save_write();
        su.level = RUN[i].lv; game_begin(); gm.count = 0; srand(7); w.rng = 12345; diag.run = i+1; diag.off = 0; diag.label = RUN[i].name; for (int f = 0; f < 60*26; f++) { Input in[MAXCH]; for (int k = 0; k < 4; k++) bot_think(k, &in[k], .8f); sim_step(in); if (f % 60 == 0) snd_update(); }      // straight to where the kitchen is busy
        draw_reset(); diag.off = RUN[i].off; snd_music(diag.off & DG_SOUND ? MUS_NONE : MUS_DINER+w.lv->theme, false); frame_dt(); float t = 0; bool go = false; diag_reset();
        while (t < bench_len && !stop) { gfx_begin(RGBA32(0, 0, 0, diag.off & DG_ROOM ? 255 : 0)); prof_t = TICKS_READ(); draw_room(); PROF(PR_ROOM); float dt = frame_dt(); t += dt; if (t > .8f && !go) { go = true; diag_mark(); } input_update(); if (any.b) stop = true; game_step(dt, true); PROF(PR_SIM); snd_update(); PROF(PR_SND); draw_kitchen(); if (!(diag.off & DG_HUD)) hud_game(); gfx_end(); PROF(PR_HUD); }
        diag_store(); if (!stop) have = true; const Stat *r = &res[i]; debugf("BENCH build=%d %-14s n=%d ms=%.1f max=%.1f slow=%d cpu=%.1f gpu=%.1f pipe=%.1f | sim=%.1f snd=%.1f room=%.1f items=%.1f chefs=%.1f fx=%.1f hud=%.1f\n", BUILD, RUN[i].name, r->n, r->ms, r->worst, r->slow, r->cpu, r->gpu, r->pipe, r->sec[0], r->sec[1], r->sec[2], r->sec[3], r->sec[4], r->sec[5], r->sec[6]);
    } SV_BENCH = 0; save_write(); diag.run = diag.off = 0; su = keep; snd_stop_all(); diag_reset();
}
const char *diag_stopped(void) { return SV_BENCH && SV_BENCH <= NRUN ? RUN[SV_BENCH-1].name : NULL; }
void diag_page(void (*line)(const char *f, ...)) {
    if (!diag.run) { line("NOT IN THE BENCHMARK"); return; } line("BENCHMARK ROW %d: %s", diag.run, RUN[diag.run-1].name); line("DONE SO FAR: FPS, RDP MS"); char b[48]; int l = 0;
    for (int i = 0, k = 0; i < diag.run-1; i++) { if (!res[i].n) continue; l += snprintf(b+l, sizeof b-l, "%-7.7s%5.1f%5.1f ", RUN[i].name, 1000/res[i].ms, res[i].pipe); if (++k % 2 == 0) { line("%s", b); l = 0; } } if (l) line("%s", b);
}
static const char *diag_system(void) { static char b[64]; int tv = get_tv_type(); sprintf(b, "V%d  %d MB  %s  %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL", sv.wide ? "16:9" : "4:3"); return b; }
void diag_results(void) {
    static const char *col[] = {"FPS", "MAX", "CPU", "GPU", "RDP", "USE"}; static const int cx[] = {149, 181, 211, 241, 271, 297}; frame_dt();
    for (;;) {
        gfx_begin(RGBA32(20, 14, 26, 255)); input_update(); hud_2d(); txt(F_MED, COL_WHITE, 0, SAFEX+2, 31, "BENCHMARK"); txt(F_SMALL, COL_GREY, 2, 298, 29, "%s", diag_system()); for (int k = 0; k < 6; k++) txt(F_SMALL, COL_CYAN, 2, cx[k], 42, "%s", col[k]);
        for (int i = 0; i < NRUN; i++) { const Stat *s = &res[i]; float y = 53+i*10.4f+(i > 5 ? 2 : 0); txt(F_SMALL, COL_WHITE, 0, SAFEX+2, y, "%s", RUN[i].name); if (!s->n) { txt(F_SMALL, COL_GREY, 2, cx[0], y, "-"); continue; } float f = 1000/s->ms, v[] = {f, s->worst, s->cpu, s->gpu, s->pipe, s->busy}; for (int k = 0; k < 6; k++) txt(F_SMALL, k ? COL_WHITE : f > 50 ? COL_GREEN : f > 28.5f ? COL_YEL : COL_RED, 2, cx[k], y, k == 1 ? "%.0f" : "%.1f", v[k]); }
        const float *c = res[NRUN-1].sec; if (res[NRUN-1].n) txt(F_SMALL, COL_GREY, 1, 160, 213, "SIM %.1f  SND %.1f  ROOM %.1f  FOOD %.1f", c[0], c[1], c[2], c[3]); txt(F_SMALL, COL_GREY, 1, 160, 223, "CHEF %.1f  FX %.1f  HUD %.1f   B BACK", c[4], c[5], c[6]); snd_update(); gfx_end(); if (any.b || any.start) return;
    }
}
