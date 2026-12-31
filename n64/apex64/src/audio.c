// Engine, tyres, wind, effects and streamed music.
#include "game.h"
enum { CH_MUS = 0, CH_ON = 2, CH_OFF, CH_RIV, CH_SKID, CH_WIND, CH_ROUGH, CH_SFX, CH_SFX2, CH_N };
static wav64_t on, off, riv, skid, wind, rough, mus, sfx[SFX_COUNT];
static bool eng, music; static int nsfx, cur_mus = -1;
static const char *sfn[SFX_COUNT] = { "move", "ok", "back", "beep", "go", "hit", "shift", "blow", "cash" };
#define REF_RPM 4000.0f

static void open_loop(wav64_t *w, const char *n) { char b[40]; sprintf(b, "rom:/%s.wav64", n); wav64_open(w, b); wav64_set_loop(w, true); }

void snd_init(void) {
    audio_init(22050, AUDIO_INIT_LATENCY_MS(110)); mixer_init(CH_N);
    for (int i = 0; i < SFX_COUNT; i++) { char b[40]; sprintf(b, "rom:/%s.wav64", sfn[i]); wav64_open(&sfx[i], b); }
    open_loop(&skid, "skid"); open_loop(&wind, "wind"); open_loop(&rough, "rough");
    for (int c = CH_ON; c <= CH_SKID; c++) mixer_ch_set_limits(c, 16, c < CH_SKID ? 62000 : 32000, 0);
    mixer_set_vol(.9f);
}
void snd_update(void) { mixer_try_play(); }
void snd_sfx(int id, float vol) { int c = CH_SFX+(nsfx++ & 1); wav64_play(&sfx[id], c); mixer_ch_set_vol(c, vol*sv.opt_sfx/10.f, vol*sv.opt_sfx/10.f); }

void snd_music(int id) {
    if (id == cur_mus) { if (music) mixer_ch_set_vol(CH_MUS, sv.opt_music/10.f, sv.opt_music/10.f); return; }
    if (music) { mixer_ch_stop(CH_MUS); wav64_close(&mus); music = false; }
    cur_mus = id; if (id < 0) return;
    char b[24]; sprintf(b, "music%d", id); open_loop(&mus, b); wav64_play(&mus, CH_MUS); music = true;
    mixer_ch_set_vol(CH_MUS, sv.opt_music/10.f, sv.opt_music/10.f);
}

// Loops that cannot be heard are stopped: a silent channel costs as much as a loud one.
static bool live[CH_N];
static void loop(int c, wav64_t *w, float l, float r, float f) {
    if (l < .012f && r < .012f) { if (live[c]) { mixer_ch_stop(c); live[c] = false; } return; }
    if (!live[c]) { wav64_play(w, c); live[c] = true; }
    mixer_ch_set_vol(c, l, r); if (f > 0) mixer_ch_set_freq(c, f);
}

void snd_engine_start(int e, int r) {
    snd_engine_stop(); char b[24];
    sprintf(b, "eng%d_on", e); open_loop(&on, b); sprintf(b, "eng%d_off", e); open_loop(&off, b); sprintf(b, "eng%d_on", r); open_loop(&riv, b);
    eng = true;
}
void snd_engine_stop(void) {
    if (!eng) return;
    for (int c = CH_ON; c <= CH_ROUGH; c++) { mixer_ch_stop(c); live[c] = false; }
    wav64_close(&on); wav64_close(&off); wav64_close(&riv); eng = false;
}
void snd_engine(float rpm, float thr, float vol, float red) {
    if (!eng) return;
    static float t; t += (thr-t)*.35f; float k = sv.opt_sfx/10.f*vol, f = CLAMPF(22050*rpm/REF_RPM, 3800, 60000), n = rpm/red;
    float a = t*(.42f+.34f*n)*k, b = (1-t)*(.30f+.16f*n)*k;
    loop(CH_ON, &on, a, a, f); loop(CH_OFF, &off, b, b, f);
}
void snd_rival(float rpm, float thr, float vol, float pan) {
    if (!eng) return; float k = sv.opt_sfx/10.f*vol*(.5f+.5f*thr);
    loop(CH_RIV, &riv, k*(1-pan), fminf(1, k*(1+pan)), CLAMPF(22050*rpm/REF_RPM, 3800, 60000));
}
void snd_loops(float s, float w, float r) {
    if (!eng) return; float k = sv.opt_sfx/10.f; static float ss; ss += (s-ss)*.4f;
    loop(CH_SKID, &skid, ss*.5f*k, ss*.5f*k, 22050*(.9f+.2f*ss)); loop(CH_WIND, &wind, w*.4f*k, w*.4f*k, 0); loop(CH_ROUGH, &rough, r*.5f*k, r*.5f*k, 0);
}
