"""pytest plugin for testing a pedal on the bench (docs/testing.md).

`make test` and `make test-only` (pedal.mk) load it with -p pedal_test and
run shared_tests/ next to this file, then the project's own tests/. It
assumes the standard setup of docs/bench.md, with J7 connected and SW2 on
remote. Whatever is missing ends the run with the reason; nothing is
skipped because an instrument is absent.

Fixtures: pedal, baseline, controls, bench, check (each described below).
"""

import csv
import datetime as dt
import re
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest

import awake
import pedal_remote
import scope

# What bypass measures in the standard setup, through core/ and the kit
# (STATUS.md, 2026-12-13 to 2026-12-25): gain +0.11 dB with the probes
# clipped to the jacks, +0.20 to +0.21 dB on cable ends; THD 0.06-0.10%,
# which is the setup's floor.
BYPASS_GAIN_DB = (0.05, 0.35)
BYPASS_THD_PCT = (0.0, 0.15)


def pytest_addoption(parser):
    g = parser.getgroup("pedal")
    g.addoption("--target", help="project name the firmware must report")
    g.addoption("--flashed", action="store_true", help="this checkout's build was flashed just now")
    g.addoption("--any-firmware", action="store_true", help="accept firmware that isn't this checkout's")
    g.addoption("--record", action="store_true", help="save the results in bench/ with a manifest row")


def stop(why):
    pytest.exit("bench: " + why, returncode=2)


# --------------------------------------------------------------- the pedal

class Controls:
    """The firmware's controls, from its "help" lines."""

    def __init__(self, text):
        self.knobs, self.settings = [], {}
        for ln in text.splitlines():
            if m := re.fullmatch(r"help id \| get \| set <([^>]+)> <0\.\.1>", ln):
                self.knobs = m[1].split("|")
            elif m := re.fullmatch(r"help set (\S+) (\S+)", ln):
                self.settings[m[1]] = m[2].split("|")

    @property
    def names(self):
        return ["fx", *self.settings, *self.knobs]


def values(pedal):
    """The values in effect, without the clock and the mode."""
    return {k: v for k, v in pedal.state().items() if k not in ("t", "mode")}


def check_firmware(config, ident):
    """Stop unless the firmware is this project's and, when it wasn't
    flashed just now, was built from the firmware files checked out here."""
    _, project, rev = ident.split()[:3]
    target = config.getoption("target")
    if target and project != target:
        stop(f"the pedal runs {project}, not {target}: use make test, which flashes it")
    if config.getoption("flashed") or config.getoption("any_firmware"):
        return
    if rev.endswith("-dirty"):
        stop(f"the pedal runs {rev}, a build with uncommitted changes, so what it contains is "
             "unknown: use make test, or ANY=1 to test it anyway")
    same = subprocess.run(["git", "diff", "--quiet", "--ignore-submodules=untracked", rev, "--", ".",
                           ":!bench", ":!docs", ":!tests", ":!tools", ":!template/tests", ":!*.md"],
                          capture_output=True).returncode == 0
    if not same:
        stop(f"the pedal runs {rev}, and this checkout's firmware files differ from it: use "
             "make test, or ANY=1 to test it anyway")


class Session:
    """The open pedal and what it reported before any test touched it."""

    def __init__(self, config):
        awake.hold("bench tests")
        try:
            self.pedal = pedal_remote.Pedal()
            self.id = self.pedal.id()
            mode = self.pedal.mode()
            self.first_line = self.pedal.get()
            self.found = values(self.pedal)
            self.controls = Controls(self.pedal.command("help"))
        except (pedal_remote.PedalError, OSError) as e:
            stop(str(e))
        check_firmware(config, self.id)
        if mode != "remote":
            stop("the pedal is in local mode: flip SW2 to remote (lever towards the USB-C ports)")
        scope.PEDAL = self.pedal  # scope.py's manifest rows report its state

    def apply(self, wanted):
        for name, value in wanted.items():
            self.pedal.set(name, value)


