// Vehicle dynamics: four tyres with combined slip, load transfer, gearbox, differential.
// Body frame: u forward, v left, r yaw rate (positive turns left).
#include "game.h"
#define GRAV 9.81f

int phys_hp(int car, Tune t) { static const float k[4] = {1, 1.12f, 1.26f, 1.45f}; return CARS[car].hp*k[t.engine]+.5f; }
int phys_mass(int car, Tune t) { static const float k[4] = {1, .95f, .90f, .84f}; return CARS[car].mass*k[t.weight]+.5f; }
int phys_rating(int car, Tune t) {
    float pw = phys_hp(car, t)*1000.0f/phys_mass(car, t);
    return (int)(pw*.62f+(CARS[car].grip+t.tyre*.045f+t.susp*.015f)*180+CARS[car].down*22-20);
}

float phys_torque(const CarSpec *s, float rpm) {
    // smooth curve through peak torque and peak power, dropping at the limiter
    float tp = s->hp*745.7f/(s->rpm_pw*.10472f), x;
    if (rpm < s->rpm_tq) { x = 1-rpm/s->rpm_tq; float lag = s->engine == 1 || s->engine == 3 ? .85f : .55f; return s->tq*(1-lag*x*x*1.2f); }
    x = (rpm-s->rpm_tq)/(s->rpm_pw-s->rpm_tq);
    if (x < 1) return s->tq+(tp-s->tq)*x*x;
    x = (rpm-s->rpm_pw)/(s->redline-s->rpm_pw+1); return tp*(1-.28f*x-.25f*x*x);
}

void phys_init(Phys *p, int car, Tune t, float s, float d) {
    memset(p, 0, sizeof *p);
    p->sp = &CARS[car]; p->g = &CAR_GEO[car]; p->tune = t;
    p->mass = phys_mass(car, t); p->power = (float)phys_hp(car, t)/CARS[car].hp;
    p->grip = p->sp->grip+t.tyre*.045f+t.susp*.015f; p->cda = p->sp->cda; p->down = p->sp->down; p->final = p->sp->final;
    p->inertia = p->mass*(sqf(p->g->len)+sqf(p->g->wid))/12*.92f;
    vec3 q; float h; track_point(s, d, 0, &q, &h);
    p->x = q.x; p->z = q.z; p->yaw = h; p->gear = 1; p->rpm = 900; p->autobox = p->abs = p->tcs = p->assist = true;
    p->tp.i = (int)(s/trk.ds+trk.ns) % trk.ns; track_locate(&p->tp, p->x, p->z, true); track_surf(&p->tp, &p->sf); phys_pose(p);
}

static inline float ratio(const Phys *p, int g) { return g == 0 ? 0 : g < 0 ? -p->sp->gear[0]*1.05f*p->final : p->sp->gear[g-1]*p->final; }

static void wall(Phys *p) {
    float sy, cy; fm_sincosf(p->yaw, &sy, &cy); float hl = p->g->len*.5f, hw = p->g->wid*.5f;
    for (int k = 0; k < 4; k++) {
        float a = k & 1 ? hw : -hw, b = k & 2 ? hl : -hl, ox = cy*a+sy*b, oz = -sy*a+cy*b;
        float d = p->tp.d+ox*p->sf.rx+oz*p->sf.rz;
        float pen, nx, nz;                                        // normal points back to the road
        if (d > p->sf.wr) { pen = d-p->sf.wr; nx = -p->sf.rx; nz = -p->sf.rz; }
        else if (-d > p->sf.wl) { pen = -d-p->sf.wl; nx = p->sf.rx; nz = p->sf.rz; }
        else continue;
        p->x += nx*pen; p->z += nz*pen; p->tp.d += pen*(nx*p->sf.rx+nz*p->sf.rz);
        float vx = p->vx+p->r*oz, vz = p->vz-p->r*ox, vn = vx*nx+vz*nz;
        if (vn >= 0) continue;
        float rn = oz*nx-ox*nz, im = 1/p->mass, ii = 1/p->inertia;
        float j = -(1+.22f)*vn/(im+rn*rn*ii);
        float tx = -nz, tz = nx, vt = vx*tx+vz*tz, rt = oz*tx-ox*tz, jt = CLAMPF(-vt/(im+rt*rt*ii), -.26f*j, .26f*j);
        p->vx += (nx*j+tx*jt)*im; p->vz += (nz*j+tz*jt)*im; p->r += (rn*j+rt*jt)*ii*.8f;
        p->hit = fmaxf(p->hit, -vn);
    }
}

