// The station: portal visibility, drawing, collision and the walking field the zombies follow.
#include "game.h"
#include <malloc.h>
#include "arena_gen.h"
#include "hill_gen.h"
#include "line_gen.h"
static const Level LEVEL[] = { { "station", CELL, SOLID, RAMP, PORTAL, GLOW, PARTF, NCELL, NSOLID, NRAMP, NPORTAL, NGLOW, NWIN }, { "arena", A_CELL, A_SOLID, A_RAMP, A_PORTAL, A_GLOW, A_PARTF, ARRAY_LEN(A_CELL), ARRAY_LEN(A_SOLID), A_NRAMP, A_NPORTAL, A_NGLOW, 0 },
    { "hill", H_CELL, H_SOLID, H_RAMP, H_PORTAL, H_GLOW, H_PARTF, ARRAY_LEN(H_CELL), ARRAY_LEN(H_SOLID), H_NRAMP, H_NPORTAL, H_NGLOW, 0 },
    { "line", L_CELL, L_SOLID, L_RAMP, L_PORTAL, L_GLOW, L_PARTF, ARRAY_LEN(L_CELL), ARRAY_LEN(L_SOLID), L_NRAMP, L_NPORTAL, L_NGLOW, 0 } };
const Level *lv = LEVEL;
typedef struct { uint16_t cell, first, n; int16_t lo[3], hi[3], pad; } Chunk;
static Chunk *ck; static int nck, npart; static PartTab *pt; static rspq_block_t **pblk, *mblk[M_COUNT]; static uint16_t *ptris; T3DMat4FP *mworld, *mnear;
Node *node; int nnode; float door_open[NDOOR]; uint8_t door_bought[NDOOR]; sprite_t *matspr[M_COUNT];
static const uint8_t NOMIP[] = MAT_NOMIP; static int cfirst[NCELL], ccount[NCELL];

// ---- broad phase: 2 m squares listing the solids that touch them
#define GX0 -8
#define GZ0 -20
#define GW 37
#define GH 37
static uint16_t gstart[GW*GH+1]; static uint8_t *glist;
static inline int gidx(float x, float z) { int a = CLAMPF((int)((x-GX0)*.5f), 0, GW-1), b = CLAMPF((int)((z-GZ0)*.5f), 0, GH-1); return b*GW+a; }
// ---- columns of the walking grid
#define NX0 -14
#define NZ0 -38
#define NXW 142
#define NZW 144
static uint16_t nstart[NXW*NZW+1];

// Each block uploads one size of a texture. The RDP's own mipmapping would cost it two cycles a pixel, and Apex 64 saw dark
// dashes from it on a real console, so the size is picked per part of the map by distance instead.
#define NLV 3
static rspq_block_t *lblk[M_COUNT][NLV]; static uint8_t nlev[M_COUNT];
static void bind_record(int m) {
    if (!matspr[m]) return; int l = NOMIP[m] ? 1 : sprite_get_lod_count(matspr[m]); nlev[m] = l < NLV ? l : NLV;
    for (int k = 0; k < nlev[m]; k++) {
        surface_t s = sprite_get_lod_pixels(matspr[m], k); rdpq_texparms_t tp = { .s.repeats = REPEAT_INFINITE, .t.repeats = REPEAT_INFINITE, .s.scale_log = k, .t.scale_log = k };
        rspq_block_begin(); rdpq_mode_begin(); if (k == 0 && nlev[m] == 1 && sprite_get_lod_count(matspr[m]) < 2) rdpq_sprite_upload(TILE0, matspr[m], &tp); else { rdpq_tex_upload(TILE0, &s, &tp); rdpq_tex_upload_tlut(sprite_get_palette(matspr[m]), 0, 16); rdpq_mode_tlut(TLUT_RGBA16); }
        rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_end(); lblk[m][k] = rspq_block_end();
    }
}
static void bind_level(int m, int k) { if (nlev[m]) rspq_block_run(lblk[m][k < nlev[m] ? k : nlev[m]-1]); }
int world_lod; void world_bind(int m) { bind_level(m, world_lod); }
static float chunk_dist(const Chunk *q) { float e = 0; for (int i = 0; i < 3; i++) { float c = cam.pos.v[i]*VU, d = fmaxf(0, fmaxf(q->lo[i]-c, c-q->hi[i])); e += d*d; } return sqrtf(e)/VU*cam.fov/52*(view.half ? 1.4f : 1); }
// What can be seen from each half-metre square, worked out on the PC by tools/vis.c. None while the eye is somewhere unusual: then everything is drawn.
typedef struct { int16_t x, z, y; uint16_t row; } Square; static Square *sq; static int nsq, vrow; static const uint8_t *vrows, *pvs; bool pvs_off;
static void find_view(void) {
    pvs = NULL; if (pvs_off) return; int x = (int)floorf(cam.pos.x*2), z = (int)floorf(cam.pos.z*2), a = 0, b = nsq; while (a < b) { int m = (a+b)/2; if (sq[m].x < x || (sq[m].x == x && sq[m].z < z)) a = m+1; else b = m; }
    for (; a < nsq && sq[a].x == x && sq[a].z == z; a++) { float h = cam.pos.y-sq[a].y/32.f; if (h > 1.30f && h < 1.95f) { pvs = vrows+sq[a].row*vrow; return; } }
}
static float pl4[5][4];       // side planes of a cell's rectangle, and the near side
static void planes(const Rect *r) {
    float l = (r->x0-view.x)/view.w*2-1, rr = (r->x1-view.x)/view.w*2-1, t = 1-(r->y0-view.y)/view.h*2, b = 1-(r->y1-view.y)/view.h*2; const T3DMat4 *m = &vp.matCamProj;
    for (int c = 0; c < 4; c++) { float x = m->m[c][0], y = m->m[c][1], w = m->m[c][3]; pl4[0][c] = x-l*w; pl4[1][c] = rr*w-x; pl4[2][c] = y-b*w; pl4[3][c] = t*w-y; pl4[4][c] = w; }
}
static bool box_seen(const int16_t *lo, const int16_t *hi) {
    const float k = RU/VU; for (int i = 0; i < 5; i++) { const float *p = pl4[i]; if (((p[0] > 0 ? hi[0] : lo[0])*p[0]+(p[1] > 0 ? hi[1] : lo[1])*p[1]+(p[2] > 0 ? hi[2] : lo[2])*p[2])*k+p[3] < 0) return false; } return true;
}
// Where each part is and how big its largest triangle is: a part outside the doorway it would be seen through, or made only of specks, costs as
// much as any other to draw.
typedef struct { int16_t lo[3], hi[3]; float area; } PartBox; static PartBox *pbox; static float speck;
static void part_box(PartBox *o, const uint8_t *blob, const Batch *b, int n) {
    for (int i = 0; i < 3; i++) { o->lo[i] = 32767; o->hi[i] = -32768; } o->area = 0; const T3DVertPacked *v = NULL;
    for (; n--; b++) {
        if (b->nv) { v = (const T3DVertPacked *)(blob+b->vert); for (int i = 0; i < b->nv; i++) { const int16_t *p = i & 1 ? v[i>>1].posB : v[i>>1].posA; for (int k = 0; k < 3; k++) { if (p[k] < o->lo[k]) o->lo[k] = p[k]; if (p[k] > o->hi[k]) o->hi[k] = p[k]; } } }
        const uint16_t *x = (const uint16_t *)(blob+b->idx); int run = 0; for (int i = 0; i < b->ni; i++) { run = x[i] & 0x8000 ? 1 : run+1; if (run < 3) continue; vec3 q[3]; for (int k = 0; k < 3; k++) { int j = x[i-k] & 0x7FFF; const int16_t *p = j & 1 ? v[j>>1].posB : v[j>>1].posA; q[k] = V3(p[0], p[1], p[2]); } vec3 e = vsub(q[1], q[0]), f = vsub(q[2], q[0]), c = V3(e.y*f.z-e.z*f.y, e.z*f.x-e.x*f.z, e.x*f.y-e.y*f.x); o->area = fmaxf(o->area, vlen(c)*.5f); }
    }
}
static bool part_seen(int p) {
    const PartBox *b = &pbox[p]; if (!box_seen(b->lo, b->hi)) return false; if (b->area > 6000) return true;
    float e = 0; for (int i = 0; i < 3; i++) { float c = cam.pos.v[i]*VU, d = fmaxf(0, fmaxf(b->lo[i]-c, c-b->hi[i])); e += d*d; } return b->area*speck > e;
}
// Moves past parts that are out of sight, or show the camera only their backs: the RSP would transform every vertex just to throw them away.
static void skip_hidden(const Chunk *q, uint8_t *at) { for (; *at < q->n; ++*at) { int p = q->first+*at, f = lv->face[p].face; if (pvs && !(pvs[p>>3] >> (p & 7) & 1)) continue; if (f < 6) { float c = cam.pos.v[f >> 1]*VU; if (!(f & 1 ? c < lv->face[p].at : c > lv->face[p].at)) continue; } if (part_seen(p)) return; } }

