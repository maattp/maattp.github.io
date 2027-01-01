// What the graphics chip is sent, counted on a PC: tools/cost.sh TRACK VIEWS DETAIL [picture.ppm]. Triangles facing away, off the screen, too small to cover a pixel, hidden behind others, or seen; by what they belong to.
#include "../src/world.c"
enum { O_VERT, O_TRI, O_MAT, O_PUSH, O_POP, O_FLAGS, O_TEX, O_ZB, O_RUN, O_PRIM }; typedef struct { uint8_t op; int a, b, c; const void *p; } Op;
struct Block { Op *o; int n, cap, grp; }; static struct Block *rec_;
static void exec(const Op *o); static void emit(Op o) { if (!rec_) { exec(&o); return; } if (rec_->n == rec_->cap) rec_->o = realloc(rec_->o, sizeof(Op)*(rec_->cap = rec_->cap*2+16)); rec_->o[rec_->n++] = o; }
void rspq_block_begin(void) { rec_ = calloc(1, sizeof *rec_); rec_->grp = -1; } rspq_block_t *rspq_block_end(void) { rspq_block_t *b = rec_; rec_ = NULL; return b; } void rspq_block_free(rspq_block_t *b) { free(b->o); free(b); } void rspq_block_run(rspq_block_t *b) { emit((Op){O_RUN, .p = b}); }
void t3d_vert_load(const T3DVertPacked *v, uint32_t off, uint32_t n) { emit((Op){O_VERT, off, n, 0, v}); } void t3d_tri_draw(uint32_t a, uint32_t b, uint32_t c) { emit((Op){O_TRI, a, b, c}); }
void t3d_quad_draw_unindexed(uint32_t s, uint32_t n) { for (uint32_t i = 0; i < n; i++, s += 4) { t3d_tri_draw(s, s+1, s+2); t3d_tri_draw(s+3, s+2, s+1); } }
void t3d_tri_draw_strip(int16_t *ix, int n) { int a = 0, b = 0, k = 0; for (int i = 0; i < n; i++) { int x = ix[i] & 0x3FFF; if (i && ix[i] & 0x8000) k = 0; if (k >= 2) { if (k & 1) t3d_tri_draw(b, a, x); else t3d_tri_draw(a, b, x); } a = b; b = x; k++; } }
void t3d_matrix_set(const T3DMat4FP *m, bool x) { emit((Op){O_MAT, .p = m}); } void t3d_matrix_push(const T3DMat4FP *m) { emit((Op){O_PUSH}); emit((Op){O_MAT, .p = m}); } void t3d_matrix_push_pos(int n) { emit((Op){O_PUSH}); } void t3d_matrix_pop(int n) { emit((Op){O_POP}); } void t3d_state_set_drawflags(uint32_t f) { emit((Op){O_FLAGS, f}); }
void rdpq_tex_upload(int t, const surface_t *s, const rdpq_texparms_t *p) { emit((Op){O_TEX, .p = s->buffer}); } void host_mode(int w, int v) { if (w < 2) emit((Op){O_ZB, w ? v : 0}); } void host_prim(color_t c) { emit((Op){O_PRIM}); }

