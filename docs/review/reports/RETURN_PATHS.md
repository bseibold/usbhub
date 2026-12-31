# R05 · USB return paths and geometry

**SI-01 withdrawn.** Corrected USB-A RX length differences are 0.001–0.003 mm. Do not prescribe tuning from the overlapping segment sums. For SI-02 through SI-04, evaluate active paths per orientation, local returns and measured oscillator margin. For SI-06, the unmasked estimate of about 96 Ω needs a finished-stack tolerance and coupon comparison. SI-05 remains a design discrepancy. Differential coupling may mitigate its electrical effects. See the [findings register](../FINDINGS.md) for closure criteria.

**SI-05 · P1 · design-intent conflict.** The schematic calls for an uninterrupted ground reference. The saved copper instead places almost the entire bottom-layer USB 2.0 data routing for J1 and J4 above more than one power domain. The board remains electrically connected. This is a risk for impedance discontinuities, common-mode conversion and conducted or radiated noise, not a measured compliance failure.

![USB 2.0 traces over adjacent copper pours](../evidence/returns.png)

The plotted lines are centerlines seen from above. White space represents missing zone fill, which can include a pad or drill clearance. Line width is exaggerated for readability.

## Evidence

| USB 2.0 net | B.Cu total mm | Over GND mm | Over shared +5V mm | Over connector rail mm | Outside these fills mm |
|---|---:|---:|---:|---:|---:|
| J1 D+ | 13.6671 | 0 | 4.7972 | 7.5431 PC_VBUS | 1.3268 |
| J1 D− | 14.9596 | 0.7685 | 7.2205 | 5.0247 PC_VBUS | 1.9459 |
| J4 D+ | 13.6671 | 0 | 9.3997 | 3.2309 VBUS2 | 1.0365 |
| J4 D− | 14.9596 | 0 | 10.5656 | 2.6132 VBUS2 | 1.7808 |

- J4 crosses the boundary between the port switch output and its input between Y 121.195 and 121.400 mm near X 147.805 and 148.195 mm. Examine switching noise coupled into these lines during a J4 power cycle.
- J1 D+ crosses between X 147.704 and 147.922 mm at Y 85.855 mm. D− instead also passes over a short GND region. The conductors see different adjacent copper. Verify the effect during external-to-PC transfer.
- In the declared stackup each outer trace is 0.2104 mm from the adjacent inner copper. In1.Cu is GND. In2.Cu contains GND and multiple power regions. The 0.6 mm core separates the inner layers. The board file specifies geometry, not finished impedance.
- The eight SuperSpeed signal vias have a nearest GND via overlapping both GND fills at 0.641–1.378 mm center distance. For all six USB 2.0 vias the range is 0.669–2.184 mm. These distances fall inside the 200 mil (5.08 mm) example in [TI SLLA414A, pp. 8–9](https://www.ti.com/lit/an/slla414a/slla414a.pdf). Proximity cannot establish a symmetrical low-inductance return between different power domains. No SuperSpeed centerline was projected over a different named power fill. Local pad and antipad voids still need launch analysis.

## Correction to the initial inventory

The earlier sum counted coincident same-net segments twice. For example, A1_RX_N goes from X 133.415 to 134.485 mm at Y 84.8 mm and contains a reverse segment to 133.715 mm on the same copper. A second 0.770 mm of electrical length does not exist. [Revised inventory](../evidence/pairs.csv) uses the geometric union separately per layer and conductor. A1/A3/A4 RX planar differences are 0.003/0.001/0.001 mm. Do not tune from the superseded numbers. Package, launch, vias, branches and dielectric differences still contribute to electrical delay.

## Method and validation

Run from the root with sexpdata, Shapely and Matplotlib installed in the repository virtual environment.

```sh
python3 -B docs/review/scripts/returns.py
python3 -B docs/review/scripts/pairs.py
python3 -B docs/review/scripts/plot_returns.py
python3 -B docs/review/scripts/validate_review.py
```

[returns.py](../scripts/returns.py) merges stored KiCad fill polygons by net and layer, repairs zero-width polygon slits, projects unique planar centerlines, and checks through-via positions against both inner ground fills. The optional 0.6 mm same-net via exclusion is a diagnostic radius only. The table uses the **unmasked** lengths. [CSV](../evidence/returns.csv) includes both. Drills, individual pad copper, surface return currents, mutual coupling and impedance are outside this model.

KiCad 10.0.9 DRC with zone refill and schematic parity reported 33 warnings, no opens and no parity differences. The return-path CSV was recomputed from the checked-in PCB.

**Closure criteria.** Show an uninterrupted reference in revised geometry or justify the actual return path with a validated field model and bench correlation. Include signal and return vias, both USB-C pin branches, power-plane boundaries, bypass ESR/ESL and measured stackup. Compare USB 2.0 waveform, common-mode current and error rate in both orientations at worst traffic, attach, switching and charger handover. Record the applicable USB-IF and EMC limits and measured margins. Do not bridge distinct supply domains without a separate approved electrical review.
