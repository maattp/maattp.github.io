// Frame timing, the view-distance governor, the on-screen readout and the benchmark. In every ROM, because only a console can be believed.
#include "game.h"
#include <malloc.h>
bool test_low; float test_slow = 1; int off, bench; uint32_t sec_us[SEC_N];
typedef struct { int n, miss; float ms, cpu, gpu, pipe, busy, worst, at, det, tri, sec[SEC_N]; } Stat;
static struct { int n, miss; float t, wait, worst, at, det, tri; uint32_t gpu, pipe, busy, gn, sec[SEC_N]; } acc;
float diag_last; static Stat now; static uint32_t t_prev, t_before, t_sec; float diag_place;

static volatile uint32_t g_gpu, g_pipe, g_busy, g_n, beg[8], g_w, g_r, g_last, g_max, g_one, l_pipe, l_busy;
static void frame_done(void *surf) {            // from the end-of-frame interrupt: integers only
    uint32_t t = TICKS_READ(), b = beg[g_r++ & 7]; if (TICKS_DISTANCE(b, g_last) > 0) b = g_last;
    uint32_t d = TICKS_DISTANCE(b, t); g_one = d; if (d > g_max) g_max = d; g_gpu += d; g_last = t; g_n++;
    uint32_t p = *DP_PIPE_BUSY, c = *DP_BUSY; g_pipe += (p-l_pipe) & 0xFFFFFF; g_busy += (c-l_busy) & 0xFFFFFF; l_pipe = p; l_busy = c; display_show(surf);
}
static float ms_of(uint32_t t) { return TICKS_TO_US((uint64_t)t)/1000.f; }
static void clear(void) { memset(&acc, 0, sizeof acc); disable_interrupts(); acc.gpu = g_gpu; acc.pipe = g_pipe; acc.busy = g_busy; acc.gn = g_n; g_max = 0; enable_interrupts(); memcpy(acc.sec, sec_us, sizeof acc.sec); }
static Stat stat(void) {
    Stat s = {0}; if (!acc.n) return s; disable_interrupts(); uint32_t a = g_gpu-acc.gpu, b = g_pipe-acc.pipe, c = g_busy-acc.busy, n = g_n-acc.gn; enable_interrupts(); if (!n) n = 1;
    s.n = acc.n; s.miss = acc.miss; s.ms = acc.t/acc.n; s.cpu = (acc.t-acc.wait)/acc.n; s.gpu = ms_of(a)/n; s.pipe = b/62500.f/n; s.busy = c/62500.f/n; s.worst = acc.worst; s.at = acc.at; s.det = acc.det/acc.n; s.tri = acc.tri/acc.n;
    for (int i = 0; i < SEC_N; i++) s.sec[i] = ms_of(sec_us[i]-acc.sec[i])/acc.n;
    return s;
}
static bool t_last; void diag_reset(void) { clear(); t_prev = 0; t_last = false; if (!(off & OFF_AUTO)) detail = fminf(detail, .4f); }       // a start line looks down a long straight: begin careful
void sec(int s) { if (bench == 2) rspq_wait(); uint32_t t = TICKS_READ(); sec_us[s] += TICKS_DISTANCE(t_sec, t); t_sec = t; }
void diag_gpu(void) { beg[(g_w-1) & 7] = TICKS_READ(); }          // the first real work for the graphics chip in this frame
void diag_wait(void) { t_before = TICKS_READ(); }
void diag_begin(int steps) {
    uint32_t t = t_sec = TICKS_READ(); beg[g_w++ & 7] = t; disable_interrupts(); float g = ms_of(g_one), m = ms_of(g_max); g_max = 0; enable_interrupts();
    diag_last = g *= test_slow;
    if (t_prev) { acc.n++; acc.t += ms_of(TICKS_DISTANCE(t_prev, t)); acc.wait += ms_of(TICKS_DISTANCE(t_before, t)); if (steps > 1) acc.miss += steps-1; if (m > acc.worst) { acc.worst = m; acc.at = diag_place; } acc.det += detail; acc.tri += stat_tris; }
    t_prev = t;
    // A frame has 16.7 ms. The view follows the average of the last few frames, aiming at 14.4: with three buffers one slow frame is absorbed,
    // and cutting the view for each of them (up to build 7) left it at 10 to 40% on a console that could show far more.
    static float avg; if (!t_last) avg = 14; avg += (g-avg)*.15f; t_last = true;
    if (!(off & OFF_AUTO)) { float e = 14.4f-avg; detail = clampf(detail+(steps > 1 || g > 21 ? -.1f : e > 0 ? fminf(e*.012f, .012f) : fmaxf(e*.03f, -.05f)), 0, 1); }
    if (test_low) detail = .3f;
    if (!bench && acc.t > 1000) { now = stat(); clear(); }
}
bool diag_hide;                                                     // the menus want their left half
void diag_end(void) {
    if (!diag_hide && sv.readout && now.n && !bench) {
        const Stat *s = &now; float fps = 1000/fmaxf(1, s->ms); color_t c = s->miss ? RED : GREEN; hud_mode();
        if (sv.readout == 1) { fill(14, 14, 58, 28, RGBA32(0, 0, 0, 150)); txt(F_SMALL, 0, 18, 14, c, "%.1f FPS", fps); }
        else {
            struct mallinfo mi = mallinfo(); int y = 62; fill(12, y-2, 104, y+80, RGBA32(0, 0, 0, 160));
            #define ROW(c, ...) txt(F_SMALL, 0, 16, y, c, __VA_ARGS__), y += 11
            ROW(c, "%.1f FPS  MISS %d", fps, s->miss); ROW(WHITE, "CPU %.1f  GPU %.1f", s->cpu, s->gpu); ROW(WHITE, "RDP %.1f / %.1f", s->pipe, s->busy); ROW(GREY, "SIM %.1f  SND %.1f", s->sec[SEC_SIM], s->sec[SEC_SND]);
            ROW(GREY, "TRI %d  VIEW %d%%", (int)s->tri, (int)(s->det*100)); ROW(GREY, "RAM %d / %dK", mi.uordblks/1024, get_memory_size()/1024); ROW(GREY, "AT %d M  BUILD %d", (int)diag_place, BUILD);
        }
    }
    txt_flush(); rdpq_detach_cb(frame_done, (void *)rdpq_get_attached());
}

