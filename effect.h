// The effect: the part of the firmware a new pedal project replaces.
//
// flowerbox's effect is the identity (output = input), so with the effect
// on the pedal sounds the same as in bypass. To make a pedal, rename the
// knobs in effect.cpp, add DSP state, and fill in Init/SetParams/Process.
// main.cpp calls these from the audio callback; nothing here may block.
#pragma once

namespace effect
{
// The six knobs, VR1-VR6 (pot[0]-pot[5]). Their names are the names the
// remote-control "set" and "get" commands use (docs/remote-control.md), and
// the names tools/bench/scope.py takes for --set and --param.
constexpr int kNumKnobs = 6;
extern const char* const kKnobNames[kNumKnobs];

// Values in effect for one audio block: knobs 0..1, from the hardware in
// local mode or from "set" in remote mode (SW2).
struct Params
{
    float knob[kNumKnobs];
};

// Called once from main() before audio starts.
void Init(float sample_rate);

// Called once per audio block (48 samples at 48 kHz) before Process().
void SetParams(const Params& p);

// One mono sample in, one out. Called for every sample, also in bypass,
// so filters and level followers stay settled and switching on doesn't
// jump; main.cpp outputs the dry input while bypassed.
float Process(float in);
} // namespace effect
