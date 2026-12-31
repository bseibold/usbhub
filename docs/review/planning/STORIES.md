# CH634X proposed work packages

Use the [findings register](../FINDINGS.md) when scoping work. Exclude corrective tasks for USB-01, SI-01 and PCB-02. Preserve functional startup, channel delay and supplier drawing checks. Require evidence before proposing a change for any conditional finding.

All stories are **proposed**. Record accepted IDs, scope and date in the findings register before assignment. Acceptance authorizes only the described scope. A completed review can report a failed design. It cannot mark a failed requirement as passed.

Each work package includes a revision-specific report under docs/review with inputs, sources, assumptions, calculations or commands, results, open issues and a pass, fail or blocked verdict for each criterion. Another reviewer checks the evidence. Keep unknown values visible. No story authorizes ordering boards, modifying the live design or conducting hazardous tests without the corresponding approval.

## First review batch

### R01 — Product requirements and compliance

As the manufacturer I need a testable product rating and a defensible EU scope. No dependencies.

- List normal use and foreseeable misuse for PC only, external supply, source loss, both connector assembly options and all four ports. Identify supported hosts, cables, ambient range, load combinations and whether a charger ships.
- Deliver a matrix mapping each applicable requirement in [the plan](PLAN.md) to edition, clause, limit, verification method, configuration and evidence owner. Record exclusions with reasons. Flag unavailable standards and unresolved product decisions before selecting limits.

### R02 — Component verification

As the designer I need traceable part ratings and pin mappings. No dependencies.

- Reconcile all 137 board references with schematic, MPN, population options, footprint and manufacturer drawing. Record missing data. Prioritize U1, U5, U6, U7/U10/U14/U17, connectors, ESD devices, inductor and capacitors.
- Cite manufacturer revision and page for operating limits, pin polarity, startup states, reverse current, fault response and thermal limits where relevant. Include capacitor DC bias and resistor tolerances. Resolve U1 pin 49 and the eight library differences or mark them blocked.

### R03 — Power and fire safety

As a user I need a fault on one port to leave the PC and hub safe. Resolve PWR-01 against the proposed simultaneous loads. Assess PWR-02 and PWR-05 together for source limits before and after transfer. Document both PWR-03 voltage screens and seek approval of the actual envelope. Keep PWR-04 as P1 verification. Final verdict depends on R01 and R02.

- Produce a worst-case current and voltage budget for each supply mode, with hub consumption, minimum source capability, simultaneous loads and maximum switch thresholds. Trace each current path through connectors, protection, copper and vias.
- Compare at least two ways to resolve PWR-01. Require an enforceable limit within source and component ratings across tolerances, including charger removal. Reject reliance on PC software for fault protection.
- Deliver a fault table for shorts, overload, reverse feed, wrong adapter, stuck-on switch, hot plug, repetitive restart and a failed safeguard. Include fault energy, clearing behavior, remaining hazards and tests. Supply reproducible ngspice cases for inrush and source changes where models exist. Bound missing models analytically and require bench confirmation.

### R04 — USB control

As a PC user I need each physical port to switch power independently. Depends on R02 for final pin verification.

- Map U1 straps, PWREN, OVCUR, CC and connector pins to physical ports and expected USB 2 and SuperSpeed companion paths. Verify reset defaults, power advertisement, discharge and off-state leakage from sources.
- Deliver a test matrix for all 16 port masks, cold boot, suspend/resume, reconnection, overload and both USB-C orientations. Specify host versions, descriptor capture, uhubctl commands and scope channels. Require measured VBUS off/on limits and timing from applicable specifications, no unwanted neighbour resets and no backfeed. Reserve physical pass for prototype evidence.

## Engineering analysis batch

### R05 — PCB and signal integrity

Depends on R02 and the proposed power budget. As a designer I need a manufacturable board with continuous return paths.

- Disposition all 33 DRC warnings and five ignored checks by location, with copper and footprint evidence. Verify current bottlenecks, drill plating, shield paths and solderability.
- Obtain the fabricator stackup and tolerances. Report each high-speed pair's impedance range, length, skew, vias, reference transitions, ESD stubs and polarity. Compare with applicable USB limits. Identify missing channel models and required eye measurements.

### R06 — EMC

Depends on R01 and R05. As a manufacturer I need an emissions and immunity test plan for the assembled hub.

- Map switching loops, clocks, connector shields, ESD paths and common-mode cable currents. Model selected high-risk structures with a validated field solver or document missing geometry and model inputs. Report excitation, mesh convergence, boundary conditions and uncertainty.
- Specify worst-case traffic, cables, load and supply modes for conducted and radiated emissions, ESD, RF and applicable transient immunity. Define monitored USB errors, unintended power changes, recovery criteria, test levels and lab limits from R01. Separate predictions from measured results.

### R07 — Thermal and mechanical

Depends on R01, R03 and R05. As a consumer I need safe accessible surfaces and durable connectors.

- Calculate conduction and switching losses at worst permitted load and fault duration. Model board copper, vias, contacts, enclosed air, orientation and material properties. Report junction, connector and touch temperatures with uncertainty against sourced limits. Plan thermocouple and thermal-camera correlation.
- Check both STEP enclosure variants against the KiCad assembly. Derive insertion, extraction, cable bending and drop cases from documented requirements. Report tolerance stack, deflection, stress, mounting loads, material flammability evidence and mesh sensitivity. Identify physical tests for printed-part strength and connector retention.

## Implementation and qualification gates

### I01 — KiCad implementation

Blocked until the relevant reviews are complete and the user accepts a specific change proposal. As the design owner I need a reviewable revision.

- Before editing, write a separate change story per finding with affected references, selected parts, numeric limits, expected net changes, rollback and regression tests. Obtain acceptance for those changes.
- Deliver schematic, PCB and BOM diffs against the accepted story. Require zero unexplained net changes, opens, parity issues or ERC/DRC errors. Document remaining warnings and repeat affected analyses. No release with unresolved critical hazards.

### Q01 — Validation and compliance

Depends on an approved prototype revision and physical evidence. As manufacturer I need a release decision tied to the tested assembly.

- Reconcile measured USB, fault, EMC, thermal and mechanical results with R01–R07. Archive test configuration, serial numbers, raw measurements, uncertainty, deviations and retests.
- Deliver the technical file index, risk register, supplier evidence and release checklist from the plan. Block release on missing mandatory evidence, failed requirements or unresolved safety risks.
