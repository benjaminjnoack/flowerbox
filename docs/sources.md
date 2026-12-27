# Sources and provenance

flowerbox's docs are summaries and short extracts. The documents they come
from are **not** stored here: fetch them from the URLs below when you need
a figure, a table or a page the docs don't cover. The SHA-256 lets you check
that what you downloaded is the revision cited (`sha256sum <file>`). If a
download no longer matches, the publisher has changed the document: compare
before relying on a citation to it.

## How citations are written

| Written as | Means |
|------------|-------|
| `Seed3 DS p. 37` | A primary document by its short name (tables below) and page |
| `libDaisy src/pedal_devkit.cpp:7` | A line in `lib/libDaisy` at the submodule commit (08087203) |
| `DaisySP Source/Effects/overdrive.cpp:12-16` | A line in `lib/DaisySP` at 599511b (`DaisySP-LGPL/...` is the LGPL submodule) |
| `DaisyExamples seed/DSP/tone/tone.cpp:22` | Daisy's example collection at 728e93d (not in this repository; <https://github.com/daisyaudio/DaisyExamples/tree/728e93d2fa213df4e2b74160fa02f0f146fede87>) |
| "observed on flowerbox 37a28ca, 2026-12-13" | A dated observation on the bench, with the project and firmware commit it was made with. "user" means the person at the bench reported it. A date up to 2026-12-13 without a commit: made while bringing up the kit, before flowerbox's history begins; that firmware and its captures are not in this repository |

libDaisy is firmware, not a schematic. Where it shows how the Seed3 is
wired (no Seed3 schematic is published), the docs say "per libDaisy". A
Seed3 or kit document that states the wiring outranks libDaisy; libDaisy
outranks ST's documents and general Daisy tutorials for how the Seed3 is
wired. Conflicts are in [errata.md](errata.md).

## Seed3 module

Publisher: Daisy (Qu-Bit Electronix, Inc. DBA Daisy, Seed3 DS p. 3).

