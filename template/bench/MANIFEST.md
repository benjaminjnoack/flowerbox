# Bench captures

Screenshots and instrument files from measurements of this pedal, one row
per file. Every capture is committed here with its row; see the policy in
[flowerbox/CLAUDE.md](../flowerbox/CLAUDE.md#bench-captures) and
[flowerbox/docs/bench.md](../flowerbox/docs/bench.md).

**File names:** `YYYY-MM-DD-HHMM-<what>-<condition>.<ext>`, using the time
the instrument shows on the capture (or the file time when there is none),
e.g. `2026-12-13-0920-j3-bypass-1khz-150mv-docked.png`.

**Each row says:** the firmware commit; the instrument and its settings;
what is connected where (probe tips and grounds, jumpers, ×1/×10); the
kit's and the laptop's power and USB state; the signal applied; what the
capture shows; and the user's or our reading of it, saying which. Mark
anything not recorded at the time as such.

`flowerbox/tools/bench/scope.py` appends its rows under "Script captures
(scope.py)" below. Add a hand-written section (date, common setup, then a
table) for screenshots and other instrument files.

