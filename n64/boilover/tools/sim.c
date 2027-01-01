// Plays the kitchens on the PC.   sim [level|-1] [chefs|0] [rounds] [verbose]
#include "../src/sim.h"
#include <stdio.h>
#include <stdlib.h>
int main(int n, char **v) {
    int L = n > 1 ? atoi(v[1]) : -1, C = n > 2 ? atoi(v[2]) : 0, R = n > 3 ? atoi(v[3]) : 6, V = n > 4 ? atoi(v[4]) : 0; float skill = n > 5 ? atof(v[5]) : .6f;
    for (int l = 0; l < 15; l++) { if (L >= 0 && l != L) continue; const LevelDef *d = LV(l); printf("%-17s", d->name);
        for (int c = 1; c <= 4; c++) { if (C && c != C) continue; int nc = c < 2 ? 2 : c; if (d->versus && (nc & 1)) continue; if (c == 1) continue; float sc = 0, sv = 0, lo = 0, fa = 0, fi = 0, tr = 0; int mn = 9999, mx = 0, types[40] = {0};
            for (int r = 0; r < R; r++) { sim_start(d, nc, r+1); Input in[4]; int f = 0; while (w.left > 0) { for (int i = 0; i < nc; i++) bot_think(i, &in[i], skill); sim_step(in); f++; for (int e = 0; e < w.nev; e++) { int t = w.ev[e].type; if (t < 40) types[t]++; if (t == EV_FALL || t == EV_HIT) fa++; if (t == EV_FIRE) fi++; }
                if (V > 1 && f % 60 == 0) { printf("\nt%3d score %d ord", f/60, w.tm[0].score); for (int i = 0; i < w.tm[0].n; i++) printf(" %d(%.0f)", w.tm[0].ord[i].dish, w.tm[0].ord[i].t); for (int i = 0; i < nc; i++) printf(" | %d@%.1f,%.1f h%d/%d/%x%s tgt%d act%d", i, w.ch[i].x, w.ch[i].z, w.ch[i].hold.kind, w.ch[i].hold.ing, w.ch[i].hold.comps, w.ch[i].dead > 0 ? " DEAD" : "", w.ch[i].tgt, w.ch[i].act); printf(" || "); for (int i = 0; i < w.nst; i++) if (w.st[i].it.kind) printf("%d,%d:%d/%d n%d%s%s%s %x t%.0f ", w.st[i].cx, w.st[i].cz, w.st[i].it.kind, w.st[i].it.ing, w.st[i].it.n, w.st[i].it.chopped ? "c" : "", w.st[i].it.dirty ? "d" : "", w.st[i].it.burnt ? "BURNT" : "", w.st[i].it.comps, w.st[i].it.t); } }
                for (int k = 0; k < w.nteam; k++) { sc += w.tm[k].score; sv += w.tm[k].served; lo += w.tm[k].lost; if (w.tm[k].score < mn) mn = w.tm[k].score; if (w.tm[k].score > mx) mx = w.tm[k].score; } }
            float q = R*w.nteam; printf(" | %d: %4.0f (%d-%d) ok%4.1f lost%4.1f ko%4.1f fire%3.1f", nc, sc/q, mn, mx, sv/q, lo/q, fa/R, fi/R); (void)tr; if (V == 1) { printf(" ev:"); for (int i = 0; i < 40; i++) printf(" %d", types[i]/R); } }
        printf("\n"); }
}
