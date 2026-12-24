# Sources

Where every part, footprint, model and main idea in FrontFold came from.

## Not used

Nothing in this design was opened in, copied from or adapted from Project 7999 (Anas Malas) or from any
other entry. One feature has a loose resemblance and is named here on purpose: this design also makes its
own DC jack around a bare centre pin instead of using a bought jack. The parts, layout and mounting here
were drawn from scratch: a flattened 2.0 mm pin lying in a slot of the flex, two Mill-Max spring pins on one
side of the barrel and a fixed brass strip on the other.

## Ideas

| Idea | Source |
|---|---|
| Circuit functions, connector pinout, CAN termination values, SBU ignition/relay values | comma.ai's original PCBGolf schematics, https://github.com/commaai/PCBGolf |
| One continuous one-layer folded flex, CH338F hub, jumpers | public suggestion in issue #12 of the PCBGolf repository |
| USB-C contacts made directly from PCB copper | known practice, discussed in issue #13 of the PCBGolf repository |
| USB-C contact positions, tongue thickness, plug and overmold sizes, receptacle without shell | USB Type-C specification R2.0, https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf |
| Arrangement: front edge folded 180 degrees to make four ports, low floor behind the tongues, two overlay sheets, edge jack | own design; the alternatives are in docs/ARCHITECTURES.md |

## Footprints and 3D models

| Item | Footprint | 3D model |
|---|---|---|
| 0402 and 0603 resistors and capacitors | KiCad library; 0402 pads moved apart so that one trace fits below | KiCad library |
| TPS62162 (U2), TLC59108F (U13, U14), TLA2528 (U15, U16) | KiCad library | KiCad library |
| TCAN3413 (U9-U12), TVS1401 (D1) | KiCad library | own drawing, body size from the TI data sheets |
| WS2812B-2020 (D2-D6), KXT3 button (SW1) | KiCad library | own drawing, body size from the data sheets |
| Inductor DFE201610E (L1) | KiCad library (2.0 x 1.6 mm land of another maker) | own drawing, 2.0 x 1.6 x 1.0 mm |
| microSD socket 104031-0811 (J2) | KiCad library | LCSC / EasyEDA |
| STM32G473 (U1), CH338F (U4), TPS259470 (U5-U8), DMP3028LFDE (Q1), 24 MHz oscillator (Y1) | LCSC / EasyEDA, some pads adjusted | LCSC / EasyEDA |
| USB-C tongues (J3, J5-J8), DC jack (J1), debug header lands (J4), overlay joints, wires | own drawing | own drawing |
| Flex, steel sheets, fillers, tapes, spring pins, brass strip, centre pin, wires | - | own drawing; spring pin sizes from the Mill-Max 0985-0 data sheet |

KiCad libraries: CC-BY-SA 4.0 with the KiCad library exception, https://www.kicad.org/libraries/license/

## Data sheets used

- STM32G473, ST
- CH338, WCH
- TPS25947, TPS62162, TCAN3413, TLC59108F, TLA2528, TVS1401, Texas Instruments
- 104031-0811, Molex
- 0985-0-15-20-71-14-11-0 spring pin, Mill-Max, https://www.mill-max.com/products/datasheet/0985-0-15-20-71-14-11-0
- DMP3028LFDE, Diodes Incorporated
- JLCPCB flex rules, https://jlcpcb.com/capabilities/flex-pcb-capabilities

## Tools

KiCad 10, Open CASCADE (3D assembly and checks), Blender (pictures), Python with Shapely and SciPy.
The boards and schematics were written by scripts and checked in KiCad. The routing was planned by own
programs; the design work was done with the help of an AI assistant (Claude).
