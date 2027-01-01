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
    if (t_prev) { float ms = TICKS_DISTANCE(t_prev, t)*1000.f/TICKS_PER_SECOND; acc.n++; acc.t += ms; acc.wait += TICKS_DISTANCE(t_before, t)*1000.f/TICKS_PER_SECOND; acc.worst = fmaxf(acc.worst, ms); if (ms > 40) acc.slow++; }
    t_prev = t; if (acc.t > 1000 && !diag.run) { now = stat(); clear(); }
}
void diag_overlay(void) {
    if (diag.run) { hud_2d(); fill(0, 210, SCRW, SCRH, RGBA32(0, 0, 0, 255)); txt(F_SMALL, COL_CYAN, 1, 160, 223, "BENCHMARK %d/%d   %s   B STOP", diag.run, diag.total, diag.label); }
    else if (sv.diag && now.n) {
        const Stat *s = &now; hud_2d(); float fps = 1000/fmaxf(1, s->ms); color_t st = fps > 28.5f ? COL_GREEN : fps > 20 ? COL_YEL : COL_RED;
        if (sv.diag == 1) { fill(SAFEX, SAFEY, SAFEX+54, SAFEY+13, RGBA32(0, 0, 0, 255)); txt(F_SMALL, st, 0, SAFEX+4, SAFEY+10, "%.1f FPS", fps); }
        else {
            heap_stats_t h; sys_get_heap_stats(&h); int y = SAFEY+11; fill(SAFEX, SAFEY, SAFEX+118, SAFEY+102, RGBA32(0, 0, 0, 255));
#define ROW(c, ...) txt(F_SMALL, c, 0, SAFEX+4, y, __VA_ARGS__), y += 11
            ROW(st, "%.1f FPS  MAX %.0f MS", fps, s->worst); ROW(COL_WHITE, "CPU %.1f  GPU %.1f", s->cpu, s->gpu); ROW(COL_WHITE, "RDP %.1f / %.1f", s->pipe, s->busy); ROW(COL_GREY, "SIM %.1f  SND %.1f", s->sec[PR_SIM], s->sec[PR_SND]); ROW(COL_GREY, "GUN %.1f  DEAD %.1f", s->sec[PR_GUN], s->sec[PR_ZOMBIE]); ROW(COL_GREY, "MAP %.1f  SKY %.1f", s->sec[PR_WORLD], s->sec[PR_SKY]); ROW(COL_GREY, "FX %.1f  HUD %.1f", s->sec[PR_FX], s->sec[PR_HUD]);
            ROW(COL_GREY, "TRI %d  Z %d  %s", stat_tris, stat_zdraw, lv->cell[pl.cell].name); ROW(COL_GREY, "RAM %d/%dK  B%d", h.used/1024, h.total/1024, BUILD);
        }
    } hud_flush();
}
void diag_detach(void) { rdpq_detach_cb(frame_done, (void *)rdpq_get_attached()); }

