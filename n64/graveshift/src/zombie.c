// The dead: one shared set of baked animation frames, walked over the floor field, drawn by pointing the RSP at the right frame.
#include "game.h"
Zombie zs[MAXZ];
static uint8_t *zd; static int16_t *zpts; static uint32_t zoff[3], zstride[3]; static rspq_block_t *zb[3][3]; static sprite_t *tbody[3], *thead[3]; static int ztris[3][3];
static const float NATURAL[ZA_COUNT] = { 1.05f, .95f, 3.1f, 4.9f, .85f, 6.2f, 1, 1, 1, 1, 1, 1, 1 };
typedef struct { uint32_t vert, idx; uint8_t nv, last; uint16_t ni; } __attribute__((packed)) RawBatch;

void zombie_init(void) {
    int sz; zd = asset_load("rom:/zombie.zmb", &sz); uint32_t *h = (uint32_t *)zd; zpts = (int16_t *)(zd+h[2]); RawBatch *rb = (RawBatch *)(zd+h[3]); uint8_t *ib = zd+h[4]; for (int l = 0; l < 3; l++) { zoff[l] = h[5+l*2]; zstride[l] = h[6+l*2]; }
    uint16_t *pt = (uint16_t *)(h+11); static Batch tmp[64];
    for (int i = 0; i < 9; i++) { int a = pt[i*2], n = pt[i*2+1]; ztris[i/3][i % 3] = 0; for (int k = 0; k < n; k++) { RawBatch *r = &rb[a+k]; tmp[k] = (Batch){ r->vert, r->idx, r->nv, r->last, r->ni, 0 }; ztris[i/3][i % 3] += r->ni; t3d_indexbuffer_convert((int16_t *)(ib+r->idx), r->ni); } zb[i/3][i % 3] = part_record(ib, tmp, n, 1); }
    data_cache_hit_writeback_invalidate(zd, sz); for (int i = 0; i < 3; i++) { char b[24]; sprintf(b, "zbody%d.ci4", i); tbody[i] = load_spr(b); sprintf(b, "zhead%d.ci4", i); thead[i] = load_spr(b); }
}
void zombie_reset(void) { memset(zs, 0, sizeof zs); }
int zombie_alive(void) { int n = 0; for (int i = 0; i < MAXZ; i++) n += zs[i].state != ZS_FREE && zs[i].state != ZS_DIE; return n; }
static void setanim(Zombie *z, int a) { if (z->anim != a) { z->anim = a; z->frame = ZANIM[a].loop ? frand()*ZANIM[a].n : 0; } }
static int gait(const Zombie *z) { if (z->crawler) return ZA_CRAWL; if (z->kind == ZK_HOUND) return ZA_GALLOP; return z->speed > 4 ? ZA_SPRINT : z->speed > 1.9f ? ZA_RUN : z->type & 1 ? ZA_WALKB : ZA_WALKA; }
static inline int cur_frame(const Zombie *z) { int n = ZANIM[z->anim].n, f = (int)z->frame; if (f >= n) f = n-1; if (f < 0) f = 0; return ZANIM[z->anim].first+f; }
static vec3 zpoint(const Zombie *z, int k) { const int16_t *p = zpts+cur_frame(z)*15+k*3; float s = fm_sinf(z->yaw), c = fm_cosf(z->yaw), u = z->scale/256, x = p[0]*u, y = p[1]*u, w = p[2]*u; return V3(z->pos.x+x*c+w*s, z->pos.y+y-z->sink, z->pos.z-x*s+w*c); }

