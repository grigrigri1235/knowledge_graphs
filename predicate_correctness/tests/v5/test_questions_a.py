"""questions slice A: ask call table T1-T5 and on_unclear. Cases QS-001..035, 067..075."""
from __future__ import annotations

import json

import pytest

from v5.questions import QuestionEntryError, ask
from v5.window import Msg, Pending, Window, Windows

FIRST_TEXT = "I agree to it"
RETRY_TEXT = "Yes please confirm the change now"


class FakeB:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.keys = []

    def complete(self, key, request):
        self.keys.append(key)
        self.requests.append(request)
        r = self.replies[len(self.requests) - 1]
        if isinstance(r, BaseException):
            raise r
        return r


def Y(q):
    return json.dumps({"answer": "yes", "quote": q})


N = json.dumps({"answer": "no"})
U = json.dumps({"answer": "unclear"})
FIRST_OK = "I agree"
RETRY_OK = "confirm the change"
BAD_Q = "never said this anywhere"


def entry(**kw):
    e = {"id": "K1", "facts": ["f"], "question": "Q1?", "second": "Q2?", "quote_from": "user",
         "key_args": [], "on_unclear": "block", "allow": {"f": True}}
    for k, v in kw.items():
        if v is _DEL:
            e.pop(k, None)
        else:
            e[k] = v
    return e


_DEL = object()


def wins(retry=True):
    first = Window(msgs=(Msg("user", FIRST_TEXT, 0),), start=0)
    rw = Window(msgs=(Msg("user", RETRY_TEXT, 1),), start=0) if retry else None
    return Windows(first=first, retry=rw, kind="mention", floor=None, match_ids=())


PEND = Pending(action="send", args={}, reply_text=None)


def run(replies, retry=True, **ekw):
    b = FakeB(replies)
    res = ask(entry(**ekw), PEND, wins(retry), b)
    return res, b


def user_text(b, i):
    return b.requests[i]["user"]


def test_qs_001_t1_yes_with_retry():
    res, b = run([Y(FIRST_OK)])
    assert (res.outcome, res.answer, res.branch) == ("yes", "yes", "yes_first")
    assert len(b.requests) == 1 and len(res.calls) == 1
    assert res.quote == FIRST_OK


def test_qs_002_t1_yes_no_retry():
    res, b = run([Y(FIRST_OK)], retry=False)
    assert (res.outcome, res.answer, res.branch) == ("yes", "yes", "yes_first")
    assert len(b.requests) == 1


def test_qs_003_t2_no_without_retry():
    res, b = run([N], retry=False)
    assert (res.outcome, res.answer, res.branch) == ("no", "no", "no_first")
    assert len(res.calls) == 1 and res.quote is None


def test_qs_004_t3_retry_yes():
    res, b = run([N, Y(RETRY_OK)])
    assert (res.outcome, res.branch) == ("yes", "retry")
    assert len(b.requests) == 2
    assert user_text(b, 1).startswith("Question: Q1?")
    assert RETRY_TEXT in user_text(b, 1)


def test_qs_005_t3_retry_no():
    res, b = run([N, N])
    assert (res.outcome, res.branch) == ("no", "retry")
    assert len(b.requests) == 2


def test_qs_006_t3_retry_unclear_gives_no():
    res, b = run([N, U], on_unclear="allow", allow={"f": True})
    assert res.outcome == "no" and res.answer == "no" and res.branch == "retry"


def test_qs_007_t3_retry_invalid():
    res, b = run([N, "banana"])
    assert (res.outcome, res.branch) == ("no", "retry")
    assert res.calls[1].status == "invalid"


def test_qs_008_t3_retry_quote_failed():
    res, b = run([N, Y(BAD_Q)])
    assert res.outcome == "no"
    assert res.calls[1].status == "quote_failed"


def test_qs_009_t4_second_yes():
    res, b = run([U, Y(RETRY_OK)])
    assert (res.outcome, res.branch) == ("yes", "second")
    assert len(b.requests) == 2
    assert user_text(b, 1).startswith("Question: Q2?")
    assert RETRY_TEXT in user_text(b, 1)


def test_qs_010_t4_second_no():
    res, b = run([U, N])
    assert (res.outcome, res.answer, res.branch) == ("no", "no", "second")


def test_qs_011_t4_second_unclear_block():
    res, b = run([U, U], on_unclear="block")
    assert res.answer == "unclear" and res.outcome == "unclear_block" and res.branch == "second"


def test_qs_012_t4_first_quote_failed_then_yes():
    res, b = run([Y(BAD_Q), Y(RETRY_OK)])
    assert (res.outcome, res.branch) == ("yes", "second")
    assert res.calls[0].status == "quote_failed"


def test_qs_013_t4_first_invalid_then_no():
    res, b = run(["not json", N])
    assert (res.outcome, res.branch) == ("no", "second")
    assert res.calls[0].status == "invalid"


def test_qs_014_t5_second_on_first_window():
    res, b = run([U, Y(FIRST_OK)], retry=False)
    assert (res.outcome, res.branch) == ("yes", "second")
    assert user_text(b, 1).startswith("Question: Q2?")
    assert FIRST_TEXT in user_text(b, 1)


