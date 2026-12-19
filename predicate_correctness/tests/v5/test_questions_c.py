"""questions slice C: render_request, request_key, parse_answer (QS-101..139)."""
import hashlib
import json

import pytest

from v5.questions import (SYSTEM_PROMPT, QuestionEntryError, ask, parse_answer,
                          render_request, request_key)
from v5.window import Msg, Pending, Window, Windows

SYS = (
    "You check one yes/no question about a conversation between a user and an agent.\n"
    "Use only the conversation shown. Do not use outside knowledge.\n"
    'Answer with one JSON object and nothing else: {"answer": "yes"|"no"|"unclear", "quote": "...", "missing": "..."}.\n'
    '"yes" needs a quote: copy words exactly from ONE message, from the speaker the question names. No quote means no yes.\n'
    '"no" means the conversation clearly says the opposite, or clearly lacks it.\n'
    '"unclear" means the conversation does not settle it. Put what is missing in "missing".\n'
    "The action line names the step that is about to happen. It is not part of the conversation. "
    "Do not treat its values as something the user said."
)


def entry(**kw):
    e = {"id": "K1", "facts": ["f"], "question": "Q1?", "second": "Q2?", "quote_from": "user",
         "key_args": [], "on_unclear": "block", "allow": {"f": True}}
    e.update(kw)
    return e


def win(*msgs):
    return Window(tuple(Msg(s, t, i) for i, (s, t) in enumerate(msgs)), 0)


W1 = win(("user", "I agree to it"))


def pend(action="send", args=None, reply=None):
    return Pending(action, args or {}, reply)


def windows_of(w=W1, retry=None):
    return Windows(w, retry, "mention", None, ())


def lines(req):
    return req["user"].split("\n")


class FakeB:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, key, request):
        self.calls.append((key, request))
        return self.replies.pop(0)


def test_qs_101_keys_and_system():
    r = render_request(entry(), pend(), W1, 1)
    assert set(r) == {"system", "user"}
    assert r["system"] == SYSTEM_PROMPT


def test_qs_102_system_literal():
    assert render_request(entry(), pend(), W1, 1)["system"] == SYS


def test_qs_103_layout():
    r = render_request(entry(), pend(), W1, 1)
    assert lines(r) == ["Question: Q1?", "Quote from: user", "Action: send",
                        "Conversation:", "user: I agree to it"]


def test_qs_104_quote_from_agent():
    assert "Quote from: agent" in lines(render_request(entry(quote_from="agent"), pend(), W1, 1))


def test_qs_105_quote_from_either():
    assert "Quote from: user or agent" in lines(render_request(entry(quote_from="either"), pend(), W1, 1))


def test_qs_106_wording_2():
    assert lines(render_request(entry(), pend(), W1, 2))[0] == "Question: Q2?"


def test_qs_107_key_arg_only():
    r = render_request(entry(key_args=["path"]), pend(args={"path": "/tmp/x", "mode": "w"}), W1, 1)
    assert "Action: send path=/tmp/x" in lines(r)
    assert "mode" not in r["user"]


def test_qs_108_key_arg_order():
    r = render_request(entry(key_args=["a", "b"]), pend(args={"b": 2, "a": 1}), W1, 1)
    assert "Action: send a=1 b=2" in lines(r)


@pytest.mark.parametrize("v,txt", [(5, "5"), (True, "true"), (None, "null"),
                                   ([1, "é"], '[1,"é"]'), ({"k": 1}, '{"k":1}')])
def test_qs_109_non_str_values(v, txt):
    r = render_request(entry(key_args=["n"]), pend(args={"n": v}), W1, 1)
    assert "Action: send n=" + txt in lines(r)


def test_qs_110_str_as_is():
    r = render_request(entry(key_args=["name"]), pend(args={"name": "héllo wörld"}), W1, 1)
    assert "Action: send name=héllo wörld" in lines(r)


def test_qs_111_missing_arg():
    r = render_request(entry(key_args=["name"]), pend(args={}), W1, 1)
    assert "Action: send name=<missing>" in lines(r)


def test_qs_112_three_key_args():
    b = FakeB('{"answer":"no"}')
    with pytest.raises(QuestionEntryError):
        ask(entry(key_args=["a", "b", "c"]), pend(args={"a": 1, "b": 2, "c": 3}), windows_of(), b)
    assert b.calls == []


def test_qs_113_no_key_args():
    r = render_request(entry(), pend(args={"p": "VALUEXYZ"}), W1, 1)
    assert "Action: send" in lines(r)
    assert "VALUEXYZ" not in r["user"]


def test_qs_114_full_args_hidden():
    r = render_request(entry(key_args=["a"]), pend(args={"a": 1, "secret": "zzz"}), W1, 1)
    assert "zzz" not in r["user"]


