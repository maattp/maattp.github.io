// Title, options, controls, records, pause and the end of the shift.
#include "game.h"
static const struct { vec3 p, q; float ya, yb, pi; } FLY[] = {
    { {{31, 2.6f, 16.4f}}, {{23, 2.0f, 16.9f}}, -1.75f, -1.40f, -.04f }, { {{14, 5.6f, 11.2f}}, {{9, 5.6f, 11.4f}}, -2.6f, -2.2f, -.28f }, { {{36, 3.0f, 3.5f}}, {{40, 2.4f, 2.5f}}, 2.3f, 2.0f, -.08f },
    { {{36.5f, 5.4f, 14}}, {{36.5f, 5.4f, 9}}, 1.35f, 1.15f, -.22f }, { {{18, 1.8f, 7}}, {{23, 1.8f, 6}}, 1.4f, 1.8f, -.04f }, { {{54, 2.6f, 21.5f}}, {{46, 2.2f, 21.8f}}, -2.1f, -1.7f, -.04f } };
void flyby_camera(float t) {
    const float L = 9; int i = (int)(t/L) % ARRAY_LEN(FLY); float k = fmodf(t, L)/L; cam.pos = vadd(vmul(FLY[i].p, 1-k), vmul(FLY[i].q, k)); cam.yaw = lerpf(FLY[i].ya, FLY[i].yb, k); cam.pitch = FLY[i].pi; cam.roll = 0; cam.fov = 52; pl.pos = V3(cam.pos.x, floor_at(cam.pos.x, cam.pos.y, cam.pos.z), cam.pos.z); pl.cell = cell_at(pl.pos);
}
void demo_begin(void) { int r = gm.round; game_start(); gm.demo = true; gm.round = r > 3 ? r : 3; gm.power = true; for (int i = 0; i < NDOOR; i++) { door_open[i] = 1; door_bought[i] = 1; } for (int i = 0; i < NWIN; i++) gm.planks[i] = 1+rand() % 5; }
void demo_step(float dt) { static float t, sp; t += dt; flyby_camera(t); sp -= dt; if (sp <= 0 && zombie_alive() < 7) { sp = 1.6f; Zombie *z = zombie_spawn(ZK_WALKER, 100, 1+frand()*.4f); (void)z; } for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && dist2d(zs[i].pos, pl.pos) < 2.2f) zs[i].state = ZS_FREE; game_update(dt); }

