// A race or a battle from the grid to the results, and the demonstration the menus and the benchmark use.
#include "game.h"
int watching[NV] = {-1, -1, -1, -1};          // whom a player who is out looks at
int place_of[NKART]; bool test_auto; int test_laps; static int hum0; int rider(int v) { return hum0+v; }
static struct { V3 dir, up, p, fix; float dist, fov, orb, look, spd; } cs[NV]; static float shake[NV], rum[NV]; float rush[NV];
void cams_reset(void) { memset(cs, 0, sizeof cs); memset(shake, 0, sizeof shake); }
void cam_step(int v, const Kart *k, bool back) {
    __typeof__(cs[0]) *c = &cs[v]; bool tb = nviews == 2 && !sv.side, side = nviews == 2 && sv.side; if (!c->dist) { c->dir = k->f; c->up = k->up; c->p = k->p; c->dist = 5.4f; c->fov = 0; }
    float q = k->drift ? .11f : k->resp > 0 ? .3f : k->spin > 0 || k->tumble > 0 ? .02f : .2f; c->dir = norm(lerp3(c->dir, k->f, q)); c->up = norm(lerp3(c->up, k->up, k->glide ? .05f : !AR && k->g.fl & F_MAG ? .34f : .16f)); V3 d = norm(mad(c->dir, c->up, -dot(c->dir, c->up)));
    if (k->resp > 1.5f) { c->p = lerp3(c->p, k->p, .02f); } else { V3 e = sub(k->p, c->p); float up = dot(e, c->up); c->p = add(mad(c->p, c->up, up*(k->gnd ? .6f : .45f)), mad(e, c->up, -up)); if (k->resp > 0 || dot(e, e) > 900) c->p = k->p; }
    float bo = k->rocket > 0 ? 1.4f : k->star > 0 ? .5f : k->boost > 0 ? 1 : 0; c->fov += (bo-c->fov)*.14f; float want = (k->glide ? 6.4f : 5.3f)+c->fov*.5f; c->dist += (want-c->dist)*.1f;
    // the faster, the wider and the lower: about .3 at the top speed of 50cc, .65 in 100cc, 1 in 150cc
    float fast = k->resp > 0 ? 0 : clampf((dot(k->v, k->f)-17)/11.5f, 0, 1.25f)*(AR ? .5f : 1); c->spd += (fast-c->spd)*.07f; rush[v] = back || k->resp > 0 ? 0 : c->fov; fast = c->spd;
    float base = tb ? 39.5f+4.5f*fast : side ? 65+6*fast : nviews > 1 ? 55+5*fast : 54+9.5f*fast; float h = (tb ? 1.95f : 2.4f)-(tb ? .25f : .5f)*fast, ang = 0, di = c->dist*(tb ? .95f : 1); if (back) ang = PI;
    if (R.count > 185 && nviews == 1 && !bench) { float t = smooth((R.count-185)/70.f); ang = t*2.6f; di += t*3; h += t*1.2f; } if (k->done || (k->out && R.over)) { c->orb += .012f; ang = c->orb; } else c->orb = 0;
    V3 o = ang ? turn(d, c->up, ang) : d; views[v].cam.up = c->up; views[v].cam.fov = base+c->fov*(tb ? 4 : 7);
    if (AR) for (; di > 1.6f; di -= .25f) { V3 p = mad(mad(c->p, o, -di), c->up, h); if (arena_h(p.x, p.z, p.y, NULL) < p.y-.35f && arena_h(mad(p, o, di*.5f).x, mad(p, o, di*.5f).z, p.y, NULL) < p.y-.2f) break; }
    V3 eye = mad(mad(c->p, o, -di), c->up, h), e0 = eye; if (!AR && !ang && !k->glide && k->resp <= 0 && k->g.fl & (F_MAG | F_W)) for (int i = 0; i < 2; i++) {          // where the road twists, stay above the piece of it below the camera and halfway to the kart
        V3 w = i ? lerp3(eye, k->p, .5f) : eye; Pos g = k->g; pos_find(&g, w); bool tw = k->g.fl & F_MAG; float need = i ? tw ? 1.9f : 1.2f : tw ? 2.9f : 1.9f; if (g.road && !(g.fl & F_GAP) && g.h > -6 && g.h < need) eye = mad(eye, g.n, (need-g.h)*(i ? 2 : 1)); }
    c->fix = lerp3(c->fix, sub(eye, e0), !AR && k->g.fl & F_MAG ? .6f : .25f); eye = add(e0, c->fix);
    views[v].cam.pos = eye; views[v].cam.at = mad(mad(c->p, o, 4), c->up, 1.05f);
    if (shake[v] > .01f) { float a = anim_no*2.4f, am = frozen ? 0 : shake[v]*.25f; views[v].cam.pos = add(views[v].cam.pos, v3(sinf(a)*am, cosf(a*1.3f)*am, 0)); shake[v] *= .84f; }          // hits and blasts only: a shake for speed looked terrible
}
void read_input(int port, Input *in) {
    joypad_inputs_t j = joypad_get_inputs(port); float x = clampf(j.stick_x/66.f, -1, 1), y = clampf(j.stick_y/66.f, -1, 1); x = fabsf(x) < .1f ? 0 : (fabsf(x)-.1f)/.9f*(x < 0 ? -1 : 1); if (j.btn.d_left) x = -1; if (j.btn.d_right) x = 1; if (j.btn.d_up) y = 1; if (j.btn.d_down) y = -1;
    *in = (Input){ .steer = x*(.55f+.45f*fabsf(x)), .pitch = -y, .gas = j.btn.a, .brake = j.btn.b, .drift = j.btn.r, .item = j.btn.z || j.btn.l, .look = j.btn.c_down || j.btn.c_up };
}
static void rumble(int v, float t) { if (t > rum[v]) rum[v] = t; }
static void rumble_step(bool stop) { static bool on[NV]; for (int i = 0; i < NV; i++) { rum[i] = stop ? 0 : rum[i]-1/30.f; bool w = rum[i] > 0 && sv.rumble; if (w != on[i] && joypad_get_rumble_supported(i)) joypad_set_rumble_active(i, w); on[i] = w; } }

