# Bench tools

Host-side scripts for measuring the pedal.

| File | What it does |
|------|--------------|
| [scope.py](scope.py) | Drives the [Analog Discovery 2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/) (AD2) through Digilent's WaveForms SDK (`libdwf.so`, installed with WaveForms 3.25.1): tone in on W1, output on CH1, numbers and plots out. Saves every capture in the project's `bench/` and appends its row to `bench/MANIFEST.md` |
| [pedal_remote.py](pedal_remote.py) | Client for the remote-control port on the [Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal)'s USB-C (J7). Command-line tool and module; `scope.py` uses it automatically when the port is present. Standard library only |
| [flash.py](flash.py) | What `make flash` runs: flash over J7 without buttons and check the result ([docs/flashing.md](../../docs/flashing.md)). Standard library only |
| [pedal_test.py](pedal_test.py), [shared_tests/](shared_tests/) | What `make test` runs: the pytest fixtures for the pedal and the AD2, and the tests that hold for every pedal ([docs/testing.md](../../docs/testing.md)) |
| [awake.py](awake.py) | Keeps the computer from going to sleep during a measurement. `scope.py` and the tests use it themselves; for other long jobs, see [below](#awakepy) |
| [requirements.txt](requirements.txt) | Pinned numpy, matplotlib, pytest and jeepney (and their dependencies) for `scope.py`, the tests and `awake.py` |

The method these implement (standard connections, the capture policy, what
the numbers mean, the multitone response, measurement floors) is in
[docs/bench.md](../../docs/bench.md). The remote-control command convention
is in [docs/remote-control.md](../../docs/remote-control.md).

## Setup

Run from the project's top directory (in a pedal, the paths below start
with `flowerbox/`). `tools/setup.sh` makes the venv; by hand:

```sh
python3 -m venv .venv
.venv/bin/pip install -r tools/bench/requirements.txt
```

`scope.py` writes into `bench/` at the top of the git repository that
contains the **current directory**, or into `--bench-dir`. **Close WaveForms
first:** only one program can hold the AD2, and the script says so if it
can't open it.

## scope.py modes

```sh
S=tools/bench
# one capture: 1 kHz, 150 mV peak into J2; CSV + PNG + manifest row
.venv/bin/python $S/scope.py capture --label j3-fx-on \
    --note "SW3 on; knobs at noon"

# live readout while turning a knob; Ctrl-C saves a metrics log
.venv/bin/python $S/scope.py watch --note "sweeping VR3 min to max"

# stepped-sine frequency response, 30 Hz-15 kHz
.venv/bin/python $S/scope.py sweep --note "SW3 on; VR6 noon"

# noise and offset only, W1 off
.venv/bin/python $S/scope.py capture --no-gen --label j3-noise

# needs the remote-control port, SW2 on remote:
# step one parameter, capture at each value (one CSV row per value)
.venv/bin/python $S/scope.py param --param vr3 --values 0:1:11 \
    --set "fx=on" --label j3-param-vr3
# multitone frequency response relative to bypass, stepping a parameter
.venv/bin/python $S/scope.py response --param vr6 --values 0:1:6 \
    --label j3-response-vr6
```

Common options: `--no-save` prints without saving. `--amp` sets W1 in volts
peak (0.15 is normal playing; 0.5-0.7 a hard attack). `--range 50` if the
output exceeds ±2.5 V; the script warns when it does. `--ch2-ref` with CH2
on the input gives gain and phase against CH2 instead of the W1 setting.
`--setup "..."` when the connections differ from the standard setup,
`--note "..."` for knob and switch positions. `--set "name=value ..."` sets
controls over J7 first (names are the firmware's: `effect.cpp`'s knob names
and `fx`). `--no-pedal` ignores the port. `param` and `response` restore
the parameter afterwards unless `--keep`; `--step-settle` waits after each
change.

`response` sends `set fx off` for its reference and `set fx on` for the
curves, so the firmware must implement `fx` (flowerbox does). It also sends
`set match off` while measuring (`--match` keeps it on); flowerbox has no
`match`, so the script warns and carries on. A project with a level
follower should add `match` (docs/bench.md, "Frequency response").

## pedal_remote.py

```sh
.venv/bin/python tools/bench/pedal_remote.py id
.venv/bin/python tools/bench/pedal_remote.py mode   # remote needs SW2 flipped
.venv/bin/python tools/bench/pedal_remote.py get
.venv/bin/python tools/bench/pedal_remote.py set vr1 0.7
.venv/bin/python tools/bench/pedal_remote.py help
.venv/bin/python tools/bench/pedal_remote.py monitor --hz 10
```

It finds the port as
`/dev/serial/by-id/usb-Electrosmith_Daisy_Seed_External*-if00` (libDaisy's
`FS_EXTERNAL` CDC on J7, [docs/pedal-kit.md](../../docs/pedal-kit.md)). The
port opens in raw mode with echo off, because an echo would send the
pedal's replies back to it as commands.

## awake.py

```sh
.venv/bin/python tools/bench/awake.py -- <command> [arguments]
```

Runs the command and keeps the computer from going to sleep on its own
until it ends. Any script that opens the AD2 through `scope.py`, and
`make test`, already does this. The screen stays on and unlocked meanwhile;
suspending by hand or closing the lid still puts the computer to sleep. If
the desktop has no such service, it prints a warning and runs the command
anyway.
