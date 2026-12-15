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
| `2026-12-14-1852-j3-noise-hub.csv`<br>`2026-12-14-1852-j3-noise-hub.png` | flashed: flowerbox 35d3b96 built Dec 14 2026 18:50:41 (reported over J7) | capture; W1 off | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC -13.8 mV, pk +1/-1 mV | Assumed standard probes (CH1 on J3 tip, W1 on J2 tip, not checked this session); AD2, Seed3's own USB-C and kit J7 all on one USB-C hub (Genesys 05e3:0610, USB 2.0); J7 CDC enumerated, idle; kit power, laptop power/dock state not recorded | flowerbox 35d3b96 freshly flashed; SW2 local, fx=on (passthrough); W1 off; noise check of the new hub layout. Our reading (FFT brick-wall bands on this CSV, the method of docs/remote-control.md "USB noise test"): 20 Hz-20 kHz 228 µV rms, 20-200 Hz 82 µV, 61 Hz -96 dBV, 25-35 kHz 108 µV, 35-50 kHz 268 µV (a cluster of lines at 44.2-44.7 kHz, -86 to -89 dBV, source unknown), total AC to 50 kHz 383 µV. 30 more captures straight after (not kept): medians 213 / 49 µV / -95 dBV / 108 µV, total AC 367 µV (354-387). A 1 kHz 150 mV tone right after (not kept): gain +0.12 dB, THD 0.07%, so the probes were on the J2-J3 path. Added later (user, 2026-12-14, after the captures): laptop docked, the Seed3's own USB-C still plugged into the hub, AD2 powered from USB only (no auxiliary supply). Pedal state t=51773 mode=local fx=on vr1=0.499 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=on knobs=0.499,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-14-1859-j3-noise-hub-ad2-aux.csv`<br>`2026-12-14-1859-j3-noise-hub-ad2-aux.png` | flashed: flowerbox 35d3b96 built Dec 14 2026 18:50:41 (reported over J7) | capture; W1 off | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC -14.3 mV, pk +1/-1 mV | Assumed standard probes (CH1 on J3 tip, W1 on J2 tip; tone check below); AD2, Seed3's own USB-C (plugged, user) and kit J7 on one USB 2.0 hub (Genesys 05e3:0610); laptop docked (user); AD2 auxiliary supply attached and AD2 USB replugged (user), but the AD2's Auxiliary Monitor read 0.000 V / 0.000 A and USB Monitor 4.61-4.64 V / 0.33-0.34 A just before; kit power not recorded | flowerbox 35d3b96; SW2 local, fx=on (passthrough); W1 off; repeat of 1852 with the AD2 supply re-attached. Our reading (same band method as 1852): 20 Hz-20 kHz 210 µV, 20-200 Hz 56 µV, 61 Hz -106 dBV, 25-35 kHz 106 µV, 35-50 kHz 220 µV, total AC to 50 kHz 333 µV. 30 more captures straight after (not kept): medians 214 / 48 µV / -97 dBV / 106 µV, total AC 355 µV (337-380); the 44-46 kHz lines are still there (-91 to -92 dBV in this capture). A 1 kHz 150 mV tone right after (not kept): gain +0.11 dB, THD 0.08%. Same as 1852 within run-to-run spread; since the AD2 reported no auxiliary supply, this does not show what the supply changes Pedal state t=488563 mode=local fx=on vr1=0.499 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=on knobs=0.499,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-14-1943-j3-fx-off-1khz-150mv.csv`<br>`2026-12-14-1943-j3-fx-off-1khz-150mv.png` | flashed: flowerbox db65c03 built Dec 14 2026 19:38:45 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +5.1 mV, pk +153/-153 mV, gain +0.11 dB, THD 0.07%, H2 -78 H3 -68 H4 -76 dBc | standard (docs/bench.md) | flowerbox db65c03 passthrough (first build with core/ and settings), local mode (SW2 was on local; the user flipped it to remote after this capture, about 19:44), SW3 off (bypass), J7 connected Pedal state t=60295 mode=local fx=off vr1=0.499 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=off knobs=0.499,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-14-1945-j3-fx-on-1khz-150mv.csv`<br>`2026-12-14-1945-j3-fx-on-1khz-150mv.png` | flashed: flowerbox db65c03 built Dec 14 2026 19:38:45 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +5.4 mV, pk +153/-153 mV, gain +0.11 dB, THD 0.07%, H2 -75 H3 -67 H4 -76 dBc | standard (docs/bench.md) | flowerbox db65c03 passthrough (first build with core/ and settings), fx on set over J7, J7 connected Pedal state t=157616 mode=remote fx=on vr1=0.499 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=off knobs=0.499,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-14-1945-j3-fx-off-1khz-150mv-remote.csv`<br>`2026-12-14-1945-j3-fx-off-1khz-150mv-remote.png` | flashed: flowerbox db65c03 built Dec 14 2026 19:38:45 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +5.4 mV, pk +153/-153 mV, gain +0.12 dB, THD 0.07%, H2 -71 H3 -70 H4 -75 dBc | standard (docs/bench.md) | flowerbox db65c03 passthrough, fx off (bypass) set over J7, J7 connected Pedal state t=161413 mode=remote fx=off vr1=0.499 vr2=0.758 vr3=0.583 vr4=0.171 vr5=0.824 vr6=0.915 \| phys fx=off knobs=0.499,0.758,0.583,0.171,0.824,0.915 |
| `2026-12-15-0742-j3-param-vr1-readcontrols.csv`<br>`2026-12-15-0742-j3-param-vr1-readcontrols.png` | flashed: flowerbox 0a649b7 built Dec 15 2026 07:41:13 (reported over J7) | param; vr1 0..1 in 6 steps; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz per step, 0.5 s settle, range 5 V, DC, avg filter | THD 0.06% to 0.08% | standard (docs/bench.md) | Check of 0a649b7 (ReadControls refactor) on the passthrough: flowerbox has no drive knob, so VR1 stepped over J7 in its place; expect no change. SW2 remote, SW3 on; other knobs as the state line shows Pedal state t=61780 mode=remote fx=on vr1=1.000 vr2=0.784 vr3=1.000 vr4=0.237 vr5=0.490 vr6=0.842 \| phys fx=on knobs=0.499,0.784,1.000,0.237,0.490,0.842 |
| `2026-12-15-0742-j3-fx-off-1khz-150mv-readcontrols.csv`<br>`2026-12-15-0742-j3-fx-off-1khz-150mv-readcontrols.png` | flashed: flowerbox 0a649b7 built Dec 15 2026 07:41:13 (reported over J7) | capture; W1 sine 1001.0 Hz 150 mV pk | 8192 samples at 100000 Hz, range 5 V, DC, avg filter | DC +5.2 mV, pk +154/-154 mV, gain +0.20 dB, THD 0.06%, H2 -73 H3 -68 H4 -74 dBc | standard (docs/bench.md) | Check of 0a649b7 (ReadControls refactor): bypass over J7 for comparison with the fx=on sweep Pedal state t=69262 mode=remote fx=off vr1=0.499 vr2=0.784 vr3=1.000 vr4=0.237 vr5=0.490 vr6=0.842 \| phys fx=on knobs=0.499,0.784,1.000,0.237,0.490,0.842 |
