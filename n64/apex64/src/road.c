// Where a point is on the circuit, and what the road is like there. No rendering, so tools/sim.c can use it too.
#include "game.h"
Track trk;

void track_locate(TPos *p, float x, float z, bool full) {
    int n = trk.ns, best = p->i; float bd = 1e18f;
    if (!full) {                                                  // walk downhill from the last place
        #define DD(i) (sqf(trk.s[i].x-x)+sqf(trk.s[i].z-z))
        bd = DD(best);
        for (int dir = 1; dir >= -1; dir -= 2) for (int k = 0; k < 8; k++) { int i = (best+dir+n) % n; float d = DD(i); if (d >= bd) break; bd = d; best = i; }
    } else for (int k = -n/2; k <= n/2; k++) {
        int i = (p->i+k+n*2) % n; float d = sqf(trk.s[i].x-x)+sqf(trk.s[i].z-z);
        if (d < bd) { bd = d; best = i; }
    }
    Sample *s = &trk.s[best]; float rx = s->rx/32767.f, rz = s->rz/32767.f, fx = rz, fz = -rx;
    float a = (x-s->x)*fx+(z-s->z)*fz;
    if (a < 0) { best = (best+n-1) % n; s = &trk.s[best]; }
    Sample *q = &trk.s[(best+1) % n]; float ex = q->x-s->x, ez = q->z-s->z, l2 = ex*ex+ez*ez;
    float t = CLAMPF(((x-s->x)*ex+(z-s->z)*ez)/l2, 0, 1);
    rx = lerpf(s->rx, q->rx, t)/32767.f; rz = lerpf(s->rz, q->rz, t)/32767.f;
    p->i = best; p->t = t; p->s = (best+t)*trk.ds; p->d = (x-s->x-ex*t)*rx+(z-s->z-ez*t)*rz;
}

void track_surf(const TPos *p, Surf *o) {
    Sample *a = &trk.s[p->i], *b = &trk.s[(p->i+1) % trk.ns]; float t = p->t;
    o->y = lerpf(a->y, b->y, t); o->bank = lerpf(a->bank, b->bank, t)/16384.f;
    o->rx = lerpf(a->rx, b->rx, t)/32767.f; o->rz = lerpf(a->rz, b->rz, t)/32767.f;
    o->fx = o->rz; o->fz = -o->rx;
    int pi = (p->i+trk.ns-1) % trk.ns, ni = (p->i+2) % trk.ns;
    o->slope = lerpf(b->y-trk.s[pi].y, trk.s[ni].y-a->y, t)/(2*trk.ds);
    o->w = a->w*.1f; o->wl = lerpf(a->wl, b->wl, t)*.01f; o->wr = lerpf(a->wr, b->wr, t)*.01f; o->light = lerpf(a->light, b->light, t)*(1/200.f);
    o->flags = a->flags;
}

float track_height(const Surf *s, float d) {
    float a = fabsf(d);
    return s->y+s->bank*CLAMPF(d, -s->w, s->w)-.035f*(a > s->w ? a-s->w : 0);
}

void track_point(float s, float d, float dy, vec3 *o, float *hd) {
    while (s < 0) s += trk.len; while (s >= trk.len) s -= trk.len;
    TPos p; float q = s/trk.ds; p.i = (int)q % trk.ns; p.t = q-(int)q; Surf f; track_surf(&p, &f);
    Sample *a = &trk.s[p.i], *b = &trk.s[(p.i+1) % trk.ns];
    o->x = lerpf(a->x, b->x, p.t)+f.rx*d; o->z = lerpf(a->z, b->z, p.t)+f.rz*d; o->y = track_height(&f, d)+dy;
    if (hd) *hd = fm_atan2f(f.fx, f.fz);
}
