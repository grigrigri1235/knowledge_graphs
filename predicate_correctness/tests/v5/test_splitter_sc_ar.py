"""splitter, Session C AR tests: SPL-48 restored, SPL-130..132 (B5, AR-splitter-1)."""
from __future__ import annotations

from v5.splitter import split


def sents(text):
    return [s.text for c in split(text) for s in c.sentences]


def test_SPL_48_wrapped_number_after_unpunctuated_dash_item():
    assert sents("# T\n- The fee is\n25. Refunds are allowed.") == ["The fee is 25.", "Refunds are allowed."]


def test_SPL_130_numbered_after_numbered_no_end_mark():
    assert sents("# T\n1. First step\n2. Second step") == ["First step", "Second step"]


def test_SPL_131_numbered_after_punctuated_dash_item():
    assert sents("# T\n- Item.\n3. Next.") == ["Item.", "Next."]


def test_SPL_132_numbered_after_unpunctuated_continuation():
    assert sents("# T\n- You may refund\nat most\n4. Fees apply.") == ["You may refund at most 4.", "Fees apply."]
