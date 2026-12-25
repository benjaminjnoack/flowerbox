# libDaisy on the Pedal kit

libDaisy is Daisy's hardware library (`lib/libDaisy`, v9.0.0). Paths below
are inside it. The Pedal kit has its own board class,
`daisy::pedal_devkit::Hardware` (`src/pedal_devkit.h`, `src/pedal_devkit.cpp`),
and libDaisy ships an example program for it,
`examples/devkits/Pedal-DevKit-Template/`.

## `pedal_devkit::Hardware`

`Hardware::Init()` (`src/pedal_devkit.cpp:5-46`) sets up everything below.
Every pin agrees with the kit's schematic ([pedal-kit.md](pedal-kit.md)),
and it leaves D12 alone.

| Member | Pins | Set up as | Line |
|--------|------|-----------|------|
| `seed` (`DaisySeed`) | | `seed.Init(true)`: 480 MHz, SDRAM, QSPI, audio 48 kHz / 48 samples | 7 |
| `sw1` (`Switch3`) | D7, D8 | Inputs with pull-up; D7 low = `POS_LEFT`, D8 low = `POS_RIGHT`, neither = `POS_CENTER`. Comment: "wired opposite from expected.." | 8 |
| `sw2`, `sw3` | D9, D22 | `Switch`, default: momentary, inverted, pull-up | 9-10 |
| `sw4`, `sw5` | D0, D28 | as `sw2` (tactile) | 11-12 |
| `fsw_1`, `fsw_2` | D10, D23 | as `sw2` (footswitches) | 13-14 |
| `sd_detect` | D11 | as `sw2`; `Pressed()` = card present | 15 |
| `pot[0]`-`pot[5]` | D15-D20 | ADC, `SPEED_810CYCLES_5`, `AnalogControl` at 1000 Hz | 17-33 |
| `expression` | D21 | as the pots | 27-33 |
| `led1` (`Led`) | D24 | not inverted | 35 |
| `led2` (`RgbLed`) | R D25, G D27, B D26 | not inverted (`Init(red, green, blue, invert)`, `src/hid/rgb_led.h:26`) | 36 |
| `midi` (`MidiUartHandler`) | RX D14, TX D13 | USART1 | 38-43 |

- **`UpdateAllControls()`** runs the knob filters and debounces every switch
  (`src/pedal_devkit.cpp:48-61`). Call it once at the top of the audio
  callback (as flowerbox does). The `AnalogControl`s are tuned for 1000 Hz,
  which is one call per 48-sample block at 48 kHz. Change the block size
  and the knobs' smoothing changes with it.
