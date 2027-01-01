// Times, settings and best-run ghosts in the cartridge's 32 KB SRAM.
#include "game.h"
Save sv; bool sv_ok;
#define MAGIC (0x48590000 | PHYS_VER)
#define GOFF(t) (512+(t)*GSZ)
#define GSZ 1600
_Static_assert(sizeof(Save) <= 512, "save"); _Static_assert(sizeof(Ghost) <= GSZ && GOFF(NTRK) <= 32768, "ghost");
static uint8_t buf[GSZ] __attribute__((aligned(16)));
void save_load(void) {
    sram_init(); sram_read(buf, 0, 512); memcpy(&sv, buf, sizeof sv);
    if (sv.magic != MAGIC) {
        bool ours = (sv.magic & 0xFFFF0000) == (MAGIC & 0xFFFF0000); Save d = { .magic = MAGIC, .wide = 1, .music = 6, .sfx = 8, .ghost = 3 };
        if (ours) { d.wide = sv.wide; d.music = sv.music; d.sfx = sv.sfx; d.ghost = sv.ghost; d.readout = sv.readout; }
        sv = d; save_store();
    }
    sram_read(buf, 0, 512); sv_ok = !memcmp(buf, &sv, sizeof sv);       // did it stay written?
}
void save_store(void) { memset(buf, 0, 512); memcpy(buf, &sv, sizeof sv); sram_write(buf, 0, 512); }
void ghost_load(int t, Ghost *g) { sram_read(buf, GOFF(t), sizeof buf); memcpy(g, buf, sizeof *g); if (!sv.best[t] || g->n > GMAX || g->n < 4 || g->stride < 8 || g->stride > 64) g->n = 0; }
void ghost_store(int t, const Ghost *g) { memset(buf, 0, sizeof buf); memcpy(buf, g, sizeof *g); sram_write(buf, GOFF(t), sizeof buf); }
