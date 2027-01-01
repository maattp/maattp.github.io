// The kitchen as seen: room, things on counters, chefs and their moods, and every spark, puff and sound an event sets off.
#include "game.h"
const color_t PCOL[4] = { {238, 70, 60, 255}, {70, 138, 246, 255}, {252, 196, 48, 255}, {88, 204, 98, 255} }; const char *const CHEFN[8] = { "PIP", "OLIVE", "MANGO", "BAO", "DILL", "TIN", "BANDIT", "WADDLE" };
static const color_t SKIN[8] = { {238, 186, 146, 255}, {142, 88, 60, 255}, {246, 158, 62, 255}, {60, 56, 66, 255}, {112, 200, 84, 255}, {150, 164, 190, 255}, {92, 94, 108, 255}, {54, 64, 92, 255} };
static const char *const RN[NING] = { NULL, "tomato", "onion", "mush", "lettuce", "meat", "bun", "cheese", "potato", "fish" };
static Mesh *m_raw[NING], *m_cut[NING], *m_chef[8], *m_big[8], *m_lay[7], *m_bunt, *m_soup[3], *m_plate, *m_dirty, *m_pot, *m_fill, *m_pan, *m_basket, *m_ext, *m_knife, *m_hand, *m_foot, *m_car, *m_room[MAXGR+1]; Mesh *m_star;
static sprite_t *t_floor, *t_ground, *t_road; int level_cur = -1; static int kept = -1; Look look[MAXCH];
enum { LY_BUNB, LY_PATTY, LY_CHEESE, LY_LETTUCE, LY_TOMATO, LY_CHIPS, LY_FISH };
static const color_t SOUPC[3] = { {236, 74, 40, 255}, {238, 190, 92, 255}, {186, 134, 92, 255} };
typedef struct { vec3 p, v; float t, life, s, grow; color_t c; uint8_t sp; bool on; } Fx; static Fx fx[110]; static int nfx;

void draw_init(void) {
    char b[32]; for (int i = 1; i < NING; i++) { sprintf(b, "r_%s", RN[i]); m_raw[i] = mesh_load(b); sprintf(b, "c_%s", RN[i]); m_cut[i] = mesh_load(b); } for (int i = 0; i < 8; i++) { sprintf(b, "chef%d", i); m_chef[i] = mesh_load(b); sprintf(b, "hchef%d", i); m_big[i] = mesh_load(b); }
    static const char *L[7] = { "p_bunb", "p_patty", "p_cheese", "p_lettuce", "p_tomato", "p_chips", "p_ffish" }, *S[3] = { "p_stom", "p_soni", "p_smus" }; for (int i = 0; i < 7; i++) m_lay[i] = mesh_load(L[i]); for (int i = 0; i < 3; i++) m_soup[i] = mesh_load(S[i]); m_bunt = mesh_load("p_bunt");
    m_plate = mesh_load("plate"); m_dirty = mesh_load("dirty"); m_pot = mesh_load("pot"); m_fill = mesh_load("potfill"); m_pan = mesh_load("pan"); m_basket = mesh_load("basket"); m_ext = mesh_load("ext"); m_knife = mesh_load("knife"); m_star = mesh_load("star"); m_hand = mesh_load("hand"); m_foot = mesh_load("foot"); m_car = mesh_load("car"); t_road = load_spr("road.ci4");
}
void level_load(int i) {
    const LevelDef *l = LV(i); cam.at = V3(l->cam[0], l->cam[1], l->cam[2]); cam.dist = l->cam[3]; cam.pitch = 53*PI/180; cam.yaw = 0; cam.fov = 30; if (i == level_cur) return; const LevelDef *o = level_cur >= 0 ? LV(level_cur) : NULL; rspq_wait(); char b[32]; if (o) { for (int g = 0; g <= o->ngr; g++) mesh_free(m_room[g]); if (o->theme != l->theme) { sprite_free(t_floor); sprite_free(t_ground); } } level_cur = i;
    for (int g = 0; g <= l->ngr; g++) { sprintf(b, "lv%d_%d", i, g); m_room[g] = mesh_load(b); } if (!o || o->theme != l->theme) { sprintf(b, "floor%d.ci4", l->theme); t_floor = load_spr(b); sprintf(b, "ground%d.ci4", l->theme); t_ground = load_spr(b); }
}
void draw_reset(void) { memset(fx, 0, sizeof fx); for (int i = 0; i < MAXCH; i++) { look[i].yaw = atan2f(w.ch[i].fx, w.ch[i].fz); look[i].lean = look[i].carry = look[i].sq = 0; look[i].blink = frand()*4; } }

