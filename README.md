# USB hub with per-port power switching

USB 3 hubs whose ports can be switched on and off individually from the PC,
for use with [uhubctl](https://github.com/mvp/uhubctl). KiCad 10 projects,
designed for assembly at JLCPCB, with basic and preferred parts where possible.

**Status: nothing here has been built or tested yet.**

| | `hub-ch634x/` | `hub-tusb8041/` |
|---|---|---|
| Hub chip | WCH CH634X | TI TUSB8041I |
| Ports | 3 × USB-A, 1 × USB-C (5 V) | 2 × USB-A, 2 × USB-C with USB PD |
| PC connection | USB-C | USB-C |
| Extra supply | 5 V over USB-C, or a barrel jack (not fitted) | USB PD, or a barrel jack (not fitted) |
| Controller | none | STM32G071 for USB PD (no firmware yet) |
| Schematic | done | done |
| Board | routed, 4 layers, 1.2 mm (JLC04121H-7628) | not laid out |

uhubctl may need changes to support these hub chips.

- `lib/`: symbols, footprints and 3D models used by both projects
- `hub-ch634x/enclosure/`: 3D-printable case, with or without the barrel jack.
  STL and STEP files are included. To regenerate them after a board change
  (needs [uv](https://docs.astral.sh/uv/) and `kicad-cli`):

  ```
  cd hub-ch634x/enclosure
  uv run --with build123d --with shapely --with numpy python enclosure.py --check
  ```

## License

Copyright 2026 Bernhard Seibold

Licensed under the [CERN Open Hardware Licence Version 2 – Strongly
Reciprocal](LICENSE) (CERN-OHL-S-2.0). There is no warranty of any kind.
