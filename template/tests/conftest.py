"""What this pedal's tests start from (flowerbox/docs/testing.md)."""

import pytest


@pytest.fixture
def baseline():
    """Every knob and setting in effect.cpp, by its remote name, and fx.
    Pick values that make the effect easy to measure: wet only, tone
    controls flat, level matching off."""
    return {"fx": "on", "vr1": 0.5, "vr2": 0.5, "vr3": 0.5, "vr4": 0.5, "vr5": 0.5, "vr6": 0.5}
