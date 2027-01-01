// A run: countdown, driving, gates, ghosts, the result.
#include "game.h"
extern float diag_place; extern void diag_reset(void);
static Car ghostcar, cars[2]; static Ghost rec, best; static uint16_t splits[8];
static struct { V3 cdir, cup; float lean, pitch, shake; } eye[2]; static int pl;      // pl: whose car and camera; always 0 with one player
#define me cars[pl]
#define EYE eye[pl]
static bool used;
static int8_t s8(float x) { return lroundf(clampf(x, -1, 1)*127); }
static void oct(V3 v, int8_t o[2]) { float k = 1/(fabsf(v.x)+fabsf(v.y)+fabsf(v.z)), a = v.x*k, b = v.z*k; if (v.y < 0) { float c = (1-fabsf(b))*(a < 0 ? -1 : 1), d = (1-fabsf(a))*(b < 0 ? -1 : 1); a = c; b = d; } o[0] = s8(a); o[1] = s8(b); }
static V3 unoct(const int8_t o[2]) { float a = o[0]/127.f, b = o[1]/127.f, y = 1-fabsf(a)-fabsf(b); if (y < 0) { float c = (1-fabsf(b))*(a < 0 ? -1 : 1), d = (1-fabsf(a))*(b < 0 ? -1 : 1); a = c; b = d; } return norm(v3(a, y, b)); }

static void record(int step) {
    if (step == 0) { rec.n = 0; rec.stride = 8; }
    if (step % rec.stride) return;
    if (rec.n == GMAX) { for (int i = 0; i < GMAX/2; i++) rec.s[i] = rec.s[i*2]; rec.n = GMAX/2; rec.stride *= 2; if (step % rec.stride) return; }       // a long run keeps half as many points
    GSmp *g = &rec.s[rec.n++]; g->p[0] = lroundf(me.p.x*32); g->p[1] = lroundf(me.p.y*32); g->p[2] = lroundf(me.p.z*32); oct(me.f, g->f); oct(me.n, g->n);
}
static bool replay(const Ghost *g, float step, Pose *o) {
    float x = step/g->stride; int i = x; if (g->n < 4 || i >= g->n-1) return false; x -= i;
    V3 p[4]; for (int k = 0; k < 4; k++) { int j = i+k-1; j = j < 0 ? 0 : j >= g->n ? g->n-1 : j; p[k] = v3(g->s[j].p[0]/32.f, g->s[j].p[1]/32.f, g->s[j].p[2]/32.f); }
    float x2 = x*x, x3 = x2*x; o->p = mul(add(add(mul(p[0], -x3+2*x2-x), mul(p[1], 3*x3-5*x2+2)), add(mul(p[2], -3*x3+4*x2+x), mul(p[3], x3-x2))), .5f);
    o->n = norm(lerp3(unoct(g->s[i].n), unoct(g->s[i+1].n), x)); o->f = norm(lerp3(unoct(g->s[i].f), unoct(g->s[i+1].f), x)); o->f = norm(mad(o->f, o->n, -dot(o->f, o->n))); o->steer = o->lean = o->pitch = 0; o->spin = step; return true;
}
static Pose pose(const Car *c) {      // where the road curves up, lift the car so that its nose stays out of it
    const Smp *a = &T.s[c->idx]; float k = c->road ? dot(sub(a[1].t, a->t), a->n)/(a[1].s-a->s) : 0;
    return (Pose){ mad(c->p, c->n, clampf(k*3.6f, 0, .3f)), c->f, c->n, c->steer, c->spin/.36f, 0, 0 }; }

