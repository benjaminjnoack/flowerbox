# Changelog

What changed in each flowerbox version, newest first, in the format of
[Keep a Changelog](https://keepachangelog.com/). Versions:
[docs/releasing.md](docs/releasing.md). What a pedal must do after moving to
a newer flowerbox is in [CHANGES.md](CHANGES.md).

## [0.2.0] - 2026-12-30

### Changed

- Footswitch FSW1 switches the effect on and off, as well as SW3. Moving SW3
  still sets it to the lever's position, and that position decides at power-up.
  FSW1 is no longer free for a pedal's own settings; FSW2 is.

### Added

- The computer no longer goes to sleep during bench tests and `scope.py`
  measurements. `tools/bench/awake.py -- <command>` does the same for any
  other long job.

### Fixed

- `tools/update.sh vX.Y.Z` named the tag's own object in its commit message
  instead of the version, and didn't notice when a pedal was already there.

## [0.1.0] - 2026-12-27

The first numbered version. The firmware is a clean passthrough, for trying
the Seed3 Pedal dev kit and for checking flowerbox itself: the output is the
input, with the effect on or off.

### Added

- The base for pedal programs: controls, audio callback and settings behind
  one interface, `core/effect.h`, with pinned libDaisy v9.0.0 and DaisySP.
- Remote control over the kit's USB-C port (J7): `id`, `get`, `set`,
  `stream`, `cpu`, `bootloader`.
- Optional spreading of the effect's work over the audio block, against a
  1 kHz tone in an amp's FX loop.
- Flashing without buttons (`make flash`), bench tests (`make test`) and the
  measuring tools and hardware docs behind them.
- Versions and releases: `id` reports the project's version and flowerbox's,
  and `make release` drafts a GitHub release with a `.bin` to flash.
