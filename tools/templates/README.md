# @NAME@

A Daisy Seed3 Pedal dev kit effect, started from flowerbox @FLOWERBOX_REV@
on @DATE@. What it does: (to be written).

## Controls

| Control | Function |
|---------|----------|
| Knobs VR1-VR6 | (to be designed; remote names in `effect.cpp`) |
| Toggle SW3 | Effect on (lever away from the USB-C ports) / bypass |
| Toggle SW2 | Local (lever away from the USB-C ports) / remote (towards them) |
| LED1 (red) | Lit while the effect is on |
| Seed3 user LED (on the module) | Remote-control traffic |

Connections: guitar into IN LEFT (J2); OUT LEFT (J3) and OUT RIGHT (J5).
9 V centre-negative supply on the barrel jack. Seed3's own USB-C for
flashing only.

## Remote control

Over USB serial on the kit's J7, SW2 on remote. Commands: `id`, `mode`,
`get`, `set <knob> <0..1>`, `set fx on|off`, `stream <hz>`, `help`
([docs/remote-control.md](docs/remote-control.md)).

## Build and flash

```sh
tools/setup.sh     # once
make
make program-dfu   # after BOOT + RESET, on the Seed3's own USB-C; then RESET
```

See [docs/flashing.md](docs/flashing.md).

## Status

- @DATE@: started from flowerbox @FLOWERBOX_REV@ (passthrough).
