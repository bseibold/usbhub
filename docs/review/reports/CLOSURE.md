# CH634X · Phase 1 review of the five open areas

**Recommendation for consumer use.** Resolve the shared supply before prototype release. The [findings register](../FINDINGS.md) records three design conflicts, 20 conditional findings, 28 verification items and three withdrawn claims. USB-01, SI-01 and PCB-02 require no corrective action on their original premises. The remaining P0 decisions are PWR-01, PWR-02, PWR-03, PWR-05 and USB-08.

Revision 62735c0. Review the power assumptions before prototype release for the proposed use case. Findings apply to the routed KiCad source and its default population. They do not establish conformity. The owner should preserve the stated dual-source feature until a change is approved.

| Review | Desk verdict | Evidence required to close the product requirement |
|---|---|---|
| Power protection and margins | **PWR-01 stands.** The 3 A continuous target exceeds U6 by 0.5 A. Input current entitlement and source-loss protection are unproven. | Agree source and simultaneous port ratings. Approve a protected architecture. Demonstrate compliant draw, no host overload or backfeed and positive worst-case thermal/voltage margins in every source state. |
| Inrush and cutoff | **PWR-03 stands. PWR-04 requires verification.** A divider change cannot guarantee the window. | Define actual input range. Obtain transient and temperature guarantees. Measure J1/J2 and all outputs with valid USB fixtures, including attach, overload, dropout and transfer. |
| USB switching | **Independent physical branches verified. Runtime untested.** | Approved sample, defined host/OS, controlled loads and USB traffic, descriptor and waveform captures for the [64 transitions](../evidence/port-transitions.csv) and lifecycle cases below. |
| Signal integrity and return paths | **SI-05 stands against design intent.** Signal quality remains unmeasured. | Resolve or justify SI-05. Obtain finished stackup, insertion loss, time-domain reflectometry (TDR) and eye results across orientations and cables. |
| Footprints | **137 library comparisons complete. Assembly acceptance open.** | Check PCB-04 and, for the optional jack assembly, PCB-05, obtain controlled drawings for the ordered lot, review fabrication data and inspect first articles. A library match cannot approve a solder joint. |

## 1. Power protection

Use the [part-specific limits](POWER_LIMITS.md) and [corner screens](ARCHITECTURE.md). Even the 25 °C typical four-device hub draw of 176 mA leaves at most 2.324 A of U6's 2.5 A before other onboard loads and reserve. The following are arithmetic stress screens, **not allowed USB load allocations**.

| Case | Current through U6 before other overhead | Remaining to 2.5 A |
|---|---:|---:|
| Four 0.5 A devices plus typical hub | 2.176 A | +0.324 A |
| Four 0.6 A devices plus typical hub | 2.576 A | −0.076 A |
| Three 0.9 A plus one 1.5 A device and hub | 4.376 A | −1.876 A |
| Design's 3 A total input through mux | 3.000 A | −0.500 A |

A positive result alone does not ensure the source permits the load. [USB Type-C current advertisement](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf) and bus configuration must be evaluated separately. For any proposed limit require maximum trip plus overshoot below every path rating, minimum trip above permitted peaks, or a separately validated time-current envelope. Assess loss of the external source with a hung host. Hardware must protect J1 without waiting for software. If the charger vanishes, prefer disabling downstream power over silently transferring a high load to the host. This is a proposed behavior requiring acceptance.

**Protection options for a later change story.** Compare a self-powered downstream rail with host sensing only, against a dual-input design with input current detection, controlled ramp, protected selection and independent load shedding. The first would change PC-only functionality. The second preserves more functionality and has more fault states. Neither option has been implemented. Qualify upstream components, downstream VBUS and fault energy independently.