Zombie *zombie_spawn(int kind, float hp, float speed) {
    Zombie *z = NULL; for (int i = 0; i < MAXZ && !z; i++) if (zs[i].state == ZS_FREE) z = &zs[i];
    if (!z) { float t = 0; for (int i = 0; i < MAXZ; i++) if (zs[i].state == ZS_DIE && zs[i].t > t) { t = zs[i].t; z = &zs[i]; } } if (!z) return NULL;
    // come in where the player is: the nearest few ways in, nearer ones more often
    float w[NWIN+NRISER], sum = 0; for (int i = 0; i < NWIN+NRISER; i++) {
        int d = i < NWIN ? flow_dist(WIN[i].node_out) : 0xFFFF; if (i >= NWIN) { const Riser *r = &RISER[i-NWIN]; int n = node_at(V3(r->x, 0, r->z)); if (n >= 0) d = flow_dist(n); if (d < 9) d = 0xFFFF; }
        w[i] = d == 0xFFFF || d > 150 ? 0 : 1/sqf(12+d); if (i >= NWIN) w[i] *= gm.round < 3 ? .5f : .8f; sum += w[i];
    }
    if (sum <= 0) return NULL; float r = frand()*sum; int at = 0; for (; at < NWIN+NRISER-1; at++) { r -= w[at]; if (r <= 0 && w[at] > 0) break; } while (at > 0 && w[at] <= 0) at--;
    memset(z, 0, sizeof *z); z->win = -1;
    if (at < NWIN) { const Window *q = &WIN[at]; float out = 3.2f+frand()*2.4f, side = srand1()*3.2f; vec3 p = q->xaxis ? V3(q->p+q->sign*out, 0, q->mid+side) : V3(q->mid+side, 0, q->p+q->sign*out); int n = node_at(p); if (n < 0 || node[n].cell < FIRST_EXT) n = q->node_out; z->pos = V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); }
    else { const Riser *q = &RISER[at-NWIN]; z->pos = V3(q->x, fmaxf(0, floor_at(q->x, .5f, q->z)), q->z); }
    z->kind = kind; z->type = rand() & 7; z->pal = kind == ZK_BOSS ? 1 : kind == ZK_HOUND ? 2 : rand() % 3; z->hp = z->maxhp = hp; z->speed = speed; z->scale = kind == ZK_BOSS ? 1.38f : kind == ZK_HOUND ? .92f : .95f+frand()*.09f; z->yaw = atan2f(pl.pos.x-z->pos.x, pl.pos.z-z->pos.z); z->voice_t = frand()*5+1; z->target = z->last = z->pos; z->light = node_light(z->pos);
    z->state = ZS_RISE; z->anim = -1; setanim(z, ZA_RISE); snd_at(S_DIG, z->pos, .7f); if (kind == ZK_BOSS) snd_say(S_BOSS, 1); fx_smoke(vadd(z->pos, V3(0, .2f, 0)), .7f, RGBA32(150, 122, 96, 200)); return z;
}

