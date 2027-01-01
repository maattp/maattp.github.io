// When the RDP gets stuck, libdragon's crash screen names the registers but not the commands it was working on, and an emulator never
// gets stuck. This page comes first, for half a minute: a photograph of it shows what the chip was doing.
#include "game.h"
#include <stdarg.h>
#include <rdpq_constants.h>

extern void *rspq_rdp_dynamic_buffers[2];
void __real___rsp_crash(const char *file, int line, const char *func, const char *msg, ...);

static void page(const uint32_t dp[8]) {
    uint32_t cur = dp[2] & 0x7FFFF8, base = 0;
    for (int i = 0; i < 2; i++) { uint32_t b = PhysicalAddr(rspq_rdp_dynamic_buffers[i]); if (cur >= b && cur-b <= RDPQ_DYNAMIC_BUFFER_SIZE) base = b; }
    console_init(); console_set_debug(false); console_set_render_mode(RENDER_MANUAL); console_clear();
    printf("APEX 64  BUILD %d   GRAPHICS CHIP STOPPED\nPlease photograph this page. More follows in 30 s.\n\n", BUILD);
    printf("frame %d  %s s %.1f d %.1f v %.1f\n", frame_no, trk.inf ? trk.inf->name : "-", rc[0].p.tp.s, rc[0].p.tp.d, rc[0].p.u);
    printf("cam %.1f %.1f %.1f to %.1f %.1f %.1f\n", cam.pos.x, cam.pos.y, cam.pos.z, cam.target.x, cam.target.y, cam.target.z);
    printf("start %06lx end %06lx now %06lx st %03lx\n", dp[0] & 0xFFFFFF, dp[1] & 0xFFFFFF, dp[2] & 0xFFFFFF, dp[3]);
    printf("buffers %06lx %06lx  offset %lx\n\n", PhysicalAddr(rspq_rdp_dynamic_buffers[0]), PhysicalAddr(rspq_rdp_dynamic_buffers[1]), base ? cur-base : 0);
    // the marked row is where the chip had read to; what it was working on lies in the rows before
    volatile uint32_t *w = (volatile uint32_t *)(0xA0000000 | cur);
    for (int r = -15; r < 3; r++) {
        printf("%c%4d ", r == 0 ? '>' : ' ', r*24);
        for (int k = 0; k < 3; k++) { uint32_t a = cur+r*24+k*8; if (a < 0x800000-8) printf("%08lx%08lx ", w[r*6+k*2], w[r*6+k*2+1]); }
        printf("\n");
    }
    console_render();
}

void __wrap___rsp_crash(const char *file, int line, const char *func, const char *msg, ...) {
    uint32_t dp[8]; for (int i = 0; i < 4; i++) dp[i] = ((volatile uint32_t *)0xA4100000)[i];
    char b[128] = ""; if (msg) { va_list a; va_start(a, msg); vsnprintf(b, sizeof b, msg, a); va_end(a); }
    static bool again; bool stuck = dp[3] & 0x40 && !again; again = true;
    for (int i = 0; i < 20 && stuck; i++) { wait_ms(5); if (((volatile uint32_t *)0xA4100000)[2] != dp[2]) stuck = false; }
    if (stuck) { page(dp); wait_ms(30000); }
    __real___rsp_crash(file, line, func, "%s", b);
    __builtin_unreachable();
}
