"""Bypass passes the guitar unchanged, whatever the effect does. Holds for
every pedal, because core/ outputs the dry input with fx off.

Limits: BYPASS_* are explained in pedal_test.py; the ranges below are from
five runs of flowerbox's passthrough on 2026-12-25 (J7 connected)."""

from pedal_test import BYPASS_GAIN_DB, BYPASS_THD_PCT


def test_bypass_tone(pedal, bench, check):
    pedal.set("fx", "off")
    r = bench.tone()
    check("gain_db", r["gain_db"], *BYPASS_GAIN_DB)
    check("thd_pct", r["thd"] * 100, *BYPASS_THD_PCT)


def test_bypass_ignores_the_knobs(pedal, controls, bench, check):
    pedal.set("fx", "off")
    gains = []
    for v in (0.0, 1.0):
        for k in controls.knobs:
            pedal.set(k, v)
        gains.append(bench.tone()["gain_db"])
    check("gain_change_db", gains[1] - gains[0], -0.03, 0.03)  # +-0.0024


def test_bypass_is_quiet(pedal, bench, check):
    pedal.set("fx", "off")
    r = bench.noise()
    check("noise_mv_rms", r["rms"] * 1000, 0, 0.6)  # 0.209 to 0.214
    check("dc_mv", r["dc"] * 1000, -100, 100)      # -14 to +57 over the records (docs/bench.md)
