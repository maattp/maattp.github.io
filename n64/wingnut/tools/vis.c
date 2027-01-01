// For tools/gen.py: which triangles of a mesh can be seen from a set of directions. Drawn small, with depth; back faces do not show but do not hide either.
#include <math.h>
#include <stdlib.h>
#include <string.h>
void vis(const float *t, int n, int own, const float *dir, int nd, float ppm, unsigned char *out) {       // t: 9 floats per triangle; the first `own` are asked about, the rest only hide them
    enum { W = 320 }; static float z[W*W]; static int id[W*W];
    for (int d = 0; d < nd; d++) {
        const float *D = dir+d*3; float u[3] = {D[2], 0, -D[0]}, l = sqrtf(u[0]*u[0]+u[2]*u[2]); if (l < 1e-4f) { u[0] = 1; u[2] = 0; } else { u[0] /= l; u[2] /= l; } float v[3] = {D[1]*u[2]-D[2]*u[1], D[2]*u[0]-D[0]*u[2], D[0]*u[1]-D[1]*u[0]};
        for (int i = 0; i < W*W; i++) z[i] = -1e9f, id[i] = -1;
        for (int i = 0; i < n; i++) {
            float x[3], y[3], h[3]; for (int k = 0; k < 3; k++) { const float *p = t+i*9+k*3; x[k] = (p[0]*u[0]+p[1]*u[1]+p[2]*u[2])*ppm+W/2; y[k] = (p[0]*v[0]+p[1]*v[1]+p[2]*v[2])*ppm+W/2-.6f*ppm; h[k] = p[0]*D[0]+p[1]*D[1]+p[2]*D[2]; }
            float a = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]); if (a <= 1e-6f) continue;
            int x0 = fmaxf(0, floorf(fminf(x[0], fminf(x[1], x[2])))), x1 = fminf(W-1, ceilf(fmaxf(x[0], fmaxf(x[1], x[2])))), y0 = fmaxf(0, floorf(fminf(y[0], fminf(y[1], y[2])))), y1 = fminf(W-1, ceilf(fmaxf(y[0], fmaxf(y[1], y[2]))));
            for (int q = y0; q <= y1; q++) for (int r = x0; r <= x1; r++) { float px = r+.5f-x[0], py = q+.5f-y[0], b = (px*(y[2]-y[0])-py*(x[2]-x[0]))/a, c = ((x[1]-x[0])*py-(y[1]-y[0])*px)/a; if (b < 0 || c < 0 || b+c > 1) continue; float g = h[0]+(h[1]-h[0])*b+(h[2]-h[0])*c; if (g > z[q*W+r]) { z[q*W+r] = g; id[q*W+r] = i; } }
        }
        for (int i = 0; i < W*W; i++) if (id[i] >= 0 && id[i] < own) out[id[i]] = 1;
    }
}
