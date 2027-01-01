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
// The areas as shipped, split screen, then the platform again with one thing switched off at a time: the row that gains most is what is slow.
enum { B_ONE, B_COOP, B_ROUND, B_HILL, B_LINE };
#define ON_PLATFORM {{16, 0, 17.2f}}, 1.6f
static const struct { const char *name; vec3 at; float yaw; int off, nz, mode; vec3 at2; float yaw2; } RUN[] = {
    {"HALL", {{8, 0, 9.6f}}, 3.1f, 0, 8}, {"PLATFORM", ON_PLATFORM, 0, 8}, {"ENGINE SHED", {{37, 0, 21}}, 1.9f, 0, 8}, {"YARD", {{40, 0, -8}}, 1.22f, 0, 8}, {"CROWD OF 20", ON_PLATFORM, 0, 20},
    {"CO-OP, CROWD", ON_PLATFORM, 0, 20, B_COOP, {{19, 0, 16.2f}}, 1.5f}, {"ROUNDHOUSE 1V1", {{4, 0, 4}}, .79f, 0, 0, B_ROUND, {{5, 4.4f, 16.5f}}, 1.57f}, {"SIGNAL HILL 1V1", {{6, 0, 15}}, 1.57f, 0, 0, B_HILL, {{54, 0, 15}}, -1.57f}, {"HIGH LINE", {{33.2f, 8, 1.7f}}, 0, 0, 0, B_LINE},
    {"NO ZOMBIES", ON_PLATFORM, DG_ZOMBIES, 8}, {"NO GUN", ON_PLATFORM, DG_GUN, 8}, {"NO SCENERY", ON_PLATFORM, DG_WORLD, 8}, {"SMALL PICTURE", ON_PLATFORM, DG_SMALL, 8}, {"ANTIALIASING", ON_PLATFORM, DG_AA, 8}, {"TIMED APART", ON_PLATFORM, DG_SPLIT, 8},
};
#define NSHIP 9
#define NRUN ARRAY_LEN(RUN)
float bench_len = 6.5f; int bench_log, bench_row;
#ifdef TEST_SCENE
// What each stage of a frame asks of the graphics chip (test ROM, "bench" with flag 512): triangles, the lines they touch and the pixels inside the
// scissor, before the depth test. An emulator cannot time the chip, but this is what its time is made of.
void rdpq_debug_install_hook(void (*hook)(void *, uint64_t *, int), void *);
static struct { float tri, tiny, line, px, load; } rc[PR_N+1]; static int rc_frames; static float rc_sc[4]; static struct { float tri, tiny, none, px; } rm[40], rm0; static char rms[40][8];       // and the map again by material; 39 is what stands in it
void rc_mark(int m) { sprintf(rms[m], "MAT %d", m); data_cache_hit_writeback(rms[m], 8); rdpq_debug_log_msg(rms[m]); }
static void rc_hook(void *ctx, uint64_t *c, int n) {
    (void)ctx; (void)n; int op = c[0]>>56 & 0x3F; typeof(&rc[0]) r = &rc[PR_N];
    if (op == 0x2D) { rc_sc[0] = (c[0]>>44 & 0xFFF)*.25f; rc_sc[1] = (c[0]>>32 & 0xFFF)*.25f; rc_sc[2] = (c[0]>>12 & 0xFFF)*.25f; rc_sc[3] = (c[0] & 0xFFF)*.25f; }
    else if (op == 0x33 || op == 0x34 || op == 0x30) r->load++;
    else if (op == 0x31 && (c[0]>>48 & 0xFF) == 2) { const char *s = (const char *)(0x80000000 | (c[0] & 0x1FFFFFF)); if (!strncmp(s, "MAT ", 4)) { int k = atoi(s+4); rm[k].tri += rm0.tri; rm[k].tiny += rm0.tiny; rm[k].none += rm0.none; rm[k].px += rm0.px; memset(&rm0, 0, sizeof rm0); }
        if (!strncmp(s, "STAGE ", 6)) { memset(&rm0, 0, sizeof rm0); int k = s[6]-'0'; rc[k].tri += r->tri; rc[k].tiny += r->tiny; rc[k].line += r->line; rc[k].px += r->px; rc[k].load += r->load; memset(r, 0, sizeof *r); if (k == PR_HUD) rc_frames++; } }
    else if (op >= 8 && op < 16) {
        #define S14(v) ((int16_t)((v)<<2)/16.f)
        #define FX(v) ((int32_t)(v)/65536.f)
        float yl = S14(c[0]>>32), ym = S14(c[0]>>16), yh = S14(c[0]), xl = FX(c[1]>>32), sl = FX(c[1]), xh = FX(c[2]>>32), sh = FX(c[2]), xm = FX(c[3]>>32), sm = FX(c[3]); int y0 = (int)floorf(yh); float px = 0;
        for (int y = y0 > rc_sc[1] ? y0 : (int)rc_sc[1]; y < rc_sc[3] && y < yl; y++) { float q = y+.5f; if (q < yh || q > yl) continue; float a = xh+(q-y0)*sh, b = q < ym ? xm+(q-y0)*sm : xl+(q-ym)*sl; if (a > b) { float t = a; a = b; b = t; } r->line++; a = fmaxf(a, rc_sc[0]); b = fminf(b, rc_sc[2]); if (b > a) px += b-a; }
        r->tri++; r->px += px; if (px < 4) r->tiny++; rm0.tri++; rm0.px += px; if (px < 4) rm0.tiny++; if (px <= 0) rm0.none++;
    }
}
static void rc_print(const char *name) {
    static const char *N[PR_N] = { "sim", "sound", "map", "dead", "gun", "fx", "hud", "sky" }; rspq_wait(); float k = 1.f/(rc_frames ? rc_frames : 1), t[5] = {0};
    for (int i = 0; i < PR_N; i++) { typeof(&rc[0]) r = &rc[i]; if (r->tri+r->load > 0) debugf("COST %-12s %-5s %5.0f tris %4.0f tiny %6.0f lines %6.1fk px %3.0f loads\n", name, N[i], r->tri*k, r->tiny*k, r->line*k, r->px*k/1000, r->load*k); t[0] += r->tri; t[1] += r->tiny; t[2] += r->line; t[3] += r->px; t[4] += r->load; }
    for (int i = 0; i < 40; i++) if (rm[i].tri > 0) debugf("CMAT %-12s %-10s %5.0f tris %4.0f tiny %4.0f unseen %6.1fk px\n", name, i == 39 ? "props" : i < M_COUNT ? MATNAME[i] : "?", rm[i].tri*k, rm[i].tiny*k, rm[i].none*k, rm[i].px*k/1000); memset(rm, 0, sizeof rm);
    debugf("COST %-12s ALL   %5.0f tris %4.0f tiny %6.0f lines %6.1fk px %3.0f loads, %d frames\n", name, t[0]*k, t[1]*k, t[2]*k, t[3]*k/1000, t[4]*k, rc_frames); memset(rc, 0, sizeof rc); rc_frames = 0;
}
#else
#define rc_print(n)
#endif
static Stat res[NRUN]; static bool have; bool diag_have(void) { return have; }
void diag_store(void) { res[diag.run-1] = stat(); }
void diag_bench(void) {
#ifdef TEST_SCENE
    if (bench_log) { rspq_wait(); rdpq_debug_install_hook(rc_hook, NULL); }
#endif
    memset(res, 0, sizeof res); diag.total = NRUN; bool stop = false;
    for (int i = bench_row; i < NRUN && !stop; i++) {
        int md = RUN[i].mode; srand(7); bool hl = md == B_LINE; if (hl) line_bench(); else if (md >= B_ROUND) { duel_keep(false); duel_set(0, md-B_ROUND, 2, 0); duel_begin(); gm.inter_t = 0; } else { game_start(); if (md) { body_load(); coop_reset(); duo_begin(); } } gm.power = true; gm.round = 7; if (md < B_ROUND) { for (int k = 0; k < NDOOR; k++) { door_open[k] = 1; door_bought[k] = 1; } for (int k = 0; k < NWIN; k++) gm.planks[k] = 3; } snd_music(RUN[i].off & DG_SOUND ? MUS_NONE : MUS_AMB);
        diag.run = i+1; diag.off = RUN[i].off; diag.label = RUN[i].name; int np = md && !hl ? 2 : 1; vec3 pos[2] = { RUN[i].at, RUN[i].at2 }, at = pos[0]; for (int p = 0; p < np; p++) { pos[p].y = fmaxf(0, floor_at(pos[p].x, pos[p].y+.5f, pos[p].z)); ply(p); pl.pos = pos[p]; pl.yaw = p ? RUN[i].yaw2 : RUN[i].yaw; if (!hl) weapon_give(G_HALBERD); } ply(0); at = pos[0]; if (!hl) flow_update(pl.pos, true); int c0 = cell_at(at);
        // stand the crowd round the player, mostly in front
        for (int k = 0; k < RUN[i].nz; k++) { Zombie *z = zombie_spawn(ZK_WALKER, 1e9f, 1.2f); if (!z) continue; for (int q = 0; q < 40; q++) { float a = RUN[i].yaw+srand1()*(q < 25 ? .7f : 3.1f), r = 3+frand()*9; vec3 p = V3(at.x+fm_sinf(a)*r, at.y, at.z+fm_cosf(a)*r); int n = node_at(p); if (n < 0 || node[n].cell != c0) continue; z->pos = V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); break; } z->state = ZS_WALK; z->think_t = 0; }
        frame_dt(); float t = 0; bool go = false; diag_reset();
        while (t < bench_len && !stop) {
            gfx_begin(); prof_t = TICKS_READ(); float dt = bench_log ? .2f : frame_dt(); t += dt; if (t > .8f && !go) { go = true; diag_mark(); } input_update(dt); if (in.b) stop = true; for (int p = 0; p < np; p++) { ply(p); memset(&in, 0, sizeof in); in.fire = fmodf(t, 1.4f) < .5f && !(diag.off & DG_GUN); wp.slot[wp.cur].mag = 20; } ply(0);
            if (md >= B_ROUND && !hl) duel_update(dt); else game_update(dt);
            // the camera too: a crowd pushes the player, who would otherwise be drawn from somewhere else every frame
            gm.over = false; for (int p = 0; p < np; p++) { ply(p); pl.pos = pos[p]; pl.vel = V3(0, 0, 0); pl.pitch = hl ? -.2f : 0; if (md) { pl.hp = 100; pl.down = false; } pl.yaw = (p ? RUN[i].yaw2 : RUN[i].yaw)+fm_sinf(t*.95f)*.8f; cam.pos = vadd(pos[p], V3(0, 1.62f, 0)); cam.yaw = pl.yaw; cam.pitch = pl.pitch; } ply(0); PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); if (diag.off & DG_HUD) PROF(PR_HUD); gfx_end();
        } if (md) { snd_stop_all(); rspq_wait(); gm.players = 1; gm.duel = gm.line = false; ply(0); body_free(); world_use(LV_STATION); if (md >= B_ROUND && !hl) duel_keep(true); } if (bench_log) rc_print(RUN[i].name); diag_store(); if (!stop) have = true; const Stat *r = &res[i]; debugf("BENCH build=%d %-16s n=%d ms=%.1f max=%.1f slow=%d cpu=%.1f gpu=%.1f | sim=%.1f snd=%.1f gun=%.1f dead=%.1f map=%.1f sky=%.1f fx=%.1f hud=%.1f tris=%d\n", BUILD, RUN[i].name, r->n, r->ms, r->worst, r->slow, r->cpu, r->gpu, r->sec[0], r->sec[1], r->sec[PR_GUN], r->sec[PR_ZOMBIE], r->sec[PR_WORLD], r->sec[PR_SKY], r->sec[PR_FX], r->sec[PR_HUD], stat_tris);
    } diag.run = diag.off = 0; snd_stop_all(); diag_reset();
}
const char *diag_system(void) { static char b[64]; int tv = get_tv_type(); sprintf(b, "V%d  %d MB  %s  %s", BUILD, get_memory_size()>>20, tv == 0 ? "PAL" : tv == 1 ? "NTSC" : "MPAL", sv.wide ? "16:9" : "4:3"); return b; }
void diag_results(void) {
    static const char *col[] = {"FPS", "MAX", "CPU", "GPU", "RDP", "USE"}; static const int cx[] = {149, 181, 211, 241, 271, 299};
    for (;;) {
        gfx_begin(); input_update(frame_dt()); hud_2d(); fill(0, 0, SCRW, SCRH, RGBA32(12, 12, 18, 255)); txt(F_MED, COL_WHITE, 0, SAFEX+2, 30, "BENCHMARK"); txt(F_SMALL, COL_GREY, 2, 298, 29, "%s", diag_system()); for (int k = 0; k < 6; k++) txt(F_SMALL, COL_CYAN, 2, cx[k], 41, "%s", col[k]);
        for (int i = 0; i < NRUN; i++) {
            const Stat *s = &res[i]; float y = 51+i*10+(i >= NSHIP ? 2 : 0); txt(F_SMALL, COL_WHITE, 0, SAFEX+2, y, "%s", RUN[i].name); if (!s->n) { txt(F_SMALL, COL_GREY, 2, cx[0], y, "-"); continue; } float f = 1000/s->ms, v[] = {f, s->worst, s->cpu, s->gpu, s->pipe, s->busy};
            for (int k = 0; k < 6; k++) txt(F_SMALL, k ? COL_WHITE : f > 28.5f ? COL_GREEN : f > 20 ? COL_YEL : COL_RED, 2, cx[k], y, k == 1 ? "%.0f" : "%.1f", v[k]);
        }
        const float *c = res[NRUN-1].sec; if (res[NRUN-1].n) { txt(F_SMALL, COL_GREY, 0, SAFEX+2, 204, "SIM %.1f  SOUND %.1f  GUN %.1f  DEAD %.1f", c[PR_SIM], c[PR_SND], c[PR_GUN], c[PR_ZOMBIE]); txt(F_SMALL, COL_GREY, 0, SAFEX+2, 213, "MAP %.1f  SKY %.1f  FX %.1f  HUD %.1f", c[PR_WORLD], c[PR_SKY], c[PR_FX], c[PR_HUD]); }
        txt(F_SMALL, COL_YEL, 1, 160, 224, "PHOTOGRAPH THIS PAGE   B BACK"); snd_update(); gfx_end(); if (in.b || in.start_p) return;
    }
}
