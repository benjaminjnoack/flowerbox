// flowerbox's effect: a clean passthrough. Replace this file's contents
// with the pedal's DSP (docs/daisysp.md lists DaisySP modules and how to
// adapt the DaisySP demos to mono guitar).
#include "effect.h"

namespace effect
{
// Rename to what each knob does, e.g. "drive", "tone". Keep them short,
// lower case, no spaces: they are remote-control parameter names.
const char* const kKnobNames[kNumKnobs]
    = {"vr1", "vr2", "vr3", "vr4", "vr5", "vr6"};

void Init(float sample_rate)
{
    (void)sample_rate;
}

void SetParams(const Params& p)
{
    (void)p; // knobs are read and reported, but not used yet
}

float Process(float in)
{
    return in;
}
} // namespace effect
