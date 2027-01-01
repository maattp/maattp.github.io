// pvs FILE.trk: works out what can be seen from every section of a circuit and appends it to the file.
//
// For many places of the eye along a section it draws the surroundings in all four directions with a depth buffer, at the detail
// the game would use, and notes which materials of which sections leave a pixel. The game then skips the rest (track.c, track_draw).
// Table: nc x nc words, twice: one player, and split screen (half the viewing distance, coarser detail). Row: section the eye is
// over; bit m: material m of that section can be seen; bit 31: a car there can be seen.
// Only solid things hide others: fences, trees and the forest edge have holes. Nor does anything still rising out of the haze.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include <pthread.h>
enum { M_CURB = 1, M_GRASS = 2, M_DIRT = 3, M_RAIL = 5, M_ROCK = 6, M_AD5 = 19, M_LINE = 21, M_TREE = 22, M_GLOW = 23, M_START = 24 };
#define U 32.f
#define CH 12
#define W 400
#define H 360
#define VT .90f                                              // tangent of the steepest angle looked at, up or down
typedef struct { float p[3][3]; uint8_t m, kind; } Tri;      // kind 0 solid, 1 has holes, 2 has holes and two sides
typedef struct { float x, y, z, r, base; Tri *t[3]; int n[3]; Tri car[12]; int nc; } Chunk;
typedef struct { float x, y, z, rx, rz, wl, wr; } Smp;
static uint8_t *f; static long fs; static int nc, ns; static float fogend; static Chunk *c; static Smp *s; static uint32_t *out; static int sauble;
static uint32_t r32(long o) { return f[o]<<24 | f[o+1]<<16 | f[o+2]<<8 | f[o+3]; }
static int r16(long o) { return f[o]<<8 | f[o+1]; }
static float rf(long o) { uint32_t v = r32(o); float x; memcpy(&x, &v, 4); return x; }
static void w32(uint8_t *p, uint32_t v) { p[0] = v>>24; p[1] = v>>16; p[2] = v>>8; p[3] = v; }

static const char *av1;
static void load(void) {
    nc = r16(6); ns = r16(4); long head = 64+nc*48, so = r32(16); c = calloc(nc, sizeof *c); s = calloc(ns, sizeof *s);
    for (int i = 0; i < ns; i++) { long o = so+i*32; s[i] = (Smp){ rf(o), rf(o+4), rf(o+8), (int16_t)r16(o+12)/32767.f, (int16_t)r16(o+14)/32767.f, r16(o+20)/100.f, r16(o+22)/100.f }; }
    for (int i = 0; i < nc; i++) {
        long q = 64+i*48; Chunk *k = &c[i]; k->x = rf(q); k->y = rf(q+4); k->z = rf(q+8); k->r = rf(q+12);
        for (int l = 0; l < 3; l++) {
            int np = r16(q+16+l*2), cap = 0; long po = r32(q+24+l*4);
            for (int p = 0; p < np; p++) {
                int m = r16(po+p*8), nb = r16(po+p*8+2); long bo = r32(po+p*8+4)+head; float v[256][3]; if (m == M_GLOW || m == M_START) continue;
                int kind = m == M_LINE || m == M_TREE ? 2 : m == M_RAIL || (sauble && (m == M_ROCK || m == M_AD5)) ? 1 : 0;
                for (int b = 0; b < nb; b++, bo += 16) {
                    long vo = r32(bo)+head, io = r32(bo+4)+head; int nv = f[bo+8], ni = r16(bo+10), st[3], n = 0;
                    for (int a = 0; a < nv; a++) for (int j = 0; j < 3; j++) v[a][j] = (int16_t)r16(vo+a/2*32+(a & 1)*8+j*2)/U;
                    for (int a = 0; a < ni; a++) {
                        int x = r16(io+a*2); if (x & 0x8000) n = 0;
                        st[0] = st[1]; st[1] = st[2]; st[2] = x & 0x7fff; if (++n < 3) continue;
                        if (k->n[l] == cap) k->t[l] = realloc(k->t[l], (cap = cap*2+64)*sizeof(Tri));
                        Tri *t = &k->t[l][k->n[l]++]; t->m = m; t->kind = kind; int od = !(n & 1);
                        memcpy(t->p[0], v[st[od]], 12); memcpy(t->p[1], v[st[!od]], 12); memcpy(t->p[2], v[st[2]], 12);
                    }
                }
            }
        }
        if (i < ns/CH) for (int a = 0; a < CH; a += 2) {     // where a car can be: a board across the road
            Smp *e = &s[i*CH+a]; float l = -e->wl+.6f, r = e->wr-.6f, P[4][3]; for (int j = 0; j < 4; j++) { float d = j & 1 ? r : l; P[j][0] = e->x+e->rx*d; P[j][1] = e->y+(j & 2 ? 1.7f : .1f); P[j][2] = e->z+e->rz*d; }
            for (int h = 0; h < 2; h++) { Tri *t = &k->car[k->nc++]; t->m = 31; t->kind = 2; for (int j = 0; j < 3; j++) memcpy(t->p[j], P[h+j], 12); }
        }
    }
}

