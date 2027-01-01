# The Seed3 Pedal dev kit

The carrier board the Seed3 plugs into: knobs, switches, LEDs, jacks, power,
and which Seed3 pins each uses. Then what firmware sees, and what was
observed on the bench. Source short names are defined in
[sources.md](sources.md).

## Pin map

From the Pedal schematic Rev3 (pp. 2-5) and the Pedal pinout sheet v1.0.0.
The two agree on every pin except D11 ([errata.md](errata.md) E3). Net names
are the schematic's. `libDaisy member` is what `daisy::pedal_devkit::Hardware`
calls it (libDaisy `src/pedal_devkit.cpp:5-46`; [libdaisy.md](libdaisy.md)).

| Function | Schematic part | Net | Daisy pin (STM32) | libDaisy member | Notes |
|----------|----------------|-----|-------------------|-----------------|-------|
| Audio in L / R | J2 / J4 | CODEC_IN_L / _R | Seed3 pins 16 / 17 | `in[0]` / `in[1]` | 1 MΩ input buffer; see "Audio path" |
| Audio out L / R | J3 / J5 | CODEC_OUT_L / _R | Seed3 pins 18 / 19 | `out[0]` / `out[1]` | |
| Pots 1-6 | VR1-VR6 (10K B) | POT_1-POT_6 | D15-D20 (PC0, PA3, PB1, PA7, PA6, PC1) | `pot[0]`-`pot[5]` | 0 to +3V3_A. Two rows of three, VR1-VR3 above VR4-VR6 (Pedal pinout sheet v1.0.0) |
| Expression pedal | J6 (TRS) | ADC_EXPRESSION | D21 (PC4) | `expression` | Ring = +5V_A via 100R, tip = wiper; buffered and scaled 0-5 V → 0-3.33 V |
| Footswitch 1 / 2 | FSW_1 / FSW_2 | GPIO_FSW_1 / _2 | D10 (PB5) / D23 (PA4) | `fsw_1` / `fsw_2` | To GND when pressed |
| Tactile button | SW4 | TAC_SW4 | D0 (PB12) | `sw4` | To GND when pressed |
| Tactile button | SW5 | TAC_SW5 | D28 (PA2) | `sw5` | To GND when pressed |
| Toggle ON-OFF-ON | SW1 | TOG_SW1_A / _B | D8 (PG11) / D7 (PG10) | `sw1` (`Switch3`) | Each end pulls one pin to GND; centre neither |
| Toggle ON-ON | SW2 | TOG_SW2 | D9 (PB4) | `sw2` | GND in one position, open in the other. flowerbox: local/remote |
| Toggle ON-ON | SW3 | TOG_SW3 | D22 (PA5) | `sw3` | As SW2. flowerbox: effect on/bypass, with FSW1 |
| LED, red | LED1, R43 1K | LED_MONO_1 | D24 (PA1) | `led1` | Active high |
| LED, RGB (common cathode) | LED2, 2K each | LED_R / _G / _B | D25 (PA0) / D27 (PG9) / D26 (PD11) | `led2` | Active high; `RgbLed::Init` order is R, G, B |
| MIDI out (DIN) | J11 | MIDI_TX | D13 (PB6) | `midi` | USART1 TX, via R59 10R at 3.3 V |
| MIDI in (DIN, H11L1 opto) | J10 | MIDI_RX | D14 (PB7) | `midi` | USART1 RX |
| MIDI thru (DIN) | J1 | from MIDI_RX | (D14 signal) | | Hardware thru, an output |
| microSD CK, CMD, D0-D3 | U7 | SDMMC_* | D6, D5, D4, D3, D2, D1 | | 47K pull-ups on CMD and D0-D3 |
| microSD card detect | U7 CD | SDMMC_DETECT | D11 (PB8) | `sd_detect` | No external pull-up; libDaisy uses the internal one, low = card in (not checked on hardware) |
| Kit USB-C (data only) | J7, ESD U14 | USB_OTG_HS_N / _P | D29 (PB14) / D30 (PB15) | | libDaisy's `FS_EXTERNAL` port; VBUS powers nothing |
| Seed3 user LED | on the Seed3 | | PC7 | `seed.SetLed()` | Red, lit when high (Seed3 DS p. 37). flowerbox: remote traffic |

