// State shared between the audio callback (main.cpp) and the remote
// commands (remote_commands.cpp), which run in the main loop.
// 32-bit loads and stores are single accesses on the Cortex-M7, so plain
// volatile fields are enough for one writer and one reader each.
#pragma once
#include "effect.h"
#include <stdint.h>

struct PedalState
{
    // SW2: true while in remote mode (written by the audio callback)
    volatile bool remote_mode;

    // Readings of the physical controls (audio callback)
    volatile float knob_phys[effect::kNumKnobs];
    volatile bool  fx_phys; // SW3

    // Remote values, used while in remote mode. Written by "set" and by
    // the audio callback when entering remote mode.
    volatile float knob_remote[effect::kNumKnobs];
    volatile bool  fx_remote;

    // Values in effect (audio callback)
    volatile float knob_eff[effect::kNumKnobs];
    volatile bool  fx_eff;

    // Counts audio callbacks; "set" waits for it to advance twice so the
    // reply means the new value is in use.
    volatile uint32_t block_count;
};

extern PedalState pedal;