static void cam_snap(const Car *c) { EYE.cdir = c->f; EYE.cup = c->n; }
static void cam_step(const Car *c) {
    float sp = len(c->v); V3 d = c->f; if (sp > 6) d = norm(add(mul(c->f, .55f), mul(c->v, .45f/sp)));
    EYE.cdir = norm(lerp3(EYE.cdir, d, .21f)); EYE.cup = norm(lerp3(EYE.cup, c->gnd ? c->n : norm(lerp3(c->n, v3(0, 1, 0), .3f)), c->gnd ? .15f : .06f));
}
static void cam_set(const Car *c, int view) {
    float sp = len(c->v), k = clampf(sp/110, 0, 1); V3 u = norm(mad(EYE.cup, EYE.cdir, -dot(EYE.cup, EYE.cdir)));
    if (view == 1) { cam.pos = mad(mad(c->p, c->n, 1.25f), c->f, .2f); cam.at = mad(cam.pos, c->f, 10); cam.up = c->n; cam.fov = 58+k*16; return; }
    cam.pos = mad(mad(c->p, EYE.cdir, -(5.7f+k*.8f)), u, 2.4f); cam.at = mad(mad(c->p, EYE.cdir, 7), u, 1.05f); cam.up = u; cam.fov = 52+k*20+c->boost*6; if (split && !sv.side) { cam.pos = mad(mad(cam.pos, EYE.cdir, -1.3f), u, .35f); cam.at = mad(cam.at, u, -.75f); } if (split) cam.fov = atanf(tanf(cam.fov*(PI/360))*(sv.side ? 1.25f : .62f))*(360/PI);      // half as high, so not twice as wide; or half as wide, so a little higher
    if (cam.pos.y < .5f) cam.pos.y = .5f;
    if (EYE.shake > .02f) { cam.pos = mad(cam.pos, u, fm_sinf(frame_no*1.9f)*EYE.shake*.18f); }
}
static void car_fx(const Car *c, const Input *in, int ev) {
    static uint32_t r; r = r*1664525+1013904223; float a = (r>>20 & 255)/255.f-.5f, b = (r>>12 & 255)/255.f-.5f; V3 rt = cross(c->f, c->n), tail = mad(mad(c->p, c->f, -2.2f), c->n, .5f);
    if (c->boost > 0 && frame_no % 2 == 0) fx_add(add(tail, mul(rt, a*.7f)), mul(c->v, .82f), .7f, .22f, 0xFF9A20E0);
    else if (c->drift && c->gnd && frame_no % 3 == 0) fx_add(mad(mad(c->p, c->f, -1.4f), rt, a > 0 ? .8f : -.8f), add(mul(c->v, .25f), v3(a*3, 2+b, a*2)), .9f, .5f, 0xE8E8F080);
    else if (c->gnd && !c->road && len(c->v) > 10 && frame_no % 4 == 0) fx_add(mad(tail, rt, a*2), add(mul(c->v, .3f), v3(a*3, 3, b*3)), .9f, .45f, rgba(th->gnd1[0], th->gnd1[1], th->gnd1[2], 170));
    if (c->scrape > .3f && c->gnd && frame_no % 2) fx_add(mad(mad(c->p, rt, c->lat > 0 ? 1 : -1), c->n, .4f), add(mul(c->v, .7f), v3(a*8, 4+b*4, b*8)), .22f, .25f, 0xFFE070FF);
    if (ev & EV_LAND) EYE.shake = c->land; if (ev & EV_WALL) EYE.shake = .6f; EYE.shake *= .88f;
    EYE.lean += (clampf(c->yaw*len(c->v)*.0011f, -.09f, .09f)-EYE.lean)*.15f; EYE.pitch += (((c->gnd ? in->brake ? .05f : in->gas ? -.02f : 0 : -.03f)+c->land*.05f)-EYE.pitch)*.15f;
}

