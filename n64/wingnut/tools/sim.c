// PC tools: the game's own simulation without a screen. tools/sim.sh map|check|race|battle|soak
#include <stdio.h>
#include <stdlib.h>
#include "../src/core.h"
static void grid(Entry *e, int n, int hum) { for (int i = 0; i < n; i++) e[i] = (Entry){ i, rnd()*NBODY, i < hum }; }
int main(int c, char **v) {
    const char *m = c > 1 ? v[1] : "race"; int lo = c > 2 ? atoi(v[2]) : 0, hi = c > 2 ? lo+1 : NTRK; Entry e[8];
    if (!strcmp(m, "map")) { for (int t = lo; t < hi; t++) { track_build(t); for (int r = 0; r < T.nrib; r++) for (int i = 0; i <= T.r[r].n; i++) { Smp *s = &T.r[r].s[i]; printf("S %d %d %f %f %f %f %f %d %f %f\n", t, r, s->p.x, s->p.z, s->p.y, s->hw+s->sl, s->hw+s->sr, s->fl, s->r.x, s->r.z); } for (int i = 0; i < T.nobj; i++) printf("O %d %d %f %f\n", t, T.o[i].kind, T.o[i].p.x, T.o[i].p.z); } return 0; }
    if (!strcmp(m, "check")) {
        for (int t = lo; t < hi; t++) {
            track_build(t); float worst = 1e9f, steep = 0; int at = 0, bad = 0;
            for (int r = 0; r < T.nrib; r++) { Rib *R_ = &T.r[r]; for (int i = 1; i < R_->n; i++) {
                Smp *a = &R_->s[i-1], *b = &R_->s[i+1], *s = &R_->s[i]; float k = acosf(clampf(dot(a->t, b->t), -1, 1))/(b->s-a->s); float in = dot(sub(b->t, a->t), s->r) > 0 ? s->hw+s->sr : s->hw+s->sl; if (k > 1e-3f && 1/k-in < worst) { worst = 1/k-in; at = r*1000+i; } if (!(s->fl & F_MAG)) steep = fmaxf(steep, fabsf(s->t.y)); } }
            for (int r = 0; r < T.nrib; r++) for (int q = r; q < T.nrib; q++) for (int i = 0; i < T.r[r].n; i++) for (int j = q == r ? i+8 : 0; j < T.r[q].n; j++) {        // pieces too close to one another
                Smp *a = &T.r[r].s[i], *b = &T.r[q].s[j]; if (q == r && T.r[r].loop && T.r[r].n-j+i < 8) continue; if (r != q) { float s = mixf(T.r[q].a, T.r[q].b, b->s/T.r[q].len); if (r == 0 && (b->s < 45 || b->s > T.r[q].len-45) && fabsf(s-a->s) < 90) continue; }
                float dx = a->p.x-b->p.x, dz = a->p.z-b->p.z, d = sqrtf(dx*dx+dz*dz), dy = fabsf(a->p.y-b->p.y), need = a->hw+b->hw+fmaxf(a->sl, a->sr)+fmaxf(b->sl, b->sr); if (d < need+1 && dy < 7) { if (!bad++) printf("  close: rib %d %d and rib %d %d: %.1f m of %.1f, height %.1f\n", r, i, q, j, d, need, dy); } }
            printf("%-18s length %.0f  side", TRACKS[t].name, T.r[0].len); for (int r = 1; r < T.nrib; r++) { float b = T.r[r].b-T.r[r].a; printf(" %.0f for %.0f", T.r[r].len, b); V3 p = T.r[r].s[0].p, z = T.r[r].s[T.r[r].n].p; printf(" (joins %.1f %.1f)", len(sub(p, rib_at(0, T.r[r].a, 0, 0))), len(sub(z, rib_at(0, T.r[r].b, 0, 0)))); }
            printf("  tightest inner edge %.1f at %d  steepest %.2f  close pairs %d  objects %d\n", worst, at, steep, bad, T.nobj);
        } return 0;
    }
    if (!strcmp(m, "cuts")) {          // one kart alone, by the road and by the short cut: seconds from 40 m before the fork to 20 m after the two meet again
        for (int t = lo; t < hi; t++) for (int cls = 0; cls < 3; cls++) for (int r = 1; r < TRACKS[t].nbr+1; r++) { float tm[2] = {0}; int wall[2] = {0}, fall[2] = {0}, out[2] = {0};
            for (int w = 0; w < 2; w++) for (int s = 0; s < 6; s++) { rng = s+3; e[0] = (Entry){ 0, 0, false }; race_init(M_RACE, t, 9, cls, e, 1, s+1); R.count = 0; Kart *k = &K[0]; const Rib *b = &T.r[r]; k->skill = .9f; pos_init(&k->g, 0, b->a-40); k->p = k->g.c; k->f = k->g.f; k->up = k->g.n; k->v = mul(k->f, CLASS_V[cls]); k->last = k->g.s; bool side = false; int n = 0;
                for (; n < 60*60; n++) { k->want = w ? r : 0; k->item[0] = k->item[1] = 0; race_step(NULL); side |= k->g.rib == r; wall[w] += !!(k->ev & EV_WALL); fall[w] += !!(k->ev & EV_FALL); if (!k->g.rib && k->g.s > b->b+20) break; } tm[w] += n/60.f/6; out[w] += side != w; }
            printf("%-17s cls %d road %.1f s, short cut %.1f s: %+.1f   walls %d/%d falls %d/%d missed %d/%d\n", TRACKS[t].name, cls, tm[0], tm[1], tm[1]-tm[0], wall[0], wall[1], fall[0], fall[1], out[0], out[1]); }
        return 0;
    }
    if (!strcmp(m, "glide")) {         // where karts fly over the gaps: height above the line, and how far off it
        for (int t = lo; t < hi; t++) { static float h[MAXS], lt[MAXS], h2[MAXS]; static int n[MAXS]; memset(h, 0, sizeof h); memset(n, 0, sizeof n); memset(lt, 0, sizeof lt); memset(h2, 0, sizeof h2); for (int cls = 0; cls < 3; cls++) { rng = 5; grid(e, 8, 0); race_init(M_RACE, t, 2, cls, e, 8, 7); while (!R.over && R.steps < 60*300) { race_step(NULL); for (int i = 0; i < nk; i++) if (K[i].glide && !K[i].g.rib) { int q = K[i].g.idx; h[q] += K[i].g.h; h2[q] += K[i].g.h*K[i].g.h; lt[q] += fabsf(K[i].g.lat); n[q]++; } } }
            printf("%s\n", TRACKS[t].name); for (int i = 0; i < T.r[0].n; i++) if (n[i] > 20 && i % 4 == 0) { const Smp *a = &T.r[0].s[i]; float m = h[i]/n[i]; printf("  %3d %s h %.1f +- %.1f  off %.1f  bend %.2f\n", i, a->fl & F_GAP ? "gap" : "road", m, sqrtf(fmaxf(0, h2[i]/n[i]-m*m)), lt[i]/n[i], atan2f(dot(T.r[0].s[(i+10) % T.r[0].n].t, a->r), dot(T.r[0].s[(i+10) % T.r[0].n].t, a->t))); } }
        return 0;
    }
    int fails = 0, runs = c > 3 ? atoi(v[3]) : 3;
    if (!strcmp(m, "battle")) { for (int t = 0; t < NARENA; t++) for (int s = 0; s < runs; s++) { rng = s+9; grid(e, 8, 0); race_init(M_BATTLE, t, 0, 1, e, 8, s+1); int hits = 0, boxes = 0, still = 0; static int where[NODES]; memset(where, 0, sizeof where); while (!R.over) { race_step(NULL); for (int i = 0; i < nk; i++) { hits += !!(K[i].ev & EV_HIT); boxes += !!(K[i].ev & EV_BOX); if (len(K[i].v) < 1 && !K[i].out) { still++; where[K[i].g.idx]++; } if (!(fabsf(K[i].p.x) < TILE*GRID/2+2 && fabsf(K[i].p.z) < TILE*GRID/2+2)) { printf("OUT %d at %f %f %f\n", i, K[i].p.x, K[i].p.y, K[i].p.z); fails++; return 1; } } } int al = 0; for (int i = 0; i < nk; i++) al += !K[i].out; printf("%-14s %.0f s, %d left, %d hits, %d boxes, standing still %.1f%%\n", ARENAS[t].name, R.clock, al, hits, boxes, still*100.f/(R.steps*8)); if (c > 4) for (int i = 0; i < 256; i++) printf("%5d%s", where[i], i % 16 == 15 ? "\n" : ""); } return fails; }
    for (int t = lo; t < hi; t++) for (int s = 0; s < runs; s++) {
        int cls = s % 3; rng = s*77+5; grid(e, 8, 0); race_init(M_RACE, t, 3, cls, e, 8, s*31+t+1); int ev[26] = {0}, hit = 0; float maxh = 0; int fallat[12] = {0}, nf = 0; int inb = 0; int *hist = calloc(MAXS, sizeof(int)), *whist = calloc(MAXS, sizeof(int));
        while (!R.over && R.steps < 60*400) { race_step(NULL); for (int i = 0; i < nk; i++) { for (int b = 0; b < 26; b++) if (K[i].ev>>b & 1) ev[b]++; if (K[i].ev & EV_FALL) hist[K[i].g.idx]++; if (K[i].ev & EV_WALL && !K[i].g.rib) whist[K[i].g.idx/8]++; inb += K[i].g.rib > 0; maxh = fmaxf(maxh, K[i].g.h); if (!isfinite(K[i].p.x)) { printf("NAN\n"); return 1; } } }
        (void)hit; (void)fallat; (void)nf; float f = 0, l = 0, best = 1e9; int dn = 0; for (int i = 0; i < nk; i++) { dn += K[i].done; if (K[i].rank == 1) f = K[i].fin; l = fmaxf(l, K[i].done ? K[i].fin : 999); best = fminf(best, K[i].best ? K[i].best : 999); }
        printf("%-17s cls %d %s first %.1f last %.1f best lap %.1f | falls %d walls %d hits %d glides %d tricks %d turbos %d nuts %d boxes %d side %.0f%% high %.0f", TRACKS[t].name, cls, dn == 8 ? "ok" : "DNF", f, l, best, ev[12], ev[4], ev[8], ev[7], ev[6], ev[1], ev[9], ev[10], inb*100.f/(R.steps*8), maxh);
        int mx = 0, mw = 0; for (int i = 0; i < MAXS; i++) { if (hist[i] > hist[mx]) mx = i; if (whist[i] > whist[mw]) mw = i; } printf(" | most falls %d at %d, walls %d at %d\n", hist[mx], mx, whist[mw], mw*8); if (dn < 8) { fails++; for (int i = 0; i < nk; i++) if (!K[i].done) printf("   kart %d rib %d idx %d lat %.1f h %.1f v %.1f lap %d stuck\n", i, K[i].g.rib, K[i].g.idx, K[i].g.lat, K[i].g.h, len(K[i].v), K[i].lap); } free(hist); free(whist);
    }
    printf("%d failed\n", fails); return fails > 0;
}