// ------------------------------------------------------------------ benchmark
// The areas as shipped, then the platform again with one thing switched off at a time: the row that gains most is what is slow.
static const struct { const char *name; vec3 at; float yaw; int off, nz; } RUN[] = {
    {"HALL", {{8, 0, 9.6f}}, 3.1f, 0, 8}, {"PLATFORM", {{16, 0, 17.2f}}, 1.6f, 0, 8}, {"ENGINE SHED", {{37, 0, 21}}, 1.9f, 0, 8}, {"YARD", {{46, 0, -3}}, 2, 0, 8}, {"CROWD OF 20", {{16, 0, 17.2f}}, 1.6f, 0, 20},
    {"NO ZOMBIES", {{16, 0, 17.2f}}, 1.6f, DG_ZOMBIES, 8}, {"NO GUN", {{16, 0, 17.2f}}, 1.6f, DG_GUN, 8}, {"NO EFFECTS", {{16, 0, 17.2f}}, 1.6f, DG_FX, 8}, {"NO HUD", {{16, 0, 17.2f}}, 1.6f, DG_HUD, 8}, {"NO SOUND", {{16, 0, 17.2f}}, 1.6f, DG_SOUND, 8}, {"NO SCENERY", {{16, 0, 17.2f}}, 1.6f, DG_WORLD, 8}, {"SMALL PICTURE", {{16, 0, 17.2f}}, 1.6f, DG_SMALL, 8}, {"ANTIALIASING", {{16, 0, 17.2f}}, 1.6f, DG_AA, 8}, {"TIMED APART", {{16, 0, 17.2f}}, 1.6f, DG_SPLIT, 8},
};
#define NRUN ARRAY_LEN(RUN)
float bench_len = 6.5f;
static Stat res[NRUN]; static bool have; bool diag_have(void) { return have; }
void diag_store(void) { res[diag.run-1] = stat(); }
void diag_bench(void) {
    memset(res, 0, sizeof res); diag.total = NRUN; bool stop = false;
    for (int i = 0; i < NRUN && !stop; i++) {
        srand(7); game_start(); gm.power = true; gm.round = 7; for (int k = 0; k < NDOOR; k++) { door_open[k] = 1; door_bought[k] = 1; } for (int k = 0; k < NWIN; k++) gm.planks[k] = 3; snd_music(RUN[i].off & DG_SOUND ? MUS_NONE : MUS_AMB);
        diag.run = i+1; diag.off = RUN[i].off; diag.label = RUN[i].name; vec3 at = RUN[i].at; at.y = fmaxf(0, floor_at(at.x, .5f, at.z)); pl.pos = at; pl.yaw = RUN[i].yaw; weapon_give(G_HALBERD); flow_update(pl.pos, true); int c0 = cell_at(at);
        // stand the crowd round the player, mostly in front
        for (int k = 0; k < RUN[i].nz; k++) { Zombie *z = zombie_spawn(ZK_WALKER, 1e9f, 1.2f); if (!z) continue; for (int q = 0; q < 40; q++) { float a = RUN[i].yaw+srand1()*(q < 25 ? .7f : 3.1f), r = 3+frand()*9; vec3 p = V3(at.x+fm_sinf(a)*r, at.y, at.z+fm_cosf(a)*r); int n = node_at(p); if (n < 0 || node[n].cell != c0) continue; z->pos = V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); break; } z->state = ZS_WALK; z->think_t = 0; }
        frame_dt(); float t = 0; bool go = false; diag_reset();
        while (t < bench_len && !stop) {
            gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); t += dt; if (t > .8f && !go) { go = true; diag_mark(); } input_update(dt); if (in.b) stop = true; memset(&in, 0, sizeof in); in.fire = fmodf(t, 1.4f) < .5f && !(diag.off & DG_GUN); wp.slot[wp.cur].mag = 20;
            game_update(dt); pl.pos = at; pl.vel = V3(0, 0, 0); pl.pitch = 0; pl.yaw = RUN[i].yaw+fm_sinf(t*.95f)*.8f; cam.yaw = pl.yaw; cam.pitch = pl.pitch; PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); if (diag.off & DG_HUD) PROF(PR_HUD); gfx_end();
        } diag_store(); if (!stop) have = true; const Stat *r = &res[i]; debugf("BENCH build=%d %-16s n=%d ms=%.1f max=%.1f slow=%d cpu=%.1f gpu=%.1f | sim=%.1f snd=%.1f gun=%.1f dead=%.1f map=%.1f sky=%.1f fx=%.1f hud=%.1f tris=%d\n", BUILD, RUN[i].name, r->n, r->ms, r->worst, r->slow, r->cpu, r->gpu, r->sec[0], r->sec[1], r->sec[PR_GUN], r->sec[PR_ZOMBIE], r->sec[PR_WORLD], r->sec[PR_SKY], r->sec[PR_FX], r->sec[PR_HUD], stat_tris);
    } diag.run = diag.off = 0; snd_stop_all(); diag_reset();
}
const char *diag_system(void) { static char b[64]; int tv = get_tv_type(); sprintf(b, "V%d  %d MB  %s  %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL", sv.wide ? "16:9" : "4:3"); return b; }
void diag_results(void) {
    static const char *col[] = {"FPS", "MAX", "CPU", "GPU", "RDP", "USE"}; static const int cx[] = {149, 181, 211, 241, 271, 299};
    for (;;) {
        gfx_begin(); input_update(frame_dt()); hud_2d(); fill(0, 0, SCRW, SCRH, RGBA32(12, 12, 18, 255)); txt(F_MED, COL_WHITE, 0, SAFEX+2, 30, "BENCHMARK"); txt(F_SMALL, COL_GREY, 2, 298, 29, "%s", diag_system()); for (int k = 0; k < 6; k++) txt(F_SMALL, COL_CYAN, 2, cx[k], 41, "%s", col[k]);
        for (int i = 0; i < NRUN; i++) {
            const Stat *s = &res[i]; float y = 52+i*10.5f+(i > 4 ? 2 : 0); txt(F_SMALL, COL_WHITE, 0, SAFEX+2, y, "%s", RUN[i].name); if (!s->n) { txt(F_SMALL, COL_GREY, 2, cx[0], y, "-"); continue; } float f = 1000/s->ms, v[] = {f, s->worst, s->cpu, s->gpu, s->pipe, s->busy};
            for (int k = 0; k < 6; k++) txt(F_SMALL, k ? COL_WHITE : f > 28.5f ? COL_GREEN : f > 20 ? COL_YEL : COL_RED, 2, cx[k], y, k == 1 ? "%.0f" : "%.1f", v[k]);
        }
        const float *c = res[NRUN-1].sec; if (res[NRUN-1].n) { txt(F_SMALL, COL_GREY, 0, SAFEX+2, 201, "SIM %.1f  SOUND %.1f  GUN %.1f  DEAD %.1f", c[PR_SIM], c[PR_SND], c[PR_GUN], c[PR_ZOMBIE]); txt(F_SMALL, COL_GREY, 0, SAFEX+2, 211, "MAP %.1f  SKY %.1f  FX %.1f  HUD %.1f", c[PR_WORLD], c[PR_SKY], c[PR_FX], c[PR_HUD]); }
        txt(F_SMALL, COL_YEL, 1, 160, 223, "PHOTOGRAPH THIS PAGE   B BACK"); snd_update(); gfx_end(); if (in.b || in.start_p) return;
    }
}
