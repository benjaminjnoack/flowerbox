# Remote control

A test script that sets the knobs and switches makes measurements
repeatable and records the exact settings: sweep a parameter while the AD2
plays into J2 and records J3. flowerbox has this built in: USB serial on the
kit's USB-C port J7, toggle SW2 to hand control to the script, and a small
text protocol that `tools/bench/pedal_remote.py` and `scope.py` speak.

## Using it

1. Flash, press RESET, connect J7 to the computer. It enumerates as
   `0483:5740` "Electrosmith" / "Daisy Seed External", at
   `/dev/serial/by-id/usb-Electrosmith_Daisy_Seed_External_*-if00`.
2. `.venv/bin/python tools/bench/pedal_remote.py id` (in a pedal:
   `flowerbox/tools/bench/pedal_remote.py`): check the build.
3. **Flip SW2 towards the USB-C ports (remote).** The current knobs,
   settings and effect on/off are copied into the remote values, so nothing
   jumps. From then on only `set` changes them, and the hardware is ignored.
4. `pedal_remote.py set vr1 0.7`, `set fx on`, `get`, …
5. Flip SW2 away from the USB-C ports to hand control back to the hardware.

Remote values persist with J7 unplugged: set the controls, pull the cable,
then measure noise (see "USB noise test" below).

## Command convention

Keep to this in every project, so that `pedal_remote.py` and `scope.py`
work unchanged. One command per line, words separated by spaces.
Implemented in `core/remote_commands.cpp`.

