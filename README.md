<p align="center"><img src="docs/flowerbox.svg" alt="A white flowerbox full of smiling daisies" width="100%"></p>

# flowerbox

The shared base of Daisy Seed3 Pedal dev kit projects. Each pedal is its
own repository with flowerbox as its `flowerbox/` submodule
([NEW-PROJECT.md](NEW-PROJECT.md)): it writes only its effect
(`effect.cpp`) and gets firmware that builds and flashes, a remote-control
port that test scripts can drive, AD2 bench tools, and the hardware
knowledge to go with it ([docs/](docs/README.md)). A pedal moves to a newer
flowerbox with `flowerbox/tools/update.sh`.

flowerbox's own build is the pedal template, a clean passthrough: the
guitar on IN LEFT goes to both outputs, whether the effect is on or
bypassed. It is what checks `core/` on hardware.

## Controls

| Control | Function |
|---------|----------|
| Knobs VR1-VR6 | Read and reported as `vr1`…`vr6` (0..1); unused by the passthrough |
| Toggle SW3 | Effect on (lever away from the USB-C ports) / bypass |
| Toggle SW2 | Local (lever away from the USB-C ports) / remote (towards them) |
| LED1 (red) | Lit while the effect is on |
| Seed3 user LED (on the module) | Remote-control traffic: lit while a command is handled (at least 50 ms) |
| SW1, SW4, SW5, FSW1, FSW2 | Free; a pedal declares them as settings (`core/effect.h`) |
| LED2, expression, MIDI | Free; LED2 through `effect::UpdateUi` |

Connections: guitar into IN LEFT (J2). OUT LEFT (J3) and OUT RIGHT (J5)
carry the same signal. Power the kit from a 9 V centre-negative supply on its
barrel jack. Leave the Seed3's own USB-C unplugged except for flashing,
because a cable there adds hum.

## Remote control

Over USB serial on the **kit's USB-C (J7)**. With SW2 on remote, a script
sets the knobs and SW3; the hardware is ignored until SW2 goes back.