- **`Switch`** "inverted" means a low pin reads as pressed
  (`src/hid/switch.cpp:13-16`, `40-41`). `Pressed()` is the debounced state,
  `RisingEdge()` / `FallingEdge()` the transitions. On the toggles,
  `Pressed()` = lever away from the USB-C ports ([pedal-kit.md](pedal-kit.md#controls-in-firmware)).
- **`Switch3::Read()`** returns `POS_LEFT` (1) or `POS_RIGHT` (2) when one pin
  is low, else `POS_CENTER` (0) (`src/hid/switch3.h:12-16`, `29-35`).
- **LEDs:** `Set()` stores a brightness and `Update()` writes it; both
  `led1` and `led2` need `Update()` (flowerbox calls it from the main loop).
- **`PrintAllControls()`** prints every control over the **Seed3's own**
  USB port with `Logger<LOGGER_INTERNAL>` (`src/pedal_devkit.h:56-60`). See
  the Logger pitfall below.
- The template program passes audio through, blinks the LEDs, echoes MIDI
  in to MIDI out and prints the controls (its `main.cpp:1-11` comment).
  flowerbox replaces it.

## Audio callback

`hw.seed.StartAudio(callback)` with the non-interleaved form
`void cb(AudioHandle::InputBuffer in, AudioHandle::OutputBuffer out, size_t size)`:
`in[channel][i]`, `out[channel][i]`, `size` frames (48 by default)
(`src/hid/audio.h:51-80`). The audio DMA's half- and full-transfer
interrupts call it (`src/per/sai.cpp:527-541`), so audio keeps running
even while the main loop is busy or stalled. Keep anything that can block
(USB, printing, flash writes) in the main loop.

`hw.seed.AudioSampleRate()` gives the rate for DaisySP `Init()` calls.
`hw.seed.SetAudioBlockSize(n)` changes the block size (DaisySP's demos use
4); larger blocks cost latency, smaller ones cost CPU.

[audio-path.svg](audio-path.svg) draws the whole path: J2 → codec → SAI1
→ circular DMA → ping-pong buffers in SRAM1 → the callback in the DMA
interrupt → back out to J3/J5, with the main loop and controls beside it.

![flowerbox audio path](audio-path.svg)

## USB serial: use `remote_serial`, not the Logger

libDaisy's `Logger` (`seed.StartLog()`, `PrintLine`) **blocks the main loop**:
after two successful transmissions it waits until each write is accepted
(`src/hid/logger.cpp:74-78`, `src/hid/logger.h:117-127`), and Linux only
accepts data from a CDC ACM port while a program has it open. Seen on the
Pedal-DevKit-Template (user, 2026-12-12): the LEDs froze whenever nothing
was reading `/dev/ttyACM0`. Audio kept running because it is interrupt
driven.

flowerbox's `remote_serial.{h,cpp}` never blocks. It runs USB CDC on the
kit's J7 (`UsbHandle::FS_EXTERNAL`), puts received bytes in a ring buffer
from the USB interrupt, and drops a transmission after 5 ms with no host
([remote-control.md](remote-control.md)). It relies on libDaisy's
`CDC_Receive_HS` re-arming the endpoint with the same buffer before calling
the receive callback (`src/usbd/usbd_cdc_if.c:415-422`), and on
`CDC_Transmit_HS` returning busy while a transfer is in progress
(`:433-447`).

## Footprint

The default build runs from SRAM, with 480 KB for the program and 128 KB for
variables and stack ([flashing.md](flashing.md#the-daisy-bootloader)). In a
`BOOT_NONE` build the program runs from the 128 KB internal flash, and libDaisy is most of
it. Measured on Pedal-Overdrive aeb46bc (87996-byte binary, 2026-12-12,
before it had USB), with `arm-none-eabi-size`, `arm-none-eabi-nm` and the
linker map (`build/<target>.map`):

| Part | Flash |
|------|-------|
| The project's own `main.cpp` | 1.5 KB |
| DaisySP (Overdrive, Balance, ATone, Tone, CrossFade) | 1.3 KB |
| Toolchain (`libm`, `libc_nano`, `libgcc`), mostly `powf`, `sinf`, `cosf` | 6.2 KB |
| **libDaisy and the ST HAL** | **77 KB** |

Of those 77 KB: the USB stacks are about 11 KB (linked even if USB is
never started), SPI 7.5 KB, UART for MIDI 8.3 KB, I2C plus an unused codec
driver 4.5 KB, QSPI 5.2 KB, RCC 9 KB and DMA 5.8 KB.

**RAM:** the largest object is `hw` itself, **38040 B**. Most of that is the
MIDI handler's event queue, `FIFO<MidiEvent, 256>` (`src/hid/midi.h:255`).

| Build | Binary | Internal flash |
|-------|--------|----------------|
| libDaisy's Pedal-DevKit-Template as shipped (`DEBUG = 1`, `-Og`, FatFS) | 98864 B | 75% |
| flowerbox (passthrough + USB CDC remote control), 2026-12-13 | 99696 B | 76% |
| flowerbox with settings in `core/` (`kSettings`, `UpdateUi`), 2026-12-14 | 101060 B | 77% |
| flowerbox with the `cpu` command (DWT `CYCCNT` timing), 2026-12-15 | 101664 B | 78% |
| Pedal-Overdrive d3c2255 (overdrive, EQ, level matching, remote control) | 106200 B | 81% |

So an effect has roughly 27 KB of flash left for its own code and DaisySP.
DaisySP modules are small (about 1 KB for five). Math calls such as `powf`
cost a few KB the first time. Avoid `printf("%f")`, which newlib-nano can't
do, `strtof` (about 6 KB) and `vsnprintf` (about 0.5 KB):
`core/remote_commands.cpp` formats and parses
numbers by hand. Watch the "FLASH" line that `make` prints.

To repeat the analysis for a project:

```sh
arm-none-eabi-size build/<target>.elf
arm-none-eabi-nm --size-sort -S -C build/<target>.elf | tail -30
# flash per object file: "Linker script and memory map" in build/<target>.map
```

### If the flash runs out

In order of effort:

1. **Run from SRAM or QSPI through the Daisy Bootloader** (`APP_TYPE =
   BOOT_SRAM`, now the default, or `BOOT_QSPI`; [flashing.md](flashing.md#the-daisy-bootloader)).
   Tried with the passthrough on 2026-12-25: works both ways. It changes the
   flashing workflow, and `BOOT_SRAM` leaves 128 KB for variables and stack
   (the passthrough uses 66 KB).
2. **Drop the Pedal class:** use `DaisySeed` plus only the libDaisy controls
   needed (`AnalogControl`, `Switch`, `Switch3`, `Led`, `RgbLed`). That
   removes the 36 KB MIDI queue and the UART.
3. **Write your own init on libDaisy:** clocks, SAI audio, ADC and GPIO only,
   with no QSPI, SDRAM or USB.
4. Go further down, to ST's LL drivers or bare registers. That is a project
   of its own. The hard constraint is the codec: your set-up must reproduce
   libDaisy's audio format exactly (SAI1, 24-bit, MSB-justified, 48 kHz, MCU
   as master), because how the codec is strapped isn't documented
   ([seed3.md](seed3.md#audio)).

What going lower doesn't gain: sound quality or latency. Those are set by the
codec and the block size.

## Runtime notes

- Audio and the knobs run on DMA. The ADC converts continuously into memory
  (`src/per/adc.cpp:245`, `:387`); switches are polled once per block.
- At 480 MHz and 48 kHz there are 10,000 CPU cycles per sample, 480,000
  per 48-sample block. **CPU load:** `core/main.cpp` reads the Cortex-M7's
  cycle counter, DWT `CYCCNT` (RM0433 60.6.2, pp. 3214-3217), at the start
  of `AudioCallback`, before `SetParams`, and at its end; the remote `cpu`
  command reports the result ([remote-control.md](remote-control.md#command-convention)).
  It counts flowerbox's callback only: libDaisy's conversion between the
  codec's integers and floats around it (`src/hid/audio.cpp:275`) and the
  interrupt entry are outside the count, so the real load is somewhat
  higher. Higher-priority interrupts (USB) that preempt the callback are
  inside it, which `max` shows. Enabling the counter needs `DEMCR.TRCENA`
  and a key in the DWT's lock register, not described in RM0433
  ([errata.md](errata.md) E19). libDaisy's `CpuLoadMeter`
  (`src/util/CpuLoadMeter.h`) is the alternative: it times with TIM2
  (`System::GetTick()`, `src/sys/system.cpp:576-579`) and gives only a
  smoothed ratio.
- **Baseline, flowerbox's passthrough** (e22778a, 2026-12-15 16:50,
  `STATUS.md`): about 2260 cycles per block, 0.47% of the block; the
  effect's share (`SetParams` + `Process`) 983; maximum about 2400-3000
  (the highest right after boot). USB traffic on J7 (100 Hz streaming,
  back-to-back commands) raised the maximum by at most 60 cycles. So
  nearly all of the 480,000 cycles per block are a pedal's. The time
  between callbacks read 479,729-479,915 cycles, about 0.03% under the
  nominal 480,000; why (clock tree or codec rate) is not known.
- **Running under the Daisy Bootloader** (passthrough, 01bd3fe, 2026-12-25,
  `STATUS.md`). Audio measures the same in all three.

  | `APP_TYPE` | Average cycles per block | Longest seen |
  |------------|--------------------------|--------------|
  | `BOOT_NONE` (e22778a) | 2258-2267 | 2985 |
  | `BOOT_SRAM` | 2192-2250 | 2549 |
  | `BOOT_QSPI` | 2489-2532 | 7710 |

  So SRAM costs nothing and QSPI about 12% on average, with much longer
  worst cases, presumably cache misses. The effect's own share was the same
  (982-983), but the passthrough's fits in the cache; a big effect may
  suffer more from QSPI.
- `System::GetNow()` is milliseconds since start; `System::Delay(ms)` busy
  waits.
- **Stale comments in libDaisy:** `DaisySeed::Init`'s comment says it starts
  USB (it doesn't), and the external USB pins are given with the original
  Seed's numbering ([errata.md](errata.md) E14).
- `GetPin(n)` returns `seed::Dn`, not header pin n; prefer `seed::Dn`
  ([errata.md](errata.md) E15).
