"""Slice E of questions cases (QS-166..190): quote check in ask, CallLog, cache, misc."""
from pathlib import Path
import json

import pytest

from v5.backends import AnswerPending, BackendError, StaleAnswer
from v5.questions import ask, render_request, request_key
from v5.window import Msg, Pending, Window, Windows

OUTCOMES = {"yes", "no", "unclear_allow", "unclear_block", "error"}


def entry(**kw):
    e = {"id": "K1", "facts": ["f"], "question": "Q?", "second": "Q2?", "quote_from": "user",
         "key_args": [], "on_unclear": "block", "allow": {"f": True}}
    e.update(kw)
    return e


def win(*texts, speaker="user"):
    return Window(tuple(Msg(speaker, t, i) for i, t in enumerate(texts)), 0 if texts else None)


def wins(first, retry=None, kind="mention"):
    return Windows(first, retry, kind, None, ())


def pend():
    return Pending("act", {}, None)


def R(answer, quote="", missing=""):
    return json.dumps({"answer": answer, "quote": quote, "missing": missing})


class Fake:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.keys = []

    def complete(self, key, request):
        self.keys.append(key)
        self.requests.append(request)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


class Boom:
    def complete(self, key, request):
        raise AssertionError("backend must not be called")


def key_of(e, wording, window):
    return request_key(e, wording, render_request(e, pend(), window, wording))


FIRST = win("yes please go ahead")
OTHER = win("something else entirely")


def test_qs_166_yes_empty_quote_unresolved():
    b = Fake(R("yes", ""), R("unclear"))
    r = ask(entry(), pend(), wins(FIRST), b)
    assert r.calls[0].status == "quote_failed"
    assert r.branch == "second" and len(r.calls) == 2
    assert r.outcome == "unclear_block"


def test_qs_167_call2_yes_bad_quote_gives_no():
    b = Fake(R("no"), R("yes", "not in window"))
    r = ask(entry(), pend(), wins(FIRST, OTHER), b)
    assert r.branch == "retry" and r.outcome == "no"
    assert r.calls[1].status == "quote_failed"


def test_qs_168_no_and_unclear_skip_quote_check():
    r = ask(entry(), pend(), wins(FIRST), Fake(R("no", "bogus bogus")))
    assert r.outcome == "no" and r.calls[0].status == "no"
    r = ask(entry(), pend(), wins(FIRST), Fake(R("unclear", "bogus bogus"), R("no")))
    assert r.calls[0].status == "unclear" and r.outcome == "no"


def test_qs_169_t3_call2_quote_only_in_first_window():
    b = Fake(R("no"), R("yes", "yes please"))
    r = ask(entry(), pend(), wins(FIRST, OTHER), b)
    assert r.calls[1].status == "quote_failed"
    assert r.outcome == "no"


def test_qs_170_t5_call2_reads_first_window():
    b = Fake(R("unclear"), R("yes", "yes please"))
    r = ask(entry(), pend(), wins(FIRST), b)
    assert r.branch == "second" and r.outcome == "yes"
    assert r.calls[1].status == "yes"


def test_qs_171_call1_quote_only_in_retry_window():
    b = Fake(R("yes", "yes please"), R("no"))
    r = ask(entry(), pend(), wins(OTHER, FIRST), b)
    assert r.calls[0].status == "quote_failed"
    assert r.branch == "second" and r.calls[1].window == "retry"
    assert r.outcome == "no"


def test_qs_172_calllog_wording_window_cached():
    r = ask(entry(), pend(), wins(FIRST, OTHER), Fake(R("unclear"), R("no")))
    assert [(c.wording, c.window, c.cached) for c in r.calls] == [(1, "first", False), (2, "retry", False)]
    r = ask(entry(), pend(), wins(FIRST), Fake(R("unclear"), R("no")))
    assert [(c.wording, c.window) for c in r.calls] == [(1, "first"), (2, "first")]


def test_qs_173_calllog_quote_only_for_yes():
    r = ask(entry(), pend(), wins(FIRST), Fake(R("yes", "yes please")))
    assert r.calls[0].status == "yes" and r.calls[0].quote == "yes please"
    r = ask(entry(), pend(), wins(FIRST), Fake(R("no", "x")))
    assert r.calls[0].quote is None
    r = ask(entry(), pend(), wins(FIRST), Fake(R("unclear", "x"), R("no")))
    assert r.calls[0].quote is None
    r = ask(entry(), pend(), wins(FIRST), Fake("garbage", R("no")))
    assert r.calls[0].status == "invalid" and r.calls[0].quote is None


def test_qs_174_result_quote_is_deciding_yes():
    b = Fake(R("no"), R("yes", "something else"))
    r = ask(entry(), pend(), wins(FIRST, OTHER), b)
    assert r.outcome == "yes" and r.quote == "something else"
    r = ask(entry(), pend(), wins(FIRST), Fake(R("no")))
    assert r.outcome == "no" and r.quote is None