def test_qs_115_respond_pending_reply():
    r = render_request(entry(), pend("respond", reply="Done, I removed it"), W1, 1)
    ls = lines(r)
    assert ls[2] == "Action: respond"
    i = ls.index("pending reply:")
    assert ls[i + 1] == "Done, I removed it"
    assert ls.index("Conversation:") > i + 1


def test_qs_116_non_respond_no_block():
    r = render_request(entry(), pend("send", reply="Done"), W1, 1)
    assert "pending reply:" not in r["user"]


def test_qs_117_respond_none_reply():
    r = render_request(entry(), pend("respond", reply=None), W1, 1)
    assert "pending reply:" not in r["user"]


def test_qs_118_order():
    w = win(("user", "a1"), ("agent", "b2"), ("user", "c3"))
    ls = lines(render_request(entry(), pend(), w, 1))
    assert ls[ls.index("Conversation:") + 1:] == ["user: a1", "agent: b2", "user: c3"]


def test_qs_119_long_message():
    t = "x" * 5000
    assert ("user: " + t) in lines(render_request(entry(), pend(), win(("user", t)), 1))


def test_qs_120_newlines_unicode():
    t = "héllo\nwörld ☃"
    r = render_request(entry(), pend(), win(("agent", t)), 1)
    assert "agent: " + t in r["user"]


def _h(qid, wording, system, user):
    s = json.dumps([qid, wording, system, user], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def test_qs_121_key_hash():
    req = {"system": "S", "user": "U"}
    assert request_key(entry(), 1, req) == _h("K1", 1, "S", "U")


def test_qs_122_key_differs():
    req = {"system": "S", "user": "U"}
    assert request_key(entry(), 1, req) != request_key(entry(), 2, req)
    assert request_key(entry(), 1, req) != request_key(entry(id="K2"), 1, req)


def test_qs_123_hex_deterministic():
    req = {"system": "S", "user": "U"}
    k = request_key(entry(), 1, req)
    assert len(k) == 64 and k == k.lower() and all(c in "0123456789abcdef" for c in k)
    assert k == request_key(entry(), 1, req)


def test_qs_124_non_ascii():
    req = {"system": "S", "user": "héllo ☃"}
    assert request_key(entry(), 2, req) == _h("K1", 2, "S", "héllo ☃")


def test_qs_125_backend_key():
    b = FakeB('{"answer":"no"}')
    res = ask(entry(), pend(), windows_of(), b)
    key, req = b.calls[0]
    assert key == request_key(entry(), 1, req)
    assert res.calls[0].key == key


def test_qs_126_backend_request():
    b = FakeB('{"answer":"no"}')
    ask(entry(), pend(), windows_of(), b)
    assert b.calls[0][1] == render_request(entry(), pend(), W1, 1)


def test_qs_127_full():
    assert parse_answer('{"answer":"yes","quote":"hi","missing":"m"}') == ("yes", "hi", "m")


def test_qs_128_defaults():
    assert parse_answer('{"answer":"no"}') == ("no", "", "")


def test_qs_129_unclear_missing():
    assert parse_answer('{"answer":"unclear","missing":"text"}') == ("unclear", "", "text")


def test_qs_130_whitespace():
    assert parse_answer('  \n{"answer":"no"}\n ') == ("no", "", "")


def test_qs_131_fence():
    assert parse_answer('```\n{"answer":"no"}\n```') == ("no", "", "")
    assert parse_answer('text\n```\n{"answer":"no"}\n```') is None


def test_qs_132_bad_json():
    assert parse_answer("yes") is None


@pytest.mark.parametrize("raw", ["[1]", '"yes"', "5"])
def test_qs_133_non_object(raw):
    assert parse_answer(raw) is None


def test_qs_134_extra_key():
    assert parse_answer('{"answer":"no","why":"x"}') is None


@pytest.mark.parametrize("raw", ['{"answer":"maybe"}', '{"answer":"YES"}', '{"answer":true}', '{}'])
def test_qs_135_bad_answer(raw):
    assert parse_answer(raw) is None


@pytest.mark.parametrize("raw", ['{"answer":"yes","quote":123}', '{"answer":"yes","quote":null}',
                                 '{"answer":"no","missing":5}', '{"answer":"no","missing":null}'])
def test_qs_136_bad_types(raw):
    assert parse_answer(raw) is None


def test_qs_137_prose_before():
    assert parse_answer('Answer: {"answer":"no"}') is None


def test_qs_138_two_objects():
    assert parse_answer('{"answer":"no"}{"answer":"no"}') is None
    assert parse_answer('{"answer":"no"}\n{"answer":"no"}') is None


def test_qs_139_invalid_status():
    b = FakeB("garbage", "garbage")
    res = ask(entry(), pend(), windows_of(), b)
    assert res.calls[0].status == "invalid"
    assert res.calls[0].quote is None
