#!/usr/bin/env python3
"""Netlists for LTspice with TI's models of the LMR33630 and LM5122 (TUSB8041 hub).

TI's models are not part of this repository. Download and unpack
  https://www.ti.com/lit/zip/snvmbf9  (LMR33630A_TRANS.lib)
  https://www.ti.com/lit/zip/snvm416  (LM5122_TRANS.LIB)

  python3 spice.py LMR33630A_TRANS.lib LM5122_TRANS.LIB out    writes out/<case>/<case>.net
  LTspice -b -Run <case>.net                                   in the folder of the case
  python3 spice.py --show out/<case>/<case>.raw                prints output voltage and coil current
"""
import os, re, sys

# LTspice does not accept nested braces, and "0 .5" in the model is meant as 0.5
LMR = [('0 .5', '0.5'), ('0, {1u*\n+  (1+ 4*FASTSS))}    }', '0, 1u*\n+  (1+ 4*{FASTSS}))    }'),
       ('{{imaxpk-iminpk}/{vcomp_maxpk-vcomp_min}}', '{(imaxpk-iminpk)/(vcomp_maxpk-vcomp_min)}'),
       ('{{imaxvy}/{gain_comp2i}}', '{imaxvy/gain_comp2i}')]
SHORT = """Iload rail 0 1
Ssh rail 0 sc 0 SX
.model SX SW(Ron=20m Roff=1Meg Vt=.5 Vh=.1)
Vsc sc 0 pulse(0 1 100u 1u 1u {ms}m 90m)"""
DISCHARGE = """Rdis rail dd 235
Sd dd 0 sg 0 SX
.model SX SW(Ron=20m Roff=10Meg Vt=.5 Vh=.1)
Vsg sg 0 pulse(0 1 100u 1u 1u 50m 90m)"""
dac = lambda v: round((23.4 - v) / 6.25, 4)   # DAC voltage for an output voltage
# remaining capacitance of the 10 uF / 50 V capacitors with DC voltage
share = lambda v: .85 if v < 7 else .65 if v < 11 else .5 if v < 14 else .4 if v < 17 else .25


def step(a, b, t0=90, t1=400):
    return f'Iload rail 0 pwl(0 0 1u {a} {t0}u {a} {t0 + 2}u {b} {t1}u {b} {t1 + 2}u {a})'


def buck(vin, v, load, stop, power_stage, cold, fast=''):
    start = '' if cold else f"""
.ic V(o5)={v} V(rail)={v} V(sw)={v} V(vin)={vin} V(vcc)=5 V(boot)={v + 5} V(fb)=1 V(cx)=0 V(cy)=0 V(cinx)=0 V(cex)=0"""
    return f"""* LMR33630A
.lib lmr.lib
Vin vs 0 {vin}
Rs vs vin 30m
Cin vin cinx 10u
Rcin cinx 0 5m
Ce vin cex 100u
Rce cex 0 .8
X1 0 boot en fb pg 0 sw vcc vin LMR33630A_TRANS {fast}
Ven en 0 pwl(0 0 2u 0 2.1u 5)
Cb boot sw 100n
Cvcc vcc 0 1u
Rpg pg vcc 100k
{power_stage}
{load}
.tran 0 {stop} 0 100n
.save V(rail) I(L1) V(sw){start}
.options method=gear
.end
"""


def rail5(vin, load, stop, cold=False, fast=''):
    """5 V buck U10; cold: only its own capacitors, +5V is connected later by U11"""
    return buck(vin, 5.167, load, stop, f"""L1 sw lx 6.8u
Rl lx o5 45m
Co o5 cx 62u
Rco cx 0 1.5m
Rm o5 rail 35m
Cr rail cy {1 if cold else 145}u
Rcr cy 0 1m
R1 o5 fb 100k
R2 fb 0 24k""", cold, fast)


