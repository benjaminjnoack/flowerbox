# Changes a pedal must follow

Newest first. Each entry: the flowerbox commit (or the date, until it has
one), what changed, and what a pedal does about it. `tools/update.sh`
prints entries that arrive with an update. Changes that need nothing from
a pedal aren't listed: see [CHANGELOG.md](CHANGELOG.md) and `git log`.

- 2026-12-30 (v0.2.0): **FSW1 switches the effect on and off**, besides SW3, in every
  pedal. A pedal that has a setting on FSW1, such as tap tempo, moves it to
  FSW2: change `Source::kFsw1` to `Source::kFsw2` in `effect.cpp`. The old name
  still builds, with a warning, and already reads FSW2. In every pedal, add
  FSW1 to the controls in the README and the garden text, and take SW3's new
  wording from `flowerbox/template/README.md`.

- 2026-12-28 (v0.2.0): **The bench tools keep the computer awake** while they run
  (`tools/bench/awake.py`). After updating, run `flowerbox/tools/setup.sh`
  once to install jeepney; until then they warn and work as before. Run
  other long jobs under `flowerbox/tools/bench/awake.py -- <command>`.

- 2026-12-27 (v0.1.0): **Versions and releases** (`docs/releasing.md`). To
  release a pedal made before this, copy
  `flowerbox/template/.github/workflows/release.yml` to the same path in the
  pedal and `flowerbox/template/CHANGELOG.md` to its top. The `id` reply now
  ends with `flowerbox=<version>`. Also change flowerbox's URL in the
  pedal's `.gitmodules` to
  `https://github.com/benjaminjnoack/flowerbox.git` if it is
  `git@github.com:…`: with that, only people with an SSH key on GitHub can
  clone the pedal. Then run `git submodule sync flowerbox`, and to keep
  pushing over SSH, `git -C flowerbox remote set-url --push origin
  git@github.com:benjaminjnoack/flowerbox.git`.

- 2026-12-25: **Bench tests: `make test`** (and `make flash`,
  `make test-only`; `docs/testing.md`). After updating, run
  `flowerbox/tools/setup.sh` once to install pytest. The tests every pedal
  shares then work as they are. For the pedal's own, copy
  `flowerbox/template/tests/` to `tests/`, put its knobs and settings in
  `tests/conftest.py`, and replace the passthrough test. If the pedal's
  `Makefile` defines `flash`, `test` or `test-only` itself, rename those
  targets.

- 2026-12-25: **The default build now runs from SRAM under the Daisy
  Bootloader** (`APP_TYPE` defaults to `BOOT_SRAM`; it was internal flash).
  Before updating, check that the pedal's variables fit in 128 KB together
  with the stack. If the link fails with "region `DTCMRAM' overflowed", or
  the pedal should stay in internal flash, add `APP_TYPE = BOOT_NONE` to its
  `Makefile` above the `include` (it can go in before the update).
  Moving long buffers to SDRAM also works (verb-garden did;
  `docs/seed3.md`, "SDRAM"). Otherwise install the bootloader once if the
  board has lost it (`make program-boot`), then flash over J7
  (`docs/flashing.md`). The program is now `build/sram/<TARGET>.bin`; an old
  `build/<TARGET>.bin` is stale. The `id` reply ends with
  `app=flash|sram|qspi`, and `make program-boot` installs the bootloader
  variant that uses J7.

- 2026-12-18: **The status log moved out of the README into `STATUS.md`.**
  flowerbox's notes now say hardware results go in `STATUS.md` at the
  pedal's top, and new pedals get one from `template/`. A pedal made before
  this moves the entries under its README's "## Status" into a new
  `STATUS.md` (see `template/STATUS.md` for its head), leaves a one-line
  pointer in their place, and changes the `README.md` line in its
  `CLAUDE.md` to match `template/PEDAL-CLAUDE.md`.

- 2026-12-14: **flowerbox became a submodule.** Pedals are no longer
  clones of flowerbox: a pedal is its own repository with `effect.cpp`, a
  `Makefile` that includes `flowerbox/pedal.mk`, its README and `bench/`,
  and flowerbox as the submodule `flowerbox/`. `core/effect.h` gained
  settings (`kSettings`, `Params::setting`) for SW1, SW4/SW5, the
  footswitches and remote-only test switches, and the optional `UpdateUi`
  hook. A pedal made before this starts again from `tools/new-project.sh`
  and moves its `effect.cpp`, README, `bench/` and notes across; settings it
  added to `main.cpp`, `pedal_state.h` and `remote_commands.cpp` become
  `kSettings` entries, LED code goes in `UpdateUi`.
