# The 1 kHz tone in an amp's FX loop

**Writing a pedal that works on the SDRAM?** Define `effect::SpreadWork()` to
return true and go to [What this means for a
pedal](#what-this-means-for-a-pedal). The rest is the story and the evidence:
how a digital reverb pedal put a 1 kHz whine into a guitar amp, how the cause
was found, and how it was fixed without changing the sound of the reverb. The
fix is in flowerbox's `core/`, for every pedal.

**In short**

- **Problem:** in the amp's FX loop, the pedal added a constant tone of about
  1 kHz, even when bypassed.
- **Cause:** the reverb did all its work on the external memory (SDRAM) in one
  burst per millisecond. A thousand bursts a second is a 1 kHz rhythm, and
  some of it reached the audio.
- **Fix:** do the same work in 48 small slices, evenly over each millisecond.
  It costs 1 ms of extra delay.
- **Result:** at the pedal's output the 1 kHz line fell from 27 µV to below
  the 2 µV that can be told from noise, and in the amp the tone was gone.

![The unwanted line at 1 kHz](images/problem-spectrum.png)

*The problem: the bypassed pedal's output with nothing playing. Measured
2026-12-28 on the old firmware.*

## What was heard

The pedal is [verb-garden](https://github.com/benjaminjnoack/verb-garden), a
mono guitar reverb with hall, plate and spring types. It runs on a [Daisy
Seed3](https://daisy.audio/products/seed3) in the [Seed3 Pedal dev
kit](https://daisy.audio/products/seed3-development-kit-pedal). The player
reported, on 2026-12-15 and again on 2026-12-26:

| Where | Tone? |
|---|---|
| In the amp's FX loop, effect on | Yes, constant, about 1 kHz by ear |
| In the amp's FX loop, bypassed | Yes, the same |
| In front of the amp instead of in the loop | No |
| A BOSS pedal in the same loop | No |

The pedal had an isolated power supply and no USB cable
([bench.md](bench.md#guitar-rig)), so neither a shared supply nor a computer
explained it.

## Why 1 kHz, and why bypass didn't help

The pedal handles sound in **blocks**. The converter collects 48 samples, the
processor is interrupted and works on all 48, and then it waits for the next
block. At 48,000 samples a second that makes 1000 blocks a second.

The old firmware needed about 49% of each millisecond, so it worked flat out
for half a millisecond, then sat nearly idle for the other half. Bypass here
is done in software: the reverb keeps running so that switching it on is
smooth, and only its output is ignored. The rhythm was therefore the same in
bypass.

![One burst per block against 48 slices](images/burst-vs-spread.svg)

*To scale from the average load measured on each firmware, 49.0% and 49.7%.
The individual slices are drawn equal; they weren't timed one by one.*

A reverb also needs seconds of stored sound. The hall, the plate and the
pre-delay keep theirs in the **SDRAM**, a separate memory chip beside the
processor. That turned out to matter more than the processor's own work.

## Tracking it down

Each step changed one thing. For the listening tests, every build's output
was first measured on the bench to be safe for the amp
([testing.md](testing.md), and the safety rules in `CLAUDE.md`). All of this
happened on 2026-12-26, with flowerbox's plain passthrough given artificial
work.

1. **The line follows the block rate** (bench). With the processor kept about
   45% busy, 48-sample blocks gave a line at 1 kHz, 96-sample blocks one at
   500 Hz, and 24-sample blocks one at 2 kHz (35, 17 and 23 µV peak). With no
   extra work there was no line.
2. **No work, no tone** (amp). The plain passthrough was silent in the loop.
3. **Processor work alone is faint** (amp). A knob set how long the processor
   was busy. The tone came and went with it, strongest near half, as an on/off
   pattern's base frequency is. But it was "just the faintest whine", far
   quieter than the reverb's.
4. **SDRAM bursts are loud** (amp). A switch then chose where the same
   arithmetic was done:

   | Work | Heard in the FX loop |
   |---|---|
   | None | No tone |
   | Memory inside the chip, one burst per block | Very faint |
   | SDRAM, one burst per block | "A monster, immediately noticable tone" |
   | The same SDRAM work, 48 slices per block | Very faint |

So the loud tone needed both things: the SDRAM, and one burst per block. The
last row was also the first sign of a fix.

The test program of step 4 was rebuilt and measured again for this document:

![Four kinds of work](images/cause-spectrum.png)

*Bench, 2026-12-28, work set to about 40% of each block. Only the SDRAM bursts
make clear lines, at 1 kHz and its multiples. The small line near 3.03 kHz is
in every state, even with no extra work. It isn't a multiple of the block
rate, and its source is not known.*

The two days agree on what matters, but not on the levels. At 1 kHz the SDRAM
bursts read 36 µV on 2026-12-26 and 100 µV on 2026-12-28. The chip-memory
bursts read 21 µV on the first day and about 3 µV, barely above noise, on the
second. Why is not known.

**NEVER use the kit's factory program for this kind of comparison:** it plays
its own dangerously loud tone
([pedal-kit.md](pedal-kit.md#as-shipped-user-observations-2026-12-12)).

## The fix

**Keep the blocks, spread the work.** The block interrupt now only exchanges
samples with the converter and reads the controls. A hardware timer then runs
the reverb for one sample at a time, 48 times per block. The rhythm of the
work moves to about 48 kHz. Simplified from
[`core/main.cpp`](../core/main.cpp):

```cpp
// Once per block (1 kHz): exchange samples, then let the timer work
void SpreadCallback(in, out, size)
{
    for(size_t i = 0; i < size; i++)
        out[0][i] = out[1][i] = sp_out[i]; // finished during the last block
    for(size_t i = 0; i < size; i++)
        sp_in[i] = in[0][i];
    sp_pos = 0;
}

// Timer, every 9900 processor cycles (a sample lasts 10,000)
void Slice(void*)
{
    if(sp_pos >= 48)
        return;
    const float wet = effect::Process(sp_in[sp_pos]);
    sp_out[sp_pos]  = sp_on ? wet : sp_in[sp_pos];
    sp_pos++;
}
```

The timer runs 1% fast so that the last slice is done before the next block
arrives. In the pedal itself the change is one function in `effect.cpp`:

```cpp
bool SpreadWork()
{
    return true;
}
```

**What it costs:** 1 ms more delay from input to output, by design (not
measured), and under 1% more processor load. The reverb code is unchanged.

### Smaller audio blocks don't work

Tried first, on 2026-12-26: 2 samples per callback, so that the bursts repeat
at 24 kHz, above hearing. verb-garden came out badly distorted (8% THD). A
block of n samples has only n - 1 samples' time: a busy loop in the passthrough
corrupted the audio from between 47 and 51% of the block at 2 samples, 71 and
75% at 4, and 82 and 87% at 6. The probable reason is that the codec's
transmitter fetches ahead of the callback; not checked. verb-garden averages
50% but single 4-sample blocks took up to 72%, so 4 (12 kHz) worked with no
margin, and 6 would leave a rhythm at 8 kHz. The attempt's code was not kept.

## Proof

### On the bench

Three builds, the same settings, the same cables, bypassed, no input:

![Before, spreading switched off, after](images/before-after-spectrum.png)

The middle one is the important control. It is release 1.0.0 with that one
function returning `false`, and the line comes back. So it is the spreading
that removes it, not some other difference between the old firmware and the
release.

| Firmware | 1 kHz line, bypassed | 1 kHz line, effect on |
|---|---|---|
| Before (84c55e0) | 27.2 µV | 21.6 µV |
| 1.0.0, spreading switched off | 25.1 µV | 22.5 µV |
| **After (1.0.0)** | **1.0 µV, in the noise** | **1.9 µV, at the edge of the noise** |
| Before, measured again at the end | 25.5 µV | not measured |

*Peak values over the whole 20 s record, which lets in less noise than the
5 s pieces in the plots, so they read slightly lower. Noise alone stays below
about 2 µV in 95% of the places around 1 kHz.*

Averaging the 20,000 blocks of a record cancels the noise and leaves only what
repeats in every block:

![The averaged block](images/averaged-block.png)

Before, the output steps between two levels and spends about half of each
block at each, which matches a processor that is busy for 49% of it. After,
the step is gone. Two short blips per block remain. They are up to about
20 µV high but so brief that they carry almost nothing at 1 kHz.

verb-garden 1.0.0 also passed its bench tests the same day: 47 passed and
1 was skipped (it needs a fresh start). They cover level, distortion, noise
and decay times. No block was finished late.

### In the amp

On 2026-12-26 the player put the spread build in the amp's FX loop and played
for a long time: **the tone was gone.** "It works wonderfully."

That is the proof that counts. The bench alone could not have settled it,
because 27 µV is very little: normal playing is about 150 mV, over 5000 times
more. In the first round of tests the loud SDRAM bursts read only 1.7 times
the faint chip-memory bursts, while in the loop they were worlds apart.

## What isn't known

- **How the bursts get into the amp's sound.** The best guess is the ground
  loop made by the FX loop's two cables, which the bench doesn't reproduce.
  That would explain both the faint line on the bench and the silence in
  front of the amp. It hasn't been tested. A test: lift the sleeve at one end
  of one loop cable, with the amp off while changing it. Never lift the amp's
  mains earth.
- **How loud the tone was in the loop, and its exact frequency there.** It was
  heard, never recorded.
- **The amp's settings** in the listening tests.

## What this means for a pedal

- **If a pedal works on the SDRAM, define `effect::SpreadWork()`** to return
  true ([`core/effect.h`](../core/effect.h)). `core/` then calls `Process()`
  once per sample from a timer, evenly over the block. It adds 1 ms of delay.
  Check `late=0` in the `cpu` reply; `make test` does.
- Suspect a tone at sample rate ÷ block size. If changing the block size moves
  it, it comes from the rhythm of the work.
- A clean bench measurement doesn't rule the tone out. Listen in an FX loop
  too, not only in front of an amp, and only after the safety check.
- Keeping the busiest buffers in internal memory should help too. Not tried.

Pedals that use it, as of 2026-12-30: verb-garden,
[perennial](https://github.com/benjaminjnoack/perennial) and
[lotus](https://github.com/benjaminjnoack/lotus), all with delay lines in the
SDRAM. Only verb-garden was compared with and without it.

## Repeating the measurements

The figures and tables dated 2026-12-28 were measured with verb-garden's
script and are kept in its `bench/`; those of 2026-12-26 are in flowerbox's.

**Setup:** an Analog Discovery 2 on the pedal's left output, its generator
connected to the input but off. USB for remote control stayed connected in
every state, and no amp was connected. The line isn't USB's own 1 kHz rhythm:
it was there or not depending on the firmware, with the same cable in place.

**Method:** 20 s records at 100,000 samples a second, analysed by
[`bench/block_rate_lines.py`](https://github.com/benjaminjnoack/verb-garden/blob/main/bench/block_rate_lines.py),
which explains the details. An ordinary 82 ms capture is too short to show the
line.

**Settings:** hall, pre-delay off, all six knobs at 0.5.

**Builds:**

| Build | Source |
|---|---|
| Before | verb-garden commit `84c55e0`, the last one flashed before the 2026-12-26 report |
| After | verb-garden tag `v1.0.0`, built from source |
| Spreading switched off | verb-garden `v1.0.0` with `SpreadWork()` in `effect.cpp` returning `false` |
| Artificial work | flowerbox `24a889f` with [this patch](../bench/2026-12-26-1830-sw1-load.patch), knob 1 at 0.5. A test program, not kept in `core/` or `template/` |

**Data:** [summary](https://github.com/benjaminjnoack/verb-garden/blob/main/bench/2026-12-28-0745-j3-tone-summary.csv) (the
levels from 2026-12-28, with firmware and settings),
[spectra](https://github.com/benjaminjnoack/verb-garden/blob/main/bench/2026-12-28-0745-j3-tone-spectra.csv),
[averaged blocks](https://github.com/benjaminjnoack/verb-garden/blob/main/bench/2026-12-28-0745-j3-tone-averaged-block.csv).

**From 2026-12-26**, in flowerbox's `bench/`, 5 s records:

- `2026-12-26-1758-j3-block-rate-line-vs-load.*`: step 1
- `2026-12-26-1812-vr1-load.patch`, `2026-12-26-1812-j3-vr1-load-lines.*`: step 3
- `2026-12-26-1830-sw1-load.patch`, `2026-12-26-1830-j3-sw1-load-lines.*`: step 4

**Original records:** flowerbox's [STATUS.md](../STATUS.md) under 2026-12-26,
and verb-garden's [STATUS.md](https://github.com/benjaminjnoack/verb-garden/blob/main/STATUS.md) under 2026-12-26 and 2026-12-28.
