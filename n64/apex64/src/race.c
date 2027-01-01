// One session: grid, race, results, replay and the attract demo.
#include "game.h"
Racer rc[MAXRACE]; int nrc, race_ms, humans = 1;            // the first `humans` racers have a controller each
static const char *DRIVERS[] = { "YOU", "M. HALLA", "R. DUARTE", "K. ISHII", "S. WINTER", "J. OKORO" };

// ------------------------------------------------------------------ replay store
typedef struct { int16_t x, z, y, yaw; int8_t pitch, roll, steer; uint8_t rpm; int16_t spd; uint8_t fl, gp; } Rec;   // 16 bytes
static Rec *rec; static int nrec, caprec; static float rect; static int rec_fin;
#define RECHZ 15.0f

static void rec_push(void) {
    if (!rec || nrec >= caprec) return;
    for (int i = 0; i < nrc; i++) {
        Phys *p = &rc[i].p; CarPose *o = &p->pose; Rec *q = &rec[nrec*nrc+i];
        q->x = o->pos.x*30; q->z = o->pos.z*30; q->y = o->pos.y*250; q->yaw = o->yaw*10430.f; q->pitch = CLAMPF(o->pitch*400, -127, 127); q->roll = CLAMPF(o->roll*400, -127, 127);
        q->steer = CLAMPF(o->steer*200, -127, 127); q->rpm = p->rpm/50; q->spd = p->u*200; q->fl = (o->brake ? 1 : 0) | (int)(CLAMPF(p->skid, 0, 1)*7)*2 | (int)(CLAMPF(p->throttle, 0, 1)*7)*16; q->gp = o->ground_n[0]*300+128;
    }
    nrec++;
}
static void rec_get(float t, int i, CarPose *o, float dt) {
    float q = CLAMPF(t*RECHZ, 0, nrec-1.01f); int k = q; float f = q-k; Rec *a = &rec[k*nrc+i], *b = &rec[(k+1)*nrc+i];
    #define L(m, s) (lerpf(a->m, b->m, f)*(s))
    o->pos = (vec3){{L(x, 1/30.f), L(y, .004f), L(z, 1/30.f)}}; float y0 = a->yaw/10430.f; o->yaw = y0+wrapa(b->yaw/10430.f-y0)*f;
    o->pitch = L(pitch, .0025f); o->roll = L(roll, .0025f); o->steer = L(steer, .005f); o->rpm = L(rpm, 50); o->speed = L(spd, .005f);
    o->brake = a->fl & 1; o->skid = ((a->fl>>1) & 7)/7.f; o->throttle = ((a->fl>>4) & 7)/7.f; o->ground_n[0] = (L(gp, 1)-128)/300; o->ground_n[1] = 0; o->ground_n[2] = 0;
    for (int w = 0; w < 4; w++) o->spin[w] = fm_fmodf(o->spin[w]+o->speed/CAR_GEO[rc[i].car].tyre*dt+20*PI, 2*PI);
    TPos *tp = &rc[i].p.tp; track_locate(tp, o->pos.x, o->pos.z, false); Surf s; track_surf(tp, &s); o->light = s.light; rc[i].p.x = o->pos.x; rc[i].p.z = o->pos.z;
}

