# Starting a new pedal from flowerbox

What an agent does when the user says something like "I want to create a
reverb pedal". Each step ends with something the user can check.

## 1. Name it

Propose a short name, `Pedal-<Effect>` by convention (e.g. `Pedal-Reverb`):
letters, digits and `-` only. It becomes the directory, the git repository,
the build's `TARGET` and what the pedal reports to `id`. Confirm it with the
user.

## 2. Create it

From flowerbox, with everything committed (and pushed, if the pedal will be
cloned anywhere else):

```sh
tools/new-project.sh Pedal-Reverb      # makes ../Pedal-Reverb
```

The script:

- makes `../<Name>` a new git repository with the files of `template/`: a
  `Makefile` (`TARGET = <Name>`, includes `flowerbox/pedal.mk`), the
  passthrough `effect.cpp`, a README, a `CHANGELOG.md`, a `LICENSE` (MIT), the
  GitHub release workflow, a `CLAUDE.md` that imports flowerbox's, starting `tests/`, `.gitignore` and an empty `bench/MANIFEST.md`;
- adds this flowerbox, at its current commit, as the submodule
  `flowerbox/` (URL: flowerbox's origin, over https), and commits;
- runs `flowerbox/tools/setup.sh` (libDaisy and DaisySP from GitHub,
  library build, bench venv) and `make`.

Then create the pedal's GitHub repository, add it as `origin` and push.
Work in the new directory: from here on its `CLAUDE.md` applies, and
flowerbox's paths are under `flowerbox/`.

## 3. Check the passthrough on hardware

Before changing anything, flash the untouched pedal
([docs/flashing.md](docs/flashing.md)) and check:

- `.venv/bin/python flowerbox/tools/bench/pedal_remote.py id` reports
  `id <Name> <rev> built …`;
- on the bench, `make test` flashes it and passes
  ([docs/testing.md](docs/testing.md));
- the guitar sounds the same with the effect on and off; SW3 and FSW1 both
  switch it, and LED1 follows.

This proves the toolchain, the flashing and the
[Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal) before any DSP is in
the way. Start the status log, `STATUS.md`, with the result.

## 4. Write the effect

Everything happens in `effect.cpp`, against `flowerbox/core/effect.h`.

- **Design the controls first:** what each of VR1-VR6 does and its range,
  and what SW1, the tactile buttons, footswitch FSW2 and LED2 do, if
  anything. Agree it with the user. Put the table in the README "Controls".
- Rename the knobs in `kKnobNames` (short, lower case; they are the
  remote-control names), add the DSP objects, and fill in `Init`,
  `SetParams` and `Process`. Pick modules from
  [docs/daisysp.md](docs/daisysp.md) and read its quirks. Set
  `USE_DAISYSP_LGPL = 1` in the Makefile for an LGPL module.
- FSW1 and SW3 switch the effect on and off in every pedal, in `core/`.
- SW1, SW4/SW5 and FSW2 become **settings**: entries in
  `kSettings` with a name, a source and named values. The effect reads them
  in `Params::setting`, and the remote gets `set <name> <value>` and
  `<name>=` in `get` for free. Remote-only test switches (`match`) are
  settings with `Source::kRemote`. Check the lever direction of SW1 with
  the user. LED2 goes in `UpdateUi`.
- Map knobs to useful ranges: frequencies and gains are usually logarithmic
  or linear in dB. Effects that add gain want level matching
  ([docs/daisysp.md](docs/daisysp.md), Balance) and then a `match` test
  setting ([docs/remote-control.md](docs/remote-control.md)).
- Big buffers (reverb, long delay, looper) go in SDRAM
  ([docs/seed3.md](docs/seed3.md#memory)). Watch the memory budget:
  a default build has 128 KB for variables and stack
  ([docs/libdaisy.md](docs/libdaisy.md#footprint)).
- If the effect needs something `core/effect.h` can't express, extend
  flowerbox (`CLAUDE.md`, "Changing flowerbox") instead of working around
  it.
- Update `tests/` along with the effect: the baseline when a knob or
  setting changes, and a test for each thing the effect promises
  ([docs/testing.md](docs/testing.md)). Set limits once it is measured (5).
- Build, commit, flash, and have the user play it. Record what they say in
  `STATUS.md` and the commit message.

## 5. Measure

With the
[Analog Discovery 2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/)
(AD2) in the standard setup ([docs/bench.md](docs/bench.md)), SW2 on
remote and J7 connected:

```sh
S=flowerbox/tools/bench
.venv/bin/python $S/scope.py capture --label j3-bypass --set "fx=off"
.venv/bin/python $S/scope.py capture --label j3-fx-on --set "fx=on"
.venv/bin/python $S/scope.py param --param <knob> --values 0:1:11 --set "fx=on" --label j3-param-<knob>
.venv/bin/python $S/scope.py response --param <knob> --values 0:1:6 --label j3-response-<knob>
```

Commit the captures with their manifest rows and link them from `STATUS.md`.

## 6. Release it

When the user is happy with it, `1.0.0`:
[docs/releasing.md](docs/releasing.md).

## 7. Bring general findings back, take updates in

Anything that would help the next pedal (a kit behaviour, a DaisySP quirk,
a tool fix) goes into flowerbox from the pedal's `flowerbox/` submodule, as
`CLAUDE.md` "Changing flowerbox" describes. To take in flowerbox changes:
`flowerbox/tools/update.sh`, then follow any `CHANGES.md` entries it prints
and check the pedal on hardware.
