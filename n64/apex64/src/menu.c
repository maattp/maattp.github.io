// Title flow, showroom, career. Every screen shares one 3D showroom behind it.
#include "game.h"
#include "maps_gen.h"
typedef struct { const char *name, *info; int track, laps, maxr; float skill; int prize[3]; uint8_t riv[5]; } Event;
static const Event EV[NEVENTS] = {
  { "SUNDAY CUP", "First steps. Any slow car.", 0, 2, 300, .76f, {5000, 2500, 1200}, {0, 1, 0, 0, 1} },
  { "DAWN PASS SPRINT", "Early start, thin air.", 1, 1, 320, .80f, {7000, 3500, 1500}, {1, 0, 1, 2, 1} },
  { "RIVIERA CLUBMAN", "Sports coupes by the sea.", 2, 2, 345, .84f, {10000, 5000, 2000}, {2, 1, 2, 2, 1} },
  { "EXPRESSWAY RUN", "Turbos on the expressway.", 3, 2, 380, .87f, {15000, 7000, 3000}, {3, 2, 5, 3, 2} },
  { "ALPINE TROPHY", "Four driven wheels advised.", 1, 2, 420, .90f, {20000, 9000, 4000}, {3, 5, 3, 5, 3} },
  { "MUSCLE & MACHINES", "Power against precision.", 0, 3, 460, .92f, {28000, 12000, 5000}, {4, 5, 4, 6, 4} },
  { "SUPERCAR SOLARA", "Exotics only, realistically.", 2, 3, 560, .95f, {40000, 18000, 8000}, {6, 6, 5, 6, 6} },
  { "APEX GRAND FINAL", "Prototypes under neon.", 3, 5, 999, .97f, {90000, 40000, 15000}, {7, 7, 6, 7, 7} },
  { "LAKE LOUISE CLASSIC", "Invitational. Once round is not enough.", 4, 3, 360, .86f, {14000, 6500, 2800}, {2, 3, 5, 2, 3} },
  { "EMERALD CITY GP", "Invitational. Over the hill and under it.", 5, 3, 520, .93f, {32000, 14000, 6000}, {6, 5, 4, 6, 5} },
  { "SAUBLE SUMMER CUP", "Invitational. Mind the sand.", 6, 3, 420, .89f, {20000, 9000, 4000}, {4, 3, 5, 2, 4} },
};
static const uint8_t RIVALS[NCARS][5] = { {1,0,2,1,0}, {0,2,1,2,0}, {1,3,2,1,3}, {5,2,4,3,5}, {5,3,4,5,3}, {3,4,6,5,4}, {5,6,4,6,5}, {7,6,7,7,6} };
static const char *DRV[] = { "FF", "FR", "MR", "4WD" };

static joypad_buttons_t pr; static int dx, dy; static float T;
static CarLook look; static CarPose pose; static int show_car = -1; static uint32_t show_paint; static float swap_t, camx;

static void show(int car, uint32_t paint) {
    if (car == show_car && paint == show_paint) return;
    if (car != show_car) { rspq_wait(); if (show_car >= 0) car_models_free(); swap_t = 0; }
    show_car = car; show_paint = paint; rspq_wait(); car_look_init(&look, car, paint);
}

static void poll(bool second) {                         // second: the other controller works too
    joypad_poll(); pr = joypad_get_buttons_pressed(JOYPAD_PORT_1); joypad_inputs_t in = joypad_get_inputs(JOYPAD_PORT_1);
    if (second) { joypad_inputs_t q = joypad_get_inputs(JOYPAD_PORT_2); pr.raw |= joypad_get_buttons_pressed(JOYPAD_PORT_2).raw; in.btn.raw |= q.btn.raw; if (abs(q.stick_x) > abs(in.stick_x)) in.stick_x = q.stick_x; if (abs(q.stick_y) > abs(in.stick_y)) in.stick_y = q.stick_y; }
    static int lx, ly, rx, ry; int x = (in.stick_x > 42 || in.btn.d_right)-(in.stick_x < -42 || in.btn.d_left), y = (in.stick_y < -42 || in.btn.d_down)-(in.stick_y > 42 || in.btn.d_up);
    rx = x == lx ? rx+1 : 0; ry = y == ly ? ry+1 : 0; dx = x && (rx == 0 || (rx > 12 && rx % 4 == 0)) ? x : 0; dy = y && (ry == 0 || (ry > 12 && ry % 4 == 0)) ? y : 0; lx = x; ly = y;
    if (dx || dy) snd_sfx(SFX_MOVE, .6f); if (pr.a || pr.start) snd_sfx(SFX_OK, .7f); if (pr.b) snd_sfx(SFX_BACK, .7f);
}

