# Measuring the pedal on the bench

How a flowerbox project measures its audio path with the Analog Discovery 2
(AD2) and keeps the records.
Tools: [tools/bench/](../tools/bench/README.md).

## Equipment

The bench this was developed on (inventory as of 2026-12-13). Check with the
person at the bench before assuming any of it, and update this table when it
changes.

| Tool | Use it for | Host software | Status |
|------|------------|---------------|--------|
| Digilent Analog Discovery 2 + Discovery BNC adapter (Rev C) | Tone in, scope out: gain, THD, noise, DC, frequency response | Digilent WaveForms 3.25.1 (+ Adept runtime); its SDK `libdwf.so` drives `tools/bench/scope.py` | In use |
| STLINK-V3MINIE, Segger J-Link EDU | SWD debug and flashing | OpenOCD / J-Link software not installed | Blocked: the Seed3 debug header isn't fitted and its pinout is unknown ([seed3.md](seed3.md#debug-header)) |
| Saleae Logic Pro 8 | Decode UART, I2C, SPI, SAI, MIDI; switch and LED timing | Logic 2 not installed | Available |
| FTDI TTL-232R cables (3.3 V) and breakouts (set the jumper to 3.3 V) | A text log on D12 (UART4_TX) if USB is unwanted | kernel `ftdi_sio` | Available; D12 is reached only at the Seed3's header pin 13 |

Host: `arm-none-eabi-gcc`, `gdb-multiarch` and `dfu-util` installed; the user
is in `dialout`.

### Which tool for which question

| Question | Reach for |
|----------|-----------|
| What does the audio look like; gain, distortion, noise | AD2: `scope.py capture` / `watch` |
| How does a parameter change the sound | `scope.py param` (needs remote control) |
| EQ and filter curves | `scope.py response` (multitone vs bypass) |
| Level matching (effect vs dry loudness) | AD2: the same tone in, compare output rms |
| Set controls from a script | J7 remote control ([remote-control.md](remote-control.md)) |
| Is a bus or protocol right (MIDI, SAI frames) | Logic Pro 8 |
| Crashes, hard faults, register values | A debug probe, once the header is fitted |

## AD2 BNC adapter jumpers

Each jumper is a 1x3 header; "top" is the pin nearest the BNC side (BNC
adapter schematic 500-263 Rev C.0 p. 1).

| Jumper | Channel | Top–centre | Centre–bottom |
|--------|---------|------------|---------------|
| JP2 | Scope CH1 | DC coupled | AC coupled through 0.1 µF |
| JP3 | Scope CH2 | DC coupled | AC coupled through 0.1 µF |
| JP4 | AWG W1 | 0 Ω | 49.9 Ω in series |
| JP5 | AWG W2 | 0 Ω | 49.9 Ω in series |

**For the Pedal kit: JP4 0 Ω, JP2/JP3 DC.** The kit's jacks are already
AC-coupled (10 µF at each input; 10 µF and a 10K load at each output, Pedal
schematic p. 4), so the adapter's coupling capacitor would only add a second
high-pass. The scope inputs are single-ended: the BNC shells go to the AD2's
ground. Loopback-checked W1 → CH1 at 1 kHz and 10 mV (user, 2026-12-13).

## Standard setup

This is what "standard" means in a manifest's Setup column (the
`scope.py --setup` default):

- BNC adapter: JP4 (W1) 0 Ω, JP2/JP3 (CH1/CH2) DC.
- W1 to **J2** (IN LEFT) and CH1 to **J3** (OUT LEFT), each through a
  **BNC-to-TS cable** (since 2026-12-31, user). CH2 unused, or on the input
  with `--ch2-ref` for gain and phase against the real input. Leave the
  cables slack so they don't pull on the AD2 or its USB cable: it dropped off
  USB while they were being flexed, probably because of the improvised USB
  patch cable it was on (user, 2026-12-31, flowerbox `STATUS.md`).
