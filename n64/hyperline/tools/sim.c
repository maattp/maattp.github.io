// PC side of the game: checks every track, tunes the racing lines, draws maps. See tools/sim.sh.
#include <stdio.h>
#include <stdlib.h>
#include "../src/core.h"
#ifndef NOLINES
#include "../src/lines.c"
#else
const Line LINES[NTRK]; const uint16_t AUTHOR_CS[NTRK];
#endif
static float run(const Line *l, int verbose, float *split) {
    Car c; car_reset(&c); float last = 0, stuck = 0, top = 0, air = 0; int walls = 0, grass = 0;
    for (int i = 0; i < 60*75; i++) {
        Input in = car_auto(&c, l); int ev = car_step(&c, &in); float u = len(c.v); if (u > top) top = u; if (!c.gnd) air += DT; if (ev & EV_WALL) walls++; if (c.gnd && !c.road) grass++;
        if (ev & EV_CP && split) split[c.cp-1] = c.steps*DT;
        if (verbose > 1 && i % 12 == 0) printf("t%.1f idx%d s%.0f lat%.1f u%.0f gnd%d road%d y%.1f st%.2f b%d n.y%.2f fl%d\n", i*DT, c.idx, car_s(&c)-T.s[T.start].s, c.lat, u, c.gnd, c.road, c.p.y, c.steer, in.brake, c.n.y, T.s[c.idx].fl);
        if (ev & EV_FIN) { if (verbose) printf("%-13s %6.2f s  %4.0f m  avg %3.0f top %3.0f km/h  air %4.1f s  walls %d  samples %d\n", TRACKS[T.id].name, c.fin, T.len, T.len/c.fin*3.6f, top*3.6f, air, walls, T.n); return c.fin; }
        if (grass > 20) break;
        float s = car_s(&c); if (s > last+.2f) { last = s; stuck = 0; } else if ((stuck += DT) > 2.5f) break;
    }
    if (verbose) printf("%-13s FAIL at %.0f of %.0f m (cp %d/%d)\n", TRACKS[T.id].name, last-T.s[T.start].s, T.len, c.cp, T.ncp);
    return 1000-(last-T.s[T.start].s)*.1f;
}
static int check(void) {        // road too close to other road, or under the ground
    int bad = 0;
    for (int i = 0; i < T.n; i++) {
        const Smp *a = &T.s[i]; float lo = a->p.y-fabsf(a->r.y)*a->hw; if (lo < -.05f && !(a->fl & F_GAP)) { printf("  %s: underground %.1f at sample %d s%.0f\n", TRACKS[T.id].name, lo, i, a->s); bad++; i += 8; continue; }
        for (int j = i+1; j < T.n; j++) {
            const Smp *b = &T.s[j]; if (b->s-a->s < 45) continue; V3 d = sub(b->p, a->p); float h = sqrtf(d.x*d.x+d.z*d.z);
            if (h < a->hw+b->hw && fabsf(d.y) < 5.2f) { printf("  %s: road meets road, s%.0f and s%.0f (dy %.1f, %.1f apart)\n", TRACKS[T.id].name, a->s, b->s, d.y, h); bad++; i += 12; break; }
        }
    }
    return bad;
}
static float rnd(void) { return rand()/(float)RAND_MAX; }
int main(int n, char **v) {
    const char *m = v[1]; int only = n > 2 ? atoi(v[2]) : -1, bad = 0;
    if (!strcmp(m, "check")) for (int i = 0; i < NTRK; i++) { track_build(i); bad += check(); }
    if (!strcmp(m, "laps")) for (int i = 0; i < NTRK; i++) { track_build(i); if (run(&LINES[i], 1, 0) > 200) bad++; }
    if (!strcmp(m, "trace")) { track_build(only); run(&LINES[only], 2, 0); }
    if (!strcmp(m, "map")) for (int i = 0; i < NTRK; i++) { track_build(i); for (int k = 0; k < T.n; k++) printf("%d %f %f %f %d %f\n", i, T.s[k].p.x, T.s[k].p.y, T.s[k].p.z, T.s[k].fl, T.s[k].hw); }
    if (!strcmp(m, "opt")) {    // hill climbing over the racing line: prints one line of C per track
        int it = atoi(v[3]); track_build(only); Line best = {0}; srand(only+7); float bt = run(&best, 0, 0); int nc = T.len/CTL_M+3;
        for (int k = 0; k < it; k++) {
            Line t = best; int c = rnd()*nc, w = 1+rnd()*5; float d = (rnd()*2-1)*(k < it/2 ? 60 : 25); bool sp = rnd() < .4f; if (sp) d *= .6f;
            for (int j = c-w; j <= c+w; j++) if (j >= 0 && j < NCTL) { int8_t *q = sp ? &t.spd[j] : &t.off[j]; *q = clampf(*q+d*(1-abs(j-c)/(w+1.f)), sp ? -50 : -100, 100); }
            float x = run(&t, 0, 0); if (x <= bt) { bt = x; best = t; }
        }
        fprintf(stderr, "%-13s %.2f\n", TRACKS[only].name, bt);
        printf("%d\n{{", (int)ceilf(bt*100)); for (int i = 0; i < NCTL; i++) printf("%d,", best.off[i]); printf("},{"); for (int i = 0; i < NCTL; i++) printf("%d,", best.spd[i]); printf("}},\n");
        bad = bt > 200;
    }
    return bad > 0;
}
