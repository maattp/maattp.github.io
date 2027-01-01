// Frame timing, the on-screen readout and the benchmark. Built into every ROM so numbers can come from a real console.
#include "game.h"
#include <malloc.h>
Diag diag; uint32_t prof_t, prof_acc[16]; float prof_us[16];

typedef struct { int n, slow; float ms, worst, cpu, gpu, pipe, busy, sec[16]; } Stat;    // milliseconds per frame
static struct { int n, slow; float t, worst, wait; uint32_t gpu, pipe, busy, gn; uint32_t prof[16]; } acc;
static Stat now; static uint32_t t_prev, t_before;

// Written from the end-of-frame interrupt: integers only.
static volatile uint32_t g_gpu, g_pipe, g_busy, g_n, beg[8], g_w, g_r, g_last, l_pipe, l_busy;
static void frame_done(void *surf) {
    uint32_t t = TICKS_READ(), b = beg[g_r++ & 7]; if (TICKS_DISTANCE(b, g_last) > 0) b = g_last;    // it could not start before the previous frame ended
    g_gpu += TICKS_DISTANCE(b, t); g_last = t; g_n++;
    uint32_t p = *DP_PIPE_BUSY, c = *DP_BUSY; g_pipe += (p-l_pipe) & 0xFFFFFF; g_busy += (c-l_busy) & 0xFFFFFF; l_pipe = p; l_busy = c;
    display_show(surf);
}

static void clear(void) {
    memset(&acc, 0, sizeof acc); disable_interrupts(); acc.gpu = g_gpu; acc.pipe = g_pipe; acc.busy = g_busy; acc.gn = g_n; enable_interrupts();
    memcpy(acc.prof, prof_acc, sizeof acc.prof);
}
static Stat stat(void) {
    Stat s = {0}; if (!acc.n) return s;
    disable_interrupts(); uint32_t a = g_gpu-acc.gpu, b = g_pipe-acc.pipe, c = g_busy-acc.busy, n = g_n-acc.gn; enable_interrupts(); if (!n) n = 1;
    s.n = acc.n; s.slow = acc.slow; s.worst = acc.worst; s.ms = acc.t/acc.n; s.cpu = (acc.t-acc.wait)/acc.n;
    s.gpu = TICKS_TO_US((uint64_t)a)/1000.f/n; s.pipe = b/62500.f/n; s.busy = c/62500.f/n;
    for (int i = 0; i < 16; i++) s.sec[i] = TICKS_TO_US((uint64_t)(prof_acc[i]-acc.prof[i]))/1000.f/acc.n;
    return s;
}
void diag_reset(void) { clear(); t_prev = 0; }                 // after a load, which is not a slow frame

void diag_wait(void) { t_before = TICKS_READ(); }
void diag_begin(void) {
    uint32_t t = TICKS_READ(); beg[g_w++ & 7] = t;
    if (t_prev) { float ms = TICKS_DISTANCE(t_prev, t)*1000.f/TICKS_PER_SECOND; acc.n++; acc.t += ms; acc.wait += TICKS_DISTANCE(t_before, t)*1000.f/TICKS_PER_SECOND; acc.worst = fmaxf(acc.worst, ms); if (ms > 40) acc.slow++; }
    t_prev = t;
    if (acc.t > 1000 && !diag.run) { now = stat(); for (int i = 0; i < 16; i++) prof_us[i] = now.sec[i]*1000; clear(); }
}

static float draw_ms(const Stat *s) { return s->sec[3]+s->sec[6]+s->sec[7]+s->sec[8]+s->sec[9]+s->sec[10]; }
void diag_end(void) {
    if (diag.run) { hud_2d(); fill(0, 215, 320, 240, RGBA32(0, 0, 0, 200)); txt(F_SMALL, ST_CYAN, 1, 160, 226, "BENCHMARK %d / %d   %s     B  STOP", diag.run, diag.total, diag.label); }
    else if (sv.opt_diag && now.n) {
        const Stat *s = &now; hud_2d(); float fps = 1000/fmaxf(1, s->ms); int st = fps > 28.5f ? ST_GREEN : fps > 22 ? ST_YEL : ST_RED;
        if (sv.opt_diag == 1) { fill(118, 8, 202, 22, RGBA32(0, 0, 0, 150)); txt(F_SMALL, st, 1, 160, 19, "%.1f FPS  %.0f MS", fps, s->worst); }
        else {
            heap_stats_t h; sys_get_heap_stats(&h); int y = 56; fill(6, y-10, 112, y+89, RGBA32(0, 0, 0, 165)); txt_hold();
#define ROW(c, ...) txt(F_SMALL, c, 0, 11, y, __VA_ARGS__), y += 11
            ROW(st, "%.1f FPS   MAX %.0f", fps, s->worst);
            ROW(ST_WHITE, "CPU %.1f  GPU %.1f", s->cpu, s->gpu);
            ROW(ST_WHITE, "RDP %.1f / %.1f", s->pipe, s->busy);
            ROW(ST_GREY, "SIM %.1f  SND %.1f", s->sec[0], s->sec[1]);
            ROW(ST_GREY, "DRAW %.1f  HUD %.1f", draw_ms(s), s->sec[4]+s->sec[5]);   // both include waiting for the graphics chip
            ROW(ST_GREY, "TRI %d", stat_tris);
            ROW(ST_GREY, "RAM %d / %dK", h.used/1024, h.total/1024);
            if (diag.race) ROW(ST_GREY, "%.8s  %d M", trk.inf->name, (int)(rc[0].p.tp.s/50)*50);
            ROW(ST_GREY, "BUILD %d", BUILD); txt_flush();
        }
    }
}
void diag_show(void) { rdpq_detach_cb(frame_done, (void *)rdpq_get_attached()); }

