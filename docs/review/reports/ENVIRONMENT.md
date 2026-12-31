# R06 and R07 · EMC, heat and enclosure

**Qualification status.** EMC-01 and EMC-02 require assembled-channel and emissions evidence. For EMC-03 and EMC-04, direct shell grounding, CC termination and trace spacing alone cannot establish immunity failures. Test representative discharge paths and monitor reset and clock behavior before specifying changes.

SAFE-01 and SAFE-03 require measured fault energy and a safeguard assessment. SAFE-02 remains conditional on actual heat rejection and material loading. MECH-01 covers endurance beyond nominal fit. For MECH-02 the assumed adverse print offsets may not coincide. For MECH-03 compare the 0.0588 mm model difference against the finished board and seating tolerance. See the [findings register](../FINDINGS.md) for closure criteria.

KiCad revision 62735c0. Phase 1 review, no approval for manufacture. The two mechanical configurations use separate enclosure parts. The thermal cases below address the smaller USB-C input version only. The optional jack version remains blocked by PCB-05 and needs separate validation.

## EMC findings

The [geometry extraction](../evidence/emc_routes.csv) uses the actual copper segments. These are minimum same-layer segment gaps, excluding pads and bodies. They are not spacing rules or coupling coefficients.

| Source or victim | Evidence | Failure to investigate |
|---|---|---|
| J1–J6 shells | All contacts named SH share digital GND. No separate shield reference. Shield thermal warnings at J2 and J4. | ESD and cable common-mode current can reach the board reference. Verify shell continuity, actual return inductance, contact resistance, connection order and touch points including screw heads. |
| J2 charger | Both CC pads connect only to their respective 5.1 kΩ resistors. D1 protects raw VBUS. Unlike J1 and J4 there is no dedicated CC clamp. | Assess accessible discharge paths through CC resistors, flashover and coupled resets. A passive termination alone does not demonstrate a failed immunity test. |
| J1 and J4 | [SI-05](RETURN_PATHS.md) shows transitions over separate power regions on the USB 2 routes. | Check differential-to-common-mode conversion under load, USB switching and charger dropout. Monitor all port states and both host controllers. |
| U1 to L1 | VSW is 3.2625 mm on F.Cu, no vias, 0.25 mm minimum width and 3.9821 mm minimum gap to C2_D_N. | Determine switching spectrum under light and heavy loads. Measure loop field near U1, L1, C7, C11 and C12. The trace alone does not define the loop. |
| Y1 | XI/XO have no vias, lengths 4.163/5.149 mm and minimum gaps to PC_TX1_P of 0.583/0.983 mm. | Probe 24 MHz harmonics, jitter and startup susceptibility. Identify crosstalk by comparing idle and traffic spectra. |
| U1 RESET | 10.146 mm unique centerline over two layers with two vias. C5 pad is 6.72 mm from U1.46. | Check induced low pulses and clamp current at pin 46 during ESD, power dips, plug insertion and reverse powering. Logging only the filtered supply could miss a reset. |
| U6 and U5 sense | Priority and feedback traces are 1.700 and 2.936 mm on F.Cu. | Monitor PR1/FB at supply thresholds for repeated changes and RF rectification. Verify probe loading. |

For a sensitivity example, 1 nH of common inductance at 1 A/ns adds 1 V. No assembly inductance or actual current slope was extracted. Obtain connector and TVS models, actual copper stackup, cable and fixture geometry. Use port S-parameters and a converged 3D solution for the paired launches and plane boundary. Compare field maps with near-field scans and clamp readings. Document port definitions, mesh refinement, termination and material sensitivity. No calibrated full-wave prediction is available.

### Proposed verification matrix

Use [the EU scope review](COMPLIANCE.md). The responsible lab must select applicable ports, levels, bandwidths, distances, criteria and test editions. The following internal checks supplement its plan.

| Configuration | Observation | Acceptance evidence |
|---|---|---|
| Host only, charger attached, charger removal, idle, suspend, maximum permitted traffic, simultaneous toggle and asymmetric cable loading | Cable common-mode current, chamber emissions and conducted noise at applicable ports. Include both plug orientations and worst enclosure. | Corrected readings below applicable limits under agreed uncertainty rule. Aim for 6 dB design margin as an internal target only. Retest any change to cables, shells, filters, enclosure or return geometry. |
| ESD at accessible connectors, screws and seams, direct and indirect per IEC 61000-4-2 where applicable | High-impedance monitoring of each VBUS, RESET, supply and host errors. Check functionality and leakage afterward. | No unsafe energization, persistent damage or data corruption. Log transient degradation and compare with the applicable immunity criterion. |
| Radiated RF and applicable conducted RF, IEC 61000-4-3 and -4-6 | Bidirectional traffic with checksums, companion hubs, repeated commands and hot-plug recognition. | Meet product-specific performance criteria and preserve safe states even if communication fails. |
| Applicable EFT, surge, magnetic field and supply interruption tests | Classify DC inputs, cable lengths and any supplied AC adapter separately. Determine whether -4-4, -4-5, -4-8, -4-11 or -4-29 apply. | Document every exclusion. Do not apply a mains test directly to USB. Verify recovery and correction of latent faults. |

## Thermal screen

[16 cases](../evidence/thermal.csv) use [environment.py](../scripts/environment.py) and [component sources](POWER_LIMITS.md). A steady, uniform shell obeys P = A[h(Ts − Ta) + εσ(Ts⁴ − Ta⁴)] with kelvin for radiation. Use the measured 64 × 65.8 × 16.5412 mm outer envelope as a rectangular approximation, all faces or bottom excluded. Ambient 25/40 °C, convection coefficient 3/8 W/(m² K) and emissivity 0.85 are selected sensitivities, not measured properties. Radiation surroundings are at ambient. The lower area case omits bottom conduction and radiation. Cases use unvented production geometry.

