// Runs the game's own physics and drivers on a PC, thousands of times faster than the emulator.
// cc -O2 -ffast-math -Itools/host -Ibuild/gen -Isrc tools/sim.c src/phys.c src/road.c src/ai.c src/specs.c -lm -o build/sim
// build/sim laps            every car alone on every track: lap time, top speed, offs, wall hits
// build/sim race T CAR SKILL   a six car race on track T
#include "game.h"
Racer rc[MAXRACE]; int nrc, race_ms;
static const char *F[] = {"hartfield", "pineridge", "solara", "neonbay", "louise", "seattle", "sauble"}; static const int TH[] = {0, 1, 2, 3, 1, 4, 0};
static TrackInfo inf;
static uint32_t s4(const void *p) { const uint8_t *b = p; return b[0]<<24 | b[1]<<16 | b[2]<<8 | b[3]; }
static uint16_t s2(const void *p) { const uint8_t *b = p; return b[0]<<8 | b[1]; }
static float sf(const void *p) { union { uint32_t i; float f; } u = { s4(p) }; return u.f; }
static void load(int id) {
    char b[80]; sprintf(b, "build/gen/trk/%s.trk", F[id]); FILE *f = fopen(b, "rb"); static uint8_t d[2<<20]; if (fread(d, 1, sizeof d, f) < 100) exit(1); fclose(f);
    trk.ns = s2(d+4); trk.ds = sf(d+8); trk.len = sf(d+12); const uint8_t *q = d+s4(d+16); free(trk.s); trk.s = calloc(trk.ns, sizeof(Sample)); inf.theme = TH[id]; trk.inf = &inf;
    for (int i = 0; i < trk.ns; i++, q += 32) { Sample *s = &trk.s[i]; s->x = sf(q); s->y = sf(q+4); s->z = sf(q+8); s->rx = s2(q+12); s->rz = s2(q+14); s->bank = s2(q+16); s->w = q[18]; s->light = q[19]; s->wl = s2(q+20); s->wr = s2(q+22); s->o = s2(q+24); s->k = s2(q+26); s->flags = s2(q+28); }
}
static void put(int i, int car, float s, float d, float skill, Tune t) { Racer *r = &rc[i]; free(r->prof); memset(r, 0, sizeof *r); r->car = car; phys_init(&r->p, car, t, s, d); r->lap = -1; r->ai = true; r->prog = r->p.tp.s-trk.len; build_profile(r, skill); }
typedef struct { float top, off, latmax, spin; int hits; } St; static St st[MAXRACE];
static void step(float dt) {
    Ctrl c[MAXRACE]; for (int i = 0; i < nrc; i++) ai_drive(&rc[i], &c[i], dt);
    for (int k = 0; k < 2; k++) for (int i = 0; i < nrc; i++) { phys_step(&rc[i].p, &c[i], 1/60.f); }
    for (int k = 0; k < 2; k++) for (int i = 0; i < nrc; i++) for (int j = i+1; j < nrc; j++) phys_collide(&rc[i].p, &rc[j].p);
    race_ms += 33;
    for (int i = 0; i < nrc; i++) { Racer *r = &rc[i]; Phys *p = &r->p; float np = r->lap*trk.len+p->tp.s, j = np-r->prog; if (j < -trk.len*.5f) { r->lap++; if (r->lap > 0) { r->last = race_ms-r->lap_start; if (!r->best || r->last < r->best) r->best = r->last; } r->lap_start = race_ms; } else if (j > trk.len*.5f) r->lap--; r->prog = r->lap*trk.len+p->tp.s;
        St *s = &st[i]; s->top = fmaxf(s->top, p->u*3.6f); if (p->offroad) s->off += dt; s->latmax = fmaxf(s->latmax, fabsf(p->ay)); if (fabsf(p->v) > 5) s->spin += dt; if (p->hit > 1.5f) s->hits++; p->hit = 0; }
}
// sim feel: launch, braking and clumsy full-stick inputs on a flat skid pad
static void feel(void) {
    load(0); for (int i = 0; i < trk.ns; i++) { Sample *q = &trk.s[i]; q->w = 250; q->wl = q->wr = 32000; q->bank = 0; q->y = 0; q->flags = 0; }
    printf("car      0-100  0-200  stop100  | full stick at 80/140 km/h: g, slip deg, aids off | lift mid-corner slip | handbrake slip -> recovered\n");
    for (int c = 0; c < NCARS; c++) {
        Phys p; Ctrl k = {0}; phys_init(&p, c, (Tune){0}, 10, 0); float t = 0, t1 = 0, t2 = 0; k.throttle = 1; while (t < 60 && p.u < 55.55f) { phys_step(&p, &k, STEP); t += STEP; if (!t1 && p.u > 27.78f) t1 = t; } t2 = t;
        phys_init(&p, c, (Tune){0}, 10, 0); p.vx = 27.78f*sinf(p.yaw); p.vz = 27.78f*cosf(p.yaw); for (int i = 0; i < 4; i++) p.w[i] = 27.78f/p.g->tyre; p.gear = 3; k = (Ctrl){.brake = 1}; float d = 0; do { phys_step(&p, &k, STEP); d += p.u*STEP; } while (p.u > .5f && d < 200);
        printf("%-7s %5.1f %6.1f %6.1f m  |", CARS[c].id, t1, t2, d);
        for (int m = 0; m < 6; m++) { float v = m == 0 || m == 2 ? 22 : 39; phys_init(&p, c, (Tune){0}, 10, 0); p.autobox = true; p.vx = v*sinf(p.yaw); p.vz = v*cosf(p.yaw); p.gear = 3; for (int i = 0; i < 4; i++) p.w[i] = v/p.g->tyre; if (m == 2 || m == 3) p.abs = p.tcs = p.assist = false;
            float g = 0, sl = 0; for (int i = 0; i < 360; i++) { k = (Ctrl){.steer = 1, .throttle = .8f}; if (m == 4 && i > 120) { k.throttle = 0; k.brake = i < 200 ? .5f : 0; } if (m == 5) { k.handbrake = i > 60 && i < 110; if (i > 110) { k.steer = -p.v/fmaxf(p.u, 1)*2; } } phys_step(&p, &k, STEP); if (i > 60) g = fmaxf(g, fabsf(p.ay)/9.81f); sl = fmaxf(sl, fabsf(atan2f(p.v, p.u))*57.3f); }
            if (m < 4) printf(" %.2f %4.0f%s", g, sl, m == 1 ? " /" : m == 3 ? " |" : ","); else printf(" %4.0f %s", sl, m == 4 ? "|" : fabsf(p.v) < 3 ? "ok" : "SPUN"); }
        printf("\n");
    }
}
// sim fuzz: a maniac at the wheel, in every car on every track. Nothing may leave the sane range: the sound mixer stops the game if
// asked for a pitch over its limit, and a number that is not one spreads to the matrices.
static bool bad(float f) { union { float f; uint32_t i; } u = { f }; return (u.i>>23 & 255) > 127+24; }
static int fuzz(int secs) {
    int fails = 0; float top = 0;
    for (int t = 0; t < NTRACKS; t++) { load(t); for (int c = 0; c < NCARS; c++) for (int m = 0; m < 4; m++) {
        Phys p; Ctrl k = {0}; srand(t*100+c*10+m); phys_init(&p, c, (Tune){m, m, m, m}, 50, 0); p.autobox = m != 1; p.assist = m != 2; p.tcs = p.abs = m < 2; float left = 0, hi = 0, hg = 0, hu = 0, away = 0;
        for (int i = 0; i < secs*120; i++) {
            if ((left -= STEP) < 0) { left = .1f+frandf()*2.5f; int r = rand() % 10; k.throttle = r < 7; k.brake = r == 7 || r == 8 || r == 3; k.handbrake = rand() % 6 == 0; k.steer = rand() % 3 ? frandf()*2-1 : rand() % 2 ? 1 : -1; if (rand() % 3 == 0) k.steer = 0; }
            k.shift = p.autobox ? 0 : rand() % 90 == 0 ? rand() % 2*2-1 : 0;
            if (i % (120*12) == 0) { float V = 20+frandf()*50, h = p.yaw = frandf()*6.28f-3.14f; h = atan2f(p.sf.fx, p.sf.fz); p.vx = V*sinf(h); p.vz = V*cosf(h); p.r = (frandf()-.5f)*4; p.gear = 2+rand() % 4; for (int q = 0; q < 4; q++) p.w[q] = V/p.g->tyre; }      // a spin at racing speed
            phys_step(&p, &k, STEP); phys_pose(&p); if (p.rpm > hi) { hi = p.rpm; hg = p.gear; hu = p.u; }
            if (fabsf(p.tp.d) > away) away = fabsf(p.tp.d);
            if (bad(p.x) || bad(p.z) || bad(p.rpm) || bad(p.yaw) || bad(p.pitch) || bad(p.roll) || bad(p.pose.pos.y) || bad(p.pose.skid) || bad(p.w[0]) || bad(p.w[3]) || p.rpm > 1.35f*p.sp->redline) { if (fails++ < 12) printf("%s %s %d: after %.0f s rpm %.0f (redline %.0f) gear %d u %.1f v %.1f x %.1f d %.1f\n", F[t], CARS[c].id, m, i*STEP, p.rpm, p.sp->redline, p.gear, p.u, p.v, p.x, p.tp.d); break; }
        }
        top = fmaxf(top, hi/p.sp->redline); if (!t && m < 2) printf("%-8s redline %5.0f top revs %5.0f in gear %.0f at %.0f m/s\n", CARS[c].id, p.sp->redline, hi, hg, hu); } }
    printf("fuzz: %d runs out of range, highest revs %.2f of the redline\n", fails, top); return fails > 0;
}
int main(int n, char **a) {
    if (n > 1 && !strcmp(a[1], "fuzz")) return fuzz(n > 2 ? atoi(a[2]) : 600);
    if (n > 1 && !strcmp(a[1], "feel")) { feel(); return 0; }
    if (n > 1 && !strcmp(a[1], "race")) {
        int car = atoi(a[3]); load(atoi(a[2])); nrc = 6; race_ms = 0; for (int i = 0; i < 6; i++) put(i, (car+i) % NCARS, -12-(i ? i-1 : 5)*8.5f, (i ? i-1 : 5) & 1 ? 2.3f : -2.3f, atof(a[4])*(1-.012f*i), (Tune){0});
        while (race_ms < 60000*6) { step(1/30.f); bool all = true; for (int i = 0; i < 6; i++) all &= rc[i].lap >= 3; if (all) break; }
        for (int i = 0; i < 6; i++) printf("%-7s lap %d prog %6.0f best %.2f top %.0f off %.1fs slide %.1fs hits %d\n", CARS[rc[i].car].id, rc[i].lap, rc[i].prog, rc[i].best/1000.f, st[i].top, st[i].off, st[i].spin, st[i].hits);
        return 0;
    }
    for (int t = 0; t < NTRACKS; t++) { load(t); printf("%s\n", F[t]); for (int c = 0; c < NCARS; c++) for (int m = 0; m < 1+(c == 5); m++) { nrc = 1; race_ms = 0; memset(st, 0, sizeof st); put(0, c, -90, 0, .92f, m ? (Tune){3, 3, 3, 3} : (Tune){0}); while (rc[0].lap < 2 && race_ms < 400000) step(1/30.f); printf("  %-7s%s best %6.2f top %3.0f lat %.1f off %.1fs slide %.1fs hits %d %s\n", CARS[c].id, m ? "+" : " ", rc[0].best/1000.f, st[0].top, st[0].latmax, st[0].off, st[0].spin, st[0].hits, rc[0].lap < 2 ? "DNF" : ""); } }
}
