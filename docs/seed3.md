# The Daisy Seed3 module, as a pedal uses it

The Seed3 is Daisy's audio module: an STM32H750 Cortex-M7 at 480 MHz, a
TAC5242 stereo codec, 64 MB SDRAM and 8 MB QSPI flash (Seed3 DS p. 1). This
page covers only what a pedal program touches. For the kit's wiring see
[pedal-kit.md](pedal-kit.md); for libDaisy's API, [libdaisy.md](libdaisy.md).

**The Seed3 is not the original Daisy Seed.** It has a different codec and
board details. Facts recalled about older Seeds, or about STM32H7 boards in
general, are likely to be wrong here. Look them up.

## Header pins used by the kit

The Seed3 has 40 header pins (pinout figure, Seed3 DS p. 5; Table 2, p. 6).
Pin 1 is next to the USB-C connector on the right-hand side, pins 1-20 run
up that side and 21-40 down the other. `seed::Dn` in libDaisy matches the
datasheet's Dn names exactly (libDaisy `src/daisy_seed.h:207-263`).

| Seed3 pin | Daisy name | STM32 | Kit use | 5 V tolerant |
|-----------|-----------|-------|---------|--------------|
| 1 | D0 | PB12 | SW4 tactile | yes |
| 2-7 | D1-D6 | PC11, PC10, PC9, PC8, PD2, PC12 | microSD D3, D2, D1, D0, CMD, CK | yes |
| 8 | D7 | PG10 | SW1 (B) | yes |
| 9 | D8 | PG11 | SW1 (A) | yes |
| 10 | D9 | PB4 | SW2 | yes |
| 11 | D10 | PB5 | FSW1 | yes |
| 12 | D11 | PB8 | microSD card detect | yes |
| 13 | D12 | PB9 | **free** (I2C1_SDA / UART4_TX) | yes |
| 14 | D13 | PB6 | MIDI TX (USART1) | yes |
| 15 | D14 | PB7 | MIDI RX (USART1) | yes |
| 16 / 17 | — | — | Audio in 1 / 2 | (analog) |
| 18 / 19 | — | — | Audio out 1 / 2 | (analog) |
| 20 | AGND | — | GND | |
| 21 | +3V3A | — | +3V3_A (output) | |
| 22-27 | D15-D20 (A0-A5) | PC0, PA3, PB1, PA7, PA6, PC1 | Pots VR1-VR6 | D17, D18: **no** |
| 28 | D21 (A6) | PC4 | Expression | **no** |
| 29 | D22 (A7) | PA5 | SW3 | **no** |
| 30 | D23 (A8) | PA4 | FSW2 | **no** |
| 31 | D24 (A9) | PA1 | LED1 | yes |
| 32 | D25 (A10) | PA0 | LED2 red | yes |
| 33 | D26 | PD11 | LED2 blue | yes |
| 34 | D27 | PG9 | LED2 green | yes |
| 35 | D28 (A11) | PA2 | SW5 tactile | yes |
| 36 / 37 | D29 / D30 | PB14 / PB15 | Kit USB-C J7 (D- / D+) | yes |
| 38 | +3V3D | — | +3V3 (output) | |
| 39 | VIN | — | DSY_VIN from the kit's 9 V | |
| 40 | DGND | — | GND | |

5 V tolerance: Seed3 DS p. 4. GPIO is 3.3 V logic; the operating range on
every Dn pin is 0 to +3V3 (Seed3 DS p. 7 Table 3). Kit uses: Pedal schematic
p. 2. In the datasheet, "ADC0"-"ADC11" are Daisy's own input numbers, not
STM32 ADC channels.

Every function the datasheet lists for the 31 GPIO matches ST's pin tables
(DS12556 Tables 7-8), apart from naming: the datasheet's `USB_HS_*` on
D0/D29/D30 is ST's `OTG_HS_*`, and its "USART5" on D5/D6 is UART5 (no USART5
exists; [errata.md](errata.md) E9).

## USB ports

The Seed3 has two USB device ports, and on the Pedal kit both are
reachable. Per libDaisy (no Seed3 schematic is published):

