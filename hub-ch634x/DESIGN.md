# CH634X hub: design decisions

What the hub is meant to do, why some things look unusual, and what still has to
be measured. Written after an external design review
([pull request 1](https://github.com/bseibold/usbhub/pull/1)); the IDs in
brackets are that review's findings.

## Scope

A hobby project for private use. **Nothing has been built or tested yet**, and
nothing is certified: no claim of conformity with CE, EMC, safety or USB-IF
requirements is made. Anyone who wants to sell it has to do that work.
[QUAL-01, QUAL-02, SAFE-01, SAFE-03, EMC-01 to EMC-04, MECH-01]

## Power

| | Value |
|---|---|
| Charger input J2 (or J7) | 5 V, designed for 3 A in total |
| PC input J1 | 5 V, whatever the PC supplies |
| USB-A ports J3, J5, J6 | current limit 1.18 A nominal (60 kΩ / 51 kΩ) |
| USB-C port J4 | current limit 2.0 A nominal (60 kΩ / 30 kΩ) |
| Hub chip | about 0.2 A |

- **The total is not limited** [PWR-01, PWR-02, USB-08]. The port limits add up
  to about 5.5 A, more than the 3 A input. The limits protect each port; the
  supply's own current limit protects the input. The hub does not read what a
  charger offers on CC. Use a 5 V / 3 A supply and keep the total below 3 A.
- **The hub probably reports itself as self-powered** [USB-08, USB-11]. That is
  the chip's default according to its datasheet. The PC then does not know that
  the ports may run from its own supply.
- **Charger unplugged** [PWR-05]: U6 switches to the PC and the enabled ports stay
  on. The PC then carries the whole load; if that is too much, its port switches
  off or its voltage drops. Shedding ports automatically would need a
  microcontroller, which this variant deliberately does not have.
- **U6 is a TPS2117** (4 A). The TPS2116 used before is limited to 2.5 A [PWR-01].

### Overvoltage at the charger input [PWR-03, PWR-06]

U5 disconnects at 5.54 V nominal, 5.24 to 5.85 V with all tolerances (reference
1.21 to 1.31 V, resistors 1 %). The hub chip's absolute maximum is 5.5 V.

This is a compromise: normal supplies deliver up to 5.25 V, and the
reference of U5 is too coarse to pass 5.25 V and still cut off below 5.5 V. We
prefer not to reject good supplies. The remaining risk is a faulty supply
that delivers between 5.5 and 5.85 V. An eFuse with a precise threshold (TPS25942A)
would close the gap, at the cost of a new layout.

D1 (SMAJ20A) absorbs short spikes. Its standoff voltage is above 19 V, so that a
laptop supply on the wrong plug does not overload it; U5 keeps that voltage
away from the rest.

### Plugging in a live PC cable [PWR-14]

Cable inductance and the input capacitance ring. U6 tolerates 6 V at most. R32
and C58 damp this. Calculated peaks for 5.0 to 5.5 V, 0.3 to 2 µH and 0.1 to 0.2 Ω:

| | Peak |
|---|---|
| Without damper | 7.8 to 10.4 V |
| With R32, C58 | 5.5 to 7.1 V |

**So the damper helps, but does not guarantee 6 V in the worst case.** The model is
pessimistic: ideal source, no contact bounce, constant capacitance of C25. A USB-C
port of a PC normally turns its 5 V on only after it detects the plug; the case
that matters is a USB-A to USB-C cable or a charger. To be measured.

### Capacitors [PWR-04, PWR-10, PWR-13, PWR-16]

Ceramic capacitors lose capacitance under voltage. The five 100 µF 1206 parts keep
about 29 µF each at 5 V, 146 µF in total. That counts for inrush and for
the droop when switching over. C58 is 4.7 µF, not 10 µF, to keep the PC input below
the 10 µF that USB-C allows before a connection is made.

## USB

- **SMBDAT (pin 49) is tied to ground** on purpose: this disables SMBus and selects
  the pin straps [USB-01]. It causes the one ERC warning.
- **Swapped pairs at U1** are intentional [USB-06]. P and N of the downstream
  SuperSpeed pairs are reversed, which the chip detects by itself. On the PC side, lanes
  1 and 2 are swapped together with CC1 and CC2, like turning the plug over.
- **Reset follows the PC's VBUS**: without a PC all ports are off.

## Layout

- Stackup JLC04121H-7628, 1.2 mm. Pairs 0.24 mm wide, 0.15 mm apart, for 90 Ω. Our
  calculation gives 96 Ω without solder mask and 88 to 91 Ω with 15 to 30 µm of it
  [SI-06].
- SuperSpeed pairs run over GND. The USB 2 pairs of J1 and J4 run on
  the bottom layer, each over one uninterrupted power plane (PC_VBUS, VBUS2). They
  used to cross from there to +5V, which is fixed [SI-05]. Each of these pairs has
  three vias, one on P and two on N, to join both sides of the USB-C connector
  [SI-02]. That is uncritical at 480 Mbit/s.
- Crystal: 12 pF load; two 18 pF capacitors give 9 pF, the traces and pins add about
  3 pF [SI-04].

### Accepted warnings

| Check | Warnings | Why |
|---|---|---|
| ERC | 1 | SMBDAT tied to ground, see above |
| DRC, starved thermal | 19 | Pads with fewer thermal spokes than set, mostly GND pins and shells of the USB-C connectors; all are connected [PCB-01] |
| DRC, library mismatch | 8 | U6 and seven ESD parts; the pads match the library [PCB-02] |
| DRC, silkscreen | 5 | Barrel jack at the board edge, three small overlaps [PCB-03] |

The barrel jack's three slots are 0.5 mm shorter than in its drawing. J7 is an
option and not fitted; check the fit before using it [PCB-05].

## Using it

- **Eject storage devices before switching their port off** [QUAL-03]. Switching off is
  like pulling the plug.
- **Use J2 or J7, never both.** They are connected directly.
- **Heat** [SAFE-02]: a rough estimate for 3 A (about 2 W of heat) gives 42 to 57 °C on average for the case at
  30 °C room temperature; near hot parts it is warmer. Base and lid are therefore made of PA12-HP nylon (softens at
  175 °C). The light pipes for the LEDs are bought parts made of
  polycarbonate, which takes more heat. The clear resin (8001) first planned for the lid softens at 53 °C.

## To be measured on the first boards

Use a current-limited supply and a USB port that may break.

- [ ] Rails and reset with PC only, charger only and both; no port turns on by itself
      while starting [PWR-15, USB-02]
- [ ] Peak voltage at U6 pin 6 when plugging in a live cable, several cables, A-to-C
      included [PWR-14]
- [ ] Inrush current at J1 and J2 [PWR-04]
- [ ] Unplugging and plugging in the charger under load: do the devices stay connected?
      [PWR-05]
- [ ] Actual cutoff voltage of U5 [PWR-03]
- [ ] `uhubctl`: every port switches its VBUS alone, for USB 2 and USB 3;
      the chip follows its pin straps, not a stored configuration [USB-04, USB-07]
- [ ] What the PC sees: self-powered or not, `bMaxPower` [USB-08]
- [ ] Current advertised by J4 on CC, and whether it matches the 2 A limit; VCONN for
      active cables [USB-05, USB-09]
- [ ] SuperSpeed on all ports, USB-C plugs both ways round; long copy without errors
      [USB-06, SI-03]
- [ ] Shorted port: current, heat, fault LED, behaviour of the other ports
      [PWR-07, PWR-12]
- [ ] Voltage at the ports under load [PWR-08]
- [ ] 1.2 V and 3.3 V rails: ripple at full traffic [PWR-09]
- [ ] Fault signal: low enough for the hub chip while the fault LED's capacitor charges [PWR-11]
- [ ] J4: attach and detach are detected, also after switching the port off and on [USB-12]
- [ ] Crystal: frequency and reliable start [SI-04]
- [ ] Current drawn in suspend [USB-10]
- [ ] Before ordering: part rotations in the JLCPCB preview [PCB-07]
- [ ] Case: fit of the joint, the plugs and the threaded inserts [MECH-01, MECH-02]
- [ ] Temperatures of U1, U5, U6, port switches, connectors and lid at 3 A in the closed case
      [SAFE-01, SAFE-02]