// the showroom: dark hall, light bars, car on a polished floor
static void stage(float side, float dist) {
    T += 1/30.f; swap_t += 1/30.f; trk.inf = &TRACKS[0]; trk.sun = (vec3){{.35f, .85f, .40f}}; camx += (side-camx)*.12f;
    gfx_begin();
    rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE);
    static const float gr[4][4] = { {0, .05f, .06f, .09f}, {96, .17f, .18f, .24f}, {150, .32f, .33f, .39f}, {240, .05f, .05f, .07f} };
    for (int i = 0; i < 3; i++) {
        float a[6] = {0, gr[i][0], gr[i][1], gr[i][2], gr[i][3], 1}, b[6] = {320, gr[i][0], gr[i][1], gr[i][2], gr[i][3], 1}, c[6] = {0, gr[i+1][0], gr[i+1][1], gr[i+1][2], gr[i+1][3], 1}, d[6] = {320, gr[i+1][0], gr[i+1][1], gr[i+1][2], gr[i+1][3], 1};
        rdpq_triangle(&TRIFMT_SHADE, a, b, c); rdpq_triangle(&TRIFMT_SHADE, b, c, d);
    }
    for (int i = 0; i < 5; i++) { float x = 330-i*88-fm_fmodf(T*7, 88); slant(x, 14+i*3, x+58, 18+i*3, 10, RGBA32(200, 214, 240, 20)); }
    gfx_clear_z();
    rdpq_mode_begin(); rdpq_set_mode_standard(); rdpq_mode_persp(true); rdpq_mode_filter(FILTER_BILINEAR); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_antialias(AA_STANDARD); rdpq_mode_zbuf(true, true); rdpq_mode_end();
    const CarGeo *g = &CAR_GEO[show_car]; float a = T*.42f+.6f, in = fminf(1, swap_t*2.4f); in = 1-(1-in)*(1-in)*(1-in);
    float d = dist*(.62f+g->len*.085f); cam.fov = 34; cam.roll = 0; cam.pos = (vec3){{0, 1.75f, -d}}; cam.target = (vec3){{0, .62f, 0}};
    cam.pos.x = cam.target.x = camx; gfx_camera(&cam); t3d_fog_set_enabled(false); t3d_fog_set_range(2000, 3000);
    memset(pose.ground_n, 0, 12); pose.pos = (vec3){{(1-in)*7, 0, 0}}; pose.yaw = a; pose.pitch = pose.roll = 0; pose.light = 1; pose.steer = .32f; pose.speed = 0; for (int i = 0; i < 4; i++) pose.spin[i] = -(1-in)*20;
    static const uint8_t am[4] = {124, 128, 140, 255}, su[4] = {215, 212, 206, 255}, am2[4] = {60, 62, 70, 255}, su2[4] = {80, 80, 80, 255};
    car_env(4, a*20); gfx_mirror = true; car_draw(&look, &pose, 0, false, am2, su2, false, true); gfx_mirror = false;
    // translucent floor over the mirrored car
    float I[9] = {1,0,0, 0,1,0, 0,0,1}; T3DMat4FP *m = gfx_mat(); gfx_mat_trs(m, I, (vec3){{0,0,0}}, .5f); t3d_matrix_push(m); t3d_fog_set_enabled(false);
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_fog(0); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_zbuf(false, false); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(AA_NONE); rdpq_mode_dithering(DITHER_SQUARE_SQUARE); rdpq_mode_end();
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT); T3DVertPacked *v = gfx_verts(50); quad_vert(v, 0, (vec3){{0,0,0}}, 0, 0, 0x5A5E6CA0); quad_vert(v, 49, (vec3){{0,0,0}}, 0, 0, 0);
    for (int i = 0; i < 24; i++) { float q = i*2*PI/24, sn = fm_sinf(q), cs = fm_cosf(q); quad_vert(v, 1+i, (vec3){{sn*2.9f, 0, cs*2.9f}}, 0, 0, 0x363844C0); quad_vert(v, 25+i, (vec3){{sn*7, 0, cs*7}}, 0, 0, 0x0C0C1200); }
    t3d_vert_load(v, 0, 50); for (int i = 0; i < 24; i++) { int j = (i+1) % 24; t3d_tri_draw(0, 1+i, 1+j); t3d_tri_draw(1+i, 25+i, 1+j); t3d_tri_draw(1+j, 25+i, 25+j); } t3d_tri_sync();
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_end(); rdpq_sprite_upload(TILE0, spr_shadow, NULL); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_NO_LIGHT | T3D_FLAG_TEXTURED); car_shadow(&look, &pose, 190);
    t3d_matrix_pop(1); car_draw(&look, &pose, 0, true, am, su, false, true); t3d_fog_set_enabled(true); snd_update(); hud_2d();
}

