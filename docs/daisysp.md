# DaisySP for guitar effects

DaisySP is Daisy's DSP library (`lib/DaisySP` at 599511b, with the LGPL part
in `lib/DaisySP/DaisySP-LGPL` at c89d380). `#include "daisysp.h"`, then
`using namespace daisysp;`. Paths below are inside `lib/DaisySP`.

## LGPL modules

Some modules live in `DaisySP-LGPL/` and are under the LGPL rather than
DaisySP's MIT licence. To use one, set `USE_DAISYSP_LGPL = 1` in the Makefile
(libDaisy `core/Makefile:150-154`, `263-265` add the include and library
paths). They include `Allpass`, `ATone`, `Balance`, `Biquad`, `Bitcrush`,
`BlOsc`, `Comb`, `Compressor`, `Jitter`, `Line`, `MoogLadder`, `NlFilt`,
`Pluck`, `Port`, `ReverbSc` and `Tone`: the 16 that DaisyExamples' demos
build with the flag. Mind the LGPL's terms if the firmware is distributed.

## Effects that take audio

DaisyExamples (728e93d) has one demo per module in `seed/DSP/`. **None of
them reads the audio input**: each makes its own test signal. To use one on
a guitar, replace the test signal with `in` and call the module from
`effect::Process()`. Signatures are from DaisySP 599511b. "LGPL" = needs
`USE_DAISYSP_LGPL = 1`.

| Class | Signature | LGPL | Notes for guitar |
|-------|-----------|------|------------------|
| `Allpass` | `float Process(float in)` (`DaisySP-LGPL/Source/Filters/allpass.h:44`) | yes | Building block for phasers and reverbs |
| `ATone` (high-pass) | `float Process(float &in)` (`DaisySP-LGPL/Source/Filters/atone.h:33`) | yes | Bass cut. Takes a reference: pass a variable. See quirks below |
| `Autowah` | `float Process(float in)` (`Source/Effects/autowah.h:38`) | no | Has its own envelope follower; demo: level .1, dry/wet 100, wah 1 |
| `Balance` | `float Process(float sig, float comp)` (`DaisySP-LGPL/Source/Dynamics/balance.h:32`) | yes | Scales `sig` to the RMS level of `comp`: level matching (below) |
| `Biquad` (low-pass) | `float Process(float in)` (`DaisySP-LGPL/Source/Filters/biquad.h:33`) | yes | Tone or resonant filter |
| `Bitcrush` | `float Process(float in)` (`DaisySP-LGPL/Source/Effects/bitcrush.h:32`) | yes | Lo-fi |
| `Chorus` | `float Process(float in)` (`Source/Effects/chorus.h:107`), then `GetLeft()` / `GetRight()` | no | Mono in, stereo out: `GetLeft()` to `out[0]`, `GetRight()` to `out[1]` |
| `Comb` | `float Process(float in)` (`DaisySP-LGPL/Source/Filters/comb.h:35`) | yes | Metallic resonance |
| `Compressor` | `float Process(float in)` / `Process(float in, float key)` (`DaisySP-LGPL/Source/Dynamics/compressor.h:47`, `53`) | yes | Use the one-argument form for a guitar compressor. Demo: threshold -64, ratio 2, attack 0.005, release 0.125 |
| `CrossFade` | `float Process(float &in1, float &in2)` (`Source/Dynamics/crossfade.h:62`) | no | Dry/wet mix; references, pass variables |
| `DcBlock` | `float Process(float in)` (`Source/Utility/dcblock.h:30`) | no | Remove DC, e.g. after asymmetric clipping |
| `Decimator` | `float Process(float input)` (`Source/Effects/decimator.h:31`) | no | Sample-rate and bit reduction |
| `DelayLine<float, N>` | `Write()`, `Read()` (template) | no | Echo. 0.75 s at 48 kHz = 36000 floats = 144 KB of SRAM; longer goes in SDRAM |
| `Flanger` | `float Process(float in)` (`Source/Effects/flanger.h:37`) | no | One is enough for mono |
| `MoogLadder` | `float Process(float in)` (`DaisySP-LGPL/Source/Filters/moogladder.h:32`) | yes | Resonant low-pass; with an envelope, a filter wah |
| `NlFilt` | `void ProcessBlock(float *in, float *out, size_t size)` (`DaisySP-LGPL/Source/Filters/nlfilt.h:40`) | yes | Block-based |
| `Overdrive` | `float Process(float in)` (`Source/Effects/overdrive.h:40`) | no | See quirks: its drive curve wastes most of the knob |
| `Phaser` | `float Process(float in)` (`Source/Effects/phaser.h:104`) | no | Demo frequency 500 Hz |
| `PitchShifter` | `float Process(float &in)` (`Source/Effects/pitchshifter.h:91`) | no | Reference, pass a variable |
| `ReverbSc` | `int Process(const float &in1, const float &in2, float *out1, float *out2)` (`DaisySP-LGPL/Source/Effects/reverbsc.h:46`) | yes | Stereo in/out: feed the guitar to both. About 386 KB of RAM (98936 floats, `reverbsc.h:13`, `67`); see "Memory" |
| `SampleRateReducer` | `float Process(float in)` (`Source/Effects/sampleratereducer.h:40`) | no | Lo-fi |
| `Svf` | `void Process(float in)` (`Source/Filters/svf.h:40`), then `Low()`, `High()`, `Band()`, `Notch()` | no | State-variable filter |
| `Tone` (low-pass) | `float Process(float in)` (`DaisySP-LGPL/Source/Filters/tone.h:33`) | yes | Treble cut; accurate (below) |
| `Tremolo` | `float Process(float in)` (`Source/Effects/tremolo.h:44`) | no | Rate and depth on two knobs |
| `Resonator` | `float Process(const float in)` (`Source/PhysicalModeling/resonator.h:146-149`) | no | Experimental: the guitar excites a resonant body |

