// Few channels on purpose: every playing channel costs time in every frame.
#include "game.h"
enum { CH_MUS, CH_ENG, CH_WIND, CH_SKID, CH_FX, CH_FX2, CH_N };
static wav64_t eng, wind, skid, mus, fx[S_N]; static int cur = -1, nfx; static bool live[CH_N];
static const char *FN[S_N] = {"move", "ok", "back", "beep", "go", "gate", "finish", "medal", "boost", "land", "hit"};
static void open(wav64_t *w, const char *n, bool loop) { char b[40]; sprintf(b, "rom:/%s.wav64", n); wav64_open(w, b); if (loop) wav64_set_loop(w, true); }
void snd_init(void) {
    audio_init(22050, AUDIO_INIT_LATENCY_MS(80)); mixer_init(CH_N); for (int i = 0; i < S_N; i++) open(&fx[i], FN[i], false);
    open(&eng, "engine", true); open(&wind, "wind", true); open(&skid, "skid", true); mixer_ch_set_limits(CH_ENG, 16, 64000, 0); mixer_ch_set_limits(CH_WIND, 16, 32000, 0); mixer_ch_set_limits(CH_SKID, 16, 32000, 0); mixer_set_vol(.9f);
}
void snd_update(void) { mixer_try_play(); }
void snd_play(int id, float v) { if (off & OFF_SOUND) return; int c = CH_FX+(nfx++ & 1); wav64_play(&fx[id], c); v *= sv.sfx/10.f; mixer_ch_set_vol(c, v, v); }
void snd_music(int id) {
    if (id != cur) { if (cur >= 0) { mixer_ch_stop(CH_MUS); wav64_close(&mus); } cur = id; if (id >= 0) { char b[16]; sprintf(b, "music%d", id); open(&mus, b, true); if (sv.music) wav64_play(&mus, CH_MUS); live[CH_MUS] = sv.music; } }
    if (cur < 0) return;
    if (!sv.music && live[CH_MUS]) { mixer_ch_stop(CH_MUS); live[CH_MUS] = false; } else if (sv.music && !live[CH_MUS]) { wav64_play(&mus, CH_MUS); live[CH_MUS] = true; }
    mixer_ch_set_vol(CH_MUS, sv.music*.075f, sv.music*.075f);
}
static void loop(int c, wav64_t *w, float v, float f) {      // a loop too quiet to hear is stopped, not muted
    v *= sv.sfx/10.f; if (v < .015f || off & OFF_SOUND) { if (live[c]) { mixer_ch_stop(c); live[c] = false; } return; }
    if (!live[c]) { wav64_play(w, c); live[c] = true; } mixer_ch_set_vol(c, v, v); mixer_ch_set_freq(c, fminf(f, c == CH_ENG ? 63000 : 31500));
}
void snd_quiet(void) { loop(CH_ENG, &eng, 0, 0); loop(CH_WIND, &wind, 0, 0); loop(CH_SKID, &skid, 0, 0); }
void snd_car(const Car *c, bool gas) {
    static float v, r; float u = fabsf(dot(c->v, c->f)), g = u/19; int k = g > 4 ? 4 : (int)g; float rpm = k == 4 ? .62f+(g-4)*.16f : k ? .55f+(g-k)*.45f : .28f+g*.72f;      // five gears you can hear
    if (!c->gnd) rpm += .12f; r += (rpm-r)*.3f; v += ((gas ? .42f : .2f)-v)*.2f;
    loop(CH_ENG, &eng, v, clampf(r, .2f, 1.5f)*40000); loop(CH_WIND, &wind, clampf((u-35)/90, 0, .5f), 16000+u*90); float s = fabsf(c->slip);
    loop(CH_SKID, &skid, c->gnd ? fmaxf(c->drift ? clampf(s/16, 0, .4f) : clampf((s-5)/40, 0, .2f), c->scrape*.4f) : 0, 19000+s*150);
}