// tyre curve sin(1.3 atan(2.64 s)) / s, tabulated: s in steps of 1/16. A broad peak that gives way slowly, so the limit can be felt.
static float tyre_tab[130];
static inline float tyre_curve(float s) {
    if (!tyre_tab[0]) for (int i = 0; i < 130; i++) { float q = i ? i/16.f : .002f; tyre_tab[i] = sinf(1.3f*atanf(2.64f*q))/q; }
    if (s >= 8) return .91f/s;
    s *= 16; int i = s; return lerpf(tyre_tab[i], tyre_tab[i+1], s-i);
}

void phys_step(Phys *p, const Ctrl *c, float DT) {
    const CarSpec *sp = p->sp; const CarGeo *g = p->g;
    float sy, cy; fm_sincosf(p->yaw, &sy, &cy);
    float u = p->vx*sy+p->vz*cy, v = p->vx*cy-p->vz*sy; p->u = u; p->v = v;
    float V = sqrtf(u*u+v*v);
    float a = g->wb*(1-sp->weightf), b = g->wb*sp->weightf, h = sp->cgh, tr = g->wid-g->tw-.06f;

    // Steering winds on progressively and slower with speed. Full stick goes past the grip peak, where more
    // lock only adds scrub and squeal: the way round is a slower entry, not more stick.
    float lock = .60f, amax = p->grip*GRAV*1.05f, geo = V > 4 ? g->wb*amax/(V*V) : 1;
    float lim = fminf(lock, geo+STEER_OVER), want = c->steer*lim;
    if (p->assist && u > 8) { float beta = fm_atan2f(v, u); want += CLAMPF(beta*.5f, -.30f, .30f)*(fabsf(beta) > .05f ? 1 : fabsf(beta)*20); }
    want = CLAMPF(want, -lock, lock);
    float rate = (2.3f-fminf(V, 60)*.026f)*DT; if (want*p->steer < 0 || fabsf(want) < fabsf(p->steer)) rate *= 1.7f; p->steer += CLAMPF(want-p->steer, -rate, rate);

    p->pthr += CLAMPF(c->throttle-p->pthr, -DT*9, DT*6); p->pbrk += CLAMPF(c->brake-p->pbrk, -DT*10, DT*5.5f);   // feet are not switches
    float thr = p->pthr, brk = p->pbrk;
    bool rev = p->gear < 0;
    if (p->autobox) {                                             // brake at a standstill selects reverse
        if (!rev && brk > .3f && u < .6f && thr < .1f) { p->gear = -1; rev = true; p->clutch_t = .15f; }
        else if (rev && thr > .1f && u > -1.0f) { p->gear = 1; rev = false; }
        if (rev) { float t = thr; thr = brk; brk = t; }
    }
    // gearbox
    int nd = sp->drive == DRV_4WD ? 4 : 2, d0 = sp->drive == DRV_FF ? 0 : sp->drive == DRV_4WD ? 0 : 2;
    float wd = 0; for (int i = d0; i < d0+nd; i++) wd += p->w[i]; wd /= nd;
    float gr = ratio(p, p->gear), axle = fabsf(wd*gr)*9.5493f;
    if (p->shift_t > 0) p->shift_t -= DT;
    else {
        int want_g = p->gear;
        if (p->autobox && !rev) {
            float gu = u/g->tyre*9.5493f;
            if (p->rpm > sp->redline*.975f && p->gear < sp->gears && gu*gr > sp->redline*.80f) want_g++;
            else if (p->gear > 1 && gu*ratio(p, p->gear-1) < sp->redline*(thr > .5f ? .80f : .66f)) want_g--;
        } else if (!p->autobox && c->shift) {
            want_g = CLAMPF(p->gear+c->shift, -1, sp->gears); if (want_g == 0) want_g = c->shift > 0 ? 1 : -1;
            if (want_g < 0 && u > 2) want_g = p->gear;
            if (c->shift < 0 && want_g > 0 && fabsf(u/g->tyre*ratio(p, want_g)*9.5493f) > sp->redline*1.06f) want_g = p->gear;   // money-shift guard
        }
        if (want_g != p->gear) { p->gear = want_g; p->shift_t = .18f; gr = ratio(p, p->gear); }
    }
    // engine and clutch
    float target = CLAMPF(axle, 900, sp->redline*1.06f);      // sliding backwards at speed would spin the engine to twice its limit: the clutch gives
    if (axle < 3600 && thr > .05f && abs(p->gear) == 1) target = fmaxf(axle, 1200+thr*2900);
    p->rpm += (target-p->rpm)*fminf(1, DT*(p->shift_t > 0 ? 9 : 26));
    float et = 0; float tc = thr;
    float drvslip = 0; for (int i = d0; i < d0+nd; i++) drvslip = fmaxf(drvslip, p->slip[i]*(rev ? -1 : 1));
    if (p->tcs) {
        if (drvslip > .12f) tc *= CLAMPF(1-(drvslip-.12f)*6, .12f, 1);
        if (sp->drive != DRV_FF && V > 6) { float sr = fmaxf(p->sat[2], p->sat[3]); if (sr > 1.05f) tc *= CLAMPF(1-(sr-1.05f)*1.5f, .10f, 1); }     // the rear is running out of grip
    }
    if (p->shift_t <= 0) {
        float r = fmaxf(p->rpm, axle);
        if (r < sp->redline) {
            bool tb = sp->engine == 1 || sp->engine == 3; p->turbo += ((tc > .5f && r > 2600 ? 1 : 0)-p->turbo)*DT*(tc > .5f ? 2.2f : 4);
            et = phys_torque(sp, r)*tc*p->power*(tb ? .80f+.20f*p->turbo : 1);
        }
        et -= (1-tc)*(sp->tq*.09f+r*.006f)*(axle > 950 ? 1 : 0);
    }
    float axt = et*gr*.90f;                                       // torque at the driven axle(s)
    // tyre loads
    float ell = p->draft, q = .6f*V*u, Fd = q*p->cda*(1-.25f*ell), Fl = .6f*u*u*p->down;
    float W = p->mass*GRAV;
    float lt = p->mass*p->ax*h/g->wb, latT = p->mass*p->ay*h/tr;
    float ff = sp->weightf, rollF = .56f-(p->tune.susp*.012f);
    float Fz[4];
    float f0 = W*ff*.5f-lt*.5f+Fl*.45f*.5f, r0 = W*(1-ff)*.5f+lt*.5f+Fl*.55f*.5f;
    Fz[0] = f0-latT*rollF; Fz[1] = f0+latT*rollF; Fz[2] = r0-latT*(1-rollF); Fz[3] = r0+latT*(1-rollF);
    float Fx = 0, Fy = 0, Mz = 0, ss, cs; fm_sincosf(p->steer, &ss, &cs);
    float skid = 0; p->offroad = 0; p->rough = 0; float Tb = brk*p->mass*GRAV*g->tyre*1.35f;
    float Ie = .16f*gr*gr/nd*(p->shift_t > 0 ? 0 : 1);
    float dtq = 0;                                                // limited-slip: couples the driven wheels
    for (int i = 0; i < 4; i++) {
        float px = i < 2 ? a : -b, py = i & 1 ? -tr*.5f : tr*.5f, fz = fmaxf(Fz[i], 40);
        float dl = p->tp.d-(cy*py+sy*px)*0;                       // lateral place of this wheel on the track
        dl += (cy*py+sy*px)*p->sf.rx+(-sy*py+cy*px)*p->sf.rz;
        float ad = fabsf(dl), mu = p->grip, drag = .012f;
        if (ad > p->sf.w+1.05f) {
            bool gv = p->sf.flags & (dl > 0 ? TF_GRAVELR : TF_GRAVELL) && ad > p->sf.w+2.4f, hard = trk.inf->theme >= 2;
            if (!hard) { mu *= gv ? .50f : .56f; drag = gv ? .20f : .060f; p->offroad |= gv ? 2 : 1; p->rough = fmaxf(p->rough, 1); }
        } else if (ad > p->sf.w && p->sf.flags & (dl > 0 ? TF_CURBR : TF_CURBL)) { mu *= .95f; p->rough = fmaxf(p->rough, .6f); }
        if (i > 1) mu *= sp->drive == DRV_MR ? 1.10f : sp->drive == DRV_FR ? 1.08f : 1.04f;        // wider rears: a safe, slightly pushing balance
        float ux = u-p->r*py, vy = v+p->r*px;
        float wx = i < 2 ? ux*cs+vy*ss : ux, wy = i < 2 ? vy*cs-ux*ss : vy;
        float den = fmaxf(fabsf(wx), 3.0f), sr = (p->w[i]*g->tyre-wx)/den, sa = -wy/den;
        p->slip[i] = sr; p->ang[i] = sa;
        float f0z = W*.25f; mu *= 1-.07f*CLAMPF(fz/f0z-1, -1, 3);
        float kx = sr*(1/.115f), ky = sa*(1/.152f), s = sqrtf(kx*kx+ky*ky)+1e-5f;
        float F = mu*fz*tyre_curve(s), fx = F*kx, fy = F*ky;
        p->sat[i] = s; skid = fmaxf(skid, (s-.72f)*.8f*fz/f0z);
        // wheel spin, integrated implicitly because the tyre is far stiffer than the time step
        bool drv = i >= d0 && i < d0+nd; float I = 1.1f+(drv ? Ie : 0), T = 0;
        if (drv) { float sh = sp->drive == DRV_4WD ? (i < 2 ? .21f : .29f) : .5f; T = axt*sh; dtq = CLAMPF((wd-p->w[i])*(sp->drive == DRV_FF ? 26 : 60), -420, 420); T += dtq; }
        float K = mu*fz*3.2f/.115f*g->tyre/den; if (s > 1) K /= s*1.6f;
        float w = p->w[i], bt = Tb*(i < 2 ? .31f : .19f);
        if (c->handbrake && i > 1) bt += p->mass*GRAV*g->tyre*.45f;
        if (p->abs && !(c->handbrake && i > 1) && sr < -.10f && u > 4) bt *= CLAMPF(1-(-sr-.10f)*12, .1f, 1);
        w += (T-fx*g->tyre)*DT/(I+DT*g->tyre*K);
        float bd = bt*DT/(I+DT*g->tyre*K); w = fabsf(w) < bd ? 0 : w-(w > 0 ? bd : -bd);
        p->w[i] = w;
        fx -= drag*fz*CLAMPF(wx, -1, 1)*(drag > .05f ? fminf(1.0f, .35f+V*.03f) : 1);
        float bx = i < 2 ? fx*cs-fy*ss : fx, by = i < 2 ? fy*cs+fx*ss : fy;
        Fx += bx; Fy += by; Mz += px*by-py*bx;
    }
    p->skid = V > 2.5f ? CLAMPF(skid, 0, 1.5f) : (drvslip > .5f ? .8f : 0);
    // slopes and air
    float gx = -(p->sf.slope*p->sf.fx+0)*GRAV*p->mass, gz = -(p->sf.slope*p->sf.fz)*GRAV*p->mass;
    float onroad = fabsf(p->tp.d) < p->sf.w ? 1 : 0; gx -= p->sf.bank*p->sf.rx*GRAV*p->mass*onroad; gz -= p->sf.bank*p->sf.rz*GRAV*p->mass*onroad;
    Fx -= Fd; float im = 1/p->mass;
    if (V < 1.2f && thr < .05f) { Fx -= u*p->mass*6; Fy -= v*p->mass*6; if (V < .35f) { gx = gz = 0; } }
    p->ax += (Fx*im-p->ax)*12*DT; p->ay += (Fy*im-p->ay)*12*DT;
    p->vx += (Fx*sy+Fy*cy+gx)*im*DT; p->vz += (Fx*cy-Fy*sy+gz)*im*DT;
    if (p->assist && V > 8 && !c->handbrake) {                    // stability control: gentle, and never adds grip
        float beta = fm_atan2f(v, fabsf(u)), over = fabsf(beta)-.13f, rl = 1.12f*p->grip*GRAV/V;
        if (over > 0) Mz += (beta > 0 ? 1 : -1)*fminf(over, .5f)*p->inertia*20;
        if (fabsf(p->r) > rl) Mz -= (p->r-(p->r > 0 ? rl : -rl))*p->inertia*7;
    }
    p->r += Mz/p->inertia*DT; if (V < 3) p->r *= 1-DT*6;
    p->yaw += p->r*DT; if (p->yaw > PI) p->yaw -= 2*PI; if (p->yaw < -PI) p->yaw += 2*PI;
    p->x += p->vx*DT; p->z += p->vz*DT;
    track_locate(&p->tp, p->x, p->z, false); track_surf(&p->tp, &p->sf);
    wall(p);
    // sprung body
    float stiff = 1+p->tune.susp*.35f, k = 120*stiff, dmp = 10.5f*sqrtf(stiff);
    float tp = p->ax*.0056f/stiff, tr_ = p->ay*.0074f/stiff;       // squat/dive and lean, radians per m/s2
    if (p->rough > 0 && V > 3) { float n = fminf(V, 30)*.0011f*p->rough; tp += (frandf()-.5f)*n*4; tr_ += (frandf()-.5f)*n*5; }
    p->pv += ((tp-p->pitch)*k-p->pv*dmp)*DT; p->pitch += p->pv*DT;
    p->rv += ((tr_-p->roll)*k-p->rv*dmp)*DT; p->roll += p->rv*DT;
    p->throttle = tc; p->brake = brk;
    for (int i = 0; i < 4; i++) { p->pose.spin[i] += p->w[i]*DT; if (p->pose.spin[i] > 2*PI) p->pose.spin[i] -= 2*PI; if (p->pose.spin[i] < 0) p->pose.spin[i] += 2*PI; }
}

