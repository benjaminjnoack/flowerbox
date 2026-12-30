// The interface between flowerbox's core and a pedal's effect.cpp.
//
// core/ (main.cpp, remote_commands.cpp) reads the controls, runs the audio
// callback and the remote commands; the pedal's effect.cpp defines what is
// declared here. flowerbox's template/effect.cpp is a clean passthrough
// (output = input) and the starting point for a pedal.
//
// Keep this interface stable: pedals build against it from their pinned
// flowerbox, and update by moving the pin. A new hook gets a weak default
// in core/ so existing pedals keep building; any change a pedal must
// follow goes in CHANGES.md.
#pragma once

namespace daisy
{
namespace pedal_devkit
{
class Hardware;
}
} // namespace daisy

namespace effect
{
// ---------------------------------------------------------------- knobs

// The six knobs, VR1-VR6 (pot[0]-pot[5]). Their names are the names the
// remote-control "set" and "get" commands use (docs/remote-control.md), and
// the names tools/bench/scope.py takes for --set and --param. Short, lower
// case, no spaces.
constexpr int kNumKnobs = 6;
extern const char* const kKnobNames[kNumKnobs];

// ------------------------------------------------------------- settings

// A setting is a control with a few named values: a 3-position switch, a
// footswitch that steps through modes, or a test switch only a script sets
// (such as "match", docs/remote-control.md). core/ reads it, copies it into
// remote mode like the knobs, and offers "set <name> <value>" and
// "<name>=<value>" in "get" for it. The effect sees the index of the value
// in Params::setting.
enum class Source
{
    kRemote, // no hardware: `initial` in local mode, "set" in remote mode
    kSw1,    // ON-OFF-ON toggle: choices[0] at libDaisy's POS_LEFT (D7
             // low), [1] centre, [2] POS_RIGHT (D8 low); needs 3 choices.
             // POS_LEFT is the lever towards the USB-C ports
             // (docs/pedal-kit.md "Controls in firmware")
    kSw4,    // tactile buttons and footswitch 2: each press steps to the
    kSw5,    // next value, wrapping round
    kFsw2,
    // Footswitch 1 belongs to core/, which switches the effect with it. The
    // old name gives footswitch 2, so pedals that used it still build.
    kFsw1 [[deprecated("FSW1 switches the effect on and off; use kFsw2")]]
    = kFsw2,
};

struct Setting
{
    const char*        name;    // remote name; not a knob name or "fx"
    Source             source;
    const char* const* choices; // value names, nullptr-terminated, e.g.
                                // {"750", "1160", "1800", nullptr}
    int                initial; // index of the value after reset
};

// The pedal's settings, ended by an entry with name == nullptr ({}). At
// most kMaxSettings; core ignores any beyond.
constexpr int         kMaxSettings = 8;
extern const Setting  kSettings[];

// ------------------------------------------------------------ the effect

// Values in effect for one audio block, from the hardware in local mode or
// from "set" in remote mode (SW2).
struct Params
{
    float knob[kNumKnobs];       // 0..1
    int   setting[kMaxSettings]; // index into kSettings[i].choices
};

// Called once from main() before audio starts.
void Init(float sample_rate);

// Called once per audio block (48 samples at 48 kHz) before Process().
void SetParams(const Params& p);

// One mono sample in, one out. Called for every sample, also in bypass,
// so filters and level followers stay settled and switching on doesn't
// jump; core outputs the dry input while bypassed.
float Process(float in);

// Optional. Called from the main loop (about every millisecond, never from
// the audio callback) with the values in effect and whether the effect is
// on, after core has set LED1. For LED2 and other indicators. Default: does
// nothing.
void UpdateUi(daisy::pedal_devkit::Hardware& hw, const Params& p, bool on);

// Optional. Return true to spread the work evenly: core/ then calls
// Process() once every 1/48 ms from a timer interrupt, instead of 48 times in
// a burst every millisecond, and SetParams() just before the first of the
// 48. For an effect that works on the external SDRAM, whose bursts can be
// heard as a 1 kHz tone in an amp's FX loop, in bypass too
// (docs/fx-loop-tone.md). It adds one block, 1 ms, to the delay from input
// to output, and a few percent of load. Default: false.
bool SpreadWork();
} // namespace effect