// ------------------------------------------------------------------ cameras
static float cam_yaws[2], cam_hs[2]; static int tv_i; static float shakes[2];
// C-down, or R when it is not needed to change gear
static bool looks_back(int i, joypad_buttons_t h) { return h.c_down || (h.r && rc[i].p.autobox); }
static void chase_cam(const CarPose *o, int who, int mode, bool back, float dt, float wide) {
    #define cam_yaw cam_yaws[who]
    #define cam_h cam_hs[who]
    #define shake shakes[who]
    float y = o->yaw, R[9]; car_basis(o->yaw, o->pitch, o->roll, R); cam.roll = 0;
    const CarGeo *g = &CAR_GEO[rc[who].car];
    if (back) { cam_yaw = y; cam_h = fm_sinf(o->ground_n[0]); }     // from the boot, nothing of the car in the way; ahead again at once afterwards
    if (mode == 2 || back) {                                      // bumper view
        float s = back ? -1 : 1, z = back ? g->wb*.5f+.2f : g->wb*.5f+g->fo-.10f;
        for (int i = 0; i < 3; i++) { cam.pos.v[i] = o->pos.v[i]+R[6+i]*z*s+R[3+i]*(g->heady+.22f); cam.target.v[i] = cam.pos.v[i]+R[6+i]*s*10-(i == 1 ? .25f : 0); }
        cam.fov = view.split ? 35+wide*6 : 54+wide*8; cam.roll = -o->roll*.6f; cam.near = .45f; return;
    }
    float k = 1-expf(-dt*9); cam_yaw += wrapa(y-cam_yaw)*k; cam.near = 1.2f;
    float d = (mode == 1 ? 7.2f : 5.35f)+g->len*.10f, h = mode == 1 ? 2.2f : 1.28f, sy, cy; fm_sincosf(cam_yaw, &sy, &cy);
    d += wide*.45f; float n = shake*(frandf()-.5f)*.06f;
    float gp = fm_sinf(o->ground_n[0]); cam_h += (gp-cam_h)*fminf(1, dt*5);
    cam.pos = (vec3){{o->pos.x-sy*d, o->pos.y+h-cam_h*d*.75f+n, o->pos.z-cy*d}}; cam.target = (vec3){{o->pos.x+sy*3, o->pos.y+(mode == 1 ? 1.0f : .92f)+cam_h*3, o->pos.z+cy*3}}; cam.fov = view.split ? 32+wide*6 : 50+wide*9;      // half the height, nearly the same width
}
#undef cam_yaw
#undef cam_h
#undef shake
// Two halves, each with its own sight: everything is drawn twice, so each half gets less of it.
static void set_view(int i, bool split) { view = split ? (View){ i*SCRH/2, SCRH/2, i, true, .50f, 3.0f } : (View){ 0, SCRH, 0, false, 1, 1 }; }
static void tv_cam(const CarPose *o, float s, bool cut) {
    cam.near = .8f; int n = trk.h->ncams, best = tv_i; float bd = 1e9f;
    for (int i = 0; i < n; i++) { float ds = (trk.cams[i].at+7)*trk.ds-s; while (ds < -trk.len/2) ds += trk.len; while (ds > trk.len/2) ds -= trk.len; if (ds < -14) ds = 1e6f-ds; if (ds < bd) { bd = ds; best = i; } }
    static vec3 aim; vec3 at = {{o->pos.x, o->pos.y+.6f, o->pos.z}}; bool nw = best != tv_i || cut; tv_i = best;
    if (best % 4 == 3) {                                          // every fourth shot rides with the car
        float sy, cy; fm_sincosf(o->yaw+2.55f, &sy, &cy); cam.pos = (vec3){{o->pos.x+sy*4.4f, o->pos.y+.75f, o->pos.z+cy*4.4f}}; cam.target = at; cam.target.y -= .1f; cam.fov = 46; cam.roll = 0; aim = at; return;
    }
    TvCam *c = &trk.cams[best]; cam.pos = (vec3){{c->x, c->y, c->z}}; if (nw) aim = at; else t3d_vec3_lerp(&aim, &aim, &at, .45f);
    cam.target = aim; float d = t3d_vec3_distance(&cam.pos, &at); cam.fov = CLAMPF(520/(d+1), 30, 58); cam.roll = 0;       // no narrower: the zoom multiplies coordinates, and big road pieces overflow the RSP's 16 bits and vanish
}

// ------------------------------------------------------------------ drawing
static void draw_world(int me, bool me_visible) {
    const TrackInfo *t = trk.inf; bool night = t->theme == 3; float far = view.split ? 1.25f : cam.fov/50, f0 = t->fog0*view.fog, f1 = t->fog1*view.fog; uint8_t am[4], su[4]; for (int i = 0; i < 3; i++) { am[i] = t->amb[i]*255; su[i] = fminf(255, t->sun[i]*255); } am[3] = su[3] = 255;
    gfx_camera(&cam); if (diag.off & DG_FILL) rdpq_set_scissor(80, 60, 240, 180); if (diag.off & DG_NARROW) rdpq_set_scissor(32, 0, 288, 240); if (!(diag.off & DG_SKY)) track_draw_sky(); PROF(6); track_draw(); PROF(7);
    // shadows, headlight pools and skids share the track's coordinates
    float I[9] = {1,0,0, 0,1,0, 0,0,1}; T3DMat4FP *m = gfx_mat(); gfx_mat_trs(m, I, (vec3){{0,0,0}}, .5f);
    float ds[MAXRACE]; int ord[MAXRACE]; bool vis[MAXRACE];
    for (int i = 0; i < nrc; i++) {
        CarPose *o = &rc[i].p.pose; ds[i] = t3d_vec3_distance(&cam.pos, &o->pos)*far; ord[i] = i; vec3 c = {{o->pos.x*WU, (o->pos.y+.6f)*WU, o->pos.z*WU}};
        vis[i] = t3d_frustum_vs_sphere(&vp.viewFrustum, &c, 2.6f*WU) && ds[i] < f1 && (i != me || me_visible) && (i == me || track_sees(&rc[i].p.tp));
    }
    for (int i = 0; i < nrc; i++) for (int j = i+1; j < nrc; j++) if (ds[ord[j]] < ds[ord[i]]) { int q = ord[i]; ord[i] = ord[j]; ord[j] = q; }
    t3d_matrix_push(m); t3d_fog_set_enabled(false);
    rdpq_sync_pipe(); rdpq_mode_begin();
    rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (TEX0,0,SHADE,0))); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_fog(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE);
    rdpq_mode_zbuf(true, false); rdpq_mode_zmode(ZMODE_DECAL); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_end();
    if (night) {                                                  // light thrown on the road
        rdpq_sprite_upload(TILE0, spr_beam, NULL); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT);
        for (int i = 0; i < nrc; i++) if (ds[i] < 90 && rc[i].p.pose.light > .95f) {
            CarPose *o = &rc[i].p.pose; float G[9]; car_basis(o->yaw, o->ground_n[0], o->ground_n[1], G); T3DVertPacked *v = gfx_verts(4);
            for (int k = 0; k < 4; k++) { float a = k & 1 ? 1 : -1, b = k & 2 ? 19 : 1.6f; a *= k & 2 ? 4.6f : 1.6f; vec3 q; for (int j = 0; j < 3; j++) q.v[j] = o->pos.v[j]+G[j]*a+G[3+j]*.03f+G[6+j]*b; quad_vert(v, k, q, k & 1 ? 32 : 0, k & 2 ? 63 : 0, 0xFFF0C878); }
            t3d_vert_load(v, 0, 4); t3d_quad_draw_unindexed(0, 1); t3d_tri_sync();
        }
        rdpq_sync_pipe();
    }
    rdpq_sprite_upload(TILE0, spr_shadow, NULL); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT);
    bool nz = false; for (int i = 0; i < nrc; i++) if (vis[i] && ds[i] < 160) { bool q = i == me && ds[me] < 13; if (q != nz) { rdpq_mode_zbuf(!q, false); nz = q; }   // nothing can hide the shadow of the car being followed
        car_shadow(&rc[i].look, &rc[i].p.pose, night ? 150 : 185); }
    t3d_matrix_pop(1); t3d_fog_set_enabled(true); PROF(8);
    for (int k = 0; k < nrc; k++) { int i = ord[k]; if (!vis[i]) continue; int lod = i != me ? ds[i] < 5.5f ? 0 : ds[i] < 17 ? 1 : 2 : ds[i] < 11 ? 0 : ds[i] < 30 ? 1 : 2; if (view.split && !lod) lod = 1; car_env(t->look, -rc[i].p.tp.s*2.2f-rc[i].p.pose.yaw*10); car_draw(&rc[i].look, &rc[i].p.pose, lod, i == me && ds[i] < 17, am, su, ds[i] > f0, ds[i] < 48); }
    PROF(9); t3d_fog_set_enabled(false); t3d_matrix_push(m); fx_draw(); PROF(10);
    bb_begin(spr_glow, false); for (int i = 0; i < nrc; i++) if (vis[i] && ds[i] < 190) car_lights(&rc[i].look, &rc[i].p.pose, night || rc[i].p.pose.light < .9f, false); bb_end();
    t3d_matrix_pop(1);
}