static uint8_t *mapd; static void flow_free(void); static int nwall;
// All the maps take turns in one block that is never given back. Loading each into memory of its own left the station's (1.6 MB) at the mercy of whatever had settled in the gap meanwhile.
static uint8_t *map_get(const char *file, int *sz, bool load) {
    static int cap; char fn[32]; sprintf(fn, "rom:/%s.map", file); FILE *f = fopen(fn, "rb"); assertf(f, "%s", fn); fseek(f, 0, SEEK_END); *sz = ftell(f); rewind(f); int n = load ? cap : 0; bool ok = asset_loadf_into(f, sz, load ? mapd : NULL, &n); fclose(f);
    if (!load && n > cap) cap = n; if (load) assertf(ok, "%s: %d > %d", file, n, cap); else if (file == LEVEL[ARRAY_LEN(LEVEL)-1].file) { mapd = memalign(16, cap); assertf(mapd, "map buffer"); } return mapd;
}
static void map_load(void) {
    int sz; if (!mapd) for (int i = 0; i < (int)ARRAY_LEN(LEVEL); i++) map_get(LEVEL[i].file, &sz, false); uint8_t *d = map_get(lv->file, &sz, true); uint32_t *h = (uint32_t *)d; nck = h[1]; npart = h[2]; nnode = h[3]; ck = (Chunk *)(d+h[4]); pt = (PartTab *)(d+h[5]); node = (Node *)(d+h[6]); uint8_t *blob = d+h[7]; sq = (Square *)(d+h[8]); vrows = d+h[9]; nsq = h[10]; vrow = h[11];
    ptris = malloc(npart*2); pbox = malloc(npart*sizeof *pbox);
    for (int p = 0; p < npart; p++) { Batch *b = (Batch *)(blob+pt[p].off); part_box(&pbox[p], blob, b, pt[p].n); ptris[p] = 0; for (int i = 0; i < pt[p].n; i++) { t3d_indexbuffer_convert((int16_t *)(blob+b[i].idx), b[i].ni); ptris[p] += b[i].ni; } }
    data_cache_hit_writeback_invalidate(d, sz); pblk = malloc(npart*sizeof(void *));
    for (int p = 0; p < npart; p++) pblk[p] = part_record(blob, (Batch *)(blob+pt[p].off), pt[p].n, 0);
    for (int c = 0; c < NCELL; c++) { cfirst[c] = -1; ccount[c] = 0; }
    for (int i = 0; i < nck; i++) { int c = ck[i].cell; if (cfirst[c] < 0) cfirst[c] = i; ccount[c]++; }
    int n = 0; assertf(lv->nsolid < 256, "solids");
    for (int pass = 0; pass < 2; pass++) { n = 0; for (int g = 0; g < GW*GH; g++) { gstart[g] = n; float x = GX0+(g % GW)*2, z = GZ0+(g/GW)*2; for (int i = 0; i < lv->nsolid; i++) { const Solid *s = &lv->solid[i]; if (s->x0 < x+2.7f && s->x1 > x-.7f && s->z0 < z+2.7f && s->z1 > z-.7f) { if (pass) glist[n] = i; n++; } } } gstart[GW*GH] = n; if (!pass) glist = malloc(n); }
    int k = 0; for (int c = 0; c < NXW*NZW; c++) { while (k < nnode && (node[k].x>>4)-NX0 < c/NZW) k++; nstart[c] = k; int x = c/NZW, z = c % NZW, j = k; while (j < nnode && (node[j].x>>4)-NX0 == x && (node[j].z>>4)-NZ0 < z) j++; nstart[c] = k = j; }
    nstart[NXW*NZW] = nnode; world_reset();
}
void world_load(void) {
    map_load(); for (int m = 0; m < M_SOLID; m++) { char n[32]; sprintf(n, "%s.ci4", MATNAME[m]); matspr[m] = load_spr(n); bind_record(m); }
    mworld = malloc_uncached(sizeof(T3DMat4FP)); float R[9]; gfx_rot_y(R, 0); gfx_trs(mworld, R, V3(0, 0, 0), 1/VU);
}
void world_use(int level) {
    if (lv == &LEVEL[level]) return; rspq_wait(); for (int p = 0; p < npart; p++) rspq_block_free(pblk[p]);
    free(pblk); free(ptris); free(pbox); free(glist); flow_free(); nwall = 0; lv = &LEVEL[level]; map_load();
}
void world_reset(void) { memset(door_open, 0, sizeof door_open); memset(door_bought, 0, sizeof door_bought); }