static void head(const char *t, const char *sub) { slant(-20, 16, 178, 38, 16, RGBA32(222, 28, 30, 245)); slant(166, 16, 172, 38, 16, RGBA32(250, 250, 252, 230)); txt(F_MED, ST_WHITE, 0, 18, 32, "%s", t); if (sub) txt(F_SMALL, ST_WHITE, 0, 20, 52, "%s", sub); }
static void foot(const char *s) { fill(0, 215, 320, 240, RGBA32(0, 0, 0, 120)); txt(F_SMALL, ST_GREY, 1, 160, 226, "%s", s); }
static int rowh = 21;
static void item(int i, int sel, int y0, const char *s, const char *r) {
    int y = y0+i*rowh; bool on = i == sel; float w = on ? 6*fm_sinf(T*5)*.2f+6 : 0; slant(-20, y, 136+w, y+18, 9, on ? RGBA32(250, 250, 252, 235) : RGBA32(12, 12, 18, 170)); if (on) slant(-20, y, 10, y+18, 9, RGBA32(222, 28, 30, 255));
    txt(F_MED, on ? ST_DARK : ST_WHITE, 0, 24+w, y+14, "%s", s); if (r) txt(F_SMALL, on ? ST_DARK : ST_GREY, 2, 134+w, y+13, "%s", r);
}
static void credits(void) { txt(F_MED, ST_YEL, 2, 304, 32, "Cr %lu", sv.credits); }
static void bar(int x, int y, const char *n, float v, float add, const char *val) { txt(F_SMALL, ST_GREY, 0, x, y+6, "%s", n); fill(x+44, y, x+98, y+5, RGBA32(0, 0, 0, 160)); fill(x+44, y, x+44+(int)(54*fminf(1, v)), y+5, RGBA32(110, 206, 255, 240)); (void)add; txt(F_SMALL, ST_WHITE, 0, x+102, y+6, "%s", val); }
static void stats(int c, Tune t, int x, int y) {
    char b[24]; int hp = phys_hp(c, t), kg = phys_mass(c, t); fill(x-6, y-6, x+146, y+48, RGBA32(8, 8, 14, 150));
    sprintf(b, "%d hp", hp); bar(x, y, "POWER", hp/700.f, 0, b); sprintf(b, "%d kg", kg); bar(x, y+11, "WEIGHT", kg/1700.f, 0, b);
    sprintf(b, "%.2f g", CARS[c].grip+t.tyre*.045f+t.susp*.015f); bar(x, y+22, "GRIP", (CARS[c].grip+t.tyre*.045f-.8f)/.75f, 0, b); sprintf(b, "%d %s", phys_rating(c, t), DRV[CARS[c].drive]); bar(x, y+33, "RATING", phys_rating(c, t)/680.f, 0, b);
}
static void carname(int c, int y) { txt(F_SMALL, ST_GREY, 2, 304, y, "%d  %s", CARS[c].year, CARS[c].make); txt(F_BIG, ST_WHITE, 2, 304, y+24, "%s", CARS[c].name); }

static void swatches(int c, int sel, int y) { for (int i = 0; i < 6; i++) { uint32_t p = CARS[c].paint[i]; int x = 214+i*15; if (i == sel) fill(x-2, y-2, x+13, y+11, RGBA32(255, 255, 255, 255)); fill(x, y, x+11, y+9, RGBA32((p>>16) & 255, (p>>8) & 255, p & 255, 255)); } }

