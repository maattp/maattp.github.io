// The crash page: everything needed to find the cause fits on one photograph. The first Z press moves on to libdragon's own pages.
#include "game.h"
#include <exception.h>
#include <graphics.h>
extern joypad_inputs_t joypad_read_n64_inputs(joypad_port_t port);
extern char __text_start[], __text_end[];
#define REG(a) (*(volatile uint32_t *)(a))
static surface_t page; static int row;
static void line(const char *f, ...) { char b[48]; va_list a; va_start(a, f); vsnprintf(b, 37, f, a); va_end(a); graphics_draw_text(&page, 18, 14+row++*9, b); }
static void wipe(void) { for (int i = 0; i < SCRW*SCRH/2; i++) ((volatile uint32_t *)page.buffer)[i] = 0x00130013; graphics_set_color(0xFFFFFFFF, 0); }
static void show(void) { REG(0xA4400000) = (REG(0xA4400000) & ~3) | 2; REG(0xA4400008) = SCRW; REG(0xA4400004) = PhysicalAddr(page.buffer); }
static bool in_ram(uint32_t a) { return a >= 0x80000000 && a < 0x80800000-4 && !(a & 3); }
static void on_crash(exception_t *e) {
    static bool again; if (again) exception_default_handler(e); again = true;
    uint32_t bad = C0_BADVADDR(), sp_at = REG(0xA4040004), pi_at = REG(0xA4600000), si_at = REG(0xA4800000), dp_at = REG(0xA4100008), ai_at = REG(0xA4500000), sst = REG(0xA4040010);     // where each chip was last writing
    REG(0xA4040010) = 2; REG(0xA430000C) = 0x555;      // stop the signal processor, mask every interrupt
    const reg_block_t *r = e->regs; uint32_t sp = r->sp; for (int i = 0; i < SCRW*SCRH/2; i++) ((volatile uint32_t *)page.buffer)[i] = 0x00130013;
    graphics_set_color(0xFFFFFFFF, 0); line("BOILOVER V%d CRASH  FRAME %d", BUILD, frame_no); line("%.36s", e->info ? e->info : "?");
    line("PC %08lX RA %08lX SP %08lX", r->epc, (uint32_t)r->ra, sp); line("AT %08lX CR %08lX SR %08lX", bad, r->cr, r->sr);
    line("RSP%06lX PI%06lX SI%06lX %04lX", sp_at & 0xFFFFFF, pi_at & 0xFFFFFF, si_at & 0xFFFFFF, sst & 0xFFFF); line("RDP%06lX AI%06lX", dp_at & 0xFFFFFF, ai_at & 0xFFFFFF);
    for (int i = 0; i < 32; i += 4) line("%08lX %08lX %08lX %08lX", (uint32_t)r->gpr[i], (uint32_t)r->gpr[i+1], (uint32_t)r->gpr[i+2], (uint32_t)r->gpr[i+3]);
    line("STACK FROM SP-48"); uint32_t a = (sp & ~7)-48; for (int i = 0; i < 6; i++, a += 16) if (in_ram(a) && in_ram(a+12)) line("%08lX %08lX %08lX %08lX", REG(a), REG(a+4), REG(a+8), REG(a+12)); else line("-");
    char b[40] = ""; int n = 0, l = 0; line("CALLS"); for (a = sp & ~7; n < 8 && in_ram(a) && a < sp+4096; a += 4) { uint32_t v = REG(a); if (v < (uint32_t)__text_start || v >= (uint32_t)__text_end || (v & 3)) continue; l += sprintf(b+l, "%08lX ", v); if (++n % 4 == 0) { line("%s", b); l = 0; b[0] = 0; } } if (l) line("%s", b);
    show(); for (bool up = false;;) { wait_ms(30); bool z = false; for (int i = 0; i < 4; i++) z |= joypad_read_n64_inputs(i).btn.z; if (!z) up = true; else if (up) exception_default_handler(e); }
}
// libdragon calls these when the RSP or RDP has made no progress for 200 ms, and when a check fails. Its own pages close the display first, which in Build 2 left
// nothing but a black screen. This one shows where the RDP stopped (the words before the arrow are the last commands it read) and how far the benchmark came.
static void stopped(const char *what, const char *file, int line_no) {
    static bool again; if (again) for (;;) {} again = true; uint32_t d[8], s[8]; for (int i = 0; i < 7; i++) { d[i] = REG(0xA4100000+i*4); s[i] = REG(0xA4040000+i*4); } wait_ms(20); uint32_t now = REG(0xA4100008);
    REG(0xA4040010) = 2; REG(0xA4500008) = 0; wipe(); const char *f = strrchr(file ? file : "?", '/'); line("BOILOVER V%d STOPPED  FRAME %d", BUILD, frame_no); line("%.36s", what); line("%.24s:%d", f ? f+1 : file ? file : "?", line_no);
    line("RSP ST %04lX PC %03lX", s[4] & 0xFFFF, REG(0xA4080000) & 0xFFF); line("RDP ST %04lX %s", d[3] & 0xFFFF, now == d[2] ? "NOT MOVING" : "MOVING"); line("START %06lX END %06lX AT %06lX", d[0] & 0xFFFFFF, d[1] & 0xFFFFFF, d[2] & 0xFFFFFF);
    uint32_t a = (d[2] & 0x7FFFF8)-48; if ((d[2] & 0xFFFFFF) >= 48) for (int i = 0; i < 4; i++, a += 16) { volatile uint32_t *q = (void *)(0xA0000000+a); line("%c%08lX %08lX %08lX %08lX", i == 3 ? '>' : ' ', q[0], q[1], q[2], q[3]); }
    diag_page(line); debugf("STOPPED %s %s:%d dp=%lx\n", what, file ? file : "?", line_no, d[3]); show(); for (;;) {}
}
void __wrap___rsp_crash(const char *file, int line_no, const char *func, const char *msg, ...) { disable_interrupts(); stopped("GRAPHICS OR SOUND CHIP STUCK", file, line_no); }
void __wrap_debug_assert_func_f(const char *file, int line_no, const char *func, const char *expr, const char *msg, ...) { disable_interrupts(); char b[64]; va_list a; va_start(a, msg); if (msg) vsnprintf(b, sizeof b, msg, a); else snprintf(b, sizeof b, "%s", expr ? expr : "?"); va_end(a); stopped(b, file, line_no); }
void crash_init(void) { page = surface_make_linear(malloc_uncached(SCRW*SCRH*2), FMT_RGBA16, SCRW, SCRH); register_exception_handler(on_crash); }