static void turn(Zombie *z, float to, float k) { z->yaw = wrapa(z->yaw+wrapa(to-z->yaw)*fminf(1, k)); }
// ------------------------------------------------------------------ aboard the night express: run after the wagon, climb or leap on, go for the player
Zombie *zombie_place(int kind, float hp, float speed, vec3 p, int mode, int side) {
    Zombie *z = NULL; for (int i = 0; i < MAXZ && !z; i++) if (zs[i].state == ZS_FREE) z = &zs[i]; if (!z) return NULL; memset(z, 0, sizeof *z); z->kind = kind; z->type = rand() & 7; z->pal = kind == ZK_BOSS ? 1 : kind == ZK_HOUND ? 2 : rand() % 3; z->hp = z->maxhp = hp; z->speed = speed; z->scale = kind == ZK_BOSS ? 1.38f : kind == ZK_HOUND ? .92f : .95f+frand()*.09f;
    z->pos = z->last = p; z->win = mode; z->node = side; z->state = ZS_WALK; z->anim = -1; setanim(z, mode == TZ_WAIT ? ZA_IDLE : kind == ZK_HOUND ? ZA_GALLOP : ZA_SPRINT); z->voice_t = frand()*3; z->think_t = frand()*6; z->yaw = mode == TZ_WAIT ? -PI/2 : mode == TZ_ROOF ? PI : 0; z->target = V3(side ? side*1.95f : srand1()*1.0f, 0, side ? -2.6f+frand()*4.6f : -5.1f); return z;
}
static void leap(Zombie *z, vec3 to) { z->win = TZ_LEAP; z->last = z->pos; z->target = to; z->t = 0; setanim(z, z->kind == ZK_HOUND ? ZA_GALLOP : ZA_CLIMB); z->frame = 0; if (frand() < .6f) snd_at(S_SCREAM, z->pos, .8f); }
static void train_zombie(Zombie *z, float dt, float *rate) {
    z->light = train_light(); z->rest_t -= dt; vec3 in_ = V3(CLAMPF(z->pos.x, -1, 1), WAGON_Y, CLAMPF(z->pos.z, -3.9f, 3.2f)); float yd = atan2f(pl.pos.x-z->pos.x, pl.pos.z-z->pos.z);
    switch (z->win) {
    case TZ_WAIT: z->pos.z -= 12*dt; z->yaw = yd; *rate = 14; if (z->pos.z < 3.5f && z->pos.z > -3.5f && z->think_t < 4.6f) { leap(z, V3(.6f+frand()*.4f, WAGON_Y, CLAMPF(z->pos.z-2, -3.8f, 3))); break; } if (z->pos.z < -45) z->state = ZS_FREE; break;
    case TZ_ROOF: z->pos.z -= z->speed*dt; *rate = 26; if (z->pos.z < 5.8f) leap(z, V3(in_.x, WAGON_Y, 2.9f)); break;
    case TZ_CHASE: {
        vec3 v = vsub(z->target, z->pos); float l = sqrtf(v.x*v.x+v.z*v.z), sp = z->speed*(z->hit_t > 0 ? .3f : 1); setanim(z, z->kind == ZK_HOUND ? ZA_GALLOP : ZA_SPRINT); *rate = z->kind == ZK_HOUND ? 34 : 30; turn(z, CLAMPF(atan2f(v.x, fmaxf(v.z, 3)), -.5f, .5f), dt*6); float k = z->node && v.z > 4 ? .15f : 1;       // alongside first, then in
        z->pos.x += v.x/fmaxf(l, .1f)*sp*dt*k; z->pos.z += (v.z > 4 ? 1 : v.z/fmaxf(l, .1f))*sp*dt; for (int i = 0; i < MAXZ; i++) if (&zs[i] != z && zs[i].state == ZS_WALK && zs[i].win == TZ_CHASE) { float dx = z->pos.x-zs[i].pos.x, dz = z->pos.z-zs[i].pos.z, q = dx*dx+dz*dz; if (q < .5f) { z->pos.x += (dx > 0 ? 1 : -1)*dt*1.2f; z->pos.z -= dz < 0 ? dt*1.2f : 0; } }
        // A platform comes at them from ahead: those in its way hop up and run along it, those beside the train stay beside it.
        float x = z->pos.x; if (x > 2.2f && (train_platform(fmaxf(x, 2.8f), z->pos.z) || train_platform(fmaxf(x, 2.8f), z->pos.z+3.2f))) { if (x < 2.7f && z->pos.y < .5f) z->pos.x = 2.2f; else if (x >= 2.7f) z->pos.y = fminf(1, z->pos.y+5*dt); else z->pos.y = fmaxf(0, z->pos.y-4*dt); } else z->pos.y = fmaxf(0, z->pos.y-4*dt);
        if (z->pos.y > .9f && z->pos.x < 3.5f && fabsf(z->pos.z) < 3.4f) { leap(z, in_); break; }
        if (l < (z->kind == ZK_HOUND ? 1.6f : .4f)) leap(z, in_);
    } break;
    case TZ_LEAP: {
        bool up = z->last.y > .6f || z->kind == ZK_HOUND; float dur = up ? .55f : z->kind == ZK_BOSS ? 1.3f : .95f, t = fminf(1, z->t/dur), k = smooth(t); *rate = z->kind == ZK_HOUND ? 20 : ZANIM[ZA_CLIMB].n/dur; z->pos.x = lerpf(z->last.x, z->target.x, k); z->pos.z = lerpf(z->last.z, z->target.z, k); z->pos.y = lerpf(z->last.y, z->target.y, k)+(up ? (z->last.y > .6f ? .55f : 1.1f)*4*t*(1-t) : 0); turn(z, atan2f(z->target.x-z->last.x, z->target.z-z->last.z), dt*12);
        if (t >= 1) { z->pos = z->target; z->win = TZ_ABOARD; z->t = 0; z->rest_t = .25f; snd_at(S_LAND, z->pos, .8f); if (z->kind == ZK_BOSS) pl.shake = .8f; }
    } break;
    default: {
        float d = dist2d(z->pos, pl.pos), sp = z->kind == ZK_BOSS ? 1.7f : fminf(z->speed*.62f, 3.4f); setanim(z, z->kind == ZK_HOUND ? ZA_GALLOP : sp > 1.9f ? ZA_RUN : ZA_WALKA); if (z->hit_t > 0) sp *= .5f; *rate = 24*CLAMPF(sp/NATURAL[z->anim]/z->scale, .6f, 1.7f); turn(z, yd, dt*8);
        if (d < (z->kind == ZK_BOSS ? 1.8f : 1.25f)) { if (z->rest_t <= 0 && !gm.over) { z->state = ZS_ATTACK; z->t = 0; z->hitdone = false; setanim(z, z->type & 2 ? ZA_ATTACKA : ZA_ATTACKB); z->frame = 0; snd_at(S_ATK0+(rand() & 1), z->pos, .85f); } return; }
        z->pos.x += fm_sinf(z->yaw)*sp*dt; z->pos.z += fm_cosf(z->yaw)*sp*dt; for (int i = 0; i < MAXZ; i++) if (&zs[i] != z && zs[i].win == TZ_ABOARD && zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) { float dx = z->pos.x-zs[i].pos.x, dz = z->pos.z-zs[i].pos.z, q = dx*dx+dz*dz; if (q < .3f) { q = sqrtf(q)+.01f; z->pos.x += dx/q*dt*1.5f; z->pos.z += dz/q*dt*1.5f; } } move_circle(&z->pos, .26f, 1.5f, .46f, false); z->pos.y = WAGON_Y;
    } }
}

