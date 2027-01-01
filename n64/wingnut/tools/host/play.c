#include "../../src/play.c"
void host_load(const Setup *s) { load(s); hum0 = 0; }
void host_steps(int nv, bool draw) { steps(4, NULL, false); fx_step(); for (int i = 0; i < nk; i++) fx_kart(&K[i]); for (int v = 0; v < nv; v++) cam_step(v, &K[nv > 1 ? v : 3], false); }
// A player's trick as the console shows it: two steps a picture, the press in the first of them
bool host_film(int *t) { Kart *k = &K[3]; Input in[NV] = {0}; hum0 = 3; k->human = true; in[0] = ai_drive(k); if (*t < 0) in[0].drift = false; if (*t < 0 && !k->gnd && k->launch > .2f) { in[0].drift = true; *t = 0; } steps(2, in, false); fx_step(); for (int i = 0; i < nk; i++) fx_kart(&K[i]); cam_step(0, k, false); return *t >= 0; }
void host_scene(int nv) { scene(); }
