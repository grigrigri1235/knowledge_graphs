"""Conversation tests, slice B: pairing and talk (cases CV-044..CV-069, 102, 104, 106, 109)."""
import pytest

from v5.conversation import ConversationError, Talk, parse


def S(text="policy"):
    return {"role": "system", "content": text}


def U(text):
    return {"role": "user", "content": text}


def A(text):
    return {"role": "assistant", "content": text, "tool_calls": None}


def _tc(cid, name, args="{}"):
    d = {"type": "function", "function": {"name": name, "arguments": args}}
    if cid is not None:
        d["id"] = cid
    return d


def AC(cid, name="f", args="{}", text=None):
    return {"role": "assistant", "content": text, "tool_calls": [_tc(cid, name, args)]}


def AC2(c1, c2, text=None):
    return {"role": "assistant", "content": text,
            "tool_calls": [_tc(c1, "f"), _tc(c2, "g")]}


def T(cid, content, name="f"):
    return {"role": "tool", "tool_call_id": cid, "name": name, "content": content}


def calls(conv):
    return [s.call for s in conv.steps if s.kind == "call"]


def test_cv_044_each_call_gets_own_output():
    c = calls(parse([AC("c1", "f"), T("c1", "a"), AC("c2", "g"), T("c2", "b")]))
    assert [x.output for x in c] == ["a", "b"]


def test_cv_045_match_by_id_not_order():
    c = calls(parse([AC2("c1", "c2"), T("c2", "b"), T("c1", "a")]))
    assert c[0].output == "a"
    assert c[1].output == "b"


def test_cv_046_first_tool_message_wins():
    c = calls(parse([AC("c1"), T("c1", "first"), T("c1", "second")]))
    assert c[0].output == "first"


def test_cv_047_unknown_tool_call_id_raises():
    with pytest.raises(ConversationError):
        parse([AC("c1"), T("zzz", "x")])


def test_cv_048_tool_message_without_calls_raises():
    with pytest.raises(ConversationError):
        parse([S(), U("hi"), T("c1", "x")])


def test_cv_049_null_tool_id_no_unmatched_call_raises():
    with pytest.raises(ConversationError):
        parse([U("hi"), T(None, "x")])


def test_cv_050_null_id_call_takes_next_tool_message():
    c = calls(parse([AC(None), T(None, "out")]))[0]
    assert c.output == "out"
    assert c.executed is True
    assert c.call_id is None


def test_cv_051_missing_id_key_takes_next_tool_message():
    m = AC(None)
    assert "id" not in m["tool_calls"][0]
    t = {"role": "tool", "name": "f", "content": "out"}  # no tool_call_id key
    c = calls(parse([m, t]))[0]
    assert c.output == "out"
    assert c.executed is True
    assert c.call_id is None


def test_cv_052_two_null_id_calls_in_order():
    c = calls(parse([AC2(None, None), T(None, "o1"), T(None, "o2")]))
    assert c[0].output == "o1"
    assert c[1].output == "o2"


def test_cv_053_null_id_call_skips_over_reply():
    c = calls(parse([AC(None), A("reply"), T(None, "late")]))[0]
    assert c.output == "late"


def test_cv_054_id_matched_message_is_not_unmatched():
    c = calls(parse([AC2("c1", None), T("c1", "x"), T(None, "y")]))
    assert c[0].output == "x"
    assert c[1].output == "y"


def test_cv_055_late_tool_message_still_matches():
    c = calls(parse([AC("c1"), A("r"), U("q"), T("c1", "late")]))[0]
    assert c.output == "late"
    assert c.executed is True


MSGS = [S(), U("u0"), A("a1"), U("u2")]


def test_cv_056_talk_before_all():
    conv = parse(MSGS)
    assert conv.talk_before(4) == [Talk(1, "user", "u0"), Talk(2, "agent", "a1"),
                                   Talk(3, "user", "u2")]


def test_cv_057_talk_before_strict_less_than():
    got = parse(MSGS).talk_before(3)
    assert [t.index for t in got] == [1, 2]


def test_cv_058_talk_before_system_only():
    assert parse(MSGS).talk_before(1) == []


def test_cv_059_talk_before_zero_and_negative():
    conv = parse(MSGS)
    assert conv.talk_before(0) == []
    assert conv.talk_before(-3) == []


def test_cv_060_talk_before_len_and_beyond():
    conv = parse(MSGS)
    full = [Talk(1, "user", "u0"), Talk(2, "agent", "a1"), Talk(3, "user", "u2")]
    assert conv.talk_before(len(MSGS)) == full
    assert conv.talk_before(len(MSGS) + 10) == full


def test_cv_061_system_and_tool_never_talk():
    conv = parse([S("some policy text"), AC("c1"), T("c1", "tool text")])
    assert conv.talk_before(10) == []


def test_cv_062_empty_text_is_not_talk():
    conv = parse([U(""), A(""), A(None)])
    assert conv.talk_before(10) == []


def test_cv_063_whitespace_only_is_talk_unchanged():
    got = parse([U("   ")]).talk_before(10)
    assert got == [Talk(0, "user", "   ")]


def test_cv_064_consecutive_user_messages_stay_separate():
    got = parse([U("a"), U("b"), U("c")]).talk_before(10)
    assert [(t.index, t.text) for t in got] == [(0, "a"), (1, "b"), (2, "c")]


def test_cv_065_agent_text_with_call_is_talk():
    conv = parse([U("x"), AC("c1", text="thinking"), T("c1", "o"), A("done")])
    got = conv.talk_before(10)
    assert [(t.index, t.role, t.text) for t in got] == [
        (0, "user", "x"), (1, "agent", "thinking"), (3, "agent", "done")]


def test_cv_066_call_with_no_content_no_talk_but_step():
    conv = parse([AC("c1", text=None), T("c1", "o")])
    assert conv.talk_before(10) == []
    assert [s.kind for s in conv.steps] == ["call"]


def test_cv_067_unicode_newlines_unchanged():
    text = "héllo\nwörld ✈"
    assert parse([U(text)]).talk_before(10)[0].text == text


def test_cv_068_roles_are_user_and_agent():
    got = parse([U("a"), A("b")]).talk_before(10)
    assert [t.role for t in got] == ["user", "agent"]


def test_cv_069_talk_index_matches_step_index():
    conv = parse([S(), U("q"), A("answer")])
    step = conv.steps[-1]
    assert step.kind == "reply"
    agent = [t for t in conv.talk_before(10) if t.role == "agent"][0]
    assert agent.index == step.index == 2


def test_cv_102_none_content_is_real_output():
    c = calls(parse([AC("c1"), T("c1", None)]))[0]
    assert c.output is None
    assert c.executed is True
    assert c.done is True


def test_cv_104_wrong_id_with_null_id_call_waiting_raises():
    with pytest.raises(ConversationError):
        parse([AC(None), T("zzz", "x")])


def test_cv_106_name_from_function_not_tool_message():
    c = calls(parse([AC("c1", "get_user_details", "{}"), T("c1", "o", name="other")]))[0]
    assert c.name == "get_user_details"
    assert c.output == "o"


def test_cv_109_tool_message_before_its_call_raises():
    with pytest.raises(ConversationError):
        parse([T("c1", "x"), AC("c1", "f", "{}")])
