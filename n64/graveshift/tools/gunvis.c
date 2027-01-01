// Which triangles of a gun ever reach the screen (run by gungen.py on the PC). Draws the gun in thousands of random moments of every
// animation and notes the most pixels each triangle was ever seen to fill. gunvis IN OUT
// The poses are those of weapon_draw() in src/weapon.c: a new movement there has to be added here, or bits of the gun will be missing in it.
// Three answers a triangle: in the hands and ready (held, aimed, fired, pumped, running), in the hands at any time, and lying about in the world.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define W 640
#define H 480
#define PI 3.14159265f
enum { KESTREL, VIPER, WASP, STAG, BRUTE, RANGER, HALBERD, VOLK, LONGBOW, HAMMER };
typedef struct { float p[9]; int group; } Tri; typedef struct { float x, y, z; } V; typedef struct { int ntri, gun, shells, scope; float hold[3], sight; } Head;
static float zb[H][W]; static int id[H][W];
static float R1(void) { return rand()/(float)RAND_MAX; } static float S1(void) { return R1()*2-1; } static float smooth(float t) { t = t < 0 ? 0 : t > 1 ? 1 : t; return t*t*(3-2*t); } static float mix(float a, float b, float t) { return a+(b-a)*t; }
static float pick(void) { float r = R1(); return r < .3f ? 0 : r < .6f ? 1 : R1(); }       // the ends of a movement last longest
static float bump(float t, float a, float b, float c, float d) { return t < a || t > d ? 0 : t < b ? smooth((t-a)/(b-a)) : t > c ? 1-smooth((t-c)/(d-c)) : 1; }
static void euler(float R[9], float y, float p, float r) {
    float cy = cosf(y), sy = sinf(y), cp = cosf(p), sp = sinf(p), cr = cosf(r), sr = sinf(r);
    R[0] = cy*cr+sy*sp*sr; R[1] = cp*sr; R[2] = -sy*cr+cy*sp*sr; R[3] = -cy*sr+sy*sp*cr; R[4] = cp*cr; R[5] = sy*sr+cy*sp*cr; R[6] = sy*cp; R[7] = -sp; R[8] = cy*cp;
}
static void tri(const V *v, int n, float fx, float fy, int k) {
    float sx[4], sy[4], q[4], y0 = 1e9f, y1 = -1e9f; for (int i = 0; i < n; i++) { q[i] = 1/v[i].z; sx[i] = (v[i].x*q[i]*fx+1)*W/2; sy[i] = (1-v[i].y*q[i]*fy)*H/2; y0 = fminf(y0, sy[i]); y1 = fmaxf(y1, sy[i]); }
    for (int c = 1; c+1 < n; c++) {
        float ax = sx[c]-sx[0], ay = sy[c]-sy[0], bx = sx[c+1]-sx[0], by = sy[c+1]-sy[0], d = ax*by-ay*bx; if (fabsf(d) < 1e-6f) continue; float gx = ((q[c]-q[0])*by-(q[c+1]-q[0])*ay)/d, gy = ((q[c+1]-q[0])*ax-(q[c]-q[0])*bx)/d;
        float X[3] = { sx[0], sx[c], sx[c+1] }, Y[3] = { sy[0], sy[c], sy[c+1] }; float lo = fminf(Y[0], fminf(Y[1], Y[2])), hi = fmaxf(Y[0], fmaxf(Y[1], Y[2])); int a = (int)ceilf(fmaxf(lo, 0)-.5f), b = (int)ceilf(fminf(hi, H)-.5f); if (a < 0) a = 0;
        for (int y = a; y < b; y++) { float yc = y+.5f, l = 1e9f, r = -1e9f; for (int i = 0; i < 3; i++) { int j = (i+1) % 3; if ((Y[i] <= yc) == (Y[j] <= yc)) continue; float x = X[i]+(yc-Y[i])*(X[j]-X[i])/(Y[j]-Y[i]); l = fminf(l, x); r = fmaxf(r, x); }
            int x0 = (int)ceilf(fmaxf(l, 0)-.5f), x1 = (int)ceilf(fminf(r, W)-.5f); for (int x = x0; x < x1; x++) { float z = q[0]+(x+.5f-sx[0])*gx+(yc-sy[0])*gy; if (z > zb[y][x]) { zb[y][x] = z; id[y][x] = k+1; } } }
    }
}
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb"); Head h; if (c < 3 || !f || fread(&h, sizeof h, 1, f) != 1) return 1; Tri *t = malloc(h.ntri*sizeof *t); if (fread(t, sizeof *t, h.ntri, f) != (size_t)h.ntri) return 1; fclose(f); int *best = calloc(h.ntri*3, sizeof(int)), *n = malloc(h.ntri*sizeof(int)); srand(h.gun+1);
    for (int set = 0; set < 3; set++) for (int s = 0; s < (set == 2 ? 300 : 900); s++) {
        float off[5][3] = {{0}}, rot[5][3] = {{0}}, R[9], p[3], yaw, pitch, roll, fx, fy; unsigned hide = 0; int kestrel = h.gun == KESTREL, empty = R1() < .2f;
        if (set < 2) {
            int st = set ? 1+s % 5 : 0; float a = st ? R1()*(R1() < .3f) : pick(), kick = R1() < .5f ? 0 : R1()*2.5f, kz = fminf(.06f, kick*.055f), sx = S1()*.05f, sy = S1()*.04f, sp = st ? 0 : R1() < .25f ? pick()*(1-a) : 0, q = R1(); int half = R1() < .5f, down = set && R1() < .15f; if (h.scope && a > .96f) a = .96f;
            p[0] = mix(h.hold[0], 0, a)+S1()*.013f*(1-a*.85f); p[1] = mix(h.hold[1], -h.sight, a)-R1()*.014f*(1-a*.85f)-kz*.10f; p[2] = mix(h.hold[2], .27f, a)-kz; yaw = sx*(1-a*.7f)+.030f*(1-a); pitch = -kick*.040f*(1-a*.65f)+sy*(1-a*.7f); roll = sx*1.2f*(1-a)-.05f*(1-a); p[0] += sx*.10f*(1-a);
            yaw += sp*.75f; pitch += sp*.32f; p[1] -= sp*.045f; p[0] -= sp*.03f; roll -= sp*.25f; if (!(h.gun == STAG || h.gun == BRUTE || h.gun == VIPER)) off[2][2] = -(R1() < .5f ? 0 : R1())*(kestrel ? .034f : .040f); if (kestrel && empty && st != 1) off[2][2] = -.034f;
            if ((h.gun == STAG || h.gun == LONGBOW) && R1() < .4f) { float k = pick(); if (h.gun == STAG) off[2][2] = off[4][2] = -.085f*k; else { off[2][2] = -.07f*k; roll += .22f*k; pitch -= .05f*k; off[3][0] = -.03f*k; off[3][1] = .05f*k; off[3][2] = -.02f*k; } }
            if (st == 1) {
                if (h.shells) { float k = bump(q, 0, .35f, .65f, 1); roll += .38f; pitch -= .10f; p[1] += .02f; off[4][0] = .02f; off[4][1] = -.10f+.09f*k; off[4][2] = -.20f+.02f*k; }
                else if (h.gun == BRUTE) { float o = bump(q, .06f, .22f, .74f, .88f), g = bump(q, .22f, .36f, .60f, .74f); rot[2][1] = rot[1][1] = .55f*o; off[2][1] = -.02f*o; off[1][1] = .03f*o; off[1][2] = -.12f*bump(q, .22f, .3f, .32f, .33f); roll += .25f*o; pitch -= .20f*o; off[4][0] = .02f*g; off[4][1] = -.12f*g; off[4][2] = -.13f*g; rot[4][1] = .4f*o; if (q > .32f && q < .52f) hide |= 2; }
                else { float o = bump(q, 0, .16f, .80f, .96f), g = bump(q, .10f, .20f, .64f, .76f), d = bump(q, .20f, .36f, .46f, .64f); roll += .42f*o; pitch -= .16f*o; yaw -= .10f*o; p[1] += .02f*o; off[1][0] = .02f*d; off[1][1] = -.34f*d; off[1][2] = -.05f*d; off[4][0] = .02f*d; off[4][1] = -.09f*g-.34f*d; off[4][2] = (kestrel ? 0 : h.gun == HAMMER ? -.14f : -.17f)*g-.05f*d; if (d > .98f) hide |= 2; off[2][2] -= .045f*bump(q, .80f, .86f, .88f, .92f); if (kestrel && q < .86f && empty) off[2][2] = -.034f; }
            } else if (st == 2) { p[1] -= .26f*smooth(q); pitch += .7f*smooth(q); }
            else if (st == 3) { float k = bump(q, 0, .28f, .36f, 1); p[2] += .16f*k; p[0] -= .16f*k; yaw += .95f*k; roll += .55f*k; p[1] += .02f*k; }
            else if (st == 4) { float k = bump(q, 0, .3f, .6f, 1); p[1] -= .10f*k; p[0] += .05f*k; roll -= .4f*k; off[4][0] = .10f*k; off[4][1] = .20f*bump(q, .3f, .55f, .6f, .85f)-.12f*k; off[4][2] = .10f*k; }
            if (down) { roll += .5f; p[1] -= .03f; } if (half) p[0] *= 1+.5f*(1-a); euler(R, PI+yaw, pitch, roll); p[2] = -p[2]; fy = 1/tanf((half ? 42 : 50)*PI/360); fx = fy/((R1() < .7f ? 16.f/9 : 4.f/3)*(half ? 2 : 1));
        } else { euler(R, R1()*2*PI, asinf(S1()), 0); p[0] = p[1] = 0; p[2] = -1.1f; hide = 0x18; fy = 2.4f; fx = 1.8f; float mid[3] = { 0, 0, .1f }; for (int j = 0; j < 3; j++) for (int a = 0; a < 3; a++) p[j] -= R[a*3+j]*mid[a]; }
        memset(zb, 0, sizeof zb); memset(id, 0, sizeof id);
        for (int k = 0; k < h.ntri; k++) {
            int g = t[k].group; if (hide >> g & 1) continue; float Q[9], e[9]; memcpy(Q, R, sizeof Q); if (rot[g][0] || rot[g][1] || rot[g][2]) { euler(e, rot[g][0], rot[g][1], rot[g][2]); for (int a = 0; a < 3; a++) for (int j = 0; j < 3; j++) Q[a*3+j] = e[a*3]*R[j]+e[a*3+1]*R[3+j]+e[a*3+2]*R[6+j]; }
            V w[3], o[4]; for (int i = 0; i < 3; i++) { float r[3]; for (int j = 0; j < 3; j++) { r[j] = p[j]; for (int a = 0; a < 3; a++) r[j] += R[a*3+j]*off[g][a]+Q[a*3+j]*t[k].p[i*3+a]; } w[i] = (V){ r[0], r[1], -r[2] }; }
            float ax = w[1].x-w[0].x, ay = w[1].y-w[0].y, az = w[1].z-w[0].z, bx = w[2].x-w[0].x, by = w[2].y-w[0].y, bz = w[2].z-w[0].z, nx = ay*bz-az*by, ny = az*bx-ax*bz, nz = ax*by-ay*bx; if (nx*w[0].x+ny*w[0].y+nz*w[0].z <= 0) continue;        // its back
            int m = 0; for (int i = 0; i < 3; i++) { V a = w[i], b = w[(i+1) % 3]; if (a.z >= .05f) o[m++] = a; if ((a.z >= .05f) != (b.z >= .05f)) { float u = (.05f-a.z)/(b.z-a.z); o[m++] = (V){ a.x+(b.x-a.x)*u, a.y+(b.y-a.y)*u, .05f }; } } if (m > 2) tri(o, m, fx, fy, k);
        }
        memset(n, 0, h.ntri*sizeof(int)); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (id[y][x]) n[id[y][x]-1]++; for (int k = 0; k < h.ntri; k++) if (n[k] > best[set*h.ntri+k]) best[set*h.ntri+k] = n[k];
    }
    for (int k = 0; k < h.ntri; k++) if (best[k] > best[h.ntri+k]) best[h.ntri+k] = best[k];
    f = fopen(v[2], "wb"); fwrite(best, sizeof(int), h.ntri*3, f); fclose(f); return 0;
}
