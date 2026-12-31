# R05 · Land pattern and zone warning audit

**PCB-02 withdrawn as a pad defect.** The library warnings remain traceable below. For PCB-01 check parallel copper and solderability before inferring a thermal problem. For PCB-03 inspect the sliver in production plots. PCB-04 needs assembler acceptance of the actual land pattern. Apply PCB-05 jack fit checks only to the J7 variant and retain hole clearance checks for both builds. For PCB-06 use the narrower documented temperature range pending supplier clarification. See the [findings register](../FINDINGS.md) for closure criteria.

Scope is 62735c0 with KiCad 10.0.9. [pad_audit.py](../scripts/pad_audit.py) compares embedded pads to the installed library, subtracts the footprint rotation and omits UUID, net and logical pin metadata. Run `python3 -B docs/review/scripts/pad_audit.py` from the root. Set KICAD10_FOOTPRINT_DIR if installed elsewhere.

## D8–D11 placement

The revised [assembly rotation file](../../../hub-ch634x/jlcpcb-rotations.json) uses zero degrees of correction for D_SOD-323. Do not carry the former D_SOD-523 correction into the revised BOM. Check the cathode marking and pad 1 against the first placement preview and assembled board.

## PCB-02 and PCB-04

All 78 pads at U3/4/6/9/12/13/16/19 match the installed libraries for the compared pad properties. That narrows the warning scope. Footprint-level graphics, attributes and the underlying reason KiCad flags the library comparison remain open. No automatic library refresh is warranted.

U6 has eight 0.67 × 0.30 mm lands at 0.50 mm pitch with 1.48 mm between rows. These dimensions match the [TI TPS2116 DRL example, DRL0008A](https://www.ti.com/lit/ds/symlink/tps2116.pdf). The generic KiCad SOT-583 name alone was insufficient to establish this.

For the other seven locations, compare [TI TPD4E02B04 drawing DQA0010A, land pattern example 4220328/A](https://www.ti.com/lit/ds/symlink/tpd4e02b04.pdf) with KiCad's generic USON-10. Dimensions in mm after orienting rows vertically.

| Dimension | PCB | TI example | PCB minus TI |
|---|---:|---:|---:|
| Pitch | 0.500 | 0.500 | 0 |
| Row center spacing | 0.770 | 0.835 | −0.065 |
| Along-row width, eight signal and NC pads | 0.300 | 0.200 | +0.100 |
| Along-row width, GND pads 3 and 8 | 0.300 | 0.400 | −0.100 |
| Pad length across rows | 0.550 | 0.565 | −0.015 |
| Gap between facing pad ends | 0.220 | 0.270 | −0.050 |

This is a deviation from a vendor example, not proof of a solder defect. Check package tolerances, mask registration, paste volume and assembly yields. Review wider data lands for discontinuity and narrower ground lands for protection-path inductance. Do not copy the example without checking copper, stencil and route fit together.

TI §5 identifies contacts 6, 7, 9 and 10 as NC suitable for optional through routing. All 28 opposite pad pairs have a continuous top-layer trace across their centers. No internal package connection is needed for continuity. Pins 3 and 8 are assigned GND on each device. This geometric check does not establish clamp performance.

## PCB-01 and PCB-03

All 19 [thermal relief warnings](../evidence/drc.json) report one spoke where the zone requires two. They are layer-specific. A barrel can connect to additional layers.

| Affected ground connection | Layer and number of warnings | Verification before disposition |
|---|---|---|
| J1 B1/B12, A1/A12 | B.Cu 2, F.Cu 4 | Inspect upstream return impedance, contact heating and solder fill. |
| J4 B1/B12, A1/A12 and shield | B.Cu 3, F.Cu 4 | Verify downstream current return, shield ESD path and joint quality. |
| J2 shield and A1 | In2.Cu 1, F.Cu 1 | Verify auxiliary supply loop and shell-to-ground discharge. |
| C25/C43 pad 2 | F.Cu 2 | Check local bypass return, via proximity and solder joints. |
| Y1 pad 2 and R2 pad 2 | F.Cu 2 | Check crystal ground and CC return continuity and assembly. |

Two edge warnings affect the optional J7 silk. Y1/C5, C31/U7 and TP3/C12 account for three overlapping legends. Inspect final assembly and fab artwork for both variants. One In2.Cu sliver lacks coordinates in the JSON report and needs manufacturing artwork inspection. Do not waive these warnings from counts alone.
