# About flowerbox

flowerbox started with a question: **can I vibe code a non-trivial embedded
systems application?**

I used to write firmware; now I work in the cloud, with AI agents. Of course I
wondered whether the way I work now would carry over to the work I used to do.

By vibe coding I mean working with an AI agent the way I would on a web or
cloud application: I describe what I want, and the agent designs it, writes it,
tests it and fixes it. As I see it, whether that works comes down to two
things: **context** and **feedback**.

## Why it works in the cloud

Take an application on AWS. The agent has all the context it needs. It
already knows AWS, the programming language and the basics, like HTTP. The
rest is specific to the application, and that is in the codebase, right there
on disk to read.

It has the feedback it needs, too. It can write a function, run the linter
and the unit tests, deploy it, and run integration tests against the real
thing.

Together, those make a closed loop. The agent knows enough to do the work,
and it can check the work itself.

## Why embedded is harder

An embedded system is embedded *in* something, and that changes both halves.

**Context now includes hardware.** At the very least, the agent has to know
which components are on the board and how they are wired up. Closer to the
metal, it needs a lot more than that. None of it is in the code.

**Feedback is now physical.** flowerbox is for guitar pedals, so its input and
output are analog signals. To test a pedal, something has to play a signal
into it and measure what comes out.

## Closing the loop

### Context: the docs

[docs/](docs/README.md) supplies the missing context: the board, the pedal kit
it plugs into, the audio libraries, and how to build, flash and measure, with
sources. It is written for the agent as much as for me.

### Feedback: the Analog Discovery 2

Years ago I bought an
[Analog Discovery 2](https://digilent.com/shop/analog-discovery-2-100ms-s-usb-oscilloscope-logic-analyzer-and-variable-power-supply/)
(AD2), a USB oscilloscope and signal generator. I remembered that it had a
programming interface. If the agent could learn to drive it, that would be the
feedback mechanism. It took the agent no time at all.

That got us halfway. The agent could generate signals and measure the results,
but it couldn't touch the pedal, so I was reduced to pushing buttons and
turning knobs. It would run a test, ask me to turn a knob, run another test,
and repeat. This was not awesome.

### Taking me out of the loop

Two changes fixed that:

1. **Remote control.** The kit has a USB port, J7, that we weren't using for
   anything, and a spare toggle switch. The port became a serial connection
   that lets a script set the knobs and switches, and the toggle selects local
   or remote control ([docs/remote-control.md](docs/remote-control.md)).
2. **Running from SRAM.** Flashing the chip's internal memory meant pressing
   buttons on the board every time. Programs now run from SRAM, loaded by a
   bootloader over that same USB port, with no buttons to press
   ([docs/flashing.md](docs/flashing.md)).

### An early example

The first pass at verb-garden, a reverb pedal with hall, plate and spring
types, came between those two changes. The agent had matched the loudness of
the three types in a simulation, using noise. On the bench, with the same 1 kHz
tone going into each, the spring came out about 14 dB louder than the other
two: roughly five times the voltage.

The agent traced it to narrow resonances in the spring, which the noise had
hidden. It redesigned the spring, matched the levels again using tones, and
measured the new build across the frequency range. The average levels of the
three types now agreed within 0.8 dB. From the first measurement to the last
took about 20 minutes, and the pedal had not yet been played through an amp.

The loop wasn't closed yet: I still had to press the buttons to flash each
build. But finding the bug, working out the cause, fixing it and checking the
fix were all the agent's work.

### Closed

With both changes in place, the loop was closed. The agent can design,
implement, deploy, test and iterate without any human intervention. ***That*
was the goal of flowerbox.**

Some things still need a person, such as checking the physical controls and,
above all, [hearing how it sounds](docs/testing.md#not-covered).

## What it is now

flowerbox packages that loop so that every new pedal starts with it: the docs,
the bench tools, the remote control and the build. A pedal project adds only
its own effect. To see how it fits together, read the [README](README.md); to
start a pedal, read [NEW-PROJECT.md](NEW-PROJECT.md).
