# Simulations of the TUSB8041 hub's power supply

These check the converters and the switchover between charger and PC before anything is built.
**They do not replace measurements on a real board.** See [limits](#limits).

Two kinds of models were used:

| Files | What | Needs |
|---|---|---|
| `spice.py` | LTspice netlists for TI's switching models of the LMR33630 (5 V rail and both PD outputs) and the LM5122 (boost) | [LTspice](https://www.analog.com/ltspice), TI's models |
| `boost.c`, `board.c`, `run.py` | own models from data sheet values: the boost alone, and the whole board from the charger to the USB ports | gcc, Python with numpy |

TI's models are not included here because of their licence. Download them from TI:
[LMR33630 (SNVMBF9)](https://www.ti.com/lit/zip/snvmbf9) and [LM5122 (SNVM416)](https://www.ti.com/lit/zip/snvm416).
`spice.py` corrects a few lines that LTspice does not accept.

```
python3 run.py                                                # all results of the own models, under a minute
python3 spice.py LMR33630A_TRANS.lib LM5122_TRANS.LIB out     # writes the netlists
cd out/rail5_step_20V && LTspice -b -Run rail5_step_20V.net   # minutes per case
python3 spice.py --show out/rail5_step_20V/rail5_step_20V.raw
```

Supplies used for the whole board:

| Name | Charger | PD port 3 | PD port 4 |
|---|---|---|---|
| 20 V / 100 W | 20 V | 20 V, 60 W | 9 V, 18 W |
| 28 V / 140 W | 28 V | 20 V, 60 W | 20 V, 50 W |
| 15 V / 45 W | 15 V | 9 V, 25 W | 5 V, no load |

## Result that changed the board: unplugging the charger

When the charger is unplugged, U11 has to move the 5 V rail from the buck to the PC.
Originally U11's input PR1 had only a divider (R42 30 kΩ, R43 10 kΩ), so U11 left the buck and returned to it at the
same voltage. As soon as U11 disconnects the load, the buck's voltage recovers, and U11 switches back: in the
simulation 25 to 27 times. The 5 V rail fell to 2.3 V, and the 3.3 V and 1.1 V supplies failed. The hub would have
reset although the PC was connected.

R128 (200 kΩ from U11's status output to PR1) and R42 = 33 kΩ add hysteresis:

| | leaves the buck below | returns above |
|---|---|---|
| nominal | 3.94 V | 4.47 V |
| with the tolerance of U11 (±8 %) and the resistors (1 %) | 3.53 to 4.36 V | 4.05 to 4.90 V |

In normal operation the buck delivers 5.06 to 5.17 V, and at least 4.85 V during a load step.

Lowest voltages after unplugging at full load, PC connected. They are the same for all three supplies:

| | Switchovers | 5 V rail | 3.3 V | 1.1 V | STM32 supply | USB-A |
|---|---|---|---|---|---|---|
| without hysteresis | 25 to 27 | 2.30 V | ≤ 0.44 V | 0 V | ≤ 2.2 V | ≤ 0.9 V |
| with R128 | 1 | 3.74 V | 3.30 V | 1.10 V | 3.30 V | 3.68 V |
| with R128, lowest threshold | 1 | 3.33 V | 3.30 V | 1.10 V | 3.11 V | 3.27 V |
| with R128, highest threshold | 1 | 4.17 V | 3.30 V | 1.10 V | 3.30 V | 4.09 V |

So the hub keeps running. Devices on the USB-A ports see a dip below the 4.75 V of USB and may reset. Afterwards they are
supplied by the PC: with 0.9 A at the USB-A ports the model gives 4.4 V there, assuming 5.0 V and 0.15 Ω for PC port and cable.

Time after unplugging, in µs (with R128):

| | 20 V / 100 W | 28 V / 140 W | 15 V / 45 W |
|---|---|---|---|
| Boost switches off (input below 12.2 V) | 103 | 362 | 61 |
| PD port 3 is 10 % low | 272 | 407 | 1295 |
| PD port 4 is 10 % low | 839 | 411 | no load |
| U11 switches to the PC | 1211 | 1568 | 995 |

Without a PC everything is off after about 2 ms. No net rises above its normal voltage in any case.

## Plugging in the charger

The hub runs from the PC. The charger's voltage rises to 5 V within 1 ms and to its final value within another 3 ms. The PD
ports are enabled 30 ms after plugging in.

- U11 switches once to the buck. The 5 V rail dips to 4.27 V; 3.3 V and 1.1 V do not change
- The output of the boost peaks at 24.9 V (20 V and 15 V charger); with 28 V the input passes through
- While the input capacitors charge, the coil current stays below 5 A. If the charger goes from 5 V to its final voltage in
  0.7 ms, the charger has to supply up to 8.6 A for a moment (28 V)
- **Worst case:** if 5 V appear at once, as from a plug with voltage already on it, the coil current reaches 13 A and the
  input current 20 A. That is above the boost's current limit, which cannot act here because the current flows through the
  high-side transistor's diode. This case is only roughly modelled, and plugging a live 20 V supply into the barrel jack was not
  simulated. Connect the barrel jack before switching the supply on
- Enabling both PD ports at full load pulls the boost's output down to 23.6 V at most, and does not affect the 5 V rail

## Everything loaded at the same time

Both PD ports step from 5 % to full load at the same moment and back 2 ms later, while the 5 V rail is loaded:

| | 20 V / 100 W | 28 V / 140 W | 15 V / 45 W |
|---|---|---|---|
| Boost output (target 24.7 V; 28 V passes through) | 23.63 to 25.73 V | 27.03 to 28.28 V | 24.25 to 25.16 V |
| PD port 3 | 19.04 to 20.84 V | 19.04 to 20.84 V | 8.16 to 9.70 V |
| PD port 4 | 8.41 to 9.50 V | 19.21 to 20.70 V | 5.00 V |
| 5 V rail | 5.12 V | 5.12 V | 5.12 V |

The converters do not disturb each other noticeably.

## 5 V rail and PD outputs (TI's LMR33630 model)

Load steps 0.3 → 3 → 0.3 A:

| Converter | Input | Lowest | Highest | Ripple at 3 A |
|---|---|---|---|---|
| 5 V rail | 12 V | 4.85 V | 5.33 V | 10 mV |
| 5 V rail | 20 V | 4.86 V | 5.33 V | 3 mV |
| 5 V rail | 28 V | 4.87 V | 5.33 V | 2 mV |
| PD, 5 V | 24.7 V | 3.83 V, 4.09 V if settled before | 5.73 V | 12 to 30 mV |
| PD, 9 V | 24.7 V | 7.75 V | 9.76 V | 22 mV |
| PD, 15 V | 24.7 V | 13.68 V | 15.83 V | 25 mV |
| PD, 20 V | 24.7 V | 18.65 V | 20.86 V | 25 mV |

The full step within 2 µs is a hard test. The drop at a PD output of 5 V is large. A capacitor across the upper feedback
resistor or a better output capacitor raises the 4.09 V to 4.27 V at most, so neither was added.

Other cases:

| Case | Result |
|---|---|
| Start-up, 5 V rail, 3 A | 4.0 ms, 5.06 V, no overshoot, coil up to 3.75 A |
| Start-up, 5 V rail, no load | 4.2 ms, 5.23 V |
| Start-up, PD 20 V, 3 A | 4.1 ms, 19.9 V, coil up to 3.9 A |
| Start-up, PD 5 V, no load | 4.5 ms, 5.31 V (6 % high) |
| PD 5 → 20 V, 1 A | 0.7 ms, peak 20.26 V |
| PD 20 → 5 V | 3 A: 0.5 ms, lowest 4.64 V; 1 A: 1.6 ms, lowest 4.88 V |
| PD 20 → 9 V, 3 A | 0.35 ms, lowest 8.73 V |
| PD 20 → 5 V, no load | about 40 ms through the discharge resistors (calculated, not simulated) |
| PPS step of 100 mV up and down, 3 A, at 5 V and 9 V | settles within 0.2 ms without overshoot |

**PPS:** the steps are clean. At 3 A the output is about 80 to 110 mV below the value set, mostly from the sense
resistor; the firmware has to correct this using the measured voltage. The adjustable current limit of PPS is not
simulated, because it is a control loop in the firmware, which does not exist yet.

**Lasting short circuit** (20 mΩ for 3 ms, from 1 A):

| | 5 V rail | PD, 20 V |
|---|---|---|
| Highest coil current | 4.54 A | 4.47 A |
| Limits the current for | 1.5 ms | 3 ms, until the short ends |
| Then off, tries again after | 9 ms in the model | 9 ms in the model |
| After the short is gone | 5.13 V, peak 5.29 V | 20 V, peak 20.27 V |

The model shortens the pause between attempts to save computing time; the real one is much longer.
The port switches behind the converters are not part of the model. They should switch off before the converters do.

## Boost (LM5122)

Own model; where TI's model ran the same case, its result is in brackets:

| Case | Lowest | Highest |
|---|---|---|
| Load 0.3 → 2 → 0.3 A, 13.5 V input | 23.96 V | 25.48 V |
| Load 0.3 → 2.2 → 0.3 A, 15 V input | 23.95 V | 25.49 V |
| Load 0.3 → 3.6 → 0.3 A, 20 V input | 23.59 V | 25.87 V |
| the same with weak (cold) capacitors | 22.85 V | 26.58 V |
| Load 8 → 90 → 8 W, 20 V input | 23.52 V | 25.88 V |
| Input 15 → 20 V, 1 A | 24.69 V | 25.13 V |
| Input 20 → 15 V, 1 A | 24.39 V | 24.75 V |
| Input 20 → 28 V, 2 A: passes the input through | 24.69 V | 27.72 V (27.72 V) |
| Input 28 → 20 V within 5 ms, 2 A | 23.15 V | 27.69 V |
| Overload 6 A, 15 V input | 19.8 V (19.7 V) | coil 9.5 A |

With the load starting at 0.5 A instead of 0.3 A, both models agree within 50 mV:

| Input, load | TI's model | Own model |
|---|---|---|
| 20 V, 0.5 → 3.6 → 0.5 A | 23.51 to 25.90 V | 23.54 to 25.92 V |
| 15 V, 0.5 → 2.2 → 0.5 A | 23.94 to 25.48 V | 23.97 to 25.48 V |
| 13.5 V, 0.5 → 2 → 0.5 A | 23.99 to 25.43 V | 24.03 to 25.43 V |

- **Start-up**, 20 V, 1 A: TI's model reaches 24 V after 11.7 ms, peaks at 24.81 V and settles at 24.72 V; coil up to
  2.9 A. Own model: peak 24.83 V, 24.73 V
- **Lasting overload**, 15 V, 6 A: TI's model limits the coil current to 9.5 A, the output falls to 19.6 V, and the boost
  switches off after 1.9 ms with C40 (restart capacitor) reduced to a tenth to save computing time; about 18 ms with the
  real value. **Switched off does not mean disconnected:** the input still feeds the output through Q5's diode (13.8 V,
  the full 6 A). This is a property of every boost converter. Loads behind the PD converters are limited by these; a short
  directly at the boost's output is only limited by the charger. The restart was not reached in the simulated 7 ms
- **Stability:** TI's averaged model gives a crossover of 3 to 10 kHz with 108 to 122° phase margin and 15 to 21 dB gain
  margin; with changed component values at least 58° and 12 dB
- **Power** before the current limit acts: 86 / 99 / 142 W at 13.5 / 15 / 20 V with the lowest limit, typically
  99 / 111 / 161 W

## Limits

- Typical parts at room temperature, unless stated otherwise. Ceramic capacitors are reduced for DC voltage by estimate
- Nothing about heat, interference, or the influence of the layout (only estimated resistances of planes and parts)
- In the whole-board model the three buck converters are averaged, with control constants taken from TI's model. The
  switches U11 and U44 and the protection parts are simplified to data sheet values
- The soft-start of the converters is shortened in the cases that do not examine the start-up
- The firmware is not modelled, including its reaction to a missing charger
