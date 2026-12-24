# FrontFold

**A [comma.ai PCBGolf](https://github.com/commaai/PCBGolf) entry that scores 7567.5: one copper layer, no vias, 1.545 mm thick.**

![FrontFold seen from the front](pictures/front.jpg)

PCBGolf asks for the smallest board that still does everything comma's original does: four switched 12 V device
ports with CAN-FD, a USB hub with a host port, a microcontroller, microSD, and a 12 V DC input. The lowest score wins.

| Score = volume + 50 × vias + 5000 × copper layers | |
|---|---|
| Box around the finished assembly | 51.45 × 32.30 × 1.545 mm = 2567.5 mm³ |
| Vias | 0 |
| Copper layers | 1 (three separate one-layer sheets) |
| **Score** | **2567.5 + 0 + 5000 = 7567.5** |

Layers count as the [maximum in a single PCB](https://github.com/commaai/PCBGolf/issues/11#issuecomment-6108216204), not
the sum over all boards. A via is [a jump between layers of one PCB](https://github.com/commaai/PCBGolf/issues/9#issuecomment-5995921714),
so the ten wires on the single layer are not vias.

> **Status:** the design files are complete and pass every check listed below. No board has been built yet, so
> nothing here is proven on real hardware. All pictures are renders of the real board files.

## The idea: fold the board into its own connectors

A USB-C receptacle is about 3 mm tall, and four of them would set the size of the whole board. FrontFold has none.
The board is a single 0.07 mm flex, and its front edge folds under a thin steel core. **The folded edge is the
connector:** its copper forms the contacts that a USB-C plug touches.

![The front and rear edges folding under](media/folding.gif)

**[Watch the full assembly, 50 seconds](media/assembly-animation.mp4)**

- **Only the tongues are full thickness.** Behind them the flex drops to a lower floor, so the chips use the height
  that a USB-C plug needs anyway.
- **One side, one pass.** Nearly all parts are soldered while the board is still flat. Folding comes afterwards.
- **Crossings without a second layer.** Traces on one copper layer cannot cross. Two small one-layer flex sheets,
  soldered face down, carry most crossings. One 0-ohm resistor and ten thin wires do the rest.
- **The DC jack lies in a slot in the board:** a flattened 2 mm centre pin, two spring pins and a brass strip.

![Exploded view with the names of the layers](pictures/exploded-view.jpg)

The reason for every choice, and an honest look at each rule of the challenge, is in
[docs/DESIGN_CHOICES.md](docs/DESIGN_CHOICES.md).

## Close-ups

| | |
|---|---|
| ![A folded USB-C tongue](pictures/usb-c-tongue.jpg) A folded edge as USB-C port | ![The DC jack](pictures/dc-jack.jpg) The DC jack in its slot |
| ![All plugs connected](pictures/all-plugged-in.jpg) All ports in use at once | ![The flat main board](pictures/flat-main-board.jpg) The main board before folding |
| ![Top view](pictures/top.jpg) From above | ![Underside](pictures/underside.jpg) From below, with the folded flaps |

## What changed in the circuit

Same functions, smaller parts. The schematic sheets are grouped by function: [schematics.pdf](schematics.pdf).

| Function | comma's original | FrontFold |
|---|---|---|
| Microcontroller | STM32H725, 144 pins | STM32G473, 48 pins |
| Device port power, one switch per port | TPS25944A | TPS259470A, 3.0 A limit, current still measured |
| CAN-FD, 4 buses, 60 Ω termination | MCP2542FD with chokes | TCAN3413, no chokes, always on |
| Ignition and relay simulation, 8 SBU lines | dual MOSFETs on 16 microcontroller pins | 2 × TLC59108F on I²C, same 1 kΩ and 100 Ω |
| Port enable, current and SBU sensing | microcontroller pins | 2 × TLA2528 on I²C |
| USB hub: host, 4 ports, microcontroller | USB2517 | CH338F |
| Supplies | 12 V → 5 V → 3.3 V | 12 V → 3.3 V |
| Reversed input voltage | one MOSFET for everything | MOSFET for 3.3 V; the port switches withstand −15 V themselves |
| microSD | 4 data lines | SPI |
| Lights | 17 LEDs, CAN traffic lit by op-amps | 5 addressable LEDs, all driven by firmware |
| Device ports | 12.85 mm apart | 12.85 mm apart |

## What was checked

| Check | Result |
|---|---|
| Score: box measured from the finished STEP file, vias and layers counted in the KiCad boards | 7567.5 |
| KiCad design rules, open connections, schematic against board, electrical rules | 0 errors on all three boards |
| Connector pins and functions against comma's original netlist | everything agrees |
| Overlay sheets: joints that meet the right pad when the sheet lies face down | 164 of 164 |
| Protective film: traces of other nets left bare next to a pad, with JLCPCB's 0.5 mm rule | 0 |
| Protective film: openings closer than JLCPCB's 0.15 mm to a covered trace | 0 of 890 |
| Collisions in the 3D assembly, also with all plugs, the card and the DC plug inserted | 0 |
| Voltage lost in the 12 V copper with 3 A on every port at once | at most 0.26 V before the port switches, 0.05 V after them, 0.13 V on ground |

`check.sh` rebuilds the boards from the layout file and repeats these checks in about 30 seconds. The last one is
`model/run_power.sh 3`.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python model/measure.py      # only the score, needs no KiCad
PY=.venv/bin/python bash check.sh      # everything, needs KiCad 10 from Flathub
```

## What it costs

A score this low has a price. The main points:

- **Ten wires are soldered by hand**, some on pads only 0.24 mm wide.
- **The USB-C ports have no metal shell.** Wear, side load and interference are untested.
- **The folds are tighter than JLCPCB advises.** They should be folded once and not reopened.
- **The DC jack is self-made** and untested.
- **The protective film must be ordered exactly as drawn.** With the usual 0.1 mm enlargement, traces
  would be left bare in 85 places. This has to be settled with JLCPCB before ordering.
- **The firmware has to be adapted**, also for the lights that show CAN traffic.
- **The CAN chokes and the 5 V supply are gone.** No part needs 5 V. Without the chokes, interference is higher.

The complete list is in [docs/BUILD.md](docs/BUILD.md#open-points).

## Files

| Path | Content |
|---|---|
| [`frontfold_pcbgolf.zip`](frontfold_pcbgolf.zip) | the submission: KiCad projects and STEP file in one download |
| [`hardware/main`](hardware/main) | main board. Open `main.kicad_pro` in KiCad 10 |
| [`hardware/overlay_top`](hardware/overlay_top), [`hardware/overlay_under`](hardware/overlay_under) | the two overlay sheets, drawn from their copper side |
| [`hardware/assembly.step`](hardware/assembly.step) | the complete folded assembly |
| [`schematics.pdf`](schematics.pdf), [`bom.csv`](bom.csv) | printed schematics and parts list |
| [`fabrication`](fabrication) | Gerber files of the three boards |
| [`docs/BUILD.md`](docs/BUILD.md) | ordering, assembly steps, firmware pins, power, open points |
| [`docs/DESIGN_CHOICES.md`](docs/DESIGN_CHOICES.md) | why each choice was made, and how the design stands against the rules |
| [`docs/ARCHITECTURES.md`](docs/ARCHITECTURES.md) | the other layouts that were compared, and why this one won |
| [`model`](model), [`check.sh`](check.sh) | layout model and the scripts that build and check the boards |

KiCad cannot save a board with a single copper layer, so the files also list a back layer. It is named `No_copper`,
it is empty, and a design rule keeps it empty.

## Credits

The circuit functions come from [comma.ai's original PCBGolf schematics](https://github.com/commaai/PCBGolf).
[SOURCES.md](SOURCES.md) lists where every part, footprint, 3D model and idea came from, and the tools used,
including the AI assistant that helped with the design work.
