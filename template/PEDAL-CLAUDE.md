# Notes for coding agents

This is a pedal project for the Daisy
[Seed3](https://daisy.audio/products/seed3) in the
[Seed3 Pedal dev kit](https://daisy.audio/products/seed3-development-kit-pedal), built on
**flowerbox**, which is the `flowerbox/` submodule pinned at one commit.
flowerbox's notes apply here; read them first:

@flowerbox/CLAUDE.md

## This pedal

- The effect is `effect.cpp` (and any sources added in the `Makefile`): the
  knob names, the settings, `Init`, `SetParams`, `Process` and `UpdateUi`,
  against `flowerbox/core/effect.h`. The `Makefile` sets `TARGET` and
  flags and includes `flowerbox/pedal.mk`.
- `README.md` (with its "Controls"), `STATUS.md` (the dated log of what was
  tried on hardware), `bench/` and `notes/` are this pedal's own record.
- `tests/` holds this pedal's bench tests. Keep them in step with the
  effect, and run `make test` after changing it or updating flowerbox
  (`flowerbox/docs/testing.md`).
- Never change files under `flowerbox/` as part of pedal work. A change
  that every pedal needs goes into flowerbox as flowerbox's notes describe
  ("From inside a pedal").
- Updating flowerbox: `flowerbox/tools/update.sh` (fetches, moves the pin,
  rebuilds, commits "Move to flowerbox …" with its log). Follow any
  `CHANGES.md` entries it prints, then flash and check the pedal.