def test_qs_175_cache_stores_raw_reply_with_fence():
    raw = "```\n" + R("yes", "yes please") + "\n```"
    cache = {}
    r = ask(entry(), pend(), wins(FIRST), Fake(raw), cache=cache)
    assert r.outcome == "yes"
    assert cache == {r.calls[0].key: raw}


def test_qs_176_cache_hit_skips_backend():
    e = entry()
    k = key_of(e, 1, FIRST)
    cache = {k: R("yes", "yes please")}
    r = ask(e, pend(), wins(FIRST), Boom(), cache=cache)
    assert r.calls[0].cached is True and r.calls[0].key == k
    assert r.outcome == "yes" and r.quote == "yes please"


def test_qs_177_cache_hit_requote_checked():
    e = entry()
    k = key_of(e, 1, OTHER)
    cache = {k: R("yes", "yes please")}
    r = ask(e, pend(), wins(OTHER), Fake(R("no")), cache=cache)
    assert r.calls[0].cached is True and r.calls[0].status == "quote_failed"


def test_qs_178_cached_invalid_reply_parsed_again():
    e = entry()
    k = key_of(e, 1, FIRST)
    cache = {k: "not json"}
    r = ask(e, pend(), wins(FIRST), Fake(R("no")), cache=cache)
    assert r.calls[0].status == "invalid" and r.calls[0].cached is True


def test_qs_179_backend_error_not_cached():
    cache = {}
    r = ask(entry(), pend(), wins(FIRST), Fake(BackendError("down")), cache=cache)
    assert r.outcome == "error"
    assert cache == {}


@pytest.mark.parametrize("exc", [AnswerPending("k", Path("/tmp/dummy_req.json")), StaleAnswer("k", Path("/tmp/dummy_ans.json"))])
def test_qs_180_pending_stale_not_cached(exc):
    cache = {}
    b = Fake(R("unclear"), exc)
    with pytest.raises(type(exc)):
        ask(entry(), pend(), wins(FIRST), b, cache=cache)
    assert list(cache) == b.keys[:1]
    assert cache[b.keys[0]] == R("unclear")


def test_qs_181_cache_hits_count_in_calls():
    e = entry()
    cache = {key_of(e, 1, FIRST): R("unclear"), key_of(e, 2, FIRST): R("no")}
    r = ask(e, pend(), wins(FIRST), Boom(), cache=cache)
    assert len(r.calls) == 2 and all(c.cached for c in r.calls)


def test_qs_182_cache_none_ok():
    r = ask(entry(), pend(), wins(FIRST), Fake(R("yes", "yes please")), cache=None)
    assert r.outcome == "yes" and r.calls[0].cached is False


def test_qs_183_shared_cache_second_run_no_backend_calls():
    cache = {}
    b = Fake(R("unclear"), R("no"))
    r1 = ask(entry(), pend(), wins(FIRST), b, cache=cache)
    n = len(b.requests)
    assert n == 2
    r2 = ask(entry(), pend(), wins(FIRST), b, cache=cache)
    assert len(b.requests) == n
    assert r2.outcome == r1.outcome and all(c.cached for c in r2.calls)


def test_qs_184_wordings_have_different_cache_keys():
    cache = {}
    r = ask(entry(), pend(), wins(FIRST), Fake(R("unclear"), R("no")), cache=cache)
    assert r.calls[0].key != r.calls[1].key
    assert len(cache) == 2


def test_qs_185_question_text_untouched():
    q = "Did the user say NOT to Q1? (a) & b"
    b = Fake(R("no"))
    ask(entry(question=q), pend(), wins(FIRST), b)
    assert "Question: " + q in b.requests[0]["user"].split("\n")


@pytest.mark.parametrize("reply", [R("yes", "yes please"), R("no"), R("unclear")])
def test_qs_186_outcome_in_qoutcome_answer_not_bool(reply):
    r = ask(entry(), pend(), wins(FIRST), Fake(reply, R("unclear")))
    assert r.outcome in OUTCOMES
    assert not isinstance(r.answer, bool)
    assert r.answer in ("yes", "no", "unclear")


def test_qs_187_allow_polarity_not_read():
    r = ask(entry(allow={"f": False}), pend(), wins(FIRST), Fake(R("yes", "yes please")))
    assert r.outcome == "yes"


def test_qs_188_empty_window_no_with_on_unclear_allow():
    r = ask(entry(on_unclear="allow"), pend(), wins(win()), Boom())
    assert r.outcome == "no" and r.branch == "empty_window" and r.calls == ()


def test_qs_189_window_kind_copied_on_set_answer_and_no_backend():
    w = wins(FIRST, kind="fallback")
    r = ask(entry(), pend(), w, Boom(), set_answer="block")
    assert r.window_kind == "fallback" and r.branch == "set_answer"
    r = ask(entry(), pend(), w, None)
    assert r.window_kind == "fallback" and r.branch == "error"


def test_qs_190_detail_empty_on_yes_no():
    r = ask(entry(), pend(), wins(FIRST), Fake(R("yes", "yes please")))
    assert r.outcome == "yes" and r.detail == ""
    r = ask(entry(), pend(), wins(FIRST), Fake(R("no")))
    assert r.outcome == "no" and r.detail == ""
