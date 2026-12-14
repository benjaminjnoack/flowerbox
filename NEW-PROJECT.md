# Starting a new pedal from flowerbox

What an agent does when the user says something like "I want to create a
reverb pedal". Each step ends with something the user can check.

## 1. Name it

Propose a short name, `Pedal-<Effect>` by convention (e.g. `Pedal-Reverb`):
letters, digits and `-` only. It becomes the directory, the git repository,
the build's `TARGET` and what the pedal reports to `id`. Confirm it with the
user.

## 2. Clone

From flowerbox:

```sh
tools/new-project.sh Pedal-Reverb      # makes ../Pedal-Reverb
```

The script:

- clones flowerbox into `../<Name>` with flowerbox as the `flowerbox` remote;
- sets `TARGET`, writes a fresh README and an empty `bench/MANIFEST.md`, and
  commits;
- runs `tools/setup.sh` (submodules from GitHub, library build, bench venv)
  and `make`.

Uncommitted flowerbox changes are not carried over: commit them first. Then
work in the new directory: from here on its `CLAUDE.md` applies.

## 3. Check the passthrough on hardware

Before changing anything, flash the untouched clone
([docs/flashing.md](docs/flashing.md)) and check:

- `.venv/bin/python tools/bench/pedal_remote.py id` reports
  `id <Name> <rev> built …`;
- the guitar sounds the same with SW3 on and off; LED1 follows SW3.

This proves the toolchain, the flashing and the kit before any DSP is in
the way. Start the README "Status" log with the result.

## 4. Write the effect

- **Design the controls first:** what each of VR1-VR6 does and its range,
  and what SW1, the footswitches and LED2 do, if anything. Agree it with the
  user. Put the table in the README "Controls".
- In `effect.cpp`: rename the knobs in `kKnobNames` (short, lower case; they
  are the remote-control names), add the DSP objects, and fill in `Init`,
  `SetParams` and `Process`. Pick modules from [docs/daisysp.md](docs/daisysp.md)
  and read its quirks. Set `USE_DAISYSP_LGPL = 1` in the Makefile for an
  LGPL module.
- Map knobs to useful ranges: frequencies and gains are usually logarithmic
  or linear in dB. Effects that add gain want level matching
  ([docs/daisysp.md](docs/daisysp.md), Balance) and then a `set match`
  test switch ([docs/remote-control.md](docs/remote-control.md)).
- Using SW1, a footswitch or LED2: read them in `main.cpp`'s audio callback.
  For anything a script should set, add it to the remote commands as
  `docs/remote-control.md` describes.
- Big buffers (reverb, long delay, looper) go in SDRAM
  ([docs/seed3.md](docs/seed3.md#memory)). Watch the flash budget
  ([docs/libdaisy.md](docs/libdaisy.md#footprint)).
- Build, commit, flash, and have the user play it. Record what they say in
  Status and the commit message.

## 5. Measure

With the AD2 in the standard setup ([docs/bench.md](docs/bench.md)), SW2 on
remote and J7 connected:

```sh
S=tools/bench
.venv/bin/python $S/scope.py capture --label j3-bypass --set "fx=off"
.venv/bin/python $S/scope.py capture --label j3-fx-on --set "fx=on"
.venv/bin/python $S/scope.py param --param <knob> --values 0:1:11 --set "fx=on" --label j3-param-<knob>
.venv/bin/python $S/scope.py response --param <knob> --values 0:1:6 --label j3-response-<knob>
```

Commit the captures with their manifest rows and link them from Status.

## 6. Bring general findings back

Anything that would help the next pedal (a kit behaviour, a DaisySP quirk,
a tool fix) goes back to flowerbox as `CLAUDE.md` "Sharing with flowerbox"
describes.