static void car_self(const Pose *p, int look) {      // the car this camera follows, with its shadow
        const Smp *a = &T.s[me.idx], *b = a+1; Pose s = *p; float h = 0;
        if (!me.gnd) {          // the shadow falls on the road below, or on the ground
            V3 q = lerp3(a->p, b->p, me.t), n = lerp3(a->n, b->n, me.t); h = dot(sub(me.p, q), n); if (!(a->fl & F_GAP) && h > -.5f && fabsf(dot(sub(me.p, q), a->r)) < a->hw) { s.p = mad(me.p, n, -h); s.n = norm(n); } else { h = me.p.y; s.p.y = 0; s.n = v3(0, 1, 0); }
            s.f = norm(mad(s.f, s.n, -dot(s.f, s.n)));
        }
        shadow_draw(&s, h); car_mine = true; car_draw(p, look, 1); car_mine = false;
}
// everything in the world for one frame
static void draw(int view, const Pose *gh, int look, const Pose *gh2) {
    world_step = me.steps; diag_gpu(); cam_set(&me, view); gfx_camera();
    Pose p = pose(&me); p.lean = EYE.lean; p.pitch = EYE.pitch; world_car(view != 1 && !(off & OFF_CARS) ? &p : NULL);
    const Pose *g[2] = {gh, gh2}; int lk[2] = {look, 2}; for (int i = 0; i < 2; i++) if (g[i]) { V3 d = sub(g[i]->p, cam.pos); float q = dot(d, d); if (q < 200*200 && q > 9 && sphere_seen(g[i]->p, 3)) world_ghost(g[i], lk[i], clampf((sqrtf(q)-4)/14, .12f, .5f)); }
    world_draw();
    if (view != 1) car_self(&p, 0);
    fx_draw();
    if (off & OFF_FILL) rdpq_set_scissor(0, 0, SCRW, SCRH);
    diag_place = car_s(&me)-T.s[T.start].s; sec(SEC_CAR);
}
const color_t MEDC[5] = { {214,130,70,255}, {200,206,222,255}, {255,206,60,255}, {90,240,170,255}, {120,126,144,255} }; const char *const MEDN[4] = {"BRONZE", "SILVER", "GOLD", "AUTHOR"};
int medal_of(int t, int ms) { int m = -1; for (int i = 0; i < 4; i++) if (ms > 0 && ms <= medal_ms(t, i)) m = i; return m; }
Tour tour; const char *const CUPS[NCUP] = {"STARTER CUP", "MIXED CUP", "DROP CUP", "NEON CUP", "LEGEND CUP"};
int cup_ms(int c, int m) { int s = 0; for (int i = 0; i < 4; i++) s += medal_ms(c*4+i, m); return s; }
int cup_medal(int c, int ms) { int m = -1; for (int i = 0; i < 4; i++) if (ms > 0 && ms <= cup_ms(c, i)) m = i; return m; }
int points(void) { int p = 0; for (int i = 0; i < NTRK; i++) p += medal_of(i, sv.best[i])+1; for (int i = 0; i < NCUP; i++) p += cup_medal(i, sv.cup[i])+1; return p; }       // bronze 1 to author 4, cups too: 100 in all
const uint8_t PAINT_AT[NPAINT] = {0, 3, 8, 15, 25, 38, 55, 75};
static void hud(int track, int ms, float dtime, int dval, bool wrong, const char *vs) {
    char b[24]; hud_mode(); fmt_time(b, ms > 0 ? ms : 1);
    fill(118, 12, 202, 39, RGBA32(6, 8, 20, 150)); txt(F_NUM, 1, 160, 14, WHITE, "%s", b);
    int k = lroundf(len(me.v)*3.6f); txt(F_NUM, 2, 288, 201, me.boost > 0 ? YEL : WHITE, "%d", k); txt(F_SMALL, 0, 291, 211, GREY, "KMH");
    if (tour.on) txt(F_SMALL, 0, 18, 199, CYAN, "CUP %d/4  %s", tour.leg+1, fmt_time(b, tour.ms+ms));
    txt(F_SMALL, 0, 18, 212, GREY, "GATE %d/%d", me.cp, T.ncp);
    if (dtime > 0 && dval == 0x7ffffffe) { fill(98, 44, 222, 64, RGBA32(30, 90, 220, 220)); txt(F_MED, 1, 160, 45, WHITE, "AHEAD OF %s", vs); }        // the ghost is not here yet
    else if (dtime > 0 && dval != 0x7fffffff) { color_t c = dval <= 0 ? RGBA32(30, 90, 220, 220) : RGBA32(200, 40, 40, 220); fill(126, 44, 194, 76, c); int a = abs(dval); txt(F_MED, 1, 160, 45, WHITE, "%c%d.%03d", dval <= 0 ? '-' : '+', a/1000, a % 1000); txt(F_SMALL, 1, 160, 64, WHITE, "%s", vs); }
    if (wrong) { fill(90, 82, 230, 108, RGBA32(200, 30, 40, 220)); txt(F_MED, 1, 160, 85, WHITE, "OFF THE TRACK"); }
}

// The medal ghost drives the author's line at the pace of the next medal, so there is always somebody just ahead worth catching.
static Pose blend(const Pose *a, const Pose *b, float t) { Pose q = *b; q.p = lerp3(a->p, b->p, t); q.f = norm(lerp3(a->f, b->f, t)); q.n = norm(lerp3(a->n, b->n, t)); q.n = norm(mad(q.n, q.f, -dot(q.n, q.f))); return q; }
static void ghost_step(int track, float pace, float *frac, Pose *g0, Pose *g1, uint16_t *gsp) {
    if (ghostcar.done) return;
    if (!ghostcar.steps && *frac == 0) *g0 = *g1 = pose(&ghostcar);
    for (*frac += pace; *frac >= 1; *frac -= 1) { Input g = car_auto(&ghostcar, &LINES[track]); *g0 = *g1; if (car_step(&ghostcar, &g) & EV_CP) gsp[ghostcar.cp-1] = ghostcar.steps*(5/3.f)/pace; *g1 = pose(&ghostcar); }
}

