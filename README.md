<p align="center"><img src="docs/flowerbox.svg" alt="A white flowerbox full of smiling daisies" width="100%"></p>

# flowerbox

The shared base of Daisy Seed3 Pedal dev kit projects. Each pedal is its
own repository with flowerbox as its `flowerbox/` submodule
([NEW-PROJECT.md](NEW-PROJECT.md)): it writes only its effect
(`effect.cpp`) and gets firmware that builds and flashes, a remote-control
port that test scripts can drive, AD2 bench tools, and the hardware
knowledge to go with it ([docs/](docs/README.md)). A pedal moves to a newer
flowerbox with `flowerbox/tools/update.sh`.

flowerbox's own build is the pedal template, a clean passthrough: the
guitar on IN LEFT goes to both outputs, whether the effect is on or
bypassed. It is what checks `core/` on hardware.

## Controls

| Control | Function |
|---------|----------|
| Knobs VR1-VR6 | Read and reported as `vr1`…`vr6` (0..1); unused by the passthrough |
| Toggle SW3 | Effect on (lever away from the USB-C ports) / bypass |
| Toggle SW2 | Local (lever away from the USB-C ports) / remote (towards them) |
| LED1 (red) | Lit while the effect is on |
| Seed3 user LED (on the module) | Remote-control traffic: lit while a command is handled (at least 50 ms) |
| SW1, SW4, SW5, FSW1, FSW2 | Free; a pedal declares them as settings (`core/effect.h`) |
| LED2, expression, MIDI | Free; LED2 through `effect::UpdateUi` |

Connections: guitar into IN LEFT (J2). OUT LEFT (J3) and OUT RIGHT (J5)
carry the same signal. Power the kit from a 9 V centre-negative supply on its
barrel jack. Leave the Seed3's own USB-C unplugged except for flashing,
because a cable there adds hum.

## Remote control

Over USB serial on the **kit's USB-C (J7)**. With SW2 on remote, a script
sets the knobs and SW3; the hardware is ignored until SW2 goes back.

