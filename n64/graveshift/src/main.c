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
    if (fl & (4 | 512)) rdpq_debug_start(); if (fl & 2) sv.diag = 2; if (fl & 32) sv.diag = 1; if (fl & 8) sv.wide = 0; if (fl & 128) sv.aa = 1; if (!strcmp(mode, "boot")) return; if (!strcmp(mode, "bench")) { extern float bench_len; bench_len = x; diag_bench(); diag_results(); return; }
    game_start(); snd_music(MUS_AMB); if (fl & 1) { gm.power = true; for (int i = 0; i < NDOOR; i++) { door_open[i] = 1; door_bought[i] = 1; } } if (fl & 64) pl.perks = 31; if (fl & 256) memset(gm.planks, 0, sizeof gm.planks);
    pl.pos = V3(x, fmaxf(y, floor_at(x, y+.3f, z)), z); pl.yaw = wrapa(yaw*PI/180); pl.pitch = pitch*PI/180; if (gun) weapon_give(gun); if (fl & 16) wp.slot[wp.cur].oc = true; pl.points = 30000; gm.round = round-1; if (!strcmp(mode, "still")) gm.inter_t = 1e9f; flow_update(pl.pos, true);
    for (int i = 0; i < nz; i++) { Zombie *s = zombie_spawn(act == 9 ? ZK_BOSS : act == 8 ? ZK_HOUND : ZK_WALKER, act == 9 ? 9e3f : 150, act == 6 ? 3 : 1.1f); if (!s) continue; float a = pl.yaw+srand1()*.45f, r = 2.4f+i*.9f; vec3 p = V3(x+sinf(a)*r, pl.pos.y, z+cosf(a)*r); int n = node_at(p); if (n >= 0) s->pos = V3(node[n].x/32.f, node[n].y/32.f, node[n].z/32.f); s->state = ZS_WALK; }
    if (!strcmp(mode, "drops")) for (int i = 0; i < NPU; i++) game_drop(V3(x+sinf(pl.yaw)*4+(i-2)*.9f*cosf(pl.yaw), pl.pos.y, z+cosf(pl.yaw)*4-(i-2)*.9f*sinf(pl.yaw)), i);
    if (!strcmp(mode, "sim")) {      // no drawing: plays rounds as fast as the processor can, to see that every body finds its way to the player
        int r0 = gm.round; float rt = 0, slow = 0; for (int f = 0; ; f++) {
            memset(&in, 0, sizeof in); vec3 at = pl.pos; bot(f); if (act == 13 && f % 2) in.fire = false; game_update(1/20.f); pl.pos = at; pl.vel = V3(0, 0, 0); rt += .05f; snd_update(); if (f % 40 == 0) { gfx_begin(); gfx_camera(); gfx_end(); }
            if (gm.inter_t > 0 && gm.inter_t < 8.9f) gm.inter_t = .01f; if (gm.round != r0) { debugf("SIM round %d took %.0fs kills=%d pts=%d mag=%d\n", r0, rt, pl.kills, pl.points, wp.slot[wp.cur].reserve); r0 = gm.round; rt = 0; slow = 0; }
            if (rt > 150+slow) { slow += 60; debugf("SIM SLOW round %d at %.0fs left=%d\n", gm.round, rt, gm.left); for (int i = 0; i < MAXZ; i++) if (zs[i].state != ZS_FREE && zs[i].state != ZS_DIE) debugf("   z%d st=%d cell=%s node=%d fd=%d pos=%.2f,%.2f,%.2f win=%d dir=%d sp=%.1f\n", i, zs[i].state, CELL[zs[i].cell].name, zs[i].node, flow_dist(zs[i].node), zs[i].pos.x, zs[i].pos.y, zs[i].pos.z, zs[i].win, zs[i].direct, zs[i].speed); }
        }
    }
    if (!strcmp(mode, "loop")) for (int n = 1; ; n++) {     // title, start, a few frames, quit, over and over
        for (int k = 0; k < 2; k++) { snd_stop_all(); if (!k) game_start(); snd_music(k ? MUS_MENU : MUS_AMB); diag_reset(); for (int f = 0, m = 2+rand() % 7; f < m; f++) { gfx_begin(); float dt = frame_dt(); input_update(dt); if (f == 1) for (int i = 0; i < 6; i++) snd_play(S_GUN0+rand() % 40, .8f); game_update(dt); snd_update(); game_draw(); gfx_end(); } }
        if (n % 50 == 0) { heap_stats_t h; sys_get_heap_stats(&h); debugf("LOOP %d heap=%d\n", n, h.used); }
    }
    diag_reset(); frame_dt(); float t = 0; int f = 0; uint32_t t0 = TICKS_READ();
    for (;;) {
        gfx_begin(); prof_t = TICKS_READ(); float dt = frame_dt(); t += dt; input_update(dt); f++;
        if (act == 1) in.aim = true; if (act == 2) in.fire = in.fire_p = fmodf(t, .5f) < .3f; if (act == 3) { in.aim = true; in.fire = in.fire_p = fmodf(t, .5f) < .3f; } if (act == 4 && t > 1 && wp.state == WS_READY) { wp.slot[wp.cur].mag = 1; in.reload_p = true; } if (act == 5) { in.use = true; in.use_p = fmodf(t, 1) < .05f; } if (act == 7) in.nade_p = fmodf(t, 2) < .05f; if (act == 6 && f % 40 == 0) in.melee_p = true;
        if (act == 10) { in.my = 1; in.lx = .3f*sinf(t); in.jump_p = f % 90 == 0; } if (act == 11 && f == 30) player_hurt(1000, V3(0, 0, 0));
        if (act == 12) bot(f); if ((fl & 1024) && f == 60) ((void (*)(void))0)();
        if (fl & 512) { if (f == 2) rdpq_debug_log(true); if (f == 3) rdpq_debug_log(false); }
        game_update(dt); PROF(PR_SIM); snd_update(); PROF(PR_SND); game_draw(); gfx_end();
        if (fl & 2048) { static int was; int b = pl.sprint | !pl.ground << 1 | (pl.slide_t > 0) << 2 | pl.crouch << 3 | (wp.state == WS_MELEE) << 4 | (wp.state == WS_THROW) << 5 | (wp.state == WS_LOWER) << 6 | (wp.state == WS_RELOAD) << 7 | in.start_p << 8 | in.coast << 9 | in.fire << 10 | in.use_p << 11 | in.swap_p << 12 | in.aim << 13; if (b != was) debugf("P %.2f%s%s%s%s%s%s%s%s%s%s%s%s%s%s  v=%.1f x=%.1f\n", t, b & 1 ? " sprint" : "", b & 2 ? " air" : "", b & 4 ? " slide" : "", b & 8 ? " crouch" : "", b & 16 ? " knife" : "", b & 32 ? " grenade" : "", b & 64 ? " swap" : "", b & 128 ? " reload" : "", b & 256 ? " PAUSE" : "", b & 512 ? " coast" : "", b & 1024 ? " fire" : "", b & 2048 ? " USE" : "", b & 4096 ? " SWAP" : "", b & 8192 ? " aim" : "", sqrtf(pl.vel.x*pl.vel.x+pl.vel.z*pl.vel.z), pl.pos.x); was = b; }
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
