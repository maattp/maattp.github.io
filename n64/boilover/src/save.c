// 512 bytes of cartridge EEPROM, checksummed.
#include "game.h"
Save sv;
#define MAGIC 0x424F4C31
static_assert(sizeof(Save) <= 504, "save too big");
static const eepfs_entry_t files[] = { { "/boil.sav", sizeof(Save) } };
static bool ok;
static uint32_t sum(const Save *s) { uint32_t h = 2166136261u; const uint8_t *p = (const uint8_t *)s; for (size_t i = 0; i < offsetof(Save, check); i++) h = (h^p[i])*16777619u; return h; }
static void defaults(void) { memset(&sv, 0, sizeof sv); sv.magic = MAGIC; sv.wide = 1; sv.music = 7; sv.sfx = 9; sv.rumble = 1; sv.cpu = 1; for (int i = 0; i < 4; i++) sv.last[i] = i; }
void save_load(void) {
    ok = eeprom_present() != EEPROM_NONE && eepfs_init(files, 1) == EEPFS_ESUCCESS; if (ok && !eepfs_verify_signature()) eepfs_wipe();
    if (!ok || eepfs_read("/boil.sav", &sv, sizeof sv) != EEPFS_ESUCCESS || sv.magic != MAGIC || sv.check != sum(&sv)) defaults();
}
void save_write(void) { sv.check = sum(&sv); if (ok) eepfs_write("/boil.sav", &sv, sizeof sv); }