int cell_at(vec3 p) {
    if (gm.train) return C_YARD;
    int best = 0; float bd = 1e9f;
    for (int i = 0; i < lv->ncell; i++) { const Cell *c = &lv->cell[i]; float d = fmaxf(fmaxf(fmaxf(c->x0-p.x, p.x-c->x1), fmaxf(c->z0-p.z, p.z-c->z1)), fmaxf(c->y0-.3f-p.y, p.y-c->y1)); if (d < bd) { bd = d; best = i; } }
    return best;
}

// ------------------------------------------------------------------ collision
static inline float ramp_y(const Ramp *r, float x, float z) { float t = r->xaxis ? (x-r->x0)/(r->x1-r->x0) : (z-r->z0)/(r->z1-r->z0); return r->y0+(r->y1-r->y0)*(r->up > 0 ? t : 1-t); }
static inline bool solid_off(const Solid *s) { return s->door >= 0 && door_open[s->door] > .55f; }
float floor_at(float x, float y, float z) {
    if (gm.train) return train_floor(x, y, z);
    float best = -20; int g = gidx(x, z);
    for (int k = gstart[g]; k < gstart[g+1]; k++) { const Solid *s = &lv->solid[glist[k]]; if (s->y1 <= y+.45f && s->y1 > best && x > s->x0 && x < s->x1 && z > s->z0 && z < s->z1 && s->door < 0) best = s->y1; }
    for (int i = 0; i < lv->nramp; i++) { const Ramp *r = &lv->ramp[i]; if (x > r->x0-.05f && x < r->x1+.05f && z > r->z0-.05f && z < r->z1+.05f) { float q = CLAMPF(ramp_y(r, x, z), r->y0, r->y1); if (q <= y+.45f && q > best) best = q; } }
    return best;
}
bool move_circle(vec3 *p, float r, float h, float step, bool player) {
    if (gm.train) { if (player || p->y > WAGON_Y-.2f) { p->x = CLAMPF(p->x, -1.18f, 1.18f); p->z = CLAMPF(p->z, -4.1f, 3.5f); } return false; }
    bool hit = false;
    for (int it = 0; it < 2; it++) {
        int g = gidx(p->x, p->z); bool any = false;
        for (int k = gstart[g]; k < gstart[g+1]; k++) {
            const Solid *s = &lv->solid[glist[k]]; if (s->y1 <= p->y+step || s->y0 >= p->y+h || solid_off(s)) continue;
            float cx = CLAMPF(p->x, s->x0, s->x1), cz = CLAMPF(p->z, s->z0, s->z1), dx = p->x-cx, dz = p->z-cz, d2 = dx*dx+dz*dz; if (d2 >= r*r) continue;
            any = hit = true;
            if (d2 > 1e-6f) { float d = sqrtf(d2), q = (r-d)/d; p->x += dx*q; p->z += dz*q; }
            else { float a = p->x-s->x0, b = s->x1-p->x, c = p->z-s->z0, e = s->z1-p->z, m = fminf(fminf(a, b), fminf(c, e)); if (m == a) p->x = s->x0-r; else if (m == b) p->x = s->x1+r; else if (m == c) p->z = s->z0-r; else p->z = s->z1+r; }
        }
        // zombies' gaps in the walls are not a way out for the player
        if (player) for (int i = 0; i < lv->nwin; i++) { const Window *w = &WIN[i]; float a = w->xaxis ? p->x : p->z, b = w->xaxis ? p->z : p->x, d = (a-w->p)*w->sign; if (fabsf(b-w->mid) < 1.1f && d > -(r+.2f) && d < 1 && p->y < 3) { float q = w->p-w->sign*(r+.2f); if (w->xaxis) p->x = q; else p->z = q; hit = true; } }
        if (!any) break;
    }
    return hit;
}
float raycast(vec3 o, vec3 d, float maxt, vec3 *n) {
    if (gm.train) return train_cast(o, d, maxt, n);
    float ix = fabsf(d.x) < 1e-6f ? 1e6f : 1/d.x, iy = fabsf(d.y) < 1e-6f ? 1e6f : 1/d.y, iz = fabsf(d.z) < 1e-6f ? 1e6f : 1/d.z, best = maxt; int ax = -1;
    for (int i = 0; i < lv->nsolid; i++) {
        const Solid *s = &lv->solid[i]; float a = (s->x0-o.x)*ix, b = (s->x1-o.x)*ix, t0, t1; if (a > b) { t0 = b; t1 = a; } else { t0 = a; t1 = b; } if (t1 < 0 || t0 > best) continue; int m = 0;
        a = (s->z0-o.z)*iz; b = (s->z1-o.z)*iz; if (a > b) { float t = a; a = b; b = t; } if (a > t0) { t0 = a; m = 2; } if (b < t1) t1 = b; if (t0 > t1 || t0 > best) continue;
        a = (s->y0-o.y)*iy; b = (s->y1-o.y)*iy; if (a > b) { float t = a; a = b; b = t; } if (a > t0) { t0 = a; m = 1; } if (b < t1) t1 = b; if (t0 > t1 || t0 < 0 || t0 >= best || solid_off(s)) continue;
        best = t0; ax = m;
    }
    if (gm.line) best = line_cast(o, d, best, &ax);
    if (n) { *n = V3(0, 0, 0); if (ax >= 0) n->v[ax] = d.v[ax] > 0 ? -1 : 1; }
    return best;
}

