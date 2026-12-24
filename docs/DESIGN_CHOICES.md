# Design choices

Why FrontFold looks the way it does, what each choice costs, and how it stands against the rules of the challenge.

- [Does it follow the rules?](#does-it-follow-the-rules)
- [What decides the score](#what-decides-the-score)
- [Shape and stack](#shape-and-stack)
- [Connectors](#connectors)
- [Crossing wires on one copper layer](#crossing-wires-on-one-copper-layer)
- [Circuit](#circuit)
- [Power](#power)
- [Files and checks](#files-and-checks)
- [Ideas that were dropped](#ideas-that-were-dropped)
- [What to test first](#what-to-test-first)

## Does it follow the rules?

Nothing has been built, so no rule that needs a real board is proven. This is how the design files stand against the
[rules](https://github.com/commaai/PCBGolf#rules):

| Rule | Status | Why |
|---|---|---|
| The bare PCBs must be fully manufacturable by JLCPCB | **Within the published limits, one open point** | See the table below. The open point is the size of the coverlay openings. JLCPCB has not reviewed the files |
| It must be possible to actually assemble the PCBA | **Planned, not proven** | Every step is written down and nothing collides in 3D. It needs a microscope: ten hand-soldered wires, some on pads 0.24 mm wide. comma says assembly [does not have to follow JLCPCB's limits](https://github.com/commaai/PCBGolf/issues/9#issuecomment-5995921714) |
| The assembled product must work and be usable | **Not proven** | The circuit agrees with the original's connector pins and functions. No board, no measurements and no adapted firmware exist |
| Mating connectors must remain mechanically and electrically compatible | **Yes in the 3D model, not proven in use** | Pins, contact positions, port spacing and plug clearances fit. The USB-C ports have no metal shell to hold a plug, and the DC jack is self-made |
| Optimizations that require firmware changes are allowed | **Used** | Another microcontroller, port chips on I²C, addressable LEDs |
| Same interfaces and functionality as the original | **Yes, with differences** | All ports and functions are there. The 5 V supply is gone, and the CAN chokes and the standby control of the CAN chips are left out. See [Circuit](#circuit) |

### JLCPCB's flex limits

From [JLCPCB's flex page](https://jlcpcb.com/capabilities/flex-pcb-capabilities), read in December 2026:

| Limit | JLCPCB | FrontFold | |
|---|---|---|---|
| One-layer flex, 18 µm copper, yellow coverlay | 0.07 mm thick | 0.07 mm | met |
| Trace and gap | 0.089 mm | 0.10 mm | met |
| Copper to outline and slots | 0.30 mm | 0.30 mm | met |
| Gold contact fingers to outline | 0.20 mm | 0.20 mm | met |
| Coverlay opening to a covered trace | 0.15 mm | 0.15 mm | met |
| Coverlay strips narrower than 0.5 mm are removed | - | no trace of another net is left bare by it | met |
| **Coverlay opening larger than the pad** | **0.1 mm on each side** | **as large as the pad** | **not followed** |
| Bend radius (advice) | 6 × thickness, 0.42 mm | 0.30 mm inside | tighter |
| Steel stiffener | 0.1, 0.2, 0.3 mm | 0.2 mm | met |
| Polyimide stiffener | 0.1 mm or more | 0.09 mm film, glued in by hand | not a JLCPCB part |

The enlarged openings are the one point to settle with JLCPCB before ordering. If they enlarge the openings anyway, a trace
of another net would be left bare in 85 places. The bend is made during assembly, not by JLCPCB.

### How the score is counted

- **Layers:** the [maximum in a single PCB](https://github.com/commaai/PCBGolf/issues/11#issuecomment-6108216204). Each of the
  three sheets has one.
- **Vias:** 0. There are also no through-hole pads.
- **Wires:** not counted. comma's reviewer [defines a via](https://github.com/commaai/PCBGolf/issues/9#issuecomment-5995921714) as
  "a way to jump a net between different layers of that PCB". The ten wires and the 0-ohm link stay on the only layer there is.
  The reviewer adds that "jumper wires or pins between multiple PCBs" were not counted either, and that the definition may
  become stricter if the challenge is updated. Wires between two points of the same board are not named, so this follows
  from the definition, not from a ruling on this design.
- **Empty second layer in the files:** not counted. An entry with the same KiCad limitation was
  [scored as one layer](https://github.com/commaai/PCBGolf/issues/8#issuecomment-5996000303).
- **Volume:** the box around the complete folded assembly with all parts, measured from the STEP file.

## What decides the score

Score = volume in mm³ + 50 × vias + 5000 × copper layers.

| Change | Points |
|---|---|
| A second copper layer | 5000, almost twice the whole box |
| One via | 50 |
| 1 mm more depth | 80 |
| 1 mm more width | 50 |
| 0.1 mm more height | 166 |

This led to three decisions that came before everything else:

1. **One copper layer.** Nothing a second layer could save is worth 5000 points.
2. **No vias.** On one layer they would have nothing to connect.
3. **Make it flat.** Height is the most expensive direction, so tall parts have to go first. The tallest were the connectors.

## Shape and stack

| Choice | Why | Price |
|---|---|---|
| **The board edge folds into USB-C ports** | Bought receptacles are about 3 mm tall. Folded edges only need the thickness of a USB-C tongue | No metal shell, tight folds |
| **All four device ports in one row** | One fold line makes all four. Two rows would need five folds on three levels | Width is fixed at 51.45 mm, because comma requires 12.85 mm between ports |
| **0.07 mm flex, 18 µm copper** | The thinnest one-layer flex JLCPCB offers | Thin copper, so power needs wide areas |
| **Steel core, 0.6 mm in the tongues** | With the flex on both sides the contacts are 0.69 mm apart. USB-C asks for 0.70 ± 0.05 mm. Steel is stiff even when thin | Extra parts to order and glue |
| **Low floor behind the tongues** | Only the tongues need the full core. The board behind them drops to 0.42 mm, which leaves more height for chips | The flex has to be pressed down into small ramps |
| **Card socket lies directly on the floor** | It is the tallest part. It sets the height of 1.545 mm, together with its feet and the solder | A pocket has to be cut into the steel and the folded flap |
| **Every other part at most 1.0 mm tall** | They all fit under the height that the card socket needs anyway | Fewer parts to choose from |
| **Depth of 32.3 mm** | The smallest depth at which all connections could be completed. 28.4 mm was tried first | About 310 points |
| **Fold radius 0.30 mm** | It follows from the tongue: the flex goes around a 0.6 mm core | Tighter than JLCPCB advises. Fold once, do not reopen |

## Connectors

| Choice | Why | Price |
|---|---|---|
| **Contacts are the board's own copper, gold finished** | No connector, no height. The fold puts contacts on both sides, so a plug works either way up | JLCPCB's gold is very thin (1 or 2 microinches), so it will wear faster than a real connector |
| **Host port made the same way, at the rear** | One method for all five ports | Same limits as the device ports |
| **No contact pads for the plug's shield springs** | They would sit where the traces leave the contacts, and one layer has no other way out | More interference, untested |
| **DC jack from single parts** | A bought jack is several millimetres tall. A 2.0 mm pin with two flats, two spring pins and a brass strip stay inside 1.545 mm | Self-made, contact force and wear untested |
| **Two spring pins on one side, a fixed strip on the other** | The pins press the barrel against the strip. Two pins share the current | The parts have to be placed by hand |
| **Low card socket, Molex 104031-0811** | Only 1.42 mm tall in the data sheet | It still sets the height of the box |
| **Debug header as bare pads underneath** | The original does not fit it either. comma accepts [an unfitted 0.1 inch footprint](https://github.com/commaai/PCBGolf/issues/9#issuecomment-5995921714) | Hard to reach once the board lies on a table |

## Crossing wires on one copper layer

Traces on one layer cannot cross. The crossings were removed in this order, cheapest first:

1. **Swap pins.** Microcontroller pins, chip addresses and the outputs of the port chips were chosen so that lines leave in the
   right order. The CAN chips stand in the order 0, 2, 3, 1 for the same reason.
2. **Send less.** Two I²C lines replace 32 separate lines to the ports. The LEDs need two data lines
   for five lights. One oscillator serves both the microcontroller and the hub.
3. **Go under parts.** The pads of the 0402 resistors and capacitors are moved apart so that one trace fits between them.
4. **Use unused pins.** A few spare chip pins are tied to ground, so that the ground pad in the middle of the chip has a way out.
5. **Add overlay sheets.** Two small one-layer flex sheets are soldered face down onto the main board. They carry most of the
   remaining crossings, and part of the supply current.
6. **One 0-ohm resistor and ten thin wires** for what was left.

| Choice | Why | Price |
|---|---|---|
| **Overlay sheets instead of a second layer** | A second layer costs 5000 points. The sheets cost only their thickness, in places where there is room | Two more boards to order, 164 solder joints |
| **Sheets soldered face down** | Their copper then meets the main board directly, without vias | They must be drawn mirrored. KiCad does not check that, so a script does |
| **Ten wires instead of a larger board** | Every extra millimetre of depth costs 80 points | Slow handwork under a microscope |

## Circuit

| Function | Choice | Why | Price |
|---|---|---|---|
| Microcontroller | STM32G473, 7 × 7 mm | Three CAN-FD controllers and USB, like the original, at 0.65 mm height | Firmware must be adapted |
| CAN 1 and CAN 3 | share one controller | The original does the same | The two are not usable at the same moment |
| CAN chips | TCAN3413 | Run from 3.3 V, so the 5 V supply is no longer needed | Different from the original's 5 V type |
| CAN standby pins | tied to ground | Saves four lines | The chips cannot be put to sleep |
| CAN chokes | left out | Four parts of 3.2 × 2.5 mm | More interference in both directions |
| 5 V supply | left out | On the original it feeds only the CAN chips, the traffic lights and the 3.3 V supply. No connector carries it | A literal difference from comma's description of the board |
| 3.3 V supply | TPS62162, 1 A | Straight from 12 V, 2 × 2 mm, few parts around it | Estimated need is up to 0.9 A, so little reserve |
| Port power | TPS259470A, one per port | 2 × 2 mm, limits at 3.0 A and reports the current. Withstands a reversed supply | - |
| Reverse protection | one MOSFET for the 3.3 V supply only | The port switches protect themselves, so the full current does not need another transistor | - |
| Surge clamp | TVS1401 | 1.0 mm tall. The next smaller choice, SOD-123FL, is 1.1 mm | It limits how fast the supply may rise |
| Ignition and relay | two TLC59108F | Eight open outputs each, placed next to the ports. Same 1 kΩ and 100 Ω as the original | Not in stock at JLCPCB when checked |
| Enable and sensing | two TLA2528 | Each pin can be an input or an output, so one chip type does both | A line cannot be read while its own ignition output is on |
| USB hub | CH338F, 4 × 4 mm | Enough ports for four devices and the microcontroller | - |
| Lights | five WS2812B-2020-V6 | One per port plus one for status, by colour: power, ignition, relay, CAN traffic | Needs firmware. The distributor lists them for 3.3 to 5.3 V, so 3.3 V is the very bottom of the range |
| Card | SPI | The STM32G473 has no SD card controller. comma: "[SPI mode is fine](https://github.com/commaai/PCBGolf/issues/9#issuecomment-5995921714)" | Slower than the four data lines of the original |
| Mounting holes | left out | [Not strictly required](https://github.com/commaai/PCBGolf/issues/5#issuecomment-5774949400) | Nothing to screw the board down with |

## Power

- **Each port may draw 3 A, but the total should stay at 5 A.** That is what distributors list for the original's jack.
- **The 12 V copper is an area, not a trace**, doubled by the overlay sheets. With 3 A on all four ports the calculation gives
  at most 0.26 V loss before the port switches, 0.05 V after them and 0.13 V on ground.
- **Ground fills everything that is left**, because on one layer it has no plane of its own.

## Files and checks

| Choice | Why |
|---|---|
| **Boards and schematics are written by scripts** | One layout file is the source for boards, schematics, 3D assembly and pictures, so they cannot drift apart |
| **An empty layer named `No_copper`** | KiCad cannot save a board with one copper layer. A design rule keeps the second one empty |
| **Overlay joints and wires are marked as jumpers** | KiCad's check for open connections then covers the whole circuit, not only the main board |
| **Own checks for what KiCad does not see** | Mirrored sheets, coverlay openings, height of the folded stack, collisions with plugs, voltage loss |
| **The score is measured from the exported STEP file** | Not from the model that made it |

## Ideas that were dropped

| Idea | Reason |
|---|---|
| Bought USB-C receptacles at both ends of a small board | About 7810 to 7830 points in the first estimate, but ports collided with the board or the DC jack |
| Bought receptacles in one row | 8535 points |
| Folded ports in two rows of two | 7818 points in the first estimate, with five folds on three levels |
| Spring contacts 2.0 mm tall in the DC jack | They set the height of the whole board. Slimmer ones and the low floor brought it from 2.0 to 1.545 mm |
| 1 × 1 mm addressable LEDs | Their data sheet starts at 3.5 V, and there is only 3.3 V |

More detail on the layouts is in [ARCHITECTURES.md](ARCHITECTURES.md).

## What to test first

If this gets built, these parts should be tried alone before a complete board is ordered:

1. **One folded tongue:** does a plug hold, make contact and survive repeated use?
2. **The coverlay openings:** ask JLCPCB to confirm that they are made as drawn.
3. **The DC jack** at 5 A, with a real plug.
4. **One overlay sheet:** do all joints solder in one pass?