// ------------------------------------------------------------------ benchmark
// Every circuit as shipped, then the first one again with one thing switched off at a time: the row that gains most is what is slow.
static const struct { const char *name; int track, off, cars, players; } RUN[] = {
    {"HARTFIELD", 0, 0, 6}, {"ALPS", 1, 0, 6}, {"COAST", 2, 0, 6}, {"CITY", 3, 0, 6}, {"LAKE LOUISE", 4, 0, 6}, {"SEATTLE", 5, 0, 6}, {"SAUBLE BEACH", 6, 0, 6},
    {"NO SKY", 0, DG_SKY, 6}, {"NO GROUND COLOUR", 0, DG_GROUND, 6}, {"NO REFLECTIONS", 0, DG_REFLECT, 6}, {"NO TREES", 0, DG_TREES, 6}, {"NO INSTRUMENTS", 0, DG_HUD, 6}, {"256 WIDE PICTURE", 0, DG_NARROW, 6}, {"QUARTER PICTURE", 0, DG_FILL, 6}, {"ONE CAR", 0, 0, 1}, {"TWO PLAYERS", 0, 0, 2, 2}, {"PARTS TIMED APART", 0, DG_SPLIT, 6},
};
#define NRUN ARRAY_LEN(RUN)
static Stat res[NRUN]; static bool have;
bool diag_have(void) { return have; }
void diag_mark(void) { clear(); }
void diag_store(void) { res[diag.run-1] = stat(); }

bool diag_bench(void) {
    memset(res, 0, sizeof res); bool ok = true; diag.total = NRUN;
    for (int i = 0; i < NRUN && ok; i++) {
        diag.run = i+1; diag.off = RUN[i].off; diag.label = RUN[i].name;
        RaceSetup s = { .mode = MODE_RACE, .track = RUN[i].track, .laps = 99, .car = 6, .ncars = RUN[i].cars, .players = RUN[i].players, .paint2 = CARS[5].paint[0], .paint = CARS[6].paint[0], .skill = .92f, .rivals = {5, 4, 3, 7, 2} };
        ok = !race_run(&s).quit; have |= ok;
        const Stat *r = &res[i]; debugf("BENCH build=%d %-16s n=%d ms=%.1f max=%.1f slow=%d cpu=%.1f gpu=%.1f pipe=%.1f busy=%.1f sim=%.1f snd=%.1f draw=%.1f hud=%.1f | sky=%.1f track=%.1f shadow=%.1f cars=%.1f fx=%.1f end=%.1f\n", BUILD, RUN[i].name, r->n, r->ms, r->worst, r->slow, r->cpu, r->gpu, r->pipe, r->busy, r->sec[0], r->sec[1], draw_ms(r), r->sec[4], r->sec[6], r->sec[7], r->sec[8], r->sec[9], r->sec[10], r->sec[5]);
    }
    diag.run = diag.off = 0; diag_reset(); return ok;
}

const char *diag_system(void) {
    static char b[64]; int tv = get_tv_type(); sprintf(b, "BUILD %d   %d MB RAM   %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL"); return b;
}
void diag_results(void) {
    static const char *col[] = {"FPS", "MAX", "SLOW", "CPU", "GPU", "RDP", "BUSY"}; static const int cx[] = {140, 168, 199, 226, 253, 280, 308};
    gfx_begin(); hud_2d(); fill(0, 0, 320, 240, RGBA32(10, 11, 16, 255)); txt(F_MED, ST_WHITE, 0, 14, 26, "BENCHMARK"); txt(F_SMALL, ST_GREY, 2, 308, 25, "%s", diag_system());
    for (int k = 0; k < 7; k++) txt(F_SMALL, ST_CYAN, 2, cx[k], 44, "%s", col[k]);
    for (int i = 0; i < NRUN; i++) {
        const Stat *s = &res[i]; int y = 53+i*9+(i >= NTRACKS ? 4 : 0); txt(F_SMALL, ST_WHITE, 0, 14, y, "%s", RUN[i].name); if (!s->n) { txt(F_SMALL, ST_GREY, 2, cx[0], y, "-"); continue; }
        float f = 1000/s->ms, v[] = {f, s->worst, s->slow*100.f/s->n, s->cpu, s->gpu, s->pipe, s->busy};
        for (int k = 0; k < 7; k++) txt(F_SMALL, k ? ST_WHITE : f > 28.5f ? ST_GREEN : f > 22 ? ST_YEL : ST_RED, 2, cx[k], y, k == 1 ? "%.0f" : k == 2 ? "%.0f%%" : "%.1f", v[k]);
    }
    const float *c = res[NRUN-1].sec; if (res[NRUN-1].n) {
        txt(F_SMALL, ST_GREY, 0, 14, 210, "sim %.1f   sound %.1f   sky %.1f   track %.1f   shadows %.1f", c[0], c[1], c[6], c[7], c[8]);
        txt(F_SMALL, ST_GREY, 0, 14, 219, "cars %.1f   smoke %.1f   lamps %.1f   hud %.1f   end %.1f", c[9], c[10], c[3], c[4], c[5]); }
    txt(F_SMALL, ST_YEL, 1, 160, 230, "Photograph this page.  Times in ms.  B  BACK"); snd_update(); gfx_end();
}