typedef struct { float z[W*H]; uint16_t id[W*H]; } Buf;
// returns 1 if something was seen (mark only) or draws depth and owner
static int raster(Buf *b, float q[3][3], int id, int solid) {
    float x[3], y[3], w[3]; for (int i = 0; i < 3; i++) { w[i] = 1/q[i][2]; x[i] = (q[i][0]*w[i]*.5f+.5f)*W; y[i] = (.5f-q[i][1]*w[i]*(.5f/VT))*H; }
    float ar = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if (fabsf(ar) < 1e-6f) return 0;
    float a = fminf(y[0], fminf(y[1], y[2])), z = fmaxf(y[0], fmaxf(y[1], y[2])); int y0 = a < 0 ? 0 : ceilf(a-.5f), y1 = z > H ? H-1 : floorf(z-.5f);
    float dx = ((w[1]-w[0])*(y[2]-y[0])-(w[2]-w[0])*(y[1]-y[0]))/ar, dy = ((w[2]-w[0])*(x[1]-x[0])-(w[1]-w[0])*(x[2]-x[0]))/ar;
    for (int j = y0; j <= y1; j++) {
        float yc = j+.5f, l = 1e9f, r = -1e9f;
        for (int i = 0; i < 3; i++) { int k = (i+1)%3; float ya = y[i], yb = y[k]; if ((ya <= yc) == (yb <= yc)) continue; float xx = x[i]+(yc-ya)*(x[k]-x[i])/(yb-ya); if (xx < l) l = xx; if (xx > r) r = xx; }
        int x0 = l < 0 ? 0 : ceilf(l-.5f), x1 = r > W ? W-1 : floorf(r-.5f); float ww = w[0]+(x0+.5f-x[0])*dx+(yc-y[0])*dy; float *zp = b->z+j*W;
        if (solid) { for (int i = x0; i <= x1; i++, ww += dx) if (ww > zp[i]) { zp[i] = ww; b->id[j*W+i] = id; } }
        else for (int i = x0; i <= x1; i++, ww += dx) if (ww*1.004f > zp[i]) return 1;
    }
    return 0;
}
static int tri(Buf *b, const Tri *t, const float e[3], int face, int id) {
    static const float F[4][2] = { {0,1}, {1,0}, {0,-1}, {-1,0} }; float fx = F[face][0], fz = F[face][1], q[3][3], o[4][3]; int in = 0, n = 0, L = 0, R = 0, T = 0, B = 0;
    for (int i = 0; i < 3; i++) { float x = t->p[i][0]-e[0], y = t->p[i][1]-e[1], z = t->p[i][2]-e[2]; q[i][0] = x*fz-z*fx; q[i][1] = y; q[i][2] = x*fx+z*fz;
        in += q[i][2] > .3f; L += q[i][0] < -q[i][2]; R += q[i][0] > q[i][2]; T += q[i][1] > q[i][2]*VT; B += q[i][1] < -q[i][2]*VT; }
    if (!in || L == 3 || R == 3 || T == 3 || B == 3) return 0;
    if (t->kind != 2) { float a[3], d[3]; for (int j = 0; j < 3; j++) { a[j] = t->p[1][j]-t->p[0][j]; d[j] = t->p[2][j]-t->p[0][j]; }
        if ((t->p[0][0]-e[0])*(a[1]*d[2]-a[2]*d[1])+(t->p[0][1]-e[1])*(a[2]*d[0]-a[0]*d[2])+(t->p[0][2]-e[2])*(a[0]*d[1]-a[1]*d[0]) >= 0) return 0; }
    if (in == 3) return raster(b, q, id, t->kind == 0);
    for (int i = 0; i < 3; i++) { float *A = q[i], *C = q[(i+1)%3]; if (A[2] > .3f) memcpy(o[n++], A, 12); if ((A[2] > .3f) != (C[2] > .3f)) { float k = (.3f-A[2])/(C[2]-A[2]); for (int j = 0; j < 3; j++) o[n][j] = A[j]+(C[j]-A[j])*k; n++; } }
    int s = 0; for (int i = 2; i < n; i++) { float g[3][3]; memcpy(g[0], o[0], 12); memcpy(g[1], o[i-1], 12); memcpy(g[2], o[i], 12); s |= raster(b, g, id, t->kind == 0); } return s;
}

