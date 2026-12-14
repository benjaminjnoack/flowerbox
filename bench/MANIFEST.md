# Bench captures

Screenshots and instrument files from measurements of this pedal, one row
per file. Every capture is committed here with its row; see the policy in
[CLAUDE.md](../CLAUDE.md#bench-captures) and [docs/bench.md](../docs/bench.md).

**File names:** `YYYY-MM-DD-HHMM-<what>-<condition>.<ext>`, using the time
the instrument shows on the capture (or the file time when there is none),
e.g. `2026-12-13-0920-j3-bypass-1khz-150mv-docked.png`.

**Each row says:** the firmware commit; the instrument and its settings;
what is connected where (probe tips and grounds, jumpers, ×1/×10); the
kit's and the laptop's power and USB state; the signal applied; what the
capture shows; and the user's or our reading of it, saying which. Mark
anything not recorded at the time as such.

`tools/bench/scope.py` appends its rows under "Script captures (scope.py)"
below. Add a hand-written section (date, common setup, then a table) for
screenshots and other instrument files.

## Script captures (scope.py)

Rows appended by the script. "Setup" refers to the standard setup in
docs/bench.md unless it says otherwise; the
firmware column is the repo HEAD at capture time, not a check of what
was flashed, unless it says "reported over J7". Add knob positions
and readings to "Note".

| File | Firmware | Mode / signal | Capture | Results | Setup | Note |
|------|----------|---------------|---------|---------|-------|------|
| `2026-12-13-2110-j3-fx-off-1khz-150mv.csv`<br>`2026-12-13-2110-j3-fx-off-1khz-150mv.png` | flashed: flowerbox 37a28ca built Dec 13 2026 21:09:04 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +9.9 mV, pk +153/-153 mV, gain +0.12 dB, THD 0.10%, H2 -69 H3 -69 H4 -66 dBc | standard (docs/bench.md) | flowerbox passthrough, SW3 role set over J7: fx off (bypass) Pedal state t=35059 mode=remote fx=off vr1=0.504 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=off knobs=0.504,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-13-2110-j3-fx-on-1khz-150mv.csv`<br>`2026-12-13-2110-j3-fx-on-1khz-150mv.png` | flashed: flowerbox 37a28ca built Dec 13 2026 21:09:04 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +10.0 mV, pk +153/-153 mV, gain +0.12 dB, THD 0.09%, H2 -72 H3 -69 H4 -68 dBc | standard (docs/bench.md) | flowerbox passthrough, fx on (identity effect) Pedal state t=38786 mode=remote fx=on vr1=0.504 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=off knobs=0.504,0.758,0.583,0.171,0.824,0.915 |

Context for the two 2026-12-13 21:10 rows, beyond what the script wrote:
flowerbox 37a28ca flashed over ROM DFU at 21:09, then RESET pressed to
bring J7 up. J7 connected and enumerated (remote-control link active)
during both captures; SW2 on remote, effect set over J7. The bench was set
up as requested (standard setup, Seed3's own USB-C unplugged, WaveForms
closed), confirmed by the user; whether the laptop was on battery and
undocked was not recorded.
