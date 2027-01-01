// Title, who is cooking, which kitchen, options, how to play. Behind the menus a kitchen run by CPU chefs carries on working.
#include "game.h"
static int page; static float mt; static int sel; enum { PG_TITLE, PG_LOBBY, PG_KITCHEN, PG_OPTIONS, PG_HELP };
static struct { bool in; uint8_t who, team; float cheer; } seat[4]; static int ncpu; static bool versus; static int kit[2];
static void demo_begin(void) {
    static const uint8_t TOUR[] = {0, 3, 7, 10, 5, 11, 1}; static int n; su.demo = true; su.solo = false; su.nch = 4; su.level = TOUR[n++ % ARRAY_LEN(TOUR)]; for (int i = 0; i < 4; i++) { su.pad[i] = -1; su.who[i] = (i*3+n) & 7; } game_begin(); srand(TICKS_READ());
}
static bool pick(int *s, int n) { if (any.up) { *s = (*s+n-1) % n; snd_play(S_MOVE, .6f); } if (any.dn) { *s = (*s+1) % n; snd_play(S_MOVE, .6f); } if (any.a || any.start) { snd_play(S_OK, .8f); return true; } return false; }

bool menu_options(void) {
    static int s; hud_2d(); panel(56, 22, 264, 218, COL_PANEL); txts(F_MED, COL_YEL, 1, 160, 44, 1, "OPTIONS"); char v[20]; static const char *OO[] = { "OFF", "ON" }, *DG[] = { "OFF", "FPS", "FULL" }, *CP[] = { "SLOW", "STEADY", "KEEN" }; int n = 0, d = any.rt || any.a ? 1 : any.lf ? -1 : 0; float y = 64;
    #define OPT(name, text, field, lo, hi) do { bool on = n == s; txt(F_SMALL, on ? COL_YEL : COL_WHITE, 0, 76, y, "%s", name); txt(F_SMALL, on ? COL_CYAN : COL_GREY, 2, 244, y, "%s", text); if (on && d) { int q = sv.field+d; if (any.a && q > (hi)) q = lo; sv.field = CLAMPF(q, lo, hi); snd_play(S_MOVE, .8f); } n++; y += 15; } while (0)
    OPT("PICTURE", sv.wide ? "16:9" : "4:3", wide, 0, 1); sprintf(v, "%d", sv.music); OPT("MUSIC", v, music, 0, 10); sprintf(v, "%d", sv.sfx); OPT("SOUND EFFECTS", v, sfx, 0, 10); OPT("RUMBLE", OO[sv.rumble], rumble, 0, 1); OPT("CPU CHEFS", CP[sv.cpu], cpu, 0, 2); OPT("ALL KITCHENS OPEN", OO[sv.unlock], unlock, 0, 1); OPT("FRAME LIMIT", sv.cap30 ? "30" : "60", cap30, 0, 1); OPT("SHOW FPS", DG[sv.diag], diag, 0, 2);
    txt(F_SMALL, COL_GREY, 1, 160, 207, "LEFT / RIGHT  CHANGE     B  BACK"); if (any.up) { s = (s+n-1) % n; snd_play(S_MOVE, .6f); } if (any.dn) { s = (s+1) % n; snd_play(S_MOVE, .6f); } if (any.b || any.start) { save_write(); snd_play(S_CANCEL, .7f); return true; } return false;
}
static bool help(void) {
    static int pg; hud_2d(); panel(34, 20, 286, 220, COL_PANEL); txts(F_MED, COL_YEL, 1, 160, 41, 1, pg ? "HOW TO COOK" : "CONTROLS");
    if (!pg) {
        static const char *R[][2] = { {"STICK", "WALK"}, {"A", "PICK UP / PUT DOWN"}, {"B", "CHOP OR WASH, ONE PRESS"}, {"B WITH FOOD", "THROW IT"}, {"B WITH EXTINGUISHER", "HOLD TO SPRAY"}, {"B EMPTY HANDED", "SHOUT"}, {"Z  OR  R", "DASH"}, {"C  OR  L", "SWAP CHEF, PLAYING ALONE"}, {"START", "PAUSE"} };
        for (int i = 0; i < ARRAY_LEN(R); i++) { txt(F_SMALL, COL_YEL, 0, 50, 61+i*15, "%s", R[i][0]); txt(F_SMALL, COL_WHITE, 2, 270, 61+i*15, "%s", R[i][1]); }
    } else {
        static const struct { uint8_t ic; const char *a, *b; } R[] = { {IC_RAW+I_TOMATO, "TAKE FOOD FROM A CRATE, CHOP IT", "ON A BOARD. CHEFS KEEP CHOPPING ALONE"}, {IC_POT, "THREE PIECES MAKE A POT OF SOUP.", "PATTIES FRY IN PANS, CHIPS IN BASKETS"}, {IC_PLATE, "PUT EVERYTHING ON A PLATE AND TAKE", "IT TO THE YELLOW ARROWS"}, {IC_COIN, "OLDEST ORDER FIRST: TIPS GROW TO X4.", "A LOST ORDER COSTS 15 AND THE STREAK"}, {IC_EXT, "TAKE FOOD OFF THE HEAT BEFORE IT BURNS.", "THE EXTINGUISHER PUTS OUT FIRES"} };
        for (int i = 0; i < ARRAY_LEN(R); i++) { pic(R[i].ic, 54, 66+i*28, 1.2f, COL_WHITE); txt(F_SMALL, COL_WHITE, 0, 68, 64+i*28, "%s", R[i].a); txt(F_SMALL, COL_GREY, 0, 68, 76+i*28, "%s", R[i].b); }
    } txt(F_SMALL, COL_GREY, 1, 160, 211, pg ? "A  CONTROLS     B  BACK" : "A  HOW TO COOK     B  BACK"); if (any.a || any.lf || any.rt) { pg ^= 1; snd_play(S_MOVE, .7f); } if (any.b || any.start) { pg = 0; snd_play(S_CANCEL, .7f); return true; } return false;
}

