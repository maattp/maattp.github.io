// Engine, tyres, wind, effects and streamed music.
#include "game.h"
enum { CH_MUS = 0, CH_ON = 2, CH_ON2, CH_ON3, CH_OFF, CH_RIV, CH_SKID, CH_WIND, CH_ROUGH, CH_SFX, CH_SFX2, CH_N };
static wav64_t on[3], off, riv, on2[3]; static bool duel; static int band2;
static wav64_t skid, wind, rough, mus, sfx[SFX_COUNT];
static bool eng, music; static int nsfx, cur_mus = -1;
static const char *sfn[SFX_COUNT] = { "move", "ok", "back", "beep", "go", "hit", "shift", "blow", "cash" };
// Each engine is recorded at three speeds (BANDS in tools/audiogen.py) and never played far from them: sped up further it turns shrill.
// The pitch climbs a little slower than the revs, for the same reason.
static const float BAND[3] = { 1800, 3200, 5400 };
#define OFF_RPM 3400.0f
static float pitch(float rpm) { return 3000*powf(fmaxf(rpm, 500)/3000, .8f); }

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
    mixer_ch_set_vol(c, l, r); if (f > 0) mixer_ch_set_freq(c, fminf(f, c < CH_SKID ? 62000 : c == CH_SKID ? 32000 : 22050));      // the mixer stops the game if asked for more than snd_init allowed
}

void snd_engine_start(int e, int r, bool two) {
    snd_engine_stop(); char b[24];
    for (int i = 0; i < 3; i++) { sprintf(b, "eng%d_%d", e, i); open_loop(&on[i], b); }
    sprintf(b, "eng%d_off", e); open_loop(&off, b); duel = two;
    if (two) for (int i = 0; i < 3; i++) { sprintf(b, "eng%d_%d", r, i); open_loop(&on2[i], b); } else { sprintf(b, "eng%d_1", r); open_loop(&riv, b); }
    eng = true;
}
void snd_engine_stop(void) {
    if (!eng) return;
    for (int c = CH_ON; c <= CH_ROUGH; c++) { mixer_ch_stop(c); live[c] = false; }
    for (int i = 0; i < 3; i++) wav64_close(&on[i]); wav64_close(&off); if (duel) for (int i = 0; i < 3; i++) wav64_close(&on2[i]); else wav64_close(&riv); eng = false;
}
void snd_engine(float rpm, float thr, float vol, float red) {
    if (!eng) return;
    static float t; t += (thr-t)*.35f; float k = sv.opt_sfx/10.f*vol, p = pitch(rpm), n = rpm/red;
    float a = t*(.62f+.5f*n)*k, b = (1-t)*(.42f+.25f*n)*k;
    float u = CLAMPF((p-2270)/270, 0, 1), v = CLAMPF((p-3930)/460, 0, 1), g[3] = { sqrtf(1-u), sqrtf(u*(1-v)), sqrtf(v) };      // mostly one band, two around a change
    for (int i = 0; i < 3; i++) { float w = fminf(1, a*g[i]); loop(CH_ON+i, &on[i], w, w, 22050*p/BAND[i]); }
    loop(CH_OFF, &off, b, b, 22050*p/OFF_RPM);
}
void snd_rival(float rpm, float thr, float vol, float pan) {
    if (!eng) return; float k = sv.opt_sfx/10.f*vol*(.5f+.5f*thr);
    loop(CH_RIV, &riv, fminf(1, k*(1-pan)), fminf(1, k*(1+pan)), 22050*pitch(rpm)/BAND[1]);
}
// One channel for the whole engine: it changes recording where snd_engine would blend two.
void snd_second(float rpm, float thr, float vol, float red) {
    if (!eng) return; static float t; t += (thr-t)*.35f; float p = pitch(rpm), k = sv.opt_sfx/10.f*vol*(.34f+.28f*t)*(.6f+.5f*rpm/red);
    int b = p < (band2 == 0 ? 2520 : 2290) ? 0 : p < (band2 == 2 ? 3950 : 4370) ? 1 : 2; if (b != band2 && live[CH_RIV]) { mixer_ch_stop(CH_RIV); live[CH_RIV] = false; } band2 = b;
    loop(CH_RIV, &on2[b], k*.7f, k, 22050*p/BAND[b]);
}
void snd_loops(float s, float w, float r) {
    if (!eng) return; float k = sv.opt_sfx/10.f; static float ss; ss += (s-ss)*.4f;
    loop(CH_SKID, &skid, ss*.5f*k, ss*.5f*k, 22050*(.9f+.2f*ss)); loop(CH_WIND, &wind, w*.4f*k, w*.4f*k, 0); loop(CH_ROUGH, &rough, r*.5f*k, r*.5f*k, 0);
}
