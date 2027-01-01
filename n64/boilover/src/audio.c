// A few voices at 22 kHz: every playing channel costs processor time, so quiet sounds are not started and the oldest, quietest one gives way.
#include "game.h"
enum { CH_MUS, CH_LP, CH_FX = CH_LP+LP_N, NFX = 7, CH_N = CH_FX+NFX };
static wav64_t snd[S_N], lw[LP_N], mus; static bool music, lon[LP_N]; static int cur = -1; static float cv[NFX], duck = 1; static uint32_t ct[NFX];
static const char *N[] = { "pick", "put", "add", "chop0", "chop1", "chop2", "chopped", "pour", "throw", "catch", "land", "dash", "step0", "step1", "deny", "trash", "serve0", "serve1", "serve2", "serve3", "wrong", "order", "lost", "done", "warn", "ignite", "out", "fall", "splash", "boing", "back", "honk", "vent", "wash", "washed", "plate", "spout",
    "count", "go", "tick", "whistle", "star0", "star1", "star2", "move", "ok", "cancel", "join", "coin", "win", "lose" };
static_assert(ARRAY_LEN(N) == S_VOICE, "sound names");
static const char *LN[LP_N] = { "sizzle", "boil", "fire", "spray" }, *M[MUS_N] = { "menu", "diner", "ship", "street", "ice", "lava", "space" };
void snd_init(void) {
    audio_init(22050, AUDIO_INIT_LATENCY_MS(100)); mixer_init(CH_N); char b[32]; for (int i = 0; i < S_N; i++) { if (i < S_VOICE) sprintf(b, "rom:/%s.wav64", N[i]); else sprintf(b, "rom:/v%d_%s.wav64", (i-S_VOICE)/3, (const char *[]){ "hey", "ouch", "yay" }[(i-S_VOICE)%3]); wav64_open(&snd[i], b); }
    for (int i = 0; i < LP_N; i++) { sprintf(b, "rom:/%s.wav64", LN[i]); wav64_open(&lw[i], b); wav64_set_loop(&lw[i], true); } mixer_set_vol(.9f);
}
static void mus_vol(void) { if (music) { float v = sv.music/10.f*.62f*duck; mixer_ch_set_vol(CH_MUS, v, v); } }
int snd_dry;        // times the speaker had run out when we came to fill it
void snd_update(void) { static bool up; if (up && !(*(volatile uint32_t *)0xA450000C & 0x40000000)) snd_dry++; up = true; mus_vol(); mixer_try_play(); }
static void start(int id, float l, float r) {
    if (diag.off & DG_SOUND) return; float v = fmaxf(l, r); if (v < .02f) return; int b = -1; float bs = 1e9f; for (int i = 0; i < NFX; i++) { if (!mixer_ch_playing(CH_FX+i)) { b = i; bs = -1; break; } float s = cv[i]-(frame_no-ct[i])*.02f; if (s < bs) { bs = s; b = i; } }
    if (bs > v) return; float k = sv.sfx/10.f; wav64_play(&snd[id], CH_FX+b); mixer_ch_set_vol(CH_FX+b, fminf(1, l)*k, fminf(1, r)*k); cv[b] = v; ct[b] = frame_no;
}
void snd_play(int id, float vol) { start(id, vol*.8f, vol*.8f); }
void snd_at(int id, float x, float vol) { if (su.demo) return; float p = CLAMPF((x-cam.at.x)/9, -.6f, .6f); start(id, vol*.8f*(1-p), vol*.8f*(1+p)); }
void snd_loop(int i, float v) {
    if (diag.off & DG_SOUND) v = 0; v *= sv.sfx/10.f; if (v < .01f) { if (lon[i]) { mixer_ch_stop(CH_LP+i); lon[i] = false; } return; } if (!lon[i]) { wav64_play(&lw[i], CH_LP+i); lon[i] = true; } mixer_ch_set_vol(CH_LP+i, v, v);
}
void snd_duck(float to) { duck = to; }
void snd_music(int id, bool hurry) {
    if (diag.off & DG_SOUND) id = -1; int k = id < 0 ? -1 : id*2+hurry; if (k == cur) return; if (music) { mixer_ch_stop(CH_MUS); wav64_close(&mus); music = false; } cur = k; if (id < 0) return;
    char b[32]; sprintf(b, "rom:/%s%s.wav64", M[id], hurry && id ? "_h" : ""); wav64_open(&mus, b); wav64_set_loop(&mus, true); wav64_play(&mus, CH_MUS); music = true; mus_vol();
}
void snd_stop_all(void) { for (int i = 0; i < LP_N; i++) lon[i] = false; for (int i = 1; i < CH_N; i++) mixer_ch_stop(i); }