| Command | Effect |
|---------|--------|
| `id` | Project name, firmware revision (`git describe`) and build time |
| `mode` | `mode remote` or `mode local` (SW2) |
| `get` | One `state` line: mode, values in effect, physical readings |
| `set <vr1…vr6> <0..1>` | Set a knob (remote mode only) |
| `set fx on\|off` | Effect on / bypass (remote mode only) |
| `set <setting> <value>` | A pedal's settings (none in the passthrough) |
| `stream <0..100>` | `state` lines at that rate (Hz); 0 stops |
| `cpu`, `cpu reset` | Audio callback time in CPU cycles (last, mean, max, the effect's share) and as a load in %; `reset` restarts the max |
| `help` | The command list |

```sh
.venv/bin/python tools/bench/pedal_remote.py get
```

Details and the convention every project keeps to:
[docs/remote-control.md](docs/remote-control.md).

## Build and flash

```sh
tools/setup.sh     # once: submodules, libDaisy + DaisySP, bench venv
make
make program-dfu   # after BOOT + RESET, on the Seed3's own USB-C
```

The closing `Error 74` is normal. Afterwards press RESET to bring J7 back,
and unplug the Seed3's USB-C. Full steps: [docs/flashing.md](docs/flashing.md).

## Layout

| Path | What |
|------|------|
| `core/effect.h` | The interface a pedal implements: knob names, settings, `Init`, `SetParams`, `Process`, `UpdateUi` |
| `core/main.cpp` | Hardware, audio callback, SW2/SW3 and settings handling, LED1 |
| `core/pedal_state.h` | State shared by the audio callback and the remote commands |
| `core/remote_commands.*` | The remote command set |
| `core/remote_serial.*` | Non-blocking line-based USB CDC on J7 |
| `core/version.cpp` | Build id for `id` |
| `pedal.mk` | Build rules a pedal's `Makefile` includes |
| `Makefile` | flowerbox's own build: `template/` as the "flowerbox" firmware |
| `template/` | A new pedal's files: passthrough `effect.cpp`, `Makefile`, README, `STATUS.md`, `CLAUDE.md` |
| `CHANGES.md` | What a pedal must do after moving to a newer flowerbox |
| `STATUS.md` | The dated log of what was tried on hardware |
| `lib/` | libDaisy v9.0.0 and DaisySP 599511b (git submodules) |
| `docs/` | Hardware and workflow knowledge, with sources |
| `tools/setup.sh`, `tools/new-project.sh`, `tools/update.sh` | Setup; a new pedal; moving a pedal to a newer flowerbox |
| `tools/bench/` | `scope.py` (Analog Discovery 2), `pedal_remote.py` |
| `bench/` | flowerbox's own captures and `MANIFEST.md` |

## To do

- Make the flowerbox base application smaller. The passthrough already uses
  76% of the 128 KB internal flash, almost all of it libDaisy and the ST
  HAL (USB, SPI, MIDI UART, I2C, QSPI linked whether used or not). Start
  from the breakdown and the options in
  [docs/libdaisy.md, "Footprint"](docs/libdaisy.md#footprint).
- Investigate driving the Seed3's BOOT and RESET from the Analog
  Discovery 2's digital I/O, so a script can enter DFU, flash with
  `make program-dfu`, reset into the new program and measure it with
  `tools/bench/scope.py`: the build-flash-measure loop closed with nobody
  pressing buttons ([docs/flashing.md](docs/flashing.md)). To find out:
  where BOOT and RESET can be reached on the Seed3 or the kit, what drives
  them (active level, existing pull-ups and button circuits) and whether the
  AD2's 3.3 V DIO can drive them safely (open-drain or a series resistor?),
  and how a pin held by the AD2 affects normal boot. If it works, add the
  sequence to `tools/bench/` and document it in `docs/bench.md`.
- Find the cause of the tone in an amp's FX loop. Observed by the user on
  2026-12-15 (evening) with verb-garden: a constant high-pitched tone,
  about 1 kHz by ear, the same with the effect on or bypassed. The kit ran
  from an isolated pedal supply with no USB connected. No tone with the kit
  alone in front of the amp, nor with a BOSS pedal in the same loop. No
  other firmware was tried and nothing was measured.
  1. **Identify the root cause.** Unproven hypothesis: the processor's
     bursts of work, one per 48-sample block (1 kHz), reach the audio
     through the ground loop formed by the send and return cables. Tests:
     lift the sleeve of one loop cable (never the amp's mains earth);
     change the block size and listen for the pitch to follow (96 samples:
     500 Hz, 24: 2 kHz); measure the tone's frequency and level.
  2. **See whether our program causes it**, by running the program the
     board shipped with in the same loop. It should still be in QSPI flash,
     but needs a Daisy Bootloader back in internal flash to start
     (`make program-boot`, not tried yet:
     [docs/flashing.md](docs/flashing.md#the-daisy-bootloader-not-used)).
     Don't flash anything during the bootloader's grace period: that
     overwrites QSPI, and there is no backup. Hearing the tone there would
     clear our program. Not hearing it only counts if the factory program
     passes audio from J2 to J3, which is not known. Also try flowerbox's
     passthrough, which loads the processor about 0.5% against
     verb-garden's 43%.
- Investigate building a flowerbox program to run either as now (directly
  from the 128 KB internal flash) or with the Daisy Bootloader installed
  (from SRAM, up to 480 KB, or QSPI, almost 8 MB), chosen at build time.
  libDaisy already has the switch: `APP_TYPE` = `BOOT_NONE` (today),
  `BOOT_SRAM` or `BOOT_QSPI`, each with its own linker script and flash
  address, so the same source should need two builds, not one binary
  ([docs/flashing.md](docs/flashing.md#the-daisy-bootloader-not-used)).
  To find out: whether `core/` and the pedals build and run unchanged each
  way; how to choose the mode in `pedal.mk` without mixing object files
  from both in `build/`; which bootloader variant to install, and whether
  DFU over J7 then replaces BOOT+RESET on the Seed3's own USB-C; what the
  bootloader's startup wait, and running from QSPI, cost. Do the FX loop
  test with the factory program first: flashing a program through the
  bootloader overwrites it in QSPI.

## Status

What was tried on hardware and what happened, dated: [STATUS.md](STATUS.md).
