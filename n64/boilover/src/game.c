// A shift from three-two-one to the stars: who steers which chef, the clock's nagging, the pause menu and the results.
#include "game.h"
#include "stars.h"
Setup su; Game gm; static float acc; static Input latch[MAXCH];
float cpu_skill(void) { return (float[]){ 0.f, .55f, .95f }[CLAMPF(sv.cpu, 0, 2)]; }
const short *star_table(int l, int n, bool solo) { return STARS[l][solo ? 0 : CLAMPF(n, 2, 4)-1]; }
int stars_for(int l, int n, bool solo, int s) { const short *t = star_table(l, n, solo); return s >= t[2] ? 3 : s >= t[1] ? 2 : s >= t[0] ? 1 : 0; }
void game_begin(void) {
    level_load(su.level); sim_start(LV(su.level), su.nch, TICKS_READ()|1); memset(&gm, 0, sizeof gm); memset(latch, 0, sizeof latch); acc = 0; if (!su.demo) gm.count = 3.7f;
    for (int i = 0; i < MAXCH; i++) { look[i].who = su.who[i]; look[i].col = PCOL[su.pad[i] >= 0 && !su.solo ? su.pad[i] : i]; if (w.nteam > 1) look[i].col = (const color_t[]){ PCOL[0], PCOL[1], {255, 138, 96, 255}, {92, 206, 250, 255} }[i]; } draw_reset(); hud_reset();
}
static void read_pads(Input in[MAXCH], bool first) {
    memset(in, 0, sizeof(Input)*MAXCH);
    for (int i = 0; i < w.nch; i++) {
        int p = su.pad[i]; if (p < 0) { bot_think(i, &in[i], su.demo ? .8f : cpu_skill()); continue; } if (su.solo && gm.active[0] != i) continue;
        const Pad *q = &pad[p]; in[i].mx = q->x; in[i].mz = q->y; in[i].bh = q->bh; if (first) { in[i].a = q->a | latch[i].a; in[i].b = q->b | latch[i].b; in[i].dash = q->dash | latch[i].dash; }
    } if (first) memset(latch, 0, sizeof latch);
}
void game_step(float dt, bool play) {
    gm.clock += dt; if (gm.count > 0) { int a = (int)ceilf(gm.count); gm.count -= dt; int b = (int)ceilf(gm.count); if (b != a && b <= 3 && !su.demo) snd_play(b > 0 ? S_COUNT3 : S_GO, .9f); }
    else if (play && w.left > 0) {
        if (su.solo && pad[su.pad[0]].swap) { gm.active[0] ^= 1; snd_play(S_MOVE, .8f); Chef *c = &w.ch[gm.active[0]]; fx_burst(SP_SPARK, V3(c->x, 1.3f, c->z), 6, 1.2f, .1f, look[gm.active[0]].col); }
        acc += dt; int n = 0; bool first = true; while (acc >= STEP && n < 6) {
            acc -= STEP; n++; Input in[MAXCH]; read_pads(in, first); first = false; float l0 = w.left; sim_step(in); draw_events();
            if (!su.demo) { if (l0 > 30 && w.left <= 30) hud_pop(V3(cam.at.x, 1, cam.at.z), COL_RED, "HURRY UP!"); if (w.left > 0 && w.left <= 10 && (int)l0 != (int)w.left) snd_play(S_TICK, .7f); if (w.left <= 0) { snd_stop_all(); snd_play(S_WHISTLE, .9f); acc = 0; break; } }
        } if (first) for (int i = 0; i < w.nch; i++) if (su.pad[i] >= 0 && (!su.solo || gm.active[0] == i)) { const Pad *q = &pad[su.pad[i]]; latch[i].a |= q->a; latch[i].b |= q->b; latch[i].dash |= q->dash; }       // a press between two steps waits for the next
        if (acc > STEP*2) acc = 0;
    } else if (w.left <= 0) gm.over += dt;
    draw_update(dt); hud_update(dt);
}
static void banner(void) {
    if (gm.count > 0) {
        const LevelDef *l = w.lv; float k = fminf(1, (3.7f-gm.count)*5); if (gm.count > .05f) { panel(160-104, 84-8*(1-k), 160+104, 150, COL_PANEL); txts(F_MED, COL_YEL, 1, 160, 104, 1, l->name); txt(F_SMALL, COL_WHITE, 1, 160, 118, "%s", l->hint); if (!l->versus) { const short *t = star_table(su.level, su.nch, su.solo); for (int i = 0; i < 3; i++) { pic(IC_STAR, 108+i*42, 134, .8f, COL_WHITE); txt(F_SMALL, COL_WHITE, 0, 116+i*42, 138, "%d", t[i]); } } else txt(F_SMALL, COL_CYAN, 1, 160, 138, "MOST POINTS WINS"); }
        int n = (int)ceilf(gm.count); if (n <= 3) { char b[12]; sprintf(b, "%d", n); float f = gm.count-(n-1); txts(F_BIG, PCOL[n], 1, 160, 190, 1+.5f*fmaxf(0, f-.7f)*3, b); }
    } else if (w.lv->time-w.left < .9f && w.left > 0) txts(F_BIG, COL_GREEN, 1, 160, 132, 1.15f, "COOK!"); else if (w.left <= 0 && gm.over < 2.2f) txts(F_BIG, COL_YEL, 1, 160, 130, 1+.35f*fmaxf(0, .25f-gm.over)*4, "TIME UP!");
}
// 0 quit, 1 next, 2 again
int results(void) {
    Team *t = &w.tm[0]; int st = w.nteam > 1 ? 0 : stars_for(su.level, su.nch, su.solo, t->score), rung = 0; bool rec = false; if (w.nteam == 1) { if (t->score > sv.best[su.level]) { rec = sv.best[su.level] > 0; sv.best[su.level] = t->score; } if (st > sv.star[su.level]) sv.star[su.level] = st; sv.served += t->served; } else sv.served += t->served+w.tm[1].served; save_write();
    int lead = w.tm[0].score == w.tm[1].score ? -1 : w.tm[1].score > w.tm[0].score; bool good = w.nteam > 1 || st > 0; snd_music(MUS_NONE, false); snd_play(good ? S_WIN : S_LOSE, 1); float a = 0; gm.over = 1; frame_dt();
    for (;;) {
        gfx_begin(RGBA32(0, 0, 0, 0)); float dt = frame_dt(); input_update(); a += dt; prof_t = TICKS_READ(); game_step(dt, false); if (a > 4) snd_music(MUS_MENU, false); gfx_camera(); draw_kitchen(); hud_2d(); float x0 = 70, x1 = 250; panel(x0, 26, x1, 214, COL_PANEL);
        if (w.nteam == 1) {
            txts(F_MED, COL_YEL, 1, 160, 46, 1, a < .9f+st*.55f ? "SHIFT OVER" : st == 3 ? "PERFECT SERVICE!" : st == 2 ? "GREAT SHIFT!" : st ? "GOOD START!" : "BOILED OVER..."); const short *T = star_table(su.level, su.nch, su.solo);
            for (int i = 0; i < 3; i++) { float s0 = .8f+i*.55f, k = CLAMPF((a-s0)*4, 0, 1); bool on = i < st && a > s0; if (on && rung <= i) { rung = i+1; snd_play(S_STAR0+i, .9f); } float X = 160+(i-1)*46; pic(IC_STAR, X, 76-(i == 1)*5, on ? 2.9f-1.1f*k : 1.6f, on ? COL_WHITE : RGBA32(96, 76, 104, 255)); txt(F_SMALL, COL_GREY, 1, X, 106, "%d", T[i]); }
            int sh = (int)(t->score*fminf(1, a/1.2f)); char b[12]; sprintf(b, "%d", sh); pic(IC_COIN, 122, 124, 1.4f, COL_WHITE); txts(F_BIG, COL_WHITE, 1, 166, 136, .9f, b); if (rec) txt(F_SMALL, COL_GREEN, 1, 160, 148, "NEW BEST!"); else txt(F_SMALL, COL_GREY, 1, 160, 148, "BEST %d", sv.best[su.level]);
            const struct { const char *l; int v; } R[] = { {"DISHES SERVED", t->served}, {"TIPS", t->tips}, {"ORDERS LOST", t->lost} }; for (int i = 0; i < 3; i++) { txt(F_SMALL, COL_GREY, 0, 92, 163+i*12, "%s", R[i].l); txt(F_SMALL, COL_WHITE, 2, 228, 163+i*12, "%d", R[i].v); }
        } else {
            txts(F_MED, lead < 0 ? COL_YEL : lead ? PCOL[1] : PCOL[0], 1, 160, 50, 1.15f, lead < 0 ? "A DRAW!" : lead ? "BLUE WINS!" : "RED WINS!"); for (int k = 0; k < 2; k++) { float X = 117+k*86; char b[12]; sprintf(b, "%d", (int)(w.tm[k].score*fminf(1, a/1.5f))); panel(X-36, 66, X+36, 110, k ? RGBA32(44, 96, 190, 255) : RGBA32(176, 48, 46, 255)); txts(F_BIG, COL_WHITE, 1, X, 99, .85f, b); }
            static const char *L[] = { "DISHES SERVED", "TIPS", "ORDERS LOST", "BEST STREAK" }; for (int i = 0; i < 4; i++) { txt(F_SMALL, COL_GREY, 1, 160, 128+i*15, "%s", L[i]); for (int k = 0; k < 2; k++) txt(F_SMALL, COL_WHITE, 1, 92+k*136, 128+i*15, "%d", i == 0 ? w.tm[k].served : i == 1 ? w.tm[k].tips : i == 2 ? w.tm[k].lost : w.tm[k].best); }
        }
        bool nx = w.nteam == 1 && su.level+1 < ncoop && (sv.star[su.level] || sv.unlock); if (a > 1.4f) txt(F_SMALL, COL_YEL, 1, 160, 207, nx ? "A NEXT    B KITCHENS    Z AGAIN" : "A KITCHENS    Z AGAIN"); snd_update(); gfx_end();
        if (a > 1.4f) { if (any.a || any.start) { snd_play(S_OK, .8f); return nx ? 1 : 0; } if (any.dash) { snd_play(S_OK, .8f); return 2; } if (any.b) { snd_play(S_CANCEL, .8f); return 0; } }
    }
}
static int theme_music(void) { return MUS_DINER+w.lv->theme; }
int game_run(void) {
    su.demo = false; snd_stop_all(); game_begin(); snd_music(MUS_NONE, false); diag_reset(); frame_dt(); int sel = 0; bool opt = false;
    for (;;) {
        gfx_begin(RGBA32(0, 0, 0, 0)); prof_t = TICKS_READ(); draw_room(); PROF(PR_ROOM); float dt = frame_dt(); input_update(); if (gm.count <= 0 && w.left > 0) snd_music(theme_music(), w.left < 30);
        bool lost = false; for (int i = 0; i < w.nch; i++) if (su.pad[i] >= 0 && !pad[su.pad[i]].on) lost = true; bool was = gm.paused; if (!gm.paused && ((any.start && gm.count <= 0 && w.left > 0) || (lost && gm.count <= 0 && w.left > 0))) { gm.paused = true; sel = 0; snd_play(S_OK, .7f); }
        snd_duck(gm.paused ? .45f : 1); if (!gm.paused) game_step(dt, true); else draw_update(0); PROF(PR_SIM); snd_update(); PROF(PR_SND); draw_kitchen(); if (!(diag.off & DG_HUD)) { hud_game(); if (!gm.paused) banner(); } PROF(PR_HUD); int out = -1;
        if (gm.paused && was) {
            if (opt) { if (menu_options()) opt = false; }
            else {
                hud_2d(); panel(72, 62, 248, 178, COL_PANEL); txts(F_MED, COL_CYAN, 1, 160, 84, 1, lost ? "PLUG PAD BACK IN" : "PAUSED"); static const char *M[] = { "RESUME", "START OVER", "OPTIONS", "QUIT" }; for (int i = 0; i < 4; i++) txts(F_MED, i == sel ? COL_YEL : COL_WHITE, 1, 160, 106+i*20, i == sel ? 1.06f : .9f, M[i]);
                if (any.up) { sel = (sel+3) & 3; snd_play(S_MOVE, .6f); } if (any.dn) { sel = (sel+1) & 3; snd_play(S_MOVE, .6f); } if (any.b || any.start) { gm.paused = false; snd_play(S_CANCEL, .7f); } else if (any.a) { snd_play(S_OK, .7f); if (sel == 0) gm.paused = false; if (sel == 1) out = 2; if (sel == 2) opt = true; if (sel == 3) out = 0; }
            }
        }
        gfx_end(); if (out >= 0) { snd_duck(1); snd_stop_all(); return out; } if (gm.over > 2.3f) { snd_stop_all(); return results(); }
    }
}
