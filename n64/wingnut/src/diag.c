// Frame timing, the view-distance governor, the on-screen readout and the benchmark. In every ROM, because only a console can be believed.
#include "game.h"
#include <malloc.h>
int off, bench; uint32_t sec_us[SEC_N];
typedef struct { int n, miss; float ms, cpu, gpu, pipe, busy, worst, at, det, tri, sec[SEC_N]; } Stat;
static struct { int n, miss; float t, wait, worst, at, det, tri; uint32_t gpu, pipe, busy, gn, sec[SEC_N]; } acc;
float diag_last; static Stat now; static uint32_t t_cpu, t_prev, t_before, t_sec; float diag_place;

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
void diag_reset(void) { clear(); t_prev = 0; if (!(off & OFF_AUTO)) detail = fminf(detail, .75f); t_cpu = t_before = TICKS_READ(); }       // a start line looks down a long straight: begin careful
void sec(int s) { if (bench == 2) rspq_wait(); uint32_t t = TICKS_READ(); sec_us[s] += TICKS_DISTANCE(t_sec, t); t_sec = t; }
void diag_gpu(void) { beg[(g_w-1) & 7] = TICKS_READ(); }          // the first real work for the graphics chip in this frame
void diag_wait(void) { t_before = TICKS_READ(); }
void diag_begin(int steps) {
    uint32_t t = t_sec = TICKS_READ(); beg[g_w++ & 7] = t; disable_interrupts(); float g = ms_of(g_one), m = ms_of(g_max); g_max = 0; enable_interrupts();
    diag_last = g;
    if (t_prev) { acc.n++; acc.t += ms_of(TICKS_DISTANCE(t_prev, t)); acc.wait += ms_of(TICKS_DISTANCE(t_before, t)); if (steps > 2) acc.miss++; if (m > acc.worst) { acc.worst = m; acc.at = diag_place; } acc.det += detail; acc.tri += stat_tris; }
    t_prev = t;
    // A frame has 33.3 ms. Before that the view shortens, and it grows back slowly. g runs from the start of the frame, so some 5 ms of it are the graphics
    // chip waiting for the game to move on; and with three pictures a single frame may take twice as long before anything is missed.
    float cpu = ms_of(TICKS_DISTANCE(t_cpu, t_before)); g = fmaxf(g, cpu*1.05f);
    if (!(off & OFF_AUTO)) { if (g > 30.5f || steps > 2) detail = fmaxf(0, detail-(g > 32 ? .14f : .05f)); else if (g < 28.5f) detail = fminf(1, detail+.01f); }
    t_cpu = t;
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

// ---- benchmark. Drivers race each other at twice the speed of play, so that every part of a track is seen in a short time.
#define NT 16
static Stat res[NTRK+NT]; bool bench_have;
static const struct { const char *name; int off, kind, at, nv; } TEST[NT] = { {"2 PLAYERS", 0, 0, 0, 2}, {"3 PLAYERS", 0, 0, 3, 3}, {"4 PLAYERS", 0, 0, 0, 4}, {"4P NEON", 0, 0, 3, 4}, {"BATTLE", 0, 0, 100, 1}, {"BATTLE 4P", 0, 0, 100, 4}, {"PARTS APART", OFF_AUTO, 5, 0, 1}, {"NO SCENERY", OFF_SCENE | OFF_AUTO, 0, 0, 1},
    {"NO KARTS", OFF_KARTS | OFF_AUTO, 0, 0, 1}, {"NO HUD, FX", OFF_HUD | OFF_FX | OFF_AUTO, 0, 0, 1}, {"1/4 PICTURE", OFF_FILL | OFF_AUTO, 0, 0, 1}, {"FULL VIEW", OFF_AUTO, 0, 0, 1}, {"EMPTY", 0, 1}, {"4 LAYERS", 0, 2}, {"4 LAYERS + Z", 0, 3}, {"1000 TRIS", 0, 4} };
static const char *b_name; static int b_i;
static bool each(void) { hud_mode(); fill(0, 184, 320, 199, RGBA32(0, 0, 0, 170)); txt(F_SMALL, 1, 160, 184, CYAN, "BENCHMARK %d / %d   %s     B STOP", b_i+1, NTRK+NT, b_name); joypad_poll(); return !joypad_get_buttons_pressed(JOYPAD_PORT_1).b; }
static void hardware(int kind) {                  // what this console's graphics chip can do, with no game in the way
    T3DVertPacked *v = malloc_uncached_aligned(16, 64*16); for (int i = 0; i < 16; i++) for (int q = 0; q < 4; q++) vert(v, i*4+q, v3((i % 4-1.5f)*8+(q & 1 ? 2 : -2), (i/4-1.5f)*8+(q & 2 ? 2 : -2), 0), 0, 0, 0x40A0FFFF);
    gfx_split(1);
    for (int f = 0; f < 50; f++) {
        gfx_begin(); if (f == 6) clear(); snd_update(); rdpq_sync_pipe(); rdpq_set_mode_standard();
        if (kind == 2 || kind == 3) {
            ci4_tex(tx_ground0_0, 32, 32, tx_ground0_p, 0, false); rdpq_mode_tlut(TLUT_RGBA16); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,1))); rdpq_mode_filter(FILTER_BILINEAR); rdpq_set_prim_color(RGBA32(90, 160, 255, 255)); if (kind == 3) rdpq_mode_zbuf(true, true);
            for (int k = 0; k < 4; k++) { float z = .9f-k*.1f; if (kind == 3) rdpq_mode_zoverride(true, z, 0); rdpq_texture_rectangle(TILE0, 0, 0, SCRW, SCRH, k*4, 0); }
            if (kind == 3) rdpq_mode_zoverride(false, 0, 0); rdpq_mode_tlut(TLUT_NONE);
        } else { rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_set_prim_color(RGBA32(20, 24, 40, 255)); rdpq_fill_rectangle(0, 0, SCRW, SCRH); }
        if (kind == 4) {
            views[0].cam = (Camera){ {0, 0, -5}, {0, 0, 0}, {0, 1, 0}, 60 }; gfx_look(0); gfx_view(0); rdpq_sync_pipe(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_zbuf(true, true); t3d_fog_set_enabled(false);
            t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT); t3d_matrix_push(gfx_mat(v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1), v3(0, 0, 0), 1)); for (int k = 0; k < 31; k++) { t3d_vert_load(v, 0, 64); t3d_quad_draw_unindexed(0, 16); } t3d_tri_sync(); t3d_matrix_pop(1); rdpq_sync_pipe(); gfx_full();
        }
        rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); each(); gfx_end();
    }
    rspq_wait(); free_uncached(v);
}
float bench_secs = 15; int bench_from, bench_to = 99;             // test ROM: only some of the steps
void bench_run(void) {
    memset(res, 0, sizeof res); bool go = true; snd_music(1, false);
    for (b_i = bench_from; b_i < NTRK+NT && b_i < bench_to && go; b_i++) {
        const int t = b_i-NTRK; detail = 1; off = t < 0 ? 0 : TEST[t].off; b_name = t < 0 ? TRACKS[b_i].name : TEST[t].name; if (off & OFF_SOUND) snd_music(1, false);
        bench = t >= 0 && TEST[t].kind == 5 ? 2 : 1; if (t >= 0 && TEST[t].kind && TEST[t].kind < 5) { off = OFF_AUTO; hardware(TEST[t].kind); } else { demo(t < 0 ? b_i : TEST[t].at, t < 0 ? bench_secs : bench_secs*.45f, 2, t < 0 ? 1 : TEST[t].nv, each); go = !joypad_get_buttons_pressed(JOYPAD_PORT_1).b; }
        res[b_i] = stat(); const Stat *s = &res[b_i]; bench_have = true; off = 0; snd_music(1, false);
        debugf("BENCH build=%d %-16s n=%d fps=%.1f miss=%d cpu=%.1f gpu=%.1f worst=%.1f at=%.0f pipe=%.1f busy=%.1f view=%.2f tri=%.0f sim=%.2f snd=%.2f sky=%.2f track=%.2f karts=%.2f items=%.2f fx=%.2f hud=%.2f\n", BUILD, b_name, s->n, 1000/fmaxf(s->ms, 1), s->miss, s->cpu, s->gpu, s->worst, s->at, s->pipe, s->busy, s->det, s->tri, s->sec[0], s->sec[1], s->sec[2], s->sec[3], s->sec[4], s->sec[5], s->sec[6], s->sec[7]);
    }
    bench = off = 0; detail = 1; gfx_split(1); diag_reset();
}
void bench_page(void) {
    static const char *col[] = {"FPS", "MISS", "CPU", "GPU", "MAX", "AT M", "RDP", "TRI", "VIEW"}; static const int cx[] = {126, 150, 172, 194, 219, 241, 262, 284, 308};
    fill(0, 0, 320, 240, RGBA32(10, 10, 24, 255)); int tv = get_tv_type(); txt(F_SMALL, 0, 12, 10, CYAN, "WINGNUT 64 BUILD %d  %dMB  %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL"); txt(F_SMALL, 2, 308, 10, YEL, "PHOTOGRAPH THIS PAGE");
    for (int k = 0; k < 9; k++) txt(F_SMALL, 2, cx[k], 22, GREY, "%s", col[k]);
    for (int i = 0; i < NTRK+6; i++) {
        const Stat *s = &res[i]; int y = 33+i*10+(i >= NTRK ? 2 : 0); txt(F_SMALL, 0, 12, y, i < NTRK ? WHITE : CYAN, "%s", i < NTRK ? TRACKS[i].name : TEST[i-NTRK].name); if (!s->n) continue; float v[] = {1000/s->ms, s->miss, s->cpu, s->gpu, s->worst, s->at, s->pipe, s->tri, s->det*100};
        for (int k = 0; k < 9; k++) txt(F_SMALL, 2, cx[k], y, k ? WHITE : s->miss ? RED : GREEN, k == 1 || k == 5 || k > 6 ? "%.0f" : "%.1f", v[k]);
    }
    for (int i = 0; i < 9; i++) { const Stat *s = &res[NTRK+7+i]; int x = (i/3)*100, y = 180+(i % 3)*10; txt(F_SMALL, 0, 12+x, y, GREY, "%s", TEST[7+i].name); if (s->n) txt(F_SMALL, 2, 108+x-(i/3)*2, y, WHITE, "%.1f", s->gpu); }
    const float *c = res[NTRK+6].sec; txt(F_SMALL, 1, 160, 214, CYAN, "SIM %.1f SND %.1f SKY %.1f ROAD %.1f KARTS %.1f ITEMS %.1f FX %.1f HUD %.1f", c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7]);
}