def pd(v, load, stop, cold=False, vdac=None, cap=None, fast=''):
    """PD buck U14/U24 behind the boost"""
    s = buck(24.7, v, load, stop, f"""L1 sw lx 15u
Rl lx o5 54m
Co o5 cx {30 * (cap or share(v)):.1f}u
Rco cx 0 1.5m
Ck o5 cy 100u
Rck cy 0 .8
Rs2 o5 rail 25m
Cr rail 0 2u
R1 o5 fb 100k
R2 fb 0 6.2k
R3 fb df 15k
Cdf df 0 100n
Rdf df dac 1k
Vdac dac 0 {vdac or dac(v)}""", cold, fast)
    return s if cold else s.replace('V(cx)=0', f'V(cx)=0 V(df)={dac(v)}')


def boost(vin, load, stop, css='0.3n', cres='470n', v0=None, cold=False):
    """LM5122, starts from VBST = VIN; css: soft-start capacitor (board: 100n)"""
    v0 = v0 or vin
    return f"""* LM5122
.lib lm.lib
Vin vs 0 {vin if not isinstance(vin, str) else vin}
Ls vs vs2 0.5u Rser=0.1
Ci vs2 ci 14u
Rci ci 0 2m
Ce vs2 ce 100u
Rce ce 0 .8
R28 vs2 lin 8m
R29 vs2 csp 100
R30 lin csn 100
C44 csp csn 100p
L3 lin sw 4.7u Rser=25m
XQ4 lo sw 0 POWERMOS PARAMS: RDSON=6.9m Ciss=690p Crss=38p Coss=150p VSP=2.5 RG=2
XQ5 ho vo sw POWERMOS PARAMS: RDSON=6.9m Ciss=690p Crss=38p Coss=150p VSP=2.5 RG=2
Cb bst sw 100n
Db vcc bst DB
.model DB D(Is=1n N=1.7 Rs=.5)
Cv vcc 0 10u
Co vo co 16u
Rco co 0 1m
Ck vo ck 100u
Rck ck 0 .8
R35 vo fb 100k
R36 fb 0 5.1k
R37 comp cz 22k
C53 cz fb 10n
C54 comp fb 330p
Css ss 0 {css}
Cres res 0 {cres}
R26 slp 0 33k
R25 rt 0 18k
R27 vcc mode 100k
Vuv uv 0 pwl(0 0.7 2u 0.7 2.1u 1.82)
Ropt opt 0 1
Rso so 0 1Meg
X9 slp res fb ho lo ss sw 0 mode 0 bst comp so rt csn csp vcc vs2 uv opt 0 LM5122_TRANS
{load}
.tran 0 {stop} 0 50n
.save V(vo) I(L3) V(vs2) V(comp) V(ss) V(res)
.ic V(vo)={v0} V(vs)={v0} V(vs2)={v0} V(lin)={v0} V(sw)={v0} V(csp)={v0} V(csn)={v0} V(co)=0 V(ck)=0 V(ci)=0 V(ce)=0
+ V(vcc)={0 if cold else 7.6} V(bst)={v0 + (0 if cold else 7)} V(ss)=0 V(res)=0 I(L3)=0 I(Ls)=0
.options method=gear
.end
"""


def bstep(a, b):
    return f'Iload vo 0 pwl(0 0 100u 0 120u {a} 2m {a} 2.01m {b} 3.5m {b} 3.51m {a})'