@pytest.fixture(scope="session")
def pedal_session(request):
    s = Session(request.config)
    yield s
    try:
        s.pedal._drain()  # a reply left over from an interrupted test
        s.apply(s.found)
        if request.config.getoption("record"):
            record(request.session)
    finally:
        s.pedal.close()


@pytest.fixture(scope="session")
def controls(pedal_session):
    """controls.knobs (names) and controls.settings (name -> its values)."""
    return pedal_session.controls


@pytest.fixture
def baseline(pedal_session):
    """The value of every control at the start of each test. A project's
    tests/conftest.py overrides this to say exactly what its tests start
    from. Default: knobs at 0.5, effect on, settings as found."""
    c = pedal_session.controls
    return {"fx": "on", **{n: pedal_session.found[n] for n in c.settings}, **{n: 0.5 for n in c.knobs}}


@pytest.fixture
def pedal(pedal_session, baseline):
    """The pedal over J7 (pedal_remote.Pedal), set to the baseline."""
    names = pedal_session.controls.names
    if set(baseline) != set(names):
        pytest.fail(f"baseline must name every control: missing {sorted(set(names) - set(baseline))}, "
                    f"unknown {sorted(set(baseline) - set(names))}")
    pedal_session.apply(baseline)
    return pedal_session.pedal


# --------------------------------------------------------------- the bench

class Bench:
    """Measurements at J3 with the AD2, W1 playing into J2."""

    def __init__(self, dev, session):
        self.dev, self.session = dev, session

    def tone(self, freq=1000.0, amp=0.15, settle=0.5, fs=None):
        """Play a sine and return scope.analyze()'s figures: gain_db, thd
        (a fraction), dc, pk_pos, pk_neg, harm_dbc... Pass fs=10000 below
        200 Hz (docs/bench.md)."""
        fs, n, f0 = scope.plan_rate(self.dev, freq, 8192, fs=fs)
        self.dev.tone(f0, amp)
        time.sleep(settle)
        r = scope.analyze(self.dev.acquire(n)[0], fs, f0, ref_amp=amp)
        assert not r["clip_scope"], "the output exceeds the scope's 5 V range"
        return r

    def noise(self, captures=8, settle=0.5, lo=20.0, hi=20000.0):
        """W1 off: median rms between lo and hi Hz ("rms", volts) and DC."""
        fs, n, _ = scope.plan_rate(self.dev, None, 8192)
        self.dev.tone_off()
        time.sleep(settle)
        f = np.fft.rfftfreq(n, 1 / fs)
        band = (f >= lo) & (f <= hi)
        rms, dc = [], []
        for _ in range(captures):
            x = self.dev.acquire(n)[0]
            X = np.abs(np.fft.rfft(x - x.mean())) / n
            rms.append(float(np.sqrt(2 * np.sum(X[band] ** 2))))
            dc.append(float(x.mean()))
        return {"rms": statistics.median(rms), "dc": statistics.median(dc)}

    def response(self, amp=0.15, settle=0.7, avg=4, fmin=20.0, fmax=20000.0):
        """Frequency response of the effect relative to bypass, as arrays
        (Hz, dB), with a multitone as `scope.py response` measures it. A
        "match" setting is off meanwhile."""
        p = self.session.pedal
        before = values(p)
        data, ks, f_rep, _ = scope.multitone(fmin, fmax, 80)
        fs, n = self.dev.set_rate(scope.MT_FS, scope.MT_N)
        assert (round(fs), n) == (scope.MT_FS, scope.MT_N), f"scope gave {fs} Hz, {n} samples"
        self.dev.custom(data, f_rep, amp)
        if "match" in before:
            p.set("match", "off")
        mags = {}
        for fx in ("off", "on"):
            p.set("fx", fx)
            time.sleep(settle)
            mags[fx], _ = scope.mt_measure(self.dev, n, ks, avg)
        p.set("fx", before["fx"])
        if "match" in before:
            p.set("match", before["match"])
        return ks * fs / n, 20 * np.log10(mags["on"] / mags["off"])