static float stick(int x, joypad_buttons_t hl) {
    float ax = clampf(x/60.f, -1, 1); ax = fabsf(ax) < .08f ? 0 : (ax-(ax > 0 ? .08f : -.08f))/.92f; ax = ax*(.7f+.3f*fabsf(ax));      // worn sticks stop at 60 or so
    return hl.d_left ? -1 : hl.d_right ? 1 : ax;
}
bool test_auto, test_a; int test_skip;           // test ROM: the autopilot takes the wheel; steps to drive before the first picture
int race_play(int track) {
    pl = 0;
    world_load(track); ghost_load(track, &best); snd_music(1+(track & 1)); int view = 0; char b[24], b2[24];
    used = false;
restart:
    if (used && tour.on) tour.ms += me.steps*50/3;         // in a EYE.cup a failed attempt still counts
    used = true; car_reset(&me); car_reset(&ghostcar); cam_snap(&me); fx_reset(); EYE.shake = EYE.lean = EYE.pitch = 0; gfx_resync(); diag_reset();
    int count = -54, dval = 0x7fffffff, sel = 0, lost = 0; float dtime = 0, over = 0; bool stored_all = false; int cup_old = 0; const char *vs = ""; bool paused = false, stored = false; int had = points(), opened = -1; int old = sv.best[track], newms = 0, goal = medal_of(track, old) < 3 ? medal_of(track, old)+1 : 3; float pace = (float)medal_ms(track, 3)/medal_ms(track, goal), frac = 0; Pose g0 = {0}, g1 = {0}; uint16_t gsp[8] = {0}; Input in = {0};
    if (test_skip) { for (count = 0; count < test_skip; count++) { record(me.steps); in = car_auto(&me, &LINES[track]); if (car_step(&me, &in) & EV_CP) splits[me.cp-1] = me.steps*5/3; cam_step(&me); } ghostcar = me; test_skip = 0; }
    for (;;) {
        int st = gfx_begin(); snd_update(); sec(SEC_SND); joypad_poll(); joypad_buttons_t pr = joypad_get_buttons_pressed(JOYPAD_PORT_1), hl = joypad_get_buttons_held(JOYPAD_PORT_1); joypad_inputs_t ji = joypad_get_inputs(JOYPAD_PORT_1);
        float ax = stick(ji.stick_x, hl);
        if (pr.start && !me.done) { paused = !paused; sel = 0; snd_play(S_OK, .6f); if (paused) snd_quiet(); }
        if (paused) {
            int mv = (pr.d_down || joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_Y) < 0)-(pr.d_up || joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_Y) > 0); if (mv) { sel = (sel+mv+3) % 3; snd_play(S_MOVE, .6f); }
            if (pr.a) { snd_play(S_OK, .6f); if (sel == 0) paused = false; else { bool again = sel == 1; hud_mode(); draw(view, NULL, 0, NULL); gfx_end(); if (again) goto restart; snd_quiet(); return R_MENU; } }
        } else {
            if (pr.c_up) view ^= 1;
            if (pr.l && (!me.done || (over > .5f && !tour.on))) { draw(view, NULL, 0, NULL); gfx_end(); goto restart; }
            in = (Input){ ax, hl.a || hl.r, hl.b, hl.z }; if (test_auto && !me.done) in = car_auto(&me, &LINES[track]); if (me.done) { in = car_auto(&me, &LINES[track]); in.gas = false; in.brake = len(me.v) > 2; }
            for (int k = 0; k < st; k++) {
                if (count < 0) { if (count == -54 || count == -36 || count == -18) snd_play(S_BEEP, .7f); if (++count == 0) snd_play(S_GO, .8f); cam_step(&me); continue; }
                count++; if (!me.done && !me.lost) record(me.steps);
                int ev = car_step(&me, &in); ghost_step(track, pace, &frac, &g0, &g1, gsp);
                car_fx(&me, &in, ev); fx_step(); cam_step(&me);
                if (ev & EV_CP) { int ms = me.steps*50/3; splits[me.cp-1] = ms/10 > 65535 ? 65535 : ms/10; snd_play(S_GATE, .8f); dtime = 1.8f; dval = old ? ms-sv.split[track][me.cp-1]*10 : gsp[me.cp-1] ? ms-gsp[me.cp-1]*10 : -1; vs = old ? "YOUR BEST" : MEDN[goal]; if (!old && !gsp[me.cp-1]) dval = 0x7ffffffe; }
                if (ev & EV_BOOST) snd_play(S_BOOST, .8f); if (ev & EV_LAND && me.land > .15f) snd_play(S_LAND, .3f+me.land*.6f); if (ev & EV_WALL) snd_play(S_HIT, .7f);
                if (ev & EV_FIN) { newms = lroundf(me.fin*1000); record(0x40000000/rec.stride*rec.stride); snd_play(medal_of(track, newms) > medal_of(track, old) ? S_MEDAL : S_FINISH, .9f); }
                if (ev & EV_OFF) { snd_play(S_HIT, .9f); snd_play(S_BACK, .8f); } if (me.lost) lost++; if (dtime > 0) dtime -= DT; if (me.done) over += DT;
            }
            if (count > 0) snd_car(&me, in.gas); else snd_car(&me, hl.a);
        }
        sec(SEC_SIM);
        Pose gp, gb; bool a = sv.ghost & 1 && count > 0 && !ghostcar.done && !me.done, bb = sv.ghost & 2 && count > 0 && !me.done && replay(&best, me.steps, &gb); if (a) gp = blend(&g0, &g1, frac);
        draw(view, a ? &gp : NULL, 1, bb ? &gb : NULL);
        if (!(me.done && over > .8f) && !paused) {
            hud(track, me.done ? newms : lroundf(me.steps*DT*1000), dtime, dval, me.lost, vs);
            if (count < 0) { txt(F_BIG, 1, 160, 70, WHITE, "%d", 1+(-count-1)/18); txt(F_SMALL, 1, 160, 120, GREY, "%s", TRACKS[track].name); txt(F_SMALL, 1, 160, 133, MEDC[goal], "%s  %s", MEDN[goal], fmt_time(b, medal_ms(track, goal))); if (track == 5) txt(F_SMALL, 1, 160, 148, WHITE, "HOLD GAS, TAP B IN A BEND: DRIFT"); } else if (count < 40) txt(F_BIG, 1, 160, 70, GREEN, "GO!");
        }
        if (paused) { hud_mode(); fill(96, 62, 224, 160, RGBA32(6, 8, 20, 200)); txt(F_MED, 1, 160, 68, CYAN, "PAUSED"); static const char *o[] = {"CONTINUE", "START AGAIN", "LEAVE"}; for (int i = 0; i < 3; i++) txt(F_MED, 1, 160, 92+i*21, i == sel ? YEL : GREY, "%s", o[i]); }
        if (me.done && over > .8f) {
            bool pb = !old || newms < old; int m = medal_of(track, newms), nx = m < 3 ? m+1 : 3;
            if (pb && !stored) { stored = true; sv.best[track] = newms; memcpy(sv.split[track], splits, sizeof sv.split[track]); ghost_store(track, &rec); }
            if (!stored_all) { stored_all = true; if (tour.on) { tour.ms += newms; if (tour.leg == 3) { cup_old = sv.cup[tour.cup]; if (!cup_old || tour.ms < cup_old) sv.cup[tour.cup] = tour.ms; } } int now = points(); for (int i = 0; i < NPAINT; i++) if (had < PAINT_AT[i] && now >= PAINT_AT[i]) opened = i; save_store(); gfx_resync(); }
            hud_mode(); fill(70, 44, 250, 190, RGBA32(6, 8, 20, 205)); txt(F_SMALL, 1, 160, 50, GREY, "%s", TRACKS[track].name); txt(F_NUM, 1, 160, 63, WHITE, "%s", fmt_time(b, newms));
            if (old) { int d = newms-old; txt(F_SMALL, 1, 160, 90, d < 0 ? CYAN : RED, "%c%d.%03d  %s", d < 0 ? '-' : '+', abs(d)/1000, abs(d) % 1000, pb ? "NEW BEST" : "FROM YOUR BEST"); } else txt(F_SMALL, 1, 160, 90, CYAN, "FIRST FINISH");
            if (m >= 0) { fill(110, 106, 210, 126, MEDC[m]); txt(F_MED, 1, 160, 107, WHITE, "%s", MEDN[m]); } else txt(F_MED, 1, 160, 107, GREY, "NO MEDAL YET");
            if (m < 3) txt(F_SMALL, 1, 160, 131, MEDC[nx], "%s: %s", MEDN[nx], fmt_time(b2, medal_ms(track, nx))); else txt(F_SMALL, 1, 160, 131, MEDC[3], "FASTER THAN THE AUTHOR'S %s", fmt_time(b2, medal_ms(track, 3)));
            if (opened >= 0) { fill(70, 194, 250, 210, RGBA32(6, 8, 20, 205)); txt(F_SMALL, 1, 160, 195, YEL, "NEW PAINT: %s", PAINTN[opened]); }
            if (tour.on) {
                bool end = tour.leg == 3; int cm = cup_medal(tour.cup, tour.ms); txt(F_MED, 1, 160, 148, end && cm >= 0 ? MEDC[cm] : CYAN, "CUP  %s", fmt_time(b, tour.ms)); if (end) txt(F_SMALL, 1, 160, 168, WHITE, "%s%s", cm >= 0 ? MEDN[cm] : "NO MEDAL", !cup_old || tour.ms < cup_old ? "  NEW BEST" : "");
                txt(F_SMALL, 2, 238, 176, YEL, end ? "A  DONE" : "A  NEXT"); txt(F_SMALL, 0, 82, 176, WHITE, "B  LEAVE");
            } else { txt(F_MED, 1, 160, 148, YEL, "A  AGAIN"); txt(F_SMALL, 0, 82, 172, WHITE, "B  TRACKS"); }
            if (!tour.on && track < NTRK-1) txt(F_SMALL, 2, 238, 172, WHITE, "Z  NEXT TRACK");
        }
        if (test_a && over > 2.5f) pr.a = 1;
        sec(SEC_HUD); gfx_end(); if (lost > 34) goto restart;               // off the track: straight back to the start
        if (me.done && over > .8f && tour.on) { if (pr.a || pr.start || pr.b) { snd_quiet(); return pr.b ? R_MENU : R_NEXT; } } else if (me.done && over > .8f) { if (pr.a || pr.l) { ghost_load(track, &best); goto restart; } if (pr.b || pr.start) { snd_quiet(); return R_MENU; } if (pr.z && track < NTRK-1) { snd_quiet(); return R_NEXT; } }
    }
}

