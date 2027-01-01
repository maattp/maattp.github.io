// Tyre smoke, dust and skid marks.
#include "game.h"
#define NP 40
#define NS 160
static struct { vec3 p, v; float size, life, max; color_t c; } pt[NP]; static int pn;
static T3DVertPacked *sk; static int sn, scount; static struct { vec3 l, r; bool on; int a; } last[MAXRACE][4];

void fx_reset(void) {
    if (!sk) sk = malloc_uncached(sizeof(T3DVertPacked)*2*NS);
    memset(pt, 0, sizeof pt); memset(last, 0, sizeof last); sn = scount = 0;
}

void fx_smoke(vec3 p, vec3 v, float size, float life, color_t c) {
    int i = pn++ % NP; pt[i].p = p; pt[i].v = v; pt[i].size = size; pt[i].life = pt[i].max = life; pt[i].c = c;
}

void fx_update(float dt) {
    for (int i = 0; i < NP; i++) if (pt[i].life > 0) {
        pt[i].life -= dt; pt[i].size += dt*1.9f; for (int k = 0; k < 3; k++) { pt[i].p.v[k] += pt[i].v.v[k]*dt; pt[i].v.v[k] *= 1-dt*1.6f; } pt[i].p.y += dt*.5f;
    }
}

void fx_skid(int car, int w, vec3 p, vec3 side, float a) {
    if (a <= 0) { last[car][w].on = false; return; }
    vec3 l = {{p.x-side.x*.10f, p.y+.03f, p.z-side.z*.10f}}, r = {{p.x+side.x*.10f, p.y+.03f, p.z+side.z*.10f}}; int al = a*165;
    if (last[car][w].on) {
        float dx = l.x-last[car][w].l.x, dz = l.z-last[car][w].l.z, d = dx*dx+dz*dz;
        if (d < .55f) return;
        if (d < 30) {
            T3DVertPacked *v = sk+sn*2; uint32_t c0 = 0x14141600 | last[car][w].a, c1 = 0x14141600 | al;
            quad_vert(v, 0, last[car][w].l, 0, 0, c0); quad_vert(v, 1, last[car][w].r, 0, 0, c0); quad_vert(v, 2, l, 0, 0, c1); quad_vert(v, 3, r, 0, 0, c1);
            sn = (sn+1) % NS; if (scount < NS) scount++;
        }
    }
    last[car][w].l = l; last[car][w].r = r; last[car][w].a = al; last[car][w].on = true;
}

// expects the track matrix (scale .5) on the stack
void fx_draw(void) {
    gfx_cut();                // the run that holds the end of the picture and the start of the next one stays short
    if (scount) {
        rdpq_sync_pipe(); rdpq_mode_begin();
        rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_blender(RDPQ_BLENDER_MULTIPLY); rdpq_mode_fog(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE);
        rdpq_mode_zbuf(true, false); rdpq_mode_zmode(ZMODE_DECAL); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_end();
        t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT);
        for (int i = 0; i < scount; i += 16) {
            int n = scount-i < 16 ? scount-i : 16; int16_t *q = sk[i*2].posA; float dx = q[0]/32.f-cam.pos.x, dz = q[2]/32.f-cam.pos.z;
            if (dx*dx+dz*dz > 90*90) continue;
            t3d_vert_load(sk+i*2, 0, n*4); t3d_quad_draw_unindexed(0, n); t3d_tri_sync();
        }
        gfx_cut();
    }
    bool any = false;
    for (int i = 0; i < NP; i++) if (pt[i].life > 0) {
        if (!any) { bb_begin(spr_smoke, false); any = true; }
        color_t c = pt[i].c; float t = pt[i].life/pt[i].max; c.a = c.a*fminf(1, t*1.4f)*fminf(1, (1-t)*8+.2f)*CLAMPF((t3d_vec3_distance(&pt[i].p, &cam.pos)-1.2f)*.28f, 0, 1); bb_draw(pt[i].p, pt[i].size, c);
    }
    if (any) bb_end();
}
