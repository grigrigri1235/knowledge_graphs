"""questions slice D: quote_ok (QS-140..165, 191)."""
import json

import pytest

from v5.questions import ask, quote_ok
from v5.window import Msg, Pending, Window, Windows


def W(*pairs):
    return Window(msgs=tuple(Msg(s, t, i) for i, (s, t) in enumerate(pairs)), start=0)


def P(action="send", reply=None):
    return Pending(action=action, args={}, reply_text=reply)


def uw(text):
    return W(("user", text))


def aw(text):
    return W(("agent", text))


def test_qs_140_whole_message():
    assert quote_ok("I agree to it", "user", uw("I agree to it"), P()) is True


def test_qs_141_substring_word_boundaries():
    assert quote_ok("agree to", "user", uw("I agree to it"), P()) is True


def test_qs_142_es_from_yes():
    assert quote_ok("es", "user", uw("yes"), P()) is False


def test_qs_143_boundary_start_and_end():
    w = uw("I agree to it")
    assert quote_ok("gree", "user", w, P()) is False
    assert quote_ok("agre", "user", w, P()) is False


def test_qs_144_spans_two_messages():
    w = W(("user", "I agree"), ("user", "to it"))
    assert quote_ok("I agree to it", "user", w, P()) is False


def test_qs_145_case_difference():
    assert quote_ok("i agree", "user", uw("I AGREE"), P()) is True
    assert quote_ok("I AGREE", "user", uw("i agree"), P()) is True


def test_qs_146_whitespace_runs():
    assert quote_ok("I agree to it", "user", uw("I  agree\n\t to   it"), P()) is True


def test_qs_147_quote_padding_stripped():
    assert quote_ok("  I agree  ", "user", uw("I agree to it"), P()) is True


def test_qs_148_curly_quotes():
    assert quote_ok('"yes"', "user", uw("\u201cyes\u201d"), P()) is True
    assert quote_ok("it's", "user", uw("it\u2019s fine"), P()) is True
    assert quote_ok("\u201cyes\u201d", "user", uw('"yes"'), P()) is True
    assert quote_ok("it\u2019s", "user", uw("it's fine"), P()) is True


def test_qs_149_markdown_removed():
    assert quote_ok("I agree", "user", uw("**I agree** with `it`"), P()) is True
    assert quote_ok("agree with it", "user", uw("**I agree** with `it`"), P()) is True


def test_qs_150_underscore_kept():
    assert quote_ok("snake_case", "user", uw("snakecase"), P()) is False
    assert quote_ok("snake_case", "user", uw("snake_case"), P()) is True


def test_qs_151_empty_quote():
    assert quote_ok("", "user", uw("I agree"), P()) is False
    assert quote_ok("   ", "user", uw("I agree"), P()) is False


def test_qs_152_not_in_window():
    assert quote_ok("never said", "user", uw("I agree"), P()) is False


def test_qs_153_other_window():
    first = uw("I agree")
    retry = uw("completely different")
    assert quote_ok("completely different", "user", first, P()) is False
    assert quote_ok("completely different", "user", retry, P()) is True


def test_qs_154_user_quote_in_agent_msg():
    assert quote_ok("I agree", "user", aw("I agree"), P()) is False


def test_qs_155_agent_speaker():
    assert quote_ok("I agree", "agent", uw("I agree"), P()) is False
    assert quote_ok("I agree", "agent", aw("I agree"), P()) is True


def test_qs_156_either():
    assert quote_ok("I agree", "either", uw("I agree"), P()) is True
    assert quote_ok("I agree", "either", aw("I agree"), P()) is True


@pytest.mark.parametrize("speaker", ["both", "", "User"])
def test_qs_157_bad_speaker(speaker):
    w = W(("user", "I agree"), ("agent", "I agree"))
    assert quote_ok("I agree", speaker, w, P()) is False


class FakeB:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, key, request):
        self.calls.append((key, request))
        return self.replies.pop(0)


def test_qs_158_ask_bad_quote_from_unresolved():
    entry = {"id": "K1", "facts": ["f"], "question": "Q1?", "second": "Q2?",
             "quote_from": "both", "key_args": [], "on_unclear": "block",
             "allow": {"f": True}}
    win = uw("I agree to it")
    windows = Windows(first=win, retry=None, kind="mention", floor=None, match_ids=())
    b = FakeB([json.dumps({"answer": "yes", "quote": "I agree"}),
               json.dumps({"answer": "no"})])
    res = ask(entry, P(), windows, b)
    assert len(b.calls) == 2
    assert res.calls[0].status == "quote_failed"


def test_qs_159_respond_agent_reply_text():
    w = uw("hello there")
    assert quote_ok("sending it now", "agent", w, P("respond", "OK, sending it now")) is True


def test_qs_160_respond_either_reply_text():
    w = uw("hello there")
    assert quote_ok("sending it now", "either", w, P("respond", "OK, sending it now")) is True


def test_qs_161_respond_user_reply_text_only():
    w = uw("hello there")
    assert quote_ok("sending it now", "user", w, P("respond", "OK, sending it now")) is False


def test_qs_162_non_respond_ignores_reply_text():
    w = uw("hello there")
    assert quote_ok("sending it now", "agent", w, P("send", "OK, sending it now")) is False


def test_qs_163_respond_spans_window_and_reply():
    w = aw("I will do it")
    assert quote_ok("do it now please", "agent", w, P("respond", "now please")) is False


@pytest.mark.parametrize("quote,speaker,mk", [
    ("user", "user", uw), ("agent", "agent", aw),
    ("User:", "user", uw), ("agent:", "agent", aw),
])
def test_qs_164_bare_speaker_label(quote, speaker, mk):
    w = mk("the user said yes, and the agent: replied")
    assert quote_ok(quote, speaker, w, P()) is False


def test_qs_165_label_plus_words_ok():
    assert quote_ok("user said yes", "user", uw("the user said yes to it"), P()) is True


def test_qs_191_punctuation_after_word():
    assert quote_ok("I agree", "user", uw("I agree, fine."), P()) is True