@pytest.fixture(scope="session")
def bench_session(pedal_session):
    try:
        dev = scope.AD2()
    except SystemExit as e:
        stop(str(e))
    except OSError as e:
        stop(f"WaveForms' libdwf.so didn't load ({e})")
    try:
        b = Bench(dev, pedal_session)
        # Probes off, or on backwards, read as no signal. Say so once
        # instead of failing every measurement.
        pedal_session.pedal.set("fx", "off")
        r = b.tone()
        if abs(r["gain_db"]) > 6:
            stop(f"a tone into J2 comes out of J3 at {r['gain_db']:+.1f} dB in bypass, not about "
                 "+0.2: check W1 on J2, CH1 on J3, tips and grounds, and the kit's 9 V supply "
                 "(docs/bench.md, \"Standard setup\"). If those are right, bypass is broken.")
        yield b
    finally:
        dev.close()


@pytest.fixture
def bench(bench_session, pedal):
    """Measurements with the AD2 (class Bench), the pedal at its baseline."""
    return bench_session


# ----------------------------------------------------------------- results

CHECKS = []    # one dict per check()
OUTCOMES = {}  # test id -> passed, failed, skipped


@pytest.fixture
def check(request):
    """check("gain_db", value, lo, hi): record a measured value with its
    limits (inclusive), then fail the test if it is outside them."""
    def _check(quantity, value, lo, hi):
        value = float(value)
        ok = lo <= value <= hi
        CHECKS.append({"test": request.node.nodeid, "quantity": quantity, "value": value,
                       "lo": lo, "hi": hi, "ok": ok})
        assert ok, f"{quantity} = {value:.4g}, limits {lo:g} to {hi:g}"
    return _check


def pytest_runtest_logreport(report):
    if report.when == "call" or report.outcome != "passed":
        OUTCOMES[report.nodeid] = report.outcome


def short(nodeid):
    return nodeid.rsplit("/", 1)[-1]


def write_results(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["test", "outcome", "quantity", "value", "lo", "hi"])
        for test, outcome in OUTCOMES.items():
            rows = [c for c in CHECKS if c["test"] == test]
            for c in rows:
                w.writerow([short(test), "passed" if c["ok"] else "failed", c["quantity"],
                            f"{c['value']:.5g}", f"{c['lo']:g}", f"{c['hi']:g}"])
            if not rows or (outcome == "failed" and all(c["ok"] for c in rows)):
                w.writerow([short(test), outcome, "", "", "", ""])


def tally(session):
    count = {o: list(OUTCOMES.values()).count(o) for o in ("passed", "failed", "skipped")}
    text = ", ".join(f"{n} {o}" for o, n in count.items() if n)
    missing = len(session.items) - len(OUTCOMES)
    return text + (f", {missing} not run" if missing else "")


def record(session):
    """One results file in bench/ and its manifest row (docs/testing.md)."""
    scope.set_paths(None)
    path = scope.out_path(dt.datetime.now(), "test-results", "csv")
    write_results(path)
    failed = [short(t) for t, o in OUTCOMES.items() if o == "failed"]
    scope.manifest_row([path], "make test (docs/testing.md)", "measured values and limits, no waveforms",
                       tally(session) + (": " + ", ".join(failed) if failed else ""), scope.DEFAULT_SETUP,
                       "Pedal state and cpu read after the run, with the controls put back.")
    print(f"\nsaved {path.relative_to(scope.REPO)}; manifest row added")


def pytest_sessionfinish(session):
    if OUTCOMES:
        write_results(Path("build/test/results.csv"))


def pytest_terminal_summary(terminalreporter):
    if not CHECKS:
        return
    terminalreporter.section("measured")
    width = max(len(short(c["test"])) for c in CHECKS)
    for c in CHECKS:
        terminalreporter.write_line(
            f"{short(c['test']):{width}}  {c['quantity']:<16} {c['value']:>9.3f}  "
            f"[{c['lo']:g} .. {c['hi']:g}]{'' if c['ok'] else '  FAILED'}")