Also useful as building blocks: `Oscillator` (LFOs), `AdEnv`/`Adsr`,
`Metro`, `Phasor`, `Port` (slew, LGPL), `Line` (LGPL), `SmoothRandomGenerator`,
and the generators (drums, `Pluck`, `String`, `ModalVoice`, FM, noise),
which can be mixed in with the guitar. There is no envelope follower module
apart from the one inside `Autowah`, and **no peaking/parametric EQ** (see
below).

## Adapting a demo

Start from flowerbox, not from the demo. The demo uses `DaisySeed` and has
no knobs. In `effect.cpp`:

```cpp
#include "daisysp.h"
using namespace daisysp;

static Tremolo trem;

void Init(float sample_rate) { trem.Init(sample_rate); }
void SetParams(const Params& p)
{
    trem.SetFreq(1.0f + 9.0f * p.knob[0]); // VR1: rate 1-10 Hz
    trem.SetDepth(p.knob[1]);              // VR2: depth
}
float Process(float in) { return trem.Process(in); }
```

Check each setter's range in its header before mapping a knob to it. Most
take frequencies in Hz and amounts 0..1. Knobs that set frequencies or gains
usually feel right on a logarithmic or dB scale, for example
`lo * powf(hi / lo, knob)` and `powf(10.0f, db / 20.0f)`.

DaisySP's demos call `hw.SetAudioBlockSize(4)`. flowerbox keeps 48, which the
knob filters are tuned for ([libdaisy.md](libdaisy.md)).

## Quirks found by measurement

Measured on the Pedal kit with daisy-driver facb221 (2026-12-25) unless a
line says otherwise, using the method in [bench.md](bench.md).

### Overdrive: most of `SetDrive`'s range is wasted

`Overdrive::Process` is `SoftClip(pre_gain_ * in) * post_gain_`
(`Source/Effects/overdrive.cpp:12-16`). `SoftClip` is `x(27 + x²)/(27 + 9x²)`,
clamped to ±1 beyond ±3 (`Source/Utility/dsp.h:236-250`). `SetDrive(drive)`
maps 0..1 to a pre-gain of -34 dB at 0.02, -1.3 dB at 0.3, +27.6 dB at 0.5,
+56.2 dB at 0.8 and +69.7 dB at 1 (`overdrive.cpp:18-30`). At drive 0 the
pre-gain is 0, which gives silence.

- The distortion depends only on pre-gain × input level. 1% THD sits at
  about +1 dB of (pre-gain + input in dBV), and 30% at about +22 dB.
- So the knob does almost nothing below 0.3 and is saturated above about
  0.8: clean to saturated takes only 0.14-0.23 of the travel (computed from
  the two figures above for inputs from 1 V down to 20 mV; a sweep on
  2026-12-13 agreed).