// pvs FILE.trk check N: looks from N random places at the finished table, as the game would use it, and measures what is wrongly missing
static int check(int n) {
    Buf *b = malloc(sizeof *b); uint8_t *lod = malloc(nc); long tb = r32(56), miss = 0, seen = 0; int worst = 0, spots = 0;
    for (int i = 0; i < n; i++) {
        int md = i & 1, a = rand() % ns; Smp *p = &s[a]; float t = rand() % 1000/1000.f, d = -p->wl+.3f+(p->wl+p->wr-.6f)*t, h = .7f+(rand() % 1000)*.0022f, zoom = md ? 3 : 1, fe = md ? fogend*.5f : fogend, e[3] = { p->x+p->rx*d, p->y+h, p->z+p->rz*d };
        for (int k = 0; k < nc; k++) { float dr = hypotf(c[k].x-e[0], c[k].z-e[2]), g = dr*zoom; lod[k] = dr-c[k].r > fe-90 ? 9 : g > 160 ? 2 : g > 62; } int sum = 0, bid = 0; int *cnt = calloc(65536, 4);
        for (int q = 0; q < 4; q++) { memset(b->z, 0, sizeof b->z); memset(b->id, 255, sizeof b->id);
            for (int k = 0; k < nc; k++) if (lod[k] < 9) for (int j = 0; j < c[k].n[lod[k]]; j++) { Tri *t = &c[k].t[lod[k]][j]; if (!t->kind) tri(b, t, e, q, k<<5 | t->m); }
            for (int j = 0; j < W*H; j++) { int v = b->id[j]; if (v == 65535) continue; seen++; if (!(r32(tb+4*((md*nc+a/CH)*nc+(v>>5)))>>(v & 31) & 1)) { sum++; if (++cnt[v] > cnt[bid]) bid = v; } } }
        free(cnt); miss += sum; spots += sum > 0; if (sum > worst) { worst = sum; printf("  %s sample %d side %.1f height %.1f: %d pixels missing, most of them material %d of section %d\n", md ? "split" : "one", a, d, h, sum, bid & 31, bid>>5); } }
    printf("%s: %d places, %d with something missing, %.5f%% of all pixels, worst %d of %d\n", strrchr(av1, '/')+1, n, spots, 100.*miss/seen, worst, W*H*4); return 0;
}
static int next, mode; static pthread_mutex_t mx = PTHREAD_MUTEX_INITIALIZER;
static void *work(void *u) {
    Buf *b = malloc(sizeof *b); int n = ns/CH; uint8_t *lod = malloc(nc), *full = malloc(nc); float fe = mode ? fogend*.5f : fogend;
    for (;;) {
        pthread_mutex_lock(&mx); int i = next++; pthread_mutex_unlock(&mx); if (i >= n) break;
        uint32_t *row = out+(mode*nc+i)*nc; int eye = 0;
        for (int a = 0; a <= CH; a++) for (int l = 0; l < 7; l++) for (int h = 0; h < 2; h++, eye++) {
            Smp *p = &s[(i*CH+a+ns)%ns]; float d = -p->wl+.4f+(p->wl+p->wr-.8f)*(l+(a & 1)*.5f)/6.5f, e[3] = { p->x+p->rx*d, p->y+(h ? 2.5f : .8f), p->z+p->rz*d }, zoom = (mode ? 3.f : 1.f)*(eye & 1 ? .92f : 1.08f);
            for (int k = 0; k < nc; k++) { float dr = hypotf(c[k].x-e[0], c[k].z-e[2]), g = dr*zoom; lod[k] = dr-c[k].r > fe+20 ? 9 : g > 160 ? 2 : g > 62; full[k] = dr-c[k].r < fe-90; }
            for (int q = 0; q < 4; q++) {
                memset(b->z, 0, sizeof b->z); memset(b->id, 255, sizeof b->id);
                for (int k = 0; k < nc; k++) if (lod[k] < 9 && full[k]) for (int j = 0; j < c[k].n[lod[k]]; j++) { Tri *t = &c[k].t[lod[k]][j]; if (!t->kind) tri(b, t, e, q, k<<5 | t->m); }
                for (int j = 0; j < W*H; j++) { int v = b->id[j]; if (v != 65535) row[v>>5] |= 1u<<(v & 31); }
                for (int k = 0; k < nc; k++) if (lod[k] < 9 && full[k]) {
                    for (int j = 0; j < c[k].n[lod[k]]; j++) { Tri *t = &c[k].t[lod[k]][j]; if (t->kind && !(row[k]>>t->m & 1) && tri(b, t, e, q, 0)) row[k] |= 1u<<t->m; }
                    for (int j = 0; j < c[k].nc; j++) if (!(row[k]>>31) && tri(b, &c[k].car[j], e, q, 0)) row[k] |= 1u<<31;
                }
            }
        }
        for (int k = 0; k < nc; k++) { uint32_t g = 1<<M_GRASS | 1<<M_DIRT | (sauble ? 0 : 1<<M_ROCK); if (row[k] & g) row[k] |= g; if (row[k] & 0x7fffffff) row[k] |= 1<<M_GLOW | 1<<M_START; }   // the same slope may change material with its detail
        for (int j = -1; j <= 1; j++) row[(i+j+n)%n] = ~0u;
    }
    free(b); free(lod); free(full); return NULL;
}
int main(int ac, char **av) {
    av1 = av[1]; FILE *q = fopen(av[1], "rb"); fseek(q, 0, SEEK_END); fs = ftell(q); rewind(q); f = malloc(fs); if (fread(f, 1, fs, q) != fs) return 1; fclose(q);
    static const struct { const char *n; float f; } FOG[] = { {"hartfield", 560}, {"pineridge", 520}, {"solara", 640}, {"neonbay", 480}, {"louise", 560}, {"seattle", 620}, {"sauble", 580} };      // fog1 in track.c
    for (int i = 0; i < 7; i++) if (strstr(av[1], FOG[i].n)) fogend = FOG[i].f; if (!fogend) return 1;
    sauble = strstr(av[1], "sauble") != NULL; if (r32(56)) fs = r32(56); load(); if (ac > 3) return check(atoi(av[3])); out = calloc(2*nc*nc, 4);
    for (mode = 0; mode < 2; mode++) { pthread_t t[4]; next = 0; for (int i = 0; i < 4; i++) pthread_create(&t[i], NULL, work, NULL); for (int i = 0; i < 4; i++) pthread_join(t[i], NULL);
        long a = 0, v = 0; for (int i = 0; i < ns/CH; i++) for (int k = 0; k < nc; k++) { Smp *p = &s[i*CH+6]; float dr = hypotf(c[k].x-p->x, c[k].z-p->z); if (dr-c[k].r > (mode ? .5f : 1)*fogend-90) continue; int l = dr*(mode ? 3 : 1); l = l > 160 ? 2 : l > 62;
            for (int j = 0; j < c[k].n[l]; j++) { a++; v += out[(mode*nc+i)*nc+k]>>c[k].t[l][j].m & 1; } }
        printf("%s %s: %.0f%% of the triangles around can be seen\n", strrchr(av[1], '/') ? strrchr(av[1], '/')+1 : av[1], mode ? "split" : "one player", 100.*v/a); }
    w32(f+56, fs = (fs+7) & ~7l); q = fopen(av[1], "wb"); f = realloc(f, fs); fwrite(f, 1, fs, q); for (int i = 0; i < 2*nc*nc; i++) { uint8_t w[4]; w32(w, out[i]); fwrite(w, 1, 4, q); } fclose(q); return 0;
}
