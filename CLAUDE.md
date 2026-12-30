# Notes for coding agents

Firmware for the Daisy
[Seed3](https://daisy.audio/products/seed3) in the
[Seed3 Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal), built on libDaisy
and DaisySP. These notes apply in **flowerbox** itself and in every **pedal
project** built on it, which has flowerbox as its `flowerbox/` submodule
and imports this file from its own `CLAUDE.md`.

Paths below are relative to flowerbox's top. In a pedal they are under
`flowerbox/` (`flowerbox/docs/`, `flowerbox/tools/bench/scope.py`), while
`bench/`, `build/`, `.venv/` and the `Makefile` are the pedal's own.
Run tools and `make` from the top of the repository you are working in.

## How flowerbox and pedals fit together

| Part | Where | Who owns it |
|------|-------|-------------|
| Hardware, audio callback, remote control | `core/` | flowerbox |
| Interface a pedal implements | `core/effect.h` | flowerbox |
| Build rules | `pedal.mk` | flowerbox |
| Docs, bench tools, setup scripts | `docs/`, `tools/` | flowerbox |
| libDaisy, DaisySP | `lib/` (pinned submodules of flowerbox) | flowerbox |
| Starting files for a pedal (a passthrough) | `template/` | flowerbox |
| The effect: knob names, settings, DSP, LED2 | `effect.cpp` (+ own sources) | the pedal |
| `TARGET`, LGPL flag, extra sources | `Makefile` | the pedal |
| README, `CHANGELOG.md`, `STATUS.md` (the hardware log), `tests/`, `bench/`, `notes/` | | each repository its own |

A pedal pins one flowerbox commit. It never copies or edits flowerbox's
files in its own tree; everything a pedal needs to change is in
`effect.cpp` through `core/effect.h`: the six knob names, settings for SW1,
SW4/SW5, footswitch FSW2 and remote-only test switches (each gets
`set`/`get` over the remote), `Init`, `SetParams`, `Process`, and
`UpdateUi` for LED2. SW3 and footswitch FSW1 switch the effect on and off in
every pedal and belong to `core/`. If a pedal needs something the interface
can't do, extend flowerbox (below) rather than working around it in the pedal.

flowerbox's own `Makefile` builds `template/effect.cpp` on `core/` as the
"flowerbox" firmware: that is what checks `core/` on hardware.

## Hardware facts

- Look them up in `docs/` (start at `docs/README.md`), never from memory: the
  Seed3 is not the original Daisy Seed. Then libDaisy's source in
  `lib/libDaisy`, then the primary documents at the URLs in
  `docs/sources.md`.
- Cite the source of every hardware fact used in code, with the short
  names in `docs/sources.md` (e.g. `// Seed3 DS p. 37`,
  `// libDaisy src/pedal_devkit.cpp:8`).
- If a fact isn't known, say so. Record conflicts and unknowns in
  `docs/errata.md`.
- Check a toggle's or button's physical direction with the person at the
  bench before relying on it.

## Build, flash, measure

- `tools/setup.sh` once (submodules, libraries, bench venv), then `make`.
  The default build runs from SRAM under the Daisy Bootloader. Flash it over
  J7 with no buttons: `pedal_remote.py bootloader`, wait 2 s, `make
  program-dfu` (`docs/flashing.md`).
- `make flash` does those steps and checks the result. `make test` does the
  same and then runs the bench tests (standard setup, SW2 on remote);
  `make test-only` tests what is already on the board. Fixtures, limits and
  what the tests don't cover: `docs/testing.md`.
- `make APP_TYPE=BOOT_NONE` builds for internal flash: BOOT+RESET on the
  **Seed3's own USB-C**, `program-dfu` with the same `APP_TYPE`, then RESET for
  J7. That **replaces the Daisy Bootloader**, so do it only when asked.
- Versions are git tags `vX.Y.Z`; a release is a draft made by GitHub
  Actions, checked at the bench, then published: `docs/releasing.md`. Tag or
  publish only when asked. Never move a pushed tag or commit a `.bin`.
- Watch the memory report `make` prints: SRAM (program, 480 KB) and DTCMRAM
  (variables and stack, 128 KB), or FLASH (128 KB) for `BOOT_NONE`, where the
  passthrough already uses 78% (`docs/libdaisy.md`, "Footprint").
- `lib/libDaisy` and `lib/DaisySP` are pinned submodules. Don't edit them or
  build anything else inside them. Moving to a new commit is a deliberate
  flowerbox change: do it in its own commit, re-check every `path:line`
  cited in `docs/` and in code comments, and rebuild and re-measure.
- Drive the pedal from scripts over the kit's J7 with
  `tools/bench/pedal_remote.py` (SW2 towards the USB-C ports = remote) and
  measure with `tools/bench/scope.py`: `docs/remote-control.md`,
  `docs/bench.md`.
- Run any long job that doesn't use the scope (a soak, a long `monitor`, a
  script that sleeps between steps) under `tools/bench/awake.py -- <command>`,
  or the computer goes to sleep and spoils it. `scope.py` and `make test`
  keep it awake themselves; a "may go to sleep" warning from them needs
  fixing before a long run.