- From the evening of 2026-12-14 until 2026-12-31 the leads were the AD2's
  probes (×1) on two ends of a cut-up TRS guitar cable (a "TRS breakout")
  plugged into the jacks: probe tip on the tip wire, grabber on the sleeve
  wire. The BNC-to-TS cables measure the same: gain within 0.03 dB at 1 kHz,
  response within -0.02 to +0.04 dB from 24 Hz to 20 kHz, noise and THD
  unchanged (lotus `bench/2026-12-31-1408-j3-bypass-response-bnc-ts-vs-old-leads.csv`),
  so captures from both can be compared. On the old leads' input end the
  ring wire was twisted in with the sleeve wire, left from profiling a pedal
  that switches its power through the input ring; J2's ring is not
  connected, so this made no difference
  ([pedal-kit.md](pedal-kit.md#audio-path)).
- Until the evening of 2026-12-14 the probes were clipped onto the
  outside of the jacks instead. The gain read against W1 is about
  0.09 dB higher with the cable ends (+0.20 dB against +0.11 dB in
  passthrough, 1 kHz 150 mV), with distortion unchanged. Compare gain
  only between captures taken the same way, or use `--ch2-ref`. The
  change came between the last capture with the clips (20:41 on
  2026-12-14) and the start of a BOSS OD-3 profile at 22:14 the same
  evening, for which the cable ends were made (user, 2026-12-15).
- Kit on the 9 V barrel jack. The **Seed3's own USB-C unplugged**. The kit's
  J7 unplugged too, unless controls are set over it (working rules). No amp.
- **Laptop on battery, undocked.** On a USB-C dock that supplied power,
  ethernet and a hub, the trace was visibly noisy (sharp spikes, ±20 mV vs
  ±7 mV peaks at 10 MHz sampling), though the audio-band noise was the
  same (user and measurement, 2026-12-13).

## Guitar rig

When the pedal is in the guitar rig rather than on the bench, unless a record
says otherwise (user, 2026-12-26):

- Power: one output of an MXR M239 Mini Iso-Brick (5 isolated outputs).
- No USB connected, neither J7 nor the Seed3's own port.

## Working rules

- **The Seed3's own USB-C is for flashing only.** A cable on it doubles the
  20-200 Hz noise at J3 and raises the 61 Hz line about 8 dB, even with
  firmware that has no USB stack ([remote-control.md](remote-control.md#usb-noise-test)).
- **Set the controls over J7, then unplug it, before measuring noise.** An
  active USB link on J7 adds a line near 30 kHz and about 1.5-2 dB of
  audio-band noise. With a test tone, J7 can stay connected.
- **Know the floors:**
  - The AD2's own noise, with the probe shorted at J3, 5 V range: 102 µV rms
    in 20 Hz-20 kHz, with spurs near -90 dBV at 24-183 Hz; 0.38 mV rms in
    200 kHz-1 MHz with peaks at 189/379/568 kHz; DC -0.3 mV.
  - The kit in bypass: 139-154 µV rms in 20 Hz-20 kHz.
  - THD in bypass reads about 0.07-0.08% (harmonics about -68 dBc or
    lower). That is this setup's floor, so THD differences below about 0.1%
    mean little.
  - At low input levels (20 mV) THD is mostly noise: harmonics near
    -80 dBV against a -34 dBV tone read as about 1%.
- **J3 carries a DC offset** of tens of mV (+57 mV down to +10 mV over one day), falling over hours. This
  is the output capacitor, not the firmware ([pedal-kit.md](pedal-kit.md#on-the-bench)).
- **Measure from a script, not by turning knobs.** A knob's position isn't
  recorded and can't be repeated. Over the remote port, settings are exact,
  and `scope.py` writes the values in effect into each manifest row,
  with the audio callback's cycle counts (`cpu`).
- **Close WaveForms before running `scope.py`:** only one program can hold
  the AD2.
- **Don't let the computer sleep during a long run.** `scope.py` and the
  bench tests keep it awake while they run; run any other long job under
  [`awake.py`](../tools/bench/README.md#awakepy). Leave the lid open.

## Record-keeping

- Every screenshot or instrument file taken while measuring (scope
  screenshots, WaveForms workspaces and exports, logic-analyser captures)
  goes in `bench/`, named `YYYY-MM-DD-HHMM-<what>-<condition>.<ext>`. Use the
  time the instrument shows, or the file time when there is none, e.g.
  `2026-12-13-0920-j3-bypass-1khz-150mv-docked.png`.
- Each file gets a row in `bench/MANIFEST.md` giving the firmware commit; the
  instrument and its settings; what is connected where (probe tips and
  grounds, jumpers, ×1/×10); the kit's and laptop's power and USB state; the
  signal; and what the capture shows, with the user's or our reading of it,
  saying which. Mark anything not recorded at the time as such.
- Commit the capture and its manifest row together, and link the capture
  from the `STATUS.md` entry it supports.
- Prefer `scope.py` to screenshots: it saves the data and writes the
  manifest row itself, with the firmware revision the pedal reports over
  J7 when the remote port is connected.
- If a capture lands elsewhere (WaveForms saves `default.dwf3work` in the
  current directory), move it into `bench/` and add its row.
- Hardware facts learned from a measurement go into `docs/` (usually
  [pedal-kit.md](pedal-kit.md)), citing the capture by project and path.

## What `scope.py` reports

- **DC:** the mean of the capture.
- **pk +/-:** peaks about the DC level. Unequal peaks mean asymmetric
  clipping.
- **fund, gain:** the fundamental's amplitude from the spectrum, and its
  ratio to the W1 setting (or to CH2 with `--ch2-ref`). The SDK amplitude is
  taken as volts peak: bypass reads +0.11 to +0.12 dB, which fits.
- **THD, H2, H3…:** harmonics up to 20 kHz relative to the fundamental. More
  even (H2, H4) than odd harmonics means asymmetric clipping.
- The tone is snapped to an FFT bin (1 kHz becomes 1000.98 Hz at the default
  100 kHz / 8192 samples), with a Blackman-Harris window.
- **Below about 200 Hz, pass `--fs 10000`.** At the default 12.2 Hz bins,
  the window's main lobe swamps the harmonics of a low tone. An 82 Hz
  tone (snapped to 85.45 Hz) read 14% THD in bypass and 50% through an
  effect. At `--fs 10000` (1.2 Hz bins) the same signals read 0.07%
  (oshibana `bench/2026-12-16-2037-j3-schpf-*-82hz-150mv-fs10k`,
  2026-12-16). Gain and amplitude are right either way.
- Noise bands quoted in these docs (20-200 Hz, 25-35 kHz…) come from
  brick-wall FFT band filters on the saved CSVs. Different methods give
  different absolute figures, so compare only within one table.

## Frequency response

`scope.py response` plays about 67 sines from 24 Hz to 20 kHz at once.

- Each tone sits on an exact FFT bin, with Schroeder phases for a low crest
  factor. One 4096-sample W1 period at 50 kS/s is exactly one 8192-sample
  capture at 100 kHz, so no window is needed.
- It reports each tone's level with the effect on relative to the same
  stimulus with the effect off (`set fx off`). That cancels the codec, the
  kit's analog stages and the AD2. At 150 mV peak, each tone is about 5.7 mV.

Why a multitone:

- **A single tone can't show an EQ curve through a level follower.** DaisySP's
  `Balance` (or any automatic level matching) brings a single tone back to the
  input level whatever the filter did.
- **Switch the follower off while measuring.** The multitone's envelope
  repeats at 12.2 Hz, and `Balance`'s 10 Hz follower tracks it. Tones more
  than about 15 dB down read up to 11 dB off the model, differently each run.
  With the follower off (`set match off`), the same filter matched DaisySP's
  model to within 0.1 dB down to -20 dB and 0.5 dB at 30 dB down
  (daisy-driver facb221, 2026-12-25). Give any firmware with a level follower
  or compressor this test switch.
- **Keep the nonlinear stages linear.** Measure filters with drive at 0 dB
  gain.
- `sweep` (stepped sine) is fine for paths without level-dependent gain.

## Open ideas, not yet done

- Polarity from input to output: CH2 on J2 with `--ch2-ref`. The analog
  stages invert twice each way; the firmware path hasn't been checked.
- J5 (OUT RIGHT): offset and noise.
- The source of the 30 kHz line with USB active, and of the 250-290 kHz
  noise.
- Boot time to first audio. (CPU load per audio block: the `cpu` remote
  command, [libdaisy.md](libdaisy.md#runtime-notes).)