// ------------------------------------------------------------------ things
static inline void part(Mesh *m, int k) { if (m->blk[k]) rspq_block_run(m->blk[k]); }
static void thing(Mesh *m, vec3 p, float yaw, float s, color_t c) { gfx_push(p, yaw, 0, 0, s, s, s); tint(c); part(m, 0); part(m, 1); t3d_matrix_pop(1); }
static void draw_plate(const Item *it, vec3 p, float yaw, float s) {
    if (it->dirty) { int n = it->n > 3 ? 3 : it->n; for (int i = 0; i < n; i++) thing(i == n-1 ? m_dirty : m_plate, V3(p.x+(i & 1)*.015f, p.y+i*.055f*s, p.z), yaw, s, i == n-1 ? COL_WHITE : RGBA32(226, 210, 184, 255)); return; }
    int n = it->n > 3 ? 3 : it->n; for (int i = 0; i < n; i++) thing(m_plate, V3(p.x, p.y+i*.055f*s, p.z), yaw, s, COL_WHITE); p.y += (n-1)*.055f*s;
    static const struct { int8_t c, l; float h; } ST[] = { {C_BUN, LY_BUNB, .09f}, {C_PATTY, LY_PATTY, .085f}, {C_CHEESE, LY_CHEESE, .03f}, {C_LETTUCE, LY_LETTUCE, .05f}, {C_TOMATO, LY_TOMATO, .045f} };      // the same heights as STACK in tools/models.py
    float y = .05f; for (int i = 0; i < 5; i++) if (it->comps & 1<<ST[i].c) { thing(m_lay[ST[i].l], V3(p.x, p.y+y*s, p.z), yaw, s, COL_WHITE); y += ST[i].h; } if (it->comps & 1<<C_BUN) thing(m_bunt, V3(p.x, p.y+y*s, p.z), yaw, s, COL_WHITE);
    bool two = (it->comps & 1<<C_CHIPS) && (it->comps & 1<<C_FISH); if (it->comps & 1<<C_CHIPS) thing(m_lay[LY_CHIPS], V3(p.x-(two ? .1f*s : 0), p.y+.05f*s, p.z-(two ? .08f*s : 0)), 0, s, COL_WHITE); if (it->comps & 1<<C_FISH) thing(m_lay[LY_FISH], V3(p.x+(two ? .1f*s : 0), p.y+.05f*s, p.z+(two ? .08f*s : 0)), .5f, s, COL_WHITE);
    for (int i = 0; i < 3; i++) if (it->comps & 1<<(C_STOM+i)) thing(m_soup[i], p, yaw, s, COL_WHITE);
}
static void draw_item(const Item *it, vec3 p, float yaw, float pop) {
    float s = 1+.28f*pop; color_t coal = RGBA32(70, 58, 60, 255);
    switch (it->kind) {
    case K_ING: thing(it->chopped ? m_cut[it->ing] : m_raw[it->ing], p, yaw, s, COL_WHITE); break;
    case K_PLATE: draw_plate(it, p, yaw, s); break;
    case K_EXT: thing(m_ext, p, yaw, s, COL_WHITE); break;
    case K_POT: thing(m_pot, p, 0, s, COL_WHITE); if (it->n) { int k = it->ing-I_TOMATO; float c = it->burnt ? 1 : CLAMPF(it->t/item_need(it), 0, 1); color_t q = SOUPC[CLAMPF(k, 0, 2)]; gfx_push(V3(p.x, p.y+(it->n-3)*.035f*s, p.z), 0, 0, 0, s, s, s); tint(it->burnt ? coal : RGBA32((int)lerpf(190, q.r, c), (int)lerpf(214, q.g, c), (int)lerpf(226, q.b, c), 255)); part(m_fill, 0); t3d_matrix_pop(1); if (it->t < 2 && !it->burnt) { float u = gm.clock*2; thing(m_cut[it->ing], V3(p.x+.06f*fm_cosf(u), p.y+.17f+(it->n-3)*.035f, p.z+.06f*fm_sinf(u)), u, .62f, COL_WHITE); } } break;
    case K_PAN: thing(m_pan, p, yaw, s, COL_WHITE); if (it->n) { float c = CLAMPF(it->t/item_need(it), 0, 1); thing(c < 1 ? m_cut[I_MEAT] : m_lay[LY_PATTY], V3(p.x, p.y+.06f, p.z), 0, s*.92f, it->burnt ? coal : COL_WHITE); } break;
    case K_BASKET: thing(m_basket, V3(p.x, p.y-(it->n && !it->burnt && p.y < .9f ? .05f : 0), p.z), yaw, s, COL_WHITE); if (it->n) { bool f = it->ing == I_FISH, d = it->t >= item_need(it); thing(d ? m_lay[f ? LY_FISH : LY_CHIPS] : m_cut[it->ing], V3(p.x, p.y+.07f, p.z), yaw, s*.8f, it->burnt ? coal : COL_WHITE); } break;
    }
}

