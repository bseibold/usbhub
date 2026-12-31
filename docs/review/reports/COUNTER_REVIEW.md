# CH634X revision comparison and USB requirements

The [findings register](../FINDINGS.md) contains the consolidated assessment. The design and evidence were checked at 62735c0. The table compares this revision with 21f002b.

| Change | Effect on the review |
|---|---|
| R7/R8 from 75/22 to 51/15 kΩ | U5 gain is 4.4. Multiplying by the reference limits and nominal value gives 5.324, 5.544 and 5.764 V before tolerances. PWR-03 still warrants review. These are input thresholds, not measured U1 peaks. |
| R12/R20/R24 from 56 to 51 kΩ | At 60/51 A nominal per USB-A port plus 2 A at J4, the four current-limit settings total 5.529 A. This is neither simultaneous demand nor an aggregate protection setting. |
| D8–D11 changed to [1N4148WS C2128](https://www.lcsc.com/product-detail/Switching-Diode_Jiangsu-Changjing-Electronics-Technology-Co-Ltd-1N4148WS_C2128.html) | All four SOD-323 footprints match the library. The zero-drop FLAG screen remains conservative at nominal rail and resistance. Verify actual forward voltage, loading and startup. |
| Warning changes | The C41 thermal warning cleared. A new TP3/C12 silkscreen overlap leaves the total unchanged. |
| Bottom-layer routing | USB pair and return-path calculations reproduced byte for byte. Ground-barrel distances increased for C7 (0.8503 to 1.1886 mm) and C41 (0.8500 to 0.9268 mm). These distances alone do not measure loop inductance. Fresh KiCad checks found 33 DRC warnings, one ERC warning and no errors. |

## USB clause verification

Local USB 3.2 Rev 1.1 June 2022 references use printed page numbers. Type-C references use the [USB-IF October 2024 release](https://www.usb.org/euconformity). The source documents are excluded.

### Challenges to the architecture

- **Could an enforced 2.5 A ceiling resolve USB-08?** Only for a compatible operating model. USB 3.2 §§10.14 and 11.4, pp. 430–431 and 463–465, require six 150 mA units per exposed single-lane port in self-powered operation. Four ports need 3.6 A capability before overhead. The shortfalls are 1.1 A through U6 and 0.6 A against a 3 A supply. This is a capability requirement even with light typical use. For bus-powered operation verify allocation of the available remainder across exposed ports, including at least one unit per port and unequal splits. Capture actual configuration and device status against Table 10-4. Keep USB-08 conditional on the shipped mode.
- **Could a safe fallback load alone resolve PWR-05?** No. Under §10.3.1.1 p. 385, loss of a previously present local supply after configuration requires powered-off port states if the controller remains alive. For the traditional interface-retained case on p. 430 check continued configuration, zero port status/change, ignored SetPortFeature requests and hub event notification. Test J2 removal separately from J1 current reduction. The extra J2 inlet alone does not establish upstream Type-C Current operation.
- **Does USB-11 apply on every loss of power?** No. For upstream Type-C Current supporting self-powered operation, §10.14 requires BOS PD Consumer Port Descriptor reporting and the insufficient-current response on p. 431. Check USB 2 alone reaches Powered, C_HUB_LOCAL_POWER and the local-power and insufficient-current status bits assert. Test recovery. Determine actual mode before applying this branch.
- **Does a successful off request establish physical isolation?** No. Table 10-2 p. 386 permits Standard-A VBUS to remain present with both logical ports off. J4 requires power while Attached.SRC if either companion requests it. For USB-04 compare single-companion clears with both cleared. Capture command order, both status bits, CC state, VBUS decay, residual current and neighbor traffic. Retained VBUS may meet the USB rule and still fail the product goal.
- **Does installed capacitance prove PWR-04?** No. §§11.4.3–11.4.4.1 pp. 468–470 distinguish the default 2.5 mA suspend budget, attach behavior equivalent to 10 µF in parallel with 27 Ω, and at least 120 µF low-ESR bypass per hub. Larger banks can use surge limiting. Verify downstream accessibility through the switches and upstream charge separately. Suspend allowance for internal compound functions cannot be assigned to four external ports.
- **Does the sum of branch limits prove a 5 A violation?** No. §11.4.1.1.1 p. 465 bounds a gang protector preset. Independent branch thresholds do not constitute a gang preset. Verify reporting, reset without mechanical intervention and shared-path protection separately.

### Type-C evidence

| Finding | Checked clause | Remaining test |
|---|---|---|
| USB-12 | §4.4.2 Table 4-2 p. 152. Minimum 72.4 kΩ for applicable Rp detection while unattached and not sourcing. | Establish J4 role and measure settled leakage separately from active discharge and commanded off while attached. |
| PWR-16 | Table 4-3 p. 153. Maximum 10 µF presented outside Attached.SNK. | Measure J2 including the RC branch. Check J1 independently. The 11 µF nominal sum is a screen. |
| USB-09 | §4.4.3 Tables 4-4 and 4-5 p. 154. J4 x1 data source requires 1 W VCONN capability. | Verify both orientations with Ra and an appropriate marked load. Absence of Ra can permit no VCONN. Check permitted removal conditions before judging an idle voltage. Include concurrent VCONN demand in the energy budget. |

No bench evidence or design change follows from clause verification. Resolve the power architecture before prototype release for the proposed use case.
