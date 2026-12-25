"""flowerbox's firmware is a clean passthrough: the effect on sounds the
same as bypass, at any level, frequency and knob position.

Limits: five runs on 2026-12-25 (cable ends, J7 connected) gave the range
noted beside each one that STATUS.md has no figure for."""

import time

import numpy as np

from pedal_test import BYPASS_GAIN_DB, BYPASS_THD_PCT


def test_effect_matches_bypass(pedal, bench, check):
    on = bench.tone()
    pedal.set("fx", "off")
    off = bench.tone()
    check("gain_db", on["gain_db"], *BYPASS_GAIN_DB)
    check("thd_pct", on["thd"] * 100, *BYPASS_THD_PCT)
    check("on_minus_off_db", on["gain_db"] - off["gain_db"], -0.03, 0.03)  # -0.002 to +0.001


def test_response_is_flat(bench, check):
    freqs, db = bench.response()
    assert freqs[0] < 30 and freqs[-1] > 19000
    check("lowest_db", np.min(db), -0.1, 0.1)    # -0.025 to -0.020
    check("highest_db", np.max(db), -0.1, 0.1)  # +0.015 to +0.030


def test_gain_does_not_depend_on_level(bench, check):
    gains = [bench.tone(amp=a)["gain_db"] for a in (0.05, 0.15, 0.5)]
    check("spread_db", max(gains) - min(gains), 0, 0.05)  # 0.005 to 0.013


def test_knobs_do_nothing(pedal, bench, check):
    ref = bench.tone()["gain_db"]
    worst = 0.0
    for k in (f"vr{n}" for n in range(1, 7)):
        for v in (0.0, 1.0):
            pedal.set(k, v)
            worst = max(worst, abs(bench.tone(settle=0.1)["gain_db"] - ref))
        pedal.set(k, 0.5)
    check("largest_change_db", worst, 0, 0.03)  # 0.001 to 0.003


def test_cpu_load(pedal, check):
    time.sleep(1.1)  # one averaging window (core/pedal_state.h, kCpuWindow)
    check("load_pct", float(pedal.cpu()["load"].rstrip("%")), 0, 1)  # 0.466 to 0.467