// ------------------------------------------------------------------ chefs
static vec3 off(vec3 p, float c, float s, float x, float y, float z) { return V3(p.x+c*x+s*z, p.y+y, p.z-s*x+c*z); }       // x right of the chef, z ahead
static Mesh **chefs = m_chef; static void chef_draw(int who, color_t col, vec3 p, float yaw, float walk, float sp, float carry, int act, float act_t, float sq, float lean, int pose, float t, const Item *hold, float pop, float spin) {
    float c = fm_cosf(yaw), s = fm_sinf(yaw), ph = walk*7.5f, bob = fabsf(fm_sinf(ph))*.055f*sp+(.5f+.5f*fm_sinf(t*3))*.012f*(1-sp), sy = 1+.018f*fm_sinf(t*3)*(1-sp)-sq*.26f, sx = 1+sq*.18f, roll = fm_sinf(ph)*.07f*sp, hy = .34f, hz[2] = {.06f, .06f}, hyy[2] = {hy, hy}, hx[2] = {-.34f, .34f};
    if (pose == 1) { float j = fabsf(fm_sinf(t*6)); p.y += j*.16f; hyy[0] = hyy[1] = .86f+.06f*fm_sinf(t*12); hx[0] = -.36f; hx[1] = .36f; } if (pose == 2) { lean += .16f; hyy[0] = hyy[1] = .28f; }
    for (int i = 0; i < 2; i++) { float w0 = fm_sinf(ph+i*PI); hz[i] += .15f*w0*sp; hyy[i] += .03f*sp; }
    if (carry > 0) for (int i = 0; i < 2; i++) { hz[i] = lerpf(hz[i], .36f, carry); hyy[i] = lerpf(hyy[i], .44f, carry); hx[i] = lerpf(hx[i], (i*2-1)*.24f, carry); }
    if (act == 1) { float k = fmodf(act_t*5.2f, 1), up = k < .55f ? k/.55f : 1-(k-.55f)/.45f; hz[0] = .34f; hyy[0] = .60f; hx[0] = -.16f; hz[1] = .36f; hyy[1] = .62f+up*.24f; hx[1] = .10f; lean += .10f-up*.05f; } if (act == 2) { for (int i = 0; i < 2; i++) { hz[i] = .40f+.05f*fm_cosf(act_t*14+i*2); hyy[i] = .56f; hx[i] = (i*2-1)*.13f+.05f*fm_sinf(act_t*14+i*2); } lean += .12f; }
    yaw += spin; gfx_push(V3(p.x, p.y+bob, p.z), yaw, lean, roll, sx, sy, sx); tint(COL_WHITE); part(chefs[who], 0); tint(col); part(chefs[who], 1); t3d_matrix_pop(1);
    tint(COL_WHITE); for (int i = 0; i < 2; i++) { float w0 = fm_sinf(ph+i*PI+PI); gfx_push(off(p, c, s, (i*2-1)*.11f, fmaxf(0, fm_cosf(ph+i*PI+PI))*.07f*sp, .15f*w0*sp), yaw, 0, 0, 1, 1, 1); part(m_foot, 0); t3d_matrix_pop(1); }
    tint(SKIN[who]); for (int i = 0; i < 2; i++) { gfx_push(off(p, c, s, hx[i]*sx, hyy[i]*sy+bob, hz[i]), yaw, 0, 0, 1, 1, 1); part(m_hand, 0); t3d_matrix_pop(1); }
    if (act == 1) { tint(COL_WHITE); gfx_push(off(p, c, s, hx[1], hyy[1]+.04f, hz[1]), yaw+.5f, .15f, 0, 1, 1, 1); part(m_knife, 0); t3d_matrix_pop(1); }
    if (hold && hold->kind) draw_item(hold, off(p, c, s, 0, .48f*sy+bob-(hold->kind == K_EXT ? .18f : 0), .47f), yaw, pop);
}
void draw_chef_show(int who, color_t col, vec3 p, float yaw, float t, float scale, int pose) { (void)scale; chefs = m_big; chef_draw(who, col, p, yaw, 0, 0, 0, 0, 0, 0, 0, pose, t, NULL, 0, 0); chefs = m_chef; }
static void draw_chef(int i) {
    Chef *c = &w.ch[i]; Look *l = &look[i]; vec3 p = V3(c->x, 0, c->z); float spin = 0, v = sqrtf(c->vx*c->vx+c->vz*c->vz); if (c->hurt > 0 && !c->dead && (int)(c->hurt*12) & 1) return;
    if (c->dead > 0) { float k = 2.2f-c->dead; if (c->fall == 2) { if (k > 1.1f) return; p.y = k*4.2f-k*k*5.5f+.1f; if (p.y < 0) p.y = 0; spin = k*14; } else { if (k > .9f) return; p.y = -k*k*7; spin = k*10; } }
    int act = c->act < 0 ? 0 : w.st[c->act].type == T_SINK ? 2 : 1; chef_draw(l->who, l->col, p, l->yaw, c->walk, CLAMPF(v/3.2f, 0, 1), l->carry, act, c->act_t, l->sq, l->lean, gm.over > 0 ? (w.nteam > 1 && w.tm[c->team].score < w.tm[!c->team].score ? 2 : 1) : 0, gm.clock+i*.7f, &c->hold, c->pop, spin);
}

