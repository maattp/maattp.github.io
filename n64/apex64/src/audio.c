// Engine, tyres, wind, effects and streamed music.
#include "game.h"
enum { CH_MUS = 0, CH_ON = 2, CH_OFF, CH_RIV, CH_SKID, CH_WIND, CH_ROUGH, CH_SFX, CH_SFX2, CH_N };
static wav64_t on, off, riv, skid, wind, rough, mus, sfx[SFX_COUNT];
static bool eng, music; static int nsfx, cur_mus = -1;
static const char *sfn[SFX_COUNT] = { "move", "ok", "back", "beep", "go", "hit", "shift", "blow", "cash" };
#define REF_RPM 4000.0f

static void open_loop(wav64_t *w, const char *n) { char b[40]; sprintf(b, "rom:/%s.wav64", n); wav64_open(w, b); wav64_set_loop(w, true); }

void snd_init(void) {
    audio_init(24000, AUDIO_INIT_LATENCY_MS(110)); mixer_init(CH_N);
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

void snd_engine_start(int e, int r) {
    snd_engine_stop(); char b[24];
    sprintf(b, "eng%d_on", e); open_loop(&on, b); sprintf(b, "eng%d_off", e); open_loop(&off, b); sprintf(b, "eng%d_on", r); open_loop(&riv, b);
    for (int c = CH_ON; c <= CH_ROUGH; c++) mixer_ch_set_vol(c, 0, 0);
    wav64_play(&on, CH_ON); wav64_play(&off, CH_OFF); wav64_play(&riv, CH_RIV); wav64_play(&skid, CH_SKID); wav64_play(&wind, CH_WIND); wav64_play(&rough, CH_ROUGH);
    for (int c = CH_ON; c <= CH_ROUGH; c++) mixer_ch_set_vol(c, 0, 0);
    eng = true;
}
void snd_engine_stop(void) {
    if (!eng) return;
    for (int c = CH_ON; c <= CH_ROUGH; c++) mixer_ch_stop(c);
    wav64_close(&on); wav64_close(&off); wav64_close(&riv); eng = false;
}
void snd_engine(float rpm, float thr, float vol, float red) {
    if (!eng) return;
    static float t; t += (thr-t)*.35f; float k = sv.opt_sfx/10.f*vol, f = CLAMPF(22050*rpm/REF_RPM, 3800, 60000), n = rpm/red;
    float a = t*(.42f+.34f*n)*k, b = (1-t)*(.30f+.16f*n)*k;
    mixer_ch_set_freq(CH_ON, f); mixer_ch_set_freq(CH_OFF, f); mixer_ch_set_vol(CH_ON, a, a); mixer_ch_set_vol(CH_OFF, b, b);
}
void snd_rival(float rpm, float thr, float vol, float pan) {
    if (!eng) return; float k = sv.opt_sfx/10.f*vol*(.5f+.5f*thr);
    mixer_ch_set_freq(CH_RIV, CLAMPF(22050*rpm/REF_RPM, 3800, 60000)); mixer_ch_set_vol(CH_RIV, k*(1-pan), k*(1+pan) > 1 ? 1 : k*(1+pan));
}
void snd_loops(float s, float w, float r) {
    if (!eng) return; float k = sv.opt_sfx/10.f; static float ss; ss += (s-ss)*.4f;
    mixer_ch_set_vol(CH_SKID, ss*.5f*k, ss*.5f*k); mixer_ch_set_freq(CH_SKID, 22050*(.9f+.2f*ss)); mixer_ch_set_vol(CH_WIND, w*.4f*k, w*.4f*k); mixer_ch_set_vol(CH_ROUGH, r*.5f*k, r*.5f*k);
}
