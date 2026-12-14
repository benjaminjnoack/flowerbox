# Notes for coding agents

Firmware for the Daisy Seed3 in the Seed3 Pedal dev kit, built on libDaisy
and DaisySP. This repository is either **flowerbox**, the starter that pedal
projects are cloned from, or **a project cloned from it** (it then has a
git remote named `flowerbox`: `git remote -v`). Everything needed is in this
repository; nothing outside it is required apart from the host tools in
`docs/flashing.md`.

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
  Flash with `make program-dfu` after BOOT+RESET on the **Seed3's own
  USB-C**, then press RESET for J7: `docs/flashing.md`.
- Watch the FLASH line `make` prints: the limit is 128 KB and the passthrough
  already uses 76% (`docs/libdaisy.md`, "Footprint").
- `lib/libDaisy` and `lib/DaisySP` are pinned submodules. Don't edit them or
  build anything else inside them. Moving to a new commit is a deliberate
  change: do it in its own commit, re-check every `path:line` cited in
  `docs/` and in code comments, and rebuild and re-measure.
- Drive the pedal from scripts over the kit's J7 with
  `tools/bench/pedal_remote.py` (SW2 towards the USB-C ports = remote) and
  measure with `tools/bench/scope.py`: `docs/remote-control.md`,
  `docs/bench.md`. Keep to the command convention in
  `docs/remote-control.md` when adding parameters, so the tools keep
  working.
- The effect lives in `effect.cpp` (knob names, `Init`, `SetParams`,
  `Process`). `main.cpp` reads the controls and runs the audio callback;
  `remote_commands.cpp` handles the remote commands. Nothing in the audio
  callback may block; commands run in the main loop.

## Bench captures

- Every screenshot or instrument file taken while measuring this pedal
  (scope screenshots, WaveForms workspaces and exports, logic-analyser
  captures) goes in `bench/`, named `YYYY-MM-DD-HHMM-<what>-<condition>.<ext>`,
  with a row in `bench/MANIFEST.md` giving its context: firmware commit,
  instrument settings, connections, power/USB state, signal, what it shows
  and how it was read. Say what was not recorded rather than guessing.
- Commit the capture and its manifest row together, and link the capture
  from the README "Status" entry it supports.
- Prefer `tools/bench/scope.py`, run from this directory (Analog Discovery 2
  via the WaveForms SDK; see `tools/bench/README.md` and `docs/bench.md`),
  to screenshots: it saves the data and writes the manifest row itself.
  Close WaveForms before running it.
- If a capture lands elsewhere (e.g. WaveForms saving `default.dwf3work`
  in the repo root), move it into `bench/` and add its row.

## Records

- Record what was tried on hardware in commit messages and in the README
  "Status" log: dated, with the firmware commit, what was tried and what
  happened. Mark user observations as such, with the date and time.
- Record new hardware facts in `docs/` (usually `docs/pedal-kit.md`),
  citing the capture or the dated observation.
- Commits: one logical change each. Subject in the imperative, at most about
  72 characters, naming the specific thing. The body says what changed and
  why, and for hardware work what was tried, on what, and what happened.
  Avoid vague messages ("update", "fix", "wip"). Don't rewrite pushed
  history unless asked.

## Sharing with flowerbox

flowerbox is the shared record for every pedal project. These files belong
to it: `docs/`, `tools/`, `remote_serial.*`, `remote_commands.*` (apart from
a project's own parameters), `pedal_state.h` (likewise), `CLAUDE.md`,
`NEW-PROJECT.md`. A project owns `effect.*`, `main.cpp`, `Makefile`'s
`TARGET` and flags, `README.md` and `bench/`.

In a cloned project, when you learn something that applies to every pedal
(a kit behaviour, a DaisySP quirk, a fix to the tools or to
`remote_serial`):

1. Commit it in the project **on its own**, touching only flowerbox's files,
   with a message that makes sense in flowerbox.
2. Bring it into flowerbox (`../flowerbox` unless `git remote -v` says
   otherwise):
   `git -C ../flowerbox fetch "$PWD" HEAD && git -C ../flowerbox cherry-pick <commit>`.
   Resolve any conflict there and say what was brought back.
3. Other projects pick it up with `git fetch flowerbox && git merge flowerbox/main`.

Project-specific findings (this effect's curves, its Status log) stay in
the project.
