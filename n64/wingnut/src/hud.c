// What the players read while driving.
#include "game.h"
static const uint8_t *const IC[IT_N] = ICONS; static struct { char s[20]; float t; color_t c; const uint8_t *face, *what; } msg[NV]; static struct { uint8_t it; float t; } nm[NV]; static float wrong[NV];
const char *ord(int n) { return n == 1 ? "ST" : n == 2 ? "ND" : n == 3 ? "RD" : "TH"; }
static const uint8_t *hue(int d) { const uint8_t *c = DPAL[d][0]; return c[0]+c[1]+c[2] < 200 ? c+3 : c; }          // the colour of its balloons
void hud_reset(void) { memset(msg, 0, sizeof msg); memset(nm, 0, sizeof nm); memset(wrong, 0, sizeof wrong); }
static void say(int v, float t, color_t c, const char *s) { strncpy(msg[v].s, s, 19); msg[v].t = t; msg[v].c = c; msg[v].face = msg[v].what = NULL; }
static const uint8_t *const FC[NDRV] = FACES;
void hud_event(int v, const Kart *k) {
    char b[20]; if (k->ev & EV_LAP) { if (k->lap == R.laps-1) say(v, 2, YEL, "FINAL LAP!"); else { sprintf(b, "LAP %d", k->lap+1); say(v, 1.6f, WHITE, b); } }
    if (k->ev & EV_SLIP) say(v, .8f, CYAN, "SLIPSTREAM!"); if (k->ev & EV_BLOCK) say(v, .9f, GREEN, "BLOCKED!"); if (k->ev & EV_OUT) say(v, 3, RED, "OUT!");
    if (k->ev & EV_CUT) say(v, 1.2f, YEL, "SHORT CUT!"); if (k->ev & EV_MISS) say(v, 2, WHITE, "MISSED IT!");
    if (k->ev & (EV_HIT | EV_ZAP) && k->hitby < nk && k->hitby != k->id) {          // by whom (face) and with what (icon)
        const Kart *q = &K[k->hitby]; char who[12]; if (q->human && R.nhuman > 1) sprintf(who, "P%d", q->id-rider(0)+1); else strcpy(who, DRIVERS[q->drv].name);
        if (k->hitw == IT_GREASE) strcpy(b, "SLIPPED!"); else if (k->hitw == IT_STORM) strcpy(b, k->ev & EV_HIT && AR ? "SQUASHED!" : "LIGHTNING!"); else if (k->hitw == IT_SPLAT) strcpy(b, "PAINTED!"); else if (nviews > 2) strcpy(b, "HIT!"); else sprintf(b, "HIT BY %s!", who);
        say(v, 1.5f, k->hitw == IT_GREASE ? RGBA32(200, 150, 255, 255) : k->hitw == IT_SPLAT ? CYAN : k->hitw == IT_STORM ? YEL : RED, b); msg[v].face = FC[q->drv]; msg[v].what = k->hitw == IT_STORM && k->ev & EV_HIT && AR ? NULL : IC[k->hitw]; }
}
// Something of player v's got somebody: it may be far behind, so it is told here, with the face of who it was. Several at once are counted
bool hud_tag(int v, const Kart *k) {
    char b[20]; const char *n = DRIVERS[k->drv].name; static int at[NV], num[NV]; static uint8_t with[NV]; num[v] = frame_no-at[v] < 2 && with[v] == k->hitw ? num[v]+1 : 1; at[v] = frame_no; with[v] = k->hitw; bool s = nviews > 2;
    const char *w = k->hitw == IT_GREASE ? "SLIPPED" : k->hitw == IT_STORM && !(k->ev & EV_HIT && AR) ? "ZAPPED" : k->hitw == IT_SPLAT ? "PAINTED" : "GOT"; if (num[v] > 1) sprintf(b, "%s %d!", w, num[v]); else if (k->hitw == IT_GREASE) sprintf(b, s ? "SLIPPED!" : "%s SLIPPED!", n); else if (s && *w != 'G') sprintf(b, "%s!", w); else sprintf(b, "%s %s!", w, n);
    say(v, 1.7f, GREEN, b); msg[v].face = num[v] > 1 ? NULL : FC[k->drv]; msg[v].what = IC[k->hitw]; return num[v] == 1;
}
static float flash; void hud_flash(void) { flash = 1; }          // lightning: everybody sees it
void hud_step(void) { flash = fmaxf(0, flash-.12f); for (int v = 0; v < NV; v++) { if (nm[v].t > 0) nm[v].t -= 1/30.f; if (msg[v].t > 0) msg[v].t -= 1/30.f; if (v < R.nhuman && !AR && R.count <= 0) { const Kart *k = &K[rider(v)]; bool w = len(k->v) > 4 && dot(k->v, k->g.f) < -3 && k->resp <= 0 && k->spin <= 0 && !k->done; wrong[v] = w ? wrong[v]+1/30.f : 0; } } }
void hud_map(const uint8_t *px, int x, int y, int size, bool dots) {
    hud_mode(); rdpq_mode_combiner(RDPQ_COMBINER1((TEX0,0,PRIM,0), (0,0,0,TEX0))); rdpq_set_prim_color(RGBA32(150, 156, 190, 255)); rdpq_mode_filter(FILTER_BILINEAR); rdpq_sync_load(); rdpq_sync_tile(); surface_t s = surface_make_linear((void *)px, FMT_IA8, 64, 64); rdpq_tex_upload(TILE0, &s, NULL);
    float w = sv.wide ? size*.78f : size, k = size/64.f, kx = w/64; rdpq_texture_rectangle_scaled(TILE0, x, y, x+w, y+size, 0, 0, 64, 64); rdpq_sync_pipe(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); hud_mode(); if (!dots) return;
    if (AR && AR->tint) for (int q = 0; q < 4; q++) { static const uint8_t F[4][3] = {{255, 90, 80}, {90, 150, 255}, {90, 220, 90}, {255, 215, 70}}; V3 m = arena_mid((q & 2 ? 12 : 3)*GRID+(q & 1 ? 12 : 3)), e = v3(2.5f*TILE, 0, 2.5f*TILE); float a, b, c, d; mini_pos(sub(m, e), &a, &b); mini_pos(add(m, e), &c, &d); fill(x+fminf(a, c)*kx, y+fminf(b, d)*k, x+fmaxf(a, c)*kx, y+fmaxf(b, d)*k, RGBA32(F[q][0], F[q][1], F[q][2], 130)); }          // the forts
    for (int r = nk; r > 0; r--) for (int i = 0; i < nk; i++) { const Kart *q = &K[i]; if (q->rank != r || q->out) continue; float a, b; mini_pos(q->p, &a, &b); int X = x+a*kx, Y = y+b*k; const uint8_t *c = hue(q->drv); if (q->human && R.nhuman == 1 && size > 50) icon(FC[q->drv], X, Y, .5f); else if (q->human) { int v = i-rider(0); fill(X-3, Y-3, X+3, Y+3, RGBA32(0, 0, 0, 255)); fill(X-2, Y-2, X+2, Y+2, R.nhuman > 1 ? PC[v & 3] : WHITE); } else { int e = size > 50 ? 3 : 2; fill(X-e, Y-e, X+e, Y+e, RGBA32(0, 0, 0, 255)); fill(X-e+1, Y-e+1, X+e-1, Y+e-1, RGBA32(c[0], c[1], c[2], 255)); } }
    for (int i = 0; i < NENT; i++) if (E[i].kind == E_KING) { float a, b; mini_pos(E[i].p, &a, &b); fill(x+a*kx-2, y+b*k-2, x+a*kx+2, y+b*k+2, (frame_no>>2) & 1 ? RED : YEL); }
}
static void splat(const View *w, float t) {        // paint on the glass
    hud_mode(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,PRIM), (TEX0,0,PRIM,0))); rdpq_mode_filter(FILTER_BILINEAR); rdpq_set_scissor(w->x0, w->y0, w->x1, w->y1); i4_tex(tx_splat); int W = w->x1-w->x0, H = w->y1-w->y0, a = 235*clampf(t/2, 0, 1); 
    static const float S[6][3] = {{.28f,.35f,.46f}, {.66f,.28f,.40f}, {.52f,.88f,.3f}, {.18f,.72f,.33f}, {.82f,.62f,.42f}, {.45f,.12f,.27f}}; static const uint8_t P[6][3] = {{255, 60, 150}, {255, 205, 30}, {40, 200, 255}, {120, 225, 60}, {160, 90, 255}, {255, 130, 30}}; for (int i = 0; i < 6; i++) { rdpq_set_prim_color(RGBA32(P[i][0], P[i][1], P[i][2], a)); float x = w->x0+S[i][0]*W, y = w->y0+(S[i][1]+(4-t)*.03f)*H, r = S[i][2]*H*.62f; rdpq_texture_rectangle_scaled(TILE0, x-r, y-r, x+r, y+r, 0, 0, 32, 32); }
    gfx_full(); rdpq_set_mode_standard(); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); hud_mode();
}
static void slot(int x, int y, int it, float z, int cnt, bool roul) { int h = 32*z/2+2, w = sv.wide ? h*.82f+1 : h; if (it || roul) fill(x-w, y-h, x+w, y+h, RGBA32(12, 10, 32, 150)); if (roul) { it = 1+((anim_no>>1)*5) % (IT_N-1); while (!item_used(it)) it = it % (IT_N-1)+1; } if (it) icon(IC[it], x, y, z); if (cnt > 1 && !roul) txt(F_SMALL, 2, x+w, y+h-12, WHITE, "X%d", cnt); }
void hud_race(void) {
    char b[24]; bool solo = nviews == 1, small = nviews > 2;
    for (int v = 0; v < nviews; v++) if (K[rider(v)].splat > 0) splat(&views[v], K[rider(v)].splat); hud_mode();
    for (int v = 0; v < nviews; v++) {
        const View *w = &views[v]; const Kart *k = &K[rider(v)]; int x0 = w->x0 ? w->x0+7 : MX, x1 = w->x1 < SCRW ? w->x1-6 : SCRW-MX, y0 = w->y0 ? w->y0+6 : MY, y1 = w->y1 < SCRH ? w->y1-5 : SCRH-MY, bottom = small && v > 1, mid = small && nviews == 4 && (v & 1), cx = (w->x0+w->x1)/2, cy = (w->y0+w->y1)/2;
        float z = solo ? .9f : small ? .62f : .75f; int h = 16*z+2, iw = sv.wide ? h*.82f+1 : h; int xl = x0; if (mid && !bottom) xl += 14; if (mid && bottom) x0 += 14; if (bottom && mid) xl = x0-14;
        if (!k->done && !k->out) { slot(x0+iw, y0+h, k->item[0], z, k->cnt[0], k->roul > 0); if (k->item[1]) slot(x0+iw*2+iw/2+2, y0+h*.6f, k->item[1], z*.58f, 1, false);
            int yb = y0+h*2+3; const float S[3][2] = {{k->star, 7.5f}, {k->bubble, 12}, {k->shrink, AR ? 7 : 8}}; static const uint8_t si[3] = {IT_STAR, IT_BUBBLE, IT_STORM}; for (int i = 0; i < 3; i++) if (S[i][0] > 0) { int l = iw*2*fminf(1, S[i][0]/S[i][1]); icon(IC[si[i]], x0+5, yb+5, .36f); fill(x0+12, yb+3, x0+14+iw*2, yb+8, RGBA32(12, 10, 32, 150)); fill(x0+13, yb+4, x0+13+l, yb+7, i == 0 ? YEL : i == 1 ? CYAN : RGBA32(255, 150, 60, 255)); yb += 12; }          // how long it lasts
            int it = k->roul > 0 ? 0 : k->item[0]; if (it != nm[v].it) { nm[v].it = it; nm[v].t = it ? 1.8f : 0; } if (nm[v].t > 0 && k->human) txt(F_SMALL, 0, x0, yb, WHITE, "%s", ITEMS[it]); }
        int y = y1-(small ? 13 : 20);
        if (R.mode == M_BATTLE) { for (int i = 0; i < k->balloons; i++) { const uint8_t *c = hue(k->drv); icon_c(ic_balloon, xl+6+i*(small ? 10 : 15), y1-(small ? 8 : 11), small ? .42f : .62f, R.nhuman > 1 ? color_to_packed32(PC[v]) : c[0]<<24 | c[1]<<16 | c[2]<<8 | 255); } if (!k->out) txt(small ? F_SMALL : F_MED, 2, x1, small && !bottom ? y0+14 : small ? y1-13 : y, WHITE, "%d HIT%s", k->score, k->score == 1 ? "" : "S"); }
        else {
            int lap = k->lap+1 > R.laps ? R.laps : k->lap+1; if (R.laps < 50) txt(small ? F_SMALL : F_MED, 0, xl, y, WHITE, "LAP %d/%d", lap, R.laps); icon(ic_nut, xl+5, y-(small ? 5 : 7), small ? .36f : .5f); txt(F_SMALL, 0, xl+13, y-(small ? 12 : 14), k->nuts == 10 ? YEL : WHITE, "%d", k->nuts);
            if (R.mode != M_TRIAL && nk > 1) { int r = k->rank; color_t c = r == 1 ? YEL : r == 2 ? RGBA32(220, 230, 250, 255) : r == 3 ? RGBA32(240, 160, 90, 255) : WHITE; int py = small ? bottom ? y1-20 : y0+13 : y1-35; txt(small ? F_MED : F_BIG, 2, x1-(small ? 14 : 20), py, c, "%d", r); txt(small ? F_SMALL : F_MED, 2, x1, py+(small ? 1 : 2), c, "%s", ord(r)); }
        }
        if (solo) { if (R.mode == M_BATTLE) {} else { txt(F_MED, 2, x1, y0-2, WHITE, "%s", fmt_time(b, k->done ? k->fin : R.clock > 0 ? R.clock : .001f)); if (k->best > 0) txt(F_SMALL, 2, x1, y0+17, GREY, "BEST LAP %s", fmt_time(b, k->best)); } }
        if (R.nhuman > 1) { int py = bottom ? y1-35 : y0-2; fill(x1-17, py, x1+2, py+13, PC[v]); txt(F_SMALL, 2, x1, py, WHITE, "P%d", v+1); }
        int my = cy-(solo ? 46 : small ? 30 : 32)-(AR && nviews == 2 ? 10 : 0);          // above the balloons
        if (k->drift && k->lvl) { static const uint32_t L[4] = {0, 0x50B0FFFF, 0xFFA030FF, 0xE060FFFF}; (void)L; }
        if (R.count > 0) { if (R.count <= 180) txt(F_BIG, 1, cx, cy-(solo ? 50 : 34), R.count > 60 ? YEL : RED, "%d", (R.count+59)/60); } else if (R.clock < .9f && R.nhuman) txt(F_BIG, 1, cx, cy-(solo ? 50 : 34), GREEN, "GO!");
        else if (k->done) { if (k->human) txt(small ? F_MED : F_BIG, 1, cx, my, YEL, "FINISH!"); } else if (k->out && !R.over) { if (watching[v] < 0) txt(F_BIG, 1, cx, my, RED, "OUT!"); else { const Kart *q = &K[watching[v]]; txt(F_SMALL, 1, cx, my, WHITE, "WATCHING %s", DRIVERS[q->drv].name); icon(FC[q->drv], cx, my-(small ? 9 : 13), small ? .6f : .85f); } } else if (R.over && AR && !k->out) txt(small ? F_MED : F_BIG, 1, cx, my, YEL, k->rank == 1 ? "WIN!" : "FINISH!");
        else if (wrong[v] > .6f && (frame_no>>3) & 1) txt(F_MED, 1, cx, my, RED, "WRONG WAY"); else if (msg[v].t > 0) { txt(small ? F_SMALL : F_MED, 1, cx, my, msg[v].c, "%s", msg[v].s); int q = msg[v].face && msg[v].what ? small ? 9 : 14 : 0, iy = my-(small ? 9 : 14); float e = small ? .6f : .85f; if (msg[v].face) icon(msg[v].face, cx-q, iy, e); if (msg[v].what) icon(msg[v].what, cx+q, iy, e*.9f); }
        if (v < NV && k->human) for (int i = 0; i < NENT; i++) { const Ent *e = &E[i]; if (e->kind == E_KING && k->rank == 1 && len(sub(e->p, k->p)) < 90 && (frame_no>>2) & 1) { { icon(IC[IT_KING], cx, y1-(small ? 42 : 58), small ? .6f : .9f); txt(F_SMALL, 1, cx, y1-(small ? 34 : 44), RED, "INCOMING!"); } break; } if (e->kind == E_HORNET && e->target == k->id && len(sub(e->p, k->p)) < 40 && (frame_no>>2) & 1) { icon(IC[IT_HORNET], cx, y1-(small ? 36 : 48), small ? .6f : .9f); break; } }
    }
    if (R.mode == M_BATTLE) { int t = fmaxf(0, BATTLE_SECS-R.clock); int ty = nviews == 1 ? MY-2 : SCRH/2-10; int tx = nviews == 2 && !sv.side ? 104 : 160; if (nviews > 1) fill(tx-20, ty, tx+20, ty+20, RGBA32(12, 10, 32, 255)); txt(F_MED, 1, tx, ty, t < 30 ? RED : WHITE, "%d:%02d", t/60, t % 60); int n = 0; for (int i = 0; i < nk; i++) n += !K[i].out; if (nviews == 1) txt(F_SMALL, 1, 160, ty+19, GREY, "%d LEFT", n); static bool was; if (R.last && !was) for (int v = 0; v < nviews; v++) if (!K[rider(v)].out) say(v, 2.5f, RED, "LAST BALLOON!"); was = R.last; static bool sd; bool over = R.clock > BATTLE_SECS; if (over && !sd) for (int v = 0; v < nviews; v++) if (!K[rider(v)].out) say(v, 2.5f, RED, "SUDDEN DEATH!"); sd = over; }
    if (flash > 0) fill(0, 0, SCRW, SCRH, RGBA32(255, 255, 230, (int)(200*flash)));
    if (solo) hud_map(mini_px, SCRW-MX-(sv.wide ? 50 : 64), 44, 64, true);
    else if (nviews == 2) { if (sv.side) hud_map(mini_px, 160-(sv.wide ? 20 : 25), 94, 50, true); else hud_map(mini_px, sv.wide ? 214 : 204, 97, 46, true); }
    else if (nviews == 4) { if (R.mode != M_BATTLE) hud_map(mini_px, 160-(sv.wide ? 17 : 22), 98, 44, true); }
    else {          // three players: the free quarter shows the map and who is where
        fill(SCRW/2+1, SCRH/2+1, SCRW, SCRH, RGBA32(20, 18, 50, 255)); hud_map(mini_px, 164, 126, 96, true); int n = 0; for (int r = 1; r <= nk && n < 6; r++) for (int i = 0; i < nk; i++) if (K[i].rank == r) { icon(FC[K[i].drv], 288, 134+n*16, .48f); txt(F_SMALL, 0, 256, 127+n*16, K[i].human ? PC[i-rider(0)] : GREY, "%d%s", r, ord(r)); n++; }
    }
}
