// 512 bytes of cartridge EEPROM, checksummed.
#include "game.h"
Save sv;
#define MAGIC 0x41503634
static_assert(sizeof(Save) <= 504, "save too big");
static_assert(offsetof(Save, best) == 68, "layout must keep older saves valid");
static const eepfs_entry_t files[] = { { "/apex.sav", sizeof(Save) } };
static bool ok;
static uint32_t sum(const Save *s) { uint32_t h = 2166136261u; const uint8_t *p = (const uint8_t *)s; for (size_t i = 0; i < offsetof(Save, check); i++) h = (h^p[i])*16777619u; return h; }

static void defaults(void) {
    memset(&sv, 0, sizeof sv); sv.magic = MAGIC; sv.credits = 10000; sv.owned = 0; sv.cur = 0;
    sv.opt_auto = sv.opt_abs = sv.opt_tcs = sv.opt_assist = sv.opt_wide = 1; sv.opt_music = 6; sv.opt_sfx = 9;
}
void save_load(void) {
    ok = eeprom_present() != EEPROM_NONE && eepfs_init(files, 1) == EEPFS_ESUCCESS;
    if (ok && !eepfs_verify_signature()) eepfs_wipe();
    if (!ok || eepfs_read("/apex.sav", &sv, sizeof sv) != EEPFS_ESUCCESS || sv.magic != MAGIC || sv.check != sum(&sv)) defaults();
}
void save_write(void) { sv.check = sum(&sv); if (ok) eepfs_write("/apex.sav", &sv, sizeof sv); }