static void effects(int i, float dt) {
    Racer *r = &rc[i]; Phys *p = &r->p; CarPose *o = &p->pose; float sy, cy; fm_sincosf(p->yaw, &sy, &cy); if (humans == 1 && t3d_vec3_distance(&cam.pos, &o->pos) > 70) { for (int w = 0; w < 4; w++) fx_skid(i, w, o->pos, o->pos, 0); return; }
    for (int w = 0; w < 4; w++) {
        float a = (w & 1 ? -1 : 1)*(p->g->wid*.5f-p->g->tw*.5f), b = (w < 2 ? 1 : -1)*p->g->wb*.5f; vec3 q = {{o->pos.x+cy*a+sy*b, o->pos.y, o->pos.z-sy*a+cy*b}};
        float d = p->tp.d+(q.x-o->pos.x)*p->sf.rx+(q.z-o->pos.z)*p->sf.rz; q.y = track_height(&p->sf, d)+((q.x-o->pos.x)*p->sf.fx+(q.z-o->pos.z)*p->sf.fz)*p->sf.slope;
        float V = fabsf(p->u)+fabsf(p->v), s = p->sat[w]; bool off = fabsf(d) > p->sf.w+1.1f && trk.inf->theme < 2;
        vec3 side = {{cy, 0, -sy}}; fx_skid(i, w, q, side, !off && V > 3 && s > 1.25f ? CLAMPF((s-1.1f)*.9f, .25f, 1) : 0);
        q.y += .22f; vec3 v = {{p->vx*.25f+(frandf()-.5f), .5f, p->vz*.25f+(frandf()-.5f)}};
        if (off && V > 6) { if (frandf() < .45f) fx_smoke(q, v, .3f, .7f, p->offroad & 2 ? RGBA32(196, 170, 126, 190) : RGBA32(150, 140, 96, 130)); }
        else if (V > 4 && s > 1.9f && frandf() < .45f) fx_smoke(q, v, .26f, .8f, trk.inf->theme == 3 ? RGBA32(150, 150, 176, 84) : RGBA32(236, 236, 240, 92));
    }
    (void)dt;
}

static int cmp_place(const void *a, const void *b) {
    const Racer *x = &rc[*(const int *)a], *y = &rc[*(const int *)b]; if (x->done != y->done) return x->done ? -1 : 1;
    if (x->done) return x->finish_ms-y->finish_ms; return x->prog > y->prog ? -1 : 1;
}

static int order[MAXRACE];
#ifdef TEST_SCENE
extern void test_overlay(void); extern int test_auto, test_at, test_phase;
#else
enum { test_auto = 0, test_at = -1, test_phase = 0 };
#endif