| Command | Reply | Notes |
|---------|-------|-------|
| `id` | `id <project> <version> built <date time> app=flash\|sram\|qspi flowerbox=<version>` | `<project>` is the Makefile's `TARGET`; the versions are `git describe`'s, e.g. `v1.0.0` ([releasing.md](releasing.md#versions)); `app` is where the program runs (`APP_TYPE`, [flashing.md](flashing.md#the-daisy-bootloader)). `scope.py` puts it in the manifest's firmware column |
| `mode` | `mode remote` / `mode local` | SW2 |
| `get` | `state t=<ms> mode=… fx=on\|off <setting>=<value> … <knob>=<value> … \| phys fx=… <setting>=… knobs=…` | `phys fx` is what SW3 and FSW1 last set; they keep changing it in remote mode, and it takes effect on return to local. Values in effect before the `\|`, as `name=value`, then the physical readings. `pedal_remote.py` parses the part before `\|` |
| `set <knob> <0..1>` | `ok <knob>=<value>` or `err …` | Remote mode only. Knob names come from `effect.cpp` (`vr1`…`vr6` in flowerbox), on the knob's own 0..1 scale. The reply comes after the audio callback has run twice with the new value, so a measurement that follows sees it |
| `set fx on\|off` | `ok fx=on\|off` | Effect on / bypass. `scope.py response` uses it for its reference |
| `set <setting> <value>` | `ok <setting>=<value>` | The pedal's settings (below); none in flowerbox's passthrough |
| `set match on\|off` | `ok match=…` | A setting, not in flowerbox. Add it to any effect with a level follower or compressor, as a remote-only test switch that bypasses the follower while measuring ([bench.md](bench.md#frequency-response)); `scope.py response` uses it if present |
| `stream <0..100>` | `ok stream <hz>`, then `state` lines | 0 stops |
| `cpu` | `cpu block=<n> avg=<n> max=<n> fx=<n> period=<n> load=<%>% peak=<%>%` | The audio callback's time in CPU cycles: the last block, the mean over the last 1024 blocks (about 1 s), the longest since start or `cpu reset`, the effect's mean share (`SetParams` + `Process`), and the cycles from one callback to the next. `load` and `peak` are `avg` and `max` as a percentage of `period`. With `effect::SpreadWork()` the counts include the timer's slices, and `late=<n>` is added: blocks not finished in time since start or `cpu reset`, each a glitch. `scope.py` adds this line to each manifest row ([libdaisy.md](libdaisy.md#runtime-notes)) |
| `cpu reset` | `ok cpu reset` | Restarts `max`; the reply comes after the callback has cleared it |
| `bootloader` | `ok bootloader`, then J7 drops | Resets into the Daisy Bootloader, which then waits for a DFU flash over J7. Only in `BOOT_SRAM` and `BOOT_QSPI` builds; otherwise `err` |
| `help` | several `help …` lines | |

Replies start with `ok`, `err`, `state`, `mode`, `id`, `cpu` or `help`. In local
mode `set` replies `err local mode: flip SW2 to remote`. Values are printed
with three decimals by hand, because newlib-nano's `printf` has no `%f`, and
parsed by hand, because `strtof` adds about 6 KB of flash.

**Settings.** A pedal adds controls with a few named values (SW1, a
tactile button or footswitch FSW2 that steps through modes, a test switch such
as `match`) as entries in `effect::kSettings` in its `effect.cpp`
(`core/effect.h`), not in `core/`. Each becomes `set <name> <value>`, a
`<name>=<value>` field in `state` (before the `|`, and after it for
hardware ones), and a `help set <name> …` line. SW1 and the buttons are
copied into remote mode like the knobs; `Source::kRemote` settings keep
their initial value in local mode, so a test switch turns itself back on
when SW2 goes to local. The example in
`template/effect.cpp` is a mid-frequency switch on SW1
(`set midf 750|1160|1800`) and a level-matching test switch (`match`).
A `set` with a value that isn't one of the names replies
`err <name> takes <v1>|<v2>|…`.

## Design rules

- **Never block.** libDaisy's `Logger` stalls the main loop once a host has
  opened and closed the port ([libdaisy.md](libdaisy.md#usb-serial-use-remote_serial-not-the-logger)).
  `remote_serial` doesn't: received bytes go into a ring buffer from the
  USB interrupt, `Poll()` assembles lines in the main loop, and `SendLine()`
  uses two transmit buffers (the driver may still own the last one) and
  drops the line after 5 ms if no host is reading.
- **Handle commands in the main loop, never in the audio callback.**
- **Settle before taking over.** Remote mode can't be entered during the
  first 250 audio callbacks (about 0.25 s) after reset. Before that, the pots
  read 0 and the switches read open. Without the wait, and with
  SW2 already on remote at power-up, the remote values started at 0 (all
  knobs 0, effect off). The wait fixed it (checked on hardware, 2026-12-13).
- **`set` waits until the value is in use**: `WaitApplied()` waits for two
  audio callbacks (up to 50 ms).
- **Traffic on the Seed3 user LED.** It lights when a command arrives and
  goes off once the reply is sent, staying on at least 50 ms so a quick
  exchange is visible. A script that polls `get` makes it flicker constantly,
  which looks like the bootloader's pulsing; use `stream` instead. The kit's own LEDs stay free for the effect.
- **SW2's sense** matches SW3's: away from the USB-C ports = local (SW3: on);
  in libDaisy terms `sw2.Pressed()` = local. Soft takeover (a remote value
  wins until the pot moves) was tried first and replaced by the toggle,
  which is simpler to reason about on the bench.

Measured 2026-12-13: a `set` round trip takes about 3 ms;
`stream 50` gave 51 lines in 1 s.

## Other ways to control the pedal

Not built, kept for when USB isn't wanted:

1. **AD2 W2 into the expression jack J6.** A DC level or slow ramp read like
   a pot: one parameter, no protocol. Use a TRS plug with the ring
   unconnected: a TS plug shorts the ring (+5V_A through 100R) to the sleeve.
   The tip is buffered and scaled 0-5 V → 0-3.33 V into D21 (Pedal schematic
   pp. 3-4).
2. **Commands over MIDI IN (J10).** Galvanically isolated by the H11L1
   optocoupler (Pedal schematic p. 2). Use a USB-MIDI cable, or a 3.3 V FTDI
   cable at 31250 baud wired as a MIDI output, and libDaisy's
   `MidiUartHandler` (`hw.midi`) with one CC per parameter, 14-bit for fine
   steps. The isolated fallback if USB noise ever matters.
3. **UART4 on D12 (TX) and D11 (RX).** D12 is the only free pin, D11 is the
   card detect. Needs wires at the Seed3's header pins 13 and 12. Not
   isolated.
4. **SWD memory writes** with a debug probe, once the Seed3's debug header
   pinout is known ([seed3.md](seed3.md#debug-header)). No USB noise.
5. **AD2 digital I/O on the switch lines.** Through about 1 kΩ, open drain,
   in parallel with a switch, to "press" it. A toggle can only be driven
   while it is in its open position. D22 and D23 are not 5 V tolerant; the
   AD2 DIO is 3.3 V.

## USB noise test

Measured 2026-12-13. J3 noise in bypass, no input, compared with USB
cables unplugged and plugged. The first rounds used firmware without a USB
stack (testing only the cable's ground and VBUS paths); the last rounds used
firmware with the CDC port enumerated on J7. Laptop docked throughout. Each
figure is a single 82 ms capture; compare only within this table.

| Condition | 20 Hz-20 kHz rms | 20-200 Hz rms | 61 Hz spur | 25-35 kHz rms | DC |
|-----------|------------------|---------------|------------|---------------|----|
| Both unplugged | 205 µV | 58 µV | -87 dBV | 109 µV | +41.5 mV |
| Seed3's own USB-C plugged | 263 µV | 119 µV | -79 dBV | 221 µV | +34.6 mV |
| Both unplugged (AD2 on another laptop port) | 214 µV | 68 µV | -83 dBV | 114 µV | +40.3 mV |
| J7 plugged, firmware without USB | 209 µV | 61 µV | -86 dBV | 114 µV | +37.7 mV |
| J7 plugged, CDC enumerated, idle | 252 µV | 99 µV | -84 dBV | 260 µV | +30.5 mV |
| J7 plugged, streaming 100 lines/s (about 18 kB/s) | 270 µV | 88 µV | -82 dBV | 230 µV | +29.9 mV |
| Both unplugged, CDC firmware running | 210 µV | 75 µV | -81 dBV | 110 µV | +36.3 mV |

Findings:

- **The Seed3's own port adds hum, even with no USB traffic.** The
  mains-related lines (49, 61, 73, 159, 171 Hz) rise by about 6-8 dB and a
  broad component appears near 30 kHz. A 1 kHz test tone's gain and THD
  don't change.
- **A J7 cable to firmware without USB adds nothing measurable.** J7 also
  ties the kit's ground to the laptop, so the Seed3 port's hum is not simply
  "a second ground path". Cause unknown.
- **An active USB link on J7 adds noise:** a wandering line near 30 kHz
  (29.6-30.1 kHz, -74 to -80 dBV) and about 1.5-2 dB in the audio band. In 30
  repeated captures each, medians were 286 µV unplugged, 377 µV idle and
  419 µV streaming (total AC rms to 50 kHz). Inaudible in use.
- **Rule:** with a test tone, J7 can stay connected (150 mV is about
  -16 dBV against noise near -72 dBV). For noise floors and low-level
  measurements, set the controls over J7, unplug it, then capture.
- **Still to check:** the same comparison through an amp, by ear and
  measured.
