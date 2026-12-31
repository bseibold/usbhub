# R04 · USB control review and validation protocol

**USB-01 withdrawn.** Grounding pin 49 disables SMBus as documented. For USB-02, both OVCUR3 and OVCUR4 must go low together to force grouped operation. Their separate pull-ups and diode isolation favor independent operation. Capture both inputs during reset with faults present. For USB-07, check stored configuration against the actual descriptors before attributing behavior to straps. USB-04 still requires per-port VBUS measurements with neighboring devices active. See the [findings register](../FINDINGS.md) for closure criteria.

Design evidence at 62735c0. All [transition cases](../evidence/port-transitions.csv) remain **untested**. This document defines later qualification. No physical testing authorized by this report.

## Source and companion controls

Apply the [USB power and state checks](COUNTER_REVIEW.md) to USB-04 and USB-08 through USB-12. Record actual power classification before each run. Include asymmetric companion commands, J2 removal with J1 present, insufficient J1 current where applicable and subsequent recovery. Record protocol and physical power verdicts separately. These controls supplement the 64 transitions.

## What is supported by design evidence

[WCH CH634 V2.3 pp. 11–12, 19, 31](https://datasheet.lcsc.com/datasheet/pdf/5a6af1008aabc68396aaa04a2895f186.pdf) describes mode 1 with pin 44 open and pins 45 and 49 low during reset. This matches the pad nets and selects a reversible USB-C upstream with one USB-C and three USB-A downstream ports. SMBus is disabled. Page 31's illustrated example uses mode 0. Do not copy its connector mapping into this test. §5.5 assigns stored configuration higher priority than pins.

The independent PWREN and OVCUR connections agree with [CH217A pp. 1–3](https://datasheet.lcsc.com/datasheet/pdf/f9282a3814397574d68c238f19502429.pdf). A disabled switch actively discharges its output. The sheet does not establish board-level discharge time under a backpowered peripheral. Four isolated power commands require physical proof. They do not imply galvanic isolation or removal of ground and data connections.

## Entry and pass conditions

1. Freeze OS, kernel, libusb, hub silicon lot, [uhubctl version](https://github.com/mvp/uhubctl), cable, current advertisement and production configuration. Linux is a proposed baseline. Obtain the applicable USB-IF clauses and quantitative voltage, leakage, discharge, timing and source-current limits before pass/fail testing. Resolve the supply blockers first.
2. On a protected fixture record the USB tree, both hub descriptors, bMaxPower, power switching mode, overcurrent mode and power-good timing. Capture the host-visible location and port index for each physical connector independently on both speed paths. Reject a configuration that requires forcing unsupported hub controls.
3. For each mask in P4 P3 P2 P1 order, 1 means power requested. Verify the starting state before each transition. Change exactly one branch. Log command, timestamp, returned status, both hub states, all VBUS traces, current, reset and any data loss on unaffected ports. Re-establish the starting state between independent rows.
4. For off transitions verify voltage decay and leakage within applicable limits with no load, passive load and a separately powered peripheral. Repeat with J4 detach and both orientations. Log whether CC advertises a source while VBUS is disabled. A disappearing device or dim LED alone is insufficient.
5. For on transitions verify inrush, rise, steady voltage, enumeration and negotiated speed. With other devices actively transferring, require no unintended power transitions, link resets or data corruption. Log transient voltage minima and cable-end measurements.
6. Cover J1 and J4 orientation combinations, USB 2 and SuperSpeed devices, bus-only and externally powered modes within approved budgets. Record unsupported combinations explicitly. Include cold boot, supply loss, reconnect, suspend, resume, rapid cycling and single-port fault recovery as separate cases.
7. For faults, distinguish the CH217A current limit, its delayed FLAG, hub reaction and host software. Verify first-fault VOL despite the LED hold network, neighbour isolation and eventual safe state without assuming user software responds. Use qualified lab procedures for overload and fault tests.

A pass needs raw captures, expected versus actual results, instrument uncertainty, exact clauses and independent review. The 64 rows cover directed one-bit transitions only. Simultaneous startup, global off, source handover and long-duration reliability require separate records.