static void minimap(int id, int cx, int cy, float k) {
    rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_FLAT); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY);
    for (int ps = 0; ps < 2; ps++) {
        rdpq_set_prim_color(ps ? RGBA32(250, 250, 252, 255) : RGBA32(222, 28, 30, 255)); float w = ps ? 1.1f : 2.6f;
        for (int i = 0; i < 72; i++) { const signed char *p = MAPS[id][i], *q = MAPS[id][(i+1) % 72]; float x0 = cx+p[0]*k, y0 = cy+p[1]*k, x1 = cx+q[0]*k, y1 = cy+q[1]*k, ax = x1-x0, ay = y1-y0, l = sqrtf(ax*ax+ay*ay)+.01f; ax *= w/l; ay *= w/l;
            float A[2] = {x0-ay-ax*.4f, y0+ax-ay*.4f}, B[2] = {x0+ay-ax*.4f, y0-ax-ay*.4f}, C[2] = {x1-ay+ax*.4f, y1+ax+ay*.4f}, D[2] = {x1+ay+ax*.4f, y1-ax+ay*.4f}; rdpq_triangle(&TRIFMT_FILL, A, B, C); rdpq_triangle(&TRIFMT_FILL, B, C, D); }
    }
    float p = fm_fmodf(T*9, 72); const signed char *q = MAPS[id][(int)p]; fill(cx+q[0]*k-2, cy+q[1]*k-2, cx+q[0]*k+3, cy+q[1]*k+3, RGBA32(255, 206, 48, 255));
}

static bool pick_car(int *car, int *paint, const char *title) {
    for (;;) {
        poll(title[0] == 'P' && title[7] == '2'); if (dx) { *car = (*car+dx+NCARS) % NCARS; *paint = 0; } if (dy) *paint = (*paint+dy+6) % 6; if (pr.b) return false; if (pr.a || pr.start) return true;
        show(*car, CARS[*car].paint[*paint]); stage(-.25f, 7.9f); head(title, NULL); carname(*car, 62-14); swatches(*car, *paint, 82); stats(*car, (Tune){0}, 14, 168); txt(F_BIG, ST_WHITE, 0, 8, 130, "<"); txt(F_BIG, ST_WHITE, 2, 312, 130, ">"); foot(CARS[*car].blurb); gfx_end();
    }
}
static bool pick_track(int *t, int *laps, int *diff, bool trial, bool duel) {
    int row = 0; static const char *D1[] = {"RELAXED", "NORMAL", "EXPERT"}, *D2[] = {"NONE", "TWO"}; const char **D = duel ? D2 : D1; int nd = duel ? 2 : 3; char b[24];
    for (;;) {
        poll(false); if (dy) row = (row+dy+(trial ? 1 : 3)) % (trial ? 1 : 3); if (dx) { if (row == 0) *t = (*t+dx+NTRACKS) % NTRACKS; if (row == 1) *laps = CLAMPF(*laps+dx, 1, 9); if (row == 2) *diff = (*diff+dx+nd) % nd; }
        if (pr.b) return false; if (pr.a || pr.start) return true;
        const TrackInfo *i = &TRACKS[*t]; stage(1.6f, 10.5f); head(trial ? "TIME TRIAL" : "SELECT COURSE", NULL); fill(176, 50, 306, 206, RGBA32(8, 8, 14, 170)); minimap(*t, 241, 122, .52f); txt(F_MED, ST_WHITE, 1, 241, 194, "%s", i->name); txt(F_SMALL, ST_GREY, 1, 241, 64, "%s   %.2f km", i->place, i->len_km);
        item(0, row, 66, "COURSE", "< >"); if (!trial) { sprintf(b, "%d", *laps); item(1, row, 66, "LAPS", b); item(2, row, 66, "RIVALS", D[*diff]); } fmt_time(b, *save_best(*t)); txt(F_SMALL, ST_GREY, 0, 18, 146, "COURSE RECORD"); txt(F_MED, ST_YEL, 0, 18, 162, "%s", b); if (*save_best(*t)) txt(F_SMALL, ST_GREY, 0, 18, 174, "%s", CARS[*save_bestcar(*t)].name); foot(i->desc); gfx_end();
    }
}