STM32 pins are from Seed3 DS p. 6 Table 2.

- **Unused:** only **D12** (Seed3 pin 13; PB9, I2C1_SDA / UART4_TX) is
  unconnected (Pedal schematic p. 2). The pinout sheet also calls D11
  unused, but the schematic wires it to the card detect.
- **Not 5 V tolerant** (Seed3 DS p. 4): D17 (POT_3), D18 (POT_4), D21
  (ADC_EXPRESSION), D22 (TOG_SW3), D23 (GPIO_FSW_2). All are used at 3.3 V
  or less on the kit.
- **Switch designators differ** between the schematic and the pinout sheet's
  PCB render (toggles SW1/SW2/SW6 and tactile SW3/SW4 on the render). The
  Daisy pin for each function agrees. These docs use the schematic's names
  ([errata.md](errata.md) E4).

## Power

- **Barrel jack only: 9 V DC, centre-negative**, a standard guitar-pedal
  supply. 9 V is the bench owner's statement (2026-12-06) and matches the
  schematic's +9V rail names; no kit document seen states the rating.
  Centre-negative is from the J8 symbol, whose centre pin goes to GND
  (Pedal schematic p. 5).
- A reversed supply is blocked by series diode D5 (NSR1020MW2T3G in the
  schematic; the Rev4 BOM lists a B5817WS, [errata.md](errata.md) E10).
- The input is filtered into +9V_A (audio op-amps), DSY_VIN (Seed3 VIN, pin
  39) and an LP2985-5.0 linear regulator for +5V / +5V_A. +3V3 and +3V3_A
  come from the Seed3's own regulators (pins 38 and 21) (Pedal schematic
  p. 5).
- **The kit's USB-C (J7) does not power the kit:** its VBUS goes only to the
  ESD part U14 (Pedal schematic p. 2). The audio stages need the barrel jack.
- Seed3 VIN range: +4 V to +17 V (Seed3 DS p. 7 Table 3).

## Audio path

All from Pedal schematic p. 4 unless stated.

- **Input (J2 → Seed3 pin 16):** 10 µF coupling cap, 1 MΩ bias resistor to
  AREF_AUDIO_IN_BIAS (so the input impedance is about 1 MΩ), a unity-gain
  OPA1652 buffer, a 3K3/4K7 divider (gain about 0.59; the sheet notes
  "G=0.58"), then an inverting OPA1652 stage at -1 (10K / 10K ∥ 270 pF), into
  the codec through 100R with 33 nF to GND.
- **Output (Seed3 pin 18 → J3):** 10 µF coupling cap, inverting OPA1652 stage
  (15K in, 33K ∥ 100 pF feedback, gain -2.2), 100R, then **C42 10 µF** in
  series with **R77 10K** to GND at the jack. J5 uses C6/R14.
- **Bias:** AREF_AUDIO_IN_BIAS is +9V_A halved by 10K/10K and buffered by an
  MCP6002, about 4.5 V. The op-amps run from +9V_A.
- **Polarity:** the analog stages invert twice in each direction; the
  firmware path's polarity has not been checked.
- **Mono effects:** put the guitar in IN LEFT (J2, `in[0]`) and write both
  `out[0]` and `out[1]`. With nothing plugged into J4, its tip is held to
  GND through 10K (Pedal schematic p. 3), so `in[1]` is silence, not a copy.
- **The audio jacks are mono:** J2-J5 are switched 1/4" jacks, but only tip
  and sleeve are wired. Sleeve is GND; ring and the ring and sleeve normals
  are not connected. On J2/J4 the tip normal goes to GND through R64/R65
  10K; on J3/J5 it is not connected (Pedal schematic p. 3). A TRS plug's
  ring is left open, so a cable with ring tied to sleeve changes nothing.
  Only J6 (expression) uses its ring, for +5V_A through R46 100R.
