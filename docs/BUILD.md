# Building FrontFold

Nothing has been built yet: this is the plan, not a report. Please read the [open points](#open-points) first.

## Ordering the boards

Three one-layer flex boards at JLCPCB: 0.07 mm, 18 um copper, yellow coverlay, gold finish (ENIG).
Trace and space are 0.1 mm or more in general; copper stays 0.30 mm from every edge, 0.20 mm at the USB contacts.
`hardware/*/*.kicad_dru` holds these limits. `fabrication/` holds the Gerber files.

**Order note:** the coverlay openings must be made exactly as drawn, not enlarged. JLCPCB removes coverlay strips
narrower than 0.5 mm, so close openings merge. The files were checked for that: no foreign trace is left bare next to a pad,
and every opening is at least 0.15 mm away from covered traces of other nets. With the usual 0.1 mm enlargement 85 spots
would be bare. Settle this with JLCPCB before ordering.

KiCad cannot save a board with a single copper layer, so the files also list a back layer. It is named
`No_copper`, nothing is on it, and a design rule keeps it empty.

Also needed, drawn on extra layers of the main board:

| Part | Layer |
|---|---|
| Steel sheet A, 0.2 mm | Stiff_A_steel |
| Steel cores B, 0.2 mm, one per USB tongue | Stiff_B_steel |
| Polyimide fillers, 0.09 mm | Filler_front, Filler_rear |
| Adhesive tape, 0.03 mm, same outlines as the steel | - |

The DC jack is made from: a gold-plated 2.0 mm brass pin, 12 mm long, with two flats 1.545 mm apart; two Mill-Max
0985-0-15-20-71-14-11-0 spring pins with their tails cut off; a brass strip 0.64 x 2.0 x 6.2 mm.

## Assembly

1. Print solder paste on the flat main board. Lay `overlay_top` on it, copper side down, then place all parts and reflow.
2. Solder `overlay_under` copper side down onto the front flap (all joints except the two at its ground tail).
3. Solder the ten wires. Ends and nets are on schematic sheet 8 and on the board as W1 to W10.
4. Test and program the board while it is flat.
5. Tape steel A behind the upper part, with the steel cores B between A and the five USB tongues.
6. Press the flex down behind the tongues, between the ports and around the card pocket.
   These ramps use up 0.05 to 0.1 mm of length: line up the tongue tips first and let the difference fall behind them.
7. Fold the front and the rear flap around the core. The fold lines are on the drawing layer of the main board.
   Glue in the fillers. Solder the ground tail of `overlay_under` to the rear flap (two pads).
8. Lay the spring pins and the centre pin in their slots, the brass strip on its pad, and solder them.

## Firmware

The microcontroller is an STM32G473 instead of the original's STM32H7, so the firmware has to be adapted.

| Function | Pins |
|---|---|
| CAN 0 / 1 / 2 / 3 receive | PB8 / PA8 / PB5 / PB3 |
| CAN 0 / 1 / 2 / 3 transmit | PB9 / PA15 / PB6 / PB4 |
| I2C clock, data | PA13, PA14 |
| microSD (SPI1): clock, MISO, MOSI, select | PA5, PA6, PA7, PA2 |
| Button, LED chain 1 (D2, D3), LED chain 2 (D4, D5, D6) | PC11, PB7, PC6 |
| USB | PA11, PA12 |
| 24 MHz clock input | PF0 |

- CAN 1 and CAN 3 share one CAN controller, as on the original: the pins are switched between them.
- Port power: TLA2528 at I2C address 0x10 (ports 1, 2) and 0x17 (ports 3, 4). It switches the four enables, and
  measures the four currents (0.2 V per ampere) and the eight SBU lines. All ports are off until firmware turns them on.
- Ignition (1 k) and relay (100 ohm) pull-downs: TLC59108F at 0x40 (ports 1, 2) and 0x41 (ports 3, 4).
  An SBU line cannot be read while its own ignition pull-down is on.
- LEDs: 5 addressable ones instead of 17 single ones: one per port plus one for status.
- PB8 is also the boot pin. An empty chip starts its USB boot loader; after the first programming the option bytes
  must be set to ignore that pin.
- PA13 and PA14 are the debug pins. They carry I2C once the firmware runs.

## Power

- Every port has its own switch with a 3.0 A limit.
- The original's jack is listed at 5 A by distributors. Keep the total at 5 A or less.
- Calculated from the real copper with 3 A on all four ports (12 A in total): 0.04 to 0.26 V lost on the 12 V side,
  0.10 to 0.13 V on ground, 0.04 to 0.05 V per port output, about 4.1 W of heat in the copper. At 5 A in total
  the heat is roughly 0.7 W.
- The 3.3 V supply gives 1 A. The estimated need is at most 0.9 A.

## Open points

Differences from the original, and what is still unproven.

- **No 5 V supply.** No part in this design needs 5 V: the original's 5 V parts were replaced by 3.3 V ones.
- **No common-mode chokes on the CAN lines.** The original has one per bus (L5 to L8). Without them the buses pick up
  and send out more interference.
- **CAN transceivers are always on.** Their standby pins are tied to ground; on the original the microcontroller
  controls them.
- **CAN traffic lights need firmware.** On the original, op-amps light four LEDs straight from the bus. Here the
  microcontroller has to show traffic on the addressable LED of each port.
- **microSD runs in SPI mode**, not with four data lines, so it is slower. The microcontroller has no SD card controller.
- **No mounting holes.** comma has said they are not strictly required (PCBGolf issue #5).
- **The LEDs run at the bottom of their range.** The distributor lists the WS2812B-2020-V6 for 3.3 to 5.3 V, and the
  supply is 3.3 V.
- **Thin gold on the USB-C contacts.** JLCPCB's gold finish is 1 or 2 microinches thick, so the contacts will wear faster
  than those of a bought connector.
- **Ten hand-soldered wires**, some on pads only 0.24 mm wide. Possible under a microscope, but slow.
- **USB-C ports without metal shell** and without the EMC contact pads that the USB-C specification asks for.
  A plug is held only by its contacts and by the tongue. Gold wear and side load on the tongues are untested.
- **Tight folds.** The flex is bent to an inner radius of 0.30 mm, tighter than JLCPCB's advice of six times its thickness.
  It should be folded once and not reopened.
- **Self-made DC jack.** Contact force and wear are untested.
- **Height is tight.** The tallest parts leave less than 0.1 mm to the top of the box. The tallest is the card socket:
  its 1.471 mm comes from its 3D model (the data sheet says 1.42 mm and does not say if the feet are included).
- **`overlay_top` comes in two pieces**: the main sheet and a small 7.5 mm2 one near the button.
- **TLC59108FIRGYR** was not in JLCPCB's stock when checked and must come from another distributor.
- The thermal pads of the CAN chips are left unsoldered, although TI recommends connecting them.
- The surge clamp D1 has a limit on how fast the supply may rise when plugged in live. Not tested.
- SBU lines are measured through 1 kilohm; the original used 100 kilohm, which protects better against a wrong voltage.
- The button is pressed from the top. The debug header has its pads (2.54 mm pitch) on the underside, not fitted.