| Command | Effect |
|---------|--------|
| `id` | Project name, firmware revision (`git describe`) and build time |
| `mode` | `mode remote` or `mode local` (SW2) |
| `get` | One `state` line: mode, values in effect, physical readings |
| `set <vr1…vr6> <0..1>` | Set a knob (remote mode only) |
| `set fx on\|off` | Effect on / bypass (remote mode only) |
| `set <setting> <value>` | A pedal's settings (none in the passthrough) |
| `stream <0..100>` | `state` lines at that rate (Hz); 0 stops |
| `cpu`, `cpu reset` | Audio callback time in CPU cycles (last, mean, max, the effect's share) and as a load in %; `reset` restarts the max |
| `help` | The command list |

```sh
.venv/bin/python tools/bench/pedal_remote.py get
```

Details and the convention every project keeps to:
[docs/remote-control.md](docs/remote-control.md).

## Build and flash

```sh
tools/setup.sh     # once: submodules, libDaisy + DaisySP, bench venv
make
make program-dfu   # after BOOT + RESET, on the Seed3's own USB-C
```

The closing `Error 74` is normal. Afterwards press RESET to bring J7 back,
and unplug the Seed3's USB-C. Full steps: [docs/flashing.md](docs/flashing.md).

## Layout

| Path | What |
|------|------|
| `core/effect.h` | The interface a pedal implements: knob names, settings, `Init`, `SetParams`, `Process`, `UpdateUi` |
| `core/main.cpp` | Hardware, audio callback, SW2/SW3 and settings handling, LED1 |
| `core/pedal_state.h` | State shared by the audio callback and the remote commands |
| `core/remote_commands.*` | The remote command set |
| `core/remote_serial.*` | Non-blocking line-based USB CDC on J7 |
| `core/version.cpp` | Build id for `id` |
| `pedal.mk` | Build rules a pedal's `Makefile` includes |
| `Makefile` | flowerbox's own build: `template/` as the "flowerbox" firmware |
| `template/` | A new pedal's files: passthrough `effect.cpp`, `Makefile`, README, `CLAUDE.md` |
| `CHANGES.md` | What a pedal must do after moving to a newer flowerbox |
| `lib/` | libDaisy v9.0.0 and DaisySP 599511b (git submodules) |
| `docs/` | Hardware and workflow knowledge, with sources |
| `tools/setup.sh`, `tools/new-project.sh`, `tools/update.sh` | Setup; a new pedal; moving a pedal to a newer flowerbox |
| `tools/bench/` | `scope.py` (Analog Discovery 2), `pedal_remote.py` |
| `bench/` | flowerbox's own captures and `MANIFEST.md` |

## To do

- Make the flowerbox base application smaller. The passthrough already uses
  76% of the 128 KB internal flash, almost all of it libDaisy and the ST
  HAL (USB, SPI, MIDI UART, I2C, QSPI linked whether used or not). Start
  from the breakdown and the options in
  [docs/libdaisy.md, "Footprint"](docs/libdaisy.md#footprint).
- Investigate driving the Seed3's BOOT and RESET from the Analog
  Discovery 2's digital I/O, so a script can enter DFU, flash with
  `make program-dfu`, reset into the new program and measure it with
  `tools/bench/scope.py`: the build-flash-measure loop closed with nobody
  pressing buttons ([docs/flashing.md](docs/flashing.md)). To find out:
  where BOOT and RESET can be reached on the Seed3 or the kit, what drives
  them (active level, existing pull-ups and button circuits) and whether the
  AD2's 3.3 V DIO can drive them safely (open-drain or a series resistor?),
  and how a pin held by the AD2 affects normal boot. If it works, add the
  sequence to `tools/bench/` and document it in `docs/bench.md`.

## Status

- 2026-12-13: flowerbox assembled from Pedal-Overdrive (d3c2255): its
  remote-control design and bench tools, with the overdrive DSP removed.
  `build/flowerbox.bin` 99696 bytes (76% of internal flash).
- 2026-12-13: `tools/new-project.sh Pedal-Test` checked in a scratch
  directory: clone, submodules from GitHub, library build, venv and `make`
  in 1 min 45 s; the binary carries `Pedal-Test` for `id`. An example
  effect in that clone (DaisySP `Tremolo`, LGPL `Tone`, a 4 s `DelayLine`
  in SDRAM with `DSY_SDRAM_BSS`) built at 105208 bytes. Neither flashed.
- 2026-12-13 21:09: 37a28ca flashed over ROM DFU (usual `Error 74`). J7
  failed to enumerate until RESET was pressed, as documented. After RESET:
  `id` reports `flowerbox 37a28ca`; `mode`, `get` and `help` work; `set
  fx on|off` and `set vr1` take effect (seen in `get`), out-of-range values,
  unknown names and bad `fx` arguments get `err`; a `set` round trip
  including the client's start-up took 78 ms.
- 2026-12-13 21:10, 1 kHz 150 mV into J2, J3 measured with fx off and fx
  on (set over J7, J7 connected): both gain +0.12 dB, THD 0.10% / 0.09%
  (H2-H5 at -66 to -74 dBc), peaks +153/-153 mV, DC +10 mV. Identical
  within the setup's floor, and the same gain as Pedal-Overdrive's bypass
  (+0.11 to +0.12 dB, THD 0.07-0.08%). The DC offset at J3 has fallen
  further, from +40 to +57 mV earlier the same day.
  [`bench/2026-12-13-2110-j3-fx-off-1khz-150mv.csv`](bench/2026-12-13-2110-j3-fx-off-1khz-150mv.csv)
  ([plot](bench/2026-12-13-2110-j3-fx-off-1khz-150mv.png)),
  [`bench/2026-12-13-2110-j3-fx-on-1khz-150mv.csv`](bench/2026-12-13-2110-j3-fx-on-1khz-150mv.csv)
  ([plot](bench/2026-12-13-2110-j3-fx-on-1khz-150mv.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-13, user, after the 21:10 captures: LED1 works and the Seed3
  user LED blinks on remote commands; a guitar sounds the same with the
  effect on and off. flowerbox 37a28ca is verified on hardware.
- 2026-12-14 18:50: bench moved to one USB-C hub (AD2, the Seed3's own
  USB-C and J7; user). 35d3b96 flashed over ROM DFU through the hub (usual
  `Error 74`); after RESET (user) `id` reports `flowerbox 35d3b96`, `get`
  works, SW2 on local.
- 2026-12-14 18:52, J3 noise with W1 off, everything on the hub, J7
  enumerated and idle, fx on: median of 30 captures 213 µV rms in
  20 Hz-20 kHz, 49 µV in 20-200 Hz, 61 Hz at -95 dBV, 108 µV in
  25-35 kHz. That is the "both unplugged" level of the 2026-12-13 USB noise
  test (205 µV / 58 µV / -87 dBV / 109 µV), without the hum the Seed3's
  own port added then or J7's 30 kHz line. New: lines at 44.2-44.7 kHz
  (-86 to -89 dBV, source unknown) raise the total to 50 kHz to 367 µV
  (286 µV unplugged then). DC -13.8 mV, the first negative offset seen at
  J3. A 1 kHz 150 mV check right after: gain +0.12 dB, THD 0.07%.
  Laptop docked, the Seed3's own USB-C still plugged, AD2 on USB power
  only (user, 2026-12-14, after the captures).
  [`bench/2026-12-14-1852-j3-noise-hub.csv`](bench/2026-12-14-1852-j3-noise-hub.csv)
  ([plot](bench/2026-12-14-1852-j3-noise-hub.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-14 18:59, the same test after the user re-attached the AD2's
  power supply and replugged its USB. The AD2's Auxiliary Monitor still
  read 0.000 V / 0.000 A (USB 4.61-4.64 V, 0.33-0.34 A), so the supply was
  not in use. Medians of 30: 214 µV in 20 Hz-20 kHz, 48 µV in 20-200 Hz,
  61 Hz at -97 dBV, 106 µV in 25-35 kHz, total to 50 kHz 355 µV; the
  44-46 kHz lines remain. Same as 18:52. 1 kHz check: +0.11 dB, THD 0.08%.
  [`bench/2026-12-14-1859-j3-noise-hub-ad2-aux.csv`](bench/2026-12-14-1859-j3-noise-hub-ad2-aux.csv)
  ([plot](bench/2026-12-14-1859-j3-noise-hub-ad2-aux.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-14 19:38: db65c03 (core/, pedal.mk, settings in `core/effect.h`;
  passthrough 101060 bytes, 77%) flashed over ROM DFU (usual `Error 74`);
  J7 back after RESET (user). LED1 works (user, after the flash). Over J7: `id`
  reports `flowerbox db65c03`; `mode`, `get` and `help` unchanged in form
  (no settings declared); `set` refused in local mode; after the user
  flipped SW2 (about 19:44) `mode remote`, `set vr1`, `set fx on|off` work, and
  out-of-range or non-numeric knob values, a bad `fx` argument, unknown
  names and an unknown command get `err`. 1 kHz 150 mV into J2, J3 with
  J7 connected: local bypass +0.11 dB, THD 0.07%; remote fx on +0.11 dB,
  THD 0.07%; remote fx off +0.12 dB, THD 0.07%; peaks +/-153 mV, DC +5 mV.
  The same as 37a28ca at 21:10 on 2026-12-13. Settings, `UpdateUi` and
  SW1/footswitch reading were not exercised (the passthrough declares
  none). Not listened to with a guitar.
  [`bench/2026-12-14-1943-j3-fx-off-1khz-150mv.csv`](bench/2026-12-14-1943-j3-fx-off-1khz-150mv.csv)
  ([plot](bench/2026-12-14-1943-j3-fx-off-1khz-150mv.png)),
  [`bench/2026-12-14-1945-j3-fx-on-1khz-150mv.csv`](bench/2026-12-14-1945-j3-fx-on-1khz-150mv.csv)
  ([plot](bench/2026-12-14-1945-j3-fx-on-1khz-150mv.png)),
  [`bench/2026-12-14-1945-j3-fx-off-1khz-150mv-remote.csv`](bench/2026-12-14-1945-j3-fx-off-1khz-150mv-remote.csv)
  ([plot](bench/2026-12-14-1945-j3-fx-off-1khz-150mv-remote.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-15 07:42: 0a649b7 (control reading moved from `AudioCallback`
  into `ReadControls()`; 101076 bytes, 77%) flashed and reset by the user,
  board in remote mode (user). Over J7: `id` reports `flowerbox 0a649b7`,
  `mode remote`; `set vr1 0.25` shows in `get` while the physical knob
  reads 0.499. 1 kHz 150 mV into J2, J3 with J7 connected, VR1 stepped
  0 to 1 in 6 steps over J7 with fx on (the passthrough has no drive
  knob, so VR1 stands in for one): every step +0.20 dB, THD 0.06-0.08%,
  peaks +154/-154 mV, DC +5 mV, so no change across the sweep, as
  expected. fx off over J7: +0.20 dB, THD 0.06%. Gain is 0.09 dB above
  db65c03 on 2026-12-14 (+0.11 dB) through the same firmware path: the
  first capture with the probes on the wires of cut guitar-cable ends in
  J2/J3 instead of clipped to the jacks (changed late on 2026-12-14,
  user; docs/bench.md "Standard setup"). Treated as the new setup's
  baseline, not investigated further. Local mode, physical knobs and SW2
  switching not exercised this time.
  [`bench/2026-12-15-0742-j3-param-vr1-readcontrols.csv`](bench/2026-12-15-0742-j3-param-vr1-readcontrols.csv)
  ([plot](bench/2026-12-15-0742-j3-param-vr1-readcontrols.png)),
  [`bench/2026-12-15-0742-j3-fx-off-1khz-150mv-readcontrols.csv`](bench/2026-12-15-0742-j3-fx-off-1khz-150mv-readcontrols.csv)
  ([plot](bench/2026-12-15-0742-j3-fx-off-1khz-150mv-readcontrols.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-15 16:50: e22778a (`cpu` command, audio callback timed with DWT
  `CYCCNT`; 101656 bytes, 78%) flashed over ROM DFU after BOOT+RESET
  (user; usual `Error 74`), J7 back after RESET (user). `id` reports
  `flowerbox e22778a`, board in remote mode. The counter runs: `cpu`
  gives the passthrough callback 2226-2369 cycles per block, mean 2258-2267
  (0.47% load), the effect's share (`SetParams` + `Process`) 983, maximum
  2985 since boot and 2345-2474 after `cpu reset`. `period` read
  479,729-479,915 cycles, about 0.03% under the nominal 480,000. Streaming
  `state` at 100 Hz for 5 s (501 lines) and 200 `get` commands in a row
  raised the maximum by at most 60 cycles. `cpu reset`, `cpu foo` (`err`),
  `set vr1`, `set fx on|off`, a bad knob value, an unknown command and
  `help` all behave as specified. 1 kHz 150 mV into J2, J3 with J7
  connected, fx on over J7: +0.21 dB, THD 0.08%, peaks +154/-154 mV,
  DC +1 mV, the same as 0a649b7 at 07:42 (+0.20 dB, 0.06-0.08%). The
  manifest row carries the `cpu` line. Local mode not exercised.
  [`bench/2026-12-15-1650-j3-fx-on-1khz-150mv-cpu.csv`](bench/2026-12-15-1650-j3-fx-on-1khz-150mv-cpu.csv)
  ([plot](bench/2026-12-15-1650-j3-fx-on-1khz-150mv-cpu.png)),
  [manifest](bench/MANIFEST.md).