static void think(Zombie *z) {
    z->think_t = .12f+frand()*.08f; z->light = node_light(z->pos); z->cell = cell_at(vadd(z->pos, V3(0, .4f, 0))); vec3 v = vsub(pl.pos, z->pos); float d = sqrtf(v.x*v.x+v.z*v.z); z->direct = false; int n = node_follow(z->node, z->pos); if (n >= 0) z->node = n; bool ext = node[z->node].cell >= FIRST_EXT;
    if (!ext && d < 5.5f && fabsf(v.y) < .7f && z->round_t <= 0) { vec3 e = V3(z->pos.x, z->pos.y+.42f, z->pos.z), u = V3(v.x/fmaxf(d, .01f), 0, v.z/fmaxf(d, .01f)), q; float s = .24f; if (raycast(vadd(e, V3(u.z*s, 0, -u.x*s)), u, d, &q) >= d-.02f && raycast(vadd(e, V3(-u.z*s, 0, u.x*s)), u, d, &q) >= d-.02f) { z->direct = true; z->target = pl.pos; return; } }
    if (ext) for (int w = 0; w < NWIN; w++) if (flow_dist(WIN[w].node_out) != 0xFFFF && flow_dist(z->node) != 0xFFFF) { vec3 o = V3(node[WIN[w].node_out].x/32.f, 0, node[WIN[w].node_out].z/32.f); if (dist2d(o, z->pos) < .75f && flow_dist(WIN[w].node_in) < flow_dist(WIN[w].node_out)) {
        if (gm.planks[w] <= 0) { bool busy = false; for (int i = 0; i < MAXZ; i++) if (&zs[i] != z && zs[i].state == ZS_CLIMB && zs[i].win == w && zs[i].t < .55f) busy = true; if (busy) return; }
        z->win = w; z->t = 0; z->state = gm.planks[w] > 0 ? ZS_TEAR : ZS_CLIMB; z->last = z->pos; setanim(z, z->state == ZS_TEAR ? ZA_ATTACKA : ZA_CLIMB); z->hitdone = false; return; } }
    if (!flow_dir(z->node, z->pos, &z->target)) z->target = z->pos; else if (!ext && d < 1.5f && dist2d(z->target, z->pos) < .3f) z->target = pl.pos;      // on the player's own square
}

