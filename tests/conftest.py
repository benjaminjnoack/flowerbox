"""What flowerbox's own tests start from (docs/testing.md)."""

import pytest


@pytest.fixture
def baseline():
    return {"fx": "on", **{f"vr{n}": 0.5 for n in range(1, 7)}}
