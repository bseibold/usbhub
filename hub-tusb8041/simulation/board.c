// Whole TUSB8041 hub board: charger -> VIN -> boost (switching) -> VBST -> two PD bucks,
// VIN -> 5 V buck -> U11 (TPS2117) -> +5V -> 3.3 V, 1.1 V, VDD and USB-A ports; PC -> U44 -> U11.
// The bucks are averaged; their control constants come from TI's LMR33630 model.
// Cases: unplug=<ms> removes the charger, plug=<ms> connects it (hub runs from the PC before; 0 to 5 V in r5 ms,
// then up to vin in ramp ms),
// ps=<ms> steps both PD ports from 5 % to full load for 2 ms. vf/vr: V5_BUCK voltages at which U11 leaves/returns to
// the buck. Output: float32 records, columns as in run.py.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int c;
static char **v;
double A(const char *k, double d) {
  int n = strlen(k);
  for (int i = 1; i < c; i++)
    if (!strncmp(v[i], k, n) && v[i][n] == '=')
      return atof(v[i] + n + 1);
  return d;
}
static double shr(double V) {
  double x[] = {0, 5, 12, 20, 28, 50}, y[] = {1, .85, .5, .25, .17, .1};
  if (V <= 0)
    return 1;
  for (int i = 1; i < 6; i++)
    if (V < x[i])
      return y[i - 1] + (y[i] - y[i - 1]) * (V - x[i - 1]) / (x[i] - x[i - 1]);
  return .1;
}
typedef struct {
  double L, Rl, kfb, rf, cz, i, x, ilim;
  int on;
} B;                                                          // kfb: FB volts per output volt, rf: output target
static double bstep(B *b, double vin, double vo, double dt) { // returns inductor current, sets state
  double e = (b->rf - vo) * b->kfb;
  if (e > .43)
    e = .43;
  if (e < -.43)
    e = -.43;
  double K = 42;
  if (!b->on) {
    b->x = 0;
    double s = vo > vin + .7 ? -(vo - vin - .7) : -vo - .7;
    if (b->i > 0) {
      b->i += s / b->L * dt;
      if (b->i < 0)
        b->i = 0;
    } else
      b->i = 0;
    return b->i;
  }
  double r = b->x + K * e;
  if (r < b->ilim && r > -.3 || r >= b->ilim && e < 0 || r <= -.3 && e > 0)
    b->x += K * e / 27e-6 * dt;
  if (b->x > b->ilim)
    b->x = b->ilim;
  if (b->x < -.3)
    b->x = -.3;
  if (r > b->ilim)
    r = b->ilim;
  if (r < 0)
    r = 0;
  double up = (.98 * vin - vo - b->i * (.085 + b->Rl)) / b->L, dn = -(vo + .1) / b->L, s = (r - b->i) / 2.4e-6;
  if (s > up)
    s = up;
  if (s < dn)
    s = dn;
  b->i += s * dt;
  if (b->i < 0)
    b->i = 0;
  return b->i;
}
static double iin(B *b, double vin, double vo) {
  if (!b->on || vin < 2)
    return 0;
  double d = (vo * b->i + b->i * b->i * (.07 + b->Rl) + (b->i > .02 ? .25 : .0)) / vin;
  return d < b->i * 1.05 + .01 ? d : b->i * 1.05 + .01;
}
// load: constant power above vk, below like a resistor; ci: constant current above 1 V
static double cp(double P, double vk, double V) {
  if (P <= 0 || V <= 0)
    return 0;
  return V > vk ? P / V : P / vk * V / vk;
}
int main(int cc, char **vv) {
  c = cc;
  v = vv;
  double T = A("T", 4) * 1e-3, tu = A("unplug", 1) * 1e-3, dt = 5e-9, V0 = A("vin", 20), Rs = .008, Rsrc = A("rs", .1),
         Ls = 1e-6;
  int pc = A("pc", 1);
  double V3 = A("v3", 20), P3 = A("p3", 60), V4 = A("v4", 9), P4 = A("p4", 18), Ia = A("usba", .9), vf = A("vf", 4.0),
         vr = A("vr", 4.0), commit = A("commit", 1), brk = A("tsw", 16) * 1e-6;
  double plug = A("plug", -1) * 1e-3, r5 = A("r5", 1) * 1e-3, ramp = A("ramp", 3) * 1e-3, tpd = A("pd", 30) * 1e-3,
         ps = A("ps", -1) * 1e-3, lowp = A("low", .05), css = A("css", 100e-9);
  int cold = plug >= 0;
  double Ilim = 75e-3 / Rs, Re = .6;
  double vi = V0, vie = V0, is = 0, iL = 0, vb = fmax(24.72, V0), vbe = vb;
  double R1 = 1e5, R2 = 5.1e3, Rc = 22e3, C1 = 10e-9, C2 = 330e-12, sl = 6e9 / 33e3, comp = 1.4, v54, v53, fb, ton = 0,
         ph = 0, tr = -1, ss = 5;
  int lo = 0, bo = 1;
  fb = vb * R2 / (R1 + R2);
  v54 = comp - fb;
  v53 = v54;
  B b5 = {6.8e-6, .045, 24. / 124, 5.167, 0, 2.6, 2.6, 4.1, 1},
    b3 = {15e-6, .054, 1 / 24.4, V3, 0, P3 / V3, P3 / V3, 4.1, P3 > 0},
    b4 = {15e-6, .054, 1 / 24.4, V4, 0, P4 / V4, P4 / V4, 4.1, P4 > 0};
  // effective feedback of the PD buck: 1 V reference, 100k against 6.2k||15k
  double v5b = 5.15, v5 = 5.1, vo3 = V3, ve3 = V3, vp3 = V3, vo4 = V4, ve4 = V4, vp4 = V4, va = 5, v33 = 3.3, v11 = 1.1,
         ldo = 3.3, vpc = 5, ipc = 0, vusb = 5;
  int sel = 1;
  double tch = -1;
  int o33 = 1, o11 = 1;
  double ss33 = 1, ss11 = 1;
  double P3f = P3, P4f = P4, s5 = 5, s3 = 5;
  if (cold) {
    vi = vie = vb = vbe = vo3 = ve3 = vp3 = vo4 = ve4 = vp4 = v5b = 0;
    b5.i = b5.x = b3.i = b3.x = b4.i = b4.x = 0;
    b5.on = b3.on = b4.on = 0;
    bo = 0;
    ss = 0;
    comp = .2;
    fb = 0;
    v54 = v53 = .2;
    sel = 2;
    v5 = 4.9;
    va = 4.85;
    s5 = s3 = 0;
  }
  double Vt5 = b5.rf, Vt3 = b3.rf, Vt4 = b4.rf;
  long N = T / dt, every = A("every", 100);
  for (long k = 0; k < N; k++) {
    double t = k * dt;
    int src = t < tu;
    double Vs = V0;
    if (cold) {
      Vs = t < plug ? 0 : t < plug + r5 ? 5 * (t - plug) / r5 : fmin(V0, 5 + (V0 - 5) * (t - plug - r5) / ramp);
      src = t >= plug;
      if (!bo && vi > 13.2)
        bo = 1;
      if (vi > 3.7 && !b5.on) {
        b5.on = 1;
        s5 = 0;
      }
      if (t > tpd && bo && !b3.on && vb > 20) {
        b3.on = b4.on = 1;
        s3 = 0;
      }
      if (b5.on && s5 < 4.3e-3)
        s5 += dt;
      if (b3.on && s3 < 4.3e-3)
        s3 += dt;
      b5.rf = Vt5 * fmin(1, s5 / 4e-3);
      b3.rf = Vt3 * fmin(1, s3 / 4e-3);
      b4.rf = Vt4 * fmin(1, s3 / 4e-3);
      P3 = s3 >= 4.3e-3 ? P3f : 0;
      P4 = s3 >= 4.3e-3 ? P4f : 0;
    }
    if (ps >= 0) {
      P3 = t < ps || t > ps + 2e-3 ? P3f * lowp : P3f;
      P4 = t < ps || t > ps + 2e-3 ? P4f * lowp : P4f;
    }
    if (bo && ss < 5)
      ss += 1e-5 / css * dt;
    // boost
    if (bo && vi < 12.2) {
      bo = 0;
      lo = 0;
      ss = 0;
    }
    ph += dt;
    if (ph >= 2e-6) {
      ph -= 2e-6;
      if (bo && comp > 1.1 + 10 * Rs * iL && (ss >= 1.2 || ss > fb)) {
        lo = 1;
        ton = 0;
        tr = -1;
      }
    }
    if (lo) {
      ton += dt;
      if (tr < 0 && (10 * Rs * iL + sl * ton + 1.1 > comp || iL > Ilim))
        tr = t + 50e-9;
      if ((tr >= 0 && t >= tr && ton >= 150e-9) || ton > 1.67e-6)
        lo = 0;
    }
    double vs;
    if (lo)
      vs = iL * .0085;
    else if (bo && ss >= 1.2)
      vs = vb + iL * .0085;
    else {
      if (iL <= 0 && vi < vb + .75) {
        vs = vi;
        iL = 0;
      } else
        vs = vb + .75;
    }
    double L = iL > 10.1 ? 2.8e-6 : 4.7e-6;
    iL += (vi - iL * (Rs + .0247) - vs) / L * dt;
    if (!bo && iL < 0)
      iL = 0;
    fb = comp - v54;
    double i37 = (v54 - v53) / Rc, i54 = fb / R2 - (vb - fb) / R1 - i37;
    v54 += i54 / C2 * dt;
    v53 += i37 / C1 * dt;
    fb = comp - v54;
    comp += 2 * M_PI * 3e6 * ((bo ? fmin(ss, 1.2) : 0) - fb) * dt;
    if (comp > 3.1)
      comp = 3.1;
    if (comp < .2)
      comp = .2;
    // bucks: undervoltage stop about 3.3 V
    if (vi < 3.3)
      b5.on = 0;
    if (vb < 3.3)
      b3.on = b4.on = 0;
    bstep(&b5, vi, v5b, dt);
    bstep(&b3, vb, vo3, dt);
    bstep(&b4, vb, vo4, dt);
    // input nodes
    double Ci = 40e-6 * shr(vi) + .3e-6, Cb = 80e-6 * shr(vb) + .5e-6, ie = (vi - vie) / Re, ibe = (vb - vbe) / Re;
    if (src) {
      is += (Vs - is * Rsrc - vi) / Ls * dt;
      if (is < 0)
        is = 0;
    } else
      is = 0;
    vi += (is - iL - iin(&b5, vi, v5b) - ie - vi / 50e3) / Ci * dt;
    vie += ie / 100e-6 * dt;
    vb += ((lo ? 0 : iL) - iin(&b3, vb, vo3) - iin(&b4, vb, vo4) - ibe - vb / 50e3) / Cb * dt;
    vbe += ibe / 100e-6 * dt;
    if (vi < 0)
      vi = 0;
    if (vb < 0)
      vb = 0;
// PD outputs: buck caps, switch 28 mOhm with reverse blocking, VBUS caps, load drops out at 70 %
#define PD(vo, ve, vp, b, P, Vn)                                                                                       \
  {                                                                                                                    \
    double i1 = (vo - ve) / Re, iw = (vo - vp) / .028;                                                                 \
    if (iw < 0 || vo < 3)                                                                                              \
      iw = 0;                                                                                                          \
    if (iw > 3.6)                                                                                                      \
      iw = 3.6;                                                                                                        \
    double C = 32.5e-6 * shr(vo) + 2e-6;                                                                               \
    vo += (b.i - i1 - iw) / C * dt;                                                                                    \
    ve += i1 / 100e-6 * dt;                                                                                            \
    vp += (iw - cp(P, .7 * Vn, vp) - vp / 60e3) / (10e-6 * shr(vp) + 1e-7) * dt;                                       \
    if (vp < 0)                                                                                                        \
      vp = 0;                                                                                                          \
  }
    PD(vo3, ve3, vp3, b3, P3, V3)
    PD(vo4, ve4, vp4, b4, P4, V4)
    // U11
    static int cmp = 1, nxt = 1;
    if (v5b < vf)
      cmp = 2;
    else if (v5b > vr)
      cmp = 1;
    if (cmp != sel && tch < 0) {
      tch = t + brk;
      nxt = cmp;
    }
    if (tch >= 0 && t >= tch) {
      sel = commit ? nxt : cmp;
      tch = -1;
    }
    double i1 = 0, i2 = 0;
    if (tch < 0) {
      if (sel == 1) {
        i1 = (v5b - v5) / .022;
        if (i1 < 0)
          i1 = 0;
      } else {
        i2 = (vpc - v5) / .022;
        if (i2 < 0 || vpc < 1.6)
          i2 = 0;
        if (i2 > 12)
          i2 = 12;
      }
    }
    static double vin5 = 5, vd = 5;
    static int ov = 0;
    double Vh = pc ? 5.0 : 0;
    if (pc) {
      ipc += (Vh - ipc * .15 - vin5) / 1e-6 * dt;
    } else {
      ipc = 0;
      if (k == 0)
        vin5 = vd = vpc = 0;
    }
    if (vin5 > 5.54)
      ov = 1;
    else if (vin5 < 5.4)
      ov = 0;
    double iu = ov ? 0 : (vin5 - vpc) / .07;
    vin5 += (ipc - iu - (vin5 - vd) / 1.0) / 1e-6 * dt;
    vd += (vin5 - vd) / 4.7e-6 * dt;
    vpc += (iu - i2 - vpc / 1e4) / 3e-6 * dt;
    if (vpc < 0)
      vpc = 0;
    v5b += (b5.i - i1 - v5b / 4e4) / (62e-6) * dt;
    if (v5b < 0)
      v5b = 0;
    // 3.3 V, 1.1 V converters (average, 100 % duty in dropout), VDD regulator, USB-A ports
    if (v5 < 2.3)
      o33 = o11 = 0;
    else if (v5 > 2.45 && !o33) {
      o33 = o11 = 1;
      ss33 = 0;
    }
    if (ss33 < 1)
      ss33 += dt / 8e-4;
    double i33 = 0, i11 = 0, I33 = v33 > 1 ? .25 : .25 * v33, I11 = v11 > .5 ? .75 : 1.5 * v11;
    if (o33) {
      i33 = I33 + (fmin(3.3 * ss33, v5 - I33 * .17) - v33) * 3;
      if (i33 > 3)
        i33 = 3;
      if (i33 < 0)
        i33 = 0;
    }
    if (o11) {
      i11 = I11 + (1.1 * ss33 - v11) * 6;
      if (i11 > 3)
        i11 = 3;
      if (i11 < 0)
        i11 = 0;
    }
    v33 += (i33 - I33) / 34e-6 * dt;
    v11 += (i11 - I11) / 50e-6 * dt;
    double il = .06, vt = fmin(3.3, v5 - .32 - il * .45), id = vt > ldo ? fmin((vt - ldo) * 3 + il, .6) : 0;
    double lm = ldo > 1.7 ? il : 0;
    ldo += (id - lm - ldo * 1e-4) / 16e-6 * dt;
    double ia = (v5 - va) / .05;
    if (ia < 0)
      ia = 0;
    if (v5 < 2.3)
      ia = 0;
    if (ia > 2.6)
      ia = 2.6;
    double la = 2 * Ia * (va > 3 ? 1 : va / 3);
    va += (ia - la) / 70e-6 * dt;
    if (va < 0)
      va = 0;
    double iq = (v33 * i33 + (v33 < v5 ? 0 : 0)) / fmax(v5, 2) / .93 + 1.1 * i11 / fmax(v5, 2) / .85 + id;
    v5 += (i1 + i2 - iq - ia) / (152e-6) * dt;
    if (v5 < 0)
      v5 = 0;
    if (k % every == 0) {
      float o[17] = {t * 1e3, vi, vb, v5b, v5, v33, v11, ldo, vp3, vp4, va, iL, is, i1, i2, sel, vpc};
      fwrite(o, 4, 17, stdout);
    }
  }
  return 0;
}