// ---- two players, one above the other. Both cars are on the road at once and pass through each other; first to the finish wins the round.
int duel_wins[2];
static int look2(void) { return sv.paint == 1 ? 1 : 2; }         // blue, or yellow against a blue car
static void duel_line_up(void) { for (pl = 0; pl < 2; pl++) { car_reset(&me); me.p = mad(me.p, T.s[T.start].r, pl ? 2.4f : -2.4f); cam_snap(&me); EYE.shake = EYE.lean = EYE.pitch = 0; } pl = 0; }
static void draw2(void) {
    static Camera cams[2]; Pose p[2]; bool other[2]; world_step = cars[0].steps; diag_gpu();
    for (pl = 0; pl < 2; pl++) { p[pl] = pose(&me); p[pl].lean = EYE.lean; p[pl].pitch = EYE.pitch; }
    for (pl = 0; pl < 2; pl++) {             // both cameras first: the depth buffer can only be cleared before anything is drawn
        gfx_view(pl+1); cam_set(&me, 0); gfx_look(); cams[pl] = cam; world_car(&p[pl]);
        V3 d = sub(p[!pl].p, cam.pos); other[pl] = dot(d, d) < 200*200 && dot(d, norm(sub(cam.at, cam.pos))) > 1.5f && sphere_seen(p[!pl].p, 3); if (other[pl]) world_car(&p[!pl]);
    }
    world_clear();
    for (pl = 0; pl < 2; pl++) { gfx_view(pl+1); cam = cams[pl]; gfx_attach(); if (other[pl]) world_ghost(&p[!pl], pl ? 0 : look2(), 1); world_draw(); car_self(&p[pl], pl ? look2() : 0); fx_draw(); }
    pl = 0; gfx_view(0); rdpq_set_scissor(0, 0, SCRW, SCRH); diag_place = car_s(&me)-T.s[T.start].s; sec(SEC_CAR);
}
static void from_gate(const Car *safe, int clock) {        // back to the last gate, already rolling
    Car c = *safe; V3 p = c.p; cars[pl] = c; if (c.cp) { int g = T.cp[c.cp-1]; const Smp *s = &T.s[g]; Car *o = &cars[pl]; float v = clampf(len(c.v), 45, fmaxf(45, T.vlim[g])); p = mad(s->p, s->t, .5f); o->p = p; o->f = o->n = s->n; o->f = s->t; o->v = mul(s->t, v); o->idx = g; o->t = .05f; o->lat = o->yaw = o->steer = o->slip = o->air = 0; o->gnd = o->road = true; o->drift = false; }
    cars[pl].steps = clock; cars[pl].lost = false; cam_snap(&me);
}
static float front(const Car *c) { return c->done ? 1e6f-c->fin : car_s(c); }
int test_fall;
int race_duel(int track) {
    world_load(track); snd_music(1+(track & 1)); char b[24];
restart:
    duel_line_up(); fx_reset(); gfx_resync(); diag_reset(); Car safe[2] = {cars[0], cars[1]}; int lost[2] = {0}, count = -54, clock = 0, tail = 0, win = -1, sel = 0; bool paused = false;
    for (;;) {
        int st = gfx_begin(); snd_update(); sec(SEC_SND); joypad_poll(); joypad_buttons_t pr = joypad_get_buttons_pressed(JOYPAD_PORT_1), p2 = joypad_get_buttons_pressed(JOYPAD_PORT_2); pr.raw |= p2.raw; bool over = win >= 0;
        if (pr.start && !over) { paused = !paused; sel = 0; snd_play(S_OK, .6f); if (paused) snd_quiet(); }
        bool act = false;
        if (paused) {
            int mv = (pr.d_down || joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_Y) < 0 || joypad_get_axis_pressed(JOYPAD_PORT_2, JOYPAD_AXIS_STICK_Y) < 0)-(pr.d_up || joypad_get_axis_pressed(JOYPAD_PORT_1, JOYPAD_AXIS_STICK_Y) > 0 || joypad_get_axis_pressed(JOYPAD_PORT_2, JOYPAD_AXIS_STICK_Y) > 0);
            if (mv) { sel = (sel+mv+3) % 3; snd_play(S_MOVE, .6f); } act = pr.a; if (act && sel == 0) { paused = act = false; }
        } else for (int k = 0; k < st; k++) {
            if (count < 0) { if (count % 18 == 0) snd_play(S_BEEP, .7f); if (++count == 0) snd_play(S_GO, .8f); for (pl = 0; pl < 2; pl++) cam_step(&me); continue; }
            count++; clock++; fx_step();
            for (pl = 0; pl < 2; pl++) {
                joypad_port_t port = pl ? JOYPAD_PORT_2 : JOYPAD_PORT_1; joypad_buttons_t h = joypad_get_buttons_held(port); Input in = { stick(joypad_get_inputs(port).stick_x, h), h.a || h.r, h.b, h.z };
                if (test_auto || me.done) in = car_auto(&me, &LINES[track]); if (me.done) { in.gas = false; in.brake = len(me.v) > 2; }
                if (test_auto && pl && count < 25) in.gas = false; if (test_fall && pl && clock == test_fall) me.lost = true;
                if (me.lost && ++lost[pl] > 40) { lost[pl] = 0; from_gate(&safe[pl], clock-1); }
                if (!me.done) me.steps = clock-1;
                int ev = car_step(&me, &in); if (!me.done) me.steps = clock; car_fx(&me, &in, ev); cam_step(&me);
                if (ev & EV_CP) { safe[pl] = me; snd_play(S_GATE, .7f); } if (ev & EV_BOOST) snd_play(S_BOOST, .6f); if (ev & EV_LAND && me.land > .15f) snd_play(S_LAND, .3f+me.land*.5f); if (ev & (EV_WALL | EV_OFF)) snd_play(S_HIT, .7f);
            }
            pl = 0; if (cars[0].done || cars[1].done) tail++;
            if (win < 0 && ((cars[0].done && cars[1].done) || tail > 480)) { win = front(&cars[1]) > front(&cars[0]); duel_wins[win]++; snd_play(S_FINISH, .9f); }
        }
        if (!paused) { const Car *c = len(cars[1].v) > len(cars[0].v) ? &cars[1] : &cars[0]; snd_car(c, count > 0); }
        sec(SEC_SIM); draw2(); hud_mode(); bool sd = sv.side; if (sd) fill(159, 0, 161, 240, RGBA32(6, 8, 20, 255)); else fill(0, 119, 320, 121, RGBA32(6, 8, 20, 255));
        bool lead = front(&cars[1]) > front(&cars[0]);
        for (int i = 0; i < 2; i++) { const Car *c = &cars[i]; int y = sd ? 0 : i*121, x0 = sd ? i*154 : 0, xr = sd && !i ? 150 : 313, yb = sd ? 113 : y, mx = sd ? 80+i*160 : 160; txt(F_NUM, 2, xr-25, yb+88, c->boost > 0 ? YEL : WHITE, "%d", (int)lroundf(len(c->v)*3.6f)); txt(F_SMALL, 0, xr-22, yb+98, GREY, "KMH"); txt(F_SMALL, 0, x0+18, yb+99, GREY, "GATE %d/%d", c->cp, T.ncp); if (count > 60) txt(F_MED, sd && i ? 2 : 0, sd && i ? 302 : 18, sd ? 12 : y+12-i*4, lead == i ? YEL : WHITE, lead == i ? "1ST" : "2ND");
            if (c->lost) { fill(mx-62, y+46, mx+62, y+70, RGBA32(200, 30, 40, 220)); txt(F_MED, 1, mx, y+48, WHITE, "OFF THE TRACK"); } else if (c->done && win < 0) { fill(mx-62, y+46, mx+62, y+70, RGBA32(30, 90, 220, 220)); txt(F_MED, 1, mx, y+48, WHITE, "FINISH %s", fmt_time(b, lroundf(c->fin*1000))); } }
        fill(124, 8, 196, 27, RGBA32(6, 8, 20, 150)); txt(F_MED, 1, 160, 8, WHITE, "%s", fmt_time(b, clock ? clock*50/3 : 1));
        if (count < 0) for (int i = 0; i < 2; i++) txt(F_BIG, 1, sd ? 80+i*160 : 160, sd ? 70 : 26+i*112, WHITE, "%d", 1+(-count-1)/18); else if (count < 40) for (int i = 0; i < 2; i++) txt(F_BIG, 1, sd ? 80+i*160 : 160, sd ? 70 : 26+i*112, GREEN, "GO!");
        if (paused) { hud_mode(); fill(96, 62, 224, 160, RGBA32(6, 8, 20, 220)); txt(F_MED, 1, 160, 68, CYAN, "PAUSED"); static const char *o[] = {"CONTINUE", "START AGAIN", "LEAVE"}; for (int i = 0; i < 3; i++) txt(F_MED, 1, 160, 92+i*21, i == sel ? YEL : GREY, "%s", o[i]); }
        if (win >= 0) {
            hud_mode(); fill(70, 56, 250, 186, RGBA32(6, 8, 20, 225)); txt(F_SMALL, 1, 160, 61, GREY, "%s", TRACKS[track].name); txt(F_MED, 1, 160, 75, YEL, "PLAYER %d WINS", win+1);
            for (int i = 0; i < 2; i++) { txt(F_SMALL, 0, 86, 99+i*14, i == win ? WHITE : GREY, "PLAYER %d", i+1); if (cars[i].done) txt(F_SMALL, 2, 234, 99+i*14, i == win ? WHITE : GREY, "%s", fmt_time(b, lroundf(cars[i].fin*1000))); else txt(F_SMALL, 2, 234, 99+i*14, GREY, "NOT FINISHED"); }
            txt(F_NUM, 1, 160, 127, CYAN, "%d-%d", duel_wins[0], duel_wins[1]); txt(F_SMALL, 0, 82, 166, YEL, "A  AGAIN"); txt(F_SMALL, 1, 160, 166, WHITE, "B  TRACKS"); if (track < NTRK-1) txt(F_SMALL, 2, 238, 166, WHITE, "Z  NEXT");
        }
        sec(SEC_HUD); gfx_end();
        if (act) { if (sel == 1) goto restart; snd_quiet(); return R_MENU; }
        if (over) { if (pr.a) goto restart; if (pr.b) { snd_quiet(); return R_MENU; } if (pr.z && track < NTRK-1) { snd_quiet(); return R_NEXT; } }
    }
}

