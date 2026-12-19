"""Session C review tests for window (O12)."""
from __future__ import annotations

from v5.window import has_id


def test_O12_1_has_id_overlapping_second_occurrence():
    # first hit at 1 fails (letter before); overlapping hit at 4 is a whole token.
    assert has_id("x12-12-12", "12-12") is True
