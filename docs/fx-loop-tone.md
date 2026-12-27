# The 1 kHz tone in an amp's FX loop

**In short:** a program that does its work on the external SDRAM in one burst
per audio block can put a loud tone at the block rate, 1 kHz by default,
into an amp's FX loop, even in bypass. The same SDRAM work spread evenly over
the block is almost silent. Found on 2026-12-26 with the passthrough and an
artificial load. How the noise gets into the loop's audio is not known.
Pedals can now spread their work (`effect::SpreadWork()`); it works on the
bench and is still to be heard in the loop.

## What was heard

verb-garden, a reverb with its delay lines in the SDRAM, gave a constant
high-pitched tone, about 1 kHz by ear, in the FX loop of the user's amp, the
same with the effect on or bypassed (user, 2026-12-15; still there
2026-12-26). The kit ran from an isolated pedal supply with no USB connected
on 2026-12-15. There was no tone with the kit alone in front of the amp, nor
with a BOSS pedal in the same loop.

## Why 1 kHz

libDaisy calls the audio callback once per 48-sample block, 1000 times a
second at 48 kHz. All of a pedal's DSP runs there in one go, in bypass too
(`core/main.cpp`), and then the processor is nearly idle until the next
block. So its activity, and the SDRAM's, switches on and off at 1 kHz.

## How it was tracked down

Each step changed one thing. Every build was measured at J3 before it went
into the loop ([testing.md](testing.md), and the safety rules in
`CLAUDE.md`). Dates, builds and captures: `STATUS.md`, 2026-12-26.

1. **The line follows the block rate** (bench). The passthrough with a loop
   keeping the processor about 45% busy, W1 off, bypass: 48-sample blocks
   give 1 kHz (35 µV peak), 96 give 500 Hz (17), 24 give 2 kHz (23). With no
   extra load there is no line. J7 stayed connected, so it isn't USB's 1 kHz
   frame rate.
2. **No load, no tone** (loop). The plain passthrough, 0.5% load, was silent.
3. **Load alone makes a faint tone** (loop). With VR1 setting the load, the
   tone was only there with the effect (the load) on, strongest at about
   noon, and gone at zero. That is what an on/off pattern does: its base
   frequency is strongest when it is on half the time. But it was far quieter
   than verb-garden's.
4. **SDRAM bursts make the loud one** (loop and bench). SW1 chose what the
   same arithmetic worked on:

   | Load | In the loop (user) | 1 kHz at J3, VR1 at 0.5 |
   |---|---|---|
   | Off | No tone | in the noise |
   | Memory inside the chip, one burst per block | Very faint | 21 µV peak |
   | External SDRAM, one burst per block | "A monster, immediately noticable tone" | 36 µV, and 12 at 3 kHz, 21 at 4 kHz |
   | The same SDRAM work, 48 slices per block | Very faint, maybe less than the chip's | in the noise |

**How the lines were measured:** W1 off, 5 s of continuous samples at 100 kHz
(the AD2's record mode), one Blackman-Harris spectrum over all of it. That
gives 0.2 Hz bins, so a steady line of 20 µV stands clear of noise that
totals 210 µV rms. `scope.py capture` takes 82 ms and doesn't show it.

**To repeat it:** apply one of the patches to 24a889f, build and check it at
J3 as usual. They are test programs, not kept in `core/` or `template/`.

- `bench/2026-12-26-1758-j3-block-rate-line-vs-load.*`: step 1
- `bench/2026-12-26-1812-vr1-load.patch`, `-j3-vr1-load-lines.*`: step 3
- `bench/2026-12-26-1830-sw1-load.patch`, `-j3-sw1-load-lines.*`: step 4

**NEVER use the factory program for this kind of comparison:** it plays its
own dangerously loud tone
([pedal-kit.md](pedal-kit.md#as-shipped-user-observations-2026-12-12)).

## What this means for a pedal

- A clean bench measurement doesn't rule the tone out: at J3 the SDRAM's
  line was only 1.7 times the chip memory's, while in the loop they were
  worlds apart. Listen in an FX loop too, after the safety check.
- **If a pedal works on the SDRAM, define `effect::SpreadWork()`** to return
  true (`core/effect.h`). `core/` then calls `Process()` once per sample from
  a timer, evenly over the block, as step 4's last row did. It adds 1 ms of
  delay. Check `late=0` in the `cpu` reply; `make test` does. On the bench it
  removed verb-garden's line at 1 kHz (0f5593c, 2026-12-26, its `STATUS.md`).
  **Not yet listened to in the loop.**
- Keeping the busiest buffers in internal memory should help too. Not tried.

## Smaller audio blocks don't work

Tried first, on 2026-12-26: 2 samples per callback, so that the bursts repeat
at 24 kHz. verb-garden came out badly distorted (8% THD). A block of n samples
has only n - 1 samples' time: a busy loop in the passthrough corrupted the
audio from between 47 and 51% of the block at 2 samples, 71 and 75% at 4, and
82 and 87% at 6. The probable reason is that the codec's transmitter fetches
ahead of the callback; not checked. verb-garden averages 50% but single
4-sample blocks took up to 72%, so 4 (12 kHz) worked with no margin, and 6
would leave a rhythm at 8 kHz. The attempt is on the local branches
`small-blocks`, in both repositories.

## Not known

- **That verb-garden's tone is this one.** It fits (SDRAM work in bursts, in
  bypass too), but verb-garden itself hasn't been changed and tried again,
  and nobody compared the two tones side by side.
- **The path into the audio.** The best guess is the ground loop formed by
  the send and return cables, which would explain why the bench barely shows
  it. A test: lift the sleeve at one end of one loop cable, with the amp off
  while changing it. Never lift the amp's mains earth.
- The tone's level and exact frequency in the loop: only heard, not measured.
- The amp settings for the 2026-12-26 listening tests, which weren't
  recorded. The kit had an isolated supply and no USB
  ([bench.md](bench.md#guitar-rig)).