// ------------------------------------------------------------------ the walking field: steps to the player from everywhere, spread over several frames
static uint16_t *fd[2], *fq; static int fcur, fh, ft; static bool frun;
static void flow_free(void) { free(fd[0]); free(fd[1]); free(fq); fd[0] = fd[1] = fq = NULL; frun = false; fcur = 0; }
int node_at(vec3 p) {
    if (gm.train) return -1;
    int cx = (int)floorf(p.x*2)-NX0, cz = (int)floorf(p.z*2)-NZ0, best = -1; float bd = 1e9f;
    for (int r = 0; r < 4 && best < 0; r++) for (int dx = -r; dx <= r; dx++) for (int dz = -r; dz <= r; dz++) {
        if (r && abs(dx) != r && abs(dz) != r) continue; int x = cx+dx, z = cz+dz; if (x < 0 || z < 0 || x >= NXW || z >= NZW) continue; int c = x*NZW+z;
        for (int k = nstart[c]; k < nstart[c+1]; k++) { float dy = node[k].y/32.f-p.y; if (dy > .9f || dy < -1.7f) continue; float d = sqf(node[k].x/32.f-p.x)+sqf(node[k].z/32.f-p.z)+dy*dy*2; if (d < bd) { bd = d; best = k; } }
    }
    return best;
}
// The nearest square on this side of whatever stands in between: node_at may pick one across a bench or a railing.
static int node_clear(vec3 p) {
    int n = node_at(p), best = -1; if (gm.train || n < 0) return n; int cx = (int)floorf(p.x*2)-NX0, cz = (int)floorf(p.z*2)-NZ0; float bd = 1e9f;
    for (int dx = -2; dx <= 2; dx++) for (int dz = -2; dz <= 2; dz++) {
        int x = cx+dx, z = cz+dz; if (x < 0 || z < 0 || x >= NXW || z >= NZW) continue; int c = x*NZW+z;
        for (int k = nstart[c]; k < nstart[c+1]; k++) {
            vec3 v = V3(node[k].x/32.f-p.x, 0, node[k].z/32.f-p.z); float dy = node[k].y/32.f-p.y, d = sqrtf(v.x*v.x+v.z*v.z); if (fabsf(dy) > .7f || d+fabsf(dy) >= bd) continue;
            if (d > .05f && raycast(V3(p.x, p.y+.44f, p.z), V3(v.x/d, 0, v.z/d), d, NULL) < d-.01f) continue; bd = d+fabsf(dy); best = k;
        }
    }
    return best >= 0 ? best : n;
}
// Where a body is now, given where it was: pressed against a wall it stays on its own side.
int node_follow(int was, vec3 p) {
    int n = node_at(p); if (n < 0 || was < 0 || n == was) return n < 0 ? was : n;
    if (fabsf(node[n].x/32.f-p.x) <= .25f && fabsf(node[n].z/32.f-p.z) <= .25f) return n;       // standing on a square
    int best = -1; float bd = .8f; for (int i = -1; i < 4; i++) { int a = i < 0 ? was : node[was].nb[i]; if (a < 0) continue; for (int k = -1; k < 4; k++) { int m = k < 0 ? a : node[a].nb[k]; if (m < 0) continue; float d = hypotf(node[m].x/32.f-p.x, node[m].z/32.f-p.z)+fabsf(node[m].y/32.f-p.y)*.5f; if (d < bd) { bd = d; best = m; } } }
    if (best < 0 && node[was].cell < FIRST_EXT && node[n].cell >= FIRST_EXT && fabsf(node[was].x/32.f-p.x)+fabsf(node[was].z/32.f-p.z) < 2.5f) return was;       // nobody leaves through a wall
    return best >= 0 ? best : n;
}
vec3 node_light(vec3 p) { if (gm.train) return train_light(); static vec3 last = {{.8f, .8f, .8f}}; int n = node_at(p); if (n >= 0) last = V3(node[n].r/255.f, node[n].g/255.f, node[n].b/255.f); return last; }
static inline bool node_ok(int n) { return !node[n].door || door_open[node[n].door-1] > .55f; }
void flow_update(vec3 goal, bool finish) {
    if (!fq) { fd[0] = malloc(nnode*2); fd[1] = malloc(nnode*2); fq = malloc(nnode*2); memset(fd[0], 255, nnode*2); }
    if (finish) frun = false;
    do {
        uint16_t *d = fd[!fcur];
        if (!frun) { int s = node_clear(goal); if (s < 0) return; memset(d, 255, nnode*2); d[s] = 0; fq[0] = s; fh = 0; ft = 1; frun = true; if (gm.players > 1 && !gm.duel && !plr(!me)->down) { s = node_clear(plr(!me)->pos); if (s >= 0 && d[s]) { d[s] = 0; fq[ft++] = s; } } }
        int budget = finish ? 1 << 30 : 400;       // the whole map every second or so, from the player outwards
        while (fh < ft && budget--) {
            int n = fq[fh++], v = d[n]+1; const Node *q = &node[n];
            for (int k = 0; k < 4; k++) { int m = q->nb[k]; if (m >= 0 && d[m] == 0xFFFF && node_ok(m)) { d[m] = v; fq[ft++] = m; } }
            if (q->cell < FIRST_EXT) for (int w = 0; w < lv->nwin; w++) if (WIN[w].node_in == n) { int m = WIN[w].node_out; if (d[m] == 0xFFFF) { d[m] = v+4; fq[ft++] = m; } }
        }
        if (fh >= ft) { fcur = !fcur; frun = false; finish = false; }
    } while (finish);
}
int flow_dist(int n) { return fd[fcur] ? fd[fcur][n] : 0xFFFF; }
static bool square_at(vec3 p) { int x = (int)floorf(p.x*2)-NX0, z = (int)floorf(p.z*2)-NZ0; if (x < 0 || z < 0 || x >= NXW || z >= NZW) return false; for (int k = nstart[x*NZW+z]; k < nstart[x*NZW+z+1]; k++) if (fabsf(node[k].y/32.f-p.y) < .7f && node_ok(k)) return true; return false; }
bool flow_dir(int n, vec3 from, vec3 *t) {
    const uint16_t *d = fd[fcur]; if (frun && fd[!fcur][n] != 0xFFFF) d = fd[!fcur];       // the new field is already right wherever it has got to, which is near the player first
    if (d[n] == 0xFFFF) return false; int c = n;
    for (int s = 0; s < 3; s++) {        // a few steps down the slope, as far as a straight line stays on walkable squares
        int best = c, bv = d[c]; for (int k = 0; k < 4; k++) { int m = node[c].nb[k]; if (m >= 0 && d[m] < bv) { bv = d[m]; best = m; } }
        if (best == c) break; if (s) { vec3 e = V3(node[best].x/32.f, node[best].y/32.f, node[best].z/32.f), v = vsub(e, from); float l = sqrtf(v.x*v.x+v.z*v.z); vec3 w = vmul(V3(-v.z, 0, v.x), .2f/fmaxf(l, .1f)); bool ok = true; for (float q = .25f; q < l && ok; q += .25f) { vec3 g = vmad(from, v, q/l); ok = square_at(vadd(g, w)) && square_at(vsub(g, w)); } if (!ok) break; } c = best;
    }
    *t = V3(node[c].x/32.f, node[c].y/32.f, node[c].z/32.f); return true;
}

