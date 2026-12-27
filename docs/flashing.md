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
project: `build/sram/<TARGET>.bin`, with a memory report. Watch the SRAM line
(the program, 480 KB) and the DTCMRAM line (variables and stack, 128 KB).

`make clean` removes that build's output directory (with
`APP_TYPE=BOOT_NONE`, all of `build/`). It does not touch the libraries.

## Flash over ROM DFU (internal flash)

The default is an SRAM build under the Daisy Bootloader (below). Use this for
a program in internal flash, or to install the bootloader. **It replaces the
Daisy Bootloader.**

The STM32's built-in ROM bootloader writes `build/<TARGET>.bin` to internal
flash at 0x08000000. Tested on the Seed3 in the Pedal kit from 2026-12-12
onwards, many times.

1. Connect the **Seed3's own USB-C** (on the module) to the computer, not
   the kit's J7. The kit can stay on its barrel jack.
2. **Hold BOOT, press and release RESET, release BOOT.** The running program
   stops and the port enumerates as `0483:df11` "STMicroelectronics" / "DFU
   in FS Mode" (`lsusb`; `dfu-util -l`).
3. `make APP_TYPE=BOOT_NONE && make APP_TYPE=BOOT_NONE program-dfu`. The
   second runs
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
   prints `id <TARGET> <git describe> built <date time> app=flash flowerbox=<git describe>`. A `-dirty` suffix
   means the build had uncommitted changes.

Each flash replaces the previous program. The first ROM DFU flash on a kit
also replaces the **Daisy Bootloader** that came in internal flash (below).

The Daisy Web Programmer (<https://flash.daisy.audio/>) is an alternative to
`dfu-util`. Not tried.

## The Daisy Bootloader

flowerbox's default since 2026-12-25. It gives programs more than internal
flash's 128 KB, lets a script reflash over J7 with nobody pressing buttons,
and leaves the bootloader the kit came with in place. Daisy's own
bootloader sits in internal flash, the program in QSPI flash at 0x90040000.
Works with flowerbox since 2026-12-25 (`STATUS.md`).

`APP_TYPE` chooses where a program runs. Set it in a pedal's `Makefile`
before the `include`, or per build (`make APP_TYPE=BOOT_NONE`). Give every
`make` the same value, `program-dfu` included.

| `APP_TYPE` | Runs from | Program size | Variables (`.data`, `.bss`) | Output |
|------------|-----------|--------------|-----------------------------|--------|
| `BOOT_NONE` | internal flash | 128 KB | SRAM, 512 KB | `build/` |
| `BOOT_SRAM` (default) | SRAM, copied from QSPI at start | 480 KB | **DTCM, 128 KB, shared with the stack** | `build/sram/` |
| `BOOT_QSPI` | QSPI directly | 7936 KB | SRAM, 512 KB | `build/qspi/` |

(libDaisy `core/STM32H750IB_flash.lds`, `_sram.lds`, `_qspi.lds`.) Prefer
`BOOT_SRAM`: it is as fast as internal flash, while QSPI costs some CPU
([libdaisy.md](libdaisy.md#runtime-notes)). If a program's buffers don't fit
in DTCM, move them to SDRAM, or set `BOOT_NONE` or `BOOT_QSPI` in the
pedal's `Makefile`. The bootloader adds about 2 s before the program starts.

### Install it once

1. Take any SD card out of the kit: at every start the bootloader copies
   the first valid `.bin` it finds there into QSPI, over your program (Daisy
   docs: bootloader).
2. Enter the ROM's DFU (BOOT held during RESET, Seed3's own USB-C, as above).
3. `make program-boot`, with the usual closing `Error 74`. flowerbox installs
   `dsy_bootloader_v6_4-extdfu-2000ms.bin`: "extdfu" takes DFU on D29/D30,
   the kit's **J7**. libDaisy's default "intdfu" takes it on the Seed3's own
   USB-C.
4. Press RESET. The Seed3's USER LED pulses for 2 s (this build's grace
   period; the Daisy docs say 2.5 s), then the program in QSPI starts.

### Flash a program over J7

`make flash` does all of this from a running flowerbox SRAM or QSPI program
(or a board already waiting in the Daisy Bootloader): it builds, enters the
bootloader, flashes, waits for J7 and checks with `id` that the new build is
running. About 4 s after the build (2026-12-25). It refuses to flash a board
that is in the ROM's DFU. By hand:

1. Get into the bootloader:
   - **From a running flowerbox `BOOT_SRAM` or `BOOT_QSPI` program:**
     `pedal_remote.py bootloader`. No buttons. In a script, wait
     about 2 s for J7 to come back. A crashed program needs the buttons.
   - **By hand:** press and *release* RESET, then tap BOOT while the USER LED
     pulses. It blinks quickly, then pulses until something is flashed.
     Holding BOOT *during* RESET enters the ROM's DFU instead.
2. Check with `dfu-util -l`. Both bootloaders are `0483:df11`: the Daisy
   Bootloader lists `@Flash /0x90000000/...`, the ROM `@Internal Flash
   /0x08000000/...`.
3. `make program-dfu` (about 2 s; add `APP_TYPE=BOOT_QSPI` for a QSPI build). It may or may not end
   with `Error 74`; "File downloaded successfully" is what counts.
4. The program starts by itself and J7 comes back without RESET. `id` says
   `app=sram` or `app=qspi`.

### Flash a released .bin

A `.bin` from a GitHub release ([releasing.md](releasing.md)) needs no
toolchain, only `dfu-util` and the Daisy Bootloader. Disconnect the amp, get
into the bootloader (step 1 above), then:

```sh
dfu-util -a 0 -s 0x90040000:leave -d ,0483:df11 -D <name>-seed3-pedal.bin
```

It is the command `make program-dfu` runs (libDaisy `core/Makefile:349`).

To go back to internal flash, enter the ROM's DFU and flash with
`APP_TYPE=BOOT_NONE`. That replaces the bootloader; the program in QSPI stays
but can't start. DFU upload from the Daisy Bootloader does not read QSPI
([errata.md](errata.md) E20).

## Debug probe

An ST-Link (`make program`, OpenOCD) or a J-Link would allow breakpoints and
flashing without DFU. Both need the Seed3's 10-pin debug header fitted, and
its pinout is not documented yet ([seed3.md](seed3.md#debug-header)).
