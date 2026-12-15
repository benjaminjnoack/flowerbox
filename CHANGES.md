# Changes a pedal must follow

Newest first. Each entry: the flowerbox commit (or the date, until it has
one), what changed, and what a pedal does about it. `tools/update.sh`
prints entries that arrive with an update. Changes that need nothing from
a pedal aren't listed: see `git log`.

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
