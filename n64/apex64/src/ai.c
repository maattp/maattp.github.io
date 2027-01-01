// Rival drivers: a speed profile for the racing line, pure-pursuit steering and overtaking.
#include "game.h"

void build_profile(Racer *r, float skill) {
    int n = trk.ns; if (!r->prof) r->prof = malloc(n*2);
    float g = r->p.grip*9.81f*skill, dk = r->p.grip*.6f*r->p.down/r->p.mass; float *v = malloc(n*sizeof(float));
    for (int i = 0; i < n; i++) { float k = fabsf(trk.s[i].k)*1e-5f; k = fmaxf(k-dk*.8f, 1.0f/1100); v[i] = fminf(sqrtf(g/k), 92); }
    float ab = g*.78f; for (int q = 2*n; q > 0; q--) { int i = q % n, j = (i+1) % n; v[i] = fminf(v[i], sqrtf(v[j]*v[j]+2*(ab+v[j]*v[j]*.0004f)*trk.ds)); }
    for (int i = 0; i < n; i++) r->prof[i] = v[i]*100;
    free(v);
}

float line_at(float s) { while (s >= trk.len) s -= trk.len; while (s < 0) s += trk.len; float q = s/trk.ds; int i = (int)q % trk.ns; float t = q-(int)q; return lerpf(trk.s[i].o, trk.s[(i+1) % trk.ns].o, t)*.01f; }

void ai_drive(Racer *r, Ctrl *c, float dt) {
    Phys *p = &r->p; float V = fmaxf(p->u, 0), want = 0; float slow = 1e9f; bool block = false;
    for (int j = 0; j < nrc; j++) if (&rc[j] != r) {                 // look for cars ahead and alongside
        Phys *q = &rc[j].p; float ds = q->tp.s-p->tp.s; if (ds > trk.len/2) ds -= trk.len; if (ds < -trk.len/2) ds += trk.len;
        float dd = q->tp.d-p->tp.d, gap = 6+fmaxf(0, V-q->u)*1.3f+V*.18f;
        if (ds > 1 && ds < gap && fabsf(dd) < 2.5f) {
            float room = trk.s[p->tp.i].w*.1f-1.1f, side = dd > 0 ? -1 : 1; if (q->tp.d*side > room-2.0f) side = -side;
            want = q->tp.d+side*2.5f-line_at(p->tp.s+8); block = true;
            if (ds < 7.5f && fabsf(dd) < 1.75f) slow = fminf(slow, q->u+(ds-5.6f)*1.6f);
        } else if (fabsf(ds) < 5.2f && fabsf(dd) < 2.9f && !block) want = p->tp.d-(dd > 0 ? 1 : -1)*(2.9f-fabsf(dd))-line_at(p->tp.s+8);
    }
    r->off += CLAMPF(want-r->off, -dt*2.4f, dt*2.4f);
    float la = 5.5f+V*.34f, s = p->tp.s+la, lim; int i = (int)(s/trk.ds) % trk.ns; lim = trk.s[i].w*.1f-1.0f;
    if (race_ms < 3500 && r->lap < 0) r->off = p->tp.d-line_at(p->tp.s);          // hold the grid lane off the line
    float d = CLAMPF(line_at(s)+r->off, -lim, lim); vec3 t; track_point(s, d, 0, &t, NULL);
    float a = wrapa(fm_atan2f(t.x-p->x, t.z-p->z)-p->yaw), L = p->g->wb;
    float st = fm_atan2f(2*L*fm_sinf(a), la), geo = V > 4 ? L*p->grip*10.3f/(V*V) : 1, mx = fminf(.60f, geo+STEER_OVER);
    c->steer = CLAMPF(st*1.18f/mx, -1, 1);
    float vt = 1e9f; for (int k = 0; k <= 3; k++) { int q = (p->tp.i+k*2) % trk.ns; vt = fminf(vt, r->prof[q]*.01f+k*.6f); }
    if (p->offroad) vt = fminf(vt, 24); vt = fminf(vt, slow); if (fabsf(r->off) > .8f) vt *= .985f;
    if (fabsf(a) > .9f) vt = fminf(vt, 9);
    float e = vt-V; c->throttle = e > 0 ? fminf(1, e*.6f+.25f) : 0; c->brake = e < -.6f ? fminf(1, -e*.22f) : 0; c->handbrake = false; c->shift = 0;
    if (V < 1.5f && race_ms > 3000) { r->stuck += dt; if (r->stuck > 3) { float s0 = p->tp.s; Tune tn = p->tune; bool ab = p->autobox; phys_init(p, r->car, tn, s0+2, line_at(s0)); p->vx = 8*p->sf.fx; p->vz = 8*p->sf.fz; for (int k = 0; k < 4; k++) p->w[k] = 8/p->g->tyre; p->autobox = ab; r->stuck = 0; } } else r->stuck = 0;
}
