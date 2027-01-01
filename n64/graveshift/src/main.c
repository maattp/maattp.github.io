#include "game.h"
#include <malloc.h>
#ifdef TEST_SCENE
// Test build: a scene patched into the ROM (rom:/test.cfg) by tools/shoot.sh picks what to boot into.
extern float test_ms;
static void bot(int f) {
     float yy = 0, pp = 0, bd = 1e9f; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) { vec3 v = vsub(vadd(zs[i].pos, V3(0, zs[i].crawler ? .3f : 1.4f, 0)), cam.pos); float d = vlen(v), n2; vec3 nn; n2 = raycast(cam.pos, vmul(v, 1/d), d, &nn); if (n2 < d-.3f) d += 100; if (d < bd) { bd = d; yy = atan2f(v.x, v.z); pp = asinf(v.y/vlen(v)); } } if (bd < 25) { pl.yaw = yy; pl.pitch = pp; in.fire = true; in.fire_p = f & 1; } pl.hp = 1e5f; if (wp.slot[wp.cur].reserve < 20) wp.slot[wp.cur].reserve = 200; 
}
static void test_run(void) {
    char *b = asset_load("rom:/test.cfg", NULL), *q = strchr(b, ':')+1; char mode[16] = ""; float x = 8, y = 0, z = 9.2f, yaw = 180, pitch = 0; int gun = 0, round = 1, nz = 0, fl = 0, act = 0; sscanf(q, "%15s %f %f %f %f %f %d %d %d %d %d", mode, &x, &y, &z, &yaw, &pitch, &gun, &round, &nz, &fl, &act); debugf("TEST %s\n", q);
    // fl: 1 power+doors 2 full readout 4 validator 8 4:3 16 overcharged 32 fps readout 64 perks 128 antialias 256 bare windows 512 log one frame
    if (fl & (4 | 512)) rdpq_debug_start(); if (fl & 2) sv.diag = 2; if (fl & 32) sv.diag = 1; if (fl & 8) sv.wide = 0; if (fl & 128) sv.aa = 1; if (!strcmp(mode, "boot")) return; if (!strcmp(mode, "bench")) { extern float bench_len; extern int bench_log, bench_row; bench_len = x; bench_row = y; bench_log = !!(fl & 512); diag_bench(); diag_results(); return; }
    game_start(); snd_music(MUS_AMB); if (fl & 1) { gm.power = true; for (int i = 0; i < NDOOR; i++) { door_open[i] = 1; door_bought[i] = 1; } } if (fl & 64) pl.perks = 31; if (fl & 256) memset(gm.planks, 0, sizeof gm.planks);
    pl.pos = V3(x, fmaxf(y, floor_at(x, y+.3f, z)), z); pl.yaw = wrapa(yaw*PI/180); pl.pitch = pitch*PI/180; if (gun) weapon_give(gun); if (fl & 16) wp.slot[wp.cur].oc = true; pl.points = 30000; gm.round = round-1; if (!strcmp(mode, "still")) gm.inter_t = 1e9f; flow_update(pl.pos, true);
    for (int i = 0; i < nz; i++) { Zombie *s = zombie_spawn(act == 9 ? ZK_BOSS : act == 8 ? ZK_HOUND : ZK_WALKER, act == 9 ? 9e3f : 150, act == 6 ? 3 : 1.1f); if (!s) continue; float a = pl.yaw+srand1()*.45f, r = 2.4f+i*.9f; vec3 p = V3(x+sinf(a)*r, pl.pos.y, z+cosf(a)*r); int n = node_at(p); if (n >= 0) s->pos = V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); s->state = ZS_WALK; }
    if (!strcmp(mode, "drops")) for (int i = 0; i < NPU; i++) game_drop(V3(x+sinf(pl.yaw)*4+(i-2)*.9f*cosf(pl.yaw), pl.pos.y, z+cosf(pl.yaw)*4-(i-2)*.9f*sinf(pl.yaw)), i);
    if (!strcmp(mode, "fight")) {    // like sim, but the player turns and aims at a human pace, backs away from the nearest bodies and can be hurt: compares how hard rounds are
        int r0 = gm.round, hits = 0, downs = 0, last = -99, worst = 0, k0 = 0; float rt = 0, lasthp = 100, full = 0, quick = 99, dmg = 0; Slot s0 = wp.slot[wp.cur];
        for (int f = 0; ; f++) {
            memset(&in, 0, sizeof in); const Zombie *b = NULL; float bd = 1e9f; for (int i = 0; i < MAXZ; i++) { const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE || z->state == ZS_RISE) continue; float d = dist2d(z->pos, pl.pos)+fabsf(z->pos.y-pl.pos.y)*3; if (d < bd && world_visible(z->pos, 1)) { bd = d; b = z; } }
            if (!b) for (int i = 0; i < MAXZ; i++) { const Zombie *z = &zs[i]; if (z->state == ZS_FREE || z->state == ZS_DIE || z->state == ZS_RISE) continue; float d = dist2d(z->pos, pl.pos); if (d < bd) { bd = d; b = z; } }
            if (b) { float y = wrapa(atan2f(b->pos.x-pl.pos.x, b->pos.z-pl.pos.z)-pl.yaw), want = atan2f(b->pos.y+(b->kind == ZK_HOUND ? .7f : b->crawler ? .3f : 1.25f*b->scale)-pl.pos.y-1.62f, fmaxf(bd, .3f)); float hand = fl & 4096 ? .055f : .11f; pl.yaw = wrapa(pl.yaw+CLAMPF(y+(fl & 4096 ? srand1()*.16f : 0), -hand, hand)); pl.pitch += CLAMPF(want-pl.pitch+.03f*srand1(), -.08f, .08f); vec3 n; vec3 e = V3(b->pos.x-cam.pos.x, b->pos.y+1-cam.pos.y, b->pos.z-cam.pos.z); float q = vlen(e);
                if (fabsf(y) < .09f && bd < 14 && raycast(cam.pos, vmul(e, 1/q), q, &n) > q-.5f) { in.fire = true; in.fire_p = f & 1; } if (bd < 1.5f && fabsf(y) < .5f && f % 30 == 0) in.melee_p = true; }
            if (bd < 6) { float best = -1e9f, ba = 0; for (int k = 0; k < 16; k++) { float a = k*PI/8, free_; vec3 d = V3(fm_sinf(a), 0, fm_cosf(a)), n; free_ = raycast(vadd(pl.pos, V3(0, .6f, 0)), d, 4, &n); vec3 to = vmad(pl.pos, d, fminf(1.6f, fmaxf(0, free_-.5f))); float s = fminf(free_, 4)*.5f; for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) { float q = dist2d(zs[i].pos, to); s -= 6/(q*q+.3f); } if (s > best) { best = s; ba = a; } } float r = ba-pl.yaw; in.my = fm_cosf(r); in.mx = -fm_sinf(r); }
            if (wp.slot[wp.cur].mag == 0) in.reload_p = true; wp.slot[wp.cur].reserve = s0.reserve;
            game_update(1/20.f); snd_update(); rt += .05f; if (rt > 200 && f % 1200 == 0) { debugf("FIGHT SLOW left=%d spawned=%d/%d hounds=%d player %.2f %.2f %.2f mag=%d state=%d\n", gm.left, gm.spawned, gm.total, gm.hounds, pl.pos.x, pl.pos.y, pl.pos.z, wp.slot[wp.cur].mag, wp.state); for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) debugf("   k%d st=%d at %.2f %.2f %.2f node=%d fd=%d direct=%d win=%d\n", zs[i].kind, zs[i].state, zs[i].pos.x, zs[i].pos.y, zs[i].pos.z, zs[i].node, flow_dist(zs[i].node), zs[i].direct, zs[i].win); } if (f % 40 == 0) { gfx_begin(); gfx_camera(); gfx_end(); }
            if (pl.hp < lasthp-.5f) { hits++; dmg += lasthp-pl.hp; if (f-last <= 4) worst++; last = f; if (lasthp >= 99) full = rt; } lasthp = pl.hp; if (gm.over || pl.down) { downs++; quick = fminf(quick, rt-full); gm.over = false; pl.down = false; pl.hp = lasthp = 100; pl.revive_t = 3; }
            if (gm.inter_t > 0 && gm.inter_t < 8.9f) gm.inter_t = .01f; if (gm.round != r0) { if (r0 >= round) debugf("FIGHT round %d %.0fs kills=%d hits=%d damage=%.0f pileups=%d downs=%d quickest=%.1fs\n", r0, rt, pl.kills-k0, hits, dmg, worst, downs, quick); k0 = pl.kills; r0 = gm.round; rt = full = dmg = 0; hits = worst = downs = 0; quick = 99; pl.hp = lasthp = 100; if (r0 == round+act) { gm.round = round-1; gm.inter_t = .01f; r0 = round-1; } }
        }
    }
    if (!strcmp(mode, "range")) { extern bool range_bot; range_bot = act == 12; game_start(); range_run(act == 1); return; }
    if (!strcmp(mode, "train")) { extern bool train_bot, train_safe; train_safe = act == 5; extern float train_leg; extern int train_view, train_round; train_leg = x; train_view = nz; train_bot = act == 12; train_round = round; game_start(); train_run(); return; }
    if (!strcmp(mode, "line")) { line_test(act, nz, round); return; }       // High Line: nz = how good the made-up player is (0-2, -1 nobody), round = first wave; act 9 checks the layout, 12 plays as fast as it goes
    if (!strcmp(mode, "hide")) {     // random views drawn with and without leaving out what walls hide (nz = which map): the pictures must be the same
        extern bool pvs_off; uint16_t *keep = malloc(320*240*2); int bad = 0, n = 0, by[NCELL][3] = {0}; float us = 0; gm.inter_t = 1e9f; world_use(nz); memset(door_open, 0, sizeof door_open); if (fl & 1) for (int i = 0; i < NDOOR; i++) door_open[i] = 1; srand(round*77);
        for (;; n++) {
            int k; do k = rand() % nnode; while (node[k].cell >= (nz ? 1 : FIRST_EXT) || node[k].cell < 0); pl.pos = V3(node[k].x/32.f, node[k].y/32.f, node[k].z/32.f); cam.pos = vadd(pl.pos, V3(srand1()*.2f, 1.62f+srand1()*.04f, srand1()*.2f)); cam.yaw = frand()*6.28f; cam.pitch = srand1()*.25f; cam.roll = 0; cam.fov = frand() < .8f ? 52 : 36; int tr[2], diff = 0;
            for (int p = 0; p < 2; p++) { pvs_off = !p; gfx_begin(); surface_t fb = *rdpq_get_attached(); gfx_camera(); uint32_t t = TICKS_READ(); world_see(); world_draw(); if (p) us += TICKS_TO_US(TICKS_DISTANCE(t, TICKS_READ())); tr[p] = stat_tris; rdpq_fence(); gfx_end(); rspq_wait(); volatile uint16_t *s = UncachedAddr(fb.buffer); for (int i = 0; i < 320*240; i++) { uint16_t v = s[i]; if (!p) keep[i] = v; else if (v != keep[i]) { if (diff < 3) debugf("[%d,%d %d/%d/%d>%d/%d/%d]", i % 320, i/320, keep[i]>>11, keep[i]>>6&31, keep[i]>>1&31, v>>11, v>>6&31, v>>1&31); diff++; } } }
            int c = node[k].cell; by[c][0]++; by[c][1] += tr[0]; by[c][2] += tr[1]; if (diff) { bad++; if (bad < 12) debugf("HIDE differs by %d px at %.2f %.2f %.2f yaw %.2f pitch %.2f fov %.0f tris %d/%d\n", diff, cam.pos.x, cam.pos.y, cam.pos.z, cam.yaw, cam.pitch, cam.fov, tr[1], tr[0]); }
            if (n % 40 == 39) { debugf("HIDE views=%d different=%d", n+1, bad); for (int i = 0; i < FIRST_EXT; i++) if (by[i][0]) debugf("  %s %d>%d", lv->cell[i].name, by[i][1]/by[i][0], by[i][2]/by[i][0]); debugf("\n"); }
        }
    }
    if (!strcmp(mode, "stuck")) {    // no drawing: bodies and a still player dropped anywhere, over and over; lists every body that stops short of the player
        int trials = 0, bodies = 0, held = 0, late = 0; gm.inter_t = 1e9f; for (int i = 0; i < NDOOR; i++) door_open[i] = door_bought[i] = 1; srand(round*77+1); vec3 from[MAXZ], mark[MAXZ]; bool told[MAXZ], got[MAXZ];
        for (;; trials++) {
            for (int i = 0; i < MAXZ; i++) { zs[i].state = ZS_FREE; told[i] = got[i] = false; } int k; do k = rand() % nnode; while (node[k].cell >= FIRST_EXT || node[k].cell < 0);
            int e = -1; for (int q = 0; q < 4; q++) if (node[k].nb[q] < 0) e = q; if (e < 0 && rand() % 4) continue;       // mostly with the back to something
            vec3 at = V3(node[k].x/32.f+(e == 0 ? .5f : e == 1 ? -.5f : srand1()*.3f), node[k].y/32.f, node[k].z/32.f+(e == 2 ? .5f : e == 3 ? -.5f : srand1()*.3f)); move_circle(&at, .34f, 1.77f, .42f, true); if (floor_at(at.x, at.y+.1f, at.z) < at.y-.3f) continue; pl.pos = at; flow_update(at, true); int nb = 0;
            for (int t = 0; t < 4000 && nb < 6; t++) { int j = rand() % nnode; if (node[j].cell >= FIRST_EXT || node[j].cell < 0 || flow_dist(j) == 0xFFFF || flow_dist(j) < 4 || flow_dist(j) > 40) continue; Zombie *z = zombie_spawn(nb % 3 == 2 ? ZK_HOUND : ZK_WALKER, 1e6f, 1.4f+nb*.7f); if (!z) break; z->pos = z->last = V3(node[j].x/32.f, node[j].y/32.f, node[j].z/32.f); z->node = j; z->state = ZS_WALK; z->think_t = 0; from[z-zs] = mark[z-zs] = z->pos; nb++; } bodies += nb;
            for (int f2 = 0; f2 < 20*24; f2++) {
                memset(&in, 0, sizeof in); game_update(1/20.f); pl.pos = at; pl.vel = V3(0, 0, 0); pl.hp = 100; pl.down = gm.over = false; bool all = true;
                for (int i = 0; i < MAXZ; i++) { Zombie *z = &zs[i]; if (z->state == ZS_FREE) continue; if (z->state == ZS_ATTACK) got[i] = true; if (!got[i]) all = false; if (f2 % 30 == 29) { bool crowd = false; for (int q = 0; q < MAXZ; q++) if (q != i && zs[q].state != ZS_FREE && dist2d(zs[q].pos, z->pos) < .95f) crowd = true;
                    if (!got[i] && !told[i] && z->state == ZS_WALK && !crowd && dist2d(z->pos, mark[i]) < .4f) { told[i] = true; held++; debugf("STUCK k%d at %.2f %.2f %.2f node %.2f %.2f target %.2f %.2f direct %d player %.2f %.2f %.2f %s\n", z->kind, z->pos.x, z->pos.y, z->pos.z, node[z->node].x/32.f, node[z->node].z/32.f, z->target.x, z->target.z, z->direct, at.x, at.y, at.z, CELL[node[k].cell].name); } mark[i] = z->pos; } }
                if (f2 % 40 == 0) { gfx_begin(); gfx_camera(); gfx_end(); } if (all) break;
            }
            for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && !got[i]) { late++; int near_ = 0; for (int q = 0; q < MAXZ; q++) if (q != i && zs[q].state != ZS_FREE && dist2d(zs[q].pos, zs[i].pos) < .95f) near_++; if (!told[i]) debugf("LATE behind %d others, k%d at %.2f %.2f %.2f from %.1f %.1f player %.2f %.2f %.2f direct %d\n", near_, zs[i].kind, zs[i].pos.x, zs[i].pos.y, zs[i].pos.z, from[i].x, from[i].z, at.x, at.y, at.z, zs[i].direct); }
            if (trials % 10 == 9) debugf("STUCK trials=%d bodies=%d held=%d never=%d\n", trials+1, bodies, held, late);
        }
    }
    if (!strcmp(mode, "chase")) {    // no drawing: a player who runs about and stops now and then, doors open, nobody dies; counts the time bodies spend standing when nothing is in their way
        gm.inter_t = 1e9f; if (!nz) for (int i = 0; i < NDOOR; i++) door_open[i] = door_bought[i] = 1; srand(round*77+1); int c = node_at(pl.pos), k = rand() & 3, n = 0; float step = 0, rest = 0, held = 0, queue = 0, all = 0; vec3 a = pl.pos, b = a, mark[MAXZ]; float md[MAXZ]; int said = 0; memset(mark, 0, sizeof mark);
        for (int f2 = 0; ; f2++) {
            if (zombie_alive() < 12 && f2 % 10 == 0) zombie_spawn(n++ % 4 == 3 ? ZK_HOUND : ZK_WALKER, 1e6f, 1.1f+.45f*(n % 8));
            if (rest > 0) rest -= 1/24.f; else { step += 1/24.f*3.6f/.5f; if (step >= 1) { step -= 1; a = b; int m = node[c].nb[k]; if (m < 0 || node[m].cell >= FIRST_EXT || !(!node[m].door || door_open[node[m].door-1] > .55f) || rand() % 14 == 0) { int t = 0; do { k = rand() & 3; m = node[c].nb[k]; } while ((m < 0 || node[m].cell >= FIRST_EXT || (node[m].door && door_open[node[m].door-1] < .55f)) && ++t < 20); if (t >= 20) m = c; } c = m; b = V3(node[c].x/32.f, node[c].y/32.f, node[c].z/32.f); if (rand() % 40 == 0) rest = 1+frand()*4; } }
            vec3 at = vadd(a, vmul(vsub(b, a), fminf(1, step))); move_circle(&at, .34f, 1.77f, .42f, true); pl.pos = at; memset(&in, 0, sizeof in); game_update(1/24.f); pl.pos = at; pl.vel = V3(0, 0, 0); pl.hp = 100; pl.down = gm.over = false;
            for (int i = 0; i < MAXZ; i++) { Zombie *z = &zs[i]; if ((f2+i) % 30) continue; float d = dist2d(z->pos, at); if (z->state != ZS_WALK || node[z->node].cell >= FIRST_EXT) { md[i] = 0; mark[i] = z->pos; continue; } if (md[i] > 1.6f && d > 1.6f) { all += 1.25f; if (dist2d(z->pos, mark[i]) < .4f) { bool q = false; for (int j = 0; j < MAXZ; j++) if (j != i && zs[j].state != ZS_FREE && dist2d(zs[j].pos, z->pos) < .95f && dist2d(zs[j].pos, at) < d) q = true; if (q) queue += 1.25f; else { held += 1.25f; if (said++ < 60) debugf("HELD k%d sp %.1f at %.2f %.2f %.2f node %.2f %.2f target %.2f %.2f dist %d direct %d player %.2f %.2f %.2f\n", z->kind, z->speed, z->pos.x, z->pos.y, z->pos.z, node[z->node].x/32.f, node[z->node].z/32.f, z->target.x, z->target.z, flow_dist(z->node), z->direct, at.x, at.y, at.z); } } } md[i] = d; mark[i] = z->pos; }
            if (f2 % 40 == 0) { gfx_begin(); gfx_camera(); gfx_end(); } if (f2 % 2400 == 2399) debugf("CHASE %.0f s of chasing, held %.0f s (%.1f%%), behind another %.0f s\n", all, held, held*100/all, queue);
        }
    }
    if (!strcmp(mode, "sim")) {      // no drawing: plays rounds as fast as the processor can, to see that every body finds its way to the player
        int r0 = gm.round; float rt = 0, slow = 0; for (int f = 0; ; f++) {
            memset(&in, 0, sizeof in); vec3 at = pl.pos; bot(f); if (act == 13 && f % 2) in.fire = false; game_update(1/20.f); pl.pos = at; pl.vel = V3(0, 0, 0); rt += .05f; snd_update(); if (f % 40 == 0) { gfx_begin(); gfx_camera(); gfx_end(); }
            if (gm.inter_t > 0 && gm.inter_t < 8.9f) gm.inter_t = .01f; if (gm.round != r0) { debugf("SIM round %d took %.0fs kills=%d pts=%d mag=%d\n", r0, rt, pl.kills, pl.points, wp.slot[wp.cur].reserve); r0 = gm.round; rt = 0; slow = 0; }
            if (rt > 150+slow) { slow += 60; debugf("SIM SLOW round %d at %.0fs left=%d\n", gm.round, rt, gm.left); for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) debugf("   z%d st=%d cell=%s node=%d fd=%d pos=%.2f,%.2f,%.2f win=%d dir=%d sp=%.1f\n", i, zs[i].state, CELL[zs[i].cell].name, zs[i].node, flow_dist(zs[i].node), zs[i].pos.x, zs[i].pos.y, zs[i].pos.z, zs[i].win, zs[i].direct, zs[i].speed); }
        }
    }
    if (!strcmp(mode, "duel")) {     // one against one, 14: looks from one spot, 15: whole matches with results between two bots, 16: the same with the next kill deciding; gun = style, round = goal, nz = arena, act 12: two hard bots, 11: a normal bot against a still player, 1..3: that bot; flag 8192: no drawing, as fast as it goes
        if (act == 15 || act == 16) { extern int duel_auto; duel_auto = act-14; for (int i = 0; ; i++) { duel_set(gun, nz, 0, 3); duel_run(); } }
        bool fast = fl & 8192; duel_set(gun, nz, CLAMPF(round-1, 0, 3), act == 12 ? 0 : act == 11 ? 2 : act == 13 ? 0 : act == 14 ? 1 : act); for (int games = 0; ; games++) {
            for (int i = 0; i < 8; i++) { joypad_poll(); wait_ms(30); } duel_begin(); if (act == 12 || act == 13) gm.tool = 3; frame_dt(); int f = 0; uint32_t t0 = TICKS_READ();
            if (act == 9) { duel_set(gun, nz, 1, 0); gm.inter_t = 0; ply(0); pl.pos = V3(x, fmaxf(y, floor_at(x, y+.3f, z)), z); pl.yaw = wrapa(yaw*PI/180); float s = pl.yaw; vec3 a = pl.pos; ply(1); pl.pos = vadd(a, V3(sinf(s)*4, 0, cosf(s)*4)); pl.yaw = wrapa(s+PI); ply(0); }
            for (;; f++) {
                bool draw = !fast || f % 40 == 0; if (draw) gfx_begin(); float dt = fast ? 1/25.f : frame_dt(); ply(0); input_update(dt); ply(1); input_update(dt); ply(0); if (act == 9 && f > 20) { pl.revive_t = other[1].pl.revive_t = 0; in.fire = f % 60 < 30; in.fire_p = f % 10 == 0; } if (act == 12 || act == 13) duel_set(gun, nz, CLAMPF(round-1, 0, 3), 0); duel_update(dt); if (act == 14) { ply(0); pl.pos = V3(x, y, z); pl.yaw = wrapa(yaw*PI/180); pl.pitch = pitch*PI/180; pl.revive_t = 9; cam.pos = V3(x, y+1.62f, z); cam.yaw = pl.yaw; cam.pitch = pl.pitch; } snd_update(); if (draw) { game_draw(); gfx_end(); }
                if (f % (fast ? 1500 : 90) == 0) { heap_stats_t h; sys_get_heap_stats(&h); duel_stat(); debugf("D ms=%.1f tri=%d heap=%d/%d\n", TICKS_TO_MS(TICKS_SINCE(t0))/(fast ? 1500.f : 90.f), stat_tris, h.used/1024, h.total/1024); t0 = TICKS_READ(); }
                if (gm.over && gm.over_t > 2) { debugf("DUEL OVER %d\n", games); duel_stat(); break; }
            }
        }
    }
    if (!strcmp(mode, "coop")) {     // two players; act 12: two bots that cannot die, 13: that can, and help each other; flag 8192: no drawing, as fast as it goes; nz bodies stand near
        float yw = pl.yaw; vec3 at[2] = { pl.pos, vadd(pl.pos, V3(sinf(yw)*2.5f, 0, cosf(yw)*2.5f)) }; body_load(); coop_reset(); for (int i = 0; i < 8; i++) { joypad_poll(); wait_ms(30); } duo_begin(); int r0 = gm.round, f = 0; float rt = 0; uint32_t t0 = TICKS_READ(); frame_dt(); for (int i = 0; i < 2; i++) { ply(i); pl.pos = at[i]; pl.yaw = i ? wrapa(yw+PI) : yw; if (gun) weapon_give(gun); pl.points = 30000; if (fl & 64) pl.perks = 31; } ply(0); if (nz) gm.inter_t = 1e9f;
        for (;; f++) {
            bool draw = !(fl & 8192) || f % 40 == 0; if (draw) gfx_begin(); float dt = fl & 8192 ? 1/20.f : frame_dt();
            for (int i = 0; i < 2; i++) { ply(i); input_update(dt); float hp = pl.hp; if (act >= 12) bot(f); if (act == 13) { pl.hp = hp; if (mine(!me)->last && !pl.down) { pl.pos = vadd(plr(!me)->pos, V3(.7f, 0, 0)); in.use = true; } } if (act == 1) in.aim = true; if (act == 2) in.fire = in.fire_p = f % 20 < 8; if (act == 4 && f % 60 == 20) { wp.slot[wp.cur].mag = 1; in.reload_p = true; } if (act == 10) in.my = 1; if (act == 11 && i && f == 30) player_hurt(1000, pl.pos); if (act == 16-i) { static float a; a += dt*.8f; vec3 c = plr(!me)->pos; pl.pos = V3(c.x+sinf(a)*1.5f, c.y, c.z+cosf(a)*1.5f); pl.vel = V3(0, 0, 0); pl.yaw = wrapa(a+PI); } if (act == 14 && i) { in.lx = .5f; in.mx = sinf(f*.03f); in.my = cosf(f*.03f); } } ply(0);
            game_update(dt); snd_update(); rt += dt; if (draw) { game_draw(); gfx_end(); } if (fl & 8192 && gm.inter_t > 0 && gm.inter_t < 8.9f) gm.inter_t = .01f;
            if (gm.round != r0) { debugf("COOP round %d %.0fs kills %d+%d pts %d+%d\n", r0, rt, plr(0)->kills, plr(1)->kills, plr(0)->points, plr(1)->points); r0 = gm.round; rt = 0; } if (rt > 200) { rt = 100; debugf("COOP SLOW round %d left=%d alive=%d\n", gm.round, gm.left, zombie_alive()); }
            if (f % 90 == 0 && !(fl & 8192)) { heap_stats_t h; sys_get_heap_stats(&h); debugf("C ms=%.1f tri=%d hp=%.0f/%.0f down=%d%d out=%d%d round=%d left=%d heap=%d/%d\n", TICKS_TO_MS(TICKS_SINCE(t0))/90.f, stat_tris, plr(0)->hp, plr(1)->hp, plr(0)->down, plr(1)->down, mine(0)->out, mine(1)->out, gm.round, gm.left, h.used/1024, h.total/1024); t0 = TICKS_READ(); }
            if (gm.over && gm.over_t > 3) { debugf("COOP OVER round %d\n", gm.round); coop_over(); body_free(); return; }
        }
    }
    if (!strcmp(mode, "loop")) for (int n = 1; ; n++) {     // title, start, a few frames, quit, over and over
        for (int k = 0; k < 2; k++) { snd_stop_all(); if (!k) game_start(); snd_music(k ? MUS_MENU : MUS_AMB); diag_reset(); for (int f = 0, m = 2+rand() % 7; f < m; f++) { gfx_begin(); float dt = frame_dt(); input_update(dt); if (f == 1) for (int i = 0; i < 6; i++) snd_play(S_GUN0+rand() % 40, .8f); game_update(dt); snd_update(); game_draw(); gfx_end(); } }
        if (n % 50 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("LOOP %d heap=%d\n", n, h.used); }
    }
    { extern bool pvs_off; pvs_off = fl & 4096; }
    if (act == 17) { void demo_start(bool); demo_start(fl & 8192); }
    diag_reset(); frame_dt(); float t = 0; int f = 0; uint32_t t0 = TICKS_READ();
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); t += dt; input_update(dt); f++;
        if (act == 1) in.aim = true; if (act == 2) in.fire = in.fire_p = fmodf(t, .5f) < .3f; if (act == 3) { in.aim = true; in.fire = in.fire_p = fmodf(t, .5f) < .3f; } if (act == 4 && t > 1 && wp.state == WS_READY) { wp.slot[wp.cur].mag = 1; in.reload_p = true; } if (act == 5) { in.use = true; in.use_p = fmodf(t, 1) < .05f; } if (act == 7) in.nade_p = fmodf(t, 2) < .05f; if (act == 6 && f % 40 == 0) in.melee_p = true;
        if (act == 10) { in.my = 1; in.lx = .3f*sinf(t); } if (act == 11 && f == 30) player_hurt(1000, V3(0, 0, 0));
        if (act == 12) bot(f); if ((fl & 1024) && f == 60) ((void (*)(void))0)();
        if (fl & 512) { if (f == 2) rdpq_debug_log(true); if (f == 3) rdpq_debug_log(false); }
        game_update(dt); PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); { void demo_code(void); hud_2d(); demo_code(); } gfx_end();
        if (fl & 2048) { static int was; int b = pl.sprint | !pl.ground << 1 | (my.use_t > .31f) << 2 | (wp.state == WS_MELEE) << 4 | (wp.state == WS_THROW) << 5 | (wp.state == WS_LOWER) << 6 | (wp.state == WS_RELOAD) << 7 | in.start_p << 8 | in.coast << 9 | in.fire << 10 | in.use_p << 11 | in.swap_p << 12 | in.aim << 13; if (b != was) debugf("P %.2f%s%s%s%s%s%s%s%s%s%s%s%s%s%s  v=%.1f x=%.1f\n", t, b & 1 ? " sprint" : "", b & 2 ? " air" : "", b & 4 ? " repairing" : "", "", b & 16 ? " knife" : "", b & 32 ? " grenade" : "", b & 64 ? " swap" : "", b & 128 ? " reload" : "", b & 256 ? " PAUSE" : "", b & 512 ? " coast" : "", b & 1024 ? " fire" : "", b & 2048 ? " USE" : "", b & 4096 ? " SWAP" : "", b & 8192 ? " aim" : "", sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), pl.pos.x); was = b; }
        if (gm.over && gm.over_t > 3) { menu_over(); return; }
        if (f % 90 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("T %.1f ms=%.1f tri=%d z=%d alive=%d round=%d left=%d pts=%d kills=%d hp=%.0f pos=%.1f,%.1f,%.1f heap=%d/%d\n", t, TICKS_TO_MS(TICKS_SINCE(t0))/90.f, stat_tris, stat_zdraw, zombie_alive(), gm.round, gm.left, pl.points, pl.kills, pl.hp, pl.pos.x, pl.pos.y, pl.pos.z, h.used/1024, h.total/1024); t0 = TICKS_READ(); }
    }
}
#endif
int main(void) {
    assert_memory_expanded();        // the animation frames and sounds need the 8 MB machine; this stops with a message if the pak is missing
    debug_init_isviewer(); asset_init_compression(2); dfs_init(DFS_DEFAULT_LOCATION); joypad_init(); save_load(); gfx_init(); crash_init(); hud_init(); snd_init(); game_load(); srand(TICKS_READ());
#ifdef TEST_SCENE
    test_run();
#endif
    menu_title();
}
