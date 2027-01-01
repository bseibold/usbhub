#!/usr/bin/env python3
"""Boost and whole-board simulations of the TUSB8041 hub. Needs gcc and numpy: python3 run.py"""
import os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
for n in ('boost', 'board'):
    subprocess.run(['gcc', '-O2', '-w', '-o', f'{TMP}/{n}', f'{HERE}/{n}.c', '-lm'], check=True)


def run(prog, args, cols):
    p = subprocess.run([f'{TMP}/{prog}'] + args.split(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, '<f4').reshape(-1, cols)


BOOST = {
    'start-up, 15 V, no load': 'hot=0 vin=0:15 i=0:0 T=30 every=200',
    'start-up, 20 V, 1 A': 'hot=0 vin=0:20 i=0:1 T=30 every=200',
    'load 0.3-2-0.3 A, 13.5 V': 'vin=0:13.5 i=0:.3,3:.3,3.01:2,6:2,6.01:.3 T=9',
    'load 0.3-2.2-0.3 A, 15 V': 'vin=0:15 i=0:.3,3:.3,3.01:2.2,6:2.2,6.01:.3 T=9',
    'load 0.3-3.6-0.3 A, 20 V': 'vin=0:20 i=0:.3,3:.3,3.01:3.6,6:3.6,6.01:.3 T=9',
    'load 8-90-8 W, 20 V': 'vin=0:20 i=0:.1 p=0:8,3:8,3.01:90,6:90,6.01:8 T=9',
    'same as 0.3-3.6 A, cold capacitors': 'vin=0:20 i=0:.3,3:.3,3.01:3.6,6:3.6,6.01:.3 T=9 cer=10 esr=2',
    'input 15-20 V, 1 A': 'vin=0:15,3:15,3.2:20 i=0:1 T=9',
    'input 20-15 V, 1 A': 'vin=0:20,3:20,3.2:15 i=0:1 T=9',
    'input 20-28 V, 2 A': 'vin=0:20,3:20,3.2:28 i=0:2 T=9',
    'input 20-28-20 V slowly, 2 A': 'vin=0:20,3:20,8:28,13:20 i=0:2 T=15',
    'overload 6 A, 15 V': 'vin=0:15 i=0:1,3:1,3.01:6 T=6',
}
NET = 't VIN VBST V5_BUCK +5V +3V3 +1V1 VDD P3_VBUS P4_VBUS USB-A IL Isrc I1 I2 sel PC_VBUS'.split()
SUPPLY = {
    '20 V / 100 W': 'vin=20 v3=20 p3=60 v4=9 p4=18',
    '28 V / 140 W': 'vin=28 v3=20 p3=60 v4=20 p4=50',
    '15 V / 45 W': 'vin=15 v3=9 p3=25 v4=5 p4=0.01',
}


def thresholds(r42, r43, rh=None, vref=1.0, vdd=3.3, pullup=10.0):
    """V5_BUCK at which U11 switches to the PC and back to the buck (kOhm, V)."""
    if not rh:
        return (vref * (1 + r42 / r43),) * 2
    fall = vref * (1 + r42 / r43 + r42 / (rh + pullup)) - vdd * r42 / (rh + pullup)
    return fall, vref * (1 + r42 / r43 + r42 / rh)


def span(d, t0, t1=1e9):
    q = (d[:, 0] >= t0) & (d[:, 0] < t1)
    v = ' '.join(f'{NET[i]} {d[q, i].min():.2f}..{d[q, i].max():.2f}' for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16))
    return f'{v} | U11 switches {int((np.diff(d[q, 15]) != 0).sum())}'


if __name__ == '__main__':
    print('# Boost: lowest/highest VBST after 2.8 ms, highest coil current')
    with ThreadPoolExecutor(4) as ex:
        for k, d in zip(BOOST, ex.map(lambda a: run('boost', a, 8), BOOST.values())):
            a = d[:, 0] > 2.8
            print(f'{k:36s} {d[a, 1].min():6.2f} {d[a, 1].max():6.2f} V  end {d[-500:, 1].mean():6.2f} V  {d[:, 2].max():5.1f} A')
    print('# Boost: loop gain (Hz, dB, degrees), phase margin = 180 + degrees at 0 dB')
    for v, i in ((13.5, 2), (20, 3.6)):
        print(f'{v} V, {i} A:')
        for f in (1000, 3000, 5000, 8000, 12000, 20000, 45000):
            T = 8 + 2 * round(6000 / f)
            print('  ', subprocess.run([f'{TMP}/boost', f'vin=0:{v}', f'i=0:{i}', 'inj=.05', f'f={f}', f'T={T}'], capture_output=True, text=True).stdout.strip())
    new, old = thresholds(33, 10, 200), thresholds(30, 10)
    lo = min(thresholds(33 * a, 10 / a, 200, v) for v in (.92, 1.08) for a in (.99, 1.01))
    hi = max(thresholds(33 * a, 10 / a, 200, v) for v in (.92, 1.08) for a in (.99, 1.01))
    th = lambda x: f' vf={x[0]} vr={x[1]}'
    jobs = []    # title, arguments, evaluation
    for k, a in SUPPLY.items():
        for n, x, pc in (('R42 30k, no R128', old, 1), ('R128 200k', new, 1), ('lowest threshold', lo, 1), ('highest threshold', hi, 1), ('R128, no PC', new, 0)):
            jobs.append((f'unplugged, {k}, {n}', a + th(x) + f' pc={pc} T=6 every=40', lambda d: [span(d, 1)]))
    for k, a in SUPPLY.items():
        jobs.append((f'PD load 5-100-5 %, {k}', a + th(new) + ' T=7 unplug=99 ps=1', lambda d: [span(d, .9)]))
    peak = lambda d: f'highest coil current {d[:, 11].max():.1f} A, source current {d[:, 12].max():.1f} A'
    for k, a in SUPPLY.items():
        a += th(new) + ' usba=.9 unplug=999 plug=1 every=100'
        jobs.append((f'plugged in, {k}', a + ' T=45 pd=30', lambda d: [peak(d), span(d, 0), 'PD ports on: ' + span(d, 30)]))
        for n, x in (('full voltage in 0.7 ms', ' ramp=.7'), ('5 V at once', ' r5=.01')):
            jobs.append((f'plugged in, {k}, {n}', a + ' T=12 pd=99' + x, lambda d: [peak(d)]))
    print('# Board: lowest..highest voltages')
    with ThreadPoolExecutor(4) as ex:
        for (n, a, f), r in zip(jobs, ex.map(lambda j: j[2](run('board', j[1], 17)), jobs)):
            print(n, *r, sep='\n    ')
