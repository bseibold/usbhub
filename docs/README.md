# CH634X USB hub engineering review

Start with the **[findings register](review/FINDINGS.md)** for the current priorities, counterarguments and closure criteria. The [review queue](review/planning/QUEUE.md) tracks remaining work.

**Recommended before prototyping for consumer use.** PWR-01 concerns the 3 A target through a 2.5 A mux. PWR-02 and PWR-05 depend on the enforced source budget and fallback behavior. PWR-03 is a protection-margin conflict. USB-08 concerns the hub's self-powered default. PWR-04 is P1 inrush verification. SI-05 remains a P1 discrepancy with the ground reference design intent.

The register covers 54 entries. Three design conflicts stand, 20 findings are conditional, 28 require verification and three defect claims were withdrawn (USB-01, SI-01 and PCB-02).

Use the Implementation column to record scope or comment on the PR by ID. The [revision comparison](review/reports/COUNTER_REVIEW.md) describes the changes checked on 62735c0.

## Technical reports

| Topic | References |
|---|---|
| System design | [Architecture](review/reports/ARCHITECTURE.md) · [Power limits](review/reports/POWER_LIMITS.md) |
| Port control | [USB switching and validation](review/reports/USB_VALIDATION.md) |
| PCB layout | [Return paths](review/reports/RETURN_PATHS.md) · [Land patterns](review/reports/LAND_PATTERNS.md) |
| Product qualification | [EMC, thermal and mechanical analysis](review/reports/ENVIRONMENT.md) · [EU compliance](review/reports/COMPLIANCE.md) |
| Evidence status | [Assessment and unresolved dependencies](review/reports/CLOSURE.md) |

## Review process

The [plan](review/planning/PLAN.md) defines scope. The [checklist](review/planning/CHECKLIST.md) maps to the register through the [coverage table](review/evidence/coverage.csv). The [proposed stories](review/planning/STORIES.md) describe future work and acceptance criteria.

[Evidence](review/evidence) contains KiCad exports, calculations, plots and test definitions. The [analysis scripts](review/scripts) generate or check these artifacts. Run the consistency check from the repository root with Python 3.11 or newer, sexpdata and Shapely 2 installed. For regeneration, use KiCad 10 with kicad-cli on PATH and KICAD10_FOOTPRINT_DIR pointing to its footprint libraries. Additional tools include NumPy, SciPy, Matplotlib, ngspice and the enclosure project’s build123d environment.

```sh
python3 -B docs/review/scripts/validate_review.py
```

This checks documentation and selected calculations. Physical qualification remains outstanding.