// ------------------------------------------------------------------ visibility: flood through doorways, shrinking the screen rectangle each time
static Rect vr[NCELL]; static uint8_t vis[NCELL]; static int order[NCELL], norder; static bool skyseen; static Rect skyr;

static bool portal_rect(const Portal *p, const Rect *in, Rect *out) {
    float a = p->xaxis ? cam.pos.x : cam.pos.z, b = p->xaxis ? cam.pos.z : cam.pos.x;
    if (fabsf(a-p->p) < .75f && b > p->a0-.5f && b < p->a1+.5f && cam.pos.y > p->y0-.5f && cam.pos.y < p->y1+.5f) { *out = *in; return true; }
    T3DVec4 c[4]; for (int i = 0; i < 4; i++) { float u = i == 1 || i == 2 ? p->a1 : p->a0, y = i < 2 ? p->y0 : p->y1; vec3 q = p->xaxis ? V3(p->p*RU, y*RU, u*RU) : V3(u*RU, y*RU, p->p*RU); t3d_mat4_mul_vec3(&c[i], &vp.matCamProj, &q); }
    const float W = .08f*RU; Rect r = { 1e9f, 1e9f, -1e9f, -1e9f }; int n = 0;
    for (int i = 0; i < 4; i++) {
        const float *q = c[i].v, *s = c[(i+1) & 3].v; float x, y;
#define ADD(X, Y) x = view.x+((X)*.5f+.5f)*view.w; y = view.y+(.5f-(Y)*.5f)*view.h; r.x0 = fminf(r.x0, x); r.x1 = fmaxf(r.x1, x); r.y0 = fminf(r.y0, y); r.y1 = fmaxf(r.y1, y); n++
        if (q[3] >= W) { ADD(q[0]/q[3], q[1]/q[3]); }
        if ((q[3] >= W) != (s[3] >= W)) { float t = (W-q[3])/(s[3]-q[3]); ADD((q[0]+(s[0]-q[0])*t)/W, (q[1]+(s[1]-q[1])*t)/W); }
    }
    if (!n) return false;
    out->x0 = fmaxf(in->x0, floorf(r.x0)-1); out->y0 = fmaxf(in->y0, floorf(r.y0)-1); out->x1 = fminf(in->x1, ceilf(r.x1)+1); out->y1 = fminf(in->y1, ceilf(r.y1)+1); return out->x0 < out->x1 && out->y0 < out->y1;
}
static void flood(int c, Rect r, int depth, uint32_t path) {
    if (!vis[c]) { vis[c] = 1; vr[c] = r; order[norder++] = c; } else { Rect *v = &vr[c]; v->x0 = fminf(v->x0, r.x0); v->y0 = fminf(v->y0, r.y0); v->x1 = fmaxf(v->x1, r.x1); v->y1 = fmaxf(v->y1, r.y1); }
    if (depth > 6) return;
    for (int i = 0; i < lv->nportal; i++) {
        const Portal *p = &lv->portal[i]; if (p->a != c && p->b != c) continue; int o = p->a == c ? p->b : p->a; if (path >> o & 1) continue; if (p->door >= 0 && door_open[p->door] <= .01f) continue;
        Rect q; if (portal_rect(p, &r, &q)) flood(o, q, depth+1, path | 1u << o);
    }
}
bool world_visible(vec3 p, float r) {
    int c = cell_at(vadd(p, V3(0, .6f, 0))); if (!vis[c]) return false; float x, y, w; vec3 d = vsub(p, cam.pos); if (vdot(d, d) < 4) return true; if (!gfx_project(p, &x, &y, &w)) return false;
    float s = r/w*view.h*vp.matProj.m[1][1]*.5f+2; const Rect *v = &vr[c]; return x+s > v->x0 && x-s < v->x1 && y+s > v->y0 && y-s < v->y1;
}

