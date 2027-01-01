// LM5122 boost converter of the TUSB8041 hub, switching model in 5 ns steps.
// Data sheet values: peak current mode, 75 mV / 8 mOhm current limit, slope compensation
// 6e9 / R26, 3 MHz error amplifier, 150 ns minimum on-time, 330 ns forced off-time,
// forced PWM, high side on all the time when the input is above the target.
// Output: float32 records of time [ms], VBST, coil current, VIN, COMP, source current, load current, low side on.
// Parameters are given as name=value, curves as time_ms:value,time_ms:value. With inj/f: loop gain at f [Hz, dB,
// degrees].
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct {
  double t, v;
} P;
static P vin[20], il[20], pw[20];
static int nv, ni, np;
static int rd(const char *s, P *p) {
  int n = 0;
  char b[500];
  strcpy(b, s);
  for (char *q = strtok(b, ","); q; q = strtok(0, ",")) {
    sscanf(q, "%lf:%lf", &p[n].t, &p[n].v);
    p[n].t *= 1e-3;
    n++;
  }
  return n;
}
static double at(P *p, int n, double t) {
  if (t <= p[0].t)
    return p[0].v;
  for (int i = 1; i < n; i++)
    if (t < p[i].t)
      return p[i - 1].v + (p[i].v - p[i - 1].v) * (t - p[i - 1].t) / (p[i].t - p[i - 1].t);
  return p[n - 1].v;
}
double A(int c, char **v, const char *k, double d) {
  int n = strlen(k);
  for (int i = 1; i < c; i++)
    if (!strncmp(v[i], k, n) && v[i][n] == '=')
      return atof(v[i] + n + 1);
  return d;
}
const char *S(int c, char **v, const char *k, const char *d) {
  int n = strlen(k);
  for (int i = 1; i < c; i++)
    if (!strncmp(v[i], k, n) && v[i][n] == '=')
      return v[i] + n + 1;
  return d;
}
int main(int c, char **v) {
  nv = rd(S(c, v, "vin", "0:20"), vin);
  ni = rd(S(c, v, "i", "0:0.3"), il);
  np = rd(S(c, v, "p", "0:0"), pw);
  double T = A(c, v, "T", 6) * 1e-3, dt = 5e-9, L = A(c, v, "L", 4.7) * 1e-6, Rs = .008,
         Cer = A(c, v, "cer", 16) * 1e-6, Ce = A(c, v, "ce", 100) * 1e-6, Re = A(c, v, "esr", .6),
         Ci = A(c, v, "ci", 14) * 1e-6, Cie = 100e-6, Ls = A(c, v, "ls", 1) * 1e-6, Rsrc = A(c, v, "rs", .1);
  double R1 = 1e5, R2 = 5.1e3, Rc = A(c, v, "rc", 22) * 1e3, C1 = A(c, v, "cc", 10) * 1e-9,
         C2 = A(c, v, "cp", 330) * 1e-12, sl = 6e9 / (A(c, v, "slope", 33) * 1e3), lim = A(c, v, "lim", 75) * 1e-3 / Rs,
         css = A(c, v, "css", 100) * 1e-9, fs = 500e3, vmax = 3.1, satI = 10.1;
  double inj = A(c, v, "inj", 0), finj = A(c, v, "f", 5000);
  int ss0 = (int)A(c, v, "hot", 1), every = (int)A(c, v, "every", 20);
  double V0 = at(vin, nv, 0), Vn = 1.2 * (1 + R1 / R2), vo = ss0 ? fmax(Vn, V0) : V0, ve = vo, vi = V0, vie = V0,
         is = 0, iL = 0, ss = ss0 ? 1.3 : 0, comp = 1.1, fb = vo * R2 / (R1 + R2), v54, v53, ton = 0, tclk = 0,
         tres = 0;
  if (!ss0) {
    fb = vo * R2 / (R1 + R2);
    comp = .2;
  }
  v54 = comp - fb;
  v53 = comp - fb;
  int on = 0;
  double tr = -1;
  long N = T / dt;
  double ph = 1 / fs;
  int lo = 0;
  long ncl = 0, cyc = 0;
  double sr = 0, si = 0, ur = 0, ui = 0;
  for (long k = 0; k < N; k++) {
    double t = k * dt;
    ph += dt;
    if (ph >= 1 / fs) {
      ph -= 1 / fs;
      cyc++;
      if ((ss0 || ss >= fb - .02) && comp > 1.1 + 10 * Rs * iL) {
        lo = 1;
        ton = 0;
        tr = -1;
      }
    }
    double ics = iL;
    if (lo) {
      ton += dt;
      double ramp = 10 * Rs * ics + sl * ton + 1.1;
      int cl = ics > lim;
      if (tr < 0 && (ramp > comp || cl)) {
        tr = t + 50e-9;
        if (cl)
          ncl++;
      }
      if ((tr >= 0 && t >= tr && ton >= 150e-9) || ton > 1 / fs - 330e-9)
        lo = 0;
    }
    double Rds = .0085;
    double vsw = lo ? iL * Rds : vo + iL * Rds;
    if (!ss0 && ss < 1.2 && !lo) {
      if (iL <= 0 && vi < vo + .7) {
        vsw = vi;
        iL = 0;
      } else
        vsw = vo + .7 * (comp < 1.0) + iL * Rds;
    }
    double Leff = fabs(iL) < satI ? L : L * .6;
    double dI = (vi - iL * (Rs + .0247) - vsw) / Leff;
    double ild = at(il, ni, t) + at(pw, np, t) / fmax(vo, 5);
    double ice = (vo - ve) / Re;
    double io = (lo ? 0 : iL) - ild - ice;
    double vs = at(vin, nv, t) - is * Rsrc;
    double di = (vs - vi) / Ls;
    double iie = (vi - vie) / .6;
    iL += dI * dt;
    vo += io / Cer * dt;
    ve += ice / Ce * dt;
    vi += (is - iL - iie) / Ci * dt;
    vie += iie / Cie * dt;
    is += di * dt;
    if (is < 0)
      is = 0;
    if (vo < 0)
      vo = 0;
    if (ss < 5)
      ss += 10e-6 / css * dt;
    double ref = fmin(ss, 1.2);
    double x = inj ? inj * sin(2 * M_PI * finj * t) : 0;
    double vx = vo + x;
    double i37 = (v54 + 0 - v53) / Rc;
    double i54 = fb / R2 - (vx - fb) / R1 - i37;
    v54 += i54 / C2 * dt;
    v53 += i37 / C1 * dt;
    fb = comp - v54;
    comp += 2 * M_PI * 3e6 * (ref - fb) * dt;
    if (comp > vmax)
      comp = vmax;
    if (comp < .2)
      comp = .2;
    fb = comp - v54;
    if (inj && t > T / 2) {
      double a = 2 * M_PI * finj * t;
      sr += vo * cos(a);
      si += vo * sin(a);
      ur += vx * cos(a);
      ui += vx * sin(a);
    }
    if (!inj && k % every == 0) {
      float o[8] = {t * 1e3, vo, iL, vi, comp, is, ild, lo};
      fwrite(o, 4, 8, stdout);
    }
  }
  if (inj) {
    double d = ur * ur + ui * ui;
    double re = -(sr * ur + si * ui) / d, im = -(-si * ur + sr * ui) / d;
    printf("%g %g %g\n", finj, 20 * log10(hypot(re, im)), atan2(im, re) * 180 / M_PI);
  }
  fprintf(stderr, "limit cycles %ld of %ld\n", ncl, cyc);
  return 0;
}
