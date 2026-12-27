# flowerbox docs

Everything needed to write, flash and measure firmware for the Daisy
[Seed3](https://daisy.audio/products/seed3) in the
[Seed3 Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal). These are summaries with citations, not copies
of the source documents. [sources.md](sources.md) lists every source with
its revision, URL and hash.

Paths here are relative to flowerbox's top. In a pedal project flowerbox is
the `flowerbox/` submodule, so `tools/bench/scope.py` is
`flowerbox/tools/bench/scope.py` there; `bench/`, `build/` and `.venv/` are
the pedal's own.

## Where to look

| Question | File |
|----------|------|
| Which pin is a knob, switch, LED or jack; power; the analog audio path | [pedal-kit.md](pedal-kit.md) |
| How a toggle reads in firmware; startup settling; what the kit did on the bench | [pedal-kit.md](pedal-kit.md#controls-in-firmware) |
| Seed3 pins, the two USB ports, codec, memory map, clocks, boot, debug header | [seed3.md](seed3.md) |
| `pedal_devkit::Hardware`, the audio callback, the USB Logger pitfall, flash budget | [libdaisy.md](libdaisy.md) |
| Which DaisySP module for which effect; LGPL; measured quirks | [daisysp.md](daisysp.md) |
| Toolchain, setup, flashing over DFU, the Daisy Bootloader | [flashing.md](flashing.md) |
| Driving the pedal from a script over J7; the command convention; USB noise | [remote-control.md](remote-control.md) |
| [AD2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/) setup, capture policy, floors, what `scope.py` reports, frequency response | [bench.md](bench.md) |
| A 1 kHz tone in an amp's FX loop: the cause, how it was found, what to do | [fx-loop-tone.md](fx-loop-tone.md) |
| Running and writing the bench tests (`make test`); what they don't cover | [testing.md](testing.md) |
| Versions, making a release, the Community Garden | [releasing.md](releasing.md) |
| Where sources disagree, and what isn't known | [errata.md](errata.md) |
| Document revisions, URLs, hashes; library commits; how citations are written | [sources.md](sources.md) |
| The README banner picture: style, how to draw one for a pedal | [banners.md](banners.md) |

## Looking up a hardware fact

Never answer a hardware question from memory. The Seed3 differs from the
original Daisy Seed, and details recalled from older Daisy hardware or from
similar STM32 boards are likely to be wrong. In this order:

1. **These docs.** Start with the highest layer that could answer: "which
   pin is footswitch 1" is a kit question ([pedal-kit.md](pedal-kit.md));
   "what else can that pin do" is a Seed3 question ([seed3.md](seed3.md)).
2. **libDaisy's source in `lib/libDaisy`**, for on-module wiring that no
   document covers (no Seed3 schematic is published) and for how the library
   behaves. Grep it. Say "per libDaisy" when you use a fact from it, and
   check whether the code path applies to the Seed3: most of libDaisy has no
   board-version branch, but the audio setup does, and the Seed3 shares the
   original Seed's `default` branch (`src/daisy_seed.cpp:303-316`). Prefer the
   code to its comments ([errata.md](errata.md) E14).
3. **The primary documents**, fetched from the URLs in
   [sources.md](sources.md), when a figure, table or page is needed that
   these docs don't cover. Check the hash.

Where sources disagree: a kit document beats a Seed3 document for how the
kit is wired; Seed3 documents beat libDaisy; libDaisy beats ST's
documents and general Daisy tutorials for how the Seed3 is wired; ST's
reference manual and datasheet decide what the silicon can do. Record any
conflict in [errata.md](errata.md) rather than silently picking one.

**If a fact isn't here or in those sources, say so.** Don't fill the gap
with a guess.

## Citing

Cite the source of every hardware fact used in code or in an answer, using
the short names in [sources.md](sources.md):

```c
// Seed3 DS p. 37: user LED on PC7, lit when high
// libDaisy src/pedal_devkit.cpp:8: sw1 on D7/D8
// Pedal schematic p. 4: output coupled through C42 10 uF
```

## Adding to these docs

These docs are flowerbox's shared record. When a project learns something
that applies to any pedal (a kit behaviour, a DaisySP quirk, a workflow),
add it to the right file here, with its citation or dated observation,
from the pedal's `flowerbox/` submodule (see `CLAUDE.md`, "Changing
flowerbox"). Mark observations with the date, the project and firmware
commit, and whether the user saw it or it was measured. Measurement data
stays in the project that took it; cite it by project and path.