void zombie_update(float dt) {
    for (int i = 0; i < MAXZ; i++) {
        Zombie *z = &zs[i]; if (z->state == ZS_FREE) continue; if (gm.players > 1) ply(ply_near(z->pos)); z->t += dt; z->hit_t -= dt; vec3 v = vsub(pl.pos, z->pos); float d = sqrtf(v.x*v.x+v.z*v.z); int an = z->anim; float rate = 24;
        if (z->state != ZS_DIE) { z->voice_t -= dt; if (z->voice_t < 0) { z->voice_t = (z->speed > 2.5f ? 3.5f : 5.5f)+frand()*6; if (d < 22) snd_at(z->speed > 4 && frand() < .3f ? S_SCREAM : S_GROAN0+rand() % 6, z->pos, .75f); } }
        if (gm.train) { z->think_t += 0; if (z->state == ZS_WALK) train_zombie(z, dt, &rate); else if (z->state == ZS_DIE) { float fl = z->win == TZ_ABOARD || (fabsf(z->pos.x) < 1.5f && fabsf(z->pos.z) < 4.5f && z->pos.y > WAGON_Y-.1f) ? WAGON_Y : z->win == TZ_WAIT || (z->pos.y > .3f && train_platform(z->pos.x, z->pos.z)) ? 1 : 0; z->pos.y = fmaxf(fl, z->pos.y-5*dt); if (fl != WAGON_Y) { z->pos.z -= 12*dt; z->sink = 0; if (z->pos.z < -45) z->state = ZS_FREE; } } }
        switch (gm.train && z->state == ZS_WALK ? -1 : z->state) {
        case ZS_RISE: rate = z->kind == ZK_BOSS ? 18 : 26+gm.round; if (z->frame >= ZANIM[ZA_RISE].n-1) { z->state = ZS_WALK; z->t = 0; z->think_t = 0; } break;
        case ZS_WALK: {
            z->rest_t -= dt; z->round_t -= dt;
            z->think_t -= dt; if (z->think_t <= 0) think(z); if (z->state != ZS_WALK) break; setanim(z, gait(z)); float sp = z->crawler ? fminf(1.1f, z->speed) : z->speed; if (z->hit_t > 0) sp *= .55f; rate = 24*CLAMPF(sp/NATURAL[z->anim]/z->scale, .6f, 1.7f);
            vec3 t = z->direct ? pl.pos : z->target; float tx = t.x-z->pos.x, tz = t.z-z->pos.z, l = sqrtf(tx*tx+tz*tz); if (l > .08f) turn(z, atan2f(tx, tz), dt*(sp > 3 ? 9 : 6)); if (!z->direct && l < .3f && z->think_t > .03f) z->think_t = .02f;
            float reach = z->kind == ZK_BOSS ? 1.9f : 1.25f; bool can = d < reach && fabsf(v.y) < 1.2f && !gm.over && !pl.down && z->rest_t <= 0;
            if (can && !z->direct) { vec3 q; can = d < .3f || raycast(V3(z->pos.x, z->pos.y+.9f, z->pos.z), V3(v.x/d, 0, v.z/d), d, &q) >= d-.05f; }      // not through a wall
            if (can) { z->state = ZS_ATTACK; z->t = 0; z->hitdone = false; setanim(z, z->crawler ? ZA_CRAWL : z->type & 2 ? ZA_ATTACKA : ZA_ATTACKB); z->frame = 0; snd_at(S_ATK0+(rand() & 1), z->pos, .85f); break; }
            float hold = pl.down && d < 1.7f ? 0 : 1; if (l > .05f) { z->pos.x += (fm_sinf(z->yaw)*.45f+tx/l*.55f)*sp*dt*hold; z->pos.z += (fm_cosf(z->yaw)*.45f+tz/l*.55f)*sp*dt*hold; }
            // keep a body's width between them
            for (int k = 0; k < MAXZ; k++) if (k != i && zs[k].state != ZS_FREE && zs[k].state != ZS_DIE) { float dx = z->pos.x-zs[k].pos.x, dz = z->pos.z-zs[k].pos.z, q = dx*dx+dz*dz, m = .30f*(z->scale+zs[k].scale); if (q < m*m && fabsf(z->pos.y-zs[k].pos.y) < 1) { q = sqrtf(q)+.001f; float f = (m-q)*fminf(1, dt*7)/q; z->pos.x += dx*f; z->pos.z += dz*f; } }
            if (d < .78f && fabsf(v.y) < 1) { float f = (.78f-d)/fmaxf(d, .01f); z->pos.x -= v.x*f; z->pos.z -= v.z*f; }
            move_circle(&z->pos, .26f, 1.5f, .46f, false); float fl = floor_at(z->pos.x, z->pos.y+.1f, z->pos.z); if (fl > -5) z->pos.y = fl < z->pos.y-.5f ? fmaxf(fl, z->pos.y-6*dt) : approach(z->pos.y, fl, dt*14);
            z->stuck_t += dt; if (z->stuck_t > 1.5f) { bool still = dist2d(z->pos, z->last) < .35f; if (still && d > 1.2f) z->round_t = 2.5f;      // getting nowhere straight ahead: go by the squares for a while
                if (still && d > 3 && z->node >= 0) { const Node *q = &node[z->node]; vec3 g = V3(q->x/32.f, q->y/32.f, q->z/32.f); if (dist2d(g, z->pos) < 1.2f) z->pos = g; } z->last = z->pos; z->stuck_t = 0; }
        } break;
        case ZS_ATTACK: {       // half a second's grace after each blow, or a crowd kills in a blink
            turn(z, atan2f(v.x, v.z), dt*7); int n = ZANIM[z->crawler ? ZA_CRAWL : z->anim].n; rate = z->kind == ZK_BOSS ? 17 : z->kind == ZK_HOUND ? 30 : 21+fminf(8, z->speed); if (z->crawler) n = 16;
            if (!z->hitdone && z->frame > n*.46f) { z->hitdone = true; float reach = z->kind == ZK_BOSS ? 2.4f : 1.65f; if (d < reach && fabsf(v.y) < 1.4f) player_hurt(z->kind == ZK_BOSS ? 55 : gm.train ? 24 : pl.hurt_t < .5f ? 0 : z->kind == ZK_HOUND ? 16+3*(gm.round-5)/6 : 40, z->pos); if (z->kind == ZK_BOSS) { pl.shake = fmaxf(pl.shake, .5f); snd_at(S_LAND, z->pos, 1); } }
            if (d > .8f && !z->hitdone && z->speed > 2) { z->pos.x += v.x/d*z->speed*.45f*dt; z->pos.z += v.z/d*z->speed*.45f*dt; move_circle(&z->pos, .26f, 1.5f, .46f, false); }
            if (z->frame >= n-1) { z->state = ZS_WALK; z->t = 0; z->think_t = 0; if (z->kind == ZK_HOUND) z->rest_t = 1.2f; }       // a hound draws breath between bites
        } break;
        case ZS_TEAR: {
            const Window *w = &WIN[z->win]; float inx = w->xaxis ? -w->sign : 0, inz = w->xaxis ? 0 : -w->sign; turn(z, atan2f(inx, inz), dt*7); rate = z->kind == ZK_BOSS ? 24 : 15+fminf(6, gm.round*.5f);
            if (gm.planks[z->win] <= 0) { z->state = ZS_CLIMB; z->t = 0; z->last = z->pos; setanim(z, ZA_CLIMB); break; }
            if (!z->hitdone && z->frame > 8) { z->hitdone = true; if (d < 1.75f && frand() < .5f) player_hurt(30, z->pos); else game_plank_tear(z->win, z->pos); }
            if (z->frame >= ZANIM[z->anim].n-1) { z->frame = 0; z->hitdone = false; z->anim = rand() & 1 ? ZA_ATTACKA : ZA_ATTACKB; }
        } break;
        case ZS_CLIMB: {
            const Window *w = &WIN[z->win]; float dur = z->kind == ZK_HOUND ? .55f : z->speed > 3 ? .8f : 1.15f, t = z->t/dur; const Node *q = &node[w->node_in]; vec3 e = V3(q->x/32.f, q->y/32.f, q->z/32.f); rate = ZANIM[ZA_CLIMB].n/dur; turn(z, w->xaxis ? (w->sign > 0 ? -PI/2 : PI/2) : (w->sign > 0 ? PI : 0), dt*9); float s = smooth(t); z->pos.x = lerpf(z->last.x, e.x, s); z->pos.z = lerpf(z->last.z, e.z, s); z->pos.y = lerpf(z->last.y, e.y, s);
            if (t >= 1) { z->pos = e; z->state = ZS_WALK; z->t = 0; z->think_t = 0; z->last = e; }
        } break;
        case ZS_DIE: if (z->t > 2.2f) z->sink += dt*.5f; if (z->t > 3.4f) z->state = ZS_FREE; break;
        }
        if (an != z->anim && z->state == ZS_FREE) continue; z->frame += dt*rate; int n = ZANIM[z->anim].n; if (ZANIM[z->anim].loop && z->state != ZS_ATTACK) while (z->frame >= n) z->frame -= n; else if (z->frame > n-1 && !(z->crawler && z->state == ZS_ATTACK)) z->frame = n-.5f;
    }
}