#define row hud_row
bool hud_row(int i, int sel, float y, const char *l, const char *v) { color_t c = i == sel ? COL_YEL : COL_WHITE; if (v) { txt(F_SMALL, c, 0, 78, y, "%s", l); txt(F_SMALL, i == sel ? COL_CYAN : COL_GREY, 2, 246, y, "%s", v); } else txt(F_MED, c, 1, 160, y, "%s", l); return i == sel; }
static bool options(void) {        // true: finished
    static int s; hud_flush(); hud_2d(); fill(58, 18, 262, 224, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_WHITE, 1, 160, 38, "OPTIONS"); char v[20]; static const char *OO[] = { "OFF", "ON" }, *AS[] = { "OFF", "ON", "STRONG" }, *DG[] = { "OFF", "FPS", "FULL" }; int n = 0, d = in.rt || in.a ? 1 : in.lf ? -1 : 0; float y = 55;
    #define OPT(name, text, field, lo, hi) do { bool on = row(n, s, y, name, text); if (on && d) { int q = sv.field+d; if (in.a && q > (hi)) q = lo; sv.field = CLAMPF(q, lo, hi); snd_play(S_UI, .7f); } n++; y += 12.4f; } while (0)
    sprintf(v, "%d", sv.sens); OPT("LOOK SPEED", v, sens, 1, 10); OPT("AIM HELP", AS[sv.assist], assist, 0, 2); OPT("INVERT LOOK", OO[sv.invert], invert, 0, 1); OPT("SWAP CONTROLLERS", OO[sv.swap], swap, 0, 1); OPT("AUTO SPRINT", OO[sv.autosprint], autosprint, 0, 1); OPT("RUMBLE", OO[sv.rumble], rumble, 0, 1);
    OPT("PICTURE", sv.wide ? "16:9" : "4:3", wide, 0, 1); sprintf(v, "%d", sv.bright); OPT("BRIGHTNESS", v, bright, 0, 3); OPT("ANTIALIASING", OO[sv.aa], aa, 0, 1); OPT("FRAME LIMIT", sv.cap ? "60" : "30", cap, 0, 1); OPT("SHOW FPS", DG[sv.diag], diag, 0, 2); sprintf(v, "%d", sv.music); int om = sv.music; OPT("MUSIC", v, music, 0, 10); if (om != sv.music) { static int keep; keep = gm.demo ? MUS_MENU : gm.special && gm.inter_t <= 0 ? MUS_HUNT : MUS_AMB; snd_music(keep); } sprintf(v, "%d", sv.sfx); OPT("EFFECTS", v, sfx, 0, 10);
    if (in.up) { s = (s+n-1) % n; snd_play(S_UI, .6f); } if (in.dn) { s = (s+1) % n; snd_play(S_UI, .6f); } if (in.b || in.start_p) { save_write(); snd_play(S_UIOK, .7f); return true; } return false;
}
static bool controls(void) {
    static const char *R[][2] = { {"LEFT STICK", "MOVE"}, {"RIGHT STICK", "LOOK"}, {"LEFT Z", "AIM"}, {"RIGHT Z", "FIRE"}, {"RB", "RELOAD"}, {"RA", "SWAP GUN"}, {"LA", "USE / BUY / REPAIR"}, {"LB", "KNIFE"}, {"RIGHT START", "GRENADE"}, {"LEFT START", "PAUSE"}, {"LEFT STICK FORWARD", "SPRINT"} };
    static const char *O[][2] = { {"D-PAD", "MOVE"}, {"STICK", "LOOK"}, {"L", "AIM"}, {"Z", "FIRE"}, {"A", "USE / RELOAD"}, {"B", "SWAP GUN"}, {"C DOWN", "KNIFE"}, {"C LEFT", "GRENADE"}, {"START", "PAUSE"}, {"", ""}, {"HOLD THE LEFT AND MIDDLE GRIPS", ""} };
    hud_flush(); hud_2d(); fill(48, 18, 272, 224, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_WHITE, 1, 160, 38, two_pads ? "TWO CONTROLLERS" : "ONE CONTROLLER"); int n = two_pads ? ARRAY_LEN(R) : ARRAY_LEN(O); for (int i = 0; i < n; i++) { const char **r = two_pads ? R[i] : O[i]; txt(F_SMALL, COL_YEL, 0, 66, 54+i*12, "%s", r[0]); txt(F_SMALL, COL_WHITE, 2, 254, 54+i*12, "%s", r[1]); }
    txt(F_SMALL, COL_GREY, 1, 160, 206, two_pads ? "L = LEFT PAD   R = RIGHT PAD" : "A SECOND PAD GIVES TWO STICKS"); txt(F_SMALL, COL_GREY, 1, 160, 218, "B  BACK"); return in.b || in.start_p || in.a;
}
static bool records(void) { hud_flush(); hud_2d(); fill(58, 40, 262, 200, RGBA32(12, 10, 16, 205)); txt(F_MED, COL_WHITE, 1, 160, 62, "RECORDS"); static const char *L[] = { "BEST ROUND", "BEST POINTS", "KILLS", "HEADSHOTS", "SHIFTS WORKED", "GUN RUN", "NIGHT EXPRESS", "HIGH LINE", "HIGH LINE WAVE" }; uint32_t v[] = { sv.best_round, sv.best_points, sv.kills, sv.heads, sv.games, sv.best_range*10, sv.best_train*10, sv.best_line*10, sv.best_wave }; for (int i = 0; i < 9; i++) { txt(F_SMALL, COL_GREY, 0, 78, 78+i*12, "%s", L[i]); txt(F_SMALL, COL_YEL, 2, 242, 78+i*12, "%lu", v[i]); } txt(F_SMALL, COL_GREY, 1, 160, 188, "B  BACK"); return in.b || in.a || in.start_p; }
static void logo(float y) { hud_2d(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_alphacompare(128); rdpq_mode_blender(0); rdpq_mode_filter(FILTER_POINT); rdpq_mode_end(); rdpq_sprite_blit(spr[SP_LOGO], 160-(sv.wide ? 96 : 128), y, &(rdpq_blitparms_t){ .scale_x = sv.wide ? 1 : 4/3.f }); }
static bool pick(int *s, int n) { if (in.up) { *s = (*s+n-1) % n; snd_play(S_UI, .6f); } if (in.dn) { *s = (*s+1) % n; snd_play(S_UI, .6f); } if (in.a || in.start_p) { snd_play(S_UIOK, .8f); return true; } return false; }

void menu_title(void) {
    static int s; int page = 0; snd_music(MUS_MENU); demo_begin(); diag_reset(); frame_dt();
    for (;;) {
        gfx_begin(); float dt = frame_dt(); input_update(dt); prof_t = TICKS_READ(); demo_step(dt); PROF(PR_SIM); snd_update(); game_draw(); int go = -1;
        if (page == 0) {
            static const char *M[] = { "START SHIFT", "TWO PLAYERS", "HIGH LINE", "NIGHT EXPRESS", "SHOOTING RANGE", "OPTIONS", "CONTROLS", "RECORDS", "BENCHMARK", "LAST RESULTS" }; int n = diag_have() ? 10 : 9; logo(10); for (int i = 0; i < n; i++) row(i, s, 97+i*12.3f, M[i], NULL); txt(F_SMALL, two_pads ? COL_GREEN : COL_YEL, 0, SAFEX+2, 224, two_pads ? "TWO CONTROLLERS READY" : "ONE CONTROLLER"); txt(F_SMALL, COL_GREY, 2, SCRW-SAFEX-2, 224, "V%d", BUILD); if (pick(&s, n)) go = s < 2 ? s : s == 2 ? 30 : s-1;
        } else if (page == 4) {
            static int q; static const char *M[] = { "GUN RUN", "FREE PRACTICE", "BACK" }; logo(22); for (int i = 0; i < 3; i++) row(i, q, 118+i*19, M[i], NULL); static const char *T[] = { "60 SECONDS  A NEW GUN EVERY 5 HITS", "ALL 12 GUNS  NO CLOCK", "" }; txt(F_SMALL, COL_GREY, 1, 160, 184, "%s", T[q]); if (q == 0 && sv.best_range) txt(F_SMALL, COL_YEL, 1, 160, 198, "BEST %d", sv.best_range*10);
            if (in.b) page = 0; else if (pick(&q, 3)) { if (q == 2) page = 0; else go = 10+q; }
        } else if (page == 5) {
            static int q; static const char *M[] = { "ZOMBIES", "BATTLE", "CONTROLLERS", "BACK" }; int n = duo_ready(); char v[8] = "", w[48] = "PLUG IN A SECOND CONTROLLER"; if (n > 1) duo_names(v, w); logo(22); for (int i = 0; i < 4; i++) row(i, q, 108+i*17, M[i], i == 2 && n > 1 ? v : NULL);
            txt(F_SMALL, n > 1 ? COL_GREEN : COL_YEL, 1, 160, 181, "%s", w); if (n > 1) txt(F_SMALL, COL_GREY, 1, 160, 194, "TWO FOR TWO STICKS OR ONE WITH THE D-PAD"); if (sv.best_coop) txt(F_SMALL, COL_YEL, 1, 160, 207, "BEST ROUND %d", sv.best_coop);
            if (q == 2 && n > 1 && (in.lf || in.rt || in.a || in.start_p)) { duo_split(in.lf ? -1 : 1); snd_play(S_UI, .8f); in.a = in.start_p = false; }
            if (in.b) page = 0; else if (pick(&q, 4)) { if (q == 3) page = 0; else if (q == 1) page = 6; else if (q == 0 && n > 1) go = 20; else if (q == 0) snd_play(S_DENY, .5f); }
        } else if (page == 6) { logo(18); int r = duel_menu(); if (r == 2) page = 5; if (r == 1) go = 21;
        } else if (page == 1 ? options() : page == 2 ? controls() : records()) page = 0;
        gfx_end(); snd_update(); if (go < 0) continue; if (go == 1) { page = 5; continue; } if (go == 3) { page = 4; continue; } if (go >= 4 && go <= 6) { page = go-3; continue; }
        if (go == 0) { snd_stop_all(); game_run(false); } if (go == 20) { snd_stop_all(); game_run(true); } if (go == 21) { snd_stop_all(); duel_run(); } if (go == 10 || go == 11) { snd_stop_all(); range_run(go == 11); } if (go == 2) { snd_stop_all(); train_run(); } if (go == 30) { snd_stop_all(); line_run(); } if (go == 7) { snd_stop_all(); diag_bench(); diag_results(); } if (go == 8) diag_results(); snd_music(MUS_MENU); demo_begin(); diag_reset(); frame_dt();
    }
}
int menu_pause(void) {
    static int s, page; if (page) { if (page == 1 ? options() : controls()) page = 0; return 0; } hud_flush(); hud_2d(); fill(96, 62, 224, 178, RGBA32(12, 10, 16, 205)); static const char *M[] = { "RESUME", "OPTIONS", "CONTROLS", "QUIT" }; txt(F_MED, COL_CYAN, 1, 160, 84, "PAUSED"); for (int i = 0; i < 4; i++) row(i, s, 108+i*19, M[i], NULL); if (in.b) return 1; if (in.start_p && !in.a) { s = 0; return 1; }
    if (pick(&s, 4)) { if (s == 0) return 1; if (s == 3) { s = 0; return 2; } page = s; } return 0;
}
void menu_over(void) {
    int r = gm.round, k = pl.kills, h = pl.heads, p = pl.points; bool best = r > sv.best_round; if (best) sv.best_round = r; if (p > sv.best_points) sv.best_points = p; sv.kills += k; sv.heads += h; sv.games++; save_write(); snd_stop_all(); snd_music(MUS_OVER); snd_say(S_VOVER, 1); demo_begin(); gm.round = r; float t = 0;
    for (;;) {
        gfx_begin(); float dt = frame_dt(); t += dt; input_update(dt); demo_step(dt); snd_update(); game_draw(); hud_2d(); fill(sv.wide ? 52 : 30, 40, sv.wide ? 268 : 290, 200, RGBA32(12, 10, 16, 190)); txt(F_MED, COL_RED, 1, 160, 64, "SHIFT OVER"); txt(F_MED, COL_WHITE, 1, 160, 90, "YOU LASTED %d ROUND%s", r, r == 1 ? "" : "S"); if (best) txt(F_SMALL, COL_YEL, 1, 160, 106, "NEW BEST"); txt(F_SMALL, COL_GREY, 0, 84, 128, "KILLS"); txt(F_SMALL, COL_WHITE, 2, 236, 128, "%d", k); txt(F_SMALL, COL_GREY, 0, 84, 143, "HEADSHOTS"); txt(F_SMALL, COL_WHITE, 2, 236, 143, "%d", h); txt(F_SMALL, COL_GREY, 0, 84, 158, "POINTS"); txt(F_SMALL, COL_WHITE, 2, 236, 158, "%d", p);
        if (t > 1.2f) txt(F_SMALL, COL_YEL, 1, 160, 186, "A  CONTINUE"); gfx_end(); snd_update(); if (t > 1.2f && (in.a || in.start_p)) return;
    }
}
