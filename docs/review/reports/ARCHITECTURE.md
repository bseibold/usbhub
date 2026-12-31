# CH634X architecture review · 62735c0

The [findings register](../FINDINGS.md) records two P0 conflicts (PWR-01 and PWR-03) and three conditional P0 decisions (PWR-02, PWR-05 and USB-08). See [power limits](POWER_LIMITS.md) for the separate U1 operating and stress limits.

**Recommendation for consumer use.** Resolve the shared supply before prototype release. Read [the subsequent power review](POWER_LIMITS.md) for U1’s tighter 5.3 V operating limit and exact CH217A evidence. Preserve independent port control. This is a calculation and native pad-net inspection, not a physical test. Reproduce with `python3 docs/review/scripts/check_architecture.py` from the repository root using sexpdata.

## Functional boundary

- J1 PC VBUS feeds U6 VIN2 and the U1 reset divider. J2 external 5 V or optional J7 feeds U5 then U6 VIN1. J7 and C56 are DNP. Never populate both external inputs without redesign because J2 and J7 share copper.
- U6 powers U1 and all switches. U1 pins 49 and 45 grounded with pin 44 open select the intended upstream exchange. Pin 49 is a documented strap, explaining the ERC warning. Pins 31 and 33 have 10 kΩ pull-ups via R22/R26 for independent operation. Check both during reset, including faulted loads. See [WCH CH634 V2.0, pp. 11–12 and §§5.2–5.3](https://datasheet.lcsc.com/datasheet/pdf/b65412d087152bea9fc7d3ccccc3b5bf.pdf?productCode=C45986779). BOM-linked [WCH V2.3 §5.5 Table 5-3 and p. 31](https://datasheet.lcsc.com/datasheet/pdf/5a6af1008aabc68396aaa04a2895f186.pdf) confirms mode 1 and default independent control. Stored configuration can override straps.
- R3/R4/C5 give 3.31 V nominal at 5 V and a 0.338 ms time constant ignoring internal pull-up and pin leakage. Check no-PC low state, cable decay, input injection and reset timing against WCH, including its RESET# low pulse requirement of greater than 300 ns (§5.2.2). Do not equate time constant with reset duration.

| Intended port | Connector | Switch | U1 enable / fault pins | ISET |
|---|---|---|---|---|
| 1 | J3 A | U7 | 28 / 27 | R12 51 kΩ |
| 2 | J4 C | U10 | 30 / 29 | R16 30 kΩ |
| 3 | J5 A | U14 | 32 / 31 | R20 51 kΩ |
| 4 | J6 A | U17 | 34 / 33 | R24 51 kΩ |

The four output nets are separate. Consult the [CH217A-specific data](https://www.wch.cn/downloads/CH217DS1_PDF.html) before assigning guaranteed current limiting, discharge or reverse-current limits. Port numbering, real power-off and [uhubctl](https://github.com/mvp/uhubctl) remain bench questions.

## Shared supply findings

**PWR-01 — current.** [TI TPS2116 Rev A §§6–8](https://www.ti.com/lit/ds/symlink/tps2116.pdf) limits continuous current to 2.5 A. The 3 A target gives −0.5 A headroom. There is no demonstrated aggregate current limiter. At 2.5 A, extrapolating 55 mΩ (5 V, characterized at 200 mA through 85 °C) gives 0.344 W and 138 mV drop. Use measured hot resistance at actual load for sign-off. A proposed 20% current reserve would cap U6 at 2 A total including hub, or require at least 3.75 A rated silicon for 3 A total. This is an engineering target, never permission to draw that current.

**PWR-02 and PWR-05 · Conditional source and handover risks.** A fixed conservative budget can accommodate Rd and unused ST if it fits every supported source state. Demonstrate enforcement or timely load reduction. J2 CC1/2 each connect only to a 5.1 kΩ pull-down. No circuit reads advertised current there. U6 ST is unused. Loss of external power can transfer all enabled loads to the PC without a deliberate load reduction. A higher-rated mux alone cannot solve this. Compare a self-powered design that disconnects downstream power on charger loss with hardware source detection, per-input limiting and load shedding for dual supply. Confirm whether PC-only operation must remain available, including its load budget. Check the [Type-C current requirements](https://www.usb.org/euconformity) and the [USB power-state rules](COUNTER_REVIEW.md).

**PWR-03 · Protection margin conflict.** U1 limits normal VDD5 to 5.30 V at 25 °C and has a 5.50 V absolute maximum. The table screens the latter at the input. Verify the actual pin waveform separately. [ETA7014 Rev 2.1 electrical table](https://xonstorage.z8.web.core.windows.net/pdf/etasolution_eta7014s2g_xonlink.pdf) gives FB 1.21/1.26/1.31 V. U5 is an input disconnect. U6 recommends 5.5 V maximum, 6 V absolute maximum. The latter is a stress boundary. R7/R8 set nominal cutoff to 5.544 V. U6 R9/R10 select external priority at 4.030 V nominal. A sagging charger can remain selected below a usable port voltage.

### Corner screen

The revised divider can trip below the assumed valid high input even at 25 °C. Its 5.2425 V lower bound leaves about −7.5 mV. Check actual U5 and U1 waveforms at light and full load.

Use Vref × (1 + Rtop/Rbottom), opposing ±1% and ±100 ppm/K from 25 °C, plus a conservative ±0.1 µA PR1 leakage term. Distributor screening data for [R7, R12, R20 and R24](https://www.lcsc.com/product-detail/Chip-Resistor-Surface-Mount_UNI-ROYAL-Uniroyal-Elec-0402WGF5102TCE_C25794.html), [R8](https://www.lcsc.com/product-detail/Chip-Resistor-Surface-Mount_Uniroyal-Elec-0402WGF1502TCE_C25756.html), [R9](https://jlcpcb.com/partdetail/C25741), [R10](https://jlcpcb.com/partdetail/26522-0402WGF3302TCE/C25779). Verify manufacturer limits. These are local resistor temperatures, not approved ambient ratings. U5 full-temperature reference guarantee, FB leakage, aging, hysteresis, switching delay, source overshoot and gradients remain open.

| °C | U5 trip range V | U6 priority range V | Min trip minus 5.25 V | 5.50 V minus max trip |
|---:|---:|---:|---:|---:|
| −40 | 5.1905–5.9134 | 3.6072–4.4727 | −59.5 mV | −413.4 mV |
| 0 | 5.2224–5.8768 | 3.6289–4.4457 | −27.6 mV | −376.8 mV |
| 25 | 5.2425–5.8540 | 3.6426–4.4289 | −7.5 mV | −354.0 mV |
| 60 | 5.2144–5.8859 | 3.6235–4.4524 | −35.6 mV | −385.9 mV |
| 85 | 5.1944–5.9088 | 3.6099–4.4693 | −55.6 mV | −408.8 mV |

5.25 V is a proposed screening input, not a universal USB ceiling. Even ideal resistors require divider gain above 5.25/1.21 = 4.339 and below 5.50/1.31 = 4.198 simultaneously. **Changing resistors alone cannot satisfy that window.** Evaluate tighter protection or a higher-voltage tolerant downstream path, including every +5V load. Require positive margin after transient and measurement uncertainty. J1 bypasses U5 and needs separate validation.

**PWR-04 · P1 verification.** TI §§7.3.2 and 8.2 document controlled startup and a 100 µF example. The 10 µF timing condition sets no capacitance ceiling. On switchover TI skips soft start when VOUT exceeds 1 V. PCB nameplate totals are 1 µF on J1, 10 µF on J2 plus the separate R31/C57 branch, 10 µF after U5, 585 µF after U6 and 100.1 µF per switched output. At 5 V the ideal shared bank needs 2.925 mC. Four empty output banks add 2.002 mC if enabled together. Neither is directly equivalent to capacitance seen on attach. A hypothetical 1.7 ms linear 0–5 V ramp into 585 µF averages 1.72 A before loads. TI's typical 1.7 ms uses 10 µF and 100 Ω. Do not extrapolate it as actual startup timing. Integrate bias-dependent capacitance over voltage. Check peak, charge windows, droop, ringing and repeated retries with measured source impedance. See [TI inrush analysis](https://www.ti.com/lit/an/slva670a/slva670a.pdf) and [USB-IF electrical updates](https://compliance.usb.org/index.asp?UpdateFile=Electrical).
