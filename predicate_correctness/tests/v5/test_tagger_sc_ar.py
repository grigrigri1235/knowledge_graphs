"""tagger, Session C AR test T8 (B28)."""
from __future__ import annotations

from v5.tagger import get_tags
from test_tagger_b import StubBackend, UNCL, S3, NAMES3


def test_TAG_sc_T8_dict_answer_unusable_and_answer_none():
    res = get_tags("air", S3, backend=StubBackend(ret={"tools": []}))
    assert res.tags == {n: UNCL("answer unusable") for n in NAMES3}
    assert res.answer is None