- Nothing in the audio callback may block; commands run in the main loop.

## Amp safety

- **NEVER suggest connecting a pedal to an amp, at any amp volume, until
  what comes out of it has been measured at J3 and is not extremely loud.**
  This covers the front input as well as the FX loop, and every change of
  firmware, setting or remote switch made while an amp is connected.
- Measure the exact state to be played, with no input and at playing level
  (150 mV peak), at the loudest settings the test allows. Compare it with
  bypass. A low master volume or a mute switch is not a safeguard.
- `set match off`, or any switch that bypasses level matching or a limiter,
  is for the bench only: disconnect the amp first. Why:
  `docs/pedal-kit.md`, "Output level into an amp".

## Bench captures

- Every screenshot or instrument file taken while measuring (scope
  screenshots, WaveForms workspaces and exports, logic-analyser captures)
  goes in the `bench/` of the repository whose firmware was measured, named
  `YYYY-MM-DD-HHMM-<what>-<condition>.<ext>`, with a row in
  `bench/MANIFEST.md` giving its context: firmware commit, instrument
  settings, connections, power/USB state, signal, what it shows and how it
  was read. Say what was not recorded rather than guessing.
- Commit the capture and its manifest row together, and link the capture
  from the `STATUS.md` entry it supports.
- Prefer `tools/bench/scope.py`, run from the repository's top
  ([Analog Discovery 2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/)
  via the WaveForms SDK; see `tools/bench/README.md` and
  `docs/bench.md`), to screenshots: it saves the data and writes the
  manifest row itself. Close WaveForms before running it.
- If a capture lands elsewhere (e.g. WaveForms saving `default.dwf3work`
  in the repo root), move it into `bench/` and add its row.

## Records

- Record what was tried on hardware in commit messages and in the
  repository's status log, `STATUS.md` at its top (oldest entry first):
  dated, with the firmware commit, what was tried and what happened. Read it
  before hardware work to see what has been checked; the README's "Status"
  section only points to it. Mark user observations as such, with the date
  and time.
- Record new hardware facts in flowerbox's `docs/` (usually
  `docs/pedal-kit.md`), citing the capture or the dated observation.
- Commits: one logical change each. Subject in the imperative, at most about
  72 characters, naming the specific thing. The body says what changed and
  why, and for hardware work what was tried, on what, and what happened.
  Avoid vague messages ("update", "fix", "wip"). Don't rewrite pushed
  history unless asked.

## Changing flowerbox

Every pedal moves to new flowerbox commits with `tools/update.sh`, so keep
that move painless:

- **Keep `core/effect.h` compatible.** Add, don't change: a new hook gets a
  weak default in `core/` (like `UpdateUi`) so pedals that don't define it
  still build. Keep the remote command convention
  (`docs/remote-control.md`) so the bench tools keep working.
- **Anything a pedal must do after updating** (an interface change, a new
  required step, a changed command) goes in `CHANGES.md`, newest first,
  with what to change. `tools/update.sh` prints the new entries.
- **Check `core/` changes on hardware** with flowerbox's own build (the
  template passthrough): `make test`, plus by hand whatever the change
  touches that the tests can't reach (`docs/testing.md`, "Not covered").
  Record it in flowerbox's `STATUS.md`.
- Keep flowerbox free of any one pedal's specifics. Measurement data stays
  in the repository that took it.

### From inside a pedal

When pedal work turns up something for every pedal (a kit behaviour, a
DaisySP quirk, a fix to `core/` or the tools), change flowerbox in the
pedal's `flowerbox/` submodule:

1. `cd flowerbox && git switch main && git pull --ff-only` (the submodule
   normally sits on a detached commit).
2. Edit, build from the pedal's top (`make`), and commit in `flowerbox/`
   with a message that makes sense in flowerbox. Push it
   (`git push origin main`). If `core/` changed, it also needs the
   hardware check above; say in `STATUS.md` if it was only checked in the
   pedal.
3. In the pedal: `git add flowerbox` and commit "Move to flowerbox
   <commit>: <what>".

Pedal-specific findings (this effect's curves, its `STATUS.md`) stay in the
pedal.
