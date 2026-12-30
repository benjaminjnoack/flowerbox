# @NAME@

An effect for the Daisy
[Seed3](https://daisy.audio/products/seed3) in the
[Seed3 Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal) on flowerbox, started from flowerbox
@FLOWERBOX_REV@ on @DATE@. What it does: (to be written).

## Controls

| Control | Function |
|---------|----------|
| Knobs VR1-VR6 | (to be designed; remote names in `effect.cpp`) |
| Footswitch FSW1 | Each press switches the effect on or off |
| Toggle SW3 | Moving it switches the effect on (lever away from the USB-C ports) or to bypass (towards them), whatever FSW1 did before. Its position decides at power-up |
| Toggle SW2 | Local (lever away from the USB-C ports) / remote (towards them) |
| LED1 (red) | Lit while the effect is on |
| Seed3 user LED (on the module) | Remote-control traffic |

Connections: guitar into IN LEFT (J2); OUT LEFT (J3) and OUT RIGHT (J5).
9 V centre-negative supply on the barrel jack. Seed3's own USB-C for
flashing only.

## Remote control

Over USB serial on the kit's J7, SW2 on remote. Commands: `id`, `mode`,
`get`, `set <knob> <0..1>`, `set fx on|off`, `stream <hz>`, `help`
([flowerbox/docs/remote-control.md](flowerbox/docs/remote-control.md)).

```sh
.venv/bin/python flowerbox/tools/bench/pedal_remote.py get
```

## Versions

[CHANGELOG.md](CHANGELOG.md). How to make a release:
[flowerbox/docs/releasing.md](flowerbox/docs/releasing.md).

## Build and flash

```sh
git clone --recurse-submodules <this repository>   # or, in a clone:
flowerbox/tools/setup.sh   # once: submodules, libDaisy + DaisySP, bench venv
make
make flash                 # over J7, no buttons
make test                  # the same, then the bench tests
```

The pedal runs from SRAM under the Daisy Bootloader. If `make flash` can't
reach it (another firmware, or a crash), press and release RESET, tap BOOT
while the Seed3's USER LED pulses, and run it again. `make test` needs the
bench setup in [flowerbox/docs/testing.md](flowerbox/docs/testing.md).

See [flowerbox/docs/flashing.md](flowerbox/docs/flashing.md). To move to a
newer flowerbox: `flowerbox/tools/update.sh`.

## Status

What was tried on hardware and what happened, dated: [STATUS.md](STATUS.md).

## License

MIT: [LICENSE](LICENSE). [flowerbox](https://github.com/benjaminjnoack/flowerbox/blob/main/LICENSE) is MIT too. The
libraries it brings keep their own licenses: libDaisy and DaisySP are MIT,
and libDaisy includes ST and Arm code under their own terms.
Modules from DaisySP-LGPL, if the effect uses any, are LGPL-2.1.