// Signs, posters and painted windows lie a finger's width off their wall, less than the depth buffer can tell apart across a room, so they
// flickered. Shrinking them a little towards the eye leaves them in the same place on the screen and puts them clearly in front. The scale is
// a whole number of the matrix's 1/65536 steps, or its rounding would shift things by centimetres.
static void near_matrix(void) { const float one = 65536*RU/VU, k = (int)(one*.985f)/one; float R[9]; gfx_rot_y(R, 0); mnear = gfx_mat(); gfx_trs(mnear, R, vmul(cam.pos, 1-k), k/VU); }
static bool on_wall(int m) { return m == M_WINDOW || m == M_POSTERS || m == M_SIGN; }
// What a wall hides: a box is out of sight when one solid wall stands between the camera and all eight of its corners (shadows of
// boxes are convex, so this is exact). Only walls, hedges, train sides and containers count: tall, and filled by what is drawn there.
static uint8_t wall[256]; static const Solid *occ[8]; static int nocc;
static void occluders(void) {
    if (!nwall) for (int i = 0; i < lv->nsolid; i++) { const Solid *s = &lv->solid[i]; if (s->door < 0 && s->y0 < .15f && s->y1 > 2.5f && fmaxf(s->x1-s->x0, s->z1-s->z0) > 2.3f && !(s->y1 < 3.7f && s->y1 > 3.6f)) wall[nwall++] = i; }     // not the engine: its box is wider than its boiler
    float sc[8]; nocc = 0; for (int i = 0; i < nwall; i++) {
        const Solid *s = &lv->solid[wall[i]]; float dx = cam.pos.x-CLAMPF(cam.pos.x, s->x0, s->x1), dz = cam.pos.z-CLAMPF(cam.pos.z, s->z0, s->z1), d = sqrtf(dx*dx+dz*dz); if (d < .1f || d > 26) continue;
        float mx = (s->x0+s->x1)*.5f, mz = (s->z0+s->z1)*.5f, lx = s->x1-s->x0, lz = s->z1-s->z0, r = lx+lz; if ((mx-cam.pos.x)*cam.f.x+(mz-cam.pos.z)*cam.f.z < -r*.5f) continue;
        float q = (fabsf(dz) > .01f ? lx : 0)+(fabsf(dx) > .01f ? lz : 0), k = q/(d+1); int j = nocc < 8 ? nocc++ : 8; for (; j > 0 && sc[j-1] < k; j--) if (j < 8) { sc[j] = sc[j-1]; occ[j] = occ[j-1]; } if (j < 8) { sc[j] = k; occ[j] = s; }
    }
}
static bool blocked(const Solid *s, float x, float y, float z) {     // does the line from the camera to this point pass right through the box, 4 cm in from its faces?
    const float e = .04f; float t0 = 0, t1 = .999f, o[3] = { cam.pos.x, cam.pos.y, cam.pos.z }, d[3] = { x-o[0], y-o[1], z-o[2] }, lo[3] = { s->x0+e, s->y0-(lv->nwin ? 1 : .2f), s->z0+e }, hi[3] = { s->x1-e, s->y1-e, s->z1-e };
    for (int i = 0; i < 3; i++) { if (fabsf(d[i]) < 1e-5f) { if (o[i] < lo[i] || o[i] > hi[i]) return false; continue; } float v = 1/d[i], a = (lo[i]-o[i])*v, b = (hi[i]-o[i])*v; if (a > b) { float t = a; a = b; b = t; } if (a > t0) t0 = a; if (b < t1) t1 = b; if (t0 >= t1) return false; }
    return true;
}
bool world_hidden(vec3 lo, vec3 hi) {
    for (int i = 0; i < nocc; i++) { int k = 0; for (; k < 8; k++) if (!blocked(occ[i], k & 1 ? hi.x : lo.x, k & 2 ? hi.y : lo.y, k & 4 ? hi.z : lo.z)) break; if (k == 8) return true; } return false;
}
// The sky is drawn into a rectangle around where it can be seen from here (16 bytes at the end of the row, see tools/vis.c), not all over the
// picture: behind a wall it costs as much as in the open.
static void trim_sky(void) {
    if (!pvs || !skyseen) return; const uint8_t *s = pvs+vrow-16; const T3DMat4 *m = &vp.matCamProj; float x0 = 1, y0 = 1, x1 = -1, y1 = -1; static float se[17], ce[17];
    if (!ce[1]) for (int i = 0; i < 17; i++) { float e = (i*5-8)*PI/180; se[i] = sinf(e); ce[i] = cosf(e); }
    for (int i = 0; i < 16; i++) {
        int lo = s[i] >> 4, hi = (s[i] & 15)+1; if (lo >= hi) continue; if (lo > 0) lo--; if (hi < 16) hi++; float q[2][12][3]; int n = 8, at = 0;       // a step to spare: the eye is never exactly where the table looked from
        for (int k = 0; k < 8; k++) { int j = k < 4 ? k : 7-k, e = k < 4 ? lo : hi; float a = (i-.15f+j*1.3f/3)*PI/8, c = e == 16 ? .01f : ce[e], x = fm_sinf(a)*c, y = e == 16 ? 1 : se[e], z = fm_cosf(a)*c; for (int r = 0; r < 3; r++) { int h = r == 2 ? 3 : r; q[0][k][r] = m->m[0][h]*x+m->m[1][h]*y+m->m[2][h]*z; } }
        for (int p = 0; p < 4 && n; p++) {
            int o = 0; float (*f)[3] = q[at], (*t)[3] = q[at ^ 1]; const float g = p & 1 ? -1 : 1; const int ax = p >> 1;
            for (int k = 0; k < n; k++) { const float *a = f[k], *b = f[k+1 < n ? k+1 : 0]; float u = a[2]+g*a[ax], v = b[2]+g*b[ax]; if (u >= 0) { t[o][0] = a[0]; t[o][1] = a[1]; t[o++][2] = a[2]; } if ((u >= 0) != (v >= 0)) { float w = u/(u-v); for (int r = 0; r < 3; r++) t[o][r] = a[r]+(b[r]-a[r])*w; o++; } }
            n = o; at ^= 1;
        }
        for (int k = 0; k < n; k++) { const float *a = q[at][k]; if (a[2] < 1e-6f) continue; float x = a[0]/a[2], y = a[1]/a[2]; x0 = fminf(x0, x); x1 = fmaxf(x1, x); y0 = fminf(y0, y); y1 = fmaxf(y1, y); }
    }
    Rect r = { view.x+(x0*.5f+.5f)*view.w-2, view.y+(.5f-y1*.5f)*view.h-2, view.x+(x1*.5f+.5f)*view.w+2, view.y+(.5f-y0*.5f)*view.h+2 };
    skyr.x0 = fmaxf(skyr.x0, r.x0); skyr.y0 = fmaxf(skyr.y0, r.y0); skyr.x1 = fminf(skyr.x1, r.x1); skyr.y1 = fminf(skyr.y1, r.y1); if (skyr.x1 <= skyr.x0+1 || skyr.y1 <= skyr.y0+1) skyseen = false;
}
void world_see(void) {
    if (gm.train) { near_matrix(); memset(vis, 0, sizeof vis); vis[C_YARD] = 1; vr[C_YARD] = skyr = (Rect){ 0, 0, SCRW, SCRH }; norder = nocc = 0; skyseen = true; return; }
    near_matrix(); occluders(); find_view();
    memset(vis, 0, sizeof vis); norder = 0; int c0 = cell_at(cam.pos); Rect FULL = { view.x, view.y, view.x+view.w, view.y+view.h }; if (diag.off & DG_SMALL) FULL = (Rect){ SCRW/4, SCRH/4, SCRW*3/4, SCRH*3/4 }; flood(c0, FULL, 0, 1u << c0); skyseen = false; skyr = (Rect){ 1e9f, 1e9f, -1e9f, -1e9f };
    for (int i = 0; i < norder; i++) if (lv->cell[order[i]].sky) { Rect *v = &vr[order[i]]; skyseen = true; skyr.x0 = fminf(skyr.x0, v->x0); skyr.y0 = fminf(skyr.y0, v->y0); skyr.x1 = fmaxf(skyr.x1, v->x1); skyr.y1 = fmaxf(skyr.y1, v->y1); }
    trim_sky();
}
void world_draw(void) {
    if (diag.off & DG_WORLD || gm.train) return;
    speck = vp.matProj.m[0][0]*vp.matProj.m[1][1]*view.w*view.h*.25f/(view.half ? 12 : gm.line ? .4f : 4);       // pixels to a square unit at distance 1, over what it takes to be worth drawing
    MARK(39); mode_world(); t3d_matrix_push(mworld); bool shade_only = false, close = false;
    for (int i = 0; i < norder; i++) {
        int c = order[i]; const Rect *v = &vr[c]; planes(v); if (cfirst[c] < 0) continue; bool any = false; static uint8_t seen[64], at[64], lv[64]; static float ds[64]; int n = 0;
        for (int k = 0; k < ccount[c] && n < 64; k++) { const Chunk *q = &ck[cfirst[c]+k]; if (!box_seen(q->lo, q->hi)) continue; uint8_t a0 = 0; skip_hidden(q, &a0); if (a0 >= q->n) continue; float d = chunk_dist(q); int j = n++; for (; j > 0 && ds[j-1] > d; j--) { ds[j] = ds[j-1]; seen[j] = seen[j-1]; } ds[j] = d; seen[j] = cfirst[c]+k; }   // nearest first, so that it hides what is behind it
        if (!n) continue; for (int k = 0; k < n; k++) { at[k] = 0; lv[k] = ds[k] > 18 ? 2 : ds[k] > 6 ? 1 : 0; skip_hidden(&ck[seen[k]], &at[k]); }
        for (;;) {       // every visible chunk lists its materials in order, so walk them together and bind each texture once
            int m = 999; for (int k = 0; k < n; k++) { const Chunk *q = &ck[seen[k]]; if (at[k] < q->n && pt[q->first+at[k]].mat < m) m = pt[q->first+at[k]].mat; }
            if (m == 999) break; if (!any) { rdpq_set_scissor(v->x0, v->y0, v->x1, v->y1); any = true; }
            if (on_wall(m) != close) { close = !close; t3d_matrix_pop(1); t3d_matrix_push(close ? mnear : mworld); }
            bool tex = matspr[m] && !(diag.off & DG_FLAT); if (tex) { if (shade_only) { rdpq_sync_pipe(); rdpq_mode_combiner(CB_WORLD); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT); shade_only = false; } }
            else if (!shade_only) { rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,1))); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_end(); t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_CULL_BACK | T3D_FLAG_NO_LIGHT); shade_only = true; }
            for (int l = 0; l < NLV; l++) { bool bound = false; for (int k = 0; k < n; k++) { const Chunk *q = &ck[seen[k]]; if (lv[k] != l) continue;
                while (at[k] < q->n && pt[q->first+at[k]].mat == m) { if (!bound && tex) { rdpq_sync_pipe(); bind_level(m, l); bound = true; } int p = q->first+at[k]++; rspq_block_run(pblk[p]); stat_tris += ptris[p]; skip_hidden(q, &at[k]); } } }
            MARK(m);
        }
    }
    t3d_matrix_pop(1); scissor_full();
}