// ------------------------------------------------------------------ who is cooking
static bool taken(int who, int me) { for (int i = 0; i < 4; i++) if (i != me && seat[i].in && seat[i].who == who) return true; return false; }
static int humans(void) { int n = 0; for (int i = 0; i < 4; i++) n += seat[i].in; return n; }
static color_t seat_col(int i) { return versus ? PCOL[seat[i].team] : PCOL[i]; }
static int cpu_who(int k) { for (int q = 0; q < 8; q++) { int who = (q+3) & 7; if (!taken(who, -1) && !k--) return who; } return 0; }
static void seats_make(void) {       // turns the lobby into chefs
    su.demo = false; su.solo = false; for (int i = 0; i < 4; i++) su.pad[i] = -1; int h = humans();
    if (!versus) { int n = 0; for (int i = 0; i < 4; i++) if (seat[i].in) { su.pad[n] = i; su.who[n++] = seat[i].who; } int c = ncpu > 4-h ? 4-h : ncpu; for (int k = 0; k < c; k++) su.who[n++] = cpu_who(k); if (n == 1) { su.solo = true; su.pad[1] = su.pad[0]; su.who[1] = cpu_who(0); n = 2; } su.nch = n; return; }
    int cnt[2] = {0, 0}, c = 0; for (int i = 0; i < 4; i++) if (seat[i].in) { int t = seat[i].team; int s = t+2*cnt[t]++; su.pad[s] = i; su.who[s] = seat[i].who; } su.nch = cnt[0] > 1 || cnt[1] > 1 || ncpu ? 4 : 2; for (int s = 0; s < su.nch; s++) if (su.pad[s] < 0) su.who[s] = cpu_who(c++);
}
static void lobby_seat(int i, bool in) { seat[i].in = in; if (in) { seat[i].who = sv.last[i] & 7; while (taken(seat[i].who, i)) seat[i].who = (seat[i].who+1) & 7; int r = 0; for (int k = 0; k < 4; k++) r += k != i && seat[k].in && !seat[k].team; seat[i].team = r >= 2 || (r == 1 && humans() == 2); seat[i].cheer = 1; } }
static int lobby(float dt) {         // 0 stay, 1 on, -1 back
    int h = humans(), c = ncpu > 4-h ? 4-h : ncpu, k = 0; cam.at = V3(0, .55f, 0); cam.dist = 8; cam.pitch = .2f; cam.yaw = 0; cam.fov = 30; gfx_camera(); hud_2d(); float xw = sv.wide ? 1 : 1;
    txts(F_MED, COL_WHITE, 1, 160, 36, 1.15f, versus ? "RED AGAINST BLUE" : "WHO IS COOKING?"); int cpu[4]; for (int i = 0; i < 4; i++) cpu[i] = !seat[i].in && k < c ? k++ : -1;
    for (int i = 0; i < 4; i++) { float x = 160+(i-1.5f)*72; color_t col = seat[i].in ? seat_col(i) : cpu[i] >= 0 ? RGBA32(176, 168, 184, 255) : RGBA32(224, 208, 190, 255); panel(x-33*xw, 50, x+33*xw, 186, COL_INK); panel(x-32*xw, 51, x+32*xw, 185, col); fill(x-29, 72, x+29, 166, seat[i].in || cpu[i] >= 0 ? RGBA32(255, 248, 232, 255) : RGBA32(236, 224, 208, 255)); txt(F_SMALL, COL_WHITE, 1, x, 65, cpu[i] >= 0 ? "CPU" : "PLAYER %d", i+1);
        if (seat[i].in || cpu[i] >= 0) txts(F_MED, COL_WHITE, 1, x, 181, .9f, CHEFN[seat[i].in ? seat[i].who : cpu_who(cpu[i])]); else { txt(F_SMALL, COL_WHITE, 1, x, 118, pad[i].on ? "PRESS A" : "NO PAD"); if (pad[i].on) txt(F_SMALL, COL_WHITE, 1, x, 131, "TO JOIN"); } if (seat[i].in) { txts(F_MED, COL_WHITE, 1, x-24, 124, 1, "<"); txts(F_MED, COL_WHITE, 1, x+24, 124, 1, ">"); } }
    mode_model(); for (int i = 0; i < 4; i++) { seat[i].cheer = fmaxf(0, seat[i].cheer-dt); if (!seat[i].in && cpu[i] < 0) continue; int who = seat[i].in ? seat[i].who : cpu_who(cpu[i]); draw_chef_show(who, seat[i].in ? seat_col(i) : RGBA32(200, 196, 206, 255), V3((i-1.5f)*72/SCRW*2*8*tanf(15*PI/180)*16/9, .02f, 0), .35f*fm_sinf(mt*1.3f+i), mt+i*.6f, 1, seat[i].cheer > 0 ? 1 : 0); }
    hud_2d(); if (!h) txt(F_SMALL, COL_WHITE, 1, 160, 203, "PRESS A TO JOIN     B  BACK"); else { txts(F_MED, COL_YEL, 1, 160, 205, 1, "START  CHOOSE KITCHEN"); txt(F_SMALL, COL_WHITE, 1, 160, 219, versus ? "Z SWAP SIDE   C %s CPU TEAMMATES" : "C  CPU HELPERS: %s   B LEAVE", versus ? (ncpu ? "DROP" : "ADD") : (const char *[]){ "NONE", "1", "2", "3" }[c]); if (!versus && h == 1 && !c) txt(F_SMALL, COL_WHITE, 1, 160, 46, "ALONE YOU RUN TWO CHEFS AND SWAP"); }
    bool was = h > 0; for (int i = 0; i < 4; i++) {
        Pad *p = &pad[i]; if (!p->on && seat[i].in) { seat[i].in = false; continue; } if (!seat[i].in) { if (p->a || (p->start && !was)) { lobby_seat(i, true); snd_play(S_JOIN, .8f); snd_play(S_VOICE+seat[i].who*3, .8f); } continue; }
        if (p->lf || p->rt) { do seat[i].who = (seat[i].who+(p->rt ? 1 : 7)) & 7; while (taken(seat[i].who, i)); sv.last[i] = seat[i].who; snd_play(S_MOVE, .7f); snd_play(S_VOICE+seat[i].who*3, .7f); } if (p->a) { seat[i].cheer = 1; snd_play(S_VOICE+seat[i].who*3+2, .8f); } if (p->dash && versus) { seat[i].team ^= 1; snd_play(S_MOVE, .8f); }
        if (p->c) { ncpu = versus ? !ncpu : (c+1) % (5-h); snd_play(S_MOVE, .8f); } if (p->b) { seat[i].in = false; snd_play(S_CANCEL, .7f); } if (p->start && was) { int r = 0; for (int q = 0; q < 4; q++) r += seat[q].in && !seat[q].team; if (versus && (r > 2 || humans()-r > 2)) { snd_play(S_DENY, .8f); continue; } save_write(); snd_play(S_OK, .9f); return 1; }
    } if (!was && any.b) { snd_play(S_CANCEL, .7f); return -1; } return 0;
}

