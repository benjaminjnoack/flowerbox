"""Bench tests of this pedal's effect, run by `make test` after the tests
every pedal shares. How to write them: flowerbox/docs/testing.md.

For example, a distortion measured at 0.07%, 12.5% and 40% THD:

    @pytest.mark.parametrize("drive,lo,hi", [(0.0, 0, 0.15), (0.5, 11.5, 13.5), (1.0, 39, 41)])
    def test_drive_thd(pedal, bench, check, drive, lo, hi):
        pedal.set("drive", drive)
        check("thd_pct", bench.tone()["thd"] * 100, lo, hi)
"""

from pedal_test import BYPASS_GAIN_DB, BYPASS_THD_PCT


def test_passthrough(bench, check):
    """The template's effect changes nothing. Replace this with the first
    test of the real effect."""
    r = bench.tone()
    check("gain_db", r["gain_db"], *BYPASS_GAIN_DB)
    check("thd_pct", r["thd"] * 100, *BYPASS_THD_PCT)
