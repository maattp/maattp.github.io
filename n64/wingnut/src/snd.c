// Few channels on purpose: every playing channel costs time in every frame.
#include "game.h"
enum { CH_MUS, CH_MUS_R, CH_ENG,          // the music is stereo and takes two
     CH_SKID = CH_ENG+NV, CH_WIND, CH_FX, CH_N = CH_FX+3 };
static wav64_t eng, skid, wind, mus, fx[S_N]; static int cur = -1, nfx; static bool live[CH_N]; static float vol_[NV], rpm_[NV], sk[NV], wd[NV];
static const char *FN[S_N] = {"move", "ok", "back", "beep", "go", "nut", "box", "got", "boost", "turbo", "jump", "land", "bump", "hit", "boom", "throw", "lap", "win", "lose", "storm", "horn", "pop", "glide", "fall", "warn", "star", "slip", "tag"};
static void open_(wav64_t *w, const char *n, bool loop) { char b[40]; sprintf(b, "rom:/%s.wav64", n); wav64_open(w, b); if (loop) wav64_set_loop(w, true); }
void snd_init(void) {
    audio_init(22050, AUDIO_INIT_LATENCY_MS(120)); mixer_init(CH_N); for (int i = 0; i < S_N; i++) open_(&fx[i], FN[i], false); open_(&eng, "engine", true); open_(&skid, "skid", true); open_(&wind, "wind", true);
    for (int i = 0; i < NV; i++) mixer_ch_set_limits(CH_ENG+i, 16, 48000, 0); mixer_ch_set_limits(CH_SKID, 16, 32000, 0); mixer_ch_set_limits(CH_WIND, 16, 32000, 0); mixer_ch_set_limits(CH_MUS, 16, 32000, 0); mixer_ch_set_limits(CH_MUS_R, 16, 32000, 0); mixer_set_vol(.85f);       // the last lap plays the tune faster than recorded: going over a limit stops the console
}
// A buffer lasts 23 ms and a picture 33. With too few buffers the sound ran dry in every frame, which no counter shows: slow, buzzing music (up to build 5).
// So there are five, and loading a track calls this as well. snd_dry counts how often it ran dry: 149 of 150 frames before, 0 after, in ares. gopher64 cannot show it.
int snd_dry;
void snd_update(void) { static bool on; if (on && !(*(volatile uint32_t *)0xA450000C & (1u<<30))) snd_dry++; on = true; mixer_try_play(); }
void snd_play(int id, float v) { if (off & OFF_SOUND || !sv.sfx) return; static float lv[3]; int c = 0; for (int i = 0; i < 3; i++) { int q = (nfx+i) % 3; if (!mixer_ch_playing(CH_FX+q)) { c = q; break; } if (lv[q] < lv[c]) c = q; } nfx++; lv[c] = v; wav64_play(&fx[id], CH_FX+c); v *= sv.sfx/10.f; mixer_ch_set_vol(CH_FX+c, v, v); }
int snd_tune(void) { return cur; }
void snd_music(int id, bool fast) {
    if (id != cur) { if (cur >= 0) { mixer_ch_stop(CH_MUS); wav64_close(&mus); } cur = id; live[CH_MUS] = false; if (id >= 0) { char b[16]; sprintf(b, "music%d", id); open_(&mus, b, true); } }
    if (cur < 0) return; bool on = sv.music && !(off & OFF_SOUND); if (!on && live[CH_MUS]) { mixer_ch_stop(CH_MUS); live[CH_MUS] = false; } else if (on && !live[CH_MUS]) { wav64_play(&mus, CH_MUS); live[CH_MUS] = true; }
    if (on) { mixer_ch_set_vol(CH_MUS, sv.music*.07f, sv.music*.07f); mixer_ch_set_freq(CH_MUS, fast ? 25000 : 22050); }
}
static void loop(int c, wav64_t *w, float v, float f) { v *= sv.sfx/10.f; if (v < .015f || off & OFF_SOUND) { if (live[c]) { mixer_ch_stop(c); live[c] = false; } return; } if (!live[c]) { wav64_play(w, c); live[c] = true; } mixer_ch_set_vol(c, v, v); mixer_ch_set_freq(c, f); }
void snd_quiet(void) { for (int i = 0; i < NV; i++) { loop(CH_ENG+i, &eng, 0, 0); vol_[i] = sk[i] = wd[i] = 0; } loop(CH_WIND, &wind, 0, 0); loop(CH_SKID, &skid, 0, 0); }
void snd_kart(int v, const Kart *k) {
    float u = fabsf(dot(k->v, k->f))/26, r = .34f+u*.62f; if (R.count > 0) r = .34f+fminf(k->rev, 1.6f)*.4f; if (k->boost > 0) r += .15f; if (!k->gnd) r += .08f; if (k->resp > 0 || k->out) r = .3f; if (k->glide) r *= .8f;
    rpm_[v] += (r-rpm_[v])*.25f; float want = (k->in.gas ? .34f : .2f)/(nviews > 2 ? 2 : nviews > 1 ? 1.4f : 1); vol_[v] += (want-vol_[v])*.2f; loop(CH_ENG+v, &eng, vol_[v], clampf(rpm_[v]*(1+.04f*v), .25f, 1.6f)*28000);
    sk[v] = k->drift && k->gnd ? .2f+.03f*k->lvl : k->scrape*.25f; if (v == nviews-1) { float m = 0; for (int i = 0; i < nviews; i++) m = fmaxf(m, sk[i]); loop(CH_SKID, &skid, m, 20000); }
    float w = k->resp > 0 || k->done ? 0 : clampf((len(k->v)-16)/15, 0, 1.2f); w = w*w*.5f+(k->glide ? .15f : 0); wd[v] += (w-wd[v])*.12f; if (v == nviews-1) { float m = 0; for (int i = 0; i < nviews; i++) m = fmaxf(m, wd[i]); loop(CH_WIND, &wind, m, 15000+16000*m); }        // next to nothing in 50cc, plain in 150cc
}
void snd_event(const Kart *k, float v) {
    static const struct { uint32_t e; uint8_t s; float v; } M[] = { {EV_HIT, S_HIT, .9f}, {EV_LAP, S_LAP, .7f}, {EV_STORM, S_STORM, .9f}, {EV_HORN, S_HORN, .9f}, {EV_ROCKET, S_TURBO, .9f}, {EV_STAR, S_STAR, .7f}, {EV_KING, S_WARN, .8f}, {EV_FALL, S_FALL, .8f}, {EV_GLIDE, S_GLIDE, .7f}, {EV_MT, S_TURBO, .7f}, {EV_TRICK, S_JUMP, .7f}, {EV_BOOST, S_BOOST, .6f}, {EV_THROW, S_THROW, .7f}, {EV_BLOCK | EV_POP | EV_OUT, S_POP, .8f}, {EV_BOX, S_BOX, .7f}, {EV_GOT, S_GOT, .6f}, {EV_NUT, S_NUT, .45f}, {EV_SPLAT, S_FALL, .5f}, {EV_LAND, S_LAND, .6f}, {EV_WALL | EV_BUMP, S_BUMP, .6f}, {EV_HOP, S_JUMP, .25f} };
    int n = 0; for (unsigned i = 0; i < sizeof M/sizeof *M && n < 2; i++) if (k->ev & M[i].e) { snd_play(M[i].e == EV_HIT && k->hitw == E_GREASE ? S_SLIP : M[i].s, M[i].v*v); n++; }
}