**PWR-13 — bypass tolerance.** [WCH V2.3 p. 15](https://datasheet.lcsc.com/datasheet/pdf/5a6af1008aabc68396aaa04a2895f186.pdf) recommends at least 10 µF total on 3.3 V. [C8 data](https://product.samsungsem.com/mlcc/CL10A105KB8NNN.do) gives 1 µF ±10% and [C9 data](https://product.samsungsem.com/mlcc/CL10A106MA8NRN.do) gives 10 µF ±20%. The nominal 11 µF meets the recommendation. If WCH requires an effective minimum, initial tolerance alone permits 0.9 + 8 = 8.9 µF, a −1.1 µF margin against that recommendation, even before DC bias, aging or temperature. Confirm effective minimum and regulator stability with WCH. The two 10 µF on 1.2 V alone give 16 µF minimum at initial tolerance, leaving 6 µF before other effects. [L1 ordering record](https://jlcpcb.com/partdetail/Sunlord-SWPA3015S2R2MT/C43389) confirms 2.2 µH ±20%. Obtain exact MT-suffix saturation curves, current/ripple and winding resistance versus temperature. Do not substitute NT-suffix ratings.

## 2. Inrush, cutoff and fallback

[ngspice test generator](../scripts/power_sweep.py) and [48 results](../evidence/power_sweep.csv) use two **independent sensitivity models**. No vendor switch macro-model was fitted. They are intended to identify required measurements, not predict peaks in the assembled hub.

- 24 ramp cases charge a constant capacitor from 0 to 5 V through 0.10 or 0.30 Ω using a 0.5, 1.7 or 5 ms ramp. The 100.1 µF case represents one port, 585 µF the nameplate shared rail, 985.4 µF a hypothetical simultaneous bank, and 200 µF a sensitivity point. No load or current clamp. All 24 integrated charges agree with CΔV within 0.1%.
- 24 fallback cases use a 5 V auxiliary source with 0.10 Ω series resistance, then a 5 V host source with 0.10 or 0.30 Ω, 1 mΩ idealized switches, constant 0.5/2/2.5 A loads and 8 or 100 µs open intervals. The 8 µs case is a sensitivity point inspired by [TI's typical switching time](https://www.ti.com/lit/ds/symlink/tps2116.pdf), not a specified dead time. The 100 µs case is an assumed stress condition. All cases settled within 2 mV of the DC calculation.

| Selected input assumptions | Result | Interpretation |
|---|---:|---|
| 585 µF, 0.10 Ω, 0.5 / 1.7 / 5 ms | 5.85 / 1.72 / 0.585 A peak | Charging current alone. No conclusion that U6 supplies these peaks. |
| 985.4 µF, 0.10 Ω, 1.7 ms | 2.90 A peak | Compare transient peak and duration against pulse limits and source behavior. Switch timing must be measured. |
| 200 µF, 2 A, 0.30 Ω PC path, 100 µs gap | 3.798 V minimum | −202 mV relative to U1's published 4.0 V lower limit at 25 °C. |
| Same with 585 µF | 4.398 V minimum | Higher capacitance improves hold-up but increases startup charge. Downstream voltage still requires verification. |

TI documents controlled startup and a 100 µF example. Test charger transfer separately because soft start can be bypassed. For upstream attach, capture at least 100 ms at 1 MS/s or faster and apply the excess-charge segmentation in the [register](../FINDINGS.md). The 12 ms simulation cannot establish USB compliance.

For a 1 A hypothetical charging allowance, an ideal 585 µF bank needs at least 2.925 ms for 5 V. Use the actual available current after standing loads. Include cable inductance, hot-plug bounce, ESR/ESL, prebias, nonlinear capacitance, UVLO and retry before using a predictive model. Measure at J1, J2, U5 output, TP1, U1 pin 36 and the worst port. Integrate the correct attach windows from [USB-IF procedures](https://compliance.usb.org/index.asp?UpdateFile=Electrical). Never compare the whole post-mux bank directly to a connector capacitance limit.

**PWR-03 · Additional operating-limit screen.** The [architecture analysis](ARCHITECTURE.md) uses 5.50 V as the absolute ceiling. Here the stricter screen uses the operating limit. The 5.25 V screening high input and U1's 5.3 V operating ceiling allow 50 mV total, with an ideal midpoint tolerance of ±25 mV before delay, transients or uncertainty. Even with perfect resistors the required divider gain exceeds 5.25/1.21 = 4.339 for valid input and must stay below 5.30/1.31 = 4.046 for protection. U5 cannot guarantee both under those assumptions. J1 bypasses U5 entirely. A wider accepted source range requires reconsidering regulation and protection, not merely a more precise resistor pair.

## 3. Port control

[USB contact audit](../evidence/usb_paths.csv) maps all 46 data and CC contacts on J1/J3/J4/J5/J6 to one U1 pin and a protected pad per connector contact. Fourteen TX conductors each have one 100 nF coupling capacitor. This checks named nets and passives, not WCH polarity detection or link training. J2 is power-only and excluded. [WCH mode and bench protocol](USB_VALIDATION.md) covers the exchanged upstream port. No host commands were issued.

Qualification needs a protected fixture, approved source limits, controllable USB devices, voltage and current capture, and a defined host matrix. On Linux collect `lsusb -t`, selected hub descriptors via `lsusb -v -s BUS:DEVICE`, and `uhubctl` discovery output. Use only a verified device under test, never a guess at the host hub. Map each companion path before switching. Apply the 64 directed transitions for each supported configuration and record measured on/off times, voltage, leakage, data continuity and neighbour resets. Include repeated cold boots and faults with no user software active. [uhubctl host notes](https://github.com/mvp/uhubctl) must be checked before promising Windows support.

## 4. Signal integrity

See [ground-reference evidence](RETURN_PATHS.md), [gap screen](../evidence/spacing.csv) and [impedance sweep](../evidence/impedance.csv). The closest same-layer USB traces from different pairs approach 0.129 mm at U1 fan-out. The smallest measured intra-pair segment clearance is about 0.128 mm. These point minima exclude pads and vias and do not establish crosstalk or the running separation. Extract parallel lengths and evaluate simultaneous aggressors before changing routing.

The [2D solver](../scripts/impedance.py) uses a symmetric lossless odd-mode section with rectangular 35 µm copper, 0.2104 mm substrate, Dk 4.4 and air above. It solves the electrostatic field with and without dielectric. Differential impedance equals twice the odd-mode impedance, 2/(c√(Cair Cloaded)). The adjacent plane is ideal. No solder mask, copper taper, weave, coplanar pour, package, frequency dispersion, pads or plane splits. This cannot model SI-05 directly.

| Section | Estimate |
|---|---:|
| 0.24 mm width / 0.15 mm gap, mesh 10 / 5 / 2.5 µm | 95.1 / 95.7 / 96.0 Ω |
| Refined mesh with outer domain increased from 3 to 6 mm | 96.0 Ω |
| 0.20 / 0.15 mm widths at unchanged 0.15 mm gap, 5 µm mesh | 102.7 / 113.6 Ω |
| 0.10 / 0.20 mm gaps at 0.24 mm width, 5 µm mesh | 86.4 / 102.0 Ω |

The last two rows are independent geometry perturbations, not measured line impedances. The nominal result is about +6 Ω relative to the design target. Require [fabricator stackup](https://jlcpcb.com/impedance), mask, etched width tolerances, coupon report and channel measurement before claiming a pass or prescribing trace changes.

[Bypass inventory](../evidence/bypass.csv) measures straight pad-center distance to the nearest IC, inductor or connector pin on that net. C13–C20 are 1.38–2.43 mm from the eight U1 supply pins. C6/C7 are 3.85/5.45 mm from pin 36. [Ground inventory](../evidence/ground_access.csv) includes plated holes and vias. ESD U9/U16/U19 pin 3 is 1.40 mm from the nearest ground barrel. Distance is a lower bound, not extracted inductance. Use a field model of the actual discharge loop and probe the residual voltage. [H5VUT2U Rev 2 p. 2](https://datasheet.lcsc.com/datasheet/pdf/aabad0bed5223b3b65d680a4f1cee20e.pdf) gives up to 0.8 pF I/O-to-ground at zero bias and 1 MHz and 9 V at 1 A on an 8/20 µs pulse. That clamp figure cannot qualify the assembled hub for IEC ESD.

[Y1 specification p. 2](https://datasheet.lcsc.com/datasheet/pdf/0ac9838eaa62d77dddde0d8e56bd59d0.pdf) lists 24 MHz, 12 pF, 55 Ω ESR limit, 100 µW drive level, ±10 ppm initial, ±30 ppm thermal stability and ±5 ppm/year aging. A first-year additive screen is ±45 ppm before load pulling. Two 18 pF load caps leave 3 pF effective stray allowance. Verify oscillator loop gain, load pulling and startup with WCH limits and a low-loading probe.

## 5. Footprints and connector ratings

[All 137 references](../evidence/footprints.csv) match the pad definitions in the repository or installed KiCad 10 libraries after rotation normalization, layer-set ordering and explicit versus default removal of unused pad layers. This comparison checks pad and drill fields, not every drawing, polarity, component height, electrical rating or assembly process. Four mounting holes and four test points have no MPN. J7 and C56 are DNP. Keep the eight original warnings and [TI package deviations](LAND_PATTERNS.md) visible.

- **J1/J2/J4** — [Shouhan C456013, pp. 1 and 3](https://datasheet.lcsc.com/datasheet/pdf/fb3305d5bc04a6d43f0c02389903f1d8.pdf). The 0.50 mm row pitch, 0.30 × 0.90 mm lands, staggered row offsets 0.65/1.35 mm, 7.35 mm locator spacing, 0.65 mm locator holes and 0.50 × 1.10 mm shield slots match the drawing's key dimensions. The recommended board thickness includes 1.2 mm. The drawing shows 3 A maximum, 40 mΩ maximum contact resistance and −40 to +85 °C. The practical temperature table says −30 to +80 °C. Require controlled confirmation of the finished holes, connector load and temperature. There is no current reserve at 3 A if applying that nameplate to the source connection.
- **J3/J5/J6** — [HCTL HC-ST-003-01-J drawing](https://datasheet.lcsc.com/datasheet/pdf/c0626c87fc63ff0df1c0272e33d793dc.pdf). The nine 0.70 mm holes, 1.50 mm row offset, 13.10 mm shield span and 2.30 mm shield holes agree. The drawing lists 1.5 A, 30 mΩ maximum contact resistance, −25 to +70 °C operating and 1,500 mating cycles minimum. Use the connector's local temperature, not room ambient. Confirm actual insertion forces and contact rise. Those values do not qualify the hub at +70 °C ambient.
- **J7 optional** — [XKB DC-005 drawing](https://datasheet.lcsc.com/datasheet/pdf/781816078c0f2c3415b95730e83b719f.pdf) calls for three 1.0 × 3.5 mm slots. Board uses 1.0 × 3.0 mm slots, rotated for pin 3. Drawing pin 1 and 2 locations are 13.60 and 7.70 mm from the datum, giving 5.90 mm spacing versus 6.00 mm on the board. Pin 3 offset is 4.70 mm. Verify the ordered suffix, contact switch function, front edge, enclosure and finished slots on a physical sample before enabling this variant. Never assume a library name guarantees interchangeability.

## Evidence still needed

1. **Product owner** — approve advertised per-port and aggregate current by source, whether auxiliary-power loss may disconnect ports, supported hosts and operating environment. Confirm whether J7 will ship. Record all decisions before implementing.
2. **Suppliers and PCB fabricator** — controlled BOM drawings, WCH electrical guarantees across temperature, effective capacitance curves, L1 current curves, charger and cable limits, stackup and impedance tolerances, stencil and finished slot acceptance. Obtain first-article inspection reports, including exposed pad, USON joints and connector anchors.
3. **Hardware and lab** — after power blockers have an approved resolution, use a protected bench with programmable supplies and loads, current probes, low-inductance voltage probes, USB analyzer or host captures, temperature probes, TDR and USB compliance fixtures. Start with current-limited emulation rather than a valuable PC. Record test IDs and revision, operating corner, limits, uncertainty, raw results and verdict. Fault-energy and thermal testing require a suitably equipped lab.
4. **Independent reviewer** — check the calculations, model assumptions, supplier evidence and test results. Presently no physical compliance, USB operation or release is approved.

## Reproduction

From the repository root, with the original KiCad 10 libraries, ngspice and the local Python environment available, use the commands below. They regenerate review CSV files only. The validator checks artifacts and scenario coverage. It does not certify the board.

```sh
python3 -B docs/review/scripts/check_architecture.py
python3 -B docs/review/scripts/pad_audit.py
python3 -B docs/review/scripts/geometry.py
python3 -B docs/review/scripts/spacing.py
python3 -B docs/review/scripts/impedance.py
python3 -B docs/review/scripts/power_sweep.py
python3 -B docs/review/scripts/validate_review.py
```