- **Seed3 limits:** audio inputs ±1.8 V, AC-coupled; outputs 0 dBFS at
  1 Vrms (Seed3 DS pp. 4, 7). The kit's stages scale around this; measured
  end to end, bypass is unity (below).
- **The codec** (TAC5242) is configured by pin straps on the Seed3, which no
  published document shows ([seed3.md](seed3.md#audio)). So the guitar's
  level relative to digital full scale is known only from measurement.
- **Measured full scale: 0 dBFS in the firmware is about 2.94 V peak at
  J2.** A 1 kHz tone at 150 mV peak, the bench standard for normal
  playing, reads -25.9 dBFS (peak) at `in[0]`. That's 0.5 V at -15.4 dBFS
  and 0.7 V at -12.5 dBFS. The figure comes from a compressor's static curve
  on oshibana bee3392 (`bench/2026-12-16-2034-j3-param-sustain-ratio*`,
  `bench/2026-12-16-2035-j3-static-*`, 2026-12-16), consistent to 0.1 dB
  across three ratios. It fits the analog path: 2.94 V × 0.59 (the input
  divider) = 1.73 V at the Seed3 pin, against its ±1.8 V input range.
  Since bypass is unity end to end, the output's full scale at J3 is about
  the same, which fits 1 Vrms × 2.2 (the output stage) = 3.1 V peak. Not
  checked: whether the input clips before 0 dBFS.

## Controls in firmware

Found while building on libDaisy's Pedal class (libDaisy v9.0.0).

- **Knobs:** `hw.pot[n]` is VR(n+1), read 0..1 (`src/pedal_devkit.h:26`;
  checked against the template's printout, user, 2026-12-12). The
  `AnalogControl`s are set up for 1000 Hz updates (`src/pedal_devkit.cpp:31-33`),
  which matches one `UpdateAllControls()` per audio block at 48 kHz / 48
  samples.
- **ON-ON toggles (SW2 on D9, SW3 on D22):** `Switch::Pressed()` is true when
  the pin is pulled to GND (`src/hid/switch.cpp:13-16`, `40-41`). The
  template prints that as "R" (`src/pedal_devkit.cpp:73-76`). **Pressed =
  lever away from the USB-C ports** (user, 2026-12-13, for SW3). SW2 reads
  the same way: remote mode works with that sense (2026-12-13). Check a
  new toggle's direction with the person at the bench before relying on it.
- **ON-OFF-ON toggle SW1:** `Switch3` on D7/D8, commented "wired opposite
  from expected" (`src/pedal_devkit.cpp:8`). `POS_LEFT` = D7 low,
  `POS_RIGHT` = D8 low, centre = neither (`src/hid/switch3.h:12-16`, `29-35`);
  the template prints them as "L" / "C" / "R". **`POS_LEFT` = lever towards
  the USB-C ports, `POS_RIGHT` = lever away from them**, towards the knobs
  (user, 2026-12-15, on verb-garden a368240: LED2 showed the setting's
  index 0 with the lever towards the USB-C ports, 1 in the centre, 2 away).
- **Controls read wrong for a moment after reset.** In the first audio
  callbacks, the pots read 0 and the switches read open until the ADC and
  debouncing settle. Firmware that latches control values at startup must
  wait: firmware that copied them at once got all knobs 0 and the effect
  off. Waiting 250 callbacks (about 0.25 s) fixed it (checked on hardware
  2026-12-13). The exact settling time was not
  measured. flowerbox's `core/main.cpp` waits 250 callbacks.
- **Seed3 user LED:** `hw.seed.SetLed()` drives PC7, lit when high (Seed3 DS
  p. 37; libDaisy `src/daisy_seed.cpp:5-6`). It is free for status;
  flowerbox lights it while a remote command is handled.
- **Footswitches and tactile buttons** are momentary: use `RisingEdge()` to
  toggle a state. Footswitch 1 toggling bypass, with LED1, worked
  (2026-12-12).
- **Effect on/off in flowerbox:** each press of FSW1 switches it; moving SW3
  sets it to the lever's position; the last action wins. `core/main.cpp`
  doesn't use `RisingEdge()` alone for these, because it is true again after a
  single open reading of a closed contact (`src/hid/switch.h:65`, `state_ ==
  0x7f`), and `Pressed()` drops out for 8 readings (`:74`). It keeps its own
  state, which changes only after 7 equal readings.

## As shipped (user observations, 2026-12-12)

Seen on one kit with the Seed3 fitted at the factory, on the barrel jack,
J7 connected to a Linux laptop.

- **Factory self-test program.** A Daisy Bootloader application in the
  Seed3's QSPI flash runs at power-up. On J7 it enumerates as `0483:4009`
  ("Daisy" / "Seed"), a composite of USB Audio, USB MIDI and a CDC serial
  port that sends one JSON line of control readings about every 34 ms.
- **NEVER put the factory program in an amp's FX loop, or into an amp at
  all.** It plays a constant 440 Hz sine at 1.51 V peak on J3, with or
  without input: about 20 dB above normal playing level (150 mV peak), and
  about half of full scale. It does not pass J2 through
  (`bench/2026-12-25-0916-j3-factory-demo-*`). In the FX loop of the user's
  amp it was "police siren loud" (user, 2026-12-25): a loop's return feeds
  the power amp, so the preamp's gain and any volume control before the loop
  don't turn it down. Measure an unknown program at J3 before connecting it
  to an amp.
- **Output level into an amp: measure at J3 first, whatever the amp's
  volume.** Firmware can put out full scale, about 2.9 V peak ("Measured
  full scale" above): 26 dB above normal playing level (150 mV peak) and
  6 dB above the factory program's tone. On 2026-12-26 an overdrive with up
  to 60 dB of gain had its level matching switched off over J7, in front of
  a 35 W solid-state amp with the master at about 8:00, with a guitar
  plugged in and held, not played: "insanely loud distortion", like a
  Marshall stack at 10, when the amp was unmuted (user). The level at J3
  wasn't measured.
- **Restarting sends full-scale bursts to J3: have the amp off first.**
  Flashing over J7, with its two restarts, gave bursts of at least 2.78 V
  (up to about 0.5 ms each) and, when the firmware started, a swing from
  -2.76 V to +0.54 V over about 0.3 s (daisy-driver 441c4d4, 2026-12-26,
  its `bench/2026-12-26-1301-j3-flash-restart-bursts.png`). The scope's range
  probably clipped them. Power on and off were not measured; assume the same.
- **Daisy Bootloader.** Press RESET, then BOOT within the 2.5 s grace period
  (Daisy docs: bootloader). It appears on J7 (not the Seed3's own port) as
  `0483:df11` "Electrosmith" / "Daisy Bootloader", with the QSPI flash at
  0x90000000 as its DFU target.
- **DFU upload does not read the QSPI flash back** (the same 4096-byte block
  repeats), so the factory program can't be backed up that way.
- **Flashing over ROM DFU replaces the Daisy Bootloader** in internal flash
  ([flashing.md](flashing.md)). The factory program stayed in QSPI and
  ran again once a Daisy Bootloader was reinstalled (2026-12-25). It was then
  overwritten by flowerbox, with no backup, so this kit no longer has it.

## On the bench

Kit on the barrel jack, Analog Discovery 2 tone into J2, scope on J3
([bench.md](bench.md) "Standard setup"). Firmware in bypass
(output = dry input), 2026-12-13.

- **Bypass is unity gain:** 1 kHz at 150 mV peak passes J2 → J3 at +0.11 to
  +0.12 dB, with 0.07-0.08% THD. That THD is this setup's floor. With the
  probes on cable ends in the jacks (from 2026-12-14 evening, bench.md
  "Standard setup") the same path reads +0.20 dB, THD 0.06-0.08%
  (flowerbox 0a649b7, 2026-12-15 07:42).
- **J3 carries a DC offset of about +40 to +57 mV**, falling slowly over
  hours, with or without input. The scope reads 0 V with its probe shorted
  at J3, so the offset is on the jack. Likely leakage through C42, a 10 µF
  aluminium electrolytic (Panasonic EEEFK1C100R, Pedal BOM Rev4), which has
  the op-amp's ~4.5 V on one side and R77 10K to GND on the other: 57.5 mV /
  10 kΩ ≈ 5.75 µA. Not verified. Harmless to an amp. J5 not measured.
  Later the same day it was lower still: +10 mV at 21:10 (flowerbox
  37a28ca, `bench/2026-12-13-2110-*`), consistent with leakage that keeps
  falling.
- **Noise at J3, bypass, no input:** 139-154 µV rms in 20 Hz-20 kHz, against
  an AD2 floor of 102 µV rms, so the pedal adds roughly 100 µV rms. Above
  audio: about 1.4 mV rms at 250-290 kHz, source unknown, inaudible.
- **Processor load leaves a line on J3 at the audio block rate.** With
  48-sample blocks and a loop burning 45% of each block it is 35 µV peak at
  1 kHz; with 96 samples 17 µV at 500 Hz, with 24 samples 23 µV at 2 kHz. At
  0.5% load it is lost in the noise. Audio code was a plain bypass each time
  (`bench/2026-12-26-1758-j3-block-rate-line-vs-load.*`). The path from the
  processor to J3 is not known. In an amp's FX loop, bursts of SDRAM work
  are heard as a loud tone ([fx-loop-tone.md](fx-loop-tone.md)).
- **A cable on the Seed3's own USB-C adds hum**, even with firmware that has
  no USB stack: 20-200 Hz noise about doubles and the 61 Hz line rises about
  8 dB. A cable on J7 to such firmware adds nothing measurable. Through an
  amp, the Seed3's cable was heard as "digital" noise (user, 2026-12-12).
  **Use the Seed3's own USB-C only for flashing.**
- **An active USB link on J7 adds a little noise:** a wandering line near
  30 kHz and about 1.5-2 dB in the audio band; streaming adds at most 1 dB
  more. Set controls over J7, then unplug it, before measuring noise
  ([remote-control.md](remote-control.md#usb-noise-test)).
- **libDaisy's `FS_EXTERNAL` USB runs on J7.** A program calling
  `UsbHandle::Init(UsbHandle::FS_EXTERNAL)` enumerates on J7 as `0483:5740`
  "Electrosmith" / "Daisy Seed External", serial 386132703831 (the same
  serial the Seed3's own port reports), as a CDC ACM port
  (2026-12-13).
- **J7 needs RESET after a ROM DFU flash** (seen several times, 2026-12-13).
  While the Seed3 sits in the ROM bootloader, the laptop sees J7 as a
  low-speed device that doesn't answer ("device descriptor read/64, error
  -71", then "unable to enumerate USB device") and does not retry when the
  flashed program starts its USB. One press of RESET (or re-plugging J7)
  brings it up. The Seed3's own cable is not involved. Why J7 looks like a
  low-speed device in that state is not known.
- **The laptop's USB-C dock adds spikes** to AD2 traces (±20 mV vs ±7 mV peaks
  at 10 MHz sampling) but not audio-band noise. Measure on battery,
  undocked ([bench.md](bench.md)).

## Effects tried on this kit

2026-12-12 to 2026-12-13 (user): a soft-clip overdrive with level
matching, tight/tone/mid EQ and a dry/wet mix. Played through a
Squier Stratocaster into an Orange Crush 35RT, and in a pedalboard after
other BOSS pedals: no audible noise, no perceptible delay. Lessons that
apply to any effect:

- A distortion's raw output is far louder than the dry guitar (about 5% of
  a 0-1 level knob matched it). Level matching with DaisySP's `Balance` plus
  a ±12 dB trim fixed it ([daisysp.md](daisysp.md)).
- Run the effect during bypass too, so filters and followers are settled
  when it is switched on.