- **What worked:** call `SoftClip(gain * in)` directly, with `gain` linear in
  dB from 0 to +60 dB over the knob. Clean to saturated then takes about
  0.35 of the travel at every input level.
- `post_gain_` only compensates loudness. Drop it if a level follower
  comes after.

### Balance: a fixed 10 Hz follower

`Balance::Process(sig, comp)` scales `sig` to the RMS level of `comp` with
two one-pole power followers (`DaisySP-LGPL/Source/Dynamics/balance.cpp:18-56`).

- **`SetCutoff()` does nothing.** `Init()` computes the filters from a 10 Hz
  cutoff (`balance.cpp:7-16`); `SetCutoff()` stores a new value without
  recomputing them (`balance.h:40`).
- **As level matching it works well.** Use the effect output as `sig` and the
  dry guitar as `comp`. The gain stayed within -0.73 to
  0 dB of bypass across all drive settings and inputs from 20 mV to 1 V,
  and it was "really nice and predictable" to play (user, 2026-12-13).
- **It flattens measurements.** A single test tone always comes back at the
  input level, and a multitone whose envelope repeats near 10 Hz is
  gain-modulated. Give the firmware a test switch (`set match off`) that
  bypasses it while measuring ([bench.md](bench.md#frequency-response)).
- Run it during bypass too, so it is settled when the effect is switched on.

### ATone (high-pass): the corner lands high

First-order (6 dB/octave), from Csound's `atone`
(`DaisySP-LGPL/Source/Filters/atone.cpp:19-31`). Its coefficient uses the
formula that is exact for a one-pole low-pass, which only approximates the
high-pass corner. Measured -3 dB points: 43 / 89 / 188 / 405 / 903 Hz for
nominal 42 / 87 / 183 / 383 / 800 Hz. `Process(float &in)` and
`SetFreq(float &freq)` take non-const references (`atone.h:33`, `:38`).

### Tone (low-pass): accurate

First-order, the same formula, exact here
(`DaisySP-LGPL/Source/Filters/tone.cpp:20-33`). Measured corners landed on
the nominal frequencies (795 Hz to 11.98 kHz), within 0.13 dB of the model.
Being first order, it is gentle: at 800 Hz it is only -8.6 dB at 2 kHz, and
at 12 kHz it is -2.4 dB at 10 kHz.

### No peaking EQ

The RBJ "Audio EQ Cookbook" peaking biquad fills the gap: a class of about
35 lines in transposed direct form II. It measured within 0.07 dB of the
model. Q 1.4 gives about one octave at half gain; at Q 0.7 (1.9 octaves),
three mid frequencies 0.63 octave apart overlap heavily.

## Memory

- Delay lines and buffers default to the 512 KB SRAM. A build of the
  Pedal-DevKit-Template plus `ReverbSc` used 450328 B of SRAM (86%), so a
  reverb and a long delay won't both fit there.
- Put large buffers in the 64 MB SDRAM with `DSY_SDRAM_BSS`, and clear them
  in `Init()` ([seed3.md](seed3.md#memory)). For a `DelayLine` that means a
  static instance: `static DelayLine<float, 48000 * 4> DSY_SDRAM_BSS delay;`.
  This works on the kit ([seed3.md](seed3.md#memory)), but can put a tone
  into an amp's FX loop ([fx-loop-tone.md](fx-loop-tone.md)).
- **CPU:** `ReverbSc` in SDRAM, a Dattorro plate (about 36000 floats in
  SRAM) and a 100-allpass spring model running together, with tight,
  tone and a pre-delay, took 37.6% of the block on average and 44% at
  peak (`cpu`, verb-garden a425d05, 2026-12-15). Not split per module.
- Flash is the tighter limit: see [libdaisy.md](libdaisy.md#footprint).

## Level

How loud a guitar is relative to the codec's full scale is known only from
measurement, since the codec's gain is set by undocumented straps. The
measured figure is that 150 mV peak at J2 reads about -26 dBFS
([pedal-kit.md](pedal-kit.md#audio-path)), which leaves about 26 dB of
headroom above normal playing. Effects that add gain (distortion, compression, resonant filters) are
easiest to tame with level matching (`Balance`) and a trim knob. The bench
standard is 150 mV peak for normal playing and 0.5-0.7 V for a hard attack
([bench.md](bench.md)).