// ---- the rest of the game's surroundings
static int section, grp; View views[NV], *vw = views; int nviews = 1, frame_no, stat_tris, off, bench = 1; float detail = 1, diag_place; uint32_t sec_us[SEC_N]; Save sv = { .wide = 1 }; int test_skip, test_side; 
static T3DMat4FP mt[4000]; static int nm, nv_; static T3DVertPacked dy[20000];
T3DMat4FP *gfx_mat(V3 x, V3 y, V3 z, V3 p, float s) { T3DMat4FP *m = &mt[nm++]; V3 a[3] = {x, y, z}; for (int i = 0; i < 3; i++) { m->m[i][0] = a[i].x*s; m->m[i][1] = a[i].y*s; m->m[i][2] = a[i].z*s; } m->m[3][0] = p.x*WU; m->m[3][1] = p.y*WU; m->m[3][2] = p.z*WU; return m; }
T3DVertPacked *gfx_verts(int n) { T3DVertPacked *v = dy+nv_; nv_ += (n+1)/2; return v; }
void vert(T3DVertPacked *b, int i, V3 p, float s, float t, uint32_t c) { T3DVertPacked *v = &b[i>>1]; int16_t *q = i & 1 ? v->posB : v->posA; q[0] = lroundf(p.x); q[1] = lroundf(p.y); q[2] = lroundf(p.z); if (i & 1) { v->rgbaB = c; } else v->rgbaA = c; }
uint32_t rgba(float r, float g, float b, float a) { return (uint32_t)clampf(r, 0, 255)<<24 | (uint32_t)clampf(g, 0, 255)<<16 | (uint32_t)clampf(b, 0, 255)<<8 | (uint32_t)clampf(a, 0, 255); }
void gfx_split(int n) { nviews = n; for (int v = 0; v < n; v++) { View *w = &views[v]; w->id = v; bool left = n > 2, top = n > 1; int c = n > 2 ? v & 1 : 0, r = n > 2 ? v>>1 : v; w->x0 = left && c ? SCRW/2+1 : 0; w->x1 = left && !c ? SCRW/2-1 : SCRW; w->y0 = top && r ? SCRH/2+1 : 0; w->y1 = top && !r ? SCRH/2-1 : SCRH; w->asp = (float)(w->x1-w->x0)/(w->y1-w->y0)/HX; } }
static V3 cf, cr, cu; static float ty, tx; void gfx_look(int v) {} void gfx_view(int v) { section = SEC_SND; grp = 0; vw = &views[v]; cf = norm(sub(CAM.at, CAM.pos)); cr = norm(cross(cf, CAM.up)); cu = cross(cr, cf); ty = tanf(CAM.fov*(PI/360)); tx = ty*vw->asp; }
bool sphere_seen(V3 p, float r) { V3 d = sub(p, CAM.pos); float z = dot(d, cf); return z > -r && fabsf(dot(d, cr))-z*tx < r*sqrtf(1+tx*tx) && fabsf(dot(d, cu))-z*ty < r*sqrtf(1+ty*ty); }
void gfx_full(void) {} int gfx_begin(void) { return 2; } void gfx_end(void) {} void gfx_resync(void) {} void hud_mode(void) {} void txt_flush(void) {} void fill(int a, int b, int c, int d, color_t e) {} void txt(int f, int al, int x, int y, color_t c, const char *s, ...) {} void icon(const uint8_t *p, int x, int y, float s) {} char *fmt_time(char *b, float s) { return b; } bool project(V3 p, float *x, float *y) { return false; }
void hud_race(void) {} void hud_event(int v, const Kart *k) {} void hud_reset(void) {} void hud_step(void) {} void diag_reset(void) {} void sec(int s); void save_store(void) {} void snd_update(void) {} void snd_play(int i, float v) {} void snd_music(int i, bool f) {} void snd_kart(int v, const Kart *k) {} void snd_quiet(void) {} void snd_event(const Kart *k, float v) {} const int CUP_PTS[NKART]; const color_t PC[NV];