static void go(RaceSetup *s, RaceResult *r) { snd_music(-1); rspq_wait(); car_models_free(); show_car = -1; *r = race_run(s); show_car = -1; snd_music(0); save_write(); }

static void notice(const char *a, const char *b) { snd_sfx(SFX_CASH, .9f); for (;;) { poll(false); if (pr.a || pr.b || pr.start) return; stage(0, 8.4f); slant(30, 84, 270, 146, 20, RGBA32(10, 10, 16, 220)); slant(30, 146, 270, 149, 1, RGBA32(222, 28, 30, 255)); txt(F_BIG, ST_YEL, 1, 160, 114, "%s", a); txt(F_SMALL, ST_WHITE, 1, 160, 134, "%s", b); foot("A  CONTINUE"); gfx_end(); } }

static void diagnostics(void) {
    int s = 0; for (;;) {
        bool h = diag_have(); int n = h ? 4 : 3; poll(false); if (dy) s = (s+dy+n) % n; if (pr.b || (pr.a && s == n-1)) return;
        if (s == 0 && (dx || pr.a)) sv.opt_diag = (sv.opt_diag+(dx ? dx : 1)+3) % 3;
        bool page = h && s == 2 && pr.a; if (s == 1 && pr.a) { int c = show_car; uint32_t p = show_paint; snd_music(-1); rspq_wait(); car_models_free(); show_car = -1; diag_bench(); snd_music(0); show(c, p); page = diag_have(); s = page ? 2 : 1; }
        if (page) { do { poll(false); diag_results(); } while (!pr.b && !pr.a && !pr.start); continue; }
        static const char *ov[] = {"OFF", "FPS", "FULL"}; const char *nm[] = {"READOUT", "BENCHMARK", h ? "LAST RESULT" : "BACK", "BACK"};
        stage(-1.75f, 10); head("DIAGNOSTICS", NULL); for (int i = 0; i < n; i++) item(i, s, 62, nm[i], i ? NULL : ov[sv.opt_diag]);
        txt(F_SMALL, ST_GREY, 0, 20, 190, "%s", diag_system()); foot(s == 0 ? "Frame rate shown while you drive" : s == 1 ? "Drives itself for about four minutes" : "A  SELECT      B  BACK"); gfx_end();
    }
}

static void options(void) {
    int s = 0; for (;;) {
        poll(false); if (dy) s = (s+dy+10) % 10; uint8_t *f[] = {&sv.opt_wide, &sv.opt_auto, &sv.opt_abs, &sv.opt_tcs, &sv.opt_assist, &sv.opt_mph}; int d = dx ? dx : pr.a ? 1 : 0;
        if (d) { if (s < 6) *f[s] ^= 1; else if (s == 6) { sv.opt_music = CLAMPF(sv.opt_music+d, 0, 10); snd_music(0); } else if (s == 7) sv.opt_sfx = CLAMPF(sv.opt_sfx+d, 0, 10); else if (s == 8) { if (pr.a) { diagnostics(); continue; } } else if (pr.a) { save_write(); return; } }
        if (pr.b) { save_write(); return; } stage(-1.75f, 10); head("OPTIONS", NULL); char m[8], x[8]; sprintf(m, "%d", sv.opt_music); sprintf(x, "%d", sv.opt_sfx);
        const char *n[] = {"SCREEN", "GEARBOX", "ABS", "TRACTION", "STEER AID", "SPEED", "MUSIC", "EFFECTS", "DIAGNOSTICS", "DONE"}, *v[] = {sv.opt_wide ? "16:9" : "4:3", sv.opt_auto ? "AUTO" : "MANUAL", sv.opt_abs ? "ON" : "OFF", sv.opt_tcs ? "ON" : "OFF", sv.opt_assist ? "ON" : "OFF", sv.opt_mph ? "MPH" : "KM/H", m, x, NULL, NULL}; rowh = 17; for (int i = 0; i < 10; i++) item(i, s, 42, n[i], v[i]); rowh = 21; foot("A gas  B brake  Z handbrake  L/R shift  C view/reset"); gfx_end();
    }
}

