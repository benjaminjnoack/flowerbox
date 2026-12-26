# flowerbox status

The dated log of what was tried on hardware, oldest first: the firmware
commit, what was tried and what happened, with links to the captures in
[bench/](bench/MANIFEST.md).

- 2026-12-13: flowerbox assembled: passthrough firmware with remote control,
  bench tools and docs.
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
  within the setup's floor, and the same gain as bypass measured
  earlier the same day (+0.11 to +0.12 dB, THD 0.07-0.08%). The DC offset
  at J3 has fallen further, from +40 to +57 mV earlier the same day.
  [`bench/2026-12-13-2110-j3-fx-off-1khz-150mv.csv`](bench/2026-12-13-2110-j3-fx-off-1khz-150mv.csv)
  ([plot](bench/2026-12-13-2110-j3-fx-off-1khz-150mv.png)),
  [`bench/2026-12-13-2110-j3-fx-on-1khz-150mv.csv`](bench/2026-12-13-2110-j3-fx-on-1khz-150mv.csv)
  ([plot](bench/2026-12-13-2110-j3-fx-on-1khz-150mv.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-13, user, after the 21:10 captures: LED1 works and the
  [Seed3](https://daisy.audio/products/seed3)
  user LED blinks on remote commands; a guitar sounds the same with the
  effect on and off. flowerbox 37a28ca is verified on hardware.
- 2026-12-14 18:50: bench moved to one USB-C hub
  ([AD2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/),
  the Seed3's own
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
- 2026-12-25 08:35-09:20: **Daisy Bootloader reinstalled, and the factory
  self-test program still runs.** `dsy_bootloader_v6_4-extdfu-2000ms.bin`
  (`make program-boot` with that `BOOT_BIN`) flashed over ROM DFU, usual
  `Error 74`. After RESET the USER LED pulsed, then the factory program
  started: USER LED and LED1 blinking, LED2 cycling red, green, blue (user).
  J7 showed the bootloader (`0483:df11` "Daisy Bootloader") for about 2 s,
  then `0483:4009` "Daisy" / "Seed" with its JSON readings. So the many ROM
  DFU flashes since 2026-12-12 left QSPI alone. In an amp's FX loop it
  played an extremely loud tone (user). On the bench, with no input, J3
  carries a steady **440 Hz sine at 1.51 V peak** (1.07 V rms), about half
  of full scale and 20 dB above normal playing level (150 mV peak). A
  1.7 kHz, 150 mV tone into J2 does not reach J3 (below 0.1 mV; the same
  leads passed flowerbox's 1 kHz at 09:21). So this program generates
  its own test tone and can't be used for the FX-loop comparison. **NEVER
  put it in an FX loop again:** "police siren loud" (user).
  [`bench/2026-12-25-0916-j3-factory-demo-no-input.csv`](bench/2026-12-25-0916-j3-factory-demo-no-input.csv)
  ([plot](bench/2026-12-25-0916-j3-factory-demo-no-input.png)),
  [`bench/2026-12-25-0916-j3-factory-demo-1700hz-150mv.csv`](bench/2026-12-25-0916-j3-factory-demo-1700hz-150mv.csv)
  ([plot](bench/2026-12-25-0916-j3-factory-demo-1700hz-150mv.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-25 09:21-09:24: **flowerbox runs under the Daisy Bootloader**, from
  SRAM and from QSPI. 01bd3fe built with `APP_TYPE=BOOT_SRAM` (101840 bytes,
  21% of 480 KB; 66 KB of DTCM) flashed over J7 after RESET, then BOOT during
  the pulsing (user). This overwrote the factory program. The first try found
  the board in the ROM's DFU instead and flashed nothing. J7 came back by
  itself: `id` reports `app=sram`, and `get`, `set`, `cpu`, `help` and a bad
  knob value behave as before. **Reflashing without buttons works:**
  `bootloader`, `make program-dfu`, new program answering on J7, SRAM to QSPI
  and back, about 5 s for the second. 1 kHz 150 mV into J2, J3 with J7
  connected, fx on and off: +0.21 dB, THD 0.07-0.08% from both, the same as
  e22778a from internal flash. `cpu`: SRAM 2192-2250 cycles average, 2549
  longest; QSPI 2489-2532 average, 7710 longest. The QSPI build's `id` says
  `-dirty` only because the captures weren't committed yet. Controls (SRAM
  build): SW2 switches local/remote, and LED1 follows SW3, also after power
  was removed and restored (user). The J7 log shows two restarts, at about
  09:23:16 and 09:23:40, the same build starting by itself both times; it
  shows SW3 working before and after the first, and no SW3 movement after the
  second. Not tried on hardware: the `bootloader` command's refusal in a
  `BOOT_NONE` build. Left on the board: the Daisy Bootloader with 01bd3fe as
  `BOOT_SRAM`.
  [SRAM, fx on](bench/2026-12-25-0921-j3-fx-on-1khz-150mv-boot-sram.png),
  [SRAM, fx off](bench/2026-12-25-0921-j3-fx-off-1khz-150mv-boot-sram.png),
  [QSPI, fx on](bench/2026-12-25-0921-j3-fx-on-1khz-150mv-boot-qspi.png),
  [QSPI, fx off](bench/2026-12-25-0921-j3-fx-off-1khz-150mv-boot-qspi.png),
  [manifest](bench/MANIFEST.md).
- 2026-12-25 13:45-14:00, with daisy-driver (its `STATUS.md`): `bootloader`
  followed by `make program-dfu` replaced flowerbox's `BOOT_SRAM` build with
  daisy-driver's, no buttons. Later daisy-driver's internal-flash build
  (87b9ab6, flowerbox 2cbeaa3) went on over ROM DFU, and there `bootloader`
  is refused with `err` and the program keeps running: the check left open
  above. Internal flash and SRAM measured the same. The board no longer has
  the Daisy Bootloader; `make program-boot` puts it back.
- 2026-12-25 14:08-14:10: **build-flash-measure loop closed, no buttons.**
  Daisy Bootloader v6.4 extdfu-2000ms reinstalled over ROM DFU (user entered
  DFU, then RESET); daisy-driver's SRAM build, still in QSPI, started by
  itself. Then three rounds from a script, 24 s in all: build, `bootloader`,
  `make program-dfu`, wait for J7, `id`, capture. Two temporary builds of the
  passthrough scaled its output by 0.5 and 0.25 and read -5.83 and -11.86 dB
  (expected -5.82 and -11.84, from bypass's +0.20 dB; not saved). The third
  put on 75b9bd1, the first default (SRAM) build: +0.20 dB, THD 0.08%, `cpu`
  mean 2197, max 2579. Flash and restart took 4.1-4.3 s each. Left on the
  board: the bootloader with 75b9bd1.
  [`bench/2026-12-25-1410-j3-fx-on-1khz-150mv-default-sram.csv`](bench/2026-12-25-1410-j3-fx-on-1khz-150mv-default-sram.csv)
  ([plot](bench/2026-12-25-1410-j3-fx-on-1khz-150mv-default-sram.png)),
  [manifest](bench/MANIFEST.md).
- 2026-12-25 14:48-15:00: **bench tests added: `make flash`, `make test`**
  (`docs/testing.md`). Everything over J7, no buttons, SW2 on remote.
  `core/` unchanged. `make test` on 8791cd4: 26 passed in 19 s after a 3.8 s
  flash. Bypass +0.20 dB, THD 0.08%, J3 noise 0.21 mV rms in 20 Hz-20 kHz
  with W1 off; effect on, the same within 0.001 dB, response relative to
  bypass -0.02 to +0.03 dB; load 0.47%. Five `test-only` runs before it all
  passed.
  - **The tests can fail:** builds with the effect scaled by 0.9, bypass
    scaled by 0.9 (both read about -0.72 dB) and the knob range check
    removed each failed the tests meant to catch them (not committed).
  - **Refused with the reason:** a `-dirty` build, changed `core/` files,
    another project's firmware, the AD2 in use, `APP_TYPE=BOOT_NONE`. Ctrl-C
    put the controls back.
  - A new pedal from `tools/new-project.sh` passed its 22 tests, and
    verb-garden 72e1674 the 21 shared ones (peak load 54%).
  - Not tried: SW2 on local, and the probes off or reversed. Hand controls,
    LEDs, a cold start and a guitar were not checked.
  Left on the board: verb-garden 72e1674.
  [`bench/2026-12-25-1457-test-results.csv`](bench/2026-12-25-1457-test-results.csv),
  [manifest](bench/MANIFEST.md).
- 2026-12-26 17:55-18:00: **safety check before the amp's FX loop, and a
  first look at its 1 kHz tone.** Standard setup, J7 connected, no amp.
  - 24a889f flashed over J7. `make test`: 26 passed; again after the
    experiment below, `test-only`: 25 passed, 1 skipped (needs a fresh start).
  - No input: within 1.4 mV peak in the captures, fx on or off, and 1.5 mV
    while fx and the knobs were switched for 5 s. 150 mV in gives 154 mV peak
    out, 700 mV gives 716 mV: unity, fx on or off.
  - **Line at the audio block rate.** Before the flash, verb-garden 84c55e0 in
    bypass (49% load) had a small excess at 1 kHz, about 30 µV peak; the
    passthrough (0.5%) had none above 6 µV. Builds of the passthrough with a
    busy loop and other block sizes then moved the line with the block rate:
    48 samples 1 kHz (35 µV at 45% load), 96 samples 500 Hz and 1500 Hz, 24
    samples 2 kHz. No line at low load in any of them, J7 connected
    throughout, so it isn't the USB frame rate.
  - One flash of a diagnostic build came up with garbled USB names, as
    verb-garden saw the same day; the firmware answered on `/dev/ttyACM0`.
  Not checked: the amp's loop itself, J5, power on and off, local mode (SW2),
  J7 unplugged. Left on the board: 24a889f.
  [tests](bench/2026-12-26-1756-test-results.csv),
  [no input, fx off](bench/2026-12-26-1800-j3-fx-off-no-input.png),
  [fx on](bench/2026-12-26-1800-j3-fx-on-no-input.png),
  [150 mV, fx off](bench/2026-12-26-1800-j3-fx-off-1khz-150mv.png),
  [fx on](bench/2026-12-26-1800-j3-fx-on-1khz-150mv.png),
  [700 mV](bench/2026-12-26-1800-j3-fx-on-1khz-700mv.png),
  [block-rate line](bench/2026-12-26-1758-j3-block-rate-line-vs-load.png),
  [manifest](bench/MANIFEST.md).
