// 512 bytes of cartridge EEPROM, checksummed.
#include "game.h"
Save sv;
#define MAGIC 0x41503634
static_assert(sizeof(Save) <= 504, "save too big");
static_assert(offsetof(Save, best) == 68, "layout must keep older saves valid");
static const eepfs_entry_t files[] = { { "/apex.sav", sizeof(Save) } };
static bool ok;
// What came later sits in the free end of the chip, outside the file system: older saves stay valid, and older ROMs leave it alone.
#define MORE_AT 384
#define MORE_MAGIC 0x4D4F5236
static SaveMore more; static_assert(8+sizeof(Save)+8 <= MORE_AT && MORE_AT+sizeof(SaveMore) <= 512 && sizeof(SaveMore) % 8 == 0, "no room");
int *save_best(int t) { return t < 4 ? &sv.best[t] : &more.best[t-4]; }
uint8_t *save_bestcar(int t) { return t < 4 ? &sv.bestcar[t] : &more.bestcar[t-4]; }
uint8_t *save_cup(int e) { return e < 8 ? &sv.cup[e] : &more.cup[e-8]; }
static uint32_t sum(const void *s, size_t n) { uint32_t h = 2166136261u; const uint8_t *p = s; for (size_t i = 0; i < n; i++) h = (h^p[i])*16777619u; return h; }

static void defaults(void) {
    memset(&sv, 0, sizeof sv); sv.magic = MAGIC; sv.credits = 10000; sv.owned = 0; sv.cur = 0;
    sv.opt_auto = sv.opt_abs = sv.opt_tcs = sv.opt_assist = sv.opt_wide = 1; sv.opt_music = 6; sv.opt_sfx = 9;
}
void save_load(void) {
    ok = eeprom_present() != EEPROM_NONE && eepfs_init(files, 1) == EEPFS_ESUCCESS;
    if (ok && !eepfs_verify_signature()) eepfs_wipe();
    if (!ok || eepfs_read("/apex.sav", &sv, sizeof sv) != EEPFS_ESUCCESS || sv.magic != MAGIC || sv.check != sum(&sv, offsetof(Save, check))) defaults();
    if (ok) eeprom_read_bytes(&more, MORE_AT, sizeof more);
    if (!ok || more.magic != MORE_MAGIC || more.check != sum(&more, offsetof(SaveMore, check))) { memset(&more, 0, sizeof more); more.magic = MORE_MAGIC; }
}
void save_write(void) {
    sv.check = sum(&sv, offsetof(Save, check)); more.check = sum(&more, offsetof(SaveMore, check));
    if (ok) { eepfs_write("/apex.sav", &sv, sizeof sv); eeprom_write_bytes(&more, MORE_AT, sizeof more); }
}
