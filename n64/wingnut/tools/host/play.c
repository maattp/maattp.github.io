#include "../../src/play.c"
void host_load(const Setup *s) { load(s); hum0 = 0; }
void host_steps(int nv, bool draw) { steps(4, NULL, false); fx_step(); for (int i = 0; i < nk; i++) fx_kart(&K[i]); for (int v = 0; v < nv; v++) cam_step(v, &K[nv > 1 ? v : 3], false); }
void host_scene(int nv) { scene(); }
