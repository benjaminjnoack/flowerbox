// The pedal's effect: a clean passthrough to start from. Replace it with
// the pedal's DSP (flowerbox/docs/daisysp.md lists DaisySP modules and how
// to adapt the DaisySP demos to mono guitar). The interface is
// flowerbox/core/effect.h; nothing here may block.
#include "effect.h"

namespace effect
{
// Rename to what each knob does, e.g. "drive", "tone". Keep them short,
// lower case, no spaces: they are remote-control parameter names.
const char* const kKnobNames[kNumKnobs]
    = {"vr1", "vr2", "vr3", "vr4", "vr5", "vr6"};

// Settings beyond the knobs (core/effect.h): SW1, the tactile buttons,
// footswitch 2, or remote-only test switches. None here; SW3 and footswitch 1
// switch the effect on and off, in core/. For example, a mid-frequency switch
// on SW1 and a level-matching test switch:
//
//   const char* const kMidf[]  = {"750", "1160", "1800", nullptr};
//   const char* const kOnOff[] = {"off", "on", nullptr};
//   const Setting     kSettings[] = {
//       {"midf", Source::kSw1, kMidf, 1},     // Params::setting[0]
//       {"match", Source::kRemote, kOnOff, 1}, // Params::setting[1]
//       {},
//   };
const Setting kSettings[] = {{}};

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

// Optional: LED2 and other indicators, from the main loop. Uncomment and
// include "pedal_devkit.h" to use it.
// void UpdateUi(daisy::pedal_devkit::Hardware& hw, const Params& p, bool on)
// {
// }
} // namespace effect