// ------------------------------------------------------------------ which kitchen: the kitchen itself is the picture
static bool open_(int l) { return versus || sv.unlock || l == 0 || sv.star[l-1] > 0; }
static void show(void) { su.level = (versus ? ncoop : 0)+kit[versus]; game_begin(); gm.count = 0; }
static int kitchen(float dt) {
    int n = versus ? nlevel-ncoop : ncoop, *k = &kit[versus], l = su.level; const LevelDef *d = LV(l); bool op = open_(l); gm.clock += dt; draw_update(dt); gfx_camera(); draw_kitchen(); hud_2d(); panel(32, 164, 288, 222, COL_PANEL); char b[40]; sprintf(b, "%d. %s", *k+1, d->name); txts(F_MED, op ? COL_YEL : COL_GREY, 1, 160, 183, 1.1f, b);
    if (!op) { panel(84, 96, 236, 128, COL_PANEL); txt(F_SMALL, COL_WHITE, 1, 160, 109, "LOCKED"); txt(F_SMALL, COL_GREY, 1, 160, 122, "EARN A STAR IN %s", LV(l-1)->name); } txt(F_SMALL, COL_WHITE, 1, 160, 196, "%s", d->hint);
    if (!versus) { const short *t = star_table(l, su.nch, su.solo); for (int i = 0; i < 3; i++) pic(IC_STAR, 48+i*16, 176, .8f, i < sv.star[l] ? COL_WHITE : RGBA32(96, 76, 104, 255)); if (sv.best[l]) txt(F_SMALL, COL_GREEN, 2, 278, 180, "BEST %d", sv.best[l]); txt(F_SMALL, COL_GREY, 1, 160, 209, "%d     %d     %d", t[0], t[1], t[2]); int s = 0; for (int i = 0; i < ncoop; i++) s += sv.star[i]; panel(SAFEX, SAFEY, SAFEX+56, SAFEY+20, COL_PANEL); pic(IC_STAR, SAFEX+12, SAFEY+10, .8f, COL_WHITE); txt(F_SMALL, COL_WHITE, 0, SAFEX+22, SAFEY+14, "%d/%d", s, ncoop*3); }
    for (int i = 0; i < n; i++) { float x = 160+(i-(n-1)*.5f)*11; fill(x-3, 214, x+3, 218, i == *k ? COL_YEL : sv.star[i] && !versus ? COL_GREEN : RGBA32(150, 132, 160, 255)); }
    panel(SCRW-SAFEX-104, SAFEY, SCRW-SAFEX, SAFEY+20, COL_PANEL); txt(F_SMALL, COL_WHITE, 1, SCRW-SAFEX-52, SAFEY+14, "A COOK    B BACK"); txts(F_BIG, COL_YEL, 1, 28-2*fm_sinf(mt*6), 122, 1, "<"); txts(F_BIG, COL_YEL, 1, 292+2*fm_sinf(mt*6), 122, 1, ">");
    if (any.lf || any.rt) { *k = (*k+(any.rt ? 1 : n-1)) % n; snd_play(S_MOVE, .8f); show(); } if (any.b) { snd_play(S_CANCEL, .7f); return -1; } if (any.a || any.start) { if (op) { snd_play(S_OK, .9f); return 1; } snd_play(S_DENY, .8f); } return 0;
}