static void ensure_car(void) { while (!(sv.owned & (1<<sv.cur))) sv.cur = (sv.cur+1) % NCARS; show(sv.cur, CARS[sv.cur].paint[sv.paint[sv.cur]]); }

static void dealer(void) {
    int c = 0, p = 0, no = 0; for (;;) {
        poll(false); no -= no > 0; if (dx) { c = (c+dx+NCARS) % NCARS; p = 0; } if (dy) p = (p+dy+6) % 6; if (pr.b && sv.owned) return; bool own = sv.owned & (1<<c);
        if (pr.a) { if (own) { sv.cur = c; sv.paint[c] = p; save_write(); notice("RESPRAYED", CARS[c].name); return; } if (sv.credits >= CARS[c].price) { sv.credits -= CARS[c].price; sv.owned |= 1<<c; sv.cur = c; sv.paint[c] = p; memset(&sv.tune[c], 0, sizeof(Tune)); save_write(); notice("IT'S YOURS", CARS[c].name); return; } no = 45; }
        show(c, CARS[c].paint[p]); stage(-.25f, 7.9f); head("DEALERSHIP", NULL); credits(); carname(c, 50); swatches(c, p, 84); stats(c, (Tune){0}, 14, 168); slant(196, 186, 300, 208, 10, own ? RGBA32(40, 150, 70, 235) : RGBA32(222, 28, 30, 235)); if (own) txt(F_MED, ST_WHITE, 1, 252, 202, "OWNED"); else txt(F_MED, sv.credits >= CARS[c].price ? ST_WHITE : ST_GREY, 1, 252, 202, "Cr %d", CARS[c].price);
        if (no) txt(F_MED, ST_RED, 1, 160, 130, "NOT ENOUGH CREDITS"); foot(CARS[c].blurb); gfx_end();
    }
}

static void tuning(void) {
    static const char *N[] = {"ENGINE", "TYRES", "WEIGHT", "CHASSIS"}, *L[4][4] = {{"STOCK", "SPORT ECU", "BUILT", "RACE"}, {"STREET", "SPORT", "SEMI-SLICK", "SLICK"}, {"STOCK", "STAGE 1", "STAGE 2", "CARBON"}, {"STOCK", "SPORT", "COILOVER", "RACE"}}; int s = 0, no = 0;
    for (;;) {
        poll(false); no -= no > 0; if (dy) s = (s+dy+4) % 4; if (pr.b) return; int c = sv.cur; Tune *t = &sv.tune[c]; uint8_t *lv[] = {&t->engine, &t->tyre, &t->weight, &t->susp}; int cost = (int)((CARS[c].price*.10f+1200)*(*lv[s]+1)*(s == 0 ? 1.3f : s == 3 ? .7f : 1)/100)*100;
        if (pr.a) { if (*lv[s] >= 3) no = 30; else if (sv.credits >= cost) { sv.credits -= cost; (*lv[s])++; save_write(); snd_sfx(SFX_CASH, .8f); } else no = 45; }
        ensure_car(); stage(-1.5f, 9.4f); head("TUNE SHOP", CARS[c].name); credits(); for (int i = 0; i < 4; i++) item(i, s, 62, N[i], L[i][*lv[i]]); stats(c, *t, 14, 168); if (*lv[s] < 3) { txt(F_SMALL, ST_GREY, 2, 304, 176, "NEXT: %s", L[s][*lv[s]+1]); txt(F_MED, no ? ST_RED : ST_YEL, 2, 304, 194, "Cr %d", cost); } else txt(F_MED, ST_GREEN, 2, 304, 194, "FULLY TUNED"); foot(no ? "NOT ENOUGH CREDITS" : "A  BUY UPGRADE      B  BACK"); gfx_end();
    }
}

static void garage(void) { for (;;) { poll(false); if (pr.b) return; if (dx) do sv.cur = (sv.cur+dx+NCARS) % NCARS; while (!(sv.owned & (1<<sv.cur))); if (dy) sv.paint[sv.cur] = (sv.paint[sv.cur]+dy+6) % 6; if (pr.a || pr.start) { save_write(); return; } ensure_car(); stage(-.25f, 7.9f); head("GARAGE", NULL); credits(); carname(sv.cur, 50); swatches(sv.cur, sv.paint[sv.cur], 84); stats(sv.cur, sv.tune[sv.cur], 14, 168); foot("LEFT/RIGHT car    UP/DOWN paint    A drive this"); gfx_end(); } }

