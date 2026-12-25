# Changes a pedal must follow

Newest first. Each entry: the flowerbox commit (or the date, until it has
one), what changed, and what a pedal does about it. `tools/update.sh`
prints entries that arrive with an update. Changes that need nothing from
a pedal aren't listed: see `git log`.

- 2026-12-25: **Pedals can run under the Daisy Bootloader (optional).**
  Nothing to do to stay as you are: `APP_TYPE` defaults to `BOOT_NONE`. To
  use it, add `APP_TYPE = BOOT_SRAM` to the pedal's `Makefile` before the
  `include` and follow `docs/flashing.md` "The Daisy Bootloader". Two things
  changed for everyone: the `id` reply ends with `app=flash|sram|qspi`, and
  `make program-boot` installs the bootloader variant that uses J7.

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
