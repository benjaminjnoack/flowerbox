# Bench tests

`make test` checks a pedal on the bench without anyone touching it: it
builds, flashes over J7, drives the controls over the remote port and
measures J3 with the AD2. The same command works in flowerbox and in every
pedal. It runs

1. the tests **every pedal shares**
   ([tools/bench/shared_tests/](../tools/bench/shared_tests/)): the remote
   commands, and a clean, quiet bypass;
2. the project's own `tests/`: in flowerbox the passthrough, in a pedal its
   effect.

## Running

Needs the standard setup ([bench.md](bench.md#standard-setup)) with J7
connected, **SW2 on remote** (lever towards the USB-C ports), WaveForms
closed, and `tools/setup.sh` run once.

| Command | What it does |
|---------|--------------|
| `make flash` | Builds, flashes over J7, checks that the new build is running |
| `make test` | `make flash`, then the tests |
| `make test-only` | The tests, on the firmware already on the board |
| `… RECORD=1` | Also saves the results in `bench/`, with a manifest row |
| `… PYTEST_ARGS="-k bypass"` | Passes options to pytest: here, only the tests with that in their name |
| `make test-only ANY=1` | Accepts firmware that isn't this checkout's |

flowerbox's own run takes about 19 s after flashing (2026-12-25).

- **`test-only` refuses** a `-dirty` build, and one built from firmware files
  that differ from the checkout's. Changes to `bench/`, `docs/`, `tests/`,
  `tools/` and Markdown files don't count.
- **Internal-flash builds** need the buttons, so `make test
  APP_TYPE=BOOT_NONE` stops. Flash by hand, then
  `make test-only APP_TYPE=BOOT_NONE`.
- If something is missing (J7, the AD2, the tone at J3), the run stops and
  says what to check. Only the start-up test is ever skipped, by `test-only`,
  because it needs a fresh start.
- The controls go back to where they were at the end, also after a failure
  or Ctrl-C.

## Records

Every run prints its measured values with their limits and writes them to
`build/test/results.csv`, which git ignores. For a run that `STATUS.md` will
cite, commit first, so that `id` names a real commit, then use `RECORD=1`. It
adds `bench/YYYY-MM-DD-HHMM-test-results.csv` and one row in
`bench/MANIFEST.md`. It saves values, not waveforms: to look into a failure,
capture it with `scope.py` ([bench.md](bench.md)).

## Writing a pedal's tests

Tests are pytest functions in `tests/test_*.py`. The fixtures come from
[tools/bench/pedal_test.py](../tools/bench/pedal_test.py):

| Fixture | What it gives |
|---------|---------------|
| `pedal` | The pedal over J7: `pedal.set("drive", 0.7)`, `pedal.set("fx", "off")`, `pedal.state()`, `pedal.cpu()`. Set to the baseline before every test |
| `baseline` | The value of every control at the start of a test. Defined in the project's `tests/conftest.py`; a control missing from it, or an unknown one, fails the test |
| `bench` | `bench.tone(freq, amp, settle)`: gain, THD, harmonics, peaks, DC. `bench.noise()`: rms and DC with W1 off. `bench.response()`: dB relative to bypass over frequency, with a `match` setting off |
| `check` | `check("gain_db", value, lo, hi)`: records the value and fails outside the limits |
| `controls` | Knob names, and settings with their values, as the firmware's `help` lists them |

```python
@pytest.mark.parametrize("drive,lo,hi", [(0.0, 0, 0.15), (0.5, 11.5, 13.5), (1.0, 39, 41)])
def test_drive_thd(pedal, bench, check, drive, lo, hi):
    pedal.set("drive", drive)
    check("thd_pct", bench.tone()["thd"] * 100, lo, hi)
```

- **Test what the effect promises:** each knob at its ends and middle, each
  setting's values, level matching, silence with no input, the CPU load.
- **Take limits from measurements.** Run the test about five times, set the
  limits well outside the spread and well inside a change you would want to
  hear about, and note the measured range beside them. Then break the effect
  on purpose once and see the test fail.
- **Don't widen a limit to get a pass.** Find out what changed. If the change
  was intended, move the limit in the same commit.
- **Absolute gain depends on the leads** (+0.11 dB clipped to the jacks,
  +0.20 dB on cable ends, +0.22 dB on the BNC-to-TS cables). Compare with bypass in the same test where
  possible.
- **Give followers time.** A compressor swept too fast read up to 1.8 dB low
  (oshibana `STATUS.md`, 2026-12-25): pass a longer `settle`.
- **For reverbs, test averages.** Single points of a swept response differed
  by up to 18.5 dB between two runs of the same build (verb-garden
  `STATUS.md`, 2026-12-25).
- **Below 200 Hz** pass `fs=10000` to `bench.tone`
  ([bench.md](bench.md#what-scopepy-reports)).

A test that would hold for every pedal belongs in flowerbox's
`shared_tests/`.

## Not covered

The tests see only what J7 and J3 show. Check these by hand, and record them
in `STATUS.md`:

- knobs, switches, buttons and footswitches, beyond their readings at start
  (FSW1 and SW3 both switch the effect: try each after the other);
- local mode, and SW2 switching between local and remote;
- LED1, LED2 and the Seed3 user LED;
- OUT RIGHT (J5), the expression input and MIDI;
- a cold start: removing and restoring power;
- noise without the USB link ([bench.md](bench.md#working-rules));
- how it sounds.
