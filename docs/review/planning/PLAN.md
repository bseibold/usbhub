# CH634X engineering review plan

Use the [findings register](../FINDINGS.md) for current decisions. Hold prototype release pending PWR-01, PWR-02, PWR-03, PWR-05 and USB-08. Establish the enforceable continuous load, source permissions, protection window and fallback behavior. PWR-04 is P1 verification of attach and transfer.

Scope is the four-port, 5 V board in hub-ch634x at 62735c0. Read the [EU scope analysis](../reports/COMPLIANCE.md) and [environmental review](../reports/ENVIRONMENT.md) for updated evidence. Use the native KiCad schematic, PCB, project rules and enclosure STEP files. Review USB-C supply and optional barrel-jack assemblies separately. No PD claims for this board. Record decisions in the findings register.

## 1. Baseline and immediate findings

Reproduce from the repository root with KiCad 10.0.9 on PATH. The refill is in memory only. Archive later runs by revision instead of overwriting this baseline.

```sh
kicad-cli pcb drc --refill-zones --schematic-parity --format json -o /tmp/ch634x-drc.json hub-ch634x/hub-ch634x.kicad_pcb
kicad-cli sch erc --format json -o /tmp/ch634x-erc.json hub-ch634x/hub-ch634x.kicad_sch
```

- **PWR-01 · Block prototype release.** [Power sheet](../../../hub-ch634x/power.kicad_sch) specifies U6 TPS2116DRLR and a 3 A path. [TI TPS2116 Rev A](https://www.ti.com/lit/ds/symlink/tps2116.pdf), sections 6.1 and 6.3, gives 2.5 A maximum continuous. A 3 A load exceeds that by 20%. Even three 0.9 A loads total 2.7 A before hub consumption. This is a stress case, not a measured draw or entitlement to that current. Source capacity alone cannot establish protection. Compare a lower enforced budget with a higher-rated protected path. Check source advertisement, tolerances, transients and loss of external supply under load before choosing.
- **PCB-01 · Investigate.** [DRC](../evidence/drc.json) has zero errors, opens or parity differences. Of 19 insufficient thermal relief warnings, 15 involve J1/J2/J4 ground or shield pads and four involve C25/C43/Y1/R2. Inspect actual copper and solderability. These warnings alone do not prove overheating. Review eight library differences, five silkscreen issues and one copper sliver. Project settings ignore missing courtyards, track centering on vias, tuning geometry, footprint filters and footprint type mismatch. Audit these separately.
- **USB-01 · Withdrawn.** The [ERC warning](../evidence/erc.json) records the grounded SMBus strap supported by WCH. Retain the rationale. Check actual startup mode under USB-02 and USB-07.
- **PCB-02 and SI-01 · Withdrawn.** The local pad comparison and corrected routing lengths remove the original defect claims. Continue supplier fit and channel qualification.
- **SI-05 · P1.** Resolve the continuous ground reference discrepancy or justify it with finished-board evidence.

## 2. Requirements and standards

This is a candidate applicability matrix. Record exact editions, amendments, clauses, exclusions, limits and performance criteria from controlled standards before claiming a pass. Check the EU Official Journal references and withdrawal dates at design freeze and release.

| Area | Basis and evidence to obtain |
|---|---|
| EMC | [2014/30/EU](https://eur-lex.europa.eu/eli/dir/2014/30/oj), Annexes I and II, and [Commission harmonised references](https://single-market-economy.ec.europa.eu/single-market/goods/european-standards/harmonised-standards/electromagnetic-compatibility-emc_en). Evaluate EN 55032 Class B emissions and EN 55035 immunity for residential multimedia use. Select tests by port, cable and supply configuration. |
| Fire, injury and foreseeable misuse | Map residual risks under [GPSR, Articles 2, 5 and 6](https://eur-lex.europa.eu/eli/reg/2023/988/oj). Use [IEC 62368-1](https://webstore.iec.ch/en/publication/69308) and applicable European adoption for energy classification, safeguards, abnormal operation, accessible temperatures and mechanical hazards. Assess [LVD voltage scope](https://eur-lex.europa.eu/eli/dir/2014/35/oj) separately for any bundled mains adapter. The 5 V hub alone is below the 75 V DC lower threshold. |
| Materials and market access | Evaluate [RoHS](https://eur-lex.europa.eu/eli/dir/2011/65/oj) as amended and EN IEC 63000 supplier evidence for PCB, solder, components and enclosure. Track [WEEE](https://eur-lex.europa.eu/eli/dir/2012/19/oj) and country obligations separately from CE marking. |
| USB functionality | Identify applicable [USB-IF specifications](https://www.usb.org/documents) for USB 2, SuperSpeed, hub class and Type-C. Verify [uhubctl](https://github.com/mvp/uhubctl) behavior on supported host systems. Keep USB interoperability evidence separate from CE requirements. |

## 3. Evidence and release sequence

1. Approve [stories](STORIES.md) before assignment. Freeze rated loads, ambient range, cable and charger assumptions. Mark unknown inputs unresolved.
2. Complete documentary and calculation reviews. For each risk record cause, harm, safeguard, verification, residual risk and owner. Use exact manufacturer part suffixes and page references. Never substitute a similar component silently.
3. Review proposed schematic and layout changes, then approve a specific revision for implementation. Repeat ERC, DRC, parity and hazard review. Approve controlled prototype testing only after resolving critical design blockers.
4. Validate simulations against instrumented prototypes. Use current-limited sources and protected host fixtures first. Have a qualified lab handle hazardous fault and EMC immunity testing. Record raw data, setup, calibration and uncertainty.
5. Require traceability from each requirement to evidence for the final enclosure, cables, supply and production BOM. Resolve failed tests and repeat affected checks. Prepare technical documentation, applicable EU declaration, instructions, markings, traceability and production controls. The manufacturer owns release. A clean DRC or simulation cannot establish conformity.