| Port | libDaisy name | STM32 controller and pins | Where on the kit | Use it for |
|------|---------------|---------------------------|------------------|------------|
| Seed3's own USB-C | `UsbHandle::FS_INTERNAL`, the logger's "internal" port, "the Seed's built-in USB port" | USB2 OTG_FS, PA11/PA12, VBUS sensed on PA9 | On the module | **Flashing only** (ROM DFU). A cable here adds hum at the output ([pedal-kit.md](pedal-kit.md#on-the-bench)) |
| Header D29/D30 | `UsbHandle::FS_EXTERNAL` ("external") | USB1 OTG_HS with its embedded full-speed PHY, PB14/PB15, no VBUS sensing | Kit USB-C **J7** | Remote control ([remote-control.md](remote-control.md)); USB host, if ever needed |

Citations: libDaisy `src/hid/usb.h:31-32`, `src/usbd/usbd_conf.c:70-127`,
`406-481`, `src/hid/logger_impl.h:17-23`, `src/pedal_devkit.h:56-60`. Both
run at full speed. libDaisy's USB host support uses only the external
port (`src/usbh/usbh_conf.c:66-92`). `DaisySeed::Init()` starts neither port
(`src/daisy_seed.cpp:136-140`): the program or the logger starts USB.

The ST system bootloader's DFU is on PA11/PA12 (RM0433 §2.6, p. 139), which
is why flashing uses the Seed3's own USB-C. Confirmed on hardware: BOOT +
RESET makes the Seed3's port enumerate as `0483:df11` "STMicroelectronics" /
"DFU in FS Mode" (user, 2026-12-12).

## Audio

- **Codec: TI TAC5242**, "up to 192kHz / 32-bit" (Seed3 DS p. 1; libDaisy
  `src/daisy_seed.h:176-178`).
- **The TAC5242 has no control bus.** It is configured only by pin straps
  MD0-MD5 (TAC5242 DS p. 3, Table 7-1 p. 19). libDaisy sends it no register
  writes. Because the MCU drives the bit clock and frame sync, the codec must
  be strapped as a target; in target mode it detects the sample rate itself
  (TAC5242 DS §7.3.2-7.3.3, pp. 19-22). **The Seed3's actual straps are not
  published**, so the word length, filter type, analog input/output mode
  and high-pass corner are unknown ([errata.md](errata.md) E7).
- **libDaisy's setup (the Seed3 shares the original Seed's `default`
  branch):** SAI1, MCU as master, 24-bit, MSB-justified, 2 slots, 48 kHz by
  default, block A transmits to the codec on PE6, block B receives on PE3,
  MCLK out on PE2 (libDaisy `src/daisy_seed.cpp:252-328`,
  `src/per/sai.cpp:170-173`). It also pulses PB11 as a "codec reset"
  (`src/dev/codec_ak4556.cpp:7-15`), but the TAC5242 has no reset or MCLK
  pin (TAC5242 DS Table 5-1, pp. 4-5); what PB11 and PE2 connect to on the
  Seed3 is unknown ([errata.md](errata.md) E8).
- **Rates:** 8, 16, 32, 48, 96 and 192 kHz (`src/per/sai.cpp:94-120`); 192 kHz
  is "usable with Seed3" (`CHANGELOG.md:16`). Default block size 48 samples,
  so the audio callback runs about 1000 times a second
  (`src/daisy_seed.cpp:135`, `324`).
- **Levels:** inputs ±1.8 V (3.6 Vpp), AC-coupled; outputs 0 dBFS at 1 Vrms
  (Seed3 DS pp. 4, 7). The datasheet calls 3.6 Vpp "approx. 1Vrms"; a
  3.6 Vpp sine is 1.27 Vrms ([errata.md](errata.md) E11).
- The Seed3 DS shows line, instrument (measured on the Pedal kit) and
  Eurorack audio circuits with their performance plots (pp. 19-27).

## Memory

From libDaisy's linker script for programs in internal flash
(`core/STM32H750IB_flash.lds:8-19`) and Seed3 DS p. 1:

| Region | Address | Size | Notes |
|--------|---------|------|-------|
| Internal flash | 0x08000000 | 128 KB | The Daisy Bootloader, or a program built with `APP_TYPE=BOOT_NONE`: there the passthrough already uses 78% ([libdaisy.md](libdaisy.md#footprint)) |
| DTCM RAM | 0x20000000 | 128 KB | Fastest data RAM |
| SRAM (AXI) | 0x24000000 | 512 KB | The program in an SRAM build (480 KB of it), whose `.bss`/`.data` go in DTCM instead; home of `.bss`/`.data` with `BOOT_NONE` ([flashing.md](flashing.md#the-daisy-bootloader)) |
| RAM_D2 | 0x30000000 | 288 KB | libDaisy's DMA buffers (audio) |
| RAM_D3 | 0x38000000 | 64 KB | |
| ITCM RAM | 0x00000000 | 64 KB | |
| SDRAM | 0xC0000000 | 64 MB | External; for long buffers (loopers, long delays, reverbs) |
| QSPI flash | 0x90000000 | 8 MB | External; presets, samples, or programs run through the Daisy Bootloader |

- **SDRAM:** put a buffer there with libDaisy's `DSY_SDRAM_BSS`
  (`__attribute__((section(".sdram_bss")))`, `src/dev/sdram.h:81`).
  `DaisySeed::Init()` sets it up; libDaisy's MPU region 1 makes it normal
  cacheable memory (`src/sys/system.cpp:539-546`). Contents are not
  initialised at startup, so clear the buffer yourself. The Daisy tutorial
  prints the attribute with a typo ([errata.md](errata.md) E12). **Works on
  this kit:** verb-garden (a425d05, 2026-12-15) keeps DaisySP's `ReverbSc`
  (396 KB) in SDRAM; its output was clean, and with no input its noise at
  J3 was 0.4 mV RMS against 0.3 mV in bypass, so nothing left over in the
  uncleared SDRAM came out (verb-garden `STATUS.md`, 17:30-17:31).
  **It costs CPU:** moving verb-garden's plate (145 KB, about 33 accesses
  a sample) and pre-delay from SRAM to SDRAM went with a rise from 43% to
  49% average (979032c, 2026-12-25; the build also changed from internal
  flash to SRAM). **Constructors:** static ones run before
  `DaisySeed::Init()` starts the SDRAM, so an object there must not write
  in its constructor (no member initialisers); set everything in its
  `Init`.
  **It can be heard:** SDRAM work in one burst per audio block made a loud
  1 kHz tone in an amp's FX loop ([fx-loop-tone.md](fx-loop-tone.md)).
- **QSPI flash:** IS25LP064A, 8 MB, memory-mapped at 0x90000000 (libDaisy
  `src/daisy_seed.cpp:240-251`). The factory self-test lives there.
- **Bigger programs:** the Daisy Bootloader runs programs from SRAM (up to
  480 KB) or QSPI (almost 8 MB) (Daisy docs: bootloader). flowerbox
  runs from SRAM by default and can use either ([flashing.md](flashing.md#the-daisy-bootloader)).
- `DSY_SDRAM_DATA` contents are not copied at startup either
  (`src/dev/sdram.h:7-11`).

## Clocks and power

- **480 MHz:** the Pedal class calls `seed.Init(true)` (libDaisy
  `src/pedal_devkit.cpp:7`), which selects voltage scale 0 and PLL1 N = 240
  from a 16 MHz HSE (`src/sys/system.cpp:399-436`,
  `src/sys/stm32h7xx_hal_conf.h:107-110`). At 48 kHz that is 10,000 cycles
  per sample.
- ST lists a limit of 400 MHz on silicon revisions Y/W (ES0392 §2.2.21,
  p. 16). libDaisy doesn't check the revision. The Seed3 promises 480 MHz
  (Seed3 DS p. 1); its chip revision hasn't been read (`DBGMCU->IDCODE`
  bits 31:16; 0x1003 = Y/W).
- The core runs from the STM32's internal LDO: libDaisy configures
  `PWR_LDO_SUPPLY` on every board (`src/sys/system.cpp:390`).
- The FPU exception interrupt (IRQ 81) doesn't work on this MCU (ES0392
  §2.1.6, pp. 11-12): poll the FPSCR flags instead if you need them.
- On the module, the board-version strap PH6 is tied to GND on a Seed3
  (`src/daisy_seed.cpp:342-373`). Don't drive PH6.

## Buttons, LEDs and boot

- **RESET** and **BOOT** buttons and a **PWR** and a **USER** LED are on the
  module (Seed3 DS p. 5).
- **USER LED:** PC7 through 1K to a red LED, lit when PC7 is high (Seed3 DS
  p. 37); `seed.SetLed()`.
- **Hold BOOT, press and release RESET, release BOOT:** the STM32 ROM
  bootloader starts and offers DFU on the Seed3's own USB-C
  ([flashing.md](flashing.md)). `dfu-util -l` lists alt 0 `@Internal Flash
  /0x08000000/16*128Kg` (user, 2026-12-12). It reports 2 MB, but treat
  128 KB as usable ([errata.md](errata.md) E13).
- **From firmware:** `System::ResetToBootloader()` can enter the ST
  bootloader (it drives PG3 high, then resets; this relies on a BOOT0
  circuit that no Seed3 document shows) or the Daisy Bootloader
  (`src/sys/system.cpp:301-353`). The Daisy Bootloader route works on this
  kit (flowerbox's `bootloader` command, 2026-12-25); the ST one is not
  tried.

## Debug header

The Seed3 has an unpopulated 10-pin through-hole footprint for an SWD debug
connector ("replaced the SMT Debug connector with pads for installing a
through-hole connector", libDaisy `src/daisy_seed.h:179-180`; user
observation, 2026-12-06). **Its pinout on the Seed3 is not documented.**
Don't assume it matches the older Seed's until a Seed3 source or a
continuity check confirms it ([errata.md](errata.md) E6). Until then, flash
over ROM DFU. libDaisy's `make program` expects an ST-Link with OpenOCD
(`core/Makefile:3`, `15-18`, `335-342`).
