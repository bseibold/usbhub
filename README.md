# USB hub with per-port power switching

USB 3 hubs whose ports can be switched on and off individually from the PC,
for use with [uhubctl](https://github.com/mvp/uhubctl). KiCad 10 projects,
designed for assembly at JLCPCB, with basic and preferred parts where possible.

**[Look at the CH634X hub and its enclosure in 3D](https://bseibold.github.io/usbhub/)**

**Status: nothing here has been built or tested yet, and nothing is certified.**
This is a hobby project. uhubctl may need changes to support these hub chips.

The schematics, component placement, routing and enclosure were done by
[Claude](https://claude.com/claude-code), Anthropic's AI model. Bernhard Seibold
only guided the process.

There are two variants: a simple one, and one with USB Power Delivery.

| | `hub-ch634x/` | `hub-tusb8041/` |
|---|---|---|
| Hub chip | WCH CH634X | TI TUSB8041I |
| Ports | 3 × USB-A, 1 × USB-C | 2 × USB-A, 2 × USB-C |
| USB PD on the ports | no, 5 V only | yes, up to 20 V / 3 A per USB-C port |
| Supply | PC, or 5 V over a second USB-C connector | PC, or USB PD charger up to 28 V / 5 A |
| Microcontroller | none | STM32G071 (no firmware yet) |
| Schematic | done | done |
| Board | routed, 4 layers, 1.2 mm (JLC04121H-7628) | routed, 4 layers, 1.2 mm (JLC04121H-7628), 100 × 100 mm |

Both connect to the PC over USB-C and have ESD protection on all ports, a
status LED, one LED per port and red LEDs for faults.

### CH634X: the simple one

- Every port has its own power switch with current limit: about 1.1 A for
  USB-A, about 2 A for USB-C
- 5 V from the charger input is used when present, otherwise from the PC. The
  input is designed for 3 A in total, the hub chip included, and has no USB PD:
  it only accepts 5 V, and switches off at higher voltages. Use a 5 V / 3 A
  supply: the hub neither reads the current rating of the supply nor limits the
  total current
- When the charger is unplugged, the enabled ports keep running from the PC,
  which then has to supply the whole load
- A barrel jack can be fitted instead of the USB-C charger input (5 V, centre
  positive)
- Works without firmware
- 3D-printable [enclosure](hub-ch634x/enclosure/): base and lid in nylon
  (PA12-HP), with bought light pipes for the LEDs
- [Design decisions, known limits and what to measure first](hub-ch634x/DESIGN.md)
- Eject storage devices before switching their port off

### TUSB8041I: with USB Power Delivery

- **PD output:** each USB-C port has its own converter, adjustable from 3.6 to
  23 V. Meant for fixed voltages up to 20 V, PPS and AVS at up to 3 A per
  port, as far as the charger's power allows
- **PD input:** takes 20 V or 28 V from a USB PD charger; a boost converter
  makes full 20 V output possible from a 20 V charger. A barrel jack (up to 24 V) can
  be fitted instead
- **Without a charger** the hub runs from the PC's 5 V, and the USB-C ports
  supply 5 V
- **USB-A ports** are limited to about 1.1 A and work without firmware
- **The USB-C ports need firmware** on the STM32G071, which negotiates PD on
  both ports. It is not written yet; until then, these ports stay off
- The microcontroller has its own USB-C connector for configuration and
  firmware updates (CH340X), independent of the hub
- The boost converter can be bypassed or left out

## Files

- `lib/`: symbols, footprints and 3D models used by both projects
- `hub-tusb8041/simulation/`: [simulations](hub-tusb8041/simulation/) of the converters and the switchover
  between charger and PC
- `hub-ch634x/enclosure/`: case for the board with the USB-C charger input or with
  the barrel jack (`-jack`), as STL and STEP files. Made for PA12-HP nylon (MJF).
  Also needed: four M3 × 10 screws, four M3 threaded inserts, and six light pipes for
  the LEDs, Bivar PLP2-313 (with the barrel jack PLP2-10MM). Drill the small holes in
  the lid to 2.9 mm and press the light pipes in from outside.
  To regenerate the files after a board change (needs
  [uv](https://docs.astral.sh/uv/) and `kicad-cli`; `--web` also updates the 3D
  view and needs `npx`):

  ```
  cd hub-ch634x/enclosure
  uv run --with build123d --with shapely --with numpy python enclosure.py --check --web
  ```

## License

Copyright 2026 Bernhard Seibold

Licensed under the [CERN Open Hardware Licence Version 2 – Strongly
Reciprocal](LICENSE) (CERN-OHL-S-2.0). There is no warranty of any kind.