static void events(void) {
    static int s; for (;;) {
        poll(false); if (dy) s = (s+dy+NEVENTS) % NEVENTS; if (pr.b) return; const Event *e = &EV[s]; int open = 1; for (int i = 0; i < 8; i++) if (sv.cup[i] && sv.cup[i] <= 3) open = i+2;
        #define SHUT(k) ((k) < 8 && (k) >= open)                     // the invitationals are always open
        bool lock = SHUT(s); int rate = phys_rating(sv.cur, sv.tune[sv.cur]); bool fit = rate <= e->maxr;
        if (pr.a && !lock && fit) {
            RaceSetup r = { .mode = MODE_CAREER, .track = e->track, .laps = e->laps, .car = sv.cur, .ncars = 6, .paint = CARS[sv.cur].paint[sv.paint[sv.cur]], .tune = sv.tune[sv.cur], .skill = e->skill, .title = e->name }; for (int i = 0; i < 5; i++) r.rivals[i] = e->riv[i]; RaceResult q; go(&r, &q); ensure_car();
            if (!q.quit) { sv.races++; if (q.pos == 1) sv.wins++; uint8_t *cup = save_cup(s); if (!*cup || q.pos < *cup) *cup = q.pos; int pz = q.pos <= 3 ? e->prize[q.pos-1] : 500; sv.credits += pz; if (sv.credits > 9999999) sv.credits = 9999999; save_write(); char a[32], b[48]; sprintf(a, "Cr %d", pz); sprintf(b, "%s: finished %d%s", e->name, q.pos, q.pos == 1 ? "st" : q.pos == 2 ? "nd" : q.pos == 3 ? "rd" : "th"); notice(a, b); } continue;
        }
        ensure_car(); stage(2.2f, 11.5f); head("RACE EVENTS", NULL); credits(); int o = CLAMPF(s-2, 0, NEVENTS-6); for (int i = 0; i < 6; i++) { int k = i+o; int y = 46+i*20; bool on = k == s; slant(-20, y, 158, y+18, 9, on ? RGBA32(250, 250, 252, 235) : RGBA32(12, 12, 18, 180)); static const uint32_t med[] = {0x44444Cff, 0xFFCE30ff, 0xD0D4DCff, 0xC88040ff}; int cp = *save_cup(k) > 3 ? 0 : *save_cup(k); fill(8, y+5, 16, y+13, color_from_packed32(med[cp])); txt(F_SMALL, on ? ST_DARK : SHUT(k) ? ST_GREY : ST_WHITE, 0, 24, y+12, "%s", EV[k].name); }
        fill(182, 46, 308, 214, RGBA32(8, 8, 14, 175)); minimap(e->track, 245, 92, .34f); txt(F_SMALL, ST_WHITE, 1, 245, 142, "%s", TRACKS[e->track].name); txt(F_SMALL, ST_GREY, 1, 245, 153, "%d LAP%s", e->laps, e->laps > 1 ? "S" : ""); for (int i = 0; i < 3; i++) txt(F_SMALL, i ? ST_GREY : ST_YEL, 0, 196, 168+i*10, "%d.  Cr %d", i+1, e->prize[i]); if (e->maxr < 999) txt(F_SMALL, fit ? ST_GREEN : ST_RED, 0, 196, 204, "RATING %d / %d", rate, e->maxr); else txt(F_SMALL, ST_GREEN, 0, 196, 204, "OPEN CLASS");
        foot(lock ? "LOCKED - finish top 3 in the previous event" : !fit ? "YOUR CAR IS TOO FAST FOR THIS EVENT" : e->info); gfx_end();
    }
}

