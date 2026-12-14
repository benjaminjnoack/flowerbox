// Line-based text channel over USB CDC on the Pedal kit's USB-C port (J7).
//
// J7 is wired to the Seed3's D29/D30 (Pedal schematic Rev3 p. 2; see
// docs/pedal-kit.md), which libDaisy drives as UsbHandle::FS_EXTERNAL:
// USB_OTG_HS with its embedded full-speed PHY on PB14/PB15
// (docs/seed3.md "USB ports"). The Seed3's own USB-C port is not used: a
// cable there added hum at J3 on the bench, one on J7 did not
// (docs/remote-control.md, "USB noise test").
//
// Part of flowerbox, first used in Pedal-Overdrive (e64de6b, 2026-12-13).
//
// Nothing here blocks. Received bytes go into a ring buffer from the USB
// interrupt; Poll() assembles lines in the main loop. Send() gives up after
// a short timeout when no host is reading, so the main loop never stalls
// the way libDaisy's Logger does (src/hid/logger.cpp:74-78).
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace remote
{
void Init();

// Returns a NUL-terminated line (without the line ending) when one is
// complete, else nullptr. The pointer is valid until the next call.
const char* Poll();

// Sends one line, appending "\r\n". Returns false if it was dropped
// (host not reading, or the previous transfer still busy after the
// timeout).
bool SendLine(const char* text);
} // namespace remote