| 5 V stress case | Heat subtotal | Estimated average shell at 25 °C | At 40 °C |
|---|---:|---:|---:|
| Four 0.456 A branches | 1.392 W | 33.2–44.0 °C | 47.7–57.4 °C |
| J4 at 1.5 A and three at 0.108 A | 1.551 W | 34.1–46.0 °C | 48.6–59.2 °C |

The two illustrative cases reserve 176 mA for U1 and total 2 A before LEDs and other overhead. U1 uses 0.88 W from the WCH typical four-device input power. U5 and U6 contribute 0.20 W and 0.22 W from 50 and 55 mΩ. The four switches use 110 mΩ for screening. This extrapolates some on-resistances beyond data-sheet test conditions. Input conversion loss is already included in the hub power estimate. The model omits contact, LED and trace losses, temperature-dependent feedback, cable cooling, thermal gradients and enclosure-to-board resistance. These are not validated worst-case temperatures. Do not add a package θJA rise to a shell temperature.

The two loads differ by 0.160 W mainly at U10. At 1.5 A this switch alone screens at 0.248 W. Its listed 220 K/W would imply about 54 K rise on the reference thermal basis. U1 has 25 nominal 0.20 mm exposed-pad drills. Verify plating, paste coverage, solder wicking, voids and junction estimates. Loss of U5, U6 or branch protection requires separate fault-energy testing. [WCH CH217A](https://datasheet.lcsc.com/datasheet/pdf/f9282a3814397574d68c238f19502429.pdf) permits repeated thermal restarts.

**Material decision.** [JLC3DP 8001 resin](https://jlc3dp.com/help/article/photosensitive-8001-resin) lists heat deflection at 53 °C under 66 psi. Three 40 °C cases exceed that reference. [PA12-HP](https://jlc3dp.com/help/article/pa12-hp-nylon) lists 175 °C under 0.45 MPa for the base. HDT is neither an ignition rating, a continuous-use rating nor a touch-temperature limit. Verify insert retention and lid creep at local temperatures, cure and actual preload. Require traceable flammability and thermal aging data at printed wall thickness. No approved continuous ambient rating follows from this analysis.

**Correlation required.** Instrument U1, U5, U6, all switches, J1/J2/J4 contacts, L1, lid, inserts, screws and underside. Include blocked airflow, adapter removal, maximum authorized loads, hot starts and single faults with controlled lab protection. Compare junction estimates to component limits, accessible surfaces to the selected safety clauses and local polymer temperatures to verified continuous-use limits. Require positive margin after uncertainty. Full board thermal simulation needs power maps, thermal interfaces, anisotropic PCB properties and validated heat transfer conditions.

## Mechanical evidence

[Direct STEP check output](../evidence/mechanical.txt) and [runner](../scripts/mechanical.py) use the repository's existing collision engine on the checked-in STEP solids. It loaded 129 model boxes and evaluated 2,354 geometry pairs for the USB-C build and 1,878 for the jack build. Both produced zero reported collisions. The checker uses simplified boxes, plug envelopes, discrete insertion positions and a 0.01 mm³ overlap threshold. It does not evaluate print warp, true tolerance extremes, connector spring motion, all cables, or dynamic loading.

- Case height is 16.5412 mm or 19.5412 mm. The [generator](../../../hub-ch634x/enclosure/enclosure.py) derives PCB thickness 1.1412 mm from KiCad. The README calls out nominal 1.2 mm. Difference 0.0588 mm. Obtain finished stack tolerances and determine the seating datum before adjusting any model.
- USB-A modeled shell clearance to lid is 0.30 mm and to base 0.5412 mm. USB-C base clearance is 0.85 mm. The shortest USB-C lid distance is 0.83 mm. Verify overmould and cable strain-relief envelopes in situ.
- The joint has 0.30 mm nominal clearance. Treating the published base ±0.30 mm and lid ±0.20 mm as adverse local offsets consumes 0.50 mm and gives −0.20 mm screening margin. This is a conservative sensitivity, not a measured interference. Obtain datum-based local tolerances and fit samples. A 3.2 mm mounting hole around a nominal M3 shank leaves only 0.10 mm radial clearance. Check all four together.
- With floor bottom at −6.5412 mm, 3.2 mm head recess and 10 mm screw, the nominal tip is at +6.6588 mm. Pilot end at +8.6 mm gives 1.9412 mm axial reserve. Confirm insert length, seating, screw tolerance, assembly torque and breakout. Resin compatibility with the actual installation method must be proven.
- The [USB-A supplier](https://datasheet.lcsc.com/datasheet/pdf/c0626c87fc63ff0df1c0272e33d793dc.pdf) specifies up to 35 N mating force and [USB-C](https://datasheet.lcsc.com/datasheet/pdf/fb3305d5bc04a6d43f0c02389903f1d8.pdf) up to 20 N. Assuming an axial line at the modeled plug centers 4.15 and 1.58 mm above the PCB, offsets to mid-board imply moments of 0.165 and 0.043 N·m respectively. They are load inputs only. Enclosure support and anchor load sharing are unknown. Analyse PCB strain, retention and shell deformation with actual orthotropic laminate data, screw preload and printed coupon properties. Validate cable side load, repeated mating, drop and creep on final builds. No FEA stress or endurance pass is claimed.

Reproduce with KiCad on PATH, build123d 0.15.0, NumPy and Shapely in the isolated mechanical Python 3.12 environment. The thermal script uses the review environment with SciPy.

```sh
python3 -Bu docs/review/scripts/mechanical.py
python3 -B docs/review/scripts/environment.py
```