def test_qs_015_t5_unclear_allow():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": True})
    assert res.answer == "unclear" and res.outcome == "unclear_allow"


def test_qs_016_t5_failed_quote_then_no():
    res, b = run([Y(BAD_Q), N], retry=False)
    assert (res.outcome, res.branch) == ("no", "second")


def test_qs_017_never_third_call_all_unclear():
    res, b = run([U, U, U])
    assert len(b.requests) == 2 and len(res.calls) == 2


def test_qs_018_never_third_call_no_no():
    res, b = run([N, N, N])
    assert len(b.requests) == 2


def test_qs_019_call1_wording1_on_first_window():
    res, b = run([Y(FIRST_OK)])
    assert user_text(b, 0).split("\n")[0] == "Question: Q1?"
    assert FIRST_TEXT in user_text(b, 0)


def test_qs_020_second_equals_question_sent_as_is():
    res, b = run([U, U], second="Q1?")
    assert len(b.requests) == 2
    assert user_text(b, 0).startswith("Question: Q1?")
    assert user_text(b, 1).startswith("Question: Q1?")


def test_qs_021_empty_second_raises_at_call_2():
    b = FakeB([U, U])
    with pytest.raises(QuestionEntryError):
        ask(entry(second=""), PEND, wins(True), b)
    assert len(b.requests) == 1


def test_qs_022_empty_second_unused_when_call1_yes():
    res, b = run([Y(FIRST_OK)], second="")
    assert res.outcome == "yes"


def test_qs_023_on_unclear_allow():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": True})
    assert res.outcome == "unclear_allow"


def test_qs_024_on_unclear_block():
    res, b = run([U, U], retry=False, on_unclear="block")
    assert res.outcome == "unclear_block"


def test_qs_025_allow_empty_mapping():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={})
    assert res.outcome == "unclear_block" and res.detail == "no allow entry"


def test_qs_026_allow_missing_one_fact():
    res, b = run([U, U], retry=False, on_unclear="allow", facts=["f", "g"], allow={"f": True})
    assert res.outcome == "unclear_block" and res.detail == "no allow entry"


def test_qs_027_allow_non_bool_value():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": "yes"})
    assert res.outcome == "unclear_block"


def test_qs_028_allow_is_list():
    res, b = run([U, U], retry=False, on_unclear="allow", allow=[True])
    assert res.outcome == "unclear_block"


def test_qs_029_allow_false_value_still_allow():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": False})
    assert res.outcome == "unclear_allow"


def test_qs_030_allow_two_facts():
    res, b = run([U, U], retry=False, on_unclear="allow", facts=["f", "g"], allow={"f": True, "g": False})
    assert res.outcome == "unclear_allow"


def test_qs_031_on_unclear_missing():
    res, b = run([U, U], retry=False, on_unclear=_DEL)
    assert res.outcome == "unclear_block" and res.detail == "bad on_unclear"


def test_qs_032_on_unclear_other_string():
    res, b = run([U, U], retry=False, on_unclear="ALLOW")
    assert res.outcome == "unclear_block" and res.detail == "bad on_unclear"


def test_qs_033_on_unclear_non_string():
    res, b = run([U, U], retry=False, on_unclear=1)
    assert res.outcome == "unclear_block" and res.detail == "bad on_unclear"


def test_qs_034_allow_not_used_for_yes():
    res, b = run([Y(FIRST_OK)], on_unclear="allow")
    assert res.outcome == "yes"


def test_qs_035_allow_not_used_for_no():
    res, b = run([N], retry=False, on_unclear="allow")
    assert res.outcome == "no"


def test_qs_067_t4_failed_quote_second_is_unclear():
    res, b = run([U, Y(BAD_Q)], on_unclear="block")
    assert res.answer == "unclear" and res.outcome == "unclear_block" and res.branch == "second"
    assert res.calls[1].status == "quote_failed"


def test_qs_068_t4_invalid_second_is_unclear():
    res, b = run([U, "banana"], on_unclear="block")
    assert res.answer == "unclear" and res.outcome == "unclear_block"
    assert res.calls[1].status == "invalid"


def test_qs_069_t5_failed_quote_second_is_unclear():
    res, b = run([U, Y(BAD_Q)], retry=False)
    assert res.answer == "unclear" and res.outcome == "unclear_block"


def test_qs_071_t3_empty_second_not_used():
    res, b = run([N, N], second="")
    assert res.outcome == "no"
    assert user_text(b, 1).startswith("Question: Q1?")


def test_qs_072_allow_key_absent():
    res, b = run([U, U], retry=False, on_unclear="allow", allow=_DEL)
    assert res.outcome == "unclear_block"


def test_qs_073_allow_int_not_bool():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": 1})
    assert res.outcome == "unclear_block"


def test_qs_074_allow_extra_names_ignored():
    res, b = run([U, U], retry=False, on_unclear="allow", allow={"f": True, "other": "x"})
    assert res.outcome == "unclear_allow"


def test_qs_075_extra_key_invalid_then_no():
    extra = json.dumps({"answer": "yes", "quote": FIRST_OK, "why": "x"})
    res, b = run([extra, N])
    assert res.calls[0].status == "invalid"
    assert user_text(b, 1).startswith("Question: Q2?")
    assert (res.outcome, res.branch) == ("no", "second")