void menu_main(void) {
    page = PG_TITLE; demo_begin(); diag_reset(); frame_dt(); float age = 0;
    for (;;) {
        bool flat = page == PG_LOBBY; gfx_begin(flat ? RGBA32(250, 222, 166, 255) : RGBA32(0, 0, 0, 0)); float dt = frame_dt(); mt += dt; input_update(); snd_music(MUS_MENU, false); prof_t = TICKS_READ(); int go = -1;
        if (page == PG_LOBBY) { int r = lobby(dt); if (r > 0) { seats_make(); page = PG_KITCHEN; show(); } if (r < 0) { page = PG_TITLE; sel = 0; demo_begin(); } }
        else if (page == PG_KITCHEN) { int r = kitchen(dt); if (r > 0) go = 0; if (r < 0) page = PG_LOBBY; }
        else {
            age += dt; if (age > 50 && page == PG_TITLE) { age = 0; demo_begin(); } game_step(dt, true); if (w.left < 5) w.left = 100; PROF(PR_SIM); gfx_camera(); draw_kitchen(); hud_2d();
            if (page == PG_TITLE) {
                static const char *M[] = { "COOK TOGETHER", "VERSUS", "HOW TO PLAY", "OPTIONS", "BENCHMARK", "LAST RESULTS" }; int n = diag_have() ? 6 : 5; logo(18, mt); if (diag_stopped()) txt(F_SMALL, COL_WHITE, 1, 160, 97, "BENCHMARK STOPPED AT: %s", diag_stopped()); panel(92, 102, 228, 110+n*19, COL_PANEL); for (int i = 0; i < n; i++) txts(F_MED, i == sel ? COL_YEL : COL_WHITE, 1, 160, 121+i*19, i == sel ? 1.04f+.03f*fm_sinf(mt*7) : .88f, M[i]); int on = 0; for (int i = 0; i < 4; i++) on += pad[i].on; panel(SAFEX, 206, SAFEX+62, 222, COL_PANEL); txt(F_SMALL, COL_WHITE, 0, SAFEX+6, 218, on == 1 ? "1 PAD" : "%d PADS", on); panel(SCRW-SAFEX-30, 206, SCRW-SAFEX, 222, COL_PANEL); txt(F_SMALL, COL_WHITE, 1, SCRW-SAFEX-15, 218, "V%d", BUILD);
                if (pick(&sel, n)) { if (sel < 2) { versus = sel == 1; memset(seat, 0, sizeof seat); for (int i = 0; i < 4; i++) if (pad[i].a || pad[i].start) lobby_seat(i, true); page = PG_LOBBY; } if (sel == 2) page = PG_HELP; if (sel == 3) page = PG_OPTIONS; if (sel == 4) go = 1; if (sel == 5) go = 2; }
            } else if (page == PG_HELP ? help() : menu_options()) page = PG_TITLE;
        }
        snd_update(); gfx_end(); if (go == 0) { int r = 2; while (r) { if (r == 1) { kit[0]++; su.level++; } r = game_run(); } show(); snd_stop_all(); diag_reset(); frame_dt(); } if (go > 0) { snd_stop_all(); if (go == 1) diag_bench(); diag_results(); demo_begin(); diag_reset(); frame_dt(); }
    }
}