// ---- the graphics chip
enum { G_SKY, G_GROUND, G_ROAD, G_VERGE, G_WALL, G_CLIFF, G_SOLID, G_PROPS, G_KARTS, G_ITEMS, G_FX, G_N }; static const char *GN[] = {"sky", "ground", "road", "verge", "wall", "cliff", "solid", "props", "karts", "items", "fx"};
typedef struct { double sent, back, offs, tiny, seen, vert, px, run; } Sum; static Sum sum[G_N]; typedef struct { V3 c; uint32_t k; } CV; static CV vc[80]; static T3DMat4FP cur, stk[8]; static int sp_, fl, zb; static const void *tex; static float zbuf[SCRH][SCRW]; static int own[SCRH][SCRW]; static uint32_t pic[SCRH][SCRW]; static uint8_t tg_[200000]; static int ntri;
static V3 wpos(const int16_t *p) { V3 r = {0}; float *q = &r.x; for (int k = 0; k < 3; k++) q[k] = (p[0]*cur.m[0][k]+p[1]*cur.m[1][k]+p[2]*cur.m[2][k]+cur.m[3][k])/WU; return r; }
void host_load(const Setup *); void host_steps(int nv, bool draw); void host_scene(int nv);
static void tri(int a, int b, int c) {
    Sum *s = &sum[grp]; s->sent++; stat_tris++; int id = ntri++; tg_[id] = grp; CV in[3] = {vc[a], vc[b], vc[c]}; V3 n = cross(sub(in[1].c, in[0].c), sub(in[2].c, in[0].c)); if (fl & T3D_FLAG_CULL_BACK && dot(n, in[0].c) <= 0) { s->back++; return; }
    CV p[8]; int m = 0; for (int i = 0; i < 3; i++) { CV u = in[i], v = in[(i+1) % 3]; if (u.c.z > .6f) p[m++] = u; if ((u.c.z > .6f) != (v.c.z > .6f)) { float t = (.6f-u.c.z)/(v.c.z-u.c.z); p[m++] = (CV){ lerp3(u.c, v.c, t), u.k }; } } if (!m) { s->offs++; return; }
    float X[8], Y[8], W[8], x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (int i = 0; i < m; i++) { W[i] = 1/p[i].c.z; X[i] = (vw->x0+vw->x1)*.5f+p[i].c.x*W[i]/tx*(vw->x1-vw->x0)*.5f; Y[i] = (vw->y0+vw->y1)*.5f-p[i].c.y*W[i]/ty*(vw->y1-vw->y0)*.5f; x0 = fminf(x0, X[i]); x1 = fmaxf(x1, X[i]); y0 = fminf(y0, Y[i]); y1 = fmaxf(y1, Y[i]); }
    if (x1 < vw->x0 || x0 > vw->x1 || y1 < vw->y0 || y0 > vw->y1) { s->offs++; return; } int hit = 0; float lit = grp == G_KARTS ? .55f+.45f*fabsf(norm(n).y) : 1; uint32_t k = p[0].k;
    for (int i = 1; i+1 < m; i++) { float D = (X[i]-X[0])*(Y[i+1]-Y[0])-(X[i+1]-X[0])*(Y[i]-Y[0]); if (fabsf(D) < 1e-9f) continue; int ya = fmaxf(vw->y0, floorf(fminf(Y[0], fminf(Y[i], Y[i+1])))), yb = fminf(vw->y1-1, ceilf(fmaxf(Y[0], fmaxf(Y[i], Y[i+1])))), xa = fmaxf(vw->x0, floorf(fminf(X[0], fminf(X[i], X[i+1])))), xb = fminf(vw->x1-1, ceilf(fmaxf(X[0], fmaxf(X[i], X[i+1]))));
        for (int y = ya; y <= yb; y++) for (int x = xa; x <= xb; x++) { float px = x+.5f-X[0], py = y+.5f-Y[0], u = (px*(Y[i+1]-Y[0])-py*(X[i+1]-X[0]))/D, v = ((X[i]-X[0])*py-(Y[i]-Y[0])*px)/D; if (u < 0 || v < 0 || u+v > 1) continue; hit++; s->px++; float w = W[0]+(W[i]-W[0])*u+(W[i+1]-W[0])*v; if (zb & 1 && w < zbuf[y][x]) continue; if (zb & 2) zbuf[y][x] = w; if (grp == G_FX || !(zb & 2) && grp > G_GROUND) continue; own[y][x] = id; uint32_t r = (k>>24)*lit, g = (k>>16 & 255)*lit, l = (k>>8 & 255)*lit; if (grp >= G_ROAD && grp <= G_CLIFF) { static const uint8_t tc[4][3] = {{130,130,140}, {150,190,110}, {220,120,90}, {160,120,90}}; r = r*tc[grp-G_ROAD][0]/255; g = g*tc[grp-G_ROAD][1]/255; l = l*tc[grp-G_ROAD][2]/255; } pic[y][x] = r<<16 | g<<8 | l; } }
    if (!hit) s->tiny++;
}
void sec(int s) { section = s; grp = s == SEC_TRACK ? G_KARTS : s == SEC_KARTS ? G_ITEMS : s == SEC_ITEMS ? G_FX : grp; if (s == SEC_FX) { section = SEC_SND; grp = G_SKY; } }
static void exec(const Op *o) {
    switch (o->op) {
        case O_RUN: { const rspq_block_t *b = o->p; if (b->grp >= 0) grp = b->grp; else if (b == ground || b == ground2) grp = G_GROUND; else if (b->n && section == SEC_SND) grp = G_SKY; sum[grp].run++; for (int i = 0; i < b->n; i++) exec(&b->o[i]); break; }
        case O_PUSH: stk[sp_++] = cur; break; case O_POP: cur = stk[--sp_]; break; case O_MAT: cur = *(const T3DMat4FP *)o->p; break; case O_FLAGS: fl = o->a; break; case O_ZB: zb = o->a; break; case O_TRI: tri(o->a, o->b, o->c); break;
        case O_VERT: { const T3DVertPacked *v = o->p; for (int i = 0; i < o->b; i++) { const T3DVertPacked *q = v+i/2; V3 d = sub(wpos(i & 1 ? q->posB : q->posA), CAM.pos); vc[o->a+i] = (CV){ v3(dot(d, cr), dot(d, cu), dot(d, cf)), i & 1 ? q->rgbaB : q->rgbaA }; } sum[grp].vert += o->b; break; }
    }
}
// Seen: triangles with at least one pixel in the finished picture.
int main(int c, char **v) {
    int trk = atoi(v[1]), nv = atoi(v[2]), frames = c > 4 ? atoi(v[4]) : 60; float det = atof(v[3]); const char *out = c > 5 ? v[5] : NULL; int pf = c > 6 ? atoi(v[6]) : frames/2; model_init(); vw = views;
    Setup s = { .mode = trk >= 100 ? M_BATTLE : M_RACE, .track = trk % 100, .laps = 99, .cls = 1, .n = nv > 2 ? 6 : NKART }; for (int i = 0; i < NKART; i++) s.e[i] = (Entry){ (i*3+1) % NDRV, (i*5+2) % NBODY, false }; host_load(&s); gfx_split(nv); R.count = 1;
    for (int i = 0; i < nch; i++) if (ch[i].spec) ch[i].spec->grp = G_FX; for (int l = 0; l < 3; l++) for (int m = 0; m < M_SOLID; m++) if (tx_up[m][l]) tx_up[m][l]->grp = G_ROAD+m; mo_shade->grp = G_PROPS;
    for (int f = 0; f < frames*8; f++) {        // a picture every 8 frames of 2 steps at twice the speed: as the benchmark
        bool draw = f % 8 == 0; frame_no++; detail = det; host_steps(nv, draw); if (!draw) continue; nm = nv_ = ntri = 0; for (int y = 0; y < SCRH; y++) for (int x = 0; x < SCRW; x++) zbuf[y][x] = 0, own[y][x] = -1; section = SEC_SND; grp = G_SKY; host_scene(nv);
        static uint8_t got[200000]; memset(got, 0, ntri); for (int y = 0; y < SCRH; y++) for (int x = 0; x < SCRW; x++) { int i = own[y][x]; if (i >= 0 && !got[i]) { got[i] = 1; sum[tg_[i]].seen++; } }
        if (out && f/8 == pf) { FILE *h = fopen(out, "wb"); fprintf(h, "P6 320 240 255\n"); for (int y = 0; y < SCRH; y++) for (int x = 0; x < SCRW; x++) { uint32_t k = pic[y][x]; fputc(k>>16, h); fputc(k>>8, h); fputc(k, h); } fclose(h); }
    }
    printf("track %d views %d detail %.2f   per frame\n%-7s %6s %6s %6s %6s %6s %6s | %6s %6s %5s\n", trk, nv, det, "", "sent", "away", "off", "small", "hidden", "seen", "corner", "kpix", "runs"); Sum t = {0};
    for (int g = 0; g <= G_N; g++) { Sum q = g < G_N ? sum[g] : t; double k = 1./frames; printf("%-7s %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f | %6.0f %6.1f %5.0f\n", g < G_N ? GN[g] : "ALL", q.sent*k, q.back*k, q.offs*k, q.tiny*k, (q.sent-q.back-q.offs-q.tiny-q.seen)*k, q.seen*k, q.vert*k, q.px*k/1000, q.run*k); double *a = (double *)&t, *b = (double *)&q; if (g < G_N) for (int i = 0; i < 8; i++) a[i] += b[i]; }
    printf("SUM %d %d %.2f %.0f %.0f %.0f %.1f %.1f %.0f\n", trk, nv, det, (t.back+t.offs)/frames, (t.sent-t.back-t.offs)/frames, t.vert/frames, (sum[0].px+sum[1].px)/frames/1000, (t.px-sum[0].px-sum[1].px)/frames/1000, t.run/frames);
    return 0;
}
