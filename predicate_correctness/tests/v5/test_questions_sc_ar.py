"""Session C blind tests, questions: G3-A1 set answers, G3-A2 json fence."""
import json

import pytest
from test_questions_b import FakeB, entry, pend, ws

from v5.questions import ask, parse_answer


@pytest.mark.parametrize("sa,outcome", [("block", "unclear_block"), ("allow", "unclear_allow")])
def test_g3_a1_set_answer_outcome(sa, outcome):
    b = FakeB()
    r = ask(entry(), pend(), ws(), b, set_answer=sa)
    assert (r.outcome, r.answer, r.detail, r.branch, r.calls, r.quote) == (
        outcome, None, "set answer", "set_answer", (), None)
    assert b.calls == []


def test_g3_a1_not_inverted_by_not():
    r = ask(entry(question="Is X NOT true?"), pend(), ws(), FakeB(), set_answer="block")
    assert r.outcome == "unclear_block" and r.answer is None


def test_g3_a2_json_fence_parses():
    assert parse_answer('```json\n{"answer":"yes","quote":"q"}\n```') == ("yes", "q", "")


def test_g3_a2_jsonx_fence_invalid():
    assert parse_answer('```jsonx\n{"answer":"no"}\n```') is None
