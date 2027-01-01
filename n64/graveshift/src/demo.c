// Test build only: plays a minute of zombies through two make-believe pads (act 17), for films of the game. What the pads do goes to the log and
// the frame's number into the bottom four lines of the picture, so that tools/film.py can draw the pads in step with it.
#include "game.h"
#ifdef TEST_SCENE
bool demo_on; Stick demo_s[2]; joypad_buttons_t demo_b[2], demo_was[2]; static float t, tap, hold, still, nade_t = 3, knife_t; static int step, id; static Stick look; static bool cut; static float side = 1, side_t;
static float inv(float w) { float s = w < 0 ? -1 : 1, a = 0; w = fminf(fabsf(w), 1); for (int i = 0; i < 7; i++) a -= (.38f*a+.62f*a*a*a-w)/(.38f+1.86f*a*a); return s*CLAMPF(a, 0, 1); }       // undoes the curve the game puts on the stick
static const struct { float x, z, yaw; } WAY[] = { {10.5f, 5.5f, 9}, {10.1f, 2.1f, 9}, {5.5f, 1.15f, PI}, {10.4f, 8.8f, 9}, {10.5f, 13.45f, 0}, {10.5f, 16.4f, 9}, {17, 17.6f, 9} };
static bool lone;       // only shots, at odd moments and without music: for lining up sound and picture
void demo_start(bool l) { demo_on = true; lone = l; if (l) snd_stop_all(); t = 0; step = 0; id = 0; wp.slot[0] = (Slot){ 5, 8, 80, false }; wp.slot[1] = (Slot){ 6, 30, 210, false }; wp.cur = 0; pl.points = 1040; gm.planks[0] = 1; gm.inter_t = 1.2f; }
void demo_think(float dt) {
    t += dt; tap -= dt; nade_t -= dt; knife_t -= dt; demo_was[0] = demo_b[0]; demo_was[1] = demo_b[1]; memset(demo_b, 0, sizeof demo_b); joypad_buttons_t *L = &demo_b[0], *R = &demo_b[1]; const Slot *s = &wp.slot[wp.cur];
    const Zombie *b = NULL; float bd = 1e9f, nd = 1e9f; int close = 0;
    for (int i = 0; i < MAXZ; i++) { const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE || z->state == ZS_RISE) continue; vec3 v = vsub(vadd(z->pos, V3(0, 1.3f, 0)), cam.pos), n; float d = vlen(v), q = d; if (raycast(cam.pos, vmul(v, 1/d), d, &n) < d-.35f) continue; nd = fminf(nd, d); close += d < 12; q += 2.2f*fabsf(wrapa(atan2f(v.x, v.z)-pl.yaw)); if (q < bd && d < 19) { bd = q; b = z; } }
    vec3 W = V3(WAY[step].x+(step == 6 ? 7*fm_sinf((t-34)*.45f) : 0), 0, WAY[step].z); float wx = W.x-pl.pos.x, wz = W.z-pl.pos.z, wd = sqrtf(wx*wx+wz*wz), yaw = pl.yaw, pitch = -.03f; Stick mv = {0, 0}; vec3 go = V3(0, 0, 0); bool job = false;
    static bool fight; fight = step == 3 || step == 6 || (step > 2 && nd < (fight ? 5 : 2.6f));
    if (wd > .3f) { float k = fminf(1, wd*1.6f)/wd; go = V3(wx*k, 0, wz*k); yaw = wd > .8f ? atan2f(wx, wz) : pl.yaw; } else if (WAY[step].yaw < 8) yaw = WAY[step].yaw;
    if (step < 2 && wd < .7f) step++; else if (step == 2 && wd < .5f) { job = true; if (gm.planks[0] >= 6 || t > 8.5f || nd < 2) step = 3; } else if (step == 3 && t > 27 && (nd > 3.5f || t > 30)) step = 4; else if (step == 4 && wd < .6f) { job = true; if (door_bought[4]) { hold += dt; job = false; if (hold > .6f) step = 5; } } else if (step == 5 && wd < .8f) step = 6;
    if (job) { float e = wrapa(WAY[step].yaw-pl.yaw); if (fabsf(e) < .3f) L->a = step == 2 || fmodf(t, .9f) < .55f; yaw = WAY[step].yaw; pitch = step == 2 ? -.12f : 0; }
    bool aim = false; if (fight && b) {
        vec3 v = vsub(vadd(b->pos, V3(fm_sinf(b->yaw)*b->speed*.05f, b->kind == ZK_HOUND ? .7f : b->crawler ? .3f : 1.5f*b->scale, fm_cosf(b->yaw)*b->speed*.05f)), cam.pos); float d = vlen(v); yaw = atan2f(v.x, v.z); pitch = asinf(v.y/d); float e = wrapa(yaw-pl.yaw), ep = pitch-pl.pitch, r = .11f/d+.018f; aim = d > 3.2f && fabsf(e) < .5f && wp.state != WS_RELOAD; if (aim) still += dt; else still = 0; bool stab = !cut && t > 9 && nd < 5.5f && d < 5.5f && close <= 3; if (stab) aim = false;
        if (!stab && fabsf(e) < r*1.6f && fabsf(ep) < r*2.4f && (still > .2f || d < 3.2f) && s->mag > 0) { if (GUNS[s->gun].autofire) R->z = true; else if (tap <= 0) { R->z = true; if (tap < -.07f) tap = .17f; } }
        if (d < 1.7f && fabsf(e) < .5f && knife_t <= 0 && s->mag > 0 && wp.state != WS_RELOAD) { L->b = true; if (knife_t < -.12f) { knife_t = 1.1f; cut = true; } } if (nade_t <= 0 && pl.nades > 0 && close >= 2 && d > 4.5f && d < 12 && fabsf(e) < .1f && t > 13 && nd > 3) { R->start = true; if (nade_t < -.1f) nade_t = 13; }
        if (stab && d > 1.2f) go = V3(fm_sinf(yaw), 0, fm_cosf(yaw)); else if (nd >= 4.2f) { side_t -= dt; if (side_t <= 0) { side = -side; side_t = .9f+frand()*.9f; } float cx = fm_cosf(yaw), cz = -fm_sinf(yaw); if (wd < 2.2f) go = V3(cx*side*.7f+wx*.15f, 0, cz*side*.7f+wz*.15f); } else { static vec3 pick; static float pick_t; static int ps; pick_t -= dt; if (pick_t > 0 && ps == step) { go = vmul(pick, nd < 4.2f ? 1 : .55f); goto picked; } pick_t = .4f; ps = step; vec3 was = pick; float best = -1e9f; for (int k = 0; k < 16; k++) { float a = k*PI/8; vec3 q = V3(fm_sinf(a), 0, fm_cosf(a)), n; float f = raycast(vadd(pl.pos, V3(0, .6f, 0)), q, 4, &n); vec3 to = vmad(pl.pos, q, fminf(1.6f, fmaxf(0, f-.5f))); float c = fminf(f, 4)*.5f-(step == 6 ? .22f : .10f)*sqrtf(sqf(to.x-W.x)+sqf(to.z-W.z)); for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) { float w = dist2d(zs[i].pos, to); c -= 6/(w*w+.3f); if (f < 1) c -= 2; } c += .5f*(q.x*was.x+q.z*was.z); if (c > best) { best = c; pick = q; go = vmul(q, nd < 4.2f ? 1 : .55f); } } picked:; }
    } else still = 0;
    if (wp.state == WS_READY && ((s->mag == 0) || (s->mag*3 < weapon_mag(s) && nd > 6))) R->b = t-(int)(t*3)/3.f < .12f;
    if (wp.cur == 0 && ((t > 17 && nd > 3) || t > 20) && wp.state == WS_READY) R->a = t-(int)(t*2)/2.f < .13f;
    if (lone) { static float next = 2; static uint32_t q = 7; memset(demo_b, 0, sizeof demo_b); go = V3(0, 0, 0); wp.slot[0].mag = 7; gm.inter_t = 1e9f; if (t > next+.1f) { q = q*1103515245+12345; next = t+.5f+(q >> 16 & 1023)/1023.f; } R->z = t > next; }
    L->z = aim; float sn = fm_sinf(pl.yaw), cs = fm_cosf(pl.yaw); mv.y = go.x*sn+go.z*cs; mv.x = -go.x*cs+go.z*sn; if (L->b) mv = (Stick){0, 0};
    static Stick m; float km = fminf(1, dt*11), kl = fminf(1, dt*16); m.x += (mv.x-m.x)*km; m.y += (mv.y-m.y)*km; if (L->a || L->b) m = (Stick){0, 0}; demo_s[0] = fabsf(m.x)+fabsf(m.y) < .08f ? (Stick){0, 0} : m;
    float base = 2.55f*(.55f+sv.sens*.13f)*cam.fov/52*(1-.18f*wp.ads), e = wrapa(yaw-pl.yaw), ep = pitch-pl.pitch; Stick w = { inv(-e*6.5f/base), inv(ep*6.5f/(base*.68f)) }; float l = sqrtf(w.x*w.x+w.y*w.y); if (l > 1) { w.x /= l; w.y /= l; } if (R->a || R->b || R->start) w = (Stick){0, 0};
    look.x += (w.x-look.x)*kl; look.y += (w.y-look.y)*kl; demo_s[1] = fabsf(look.x)+fabsf(look.y) < .05f ? (Stick){0, 0} : look;
    if (pl.hp < 55) pl.hp = 55; /* the film must go on */ id++;
    #define B(p) (p.z | p.a << 1 | p.b << 2 | p.start << 3)
    debugf("PAD %d %.3f %.2f %.2f %.2f %.2f %d %d s%d nd%.1f hp%.0f k%d mag%d g%d\n", id, get_ticks_us()/1e6, demo_s[0].x, demo_s[0].y, demo_s[1].x, demo_s[1].y, B(demo_b[0]), B(demo_b[1]), step, nd > 99 ? 99 : nd, pl.hp, pl.kills, s->mag, s->gun);
}
void demo_code(void) { if (demo_on) for (int i = 0; i < 16; i++) { int on = i == 0 ? 1 : i == 15 ? 0 : id >> (i-1) & 1; color_t c = on ? RGBA32(255, 255, 255, 255) : RGBA32(0, 0, 0, 255); fill(i*20, 236, i*20+20, 240, c); } }
#endif