static void career(void) {
    int s = 0; if (!sv.owned) { notice("Cr 10,000", "Welcome. Buy your first car and win some races."); while (!sv.owned) dealer(); }
    for (;;) { poll(false); if (dy) s = (s+dy+4) % 4; if (pr.b) return; if (pr.a || pr.start) { if (s == 0) events(); else if (s == 1) dealer(); else if (s == 2) garage(); else tuning(); continue; }
        ensure_car(); stage(-1.4f, 9); static const char *n[] = {"RACE EVENTS", "DEALERSHIP", "GARAGE", "TUNE SHOP"}; head("CAREER", NULL); credits(); for (int i = 0; i < 4; i++) item(i, s, 62, n[i], NULL); int gold = 0; for (int i = 0; i < NEVENTS; i++) gold += *save_cup(i) == 1; stats(sv.cur, sv.tune[sv.cur], 14, 168); carname(sv.cur, 176); txt(F_SMALL, ST_GREY, 0, 20, 52, "WINS %d   RACES %d   GOLD %d/%d", sv.wins, sv.races, gold, NEVENTS); foot("A  SELECT      B  BACK"); gfx_end(); }
}

void menu_run(void) {
    static int car = 5, paint, track, laps = 3, diff = 1, car2 = 6, paint2, riv2; int s = 0; float idle = 0; sprite_t *logo = load_spr("logo.rgba32");
    RaceSetup at = { .mode = MODE_ATTRACT, .laps = 99, .ncars = 6, .skill = .93f }; int demo = 0;
    for (;;) {
        static const uint8_t dc[NTRACKS][6] = {{6,5,6,4,5,6}, {3,5,3,2,5,3}, {6,2,6,5,4,6}, {5,6,3,5,6,5}, {5,6,3,5,2,6}, {6,4,5,6,3,5}, {4,2,5,6,4,3}}; at.track = demo; at.car = dc[demo][0]; at.paint = CARS[at.car].paint[0]; for (int i = 0; i < 5; i++) at.rivals[i] = dc[demo][i+1]; demo = (demo+1) % NTRACKS;
        RaceResult r; snd_music(-1); r = race_run(&at); show_car = -1; if (!r.quit) continue; snd_music(0); idle = 0;
        while (idle < 45) {
            poll(false); idle = dx || dy || pr.raw ? 0 : idle+1/30.f; if (dy) s = (s+dy+5) % 5; if (pr.b) break;
            if (pr.a || pr.start) {
                if (s < 2) { bool tr = s == 1; while (pick_car(&car, &paint, "SELECT CAR")) if (pick_track(&track, &laps, &diff, tr, false)) { static const float sk[] = {.78f, .88f, .97f}; RaceSetup q = { .mode = tr ? MODE_TRIAL : MODE_RACE, .track = track, .laps = tr ? 99 : laps, .car = car, .ncars = tr ? 1 : 6, .paint = CARS[car].paint[paint], .skill = sk[diff] }; for (int i = 0; i < 5; i++) q.rivals[i] = RIVALS[car][i]; go(&q, &r); break; } }
                else if (s == 2) {
                    if (!joypad_is_connected(JOYPAD_PORT_2)) { idle = 0; notice("TWO PLAYERS", "Connect a second controller to socket 2."); continue; }
                    while (pick_car(&car, &paint, "PLAYER 1")) { bool ran = false; while (!ran && pick_car(&car2, &paint2, "PLAYER 2")) if (pick_track(&track, &laps, &riv2, false, true)) {
                        RaceSetup q = { .mode = MODE_RACE, .players = 2, .track = track, .laps = laps, .car = car, .ncars = riv2 ? 4 : 2, .paint = CARS[car].paint[paint], .paint2 = CARS[car2].paint[paint2], .skill = .88f, .rivals = { car2, RIVALS[car][0], RIVALS[car2][1] } }; go(&q, &r); ran = true; }
                        if (ran) break; }
                } else if (s == 3) career(); else options(); idle = 0; continue;
            }
            show(car, CARS[car].paint[paint]); stage(-1.35f, 8.8f); static const char *n[] = {"SINGLE RACE", "TIME TRIAL", "TWO PLAYERS", "CAREER", "OPTIONS"}, *h[] = {"Any car, any course, five rivals.", "Just you and the clock.", "Split screen. Needs a second controller.", "Buy, tune and win your way to the Grand Final.", "Driving aids, units and sound."};
            rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_sprite_blit(logo, 14, 14, &(rdpq_blitparms_t){ .scale_x = .72f*HX, .scale_y = .72f }); for (int i = 0; i < 5; i++) item(i, s, 94, n[i], NULL); foot(h[s]); gfx_end();
        }
    }
}
