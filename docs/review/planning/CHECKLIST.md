# Senior electrical design review checklist

These are qualification criteria. The [findings register](../FINDINGS.md) distinguishes open checks from withdrawn defect claims. A coverage link records traceability only.

CH634X, KiCad source. Each numbered line is a separate verification item. Record status (open, pass, fail, blocked or justified N/A), exact revision, method, owner, evidence link and remaining margin. All start open unless covered by [architecture findings](../reports/ARCHITECTURE.md). Use the [standards plan](PLAN.md) for EU scope. Manufacturer examples for other controllers supply review questions only. WCH specifications govern this IC.

## R01/R02 · Requirements and schematic integrity

Adapted from [Microchip USB5744 hardware checklist](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/SupportingCollateral/USB5744-Hardware-Design-Checklist-00002970A.pdf) and [TI USB hub schematic checklist](https://www.ti.com/lit/an/slla410/slla410.pdf).

01. Product envelope — freeze source types, cable lengths, port combinations, ambient, enclosure, orientation, service life and misuse. Every claimed mode has a budget and test.
02. Traceability — reconcile schematic, PCB, BOM, variants, DNP, substitutions, errata and silicon revisions. No ambiguous suffix or undocumented pin mapping.
03. Footprints — compare manufacturer land pattern, pin one, mirrored connector view, exposed pad, masks, paste, courtyard, plated slots, hole and edge tolerances. Resolve eight library mismatches.
04. Pin-by-pin audit — power domains, grounds, NC/reserved pins, pulls, open drains, default states, logic levels and voltage tolerance. Show valid states while either side is unpowered.
05. ERC/DRC — rerun hierarchy, parity and zone refill. Review ignored checks and each waiver. No unexplained warning or unconnected item.
06. Margin ledger — sweep initial tolerance, process, line, load, local temperature, self-heating, aging, leakage, bias and test uncertainty. Use adverse combinations for safety and Monte Carlo only for yield. Both lower and upper margins must remain positive.

## R03 · Power paths, protection and cutoff

Use [TI eFuse selection principles](https://www.ti.com/lit/an/slva862a/slva862a.pdf), the exact component tables and [IPC-2152 scope](https://www.ipc.org/TOC/IPC-2152.pdf).

07. Source entitlement — distinguish default, configured, suspended, Type-C advertised and auxiliary supply modes. No unsupported draw when advertisement changes.
08. Load allocation — include controller, LEDs, losses and simultaneous devices. Demonstrate hardware enforcement at maximum trip and minimum source capability.
09. End-to-end DC drop — include aged plugs, cable, positive and ground paths, switches, necks, thermal spokes and vias. Measure at the far connector under simultaneous load.
10. Current density — check minimum copper/plating and unequal via sharing against rise limits. Validate hottest neck, shield return and connector contact.
11. Overvoltage — approve the valid input range. Verify minimum trip clears valid high input. Bound each downstream pin under normal operation and faults separately, including delay and overshoot. Verify response time and input-side component survival.
12. Undervoltage — sweep rising/falling thresholds, hysteresis, ripple and slow ramps. No chatter, invalid port voltage or repeated enumeration.
13. Overcurrent — compare minimum current-limit onset with legitimate peaks and maximum limited current with protected path ratings. Separate FLAG timing from disconnection. Bound delay, foldback, latch, retry and cumulative fault energy.
14. Source selection — unplug, sag, simultaneous insertion, equal supplies and bounce. Verify break-before-make or controlled overlap, no PC overload and either a safe common budget or timely load shedding.
15. Reverse paths — test powered peripherals, dead host, dead charger, CC, data clamps, LEDs, reset and grounds. Quantify reverse leakage and sustained phantom supply.
16. Wrong adapter — evaluate reversed barrel polarity, excess input, misassembly, cross-feed, sustained TVS dissipation and failed-short protection. Control mutually exclusive assembly.
17. Robustness — compare switch safe operating area, capacitor voltage, clamp current, fuse clearing energy and connector ratings under single faults. Thermal shutdown alone cannot establish safety.

## R03 · Inrush and supply integrity

Follow [USB-IF electrical test updates](https://compliance.usb.org/index.asp?UpdateFile=Electrical), [TI Managing Inrush Current](https://www.ti.com/lit/an/slva670a/slva670a.pdf) and [Murata capacitance discussion](https://www.murata.com/en-us/support/faqs/capacitor/siliconcapacitors/char/0004).

18. Capacitance map — separate direct input, precharged nodes, mux output, per-port and attached device capacitance. Calculate Q = integral C(V,T) dV for each transition.
19. Input attach — measure J1 and J2 separately from cold, warm and partially discharged starts. For upstream attach apply the USB-IF update 45 charge procedure in the findings register. Evaluate peak and droop separately. Apply the relevant source requirements to J2.
20. Output startup — single and simultaneous enables, capacitive devices, shorted port at attach and rapid uhubctl cycles. No neighbour reset or upstream trip.
21. Handover — capture both source currents, bus voltage and port enables during charger loss and reconnect. Verify reverse pulses, hold-up, switch stress and hot restart.
22. Cable resonance — sweep source current limiting, cable R/L, ESR/ESL, connector bounce and stored charge. Bound overshoot, undershoot and damping with low-inductance probes.
23. Power distribution impedance — derive allowable impedance from permitted ripple divided by current step. Sweep antiresonances and confirm transient response at IC pins.
24. Decoupling — check effective capacitance, DC bias, ESR, ESL, placement, via loops, ripple heating, aging and MLCC flex cracking. Validate minimum bypass at each supply.
25. Converter — check inductor saturation and RMS, losses, switching node area, regulation, transient stability, startup and light-load noise on 1.2/3.3/5 V.
26. Reset sequencing — verify ramp, brownout, discharge, strap setup and hold, power-good, fault LED coupling and absence of spurious enables for every rail order.

## R04 · USB and port behavior

Use [USB-IF specifications](https://www.usb.org/documents), [Type-C functional tests](https://www.usb.org/sites/default/files/USB%20Type%20C%20Functional%20Test%20Specification%202023%2002%2023.pdf) and [uhubctl](https://github.com/mvp/uhubctl). Confirm applicable revisions at freeze.

27. USB-C roles — check both orientations, Rp/Rd values, CC thresholds, attach/detach, VBUS gating, VCONN where applicable and CC-to-VBUS faults.
28. Data mapping — verify TX/RX direction, polarity support, D+/D− continuity, paired receptacle pins, lane exchange and AC coupling on the correct transmitter.
29. Enumeration — capture hub descriptors, power budget, companion mapping, overcurrent status and per-port switching under bus and self power.
30. Actual off state — exercise all 16 masks and each one-bit transition. Measure VBUS decay, residual current with and without load, off-state backfeed and unaffected neighbours. Record data isolation separately.
31. Lifecycle — cold boot, suspend/resume, reboot, hot plug, link sleep, failed device, repeated cycling and fault recovery. Log negotiated speeds, errors and resets.
32. Oscillator — calculate load including pin and stray capacitance, ESR, startup margin, drive level, jitter, temperature drift and aging. Confirm cold startup with low-loading instrumentation. See [ST oscillator method](https://www.st.com/resource/en/application_note/cd00221665-oscillator-design-guide-for-stm8af-al-s-stm32-mcus-and-mpus-stmicroelectronics.pdf).

## R05 · Signal integrity and parasitic effects

Use [TI high-speed USB hub layout guide](https://www.ti.com/lit/an/slla414a/slla414a.pdf) and [Analog Devices mixed-signal layout guidance](https://www.analog.com/en/resources/technical-articles/pcbs-layout-guidelines-for-rf--mixedsignal.html).

33. Stackup — obtain actual dielectric thickness, frequency-dependent Dk/Df, finished copper, roughness, solder mask, etch tolerance and weave. Verify impedance with field solution and coupons.
34. Channel — measure differential and single-ended impedance including breakout, ESD pads, capacitors, vias and connectors. Compare TDR discontinuities against channel limits.
35. Skew — evaluate electrical delay through packages, vias and glass weave, pair imbalance, bends and tuning self-coupling. Verify timing and common-mode conversion.
36. Return path — trace the reference plane beneath every segment. Check splits, voids, antipads, slots, stitching vias, connector shells and layer transitions.
37. Via effects — model pad capacitance, barrel inductance, unused stubs, resonances and shared return inductance. No unacceptable channel discontinuity.
38. Coupling — extract near/far crosstalk, parallel runs, plane coupling and simultaneous switching. Test the quiet victim with aggressors active.
39. Stray capacitance — budget pads, TVS arrays, connector, traces, input pins and probes on data, CC, crystal, reset and high-impedance dividers. Quantify effects on timing and thresholds.
40. Channel losses — assess insertion and return loss, reflections, mode conversion, cable extremes, receiver margin, jitter and eye openings. Confirm with USB 2 and SuperSpeed compliance fixtures.

## R06 · EMC, ESD and immunity

Use [TI ESD layout guide](https://www.ti.com/lit/an/slva680a/slva680a.pdf) and [EU EMC references](https://single-market-economy.ec.europa.eu/single-market/goods/european-standards/harmonised-standards/electromagnetic-compatibility-emc_en).

41. ESD protection — map every exposed pin and shell. Check working voltage, dynamic resistance, leakage, capacitance and residual clamp voltage including L di/dt.
42. Discharge return — inspect connector-to-TVS ordering, stubs, loop area, via inductance, chassis bonding, seams and routes through sensitive silicon.
43. Noise sources — map clock harmonics, converter hot loops, common-mode currents, resonant planes and cable antennas. Correlate near-field scans with spectra.
44. Emissions — test applicable conducted and radiated configurations with realistic peripherals and worst traffic. Report margin to each limit including uncertainty.
45. Immunity — document applicability of ESD, RF, EFT, surge, conducted RF, magnetic fields and interruptions by port and supply. Check data errors, resets, false switching and post-test damage against agreed criteria.
46. Mitigations — evaluate shields, filters, ferrites, damping and common-mode chokes against saturation, resonance and eye degradation. Repeat affected tests.

## R07/Q01 · Reliability, safety and production

47. Enclosed thermal model — combine worst simultaneous losses, copper spreading, thermal interfaces, convection, orientation and blocked vents. Correlate junction, connector, enclosure and touch temperatures against measured values.
48. Single-fault safety — classify energy sources, inspect spacing, insulation, abnormal heating and ignition paths. Check enclosure material at actual thickness and manufacturing process against the [safety framework](https://webstore.iec.ch/en/publication/69308).
49. Mechanics — model insertion and cable moments, anchors, board flex, screw strain, drops, stack tolerances and connector alignment. Validate with production assemblies.
50. Environment — define humidity, condensation, dust, corrosion, thermal cycling, storage and vibration profiles. Check insulation leakage, solder fatigue and mating durability.
51. DFM/DFA — inspect paste, mask slivers, annular rings, plating, panelization, depanel strain, reflow, thermal balance, tombstoning and inspection access against fabricator capabilities.
52. Production test — specify test points, calibrated fixture, known-good reference, supply current, rail checks, each port under load, off leakage, link speed and traceable rejection limits. Avoid high-speed test stubs.
53. Change control — verify alternates, supplier declarations, manufacturing revisions, lot traceability, field returns, retest triggers, technical file and independent release review.

A simulation without justified models, fixtures or input limits remains a screening result. For each numerical check archive the worst operating point, limit, signed headroom, uncertainty and test method. Require a positive reserve after uncertainty and explicit approval of the remaining risk.
