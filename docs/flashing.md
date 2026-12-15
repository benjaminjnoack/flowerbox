# Build and flash

## Host tools

| Tool | Checked version | Install (Debian/Ubuntu) |
|------|-----------------|-------------------------|
| `arm-none-eabi-gcc` | 13.2.1 20231009 (Ubuntu `gcc-arm-none-eabi` 15:13.2.rel1-2) | `sudo apt install gcc-arm-none-eabi` (Daisy recommends Arm's own tarball: Daisy docs: Linux toolchain) |
| `make`, `git`, `python3` (with `venv`) | | `sudo apt install build-essential git python3-venv` |
| `dfu-util` | 0.11 | `sudo apt install dfu-util` |
| `gdb-multiarch` (optional, for a debug probe later) | | `sudo apt install gdb-multiarch` |

The user must be in the `dialout` group to open `/dev/ttyACM*` without sudo.
For `dfu-util` without sudo, a udev rule for `0483:df11` may be needed.

## First time

```sh
tools/setup.sh   # submodules, build libDaisy + DaisySP, bench-tool venv
make
```

`tools/setup.sh` (in a pedal: `flowerbox/tools/setup.sh`) runs
`git submodule update --init --recursive` at the project's top (the pedal,
or flowerbox itself), then `make libs` (libDaisy, then DaisySP, whose
Makefile also builds DaisySP-LGPL, all inside flowerbox's `lib/`), then
makes `.venv/` at the project's top from `tools/bench/requirements.txt`. The
library build takes a few minutes. After that, `make` builds only the
project: `build/<TARGET>.bin`, with a memory report. The FLASH line is the
one to watch (128 KB).

`make clean` removes the project's `build/`. It does not touch the libraries.

## Flash over ROM DFU (the only method so far)

The STM32's built-in ROM bootloader writes `build/<TARGET>.bin` to internal
flash at 0x08000000. Tested on the Seed3 in the Pedal kit from 2026-12-12
onwards, many times.

1. Connect the **Seed3's own USB-C** (on the module) to the computer, not
   the kit's J7. The kit can stay on its barrel jack.
2. **Hold BOOT, press and release RESET, release BOOT.** The running program
   stops and the port enumerates as `0483:df11` "STMicroelectronics" / "DFU
   in FS Mode" (`lsusb`; `dfu-util -l`).
3. `make program-dfu`. This runs
   `dfu-util -a 0 -s 0x08000000:leave -D build/<TARGET>.bin -d ,0483:df11`
   (libDaisy `core/Makefile:348-349`).
4. It ends with `dfu-util: Error during download get_status` and
   `make: *** [program-dfu] Error 74`. **That is normal** when "Download
   done" / "File downloaded successfully" came before it (Daisy docs:
   getting started §4a). The program starts on its own.
5. **Press RESET if you use the kit's J7.** While the Seed3 sat in DFU mode
   the computer gave up on J7 and won't look again
   ([pedal-kit.md](pedal-kit.md#on-the-bench)). After RESET, J7 enumerates
   as `/dev/serial/by-id/usb-Electrosmith_Daisy_Seed_External_*-if00`.
6. **Unplug the Seed3's USB-C** before playing or measuring: a cable there
   adds hum at the output.
7. Check what's running: `.venv/bin/python tools/bench/pedal_remote.py id`
   prints `id <TARGET> <git describe> built <date time>`. A `-dirty` suffix
   means the build had uncommitted changes.

Each flash replaces the previous program. The first ROM DFU flash on a kit
also replaces the **Daisy Bootloader** that came in internal flash (below).

The Daisy Web Programmer (<https://flash.daisy.audio/>) is an alternative to
`dfu-util`. Not tried.

## The Daisy Bootloader (not used)

Kits ship with Daisy's own bootloader in internal flash and a factory
self-test program in QSPI flash ([pedal-kit.md](pedal-kit.md#as-shipped-user-observations-2026-12-12)).
With it, programs can live in SRAM (`APP_TYPE = BOOT_SRAM`, up to 480 KB) or
QSPI (`BOOT_QSPI`, almost 8 MB) instead of the 128 KB internal flash. It
waits 2.5 s at power-up for DFU (pressing BOOT extends that) before it
starts the program (Daisy docs: bootloader; libDaisy `core/Makefile:220-241`).

flowerbox builds for internal flash (`APP_TYPE` unset = `BOOT_NONE`). To go
the bootloader route when an effect outgrows 128 KB:

- `make program-boot` writes Daisy's bootloader binary back to internal
  flash over ROM DFU (`core/Makefile:351-352`; default
  `core/dsy_bootloader_v6_4-intdfu-2000ms.bin`).
- Set `APP_TYPE`, rebuild, and flash with `make program-dfu` during the
  bootloader's grace period. "intdfu" variants take DFU on the Seed3's own
  USB-C; "extdfu" variants take it on D29/D30, which is the kit's J7. The
  as-shipped bootloader answered on J7, so it is presumably an extdfu
  variant (not confirmed).
- None of this has been tried with flowerbox. Record what happens in
  [pedal-kit.md](pedal-kit.md) when someone does.

## Debug probe

An ST-Link (`make program`, OpenOCD) or a J-Link would allow breakpoints and
flashing without DFU. Both need the Seed3's 10-pin debug header fitted, and
its pinout is not documented yet ([seed3.md](seed3.md#debug-header)).
