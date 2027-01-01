// Settings, trophies and best times in the cartridge's 512 bytes of EEPROM.
#include "game.h"
Save sv; bool sv_ok;
#define MAGIC 0x5747
_Static_assert(sizeof(Save) <= 512, "save");
static uint16_t sum(const Save *s) { const uint8_t *b = (const uint8_t *)s; uint32_t a = 0x1234; for (unsigned i = 0; i < offsetof(Save, sum); i++) a = a*31+b[i]; return a ^ a>>16; }
void save_load(void) {
    sv_ok = eeprom_present() != EEPROM_NONE; if (sv_ok) eeprom_read_bytes((uint8_t *)&sv, 0, sizeof sv);
    if (!sv_ok || sv.magic != MAGIC || sv.sum != sum(&sv)) { memset(&sv, 0, sizeof sv); sv.magic = MAGIC; sv.wide = 1; sv.music = 6; sv.sfx = 8; sv.rumble = 1; sv.cls = 1; sv.players = 1; for (int i = 0; i < NV; i++) { sv.drv[i] = i; sv.body[i] = i; } save_store(); }
}
void save_store(void) { sv.sum = sum(&sv); if (sv_ok) eeprom_write_bytes((const uint8_t *)&sv, 0, sizeof sv); }
