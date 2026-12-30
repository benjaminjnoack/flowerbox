<p align="center"><img src="docs/flowerbox.svg" alt="A white flowerbox full of smiling daisies" width="100%"></p>

# flowerbox

The shared base of pedal projects for the Daisy
[Seed3](https://daisy.audio/products/seed3) in the
[Seed3 Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal). Each pedal is its
own repository with flowerbox as its `flowerbox/` submodule
([NEW-PROJECT.md](NEW-PROJECT.md)): it writes only its effect
(`effect.cpp`) and gets firmware that builds and flashes, a remote-control
port that test scripts can drive, bench tools for the
[Analog Discovery 2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/)
(AD2), and the hardware
knowledge to go with it ([docs/](docs/README.md)). A pedal moves to a newer
flowerbox with `flowerbox/tools/update.sh`.

flowerbox's own build is the pedal template, a clean passthrough: the
guitar on IN LEFT goes to both outputs, whether the effect is on or
bypassed. It is what checks `core/` on hardware.

## Controls

| Control | Function |
|---------|----------|
| Knobs VR1-VR6 | Read and reported as `vr1`…`vr6` (0..1); unused by the passthrough |
| Footswitch FSW1 | Each press switches the effect on or off |
| Toggle SW3 | Moving it switches the effect on (lever away from the USB-C ports) or to bypass (towards them), whatever FSW1 did before. Its position decides at power-up |
| Toggle SW2 | Local (lever away from the USB-C ports) / remote (towards them) |
| LED1 (red) | Lit while the effect is on |
| Seed3 user LED (on the module) | Remote-control traffic: lit while a command is handled (at least 50 ms) |
| SW1, SW4, SW5, FSW2 | Free; a pedal declares them as settings (`core/effect.h`) |
| LED2, expression, MIDI | Free; LED2 through `effect::UpdateUi` |

Connections: guitar into IN LEFT (J2). OUT LEFT (J3) and OUT RIGHT (J5)
carry the same signal. Power the kit from a 9 V centre-negative supply on its
barrel jack. Leave the Seed3's own USB-C unplugged except for flashing,
because a cable there adds hum.

## Remote control

Over USB serial on the **kit's USB-C (J7)**. With SW2 on remote, a script
sets the knobs and the effect on or off; the hardware is ignored until SW2
goes back.

| Command | Effect |
|---------|--------|
| `id` | Project name, version, build time and flowerbox's version |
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

## Download

[Releases](https://github.com/benjaminjnoack/flowerbox/releases) have the
passthrough as a `.bin` to flash, with the steps. Pedals built on flowerbox
have their own. How versions and releases work:
[docs/releasing.md](docs/releasing.md).

## Build and flash

```sh
tools/setup.sh     # once: submodules, libDaisy + DaisySP, bench venv
make
make flash         # over J7, and check that the new build answers
make test          # the same, then the bench tests
```

No buttons are needed while a flowerbox SRAM build is running. The program
runs from SRAM under the Daisy Bootloader, which has to be installed once
(kits ship with one). Otherwise, press and release RESET, then tap BOOT while
the Seed3's USER LED pulses. `make APP_TYPE=BOOT_NONE` builds for internal
flash instead, which replaces the bootloader. Full steps:
[docs/flashing.md](docs/flashing.md).

## Layout

| Path | What |
|------|------|
| `core/effect.h` | The interface a pedal implements: knob names, settings, `Init`, `SetParams`, `Process`, `UpdateUi` |
| `core/main.cpp` | Hardware, audio callback, SW2, SW3, FSW1 and settings handling, LED1 |
| `core/pedal_state.h` | State shared by the audio callback and the remote commands |
| `core/remote_commands.*` | The remote command set |
| `core/remote_serial.*` | Non-blocking line-based USB CDC on J7 |
| `core/version.cpp` | Build id for `id` |
| `pedal.mk` | Build rules a pedal's `Makefile` includes |
| `Makefile` | flowerbox's own build: `template/` as the "flowerbox" firmware |
| `template/` | A new pedal's files: passthrough `effect.cpp`, `Makefile`, README, `STATUS.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, the release workflow |
| `CHANGELOG.md` | What changed in each version |
| `CHANGES.md` | What a pedal must do after moving to a newer flowerbox |
| `STATUS.md` | The dated log of what was tried on hardware |
| `lib/` | libDaisy v9.0.0 and DaisySP 599511b (git submodules) |
| `docs/` | Hardware and workflow knowledge, with sources |
| `tools/setup.sh`, `tools/new-project.sh`, `tools/update.sh` | Setup; a new pedal; moving a pedal to a newer flowerbox |
| `tools/release.sh`, `.github/workflows/` | Releases ([docs/releasing.md](docs/releasing.md)) |
| `tools/bench/` | `scope.py` (Analog Discovery 2), `pedal_remote.py`, `flash.py`, and the test harness with the tests every pedal shares |
| `tests/` | flowerbox's own bench tests, of the passthrough ([docs/testing.md](docs/testing.md)) |
| `bench/` | flowerbox's own captures and `MANIFEST.md` |

## To do

- Make the flowerbox base application smaller. The passthrough already uses
  76% of the 128 KB internal flash, almost all of it libDaisy and the ST
  HAL (USB, SPI, MIDI UART, I2C, QSPI linked whether used or not). Start
  from the breakdown and the options in
  [docs/libdaisy.md, "Footprint"](docs/libdaisy.md#footprint).
- Try entering the ROM's DFU from software, for internal-flash builds:
  libDaisy's `System::ResetToBootloader(STM)` drives PG3 high and resets,
  which relies on a BOOT0 circuit no Seed3 document shows
  ([docs/seed3.md](docs/seed3.md#buttons-leds-and-boot)). It would also need
  the Seed3's own USB-C connected. SRAM builds already close the
  build-flash-measure loop without buttons (`bootloader` over J7), so this
  only matters for checking internal-flash builds and installing the
  bootloader. Driving BOOT and RESET from the AD2's digital I/O stays a
  fallback, worth it only to recover from a crashed program unattended: it
  needs wiring into undocumented button circuits.

## Status

What was tried on hardware and what happened, dated: [STATUS.md](STATUS.md).

## License

MIT: [LICENSE](LICENSE). The libraries in `lib/` keep their own licenses:
libDaisy and DaisySP are MIT, DaisySP's LGPL part (`DaisySP-LGPL`) is
LGPL-2.1, and libDaisy includes ST and Arm code under their own terms.