// ------------------------------------------------------------------ session
RaceResult race_run(const RaceSetup *S) {
    RaceResult res = {0}; bool attract = S->mode == MODE_ATTRACT, trial = S->mode == MODE_TRIAL; int np = humans = S->players == 2 ? 2 : 1; bool duel = np == 2;
restart:
    hud_2d(); rspq_wait();
    memset(&res, 0, sizeof res); srand(diag.run || test_osd & 2 ? 1 : TICKS_READ()); track_load(S->track); fx_reset(); nrc = S->ncars; race_ms = 0; tv_i = -1; shakes[0] = shakes[1] = 0; set_view(0, false);
    for (int i = 0; i < nrc; i++) {
        Racer *r = &rc[i]; CarLook lk = r->look; uint16_t *pf = r->prof; memset(r, 0, sizeof *r); r->look = lk; if (pf) free(pf);
        r->car = i ? S->rivals[i-1] : S->car; r->paint = duel && i == 1 ? S->paint2 : i ? CARS[r->car].paint[(i*5+S->track) % 6] : S->paint; r->ai = i >= np || attract || test_auto || diag.run; r->name = duel && i < 2 ? i ? "PLAYER 2" : "PLAYER 1" : DRIVERS[i];
        Tune t = {0}; if (!i) t = S->tune; else if (i >= np && S->skill > .93f) t = (Tune){1, 1, 0, 1};
        int slot = i ? i-1 : nrc-1; if (attract) slot = i; float gs = trial ? -90 : -12-slot*8.5f; if (duel) { slot = i < 2 ? i : i-2; gs = -12-(i < 2 ? nrc-2 : slot)*8.5f; }      // the two of them side by side, rivals ahead
        if (test_at >= 0) gs += test_at; phys_init(&r->p, r->car, t, gs, trial ? line_at(gs) : slot & 1 ? 2.3f : -2.3f);
        r->lap = test_phase == 2 ? S->laps-1 : -1; r->prog = r->p.tp.s+r->lap*trk.len; car_look_init(&r->look, r->car, r->paint); car_model(r->car);
        r->aggr = S->skill*(attract ? 1 : 1-.012f*i+.02f*(frandf()-.5f)); build_profile(r, r->aggr);
        if (!r->ai) { r->p.autobox = sv.opt_auto; r->p.abs = sv.opt_abs; r->p.tcs = sv.opt_tcs; r->p.assist = sv.opt_assist; }
    }
    if (!rec) { size_t n; rec = gfx_spare(&n); caprec = n/sizeof(Rec); }
    int cap = caprec; nrec = 0; rect = 0; rec_fin = 0; caprec = cap/nrc;
    snd_engine_start(CARS[rc[0].car].engine, CARS[rc[nrc > 1 ? 1 : 0].car].engine, duel); snd_music(attract ? 1+S->track % 2 : 1+(S->track & 1));
    int phase = attract || test_phase || diag.run ? 2 : duel ? 1 : 0, look[2] = { diag.run ? 0 : sv.opt_cam, 0 }, menu = 0, best = S->mode == MODE_TRIAL ? *save_best(S->track) : 0; float pt = 0, msgt[2] = {0}, fin_t = 0, late = 0, fade = 1, clock = 0, rt = 0; const char *msg[2] = {0}; bool paused = false, done = false; int beep = 0;
    for (int i = 0; i < np; i++) { cam_yaws[i] = rc[i].p.yaw; cam_hs[i] = 0; } uint32_t t0 = TICKS_READ(); float stick[2] = {0}; bool again = false; int replay = 0; for (int i = 0; i < nrc; i++) order[i] = i;
    if (attract || diag.run) for (int i = 0; i < nrc; i++) { Phys *p = &rc[i].p; for (int k = 0; k < 4; k++) p->w[k] = 25/p->g->tyre; p->vx = 25*p->sf.fx; p->vz = 25*p->sf.fz; p->gear = 2; }
    bool marked = false; diag.race = true; diag_reset();
    while (!done) {
        gfx_wait();                                               // first, so the controls are read as late as possible
        uint32_t t1 = TICKS_READ(); float dt = CLAMPF(TICKS_DISTANCE(t0, t1)/(float)TICKS_PER_SECOND, .016f, .100f); t0 = t1;
#ifdef TEST_SCENE
        if (test_osd & 2) dt = 1/15.f;                        // timing runs draw the same frames however fast they go
#endif
        joypad_poll(); joypad_inputs_t in = joypad_get_inputs(JOYPAD_PORT_1); joypad_buttons_t pr = joypad_get_buttons_pressed(JOYPAD_PORT_1);
        joypad_inputs_t pin[2] = {in}; joypad_buttons_t pp[2] = {pr};
        if (duel) {                                                // either player may pause and use the menus
            pin[1] = joypad_get_inputs(JOYPAD_PORT_2); pp[1] = joypad_get_buttons_pressed(JOYPAD_PORT_2); pr.raw |= pp[1].raw; in.btn.raw |= pin[1].btn.raw; if (abs(pin[1].stick_y) > abs(in.stick_y)) in.stick_y = pin[1].stick_y;
        }
        Racer *me = &rc[0]; Phys *mp = &me->p;
        if (attract && (pr.a || pr.start || pr.b)) { snd_sfx(SFX_OK, .8f); res.quit = true; done = true; }
        if (attract && clock > 75) done = true;
        if (diag.run) { if (pr.b || pr.start) { res.quit = done = true; pr.start = 0; } if (!marked && clock > 1.5f) { marked = true; diag_mark(); } if (clock > 11) { diag_store(); break; } }
        if (pr.start && !attract && phase >= 1 && phase <= 2) { paused = !paused; menu = 0; snd_sfx(paused ? SFX_OK : SFX_BACK, .8f); }
        if (paused) {
            int n = 3, dy = (in.btn.d_down || in.stick_y < -40)-(in.btn.d_up || in.stick_y > 40); static int ld; if (dy && dy != ld) { menu = (menu+dy+n) % n; snd_sfx(SFX_MOVE, .7f); } ld = dy;
            if (pr.a) { snd_sfx(SFX_OK, .8f); if (menu == 0) paused = false; else if (menu == 1) { again = done = true; } else { res.quit = done = true; } }
        }
        PROF_START(); if (!paused) {
            clock += dt; pt += dt; for (int i = 0; i < np; i++) msgt[i] -= dt;
            if (phase == 0) { if (pr.a || pr.start || pt > 6.5f) { phase = 1; pt = 0; beep = 0; cam_yaws[0] = mp->yaw; } }
            else if (phase == 1 && !replay) {
                if (trial) { phase = 2; msg[0] = "GO!"; msgt[0] = 1.2f; }
                else { int b = (int)pt; if (b != beep || (b == 0 && pt-dt <= 0)) { beep = b; if (b < 3) snd_sfx(SFX_BEEP, .9f); } if (pt >= 3) { phase = 2; msg[0] = msg[1] = "GO!"; msgt[0] = msgt[1] = 1.0f; snd_sfx(SFX_GO, 1); } }
            }
            if (phase < 3) {
                // controls
                Ctrl hc[2] = {0};
                for (int i = 0; i < np; i++) {
                    Ctrl *c = &hc[i]; Racer *r = &rc[i]; Phys *p = &r->p; joypad_buttons_t h = pin[i].btn, e = pp[i]; float *st = &stick[i];
                    float sx = CLAMPF(pin[i].stick_x/72.f, -1, 1); if (fabsf(sx) < .07f) sx = 0; else sx = (sx > 0 ? 1 : -1)*powf((fabsf(sx)-.07f)/.93f, 1.35f);
                    float dg = (h.d_right ? 1 : 0)-(h.d_left ? 1 : 0); if (dg != 0) { *st += CLAMPF(dg-*st, -dt*3.4f, dt*3.4f); sx = *st; } else *st -= CLAMPF(*st, -dt*6, dt*6);
                    c->steer = -sx; c->throttle = h.a ? 1 : 0; c->brake = h.b ? 1 : 0; c->handbrake = h.z; c->shift = (e.r ? 1 : 0)-(e.l ? 1 : 0);
                    if (e.c_up) { look[i] = (look[i]+1) % 3; if (!i) sv.opt_cam = look[i]; }
                    if (e.c_left && phase == 2 && !r->done) { float s0 = p->tp.s; Phys o = *p; phys_init(p, r->car, o.tune, s0, line_at(s0)); p->autobox = o.autobox; p->abs = o.abs; p->tcs = o.tcs; p->assist = o.assist; }
                    if (phase == 1 || phase == 0) { p->rpm += ((h.a ? 5600 : 950)-p->rpm)*fminf(1, dt*5); }
                }
                static float acc; acc += dt; int steps = (int)(acc/STEP) & ~1; acc -= steps*STEP; bool go = phase == 2;   // rivals take every other step
                static Ctrl ac[MAXRACE]; if (go) for (int i = 0; i < nrc; i++) if (rc[i].ai) ai_drive(&rc[i], &ac[i], dt);
                for (int i = 0; i < nrc && go; i++) {                 // slipstream
                    rc[i].p.draft = 0; for (int j = 0; j < nrc; j++) if (j != i) { float d = rc[j].p.tp.s-rc[i].p.tp.s; if (d > 4 && d < 32 && fabsf(rc[j].p.tp.d-rc[i].p.tp.d) < 1.4f) rc[i].p.draft = fmaxf(rc[i].p.draft, 1-d/32); }
                }
                for (int k = 0; k < steps && go; k++) {
                    race_ms += 0; for (int i = 0; i < nrc; i++) { if (!rc[i].ai) { phys_step(&rc[i].p, &hc[i], STEP); hc[i].shift = 0; } else if ((k+i) & 1) phys_step(&rc[i].p, &ac[i], STEP*2); }
                    if (k & 1) for (int i = 0; i < nrc; i++) for (int j = i+1; j < nrc; j++) phys_collide(&rc[i].p, &rc[j].p);
                }
                if (go) {
                    static float msf; msf += steps*STEP*1000; int w = msf; msf -= w; race_ms += w;
                    for (int i = 0; i < nrc; i++) {
                        Racer *r = &rc[i]; Phys *p = &r->p; phys_pose(p); effects(i, dt);
                        float np = r->lap*trk.len+p->tp.s, jump = np-r->prog; if (jump < -trk.len*.5f) { r->lap++; } else if (jump > trk.len*.5f) r->lap--; else goto same;
                        if (np < r->prog && r->lap >= 0) {
                            if (r->lap > 0 && race_ms > r->lap_start+8000) { r->last = race_ms-r->lap_start; if (!r->best || r->last < r->best) r->best = r->last;
                                if (duel && i < 2 && r->lap == S->laps-1) { msg[i] = "FINAL LAP"; msgt[i] = 2; snd_sfx(SFX_GO, .7f); }
                                else if (!i && !attract) { if (trial && (!best || r->last < best)) { best = r->last; *save_best(S->track) = best; *save_bestcar(S->track) = me->car; save_write(); res.newbest = true; msg[0] = "NEW RECORD"; msgt[0] = 2.5f; snd_sfx(SFX_CASH, 1); } else if (r->lap == S->laps-1 && !trial) { msg[0] = "FINAL LAP"; msgt[0] = 2; snd_sfx(SFX_GO, .7f); } } }
                            r->lap_start = race_ms; if (r->lap == 0 && trial && !i) { msg[0] = "TIME ATTACK"; msgt[0] = 1.6f; }
                        }
                        same: r->prog = r->lap*trk.len+p->tp.s;
                        if (!attract && !trial && !r->done && r->lap >= S->laps) { r->done = true; r->finish_ms = race_ms; if (i < np) { r->ai = true; p->autobox = true; if (!duel) fin_t = .01f; else snd_sfx(late > 0 ? SFX_GO : SFX_CASH, 1); build_profile(r, .72f); } }
                    }
                    qsort(order, nrc, sizeof(int), cmp_place); for (int i = 0; i < nrc; i++) rc[order[i]].place = i+1;
                    if (duel && phase == 2) {                          // ends soon after the second of them is home, or a minute after the first
                        for (int i = 0; i < 2; i++) if (rc[i].done) { static const char *f[] = {"FINISH", "YOU WIN!", "FINISHED 2ND", "FINISHED 3RD", "FINISHED 4TH"}; msg[i] = f[rc[i].place <= 4 ? rc[i].place : 0]; msgt[i] = 1; }
                        if (rc[0].done || rc[1].done) late += dt; if ((rc[0].done && rc[1].done) || late > 60) { if (!fin_t) fin_t = 2; }
                    } else if (fin_t > 0 && msgt[0] < 0 && fin_t < 3) { static char mb[24]; sprintf(mb, me->place == 1 ? "YOU WIN!" : "FINISH"); msg[0] = mb; msgt[0] = 3.4f; if (fin_t < .02f) snd_sfx(me->place == 1 ? SFX_CASH : SFX_GO, 1); }
                    if (!attract) { rect += dt; while (rect > 1/RECHZ) { rect -= 1/RECHZ; rec_push(); } }
                    if (fin_t > 0) { fin_t += dt; if (fin_t > 5.5f) { phase = 3; pt = 0; res.pos = me->place; res.time_ms = me->finish_ms; res.best_ms = me->best; for (int i = 0; i < nrc; i++) if (!rc[i].done) { rc[i].finish_ms = race_ms+(int)((S->laps*trk.len-rc[i].prog)/fmaxf(18, trk.len*S->laps*1000.f/race_ms)*1000); } snd_music(3); } }
                } else for (int i = 0; i < nrc; i++) phys_pose(&rc[i].p);
                for (int i = 0; i < np; i++) {
                    Phys *p = &rc[i].p; joypad_port_t port = JOYPAD_PORT_1+i; bool rum = joypad_get_rumble_supported(port);
                    if (p->hit > 1.2f) { snd_sfx(SFX_HIT, fminf(1, p->hit*.12f)); shakes[i] = fminf(1.5f, p->hit*.2f); if (rum) joypad_set_rumble_active(port, true); } else if (shakes[i] < .3f && rum) joypad_set_rumble_active(port, false);
                    shakes[i] *= 1-dt*5; static int lg[2]; if (p->gear != lg[i]) { if (phase == 2 && p->gear > 1 && p->gear > lg[i]) { snd_sfx(SFX_SHIFT, .35f); if (p->turbo > .6f) snd_sfx(SFX_BLOW, .4f); } lg[i] = p->gear; }
                }
                for (int i = 0; i < nrc; i++) rc[i].p.hit = 0;
            } else {                                                  // replay behind the results, or full screen
                if (rec && nrec > 20) { rt += dt; if (rt*RECHZ > nrec-3) { rt = 0; tv_i = -1; fx_reset(); if (replay) { replay = 0; } } for (int i = 0; i < nrc; i++) { rec_get(rt, i, &rc[i].p.pose, dt); rc[i].p.rpm = rc[i].p.pose.rpm; rc[i].p.u = rc[i].p.pose.speed; } }
                if (pr.a || pr.start) { if (replay) replay = 0; else if (pt > .8f) { snd_sfx(SFX_OK, .8f); done = true; } }
                if (pr.b || pr.z) { if (!replay && pt > .5f && nrec > 20) { replay = 1; rt = 0; tv_i = -1; snd_sfx(SFX_OK, .8f); } else replay = 0; }
            }
            fx_update(dt);
        }
        PROF(0);
        CarPose *o = &mp->pose; float sp = CLAMPF((fabsf(mp->u)-20)/45, 0, 1); bool visible = true;
        bool split = duel && phase < 3; if (!split) set_view(0, false);
        if (split) ;                                                 // each half sets up its own, below
        else if (phase == 0) {                                       // grid flyaround
            float a = o->yaw+2.6f+pt*.32f, r = 6.4f-pt*.25f, h = .55f+pt*.16f; if (pt > 3.2f) { a = o->yaw+.55f-(pt-3.2f)*.22f; r = 4.6f; h = .42f+(pt-3.2f)*.1f; }
            float sy, cy; fm_sincosf(a, &sy, &cy); cam.pos = (vec3){{o->pos.x+sy*r, o->pos.y+h, o->pos.z+cy*r}}; cam.target = (vec3){{o->pos.x, o->pos.y+.55f, o->pos.z}}; cam.fov = 44; cam.roll = 0; cam.near = .8f;
        } else if (phase == 3 || attract || fin_t > .9f) { tv_cam(o, mp->tp.s, tv_i < 0); }
        else { bool back = looks_back(0, pin[0].btn); chase_cam(o, 0, look[0], back, dt, sp); visible = look[0] != 2 && !back; }
#ifdef TEST_SCENE
        if (test_phase == 3) { static float tt; static int tn; tt += dt; if (tt > 1.3f) { tt = 0; tn++; float s0 = fm_fmodf(tn*trk.len/14.3f, trk.len); phys_init(mp, me->car, S->tune, s0, line_at(s0)); mp->vx = 25*mp->sf.fx; mp->vz = 25*mp->sf.fz; mp->gear = 3; for (int k = 0; k < 4; k++) mp->w[k] = 25/mp->g->tyre; cam_yaws[0] = mp->yaw; me->lap = 0; me->prog = s0; } }
#endif
        // sound
        float quiet = phase == 3 && !replay ? .25f : attract ? .35f : 1; if (paused) quiet = 0; snd_engine(mp->rpm, phase < 2 ? pin[0].btn.a : o->throttle, quiet, mp->sp->redline);
        float skid = o->skid, wind = sp, rough = mp->rough*CLAMPF(fabsf(mp->u)/20, 0, 1);
        if (duel) { Phys *q = &rc[1].p; snd_second(q->rpm, phase < 2 ? pin[1].btn.a : q->pose.throttle, quiet, q->sp->redline); skid = fmaxf(skid, q->pose.skid); wind = fmaxf(wind, CLAMPF((fabsf(q->u)-20)/45, 0, 1)); rough = fmaxf(rough, q->rough*CLAMPF(fabsf(q->u)/20, 0, 1)); }
        int nr = 1; float nd = 1e9f; for (int i = 1; i < nrc; i++) { float d = t3d_vec3_distance(&cam.pos, &rc[i].p.pose.pos); if (d < nd) { nd = d; nr = i; } }
        if (nrc > 1 && !duel) { float x, y, w; vec3 q = rc[nr].p.pose.pos; float pan = gfx_project(q, &x, &y, &w) ? CLAMPF((x-160)/200, -.7f, .7f) : 0; snd_rival(rc[nr].p.rpm, rc[nr].p.pose.throttle, quiet*CLAMPF(1-nd/60, 0, 1)*.6f, pan); }
        snd_loops(paused || phase == 0 ? 0 : quiet*CLAMPF(skid*1.2f, 0, 1), quiet*wind, paused ? 0 : quiet*rough); snd_update(); PROF(1);
        // picture
        gfx_begin(); PROF(2); gfx_clear_z();
        if (split) for (int i = 0; i < 2; i++) {
            Phys *p = &rc[i].p; bool back = looks_back(i, pin[i].btn); set_view(i, true); chase_cam(&p->pose, i, look[i], back, dt, CLAMPF((fabsf(p->u)-20)/45, 0, 1)); draw_world(i, look[i] != 2 && !back);
        } else draw_world(0, visible);
        PROF(3); snd_update(); PROF(1); if (split || diag.off & (DG_FILL | DG_NARROW)) rdpq_set_scissor(0, 0, SCRW, SCRH); hud_2d(); if (!split) track_flare();
        if (split) {
            fill(0, SCRH/2-1, SCRW, SCRH/2+1, RGBA32(0, 0, 0, 255)); hud_tex(RGBA32(255, 255, 255, 255)); track_minimap(44, SCRH/2); hud_flat(RGBA32(0, 0, 0, 255)); track_minimap_dots(44, SCRH/2); txt_hold();
            for (int i = 0; i < 2; i++) { Phys *p = &rc[i].p; set_view(i, true); bool wrong = phase == 2 && !rc[i].done && p->u > 4 && fm_cosf(p->yaw)*p->sf.fz+fm_sinf(p->yaw)*p->sf.fx < -.3f; static const char *n[] = {"3", "2", "1"}; hud_split(&rc[i], S->laps, wrong || phase == 1 ? 1 : msgt[i], wrong ? "WRONG WAY" : phase == 1 ? n[pt < 3 ? (int)pt : 2] : msg[i]); }
            txt_flush();
        } else        if (phase == 0) {
            slant(-20, 178, 214, 214, 22, RGBA32(10, 10, 16, 190)); slant(-20, 214, 236, 217, 2, RGBA32(222, 28, 30, 255)); txt(F_MED, ST_WHITE, 0, 18, 194, "%s", S->title ? S->title : trk.inf->name); txt(F_SMALL, ST_GREY, 0, 18, 207, "%s  %.2f km  %d %s", S->title ? trk.inf->name : trk.inf->place, trk.inf->len_km, trial ? 0 : S->laps, trial ? "TIME TRIAL" : "LAPS"); }
        else if (attract) { if (((int)(clock*1.6f)) & 1) txt(F_MED, ST_WHITE, 1, 160, 216, "PRESS START"); static sprite_t *logo; if (!logo) logo = load_spr("logo.rgba32"); rdpq_set_mode_standard(); rdpq_mode_combiner(RDPQ_COMBINER_TEX); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); float k = fminf(1, clock*2.5f); rdpq_sprite_blit(logo, 160-112*HX-(1-k)*300, 22, &(rdpq_blitparms_t){ .scale_x = HX }); txt(F_SMALL, ST_WHITE, 1, 160, 108, "THE 64-BIT DRIVING SIMULATOR"); }
        else if (phase == 3) {
            if (!replay) {
                slant(24, 30, 276, 54, 14, RGBA32(222, 28, 30, 235)); txt(F_MED, ST_WHITE, 0, 44, 48, "RESULTS"); txt(F_SMALL, ST_WHITE, 2, 278, 47, "%s", trk.inf->name); fill(24, 56, 290, 56+nrc*20+6, RGBA32(8, 8, 14, 190)); char b[24];
                for (int i = 0; i < nrc; i++) { Racer *r = &rc[order[i]]; int y = 72+i*20; if (order[i] < np) fill(26, y-13, 288, y+5, RGBA32(255, 206, 48, 60)); int st = order[i] < np ? ST_YEL : ST_WHITE; txt(F_MED, st, 0, 34, y+2, "%d", i+1); txt(F_SMALL, st, 0, 56, y, "%s", r->name); txt(F_SMALL, ST_GREY, 0, 122, y, "%s", CARS[r->car].name); if (i == 0) fmt_time(b, r->finish_ms); else sprintf(b, "+%.3f", (r->finish_ms-rc[order[0]].finish_ms)/1000.f); txt(F_SMALL, st, 2, 282, y, "%s", b); }
                fmt_time(b, me->best); if (duel) { char b2[24]; fmt_time(b2, rc[1].best); txt(F_SMALL, ST_WHITE, 0, 26, 56+nrc*20+20, "BEST LAP   P1  %s    P2  %s", b, b2); } else txt(F_SMALL, ST_WHITE, 0, 26, 56+nrc*20+20, "BEST LAP  %s", b); txt(F_SMALL, ST_GREY, 2, 290, 226, "A  CONTINUE    B  REPLAY");
            } else { if ((int)(rt*2) & 1) txt(F_MED, ST_RED, 0, 20, 30, "REPLAY"); txt(F_SMALL, ST_WHITE, 0, 20, 220, "%s %s   %d km/h", CARS[me->car].make, CARS[me->car].name, (int)(fabsf(o->speed)*3.6f)); }
        } else if (fin_t > .9f) { if (msgt[0] > 0 && msg[0]) txt(F_BIG, ST_WHITE, 1, 160, 92, "%s", msg[0]); }
        else {
            if (!(diag.off & DG_HUD)) hud_race(me, S->laps, S->mode, trial ? best : me->best, msgt[0], msg[0]);
            if (phase == 1 && !trial) txt(F_BIG, ST_WHITE, 1, 160, 96, "%d", 3-(int)pt);
            if (phase == 2 && !fin_t && mp->u > 4 && fm_cosf(mp->yaw)*mp->sf.fz+fm_sinf(mp->yaw)*mp->sf.fx < -.3f) txt(F_BIG, ST_RED, 1, 160, 92, "WRONG WAY");
        }
        if (paused) { fill(0, 0, SCRW, SCRH, RGBA32(6, 6, 12, 130)); static const char *it[] = {"CONTINUE", "RESTART", "QUIT"}; slant(84, 70, 214, 92, 12, RGBA32(222, 28, 30, 240)); txt(F_MED, ST_WHITE, 1, 156, 86, "PAUSED"); for (int i = 0; i < 3; i++) { if (i == menu) slant(84, 98+i*22, 214, 116+i*22, 9, RGBA32(250, 250, 252, 230)); txt(F_MED, i == menu ? ST_DARK : ST_WHITE, 1, 156, 112+i*22, "%s", it[i]); } }
        if (fade > 0) { fade -= dt*2; if (fade > 0) fill(0, 0, SCRW, SCRH, RGBA32(0, 0, 0, (int)(fade*255))); }
#ifdef TEST_SCENE
        test_overlay();
#endif
        PROF(4); gfx_end(); snd_update(); PROF(5);
    }
    diag.race = false; caprec = cap; for (int i = 0; i < np; i++) joypad_set_rumble_active(JOYPAD_PORT_1+i, false); set_view(0, false); humans = 1; snd_engine_stop(); track_free();
    if (again) goto restart;
    for (int i = 0; i < MAXRACE; i++) { if (rc[i].prof) { free(rc[i].prof); rc[i].prof = NULL; } }
    if (!S->pool) car_models_free();
    return res;
}