| Short name | Document | Revision | URL | Retrieved | SHA-256 |
|------------|----------|----------|-----|-----------|---------|
| Seed3 DS | Daisy Seed3 Sound Computer – Datasheet | v2.1.0 (28/Aug/2026) | <https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed3/Daisy_Seed3_datasheet.pdf> (from <https://docs.daisy.audio/hardware/Seed3/>) | 2026-12-06 | c4c13c15713f8c32432917afb79a75c09c0d4f69d9cb48ee02cadcfb82fb2ede |
| Seed3 pinout CSV | Seed3 pinout (CSV, same columns as Seed3 DS Table 2) | not stated | <https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed3/Seed3_pinout.csv> | 2026-12-06 | 5cc072ec99f4120a933112e6968d1d73ae3e39481d5e7ff10008ac82f2b82075 |
| Daisy docs: Seed3 | Seed3 hardware page | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/hardware/Seed3/> | 2026-12-06 | 50f31c7394d9889ef7df7f130e71cb144b00c76b82a7ce9c0a139099c398a968 (HTML snapshot) |
| Daisy docs: bootloader | "Daisy Bootloader" tutorial | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/tutorials/_a7_Getting-Started-Daisy-Bootloader/> | 2026-12-06 | d9907f107570a8dc70e30ac5a5ffe3fe16091289cd674a07c5a41aa19d8b486e (HTML snapshot) |
| DaisyBootloader | Source of the Daisy Bootloader (v6.4) | commit 8b279a8 (2026-06-10) | <https://github.com/daisyaudio/DaisyBootloader> | 2026-12-25 | git commit 8b279a8e25922b786c24a6cbd1d499cdc1e76934; its `dist/` binaries are identical to those in libDaisy's `core/` |
| Daisy docs: getting started | "Getting Started" (C++ dev environment) | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/tutorials/cpp-dev-env/> | 2026-12-06 | e9688eea31f9fc74e6c6edcbc379375ac774a29e31f7588b2018fb9668505536 (HTML snapshot) |
| Daisy docs: Linux toolchain | "Linux Toolchain Install" | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/tutorials/toolchain-linux/> | 2026-12-06 | de4226a6f7aa0bead469c05c277a86d79b6dae93c0fec97ceb8f79e748cd3178 (HTML snapshot) |
| Daisy docs: SDRAM | "External SDRAM" tutorial | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/tutorials/_a6_Getting-Started-External-SDRAM/> | 2026-12-06 | 890a1d3b5b76ebab1eec2516d87e9a632fbe62b621cc7cf7f45a81573e6676b1 (HTML snapshot) |
| TAC5242 DS | TI TAC5242 hardware-control stereo audio codec datasheet (the Seed3's codec) | SLASF27A Rev. A (Dec 2023, revised Nov 2024) | <https://www.ti.com/lit/ds/symlink/tac5242.pdf> | 2026-12-12 | 0e83ec67ecfcea851450bbb6cd5dab417dd031f7af0a9daa7f3778241e833d3a |

HTML snapshot hashes identify the copy that was read; the live pages will
not match byte for byte.

## Seed3 Pedal dev kit

Publisher: Daisy. Product page: <https://daisy.audio/products/seed3-development-kit-pedal>.
The KiCad design files are published under the MIT licence at
<https://github.com/electro-smith/ES-Seed3-DevKit-Pedal/releases/latest>
(not read for these docs).

| Short name | Document | Revision | URL | Retrieved | SHA-256 |
|------------|----------|----------|-----|-----------|---------|
| Pedal schematic | ES-Seed3-DevKit-Pedal schematic (5 pages: p. 1 root, p. 2 Daisy, p. 3 Peripherals, p. 4 Audio IO, p. 5 Power) | "Rev3" (filename; PDF created 2025-12-10) | <https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed-3-pedal/ES-Seed3-DevKit-Pedal-Rev3.pdf> | 2026-12-06 | 4522fa88552598772e8057b9eeaf2a5f7371c49ff7bbdf94db7928604fe279cc |
| Pedal pinout sheet | Seed3 Pedal Dev Kit pinout sheet | v1.0.0 (PDF created 2026-09-11) | <https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed-3-pedal/Seed3-Pedal-Dev-Kit-Pinout.pdf> | 2026-12-06 | d95b48d146e357f5ed2007e515091fe00667bb50d61fad524f2e8632f6440963 |
| Pedal BOM | Seed3 DevKit Pedal bill of materials (CSV) | Rev4 (the schematic is Rev3) | <https://daisy.nyc3.cdn.digitaloceanspaces.com/products/seed-3-pedal/Seed3-DevKit-Pedal_Rev4-bom.csv> | 2026-12-13 | ab63356f372e2bfdb964c355aa084fff9ae9dbe56d7ee50c11fd67405fc0915d |
| Pedal product page | Daisy docs: Seed3 Pedal Dev Kit (specs, asset links) | undated (snapshot 2026-12-06) | <https://docs.daisy.audio/product/Seed3-Pedal-Dev-Kit/> | 2026-12-06 | 419dde53eaac488637c4e64b7494319bddfd98429092e2d17ebe182b7977dd71 (HTML snapshot) |

## STM32H750 (the Seed3's MCU)

Publisher: STMicroelectronics. Cited only where a pedal needs them; the
docs here never describe the MCU in general.

| Short name | Document | Revision | URL | Retrieved | SHA-256 |
|------------|----------|----------|-----|-----------|---------|
| RM0433 | STM32H742, STM32H743/753 and STM32H750 reference manual | Rev 9 (October 2026) | <https://www.st.com/resource/en/reference_manual/rm0433-stm32h742-stm32h743753-and-stm32h750-value-line-advanced-armbased-32bit-mcus-stmicroelectronics.pdf> | 2026-12-12 | 672a9433d6602da224e5215f571beed2be0e683cb025526f4afe9db61c26b6a0 |
| DS12556 | STM32H750VB/ZB/IB/XB datasheet | Rev 8 (January 2026) | product page <https://www.st.com/en/microcontrollers-microprocessors/stm32h750ib.html> (exact URL not recorded) | 2026-12-06 | 40d31484a7c50adc849c455f7b80f29d6a99dc11e3913f2fd92ef346ece7bb53 |
| ES0392 | STM32H742/743/750/753 device errata | Rev 16 (October 2026) | <https://www.st.com/resource/en/errata_sheet/es0392-stm32h742xig-stm32h743xig-stm32h750xb-stm32h753xi-device-errata-stmicroelectronics.pdf> | 2026-12-12 | b7aab7d077257e4e5934ef9abc632e9a28e6c2ff588b88258aa4dc46e001203f |

## Bench instruments

| Short name | Document | Revision | URL | Retrieved | SHA-256 |
|------------|----------|----------|-----|-----------|---------|
| BNC adapter schematic | Digilent Discovery BNC adapter schematic and BOM | 500-263 Rev C.0 | <https://digilent.com/reference/_media/reference/test-and-measurement/bnc-adapter-board/discovery_bnc_sch.pdf> | 2026-12-13 | 16ecbaa601b187b9dd857eeb76b7f7fe23a7f1a40a25362c58e76e1d9fb1d396 |
| BNC adapter manual | Digilent BNC Adapter Board reference manual | undated | <https://digilent.com/reference/test-and-measurement/bnc-adapter-board/reference-manual> | 2026-12-13 | (web page; not hashed) |

The Analog Discovery 2 itself and Digilent WaveForms 3.25.1 (which installs
the `libdwf.so` SDK `tools/bench/scope.py` uses) are documented at
<https://digilent.com/reference/test-and-measurement/analog-discovery-2/start>.

The Daisy Community Garden (<https://bell.daisy.audio/garden>) has no
published upload documentation that we know of. What
[releasing.md](releasing.md) says about it comes from its release notes and
page code, version 0.3.0 of 2026-11-27, read on 2026-12-27 (not hashed).

## Libraries (git submodules in `lib/`)

| Library | Commit | Upstream | Licence |
|---------|--------|----------|---------|
| libDaisy | 08087203debc646d3710ec8caa35bac6cf20ab5e (tag v9.0.0) | <https://github.com/daisyaudio/libDaisy> | MIT (`lib/libDaisy/LICENSE`) |
| DaisySP | 599511b740f8f3a9b8db72a0642aa45b8a23c3a3 | <https://github.com/daisyaudio/DaisySP> | MIT (`lib/DaisySP/LICENSE`) |
| DaisySP-LGPL | c89d380c62620d6fee9105c5035e081c9b7ea843 (submodule of DaisySP) | <https://github.com/Electro-smith/DaisySP-LGPL> | LGPL (`lib/DaisySP/DaisySP-LGPL/LICENSE`) |

These are the commits Daisy's example collection DaisyExamples pins at
728e93d, and the ones everything here was built and measured with. libDaisy
v9.0.0 is the first release with Seed3 support and the Pedal dev-kit class
(`lib/libDaisy/CHANGELOG.md:16-19`).

Moving to a newer library is a deliberate change: bump the submodule in its
own commit, re-check every `path:line` cited in `docs/` and in code
comments, and rebuild and re-measure (CLAUDE.md).

## Where these docs came from

The summaries were written from the documents above, read in full or in
part, between 2026-12-06 and 2026-12-13, while bringing up the Seed3 and
the Pedal kit. Observations are dated; see "How citations are written" for
what that says about their firmware.