// ---- benchmark. Tracks run at three times the speed of play, so every metre is drawn in a short time.
#define NB 10                   // tracks that take part: one page has to hold them
static const uint8_t BT[NB] = {0, 3, 8, 12, 13, 14, 17, 19, 0, 13}; static const char *b_row(int i) { return i == NB-2 ? "2P FIRST GEAR" : i == NB-1 ? "2P NIGHT SHIFT" : TRACKS[BT[i]].name; }      // the last two with two players
static Stat res[NB+10]; bool bench_have;
static const struct { const char *name; int off, kind; } TEST[10] = { {"NO GROUND", OFF_GROUND}, {"NO SCENERY", OFF_SCENE}, {"NO CARS", OFF_CARS}, {"PARTS APART", 0, 5}, {"FULL VIEW", 0}, {"1/4 PICTURE", OFF_FILL}, {"EMPTY", 0, 1}, {"4 LAYERS", 0, 2}, {"4 LAYERS + Z", 0, 3}, {"1000 TRIANGLES", 0, 4} };
static const char *b_name; static int b_i;
static bool each(void) { hud_mode(); fill(0, 184, 320, 199, RGBA32(0, 0, 0, 170)); txt(F_SMALL, 1, 160, 184, CYAN, "BENCHMARK %d / %d   %s     B STOP", b_i+1, NB+10, b_name); joypad_poll(); return !joypad_get_buttons_pressed(JOYPAD_PORT_1).b; }
static void hardware(int kind) {                  // what this console's graphics chip can do, with no game in the way
    T3DVertPacked *v = malloc_uncached_aligned(16, 64*16); for (int i = 0; i < 16; i++) for (int q = 0; q < 4; q++) vert(v, i*4+q, v3((i % 4-1.5f)*8+(q & 1 ? 2 : -2), (i/4-1.5f)*8+(q & 2 ? 2 : -2), 0), 0, 0, 0x40A0FFFF);
    for (int f = 0; f < 100; f++) {
        gfx_begin(); if (f == 10) clear(); snd_update(); diag_gpu(); t3d_screen_clear_depth(); rdpq_set_mode_standard();
        if (kind == 2 || kind == 3) {
            tex(tx_ground, 32, 32, FMT_I4, true); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,1))); rdpq_mode_filter(FILTER_BILINEAR); rdpq_set_prim_color(RGBA32(90, 160, 255, 255)); if (kind == 3) rdpq_mode_zbuf(true, true);
            for (int k = 0; k < 4; k++) { float z = .9f-k*.1f; if (kind == 3) rdpq_mode_zoverride(true, z, 0); rdpq_texture_rectangle(TILE0, 0, 0, SCRW, SCRH, k*4, 0); }
            if (kind == 3) rdpq_mode_zoverride(false, 0, 0);
        } else { rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_set_prim_color(RGBA32(20, 24, 40, 255)); rdpq_fill_rectangle(0, 0, SCRW, SCRH); }
        if (kind == 4) {
            cam = (Camera){ {0, 0, -5}, {0, 0, 0}, {0, 1, 0}, 60 }; gfx_camera(); rdpq_sync_pipe(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_zbuf(true, true); t3d_fog_set_enabled(false);
            t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), v3(0, 0, 0), 1)); for (int k = 0; k < 31; k++) { t3d_vert_load(v, 0, 64); t3d_quad_draw_unindexed(0, 16); } t3d_tri_sync(); t3d_matrix_pop(1); rdpq_sync_pipe();
        }
        each(); gfx_end();
    }
    rspq_wait(); free_uncached(v);
}
int bench_from;             // test ROM: start at a later step
void bench_run(void) {
    memset(res, 0, sizeof res); bench = 1; bool go = true;
    for (b_i = bench_from; b_i < NB+10 && go; b_i++) {
        const int t = b_i-NB; detail = 1; off = t < 0 ? 0 : TEST[t].off | OFF_AUTO; b_name = t < 0 ? b_row(b_i) : TEST[t].name;
        bench = t >= 0 && TEST[t].kind == 5 ? 2 : 1; bench_two = false; if (t >= 0 && TEST[t].kind && TEST[t].kind < 5) hardware(TEST[t].kind); else { diag_reset(); bench_two = t < 0 && b_i >= NB-2; show_run(t < 0 ? BT[b_i] : 0, t < 0 ? 40 : 14, 3, each); go = !joypad_get_buttons_pressed(JOYPAD_PORT_1).b; }
        res[b_i] = stat(); const Stat *s = &res[b_i]; bench_have = true;
        debugf("BENCH build=%d %-15s n=%d fps=%.1f miss=%d cpu=%.1f gpu=%.1f worst=%.1f at=%.0f pipe=%.1f busy=%.1f view=%.2f tri=%.0f sim=%.2f snd=%.2f sky=%.2f track=%.2f car=%.2f hud=%.2f clear=%.2f ground=%.2f scene=%.2f\n", BUILD, b_name, s->n, 1000/fmaxf(s->ms, 1), s->miss, s->cpu, s->gpu, s->worst, s->at, s->pipe, s->busy, s->det, s->tri, s->sec[SEC_SIM], s->sec[SEC_SND], s->sec[SEC_SKY], s->sec[SEC_TRACK], s->sec[SEC_CAR], s->sec[SEC_HUD], s->sec[SEC_CLEAR], s->sec[SEC_GROUND], s->sec[SEC_SCENE]);
    }
    bench_two = false; bench = off = 0; detail = 1; diag_reset();
}
void bench_page(void) {
    static const char *col[] = {"FPS", "MISS", "CPU", "GPU", "MAX", "AT M", "RDP", "TRI", "VIEW"}; static const int cx[] = {106, 132, 156, 180, 210, 234, 256, 280, 308};
    fill(0, 0, 320, 240, RGBA32(8, 10, 18, 255)); int tv = get_tv_type(); txt(F_SMALL, 0, 12, 10, CYAN, "HYPERLINE BUILD %d  %dMB  %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL"); txt(F_SMALL, 2, 308, 10, YEL, "PHOTOGRAPH THIS PAGE");
    for (int k = 0; k < 9; k++) txt(F_SMALL, 2, cx[k], 23, GREY, "%s", col[k]);
    for (int i = 0; i < NB; i++) {
        const Stat *s = &res[i]; int y = 35+i*11; txt(F_SMALL, 0, 12, y, WHITE, "%s", b_row(i)); if (!s->n) continue; float v[] = {1000/s->ms, s->miss, s->cpu, s->gpu, s->worst, s->at, s->pipe, s->tri, s->det*100};
        for (int k = 0; k < 9; k++) txt(F_SMALL, 2, cx[k], y, k ? WHITE : s->miss ? RED : GREEN, k == 1 || k == 5 || k > 6 ? "%.0f" : "%.1f", v[k]);
    }
    txt(F_SMALL, 0, 12, 149, GREY, "TEST"); txt(F_SMALL, 2, 126, 149, GREY, "GPU"); txt(F_SMALL, 2, 152, 149, GREY, "RDP"); txt(F_SMALL, 0, 168, 149, GREY, "TEST"); txt(F_SMALL, 2, 282, 149, GREY, "GPU"); txt(F_SMALL, 2, 308, 149, GREY, "RDP");
    for (int i = 0; i < 10; i++) { const Stat *s = &res[NB+i]; int x = i > 4 ? 156 : 0, y = 160+(i % 5)*11; txt(F_SMALL, 0, 12+x, y, WHITE, "%s", TEST[i].name); if (s->n) { txt(F_SMALL, 2, 126+x, y, WHITE, "%.1f", s->gpu); txt(F_SMALL, 2, 152+x, y, WHITE, "%.1f", s->pipe); } }
    const float *c = res[NB+3].sec; txt(F_SMALL, 1, 160, 217, CYAN, "SND %.1f CLR %.1f SKY %.1f GND %.1f WORLD %.1f CAR %.1f HUD %.1f", c[1], c[2], c[3], c[4], c[5]+c[6], c[7], c[8]);
}