void phys_pose(Phys *p) {
    CarPose *o = &p->pose; Surf *s = &p->sf; float sy, cy; fm_sincosf(p->yaw, &sy, &cy);
    float dh = sy*s->fx+cy*s->fz, dr = sy*s->rx+cy*s->rz;         // heading against the road directions
    float ad = fabsf(p->tp.d), cross = ad < s->w ? s->bank : p->tp.d > 0 ? -.035f : .035f;
    float gp = s->slope*dh+cross*dr, gl = -(s->slope*(cy*s->fx-sy*s->fz)+cross*(cy*s->rx-sy*s->rz));
    o->pos = (vec3){{p->x, track_height(s, p->tp.d), p->z}};
    o->yaw = p->yaw; o->ground_n[0] = fm_atan2f(gp, 1); o->ground_n[1] = -fm_atan2f(gl, 1); o->ground_n[2] = 0;
    o->pitch = o->ground_n[0]+p->pitch; o->roll = o->ground_n[1]+p->roll;
    o->steer = p->steer; o->speed = p->u; o->rpm = p->rpm; o->light = s->light; o->throttle = p->throttle; o->skid = p->skid;
    o->brake = p->brake > .08f; o->reverse = p->gear < 0;
}

void phys_collide(Phys *a, Phys *b) {
    float dx = b->x-a->x, dz = b->z-a->z; if (dx*dx+dz*dz > 36) return;
    // each car is three circles along its axis
    float as, ac, bs, bc; fm_sincosf(a->yaw, &as, &ac); fm_sincosf(b->yaw, &bs, &bc);
    float ra = a->g->wid*.5f, rb = b->g->wid*.5f, la = a->g->len*.5f-ra, lb = b->g->len*.5f-rb;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
        float ox = as*la*i, oz = ac*la*i, qx = bs*lb*j, qz = bc*lb*j;
        float nx = b->x+qx-a->x-ox, nz = b->z+qz-a->z-oz, d = sqrtf(nx*nx+nz*nz), pen = ra+rb-d;
        if (pen <= 0 || d < .01f) continue;
        nx /= d; nz /= d;
        float ma = 1/a->mass, mb = 1/b->mass, k = pen/(ma+mb)*.6f; a->x -= nx*k*ma; a->z -= nz*k*ma; b->x += nx*k*mb; b->z += nz*k*mb;
        ox += nx*ra; oz += nz*ra; qx -= nx*rb; qz -= nz*rb;
        float vx = b->vx+b->r*qz-a->vx-a->r*oz, vz = b->vz-b->r*qx-a->vz+a->r*ox, vn = vx*nx+vz*nz;
        if (vn >= 0) continue;
        float na = oz*nx-ox*nz, nb = qz*nx-qx*nz;
        float J = -1.18f*vn/(ma+mb+na*na/a->inertia+nb*nb/b->inertia);
        a->vx -= nx*J*ma; a->vz -= nz*J*ma; a->r -= na*J/a->inertia*.7f; b->vx += nx*J*mb; b->vz += nz*J*mb; b->r += nb*J/b->inertia*.7f;
        a->hit = fmaxf(a->hit, -vn); b->hit = fmaxf(b->hit, -vn);
    }
}
