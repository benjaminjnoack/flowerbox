"""The remote control over J7 does what docs/remote-control.md says. Holds
for every pedal: the controls' names and values come from "help"."""

import re
import statistics
import time

import pytest

from pedal_remote import PedalError
from pedal_test import values


def test_id(pedal):
    assert re.fullmatch(r"id \S+ \S+ built \w{3} [ \d]\d \d{4} \d\d:\d\d:\d\d app=(flash|sram|qspi)"
                        r" flowerbox=\S+",
                        pedal.id())


def test_help_lists_the_controls(pedal, controls):
    assert len(controls.knobs) == 6
    assert set(controls.names) == set(values(pedal))


def test_state_is_complete(pedal, controls):
    """A line cut short, by its buffer or the port, loses its end."""
    head, phys = pedal.get().split(" | ")
    assert re.match(r"state t=\d+ mode=remote fx=(on|off) ", head)
    assert re.match(r"phys fx=(on|off) ", phys)
    knobs = phys.rsplit("knobs=", 1)[1].split(",")
    assert len(knobs) == len(controls.knobs)
    assert all(re.fullmatch(r"[01]\.\d{3}", k) for k in knobs)


def test_start_copies_the_hardware(pedal_session, request):
    """Remote mode starts from the knobs and switches as they stand, not
    from the zeros read just after reset (docs/remote-control.md, "Settle
    before taking over")."""
    if not request.config.getoption("flashed"):
        pytest.skip("needs a fresh start: make test")
    head, phys = pedal_session.first_line.split(" | ")
    now = dict(w.split("=") for w in head.split()[1:])
    hw = dict(w.split("=") for w in phys.split()[1:])
    knobs = [float(v) for v in hw.pop("knobs").split(",")]
    assert [float(now[k]) for k in pedal_session.controls.knobs] == pytest.approx(knobs, abs=0.02)
    assert {k: now[k] for k in hw} == hw


def test_every_control_can_be_set(pedal, controls):
    """Each control takes its values, and changes nothing else."""
    want = values(pedal)
    choices = {"fx": ["off", "on"], **controls.settings,
               **{k: ["0.000", "0.250", "1.000"] for k in controls.knobs}}
    for name, options in choices.items():
        before = want[name]
        for value in options:
            assert pedal.set(name, value) == f"ok {name}={value}"
            want[name] = value
            assert values(pedal) == want
        pedal.set(name, before)
        want[name] = before


@pytest.mark.parametrize("command", [
    "set {knob} 1.5", "set {knob} -0.1", "set {knob} abc", "set {knob}", "set fx maybe",
    "set nonsense 1", "nonsense", "cpu foo", "stream 101", "x" * 200])
def test_bad_commands_are_refused(pedal, controls, command):
    before = values(pedal)
    with pytest.raises(PedalError, match=": err "):
        pedal.command(command.format(knob=controls.knobs[0]))
    assert values(pedal) == before


def test_bad_setting_values_are_refused(pedal, controls):
    before = values(pedal)
    for name, options in controls.settings.items():
        with pytest.raises(PedalError, match=re.escape(f"err {name} takes {'|'.join(options)}")):
            pedal.set(name, "nonsense")
    assert values(pedal) == before


def test_stream(pedal, check):
    pedal.command("stream 50")
    try:
        lines, end = 0, time.time() + 1
        while (left := end - time.time()) > 0:
            ln = pedal.readline(timeout=left)
            lines += ln is not None and ln.startswith("state ")
    finally:
        pedal.command("stream 0")
    check("lines_per_s", lines, 45, 55)
    assert pedal.readline(timeout=0.2) is None, "still streaming after stream 0"


def test_audio_callback_keeps_up(pedal, check):
    """Blocks arrive at 1 kHz (480,000 cycles) and leave time to spare."""
    old = int(pedal.cpu()["max"])
    assert pedal.command("cpu reset") == "ok cpu reset"
    assert int(pedal.cpu()["max"]) <= old
    time.sleep(1.5)
    reads = [pedal.cpu() for _ in range(21)]
    check("period_cycles", statistics.median(int(r["period"]) for r in reads), 479_000, 481_000)
    check("peak_load_pct", float(reads[-1]["peak"].rstrip("%")), 0, 90)
    if "late" in reads[-1]:  # effect::SpreadWork()
        check("late_blocks", int(reads[-1]["late"]), 0, 0)
