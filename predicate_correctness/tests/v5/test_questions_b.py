"""Slice B of questions cases (QS-036..066, 076..079): empty window, set answer, no backend, errors."""
from pathlib import Path
import json

import pytest

from v5.backends import AnswerPending, BackendError, StaleAnswer
from v5.paid_gate import PaidCallRefused
from v5.questions import QuestionEntryError, QResult, ask, render_request, request_key
from v5.window import Msg, Pending, Window, Windows


def Y(q):
    return json.dumps({"answer": "yes", "quote": q})


N = json.dumps({"answer": "no"})
U = json.dumps({"answer": "unclear"})


class FakeB:
    """Scripted backend: each item is a reply string or an exception to raise."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls = []

    def complete(self, key, request):
        self.calls.append((key, request))
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def entry(**kw):
    e = {"id": "K1", "facts": ["f"], "question": "Q1?", "second": "Q2?", "quote_from": "user",
         "key_args": [], "on_unclear": "block", "allow": {"f": True}}
    e.update(kw)
    return e


def win(*texts, speaker="user"):
    return Window(msgs=tuple(Msg(speaker, t, i) for i, t in enumerate(texts)), start=0 if texts else None)


EMPTY = Window(msgs=(), start=None)


def ws(first=None, retry=None, kind="mention"):
    return Windows(first=first if first is not None else win("I agree to it"), retry=retry,
                   kind=kind, floor=None, match_ids=())


def pend(action="send", args=None, reply_text=None):
    return Pending(action=action, args=args or {}, reply_text=reply_text)


# ---- empty window

def test_qs_036_empty_window_no_call():
    b = FakeB()
    r = ask(entry(), pend(), ws(first=EMPTY, kind="empty"), b)
    assert b.calls == []
    assert (r.outcome, r.answer, r.branch, r.calls, r.quote) == ("no", "no", "empty_window", (), None)


def test_qs_037_empty_window_ignores_retry():
    b = FakeB()
    r = ask(entry(), pend(), ws(first=EMPTY, retry=win("later words"), kind="empty"), b)
    assert b.calls == []
    assert r.branch == "empty_window"
    assert r.outcome == "no"


def test_qs_038_empty_window_on_unclear_allow_still_no():
    b = FakeB()
    r = ask(entry(on_unclear="allow", allow={"f": True}), pend(), ws(first=EMPTY, kind="empty"), b)
    assert r.outcome == "no"
    assert r.outcome != "unclear_allow"
    assert b.calls == []


def test_qs_039_respond_with_reply_text_empty_window_calls_backend():
    b = FakeB(N)
    r = ask(entry(), pend("respond", reply_text="Sure, deleting it"), ws(first=EMPTY, kind="empty"), b)
    assert len(b.calls) == 1
    user = b.calls[0][1]["user"]
    assert "pending reply:\nSure, deleting it" in user
    assert user.endswith("Conversation:")
    assert r.branch != "empty_window"


def test_qs_040_respond_empty_reply_text_is_empty_window():
    b = FakeB()
    r = ask(entry(), pend("respond", reply_text=""), ws(first=EMPTY, kind="empty"), b)
    assert b.calls == []
    assert r.branch == "empty_window"


def test_qs_041_respond_none_reply_text_is_empty_window():
    b = FakeB()
    r = ask(entry(), pend("respond", reply_text=None), ws(first=EMPTY, kind="empty"), b)
    assert b.calls == []
    assert r.branch == "empty_window"


def test_qs_042_non_respond_reply_text_ignored():
    b = FakeB()
    r = ask(entry(), pend("send", reply_text="Some reply"), ws(first=EMPTY, kind="empty"), b)
    assert b.calls == []
    assert r.branch == "empty_window"


def test_qs_043_window_kind_empty_copied():
    r = ask(entry(), pend(), ws(first=EMPTY, kind="empty"), FakeB())
    assert r.window_kind == "empty"


@pytest.mark.parametrize("kind", ["mention", "fallback"])
def test_qs_044_window_kind_copied(kind):
    r = ask(entry(), pend(), ws(kind=kind), FakeB(Y("I agree")))
    assert r.window_kind == kind


# ---- set answers (outcome/answer pending G3-A1: not asserted)

def test_qs_045_set_answer_block():
    b = FakeB()
    r = ask(entry(), pend(), ws(), b, set_answer="block")
    # outcome pending G3-A1
    assert b.calls == []
    assert (r.branch, r.calls, r.quote) == ("set_answer", (), None)


def test_qs_046_set_answer_allow():
    b = FakeB()
    r = ask(entry(), pend(), ws(), b, set_answer="allow")
    # outcome pending G3-A1
    assert b.calls == []
    assert (r.branch, r.calls, r.quote) == ("set_answer", (), None)


def test_qs_047_set_answer_beats_empty_window():
    b = FakeB()
    r = ask(entry(), pend(), ws(first=EMPTY, kind="empty"), b, set_answer="block")
    assert r.branch == "set_answer"
    assert b.calls == []


def test_qs_048_set_answer_with_no_backend():
    r = ask(entry(), pend(), ws(), None, set_answer="block")
    assert r.branch == "set_answer"
    assert r.outcome != "error"


def test_qs_049_set_answer_leaves_cache_alone():
    cache = {}
    ask(entry(), pend(), ws(), FakeB(), set_answer="block", cache=cache)
    assert cache == {}


@pytest.mark.parametrize("bad", ["yes", "no", "unclear", "maybe"])
def test_qs_050_bad_set_answer_raises(bad):
    b = FakeB()
    with pytest.raises(QuestionEntryError):
        ask(entry(), pend(), ws(), b, set_answer=bad)
    assert b.calls == []


def test_qs_051_set_answer_not_inverted_by_not():
    r1 = ask(entry(question="Is X?"), pend(), ws(), FakeB(), set_answer="block")
    r2 = ask(entry(question="Is X NOT true?"), pend(), ws(), FakeB(), set_answer="block")
    # exact outcome pending G3-A1; the two must match
    assert r1 == r2
    assert r1.branch == "set_answer"
    assert r1.calls == ()


# ---- no backend

def test_qs_052_no_backend():
    r = ask(entry(), pend(), ws(), None)
    assert (r.outcome, r.branch, r.detail, r.answer) == ("error", "error", "no backend", None)


def test_qs_053_no_backend_beats_empty_window():
    r = ask(entry(), pend(), ws(first=EMPTY, kind="empty"), None)
    assert r.outcome == "error"
    assert r.branch == "error"


def test_qs_076_no_backend_beats_cache():
    e, p, w = entry(), pend(), ws()
    req = render_request(e, p, w.first, 1)
    cache = {request_key(e, 1, req): Y("I agree")}
    r = ask(e, p, w, None, cache=cache)
    assert (r.outcome, r.detail, r.branch) == ("error", "no backend", "error")


# ---- backend errors

def test_qs_054_backend_error_call1():
    r = ask(entry(), pend(), ws(), FakeB(RuntimeError("boom")))
    assert (r.outcome, r.branch, r.detail, r.answer) == ("error", "error", "boom", None)


def test_qs_055_error_at_call2_after_unclear():
    r = ask(entry(), pend(), ws(), FakeB(U, RuntimeError("boom")))
    assert r.outcome == "error"
    assert r.answer is None


def test_qs_056_error_at_call2_after_no_with_retry():
    r = ask(entry(), pend(), ws(retry=win("I agree to it", "more")), FakeB(N, RuntimeError("boom")))
    assert r.outcome == "error"
    assert r.outcome != "no"


def test_qs_057_backend_error_class():
    r = ask(entry(), pend(), ws(), FakeB(BackendError("x")))
    assert r.outcome == "error"
    assert r.branch == "error"


def test_qs_058_paid_call_refused_propagates():
    exc = PaidCallRefused("no money")
    with pytest.raises(PaidCallRefused) as ei:
        ask(entry(), pend(), ws(), FakeB(exc))
    assert ei.value is exc


def test_qs_059_answer_pending_propagates():
    with pytest.raises(AnswerPending):
        ask(entry(), pend(), ws(), FakeB(AnswerPending("k", Path("/tmp/dummy_req.json"))))


def test_qs_060_stale_answer_propagates():
    with pytest.raises(StaleAnswer):
        ask(entry(), pend(), ws(), FakeB(StaleAnswer("k", Path("/tmp/dummy_ans.json"))))


def test_qs_061_error_not_retried():
    b = FakeB(RuntimeError("boom"), Y("I agree"))
    ask(entry(), pend(), ws(), b)
    assert len(b.calls) == 1


# ---- misc

def test_qs_062_qid_from_entry():
    r = ask(entry(), pend(), ws(), FakeB(Y("I agree")))
    assert isinstance(r, QResult)
    assert r.qid == "K1"


def test_qs_063_missing_question_raises():
    e = entry()
    del e["question"]
    b = FakeB()
    with pytest.raises(QuestionEntryError):
        ask(e, pend(), ws(), b)
    assert b.calls == []


def test_qs_064_missing_id_raises():
    e = entry()
    del e["id"]
    b = FakeB()
    with pytest.raises(QuestionEntryError):
        ask(e, pend(), ws(), b)
    assert b.calls == []


def test_qs_065_answer_unclear_and_none_on_error():
    r = ask(entry(), pend(), ws(), FakeB(U, U))
    assert r.answer == "unclear"
    r2 = ask(entry(), pend(), ws(), FakeB(RuntimeError("boom")))
    assert r2.answer is None


def test_qs_066_no_state_between_calls():
    b = FakeB(Y("I agree"), Y("I agree"))
    r1 = ask(entry(), pend(), ws(), b)
    r2 = ask(entry(), pend(), ws(), b)
    assert r1 == r2
    assert len(b.calls) == 2


def test_qs_077_respond_quote_from_pending_reply():
    b = FakeB(Y("removed it"))
    r = ask(entry(quote_from="agent"), pend("respond", reply_text="I removed it"),
            ws(first=EMPTY, kind="empty"), b)
    assert (r.outcome, r.branch) == ("yes", "yes_first")
    assert len(b.calls) == 1


def test_qs_078_paid_refused_at_call2():
    exc = PaidCallRefused("no money")
    with pytest.raises(PaidCallRefused) as ei:
        ask(entry(), pend(), ws(), FakeB(U, exc))
    assert ei.value is exc


def test_qs_079_answer_pending_at_call2():
    with pytest.raises(AnswerPending):
        ask(entry(), pend(), ws(retry=win("I agree to it", "more")), FakeB(N, AnswerPending("k", Path("/tmp/dummy_req.json"))))