// ------------------------------------------------------------------ being shot
bool capsule(vec3 o, vec3 d, vec3 a, vec3 b, float r, float *t) {        // nearest pass of a ray to a segment
    vec3 u = vsub(b, a), w = vsub(a, o); float uu = vdot(u, u), ud = vdot(u, d), wu = vdot(w, u), wd = vdot(w, d), den = uu-ud*ud, s = den > 1e-5f ? CLAMPF((wd*ud-wu)/den, 0.f, 1.f) : .5f; vec3 c = vmad(a, u, s); float k = vdot(vsub(c, o), d); if (k < 0) return false; vec3 e = vsub(vmad(o, d, k), c); float q = vdot(e, e); if (q > r*r) return false; *t = fmaxf(0, k-sqrtf(r*r-q)); return true;
}
int zombie_ray(vec3 o, vec3 d, float maxt, ZHit *out, int max) {
    int n = 0; for (int i = 0; i < MAXZ; i++) {
        Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE) continue; float s = z->scale; vec3 c = vsub(V3(z->pos.x, z->pos.y+.9f*s, z->pos.z), o); float k = vdot(c, d); if (k < -1.2f || k-1.4f > maxt) continue; vec3 e = vmad(c, d, -k); if (vdot(e, e) > 1.7f*s*s) continue;
        vec3 h = zpoint(z, 0), ch = zpoint(z, 1), pe = zpoint(z, 2), l = zpoint(z, 3), r = zpoint(z, 4); float t, b = maxt; int zone = -1;
        if (capsule(o, d, h, h, .185f*s, &t) && t < b) { b = t-.05f; zone = 2; } if (capsule(o, d, ch, pe, .29f*s, &t) && t < b) { b = t; zone = 1; } if (!z->crawler) { if (capsule(o, d, pe, l, .16f*s, &t) && t < b) { b = t; zone = 0; } if (capsule(o, d, pe, r, .16f*s, &t) && t < b) { b = t; zone = 0; } }
        if (zone < 0) continue; int j; if (n < max) j = n++; else { j = n-1; if (out[j].t < b) continue; } while (j > 0 && out[j-1].t > b) { out[j] = out[j-1]; j--; } out[j] = (ZHit){ i, b, zone };
    }
    return n;
}
void zombie_damage(Zombie *z, float dmg, int zone, vec3 at, vec3 dir, int how) {
    if (z->state == ZS_FREE || z->state == ZS_DIE) return; if (gm.insta_t > 0 && z->kind != ZK_BOSS) dmg = 1e6f; z->hp -= dmg; z->hit_t = z->kind == ZK_BOSS ? 0 : .16f;
    if (z->hp > 0) {
        if (how == DM_BULLET) snd_at(S_HIT, at, .5f); if (zone == 0) z->legdmg += dmg;
        if (z->kind == ZK_WALKER && !gm.train && !z->crawler && (z->state == ZS_WALK || z->state == ZS_ATTACK) && (z->legdmg > z->maxhp*.38f || (how == DM_BLAST && frand() < .45f))) { z->crawler = true; z->state = ZS_WALK; setanim(z, ZA_CRAWL); fx_splat(z->pos, V3(0, 1, 0), .5f, RGBA32(112, 14, 10, 230)); for (int i = 0; i < 2; i++) fx_chunk(CH_GIB, vadd(z->pos, V3(0, .3f, 0)), V3(srand1()*2, 2.5f, srand1()*2)); }
        return;
    }
    z->hp = 0; bool climbing = z->state == ZS_CLIMB; z->state = ZS_DIE; z->t = 0; if (climbing) z->pos.y = fmaxf(z->pos.y, floor_at(z->pos.x, z->pos.y+.3f, z->pos.z)); bool front = dir.x*fm_sinf(z->yaw)+dir.z*fm_cosf(z->yaw) < 0; if (!z->crawler) setanim(z, front ? ZA_DEATHA : ZA_DEATHB); else { z->t = 1; }
    if (zone == 2 && how == DM_BULLET && z->kind != ZK_BOSS && (dmg > 110 || frand() < .45f)) { z->headless = true; fx_blood(at, V3(0, 1, 0), 2.6f); for (int i = 0; i < 3; i++) fx_chunk(CH_GIB, at, V3(srand1()*2.4f, 2.4f+frand()*2, srand1()*2.4f)); }
    if (how == DM_BLAST) for (int i = 0; i < 3; i++) fx_chunk(CH_GIB, vadd(z->pos, V3(0, .9f, 0)), V3(dir.x*3+srand1()*2, 3.5f+frand()*2, dir.z*3+srand1()*2)); snd_at(S_DIE0+(rand() & 1), z->pos, .75f); if (how != DM_ARC && (!gm.train || z->win == TZ_ABOARD)) fx_splat(V3(z->pos.x+srand1()*.3f, z->pos.y, z->pos.z+srand1()*.3f), V3(0, 1, 0), .55f+frand()*.35f, RGBA32(112, 14, 10, 230)); game_killed(z, how, zone);
}