def cases():
    F = 'FASTSS=1'    # shortens the hiccup pause; the soft-start is shortened in the model copy
    c = {f'rail5_step_{v}V': rail5(v, step(.3, 3), '700u', fast=F) for v in (12, 20, 28)}
    c.update({f'pd_step_{v}V': pd(v, step(.3, 3), '700u', fast=F) for v in (5, 9, 15, 20)})
    c['rail5_short'] = rail5(20, SHORT.format(ms=3), '16m', fast=F)
    c['pd_short_20V'] = pd(20, SHORT.format(ms=3), '16m', fast=F)
    c['pd_raise_5_20V'] = pd(5, 'Iload rail 0 1', '1.2m', vdac=f'pwl(0 {dac(5)} 90u {dac(5)} 91u {dac(20)})', cap=.5, fast=F)
    for b, i, t in ((5, 3, '1.1m'), (5, 1, '2.6m'), (9, 3, '0.9m')):
        c[f'pd_lower_20_{b}V_{i}A'] = pd(20, f'Iload rail 0 {i}\n{DISCHARGE}', t, vdac=f'pwl(0 {dac(20)} 100u {dac(20)} 101u {dac(b)})', cap=.5, fast=F)
    for v in (5, 9):
        c[f'pd_pps_{v}V'] = pd(v, 'Iload rail 0 3', '650u', vdac=f'pwl(0 {dac(v)} 250u {dac(v)} 251u {dac(v + .1)} 450u {dac(v + .1)} 451u {dac(v)})', fast=F)
    c['rail5_start_3A'] = rail5(20, 'Rload rail 0 1.72', '6m', cold=True)
    c['rail5_start_idle'] = rail5(20, 'Rload rail 0 170', '6m', cold=True)
    c['pd_start_5V_idle'] = pd(5, 'Rload rail 0 500', '6m', cold=True)
    c['pd_start_20V_3A'] = pd(20, 'Rload rail 0 6.67', '6m', cold=True)
    c['boost_step_20V'] = boost(20, bstep(.5, 3.6), '5m')
    c['boost_step_15V'] = boost(15, bstep(.5, 2.2), '5m')
    c['boost_step_13V5'] = boost(13.5, bstep(.5, 2), '5m')
    c['boost_overload_15V'] = boost(15, 'Iload vo 0 pwl(0 0 100u 0 120u 1 2m 1 2.01m 6)', '4m')
    c['boost_hiccup_15V'] = boost(15, 'Iload vo 0 pwl(0 0 100u 0 120u 1 1.5m 1 1.51m 6)', '7m', cres='47n')
    c['boost_pass_through'] = boost('pwl(0 20 2m 20 2.2m 28)', 'Iload vo 0 pwl(0 0 100u 0 120u 2)', '4m', v0=20)
    c['boost_start_20V'] = boost(20, 'Iload vo 0 1', '18m', css='100n', cold=True)
    return c


def show(f):
    import numpy as np
    b = open(f, 'rb').read()
    k = b.index('Binary:\n'.encode('utf-16le'))
    h, d = b[:k].decode('utf-16le'), b[k + 16:]
    nv, n = (int(re.search(rf'No\. {x}:\s*(\d+)', h)[1]) for x in ('Variables', 'Points'))
    names = [l.split('\t')[2].lower() for l in h.split('Variables:\n')[1].strip().split('\n')[:nv]]
    t = np.dtype([('t', '<f8'), ('x', '<f8' if 'double' in h else '<f4', (nv - 1,))])
    a = np.frombuffer(d, t, n)
    ms, out = np.abs(a['t']) * 1e3, a['x'][:, names.index('v(rail)' if 'v(rail)' in names else 'v(vo)') - 1]
    coil = a['x'][:, next(i for i, x in enumerate(names) if x.startswith('i(l')) - 1]
    for x in np.linspace(0, ms[-1], 41)[:-1]:
        q = (ms >= x) & (ms < x + ms[-1] / 40)
        if q.any():
            print(f'{x:8.3f} ms  {out[q].min():7.3f} .. {out[q].max():7.3f} V   {coil[q].min():6.2f} .. {coil[q].max():6.2f} A')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--show']:
        show(sys.argv[2])
    elif len(sys.argv) == 4:
        lmr, lm = (open(f).read() for f in sys.argv[1:3])
        for a, b in LMR:
            assert a in lmr, a
            lmr = lmr.replace(a, b)
        quick = lmr.replace('0, 1u*', '0, 40u*')    # soft-start in about 20 us instead of 4 ms
        for n, t in cases().items():
            d = f'{sys.argv[3]}/{n}'
            os.makedirs(d, exist_ok=True)
            boo = n.startswith('boost')
            open(f'{d}/{"lm" if boo else "lmr"}.lib', 'w').write(lm if boo else lmr if 'start' in n else quick)
            open(f'{d}/{n}.net', 'w').write(t)
            print(n)
    else:
        sys.exit(__doc__)