// ------------------------------------------------------------------ sunset: drawn last, so only the pixels nothing else covered are paid for
#define SK 16
static T3DVertPacked *skyv; static rspq_block_t *skyb, *skyb2;
static void sky_build(void) {
    static const struct { float e; uint8_t c[3]; } S[] = { {-.10f, {214, 138, 104}}, {.02f, {255, 186, 112}}, {.14f, {252, 158, 104}}, {.34f, {214, 124, 124}}, {.70f, {128, 104, 150}}, {1.5708f, {76, 84, 142}} };
    int nr = ARRAY_LEN(S); skyv = malloc_uncached(sizeof(T3DVertPacked)*((SK+1)*nr+4*(SK+1)*2)/2+64); float sa = atan2f(SUNDIR[0], SUNDIR[2]); const float D = 60;
    for (int j = 0; j < nr; j++) for (int i = 0; i <= SK; i++) { float a = i*2*PI/SK, k = fmaxf(0, fm_cosf(a-sa)); k = k*k*(1-j/(float)nr); vec3 p = V3(sinf(a)*cosf(S[j].e)*D, sinf(S[j].e)*D, cosf(a)*cosf(S[j].e)*D); quad_vert(skyv, j*(SK+1)+i, p, 0, 0, color_to_packed32(RGBA32((int)CLAMPF(S[j].c[0]*(.80f+.34f*k), 0, 255), (int)CLAMPF(S[j].c[1]*(.80f+.36f*k), 0, 255), (int)CLAMPF(S[j].c[2]*(.92f+.05f*k), 0, 255), 255))); }
    T3DVertPacked *w = skyv+((SK+1)*nr+1)/2+1;
    for (int i = 0; i <= SK; i++) { float a = i*2*PI/SK; float x = sinf(a)*52, z = cosf(a)*52, k = fmaxf(0, fm_cosf(a-sa)); uint32_t c = color_to_packed32(RGBA32(116+(int)(70*k), 76+(int)(28*k), 92, 255)); quad_vert(w, i*2, V3(x, 9.5f, z), i*32, 0, c); quad_vert(w, i*2+1, V3(x, -2, z), i*32, 31, c);
}
    // The band with clouds in it is drawn once, sky and cloud mixed in the same pass: nothing under it, and no reading back of the picture.
    T3DVertPacked *cv = w+SK+1; for (int j = 0; j < 3; j++) for (int i = 0; i <= SK; i++) { int n = (j+2)*(SK+1)+i; const T3DVertPacked *o = &skyv[n>>1]; const int16_t *p = n & 1 ? o->posB : o->posA; quad_vert(cv, j*(SK+1)+i, V3(p[0]/(float)VU, p[1]/(float)VU, p[2]/(float)VU), i*32, 63*(.70f-S[j+2].e)/.56f, n & 1 ? o->rgbaB : o->rgbaA); }
    rspq_block_begin(); for (int j = 0; j < nr-1; j += 2) { if (j == 2) continue; int rows = j+2 < nr ? 3 : 2; t3d_vert_load((T3DVertPacked *)((uint8_t *)skyv+j*(SK+1)*16-(j*(SK+1) & 1)*16), 0, rows*(SK+1)+1); int o = j*(SK+1) & 1; for (int r = 0; r < rows-1; r++) for (int i = 0; i < SK; i++) { int a = o+r*(SK+1)+i, b = a+SK+1; t3d_tri_draw(a, a+1, b+1); t3d_tri_draw(a, b+1, b); } t3d_tri_sync(); } skyb = rspq_block_end();
    rspq_block_begin(); t3d_vert_load(cv, 0, (SK+1)*3+1); for (int j = 0; j < 2; j++) for (int i = 0; i < SK; i++) { int a = j*(SK+1)+i, b = a+SK+1; t3d_tri_draw(a, a+1, b+1); t3d_tri_draw(a, b+1, b); } t3d_tri_sync(); skyb2 = rspq_block_end();
    rspq_block_begin(); t3d_vert_load(w, 0, (SK+1)*2); for (int i = 0; i < SK; i++) { t3d_tri_draw(i*2, i*2+1, i*2+3); t3d_tri_draw(i*2, i*2+3, i*2+2); } t3d_tri_sync(); mblk[M_ICON] = rspq_block_end();
}
void world_draw_sky(void) {
    if (!skyv) sky_build(); if (!skyseen) return; T3DMat4FP *m = gfx_mat(); float R[9]; gfx_rot_y(R, 0); gfx_trs(m, R, V3(cam.pos.x, cam.pos.y*.6f, cam.pos.z), 1/VU);
    rdpq_set_scissor(skyr.x0, skyr.y0, skyr.x1, skyr.y1); t3d_matrix_push(m); t3d_fog_set_enabled(false); t3d_state_set_vertex_fx(T3D_VERTEX_FX_NONE, 0, 0);
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER_SHADE); rdpq_mode_blender(0); rdpq_mode_fog(0); rdpq_mode_zbuf(true, false); rdpq_mode_zmode(ZMODE_STANDARD); rdpq_mode_antialias(AA_NONE); rdpq_mode_alphacompare(0); rdpq_mode_mipmap(MIPMAP_NONE, 0); rdpq_mode_tlut(TLUT_NONE); rdpq_mode_end();
    t3d_state_set_drawflags(T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT); rspq_block_run(skyb);
    const rdpq_texparms_t wrap = { .s.repeats = REPEAT_INFINITE, .t.repeats = 1 };
    rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((PRIM,SHADE,TEX0,SHADE), (0,0,0,1))); rdpq_set_prim_color(RGBA32(255, 206, 172, 255)); rdpq_mode_end(); rdpq_sprite_upload(TILE0, spr[SP_CLOUDS], &wrap); t3d_state_set_drawflags(T3D_FLAG_TEXTURED | T3D_FLAG_SHADED | T3D_FLAG_DEPTH | T3D_FLAG_NO_LIGHT); rspq_block_run(skyb2);
    t3d_matrix_pop(1);
    vec3 sun = V3(cam.pos.x+SUNDIR[0]*50, cam.pos.y+SUNDIR[1]*50*.5f, cam.pos.z+SUNDIR[2]*50); bb_begin(SP_GLOW, BL_ADD); bb_draw(sun, 12, 12, 0, RGBA32(255, 170, 90, 200)); bb_draw(sun, 4.4f, 4.4f, 0, RGBA32(255, 246, 210, 255)); bb_end();
    t3d_matrix_push(m); rdpq_sync_pipe(); rdpq_mode_begin(); rdpq_mode_combiner(RDPQ_COMBINER1((0,0,0,SHADE), (0,0,0,TEX0))); rdpq_mode_blender(0); rdpq_mode_alphacompare(110); rdpq_mode_end(); rdpq_sprite_upload(TILE0, spr[SP_SKYLINE], &wrap); rspq_block_run(mblk[M_ICON]); t3d_matrix_pop(1);
    scissor_full();
}