// ------------------------------------------------------------------ drawing
static uint8_t seen[MAXZ]; static float zdist[MAXZ];
void zombie_draw(void) {
    memset(seen, 0, sizeof seen); if (diag.off & DG_ZOMBIES) return; int near = 0, any = 0;
    for (int i = 0; i < MAXZ; i++) { Zombie *z = &zs[i]; if (z->state == ZS_FREE) continue; if (!world_visible(vadd(z->pos, V3(0, .9f*z->scale, 0)), 1.1f*z->scale)) continue; { float r = z->state == ZS_DIE || z->crawler || z->kind == ZK_HOUND ? 1.7f : 1.2f*z->scale; if (world_hidden(V3(z->pos.x-r, z->pos.y, z->pos.z-r), V3(z->pos.x+r, z->pos.y+2.3f*z->scale, z->pos.z+r))) continue; } zdist[i] = vlen(vsub(z->pos, cam.pos)); seen[i] = zdist[i]*cam.fov/52 > (view.half ? 7 : 9.5f) ? 3 : 2; any++; }
    if (!any) return;
    for (;;) { int b = -1; float bd = view.half ? 3.2f : 4.4f; for (int i = 0; i < MAXZ; i++) if (seen[i] == 2 && zdist[i] < bd) { bd = zdist[i]; b = i; } if (b < 0 || near++ >= (view.half ? 2 : 3)) break; seen[b] = 1; }       // the nearest few get the full model
    mode_lit(V3(1, 1, 1), V3(0, 0, 0)); static T3DMat4FP *mt[MAXZ];
    for (int part = 0; part < 2; part++) for (int p = 0; p < 3; p++) {
        bool bound = false; for (int i = 0; i < MAXZ; i++) {
            Zombie *z = &zs[i]; if (!seen[i] || z->pal != p || (part && z->headless)) continue; int l = seen[i]-1;
            if (!bound) { rdpq_sync_pipe(); rdpq_sync_load(); rdpq_sync_tile(); rdpq_sprite_upload(TILE0, part ? thead[p] : tbody[p], &(rdpq_texparms_t){ .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE }); bound = true; }
            if (!part) { mt[i] = gfx_mat(); float R[9]; gfx_rot_y(R, z->yaw); gfx_trs(mt[i], R, V3(z->pos.x, z->pos.y-z->sink, z->pos.z), z->scale/256); stat_zdraw++; }
            vec3 q = z->light; if (z->hit_t > 0) q = vadd(q, V3(.5f, .1f, .1f)); if (wp.flash > 0) q = vadd(q, V3(.25f, .2f, .1f)); lit_set(vadd(vmul(q, .92f), V3(.10f, .10f, .11f))); t3d_segment_set(1, zd+zoff[l]+zstride[l]*cur_frame(z)); t3d_matrix_push(mt[i]);
            if (part) { rspq_block_run(zb[l][2]); stat_tris += ztris[l][2]; } else { rspq_block_run(zb[l][0]); stat_tris += ztris[l][0]; if (!z->crawler) { rspq_block_run(zb[l][1]); stat_tris += ztris[l][1]; } } t3d_matrix_pop(1);
        }
    }
}
void zombie_draw_fx(void) {
    bool any = false; for (int i = 0; i < MAXZ; i++) any |= seen[i]; if (!any) return;
    bb_begin(SP_SHADOW, BL_DECAL); for (int i = 0; i < MAXZ; i++) if (seen[i] && zdist[i] < 20) { const Zombie *z = &zs[i]; if (z->state == ZS_CLIMB || z->sink > .1f) continue; float s = (z->state == ZS_DIE ? .75f : .46f)*z->scale; vec3 c = vadd(z->pos, V3(0, .02f, 0)); bb_quad(vadd(c, V3(-s, 0, s)), vadd(c, V3(s, 0, s)), vadd(c, V3(-s, 0, -s)), vadd(c, V3(s, 0, -s)), RGBA32(0, 0, 0, 130)); } bb_end();
    bb_begin(SP_GLOW, BL_ADD); for (int i = 0; i < MAXZ; i++) if (seen[i] && !zs[i].headless && zs[i].state != ZS_DIE) { const Zombie *z = &zs[i]; vec3 h = zpoint(z, 0); float s = fm_sinf(z->yaw), c = fm_cosf(z->yaw); vec3 to = vsub(cam.pos, h); if (to.x*s+to.z*c < 0) continue; to = vmul(to, .10f/fmaxf(.1f, vlen(to))); color_t k = z->kind == ZK_HOUND ? RGBA32(255, 90, 30, 255) : z->kind == ZK_BOSS ? RGBA32(110, 255, 230, 255) : RGBA32(255, 176, 50, 235); float w = (z->kind ? .085f : .055f)*z->scale*(1+zdist[i]*.03f); for (int e = -1; e <= 1; e += 2) bb_draw(vadd(h, V3(to.x+s*.10f*z->scale+c*e*.045f*z->scale, to.y+.03f*z->scale, to.z+c*.10f*z->scale-s*e*.045f*z->scale)), w, w, 0, k); } bb_end();
}