// The autopilot at the wheel: behind the title screen, and for the benchmark.
bool bench_two;
void show_run(int track, float secs, int mul_, bool (*each)(void)) {
    pl = 0; world_load(track); duel_line_up(); car_reset(&me); car_reset(&ghostcar); cam_snap(&me); fx_reset(); EYE.shake = EYE.lean = EYE.pitch = 0; gfx_resync(); diag_reset(); int n = 0;
    for (int k = 0; k < test_skip; k++) { Input in = car_auto(&me, &LINES[track]); car_step(&me, &in); cam_step(&me); }
    while (n < secs*60 && !me.done) {
        int st = gfx_begin(); snd_update(); sec(SEC_SND); Input in = {0};
        for (int k = 0; k < st*mul_; k++, n++) { in = car_auto(&me, &LINES[track]); int ev = car_step(&me, &in); if (mul_ > 1 && n > 60) { Input g = car_auto(&ghostcar, &LINES[track]); car_step(&ghostcar, &g); } car_fx(&me, &in, ev); fx_step(); cam_step(&me);
            if (bench_two) { pl = 1; if (n > 20) { Input i2 = car_auto(&me, &LINES[track]); car_step(&me, &i2); } cam_step(&me); pl = 0; } }
        if (mul_ > 1 || bench) snd_car(&me, in.gas); sec(SEC_SIM);
        Pose g = pose(&ghostcar); if (bench_two) draw2(); else draw(0, bench ? &g : NULL, 1, NULL);
        if (bench && !(off & OFF_HUD)) hud(track, lroundf(me.steps*DT*1000), 1, -1234, false, "GOLD"); bool go = each(); sec(SEC_HUD); gfx_end(); if (!go) break;
    }
    snd_quiet();
}

bool test_end; void test_place(int track, int steps, bool first) {
    if (first) { world_load(track); car_reset(&me); cam_snap(&me); fx_reset(); EYE.shake = EYE.lean = EYE.pitch = 0; detail = test_low ? .3f : 1; off = OFF_AUTO | OFF_CARS; }
    for (int k = 0; k < steps; k++) { Input in = car_auto(&me, &LINES[track]); car_step(&me, &in); cam_step(&me); } test_end = me.done; EYE.shake = 0; draw(0, NULL, 0, NULL);
}