static void scene(void) {
    for (int v = 0; v < nviews; v++) gfx_look(v);
    pose_begin(); for (int i = 0; i < nk; i++) pose_kart(&K[i], i); things_prepare(); sec(SEC_KARTS);
    for (int v = 0; v < nviews; v++) { gfx_view(v); world_draw(); shadows_draw(); kart_draw_all(); sec(SEC_KARTS); things_draw(); sec(SEC_ITEMS); fx_draw(); sec(SEC_FX); rspq_flush(); }
    gfx_full(); hud_mode(); if (nviews == 2) { if (sv.side) fill(SCRW/2-1, 0, SCRW/2+1, SCRH, RGBA32(0, 0, 0, 255)); else fill(0, SCRH/2-1, SCRW, SCRH/2+1, RGBA32(0, 0, 0, 255)); } if (nviews == 3) fill(SCRW/2, SCRH/2, SCRW, SCRH, RGBA32(12, 10, 30, 255)); if (nviews > 2) { fill(SCRW/2-1, 0, SCRW/2+1, SCRH, RGBA32(0, 0, 0, 255)); fill(0, SCRH/2-1, SCRW, SCRH/2+1, RGBA32(0, 0, 0, 255)); }
}
static void steps(int n, const Input *in, bool heard) {
    for (int i = 0; i < n; i++) {
        int c0 = R.count; race_step(in); if (heard && c0 > 0 && R.count < c0) { if (c0 == 181 || c0 == 121 || c0 == 61) snd_play(S_BEEP, .8f); if (c0 == 1) snd_play(S_GO, .9f); }
        for (int q = 0; q < nk; q++) { const Kart *k = &K[q]; if (!k->ev) continue; fx_events(k); if (heard && k->ev & EV_STORM) { hud_flash(); snd_play(S_STORM, .9f); } if (heard && k->ev & (EV_HIT | EV_ZAP) && k->hitby < nk && k->hitby != q && k->hitby >= hum0 && k->hitby-hum0 < nviews) { if (hud_tag(k->hitby-hum0, k)) snd_play(S_TAG, .8f); } int v = q-hum0; if (!heard || v < 0 || v >= nviews) continue; snd_event(k, 1); hud_event(v, k);
            if (k->ev & (EV_HIT | EV_FALL)) { shake[v] = 1; rumble(v, .45f); } if (k->ev & (EV_WALL | EV_BUMP)) { shake[v] = fmaxf(shake[v], .4f); rumble(v, .12f); } if (k->ev & (EV_BOOST | EV_LAND)) rumble(v, .14f); if (k->ev & EV_HORN) shake[v] = .8f; }
        if (heard) for (int e = 0; e < NENT; e++) if (E[e].kind == E_BLAST && E[e].armed && E[e].age < DT*1.5f) for (int v = 0; v < nviews; v++) if (len(sub(E[e].p, views[v].cam.pos)) < 60) { snd_play(S_BOOM, .9f); shake[v] = fmaxf(shake[v], .5f); break; }
    }
}
static void load(const Setup *s) {
    snd_quiet(); hum0 = s->n-s->nhum; if (s->mode == M_BATTLE) world_load_arena(s->track); else world_load_track(s->track, s->views ? s->views : s->nhum); race_init(s->mode, s->track, s->laps, s->cls, s->e, s->n, bench ? 77 : TICKS_READ()); for (int i = 0; i < s->n; i++) racer_look(i, s->e[i].drv, s->e[i].body);
    cams_reset(); fx_reset(); hud_reset(); diag_reset();
}
static void box(int x0, int y0, int x1, int y1) { fill(x0, y0, x1, y1, RGBA32(14, 12, 36, 205)); fill(x0, y0, x1, y0+2, RGBA32(255, 196, 60, 255)); }
static void results(const Setup *s, float t, int rec, bool table) {          // table: the cup so far instead of this race
    char b[24]; bool bt = s->mode == M_BATTLE; static const uint8_t *const FC[NDRV] = FACES; box(38, 18, 282, 222); int tot[NKART], pl[NKART]; for (int i = 0; i < nk; i++) { tot[i] = s->cup ? s->pts[i]+CUP_PTS[K[i].rank-1] : 0; pl[i] = K[i].rank; } if (table) for (int i = 0; i < nk; i++) { pl[i] = 1; for (int j = 0; j < nk; j++) pl[i] += tot[j] > tot[i] || (tot[j] == tot[i] && K[j].rank < K[i].rank); } txt(F_MED, 0, 50, 22, YEL, "%s", table ? "STANDINGS" : bt ? ARENAS[s->track].name : TRACKS[s->track].name); txt(F_SMALL, 2, 270, 25, GREY, s->cup ? "RACE %d OF 4" : "%d RACERS", s->cup ? s->leg+1 : nk);
    for (int r = 1; r <= nk; r++) for (int i = 0; i < nk; i++) if (pl[i] == r) {
        int y = 46+(r-1)*19; float sl = clampf(t*3-(r-1)*.25f, 0, 1); int x = 50+(1-smooth(sl))*240; if (sl <= 0) continue; const Kart *k = &K[i]; color_t c = !k->human ? WHITE : R.nhuman > 1 ? PC[i-hum0] : YEL; if (k->human) fill(42, y-1, 278, y+17, RGBA32(255, 255, 255, 40));
        txt(F_MED, 0, x, y-2, r == 1 ? YEL : WHITE, "%d", r); icon(FC[k->drv], x+30, y+8, .56f); txt(F_SMALL, 0, x+48, y+1, c, k->human && s->nhum > 1 ? "%s  P%d" : "%s", DRIVERS[k->drv].name, i-hum0+1);
        if (sl < 1) continue; if (table) txt(F_MED, 2, 270, y-2, YEL, "%d", tot[i]); else if (bt) txt(F_SMALL, 2, 270, y+1, WHITE, k->out ? "OUT   %d HIT%s" : "%d HIT%s", k->score, k->score == 1 ? "" : "S"); else { txt(F_SMALL, 2, s->cup ? 236 : 270, y+1, WHITE, "%s", k->done ? fmt_time(b, k->fin) : "-"); if (s->cup) { txt(F_SMALL, 2, 270, y+1, GREEN, "+%d", CUP_PTS[r-1]); } }
    }
    if (rec) txt(F_SMALL, 1, 160, 200, (frame_no>>3) & 1 ? YEL : CYAN, rec & 2 ? "NEW TRACK RECORD" : "NEW BEST LAP"); if (t > 1) txt(F_SMALL, 2, 270, 205, WHITE, s->cup ? "A  NEXT" : "A  AGAIN    B  MENU");
}
int play(const Setup *s) {
    extern int test_skip; load(s); gfx_split(s->nhum); int mus = s->mode == M_BATTLE ? 9 : TRACKS[s->track].music; snd_music(-1, false); gfx_resync();
    for (int i = 0; i < test_skip && !R.over; i++) { Input in[NV] = {0}; for (int v = 0; v < s->nhum; v++) in[v] = ai_drive(&K[hum0+v]); race_step(in); }
    extern int test_side; if (test_side && T.nrib > 1 && !AR) { Kart *k = &K[hum0]; if (test_side > 0) { pos_init(&k->g, 0, T.r[1].a-test_side); k->want = 1; } else pos_init(&k->g, 1, T.r[1].len+test_side); k->p = k->g.c; k->f = k->g.f; k->up = k->g.n; k->v = mul(k->f, 20); k->gnd = true; }
    bool paused = false; int psel = 0, out = -1, rec = 0; float over = 0; bool lastlap = false, resulted = false;
    while (out < 0) {
        int st = gfx_begin(); joypad_poll(); Input in[NV] = {0}; bool start = false, a = false, b = false, next[NV] = {0}; int dy = 0;
        for (int v = 0; v < s->nhum; v++) { read_input(v, &in[v]); if (test_auto) { in[v] = ai_drive(&K[hum0+v]); in[v].look = false; } joypad_buttons_t p = joypad_get_buttons_pressed(v); start |= p.start; a |= p.a; next[v] = p.a; b |= p.b; int sy = joypad_get_axis_pressed(v, JOYPAD_AXIS_STICK_Y); dy += (p.d_down || sy < 0)-(p.d_up || sy > 0); }
        for (int v = 0; v < s->nhum && !resulted; v++) if (!joypad_is_connected(v) && !test_auto && !paused) { static int gone[NV]; if (++gone[v] > 20) { paused = true; gone[v] = 0; snd_quiet(); } } 
        if (start && !resulted && !paused) { paused = true; psel = 0; snd_play(S_OK, .6f); snd_quiet(); } else if (paused) {
            int np = 3; psel = (psel+dy+np) % np; if (dy) snd_play(S_MOVE, .6f); if (start || b) paused = false; else if (a) { snd_play(S_OK, .6f); if (psel == 0) paused = false; if (psel == 1) out = END_AGAIN; if (psel == 2) out = END_QUIT; } }
        else {
            steps(st, in, true); hud_step(); fx_step(); for (int i = 0; i < nk; i++) fx_kart(&K[i]);
            const Kart *p1 = &K[hum0]; bool ll = s->mode != M_BATTLE && s->laps > 1; if (ll) { ll = false; for (int v = 0; v < s->nhum; v++) ll |= K[hum0+v].lap == s->laps-1; } else if (s->mode == M_BATTLE) ll = R.clock > BATTLE_SECS-30;
            lastlap = ll; if (R.count < 1 && !resulted) snd_music(mus, lastlap); else if (R.count > 0) snd_music(-1, false); diag_place = p1->g.s;
            if (R.over) { over += st/60.f; if (over > 2.2f && !resulted) { resulted = true; for (int i = 0; i < nk; i++) place_of[i] = K[i].rank; bool won = false; for (int v = 0; v < s->nhum; v++) won |= K[hum0+v].rank <= (s->n > 3 ? 3 : 1); snd_play(won ? S_WIN : S_LOSE, .9f); snd_music(0, false);
                if (s->mode != M_BATTLE) { float bt = 1e9f, bl = 1e9f; for (int v = 0; v < s->nhum; v++) { const Kart *k = &K[hum0+v]; if (k->done) bt = fminf(bt, k->fin); if (k->best > 0) bl = fminf(bl, k->best); } uint16_t *B = &sv.best[s->track], *L = &sv.lap[s->track]; if (test_auto) bt = bl = 1e9f; if (s->laps >= (s->track == 7 ? 2 : 3) && bt < 600 && (!*B || bt*100 < *B)) { *B = bt*100; rec |= 2; } if (bl < 600 && (!*L || bl*100 < *L)) { *L = bl*100; rec |= 1; } if (rec) save_store(); } } }
        }
        frozen = paused && out < 0;
        for (int v = 0; v < nviews; v++) { if (!paused) { const Kart *k = &K[hum0+v]; int *see = watching; static float gone_[NV]; if (k->out) { gone_[v] += st/60.f; if (gone_[v] > 2.5f) { if (next[v] && see[v] >= 0) { int q = see[v]; do q = (q+1) % nk; while (K[q].out && q != see[v]); see[v] = q; } if (see[v] < 0 || K[see[v]].out) { float best = 1e9f; for (int i = 0; i < nk; i++) { float l = len(sub(K[i].p, k->p)); for (int o = 0; o < nviews; o++) if (o != v && K[hum0+o].out && see[o] == i) l += 500; if (!K[i].out && l < best) { best = l; see[v] = i; } } } if (see[v] >= 0) k = &K[see[v]]; } } else { gone_[v] = 0; see[v] = -1; }          // out of the battle: watch somebody who is not
            cam_step(v, k, in[v].look); } if (!paused && !resulted) snd_kart(v, &K[hum0+v]); } if (resulted) snd_quiet(); rumble_step(paused || resulted); sec(SEC_SIM); snd_update(); sec(SEC_SND);
        scene(); if (!(off & OFF_HUD) && !resulted) hud_race();
        if (paused) { static const char *o[] = {"RESUME", "RESTART", "QUIT"}; hud_mode(); box(100, 74, 220, 166); txt(F_MED, 1, 160, 79, CYAN, "PAUSED"); for (int i = 0; i < 3; i++) txt(F_MED, 1, 160, 102+i*20, i == psel ? YEL : WHITE, "%s", o[i]); }
        if (resulted) { static float t0; static bool table; if (over < 2.4f) { t0 = over; table = false; } hud_mode(); results(s, over-t0, table ? 0 : rec, table); if (over-t0 > 1) { if (a || start || (test_auto && over-t0 > 4)) { if (s->cup && !table) { table = true; t0 = over; snd_play(S_OK, .6f); } else out = s->cup ? END_NEXT : END_AGAIN; } if (b && !s->cup) out = END_QUIT; } }
        sec(SEC_HUD); gfx_end();
    }
    rumble_step(true); snd_quiet(); snd_play(S_OK, .5f); return out;
}
void demo(int track, float secs, int mulk, int nv, bool (*each)(void)) {
    Setup s = { .mode = track >= 100 ? M_BATTLE : M_RACE, .track = track % 100, .laps = 99, .cls = 1, .nhum = 0, .n = nv > 2 ? 6 : NKART, .views = nv }; for (int i = 0; i < NKART; i++) s.e[i] = (Entry){ (i*3+1) % NDRV, (i*5+2) % NBODY, false };
    load(&s); hum0 = 0; gfx_split(nv); R.count = 1; gfx_resync(); int who = 3, t = 0, w0 = 0; bool go = true;
    for (; go && t < secs*30; t++) {
        int st = gfx_begin(); if (bench) st = 2; steps(st*mulk, NULL, false); hud_step(); fx_step(); for (int i = 0; i < nk; i++) fx_kart(&K[i]);
        if (R.over) race_init(s.mode, s.track, s.laps, s.cls, s.e, s.n, TICKS_READ()), R.count = 1;
        if (!bench && t-w0 > 240) { w0 = t; who = (who+3) % nk; memset(&cs[0], 0, sizeof cs[0]); } diag_place = K[nv > 1 ? 0 : who].g.s;
        for (int v = 0; v < nv; v++) cam_step(v, &K[nv > 1 ? v : who], false); sec(SEC_SIM); snd_update(); sec(SEC_SND); scene(); if (bench && !(off & OFF_HUD)) hud_race(); hud_mode(); go = !each || each(); sec(SEC_HUD); gfx_end();
    }
}
