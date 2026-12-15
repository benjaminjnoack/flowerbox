// Remote-control commands over the kit's USB-C port J7 (remote_serial.h).
// The command convention is in docs/remote-control.md; tools/bench/
// pedal_remote.py and scope.py rely on it.
#pragma once
#include "daisy_seed.h"

namespace remote_commands
{
// Starts USB CDC on J7.
void Init();

// Call from the main loop, never from the audio callback: handles any
// received command, streams state lines, and drives the Seed3 user LED as
// a traffic light.
void Service(daisy::DaisySeed& seed);
} // namespace remote_commands
