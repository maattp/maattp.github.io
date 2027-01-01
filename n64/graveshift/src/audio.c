// Few voices at 22 kHz: every playing channel costs processor time, so quiet and distant sounds are simply not started.
#include "game.h"
enum { CH_MUS = 0, CH_SAY, CH_FX, NFX = 7, CH_N = CH_FX+NFX };
static wav64_t w[S_COUNT], mus; static bool music; static int cur_mus = -1; static float cv[NFX]; static uint32_t ct[NFX];
static const char *N[] = { "gun0", "gun1", "gun2", "gun3", "gun4", "gun5", "gun6", "gun7", "gun8", "gun9", "gun10", "gun11", "ocshot", "dry", "magout", "magin", "bolt", "shell", "pump", "casing", "boom", "hit", "marker", "headshot", "swing", "stab", "impact", "step0", "step1", "step2", "land", "pin", "bounce",
    "groan0", "groan1", "groan2", "groan3", "groan4", "groan5", "attack0", "attack1", "die0", "die1", "scream", "boss", "hurt0", "hurt1", "heart", "board", "hammer", "dig", "cash", "deny", "door", "power", "box", "boxgone", "perk", "drink", "drop", "grab", "ui", "uiok", "charge", "siren",
    "v_ammo", "v_insta", "v_double", "v_nuke", "v_carp", "v_over", "v_shift", "start", "clear", "ding", "horn", "clack", "shhit", "shbreak", "shup", "v_fight", "v_first", "v_spree", "v_point", "v_red", "v_blue" };
static_assert(ARRAY_LEN(N) == S_COUNT, "sound names");
void snd_init(void) { audio_init(22050, AUDIO_INIT_LATENCY_MS(100)); mixer_init(CH_N); for (int i = 0; i < S_COUNT; i++) { char b[32]; sprintf(b, "rom:/%s.wav64", N[i]); wav64_open(&w[i], b); } mixer_set_vol(.85f); }
void snd_update(void) { mixer_try_play(); }
static float pitch = 1;
static void start(int id, float l, float r) {
    if (diag.off & DG_SOUND) return; float v = fmaxf(l, r); if (v < .02f) return; int b = -1; float bs = 1e9f;
    // A gun has two voices of its own in turn: at 12 shots a second the tails used to fill every channel, and each one costs time.
    static int turn; if (id <= S_OC) { turn = !turn; b = turn; } else for (int i = 2; i < NFX; i++) { if (!mixer_ch_playing(CH_FX+i)) { b = i; break; } float s = cv[i]-(frame_no-ct[i])*.02f; if (s < bs) { bs = s; b = i; } }       // steal the quietest, oldest one
    if (id > S_OC && mixer_ch_playing(CH_FX+b) && bs > v) return; float k = sv.sfx/10.f; wav64_play(&w[id], CH_FX+b); if (pitch != 1) mixer_ch_set_freq(CH_FX+b, 22050*pitch); mixer_ch_set_vol(CH_FX+b, fminf(1, l)*k, fminf(1, r)*k); cv[b] = v; ct[b] = frame_no;
}
void snd_play(int id, float vol) { if (me && duel_bot()) { snd_at(id, vadd(pl.pos, V3(0, 1, 0)), vol); return; } start(id, vol*.8f, vol*.8f); }
static bool heard(const Camera *c, vec3 p, float vol, float *l, float *r) {
    vec3 d = vsub(p, c->pos); float k = vlen(d); if (k > 32) return false; float a = vol/(1+k*k*.018f), pan = CLAMPF(vdot(d, c->r)/fmaxf(k, .6f), -1.f, 1.f)*.6f; *l = a*(1-pan)*.85f; *r = a*(1+pan)*.85f; return true;
}
void snd_at(int id, vec3 p, float vol) {
    float l = 0, r = 0; bool bot = duel_bot(), on = heard(bot && me ? &other[0].cam : &cam, p, vol, &l, &r); if (gm.players > 1 && !bot) { float a, b; if (heard(&other[!me].cam, p, vol, &a, &b)) { on = true; l = fmaxf(l, a); r = fmaxf(r, b); } } if (on) start(id, l, r);
}
void snd_ding(vec3 p, float q) { pitch = q; snd_at(S_DING, vmad(cam.pos, vsub(p, cam.pos), .5f), 1); pitch = 1; }      // pitch: up to 1
void snd_say(int id, float vol) { if (diag.off & DG_SOUND) return; float k = sv.sfx/10.f*vol; wav64_play(&w[id], CH_SAY); mixer_ch_set_vol(CH_SAY, k, k); }
void snd_music(int id) {
    static const char *M[] = { "menu", "amb", "hunt", "over" }; float v = sv.music/10.f*(id == MUS_AMB ? .55f : .8f); if (id == cur_mus) { if (music) mixer_ch_set_vol(CH_MUS, v, v); return; }
    if (music) { mixer_ch_stop(CH_MUS); wav64_close(&mus); music = false; } cur_mus = id; if (id < 0) return;
    char b[32]; sprintf(b, "rom:/%s.wav64", M[id]); wav64_open(&mus, b); if (id != MUS_OVER) wav64_set_loop(&mus, true); wav64_play(&mus, CH_MUS); music = true; mixer_ch_set_vol(CH_MUS, v, v);
}
void snd_stop_all(void) { for (int i = 1; i < CH_N; i++) mixer_ch_stop(i); }