// ------------------------------------------------------------------ particles
void fx_puff(int sp, vec3 p, vec3 v, float life, float size, float grow, color_t c) { fx[nfx] = (Fx){ p, v, 0, life, size, grow, c, sp, true }; nfx = (nfx+1) % ARRAY_LEN(fx); }
void fx_burst(int sp, vec3 p, int n, float speed, float size, color_t c) { for (int i = 0; i < n; i++) { float a = i*2*PI/n+srand1()*.5f, q = speed*(.6f+.6f*frand()); fx_puff(sp, p, V3(fm_cosf(a)*q, (.7f+frand()*.8f)*speed, fm_sinf(a)*q), .45f+.25f*frand(), size, 0, c); } }
static bool on_fire; static int cooking, frying;
void draw_update(float dt) {
    for (int i = 0; i < ARRAY_LEN(fx); i++) { Fx *f = &fx[i]; if (!f->on) continue; f->t += dt; if (f->t >= f->life) { f->on = false; continue; } f->p = vadd(f->p, vmul(f->v, dt)); f->s += f->grow*dt; if (f->sp == SP_SPARK || f->sp == SP_DROP) f->v.y -= 9*dt; else f->v = vmul(f->v, 1-fminf(1, 2.2f*dt)); }
    for (int i = 0; i < w.nch; i++) { Chef *c = &w.ch[i]; Look *l = &look[i]; l->yaw += wrapa(atan2f(c->fx, c->fz)-l->yaw)*fminf(1, dt*18); l->carry = approach(l->carry, c->hold.kind ? 1 : 0, dt*16); float d = sqrtf(c->dvx*c->dvx+c->dvz*c->dvz); l->sq = approach(l->sq, CLAMPF(d*.05f+(c->pop > .5f ? .25f : 0), 0, .5f), dt*18); l->lean = approach(l->lean, CLAMPF(d*.045f, 0, .4f)+(c->throw_t > 0 ? .25f : 0), dt*18); }
    static float em; em += dt; bool tick = em > .11f; if (tick) em = 0; on_fire = false; cooking = frying = 0; float x, z;
    for (int i = 0; i < w.nst; i++) {
        Station *s = &w.st[i]; st_pos(s, &x, &z); if (s->fire > 0) { on_fire = true; if (tick && frand() < .5f) fx_puff(SP_PUFF, V3(x+srand1()*.2f, 1.5f, z), V3(.2f, 1.2f, 0), 1.1f, .18f, .3f, RGBA32(70, 62, 70, 150)); continue; }
        if (!(s->type == T_STOVE || s->type == T_FRYER) || !s->it.n) continue; bool hot = s->it.t > item_need(&s->it)+4.5f; if (s->it.kind == K_POT) cooking++; else frying++; if (s->it.burnt) hot = true;
        if (tick && frand() < (hot ? .8f : .3f)) fx_puff(SP_PUFF, V3(x+srand1()*.15f, 1.15f, z+srand1()*.1f), V3(srand1()*.1f, .7f+.3f*frand(), 0), .9f, .09f, .17f, hot ? RGBA32(96, 88, 96, 150) : RGBA32(255, 255, 255, 120));
        if (tick && s->type == T_FRYER && !hot && frand() < .5f) fx_puff(SP_DROP, V3(x+srand1()*.25f, .86f, z+srand1()*.25f), V3(0, 1.1f, 0), .28f, .035f, 0, RGBA32(255, 226, 130, 220));
    }
    for (int i = 0; i < w.nch; i++) { Chef *c = &w.ch[i]; if (c->act >= 0 && tick && w.st[c->act].type == T_SINK) { st_pos(&w.st[c->act], &x, &z); fx_puff(SP_DROP, V3(x+srand1()*.3f, .95f, z+srand1()*.2f), V3(srand1()*.3f, .9f+frand(), .2f), .6f, .05f+.04f*frand(), 0, RGBA32(214, 244, 255, 210)); }
        if (c->spray && !c->dead) for (int k = 0; k < 2; k++) fx_puff(SP_PUFF, V3(c->x+c->fx*.6f, .75f, c->z+c->fz*.6f), V3(c->fx*5+srand1()*.9f, .3f+srand1()*.3f, c->fz*5+srand1()*.9f), .5f, .12f, .7f, RGBA32(250, 252, 255, 190)); if (fabsf(c->dvx)+fabsf(c->dvz) > 3 && tick) fx_puff(SP_PUFF, V3(c->x-c->fx*.3f, .12f, c->z-c->fz*.3f), V3(0, .3f, 0), .4f, .14f, .25f, RGBA32(255, 250, 240, 170)); }
    if (w.lv->theme == 3 && frand() < dt*9) fx_puff(SP_GLOW, V3(cam.at.x+srand1()*9, 5, cam.at.z+srand1()*4-1), V3(-.5f+srand1()*.3f, -1.6f, .3f), 3.2f, .07f, 0, RGBA32(255, 255, 255, 220)); if (w.lv->theme == 4 && frand() < dt*7) fx_puff(SP_GLOW, V3(cam.at.x+srand1()*9, -.4f, cam.at.z+srand1()*5), V3(srand1()*.4f, 1.5f, 0), 2, .07f, 0, RGBA32(255, 170, 60, 230));
    bool quiet = gm.paused || gm.over > 0 || gm.count > 0; float dk = su.demo ? 0 : 1; snd_loop(LP_BOIL, quiet ? 0 : dk*fminf(.30f, cooking*.16f)); snd_loop(LP_SIZZLE, quiet ? 0 : dk*fminf(.34f, frying*.18f)); snd_loop(LP_FIRE, quiet || !on_fire ? 0 : dk*.5f); bool sp = false; for (int i = 0; i < w.nch; i++) sp |= w.ch[i].spray && !w.ch[i].dead; snd_loop(LP_SPRAY, quiet || !sp ? 0 : dk*.5f);
}
void draw_events(void) {
    for (int i = 0; i < w.nev; i++) {
        const Event *e = &w.ev[i]; float x = e->x, z = e->z; int vo = e->who >= 0 && e->who < w.nch ? S_VOICE+look[e->who].who*3 : 0; color_t pc = e->who >= 0 && e->who < w.nch ? look[e->who].col : COL_WHITE; vec3 top = V3(x, 1, z); bool me = e->who >= 0 && e->who < w.nch && su.pad[e->who] >= 0; int pd = me ? su.pad[e->who] : -1;
        switch (e->type) {
        case EV_PICK: snd_at(S_PICK, x, .55f); break; case EV_PUT: snd_at(S_PUT, x, .6f); break; case EV_ADD: snd_at(S_ADD, x, .8f); fx_burst(SP_SPARK, V3(x, 1.1f, z), 4, 1.1f, .09f, COL_WHITE); break; case EV_POUR: snd_at(S_POUR, x, .8f); fx_puff(SP_PUFF, V3(x, 1.2f, z), V3(0, .8f, 0), .7f, .16f, .3f, RGBA32(255, 255, 255, 170)); break;
        case EV_CHOP: { snd_at(S_CHOP0+rand() % 3, x, .6f); static const color_t CC[NING] = { {255, 255, 255, 255}, {236, 70, 50, 255}, {214, 160, 220, 255}, {240, 230, 214, 255}, {140, 210, 80, 255}, {226, 110, 100, 255}, {240, 190, 110, 255}, {250, 210, 80, 255}, {236, 210, 130, 255}, {170, 200, 220, 255} }; for (int k = 0; k < 2; k++) fx_puff(SP_DROP, V3(x, .95f, z), V3(srand1()*1.2f, 1.4f+frand(), srand1()*.8f), .4f, .04f, 0, CC[e->a % NING]); } break;
        case EV_CHOPPED: snd_at(S_CHOPPED, x, .7f); fx_burst(SP_SPARK, V3(x, 1.05f, z), 5, 1.4f, .10f, COL_YEL); break; case EV_THROW: snd_at(S_THROW, x, .7f); break; case EV_CATCH: snd_at(S_CATCH, x, .8f); snd_at(vo, x, .45f); fx_burst(SP_SPARK, V3(x, 1.2f, z), 5, 1.3f, .09f, pc); break; case EV_LAND: snd_at(S_LAND, x, .55f); if (e->a) fx_puff(SP_PUFF, V3(x, .1f, z), V3(0, .2f, 0), .4f, .12f, .3f, RGBA32(255, 250, 240, 150)); break;
        case EV_DASH: snd_at(S_DASH, x, .5f); for (int k = 0; k < 3; k++) fx_puff(SP_PUFF, V3(x+srand1()*.2f, .1f, z+srand1()*.2f), V3(srand1()*.5f, .4f, srand1()*.5f), .45f, .15f, .3f, RGBA32(255, 250, 240, 180)); break; case EV_STEP: snd_at(S_STEP0+(rand() & 1), x, me ? .30f : .16f); break; case EV_DENY: if (me) snd_at(S_DENY, x, .55f); break; case EV_TRASH: snd_at(S_TRASH, x, .7f); break;
        case EV_SERVE: { int v = e->a & 0xFFFF, c = e->a>>16, k = w.ch[e->who].team; snd_at(S_SERVE0+CLAMPF(c-1, 0, 3), x, .9f); snd_at(vo+2, x, .6f); fx_burst(SP_SPARK, V3(x, 1.2f, z), 12, 2.4f, .15f, COL_YEL); hud_pop(V3(x, 1.5f, z), COL_YEL, "+%d", v); hud_bump(k); if (pd >= 0) rumble(pd, .12f); } break;
        case EV_WRONG: snd_at(S_WRONG, x, .8f); hud_pop(V3(x, 1.5f, z), COL_RED, "NOT ORDERED"); break; case EV_ORDER: snd_at(S_ORDER, cam.at.x, .5f); break; case EV_LOST: snd_at(S_LOST, cam.at.x, .8f); hud_lost(e->who); break; case EV_DONE: snd_at(S_DONE, x, .8f); fx_burst(SP_SPARK, V3(x, 1.3f, z), 6, 1.5f, .11f, COL_GREEN); break; case EV_WARN: snd_at(S_WARN, x, .55f); break;
        case EV_FIRE: snd_at(S_IGNITE, x, .9f); for (int k = 0; k < 4; k++) fx_puff(SP_PUFF, V3(x+srand1()*.3f, 1.2f, z), V3(srand1()*.4f, 1.4f, 0), 1, .2f, .5f, RGBA32(80, 70, 78, 180)); break; case EV_OUT: snd_at(S_OUT, x, .8f); fx_burst(SP_PUFF, top, 5, .7f, .2f, RGBA32(240, 244, 250, 170)); break;
        case EV_FALL: snd_at(w.lv->theme == 5 || w.lv->theme == 4 ? S_FALL : S_SPLASH, x, .8f); snd_at(vo+1, x, .7f); if (w.lv->theme == 1 || w.lv->theme == 3) fx_burst(SP_DROP, V3(x, -.3f, z), 10, 2.6f, .09f, RGBA32(200, 236, 255, 230)); if (w.lv->theme == 4) fx_burst(SP_DROP, V3(x, -.3f, z), 10, 2.4f, .09f, RGBA32(255, 170, 60, 240)); if (pd >= 0) rumble(pd, .35f); break;
        case EV_HIT: snd_at(S_BOING, x, .9f); snd_at(vo+1, x, .7f); fx_burst(SP_SPARK, V3(x, .8f, z), 8, 2.4f, .16f, COL_WHITE); if (pd >= 0) rumble(pd, .4f); break; case EV_BACK: snd_at(S_BACK, x, .5f); fx_burst(SP_SPARK, V3(x, .5f, z), 10, 1.6f, .12f, pc); break; case EV_HONK: snd_at(S_HONK, x, .55f); break; case EV_VENT: snd_at(S_VENT, x, .5f); break; case EV_WASH: snd_at(S_WASH, x, .45f); break; case EV_WASHED: snd_at(S_WASHED, x, .6f); break; case EV_PLATE: snd_at(S_PLATE, x, .6f); break; case EV_HEY: snd_at(vo, x, .8f); break;
        case EV_SPLASH: snd_at(w.lv->theme == 5 ? S_FALL : S_SPLASH, x, .6f); if (w.lv->theme != 5) fx_burst(SP_DROP, V3(x, -.3f, z), 7, 2, .07f, w.lv->theme == 4 ? RGBA32(255, 170, 60, 240) : RGBA32(200, 236, 255, 230)); break;
        }
    }
}

