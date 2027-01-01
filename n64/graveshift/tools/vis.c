// Works out which parts of the map can be seen from each half-metre square the player can stand in (run by mapgen.py on the PC).
// Looks in all six directions from every sample point with a small depth-buffered renderer. vis IN OUT
// After the bits for the parts come 16 bytes of sky: for each 22.5 degrees around, the lowest (high nibble) and highest (low nibble) five-degree step
// with sky in it, counted from 8 degrees below level. 0xF0 = no sky that way.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define N 256
typedef struct { float p[9]; int part, wall; } Tri;
typedef struct { float e[3]; int row; } Eye;
typedef struct { float x, y, z; } V;
static int clip(V *o, const V *i, int n, float a, float b, float c, float d) {
    int m = 0; for (int k = 0; k < n; k++) { V p = i[k], q = i[(k+1) % n]; float u = a*p.x+b*p.y+c*p.z+d, v = a*q.x+b*q.y+c*q.z+d; if (u >= 0) o[m++] = p; if ((u >= 0) != (v >= 0)) { float t = u/(u-v); o[m++] = (V){ p.x+(q.x-p.x)*t, p.y+(q.y-p.y)*t, p.z+(q.z-p.z)*t }; } } return m;
}
// Draws (test = 0) or asks whether any pixel is in front (test = 1). zb holds 1/distance, which is linear on the screen.
static int poly(float *zb, const V *v, int n, V nr, float d, int test) {
    float sx[12], sy[12], y0 = 1e9f, y1 = -1e9f; for (int i = 0; i < n; i++) { sx[i] = (v[i].x/v[i].z+1)*N/2; sy[i] = (v[i].y/v[i].z+1)*N/2; y0 = fminf(y0, sy[i]); y1 = fmaxf(y1, sy[i]); }
    int a = (int)ceilf(y0-.5f-test), b = (int)ceilf(y1-.5f+test); if (a < 0) a = 0; if (b > N) b = N; float gx = nr.x/d*2/N, gy = nr.y/d*2/N, g0 = (nr.z-nr.x-nr.y)/d;     // 1/z = (n . (x/z, y/z, 1))/d
    for (int y = a; y < b; y++) {
        float yc = y+.5f, l = 1e9f, r = -1e9f; if (test) { float m = fminf((y1-y0)*.02f, .2f); yc = yc < y0+m ? y0+m : yc > y1-m ? y1-m : yc; }       // even a sliver between two rows gets looked at
        for (int i = 0; i < n; i++) { int j = (i+1) % n; if ((sy[i] <= yc) == (sy[j] <= yc)) continue; float x = sx[i]+(yc-sy[i])*(sx[j]-sx[i])/(sy[j]-sy[i]); l = fminf(l, x); r = fmaxf(r, x); }
        int c = (int)ceilf(l-.5f-test), e = (int)ceilf(r-.5f+test); if (c < 0) c = 0; if (e > N) e = N; float *z = zb+y*N, w = g0+gy*yc+gx*.5f;
        if (test) { for (int x = c; x < e; x++) if ((w+gx*x)*1.012f+.0005f >= z[x]) return 1; } else for (int x = c; x < e; x++) { float q = w+gx*x; if (q > z[x]) z[x] = q; }
    }
    return 0;
}
// Each pixel takes the furthest depth within two pixels of it, so that slivers, and what a small step sideways would uncover, count as seen.
static void spread(float *z, float *t) {
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { float m = z[y*N+x]; for (int k = -2; k < 3; k++) { int a = x+k; a = a < 0 ? 0 : a >= N ? N-1 : a; if (z[y*N+a] < m) m = z[y*N+a]; } t[y*N+x] = m; }
    for (int y = 0; y < N; y++) { memcpy(z+y*N, t+y*N, N*4); for (int k = -2; k < 3; k++) { int b = y+k; if (b < 0 || b >= N) continue; float *o = z+y*N, *q = t+b*N; for (int x = 0; x < N; x++) o[x] = q[x] < o[x] ? q[x] : o[x]; } }
}
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb"); int h[4]; if (!f || fread(h, 4, 4, f) != 4) return 1; int nt = h[0], np = h[1], ne = h[2], nr = h[3], pb = (np+31)/32*4, rb = pb+16; Tri *t = malloc(nt*sizeof *t); Eye *e = malloc(ne*sizeof *e);
    if (fread(t, sizeof *t, nt, f) != nt || fread(e, sizeof *e, ne, f) != ne) return 1; fclose(f); unsigned char *row = calloc(nr, rb); for (int i = 0; i < nr; i++) memset(row+i*rb+pb, 0xF0, 16);
    static unsigned char way[6][N*N], up[6][N*N]; for (int d = 0; d < 6; d++) for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
        float g[3]; int ax = d/2; g[(ax+1) % 3] = (x+.5f)*2/N-1; g[(ax+2) % 3] = (y+.5f)*2/N-1; g[ax] = d & 1 ? -1 : 1; float a = atan2f(g[0], g[2])*(float)(8/M_PI), h = (atan2f(g[1], hypotf(g[0], g[2]))*(float)(180/M_PI)+8)/5;
        way[d][y*N+x] = (int)floorf(a+16) & 15; up[d][y*N+x] = h < 0 ? 255 : h > 15 ? 15 : (int)h;
    }
      // eyes come sorted by row
    int *first = calloc(nr+1, 4); for (int i = 0; i < ne; i++) first[e[i].row+1]++; for (int i = 0; i < nr; i++) first[i+1] += first[i];
    #pragma omp parallel
    {
        float *zb = malloc(N*N*4), *tmp = malloc(N*N*4); V (*r)[3] = malloc(nt*sizeof *r); int *id = malloc(nt*4);
        #pragma omp for schedule(dynamic, 8)
        for (int w = 0; w < nr; w++) for (int k = first[w]; k < first[w+1]; k++) {
            int m = 0; for (int i = 0; i < nt; i++) {
                V q[3]; float s = t[i].wall ? .985f : 1; for (int j = 0; j < 3; j++) q[j] = (V){ (t[i].p[j*3]-e[k].e[0])*s, (t[i].p[j*3+1]-e[k].e[1])*s, (t[i].p[j*3+2]-e[k].e[2])*s };
                V a = { q[1].x-q[0].x, q[1].y-q[0].y, q[1].z-q[0].z }, b = { q[2].x-q[0].x, q[2].y-q[0].y, q[2].z-q[0].z }, n = { a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x }; if (n.x*q[0].x+n.y*q[0].y+n.z*q[0].z >= 0) continue; memcpy(r[m], q, sizeof q); id[m++] = i;
            }
            for (int d = 0; d < 6; d++) {
                memset(zb, 0, N*N*4); for (int pass = 0; pass < 2; pass++) { if (pass) {
                    static _Thread_local unsigned char low[N*N]; for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { int q = up[d][y*N+x] == 0 && x && y && x < N-1 && y < N-1; for (int k = 0; q && k < 9; k++) if (zb[(y+k/3-1)*N+x+k % 3-1] > 0) q = 0; low[y*N+x] = q; }      // below the horizon only a real opening counts, not a seam in the floor
                    spread(zb, tmp); unsigned char *o = row+w*rb+pb; for (int i = 0; i < N*N; i++) if (zb[i] == 0 && up[d][i] < 16 && (up[d][i] || low[i])) { unsigned char *q = o+way[d][i]; int h = up[d][i], a = *q >> 4, b = *q & 15; if (h < a) a = h; if (h > b) b = h; *q = a << 4 | b; } } for (int i = 0; i < m; i++) {
                    int p = t[id[i]].part; if (pass && row[w*rb+p/8] & 1 << p % 8) continue; V q[10], o[10]; int in[5] = { 0 };
                    for (int j = 0; j < 3; j++) { V u = r[i][j]; float g[3] = { u.x, u.y, u.z }; int ax = d/2; float s = d & 1 ? -1 : 1; q[j] = (V){ g[(ax+1) % 3], g[(ax+2) % 3], g[ax]*s }; in[0] += q[j].z < .02f; in[1] += q[j].x > q[j].z; in[2] += -q[j].x > q[j].z; in[3] += q[j].y > q[j].z; in[4] += -q[j].y > q[j].z; }
                    if (in[0] == 3 || in[1] == 3 || in[2] == 3 || in[3] == 3 || in[4] == 3) continue;
                    V a = { q[1].x-q[0].x, q[1].y-q[0].y, q[1].z-q[0].z }, b = { q[2].x-q[0].x, q[2].y-q[0].y, q[2].z-q[0].z }, nn = { a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x }; float dd = nn.x*q[0].x+nn.y*q[0].y+nn.z*q[0].z; if (fabsf(dd) < 1e-12f) continue;
                    int n = 3; V *s = q; if (in[0]) { n = clip(o, q, 3, 0, 0, 1, -.02f); s = o; } if (n < 3) continue;
                    if (poly(zb, s, n, nn, dd, pass)) row[w*rb+p/8] |= 1 << p % 8;
                } }
            }
        }
    }
    f = fopen(v[2], "wb"); fwrite(row, rb, nr, f); fclose(f); return 0;
}