// ------------------------------------------------------------------ the picture
static void groups(int p, int a, int b) { for (int g = a; g < b && g <= w.lv->ngr; g++) { if (!m_room[g]->blk[p]) continue; gfx_push(V3(w.gx[g], 0, w.gz[g]), 0, 0, 0, 1, 1, 1); rspq_block_run(m_room[g]->blk[p]); t3d_matrix_pop(1); } }
static color_t fade(color_t c, float k) { c.a = (uint8_t)(c.a*CLAMPF(k, 0, 1)); return c; }
static int room_at = -1;
void draw_room(void) {
    gfx_camera(); room_at = frame_no; const LevelDef *l = w.lv; float t = gm.clock; static const float SX[6] = {0, 2.2f, 0, 1.2f, 1.6f, .5f}, SZ[6] = {0, 1.4f, 0, 1.0f, -2.2f, 1.2f};
    bool room = !(diag.off & DG_ROOM), old = diag.off & DG_OLD, flows = l->theme != 0 && l->theme != 2; float gs = fmodf(t*SX[l->theme]+(l->theme == 1 || l->theme == 3 ? 3*fm_sinf(t*.9f)+8 : 0), 64), gt = fmodf(t*SZ[l->theme]+6400, 64);
    int key = level_cur*2+sv.wide; if (room && !old && key != kept) { kept = key; room_keep_begin(); if (!flows) { mode_ground(t_ground, 0, 0, false); groups(2, 0, 1); } mode_ground(t_floor, 0, 0, false); groups(0, 0, 1); if (l->ncar) { mode_ground(t_road, 0, 0, false); groups(3, 0, 1); } mode_solid(); groups(1, 0, 1); room_keep_end(); }
    if (old) rdpq_clear_z(ZBUF_MAX); if (flows || old || !room) { mode_ground(t_ground, gs, gt, false); if (old || !room) groups(2, 0, 1); else { for (int i = 0; i < 4; i++) if (room_around(i)) groups(2, 0, 1); room_around(4); } }
    if (room && old) { mode_ground(t_floor, 0, 0, false); groups(0, 0, 1); if (l->ncar) { mode_ground(t_road, 0, 0, false); groups(3, 0, 1); } mode_solid(); groups(1, 0, 1); } else if (room) { room_show(flows); room_depth(); } bool solid = old; for (int g = 1; g <= l->ngr; g++) solid |= m_room[g]->blk[1] != NULL; if (solid) gfx_all_dirty();     // a raft with counters on it reaches too far to work out rspq_flush();
}
void draw_kitchen(void) {
    if (room_at != frame_no) draw_room(); const LevelDef *l = w.lv; float t = gm.clock, x, z; bool room = !(diag.off & DG_ROOM);
    if (room && l->ngr) { mode_ground(t_floor, 0, 0, true); groups(0, 1, 9); } PROF(PR_ROOM);
    if (!(diag.off & DG_FX)) {
        bb_begin(SP_SHADOW, true); color_t sh = RGBA32(40, 24, 50, 120); for (int i = 0; i < w.nch; i++) { const Chef *c = &w.ch[i]; if (c->dead > 0) continue; bb_flat(V3(c->x-.05f, .01f, c->z-.05f), .36f, .30f, sh); } for (int i = 0; i < NLOOSE; i++) if (w.lo[i].on && floor_under(w.lo[i].x, w.lo[i].z) >= 0) bb_flat(V3(w.lo[i].x, .01f, w.lo[i].z), .24f, .2f, sh); for (int i = 0; i < l->ncar; i++) { float q; if (car_pos(i, 0, &q)) bb_flat(V3(l->car[i].x, .01f, q), 1, 1.7f, sh); } bb_end();
        if (l->theme == 4) { bool any = false; for (int q = 0; q < l->h; q++) for (int k = 0; k < l->w; k++) if (w.flo[q][k] == 3) { int v = vent_state(k, q); if (!v) continue; if (!any) { bb_begin(SP_GLOW, true); any = true; } float p = v == 2 ? 1 : .5f+.4f*fm_sinf(t*14); bb_flat(V3(k, .01f, q), .62f, .62f, RGBA32(255, 200, 70, (int)(235*p))); } if (any) bb_end(); }
        bb_begin(SP_RING, true); for (int i = 0; i < w.nch; i++) { const Chef *c = &w.ch[i]; if (c->dead > 0 || su.pad[i] < 0 || (su.solo && gm.active[0] != i)) continue; bb_flat(V3(c->x, .012f, c->z), .42f, .40f, fade(look[i].col, .85f)); } bb_end();
    }
    if (room && l->ngr) { mode_solid(); groups(1, 1, 9); } PROF(PR_ROOM);
    if (!(diag.off & DG_ITEMS)) {       // the arrows on the belts, in one go: as a model each they cost more than all the food
        bool any = false; for (int i = 0; i < w.nst; i++) {
            const Station *s = &w.st[i]; if (s->type != T_BELT) continue; if (!any) { quads_begin(); any = true; } st_pos(s, &x, &z); static const float DX[4] = {1, -1, 0, 0}, DZ[4] = {0, 0, -1, 1}; float fx_ = DX[s->dir], fz = DZ[s->dir];
            for (int k = 0; k < 2; k++) {
                float q = fmodf(t*1.2f+k*.5f, 1)-.5f; bool from = false; if (q < -.38f) for (int j = 0; j < w.nst; j++) from |= w.st[j].type == T_BELT && w.st[j].next == i; if (!(q > .38f ? s->next >= 0 : q > -.38f || from)) continue;
                vec3 c = V3(x+fx_*q, .815f, z+fz*q); for (int side = -1; side <= 1; side += 2) { float ax = -fz*side*.24f, az = fx_*side*.24f; bb_quad(V3(c.x+ax-fx_*.08f, c.y, c.z+az-fz*.08f), V3(c.x+fx_*.064f, c.y, c.z+fz*.064f), V3(c.x+ax+fx_*.016f, c.y, c.z+az+fz*.016f), V3(c.x+fx_*.16f, c.y, c.z+fz*.16f), RGBA32(255, 206, 66, 255)); }
            }
        } if (any) bb_end();
    }
    mode_model(); if (!(diag.off & DG_ITEMS)) {
        for (int i = 0; i < w.nst; i++) {
            const Station *s = &w.st[i]; if (!s->it.kind) continue; st_item_pos(s, &x, &z); float y = .80f; if (s->type == T_BOARD) y = .852f; else if (s->type == T_STOVE) y = .835f; else if (s->type == T_FRYER) y = .80f; else if (s->type == T_SINK) y = .78f; draw_item(&s->it, V3(x, y, z), s->it.kind == K_PAN || s->it.kind == K_BASKET ? .25f : 0, s->pop);
        }
        for (int i = 0; i < NLOOSE; i++) if (w.lo[i].on) { const Loose *o = &w.lo[i]; draw_item(&o->it, V3(o->x, o->y, o->z), o->fly ? o->t*9 : o->x, 0); }
        gfx_reach = 2.1f; for (int i = 0; i < l->ncar; i++) { float q; if (!car_pos(i, 0, &q)) continue; static const color_t CC[4] = { {244, 92, 76, 255}, {86, 170, 246, 255}, {252, 200, 70, 255}, {150, 214, 110, 255} }; int n = (int)((t+l->car[i].phase)/l->car[i].period); gfx_push(V3(l->car[i].x, .02f*fabsf(fm_sinf(t*20)), q), l->car[i].dir > 0 ? 0 : PI, 0, 0, 1, 1, 1); tint(COL_WHITE); part(m_car, 0); tint(CC[(n+i*2) & 3]); part(m_car, 1); t3d_matrix_pop(1); } gfx_reach = .8f;
    }
    PROF(PR_ITEMS); if (!(diag.off & DG_CHEFS)) for (int i = 0; i < w.nch; i++) draw_chef(i); PROF(PR_CHEFS);
    if (!(diag.off & DG_FX)) {
        bool any = false; for (int i = 0; i < w.nch; i++) { const Chef *c = &w.ch[i]; if (su.pad[i] < 0 || c->tgt < 0 || c->dead > 0 || gm.over > 0 || (su.solo && gm.active[0] != i)) continue; if (!any) { bb_begin(SP_SEL, true); any = true; } st_pos(&w.st[c->tgt], &x, &z); float p = .50f+.025f*fm_sinf(t*8); bb_flat(V3(x, .90f, z), p, p, look[i].col); } if (any) bb_end();
        any = false; for (int i = 0; i < w.nst; i++) { const Station *s = &w.st[i]; if (s->fire <= 0) continue; if (!any) { bb_begin(SP_FLAME, true); any = true; } st_pos(s, &x, &z); for (int k = 0; k < 3; k++) { float h = s->fire*(.42f+.07f*fm_sinf(t*(11+k*3)+i+k*2)); bb_draw(V3(x+(k-1)*.24f, .8f+h*.9f, z+.05f+(k == 1)*.12f), h*.62f, h, .09f*fm_sinf(t*9+k), k == 1 ? RGBA32(255, 226, 90, 235) : RGBA32(255, 140, 40, 225)); } }
        if (l->theme == 4) for (int q = 0; q < l->h; q++) for (int k = 0; k < l->w; k++) if (w.flo[q][k] == 3 && vent_state(k, q) == 2) { if (!any) { bb_begin(SP_FLAME, true); any = true; } for (int j = 0; j < 2; j++) { float h = .48f+.08f*fm_sinf(t*(13+j*4)+k); bb_draw(V3(k+(j-.5f)*.4f, h*.9f, q+(j ? .15f : -.1f)), h*.6f, h, 0, j ? RGBA32(255, 220, 90, 230) : RGBA32(255, 130, 40, 225)); } } if (any) bb_end();
        for (int sp = 0; sp < SP_COUNT; sp++) { any = false; for (int i = 0; i < ARRAY_LEN(fx); i++) { const Fx *f = &fx[i]; if (!f->on || f->sp != sp) continue; if (!any) { bb_begin(sp, true); any = true; } float k = f->t/f->life; bb_draw(f->p, f->s, f->s, sp == SP_SPARK ? f->t*5 : 0, fade(f->c, sp == SP_PUFF ? 1-k : 2.5f*(1-k))); } if (any) bb_end(); }
        // who is who, before the start and over the one you steer alone
        if (gm.count > 0 || su.solo) { bb_begin(SP_ARROW, false); for (int i = 0; i < w.nch; i++) { const Chef *c = &w.ch[i]; if (su.pad[i] < 0 || c->dead > 0 || (su.solo && gm.active[0] != i)) continue; bb_draw(V3(c->x, 1.62f+.07f*fm_sinf(t*6), c->z), .16f, .13f, 0, look[i].col); } bb_end(); }
    }
    PROF(PR_FX);
}
