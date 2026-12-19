"""Slice A of conversation cases (CV-001..CV-043, CV-107, CV-108)."""
from v5.conversation import Call, Step, Talk, is_done, parse

S = {"role": "system", "content": "policy"}


def U(t):
    return {"role": "user", "content": t}


def A(t):
    return {"role": "assistant", "content": t, "tool_calls": None}


def AC(cid, name, args, content=None):
    return {"role": "assistant", "content": content, "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": args}}]}


def T(cid, content, name="x"):
    return {"role": "tool", "tool_call_id": cid, "name": name, "content": content}


def one_call(args, out=None, with_out=True, name="get_user_details"):
    msgs = [S, U("hi"), AC("c1", name, args)]
    if with_out:
        msgs.append(T("c1", out))
    return parse(msgs).steps[0]


# is_done
def test_cv_001_error_prefix():
    assert is_done("Error: user not found") is False


def test_cv_002_case_sensitive():
    assert is_done("error: x") is True


def test_cv_003_no_strip():
    assert is_done(" Error") is True


def test_cv_004_unknown_action():
    assert is_done("Unknown action foo") is False


def test_cv_005_braces():
    assert is_done("{}") is True


def test_cv_006_bare_error():
    assert is_done("Error") is False


def test_cv_007_empty():
    assert is_done("") is True


def test_cv_008_unknown_variants():
    assert is_done("unknown action x") is True
    assert is_done("Unknown") is True


def test_cv_009_errors_found():
    assert is_done("Errors found") is False


def test_cv_010_prefix_only():
    assert is_done("ok Error") is True


def test_cv_011_none():
    assert is_done(None) is True


def test_cv_012_non_text():
    for v in ({"Error": 1}, ["Error"], 5, 0):
        assert is_done(v) is True


def test_cv_108_bare_unknown_action():
    assert is_done("Unknown action") is False


# Call fields
def test_cv_013_basic_call():
    msgs = [S, U("hi"), AC("c1", "get_user_details", '{"user_id":"u1"}'), T("c1", '{"name":"x"}')]
    steps = parse(msgs).steps
    assert len(steps) == 1
    s = steps[0]
    assert isinstance(s, Step)
    assert (s.kind, s.name, s.index, s.pos) == ("call", "get_user_details", 2, 0)
    assert s.args == {"user_id": "u1"}
    c = s.call
    assert isinstance(c, Call)
    assert (c.index, c.pos, c.call_id, c.name) == (2, 0, "c1", "get_user_details")
    assert c.output == '{"name":"x"}'
    assert c.executed is True and c.done is True and c.args_error is None


def test_cv_014_error_output():
    s = one_call("{}", "Error: not enough seats on flight HAT290")
    assert s.call.executed is True and s.call.done is False
    assert s.call.output == "Error: not enough seats on flight HAT290"


def test_cv_015_unknown_action_output():
    s = one_call("{}", "Unknown action x")
    assert s.call.executed is True and s.call.done is False


def test_cv_016_no_output():
    s = one_call("{}", with_out=False)
    assert s.call.executed is False and s.call.done is False
    assert s.call.output is None


def test_cv_017_empty_output():
    s = one_call("{}", "")
    assert s.call.executed is True and s.call.output == "" and s.call.done is True


def test_cv_018_dict_output():
    s = one_call("{}", {"a": 1})
    assert s.call.output == {"a": 1}
    assert s.call.executed is True and s.call.done is True


def test_cv_019_unicode_output_unchanged():
    out = '{"name": "é", "pad": "' + "x" * 2000 + '"}  '
    s = one_call("{}", out)
    assert s.call.output == out


def test_cv_020_step_call_consistent():
    s = one_call('{"a":1}', "ok")
    assert (s.call.index, s.call.pos, s.call.name) == (s.index, s.pos, s.name)
    assert s.name == s.call.name
    assert s.args == s.call.args


def test_cv_021_name_case_kept():
    s = one_call("{}", "ok", name="cancel_pending_order")
    assert s.name == "cancel_pending_order" and s.call.name == "cancel_pending_order"


# args
def test_cv_022_args_parsed():
    s = one_call('{"a":1,"b":[1,2]}', "ok")
    assert s.call.args == {"a": 1, "b": [1, 2]}
    assert s.call.args_error is None


def test_cv_023_empty_string_args():
    s = one_call("", "ok")
    assert s.call.args == {} and s.call.args_error is None


def test_cv_024_invalid_json():
    s = one_call("{", "ok")
    assert s.call.args is None
    assert isinstance(s.call.args_error, str) and s.call.args_error
    assert s.args is None
    assert s.kind == "call"


def test_cv_025_json_list():
    s = one_call("[1,2]", "ok")
    assert s.call.args is None
    assert isinstance(s.call.args_error, str) and s.call.args_error


def test_cv_026_json_non_object():
    for a in ('"text"', "null", "5"):
        s = one_call(a, "ok")
        assert s.call.args is None, a
        assert isinstance(s.call.args_error, str) and s.call.args_error, a


def test_cv_027_empty_object():
    s = one_call("{}", "ok")
    assert s.call.args == {} and s.call.args_error is None


def test_cv_028_invalid_args_output_matched():
    s = one_call("{", "result")
    assert s.call.executed is True and s.call.output == "result"


# replies
def test_cv_029_reply():
    steps = parse([S, U("q"), A("Hello")]).steps
    assert len(steps) == 1
    s = steps[0]
    assert (s.kind, s.name, s.args, s.call, s.index, s.pos) == (
        "reply", "respond", {"text": "Hello"}, None, 2, 0)


def test_cv_030_reply_none_content():
    steps = parse([A(None)]).steps
    assert len(steps) == 1 and steps[0].kind == "reply"
    assert steps[0].args == {"text": ""}


def test_cv_031_reply_empty_content():
    steps = parse([A("")]).steps
    assert len(steps) == 1 and steps[0].args == {"text": ""}


def test_cv_032_tool_calls_key_missing():
    steps = parse([{"role": "assistant", "content": "x"}]).steps
    assert len(steps) == 1 and steps[0].kind == "reply"


def test_cv_033_tool_calls_empty_list():
    steps = parse([{"role": "assistant", "content": "x", "tool_calls": []}]).steps
    assert len(steps) == 1 and steps[0].kind == "reply"
    assert steps[0].args == {"text": "x"}


def test_cv_034_non_assistant_no_steps():
    msgs = [S, U("a"), T("zz", "out")]
    # tool message with unknown id raises per B8; use a matched pair instead
    msgs = [S, U("a"), AC("c1", "f", "{}"), T("c1", "o")]
    steps = parse(msgs).steps
    assert [s.index for s in steps] == [2]
    assert parse([S, U("a"), U("b")]).steps == []


def test_cv_035_replies_order():
    steps = parse([S, U("a"), A("b"), U("c"), A("d")]).steps
    assert [(s.kind, s.index) for s in steps] == [("reply", 2), ("reply", 4)]


def test_cv_036_two_calls_one_message():
    msg = {"role": "assistant", "content": None, "tool_calls": [
        {"id": "c1", "type": "function", "function": {"name": "f", "arguments": "{}"}},
        {"id": "c2", "type": "function", "function": {"name": "g", "arguments": "{}"}}]}
    steps = parse([U("hi"), msg, T("c1", "o1"), T("c2", "o2")]).steps
    assert [(s.kind, s.index, s.pos, s.name) for s in steps] == [
        ("call", 1, 0, "f"), ("call", 1, 1, "g")]


def test_cv_037_steps_in_order():
    msgs = [U("a"), AC("c1", "f", "{}"), T("c1", "o"), A("mid"),
            AC("c2", "g", "{}"), T("c2", "o"), A("end")]
    steps = parse(msgs).steps
    keys = [(s.index, s.pos) for s in steps]
    assert keys == sorted(keys) == [(1, 0), (3, 0), (4, 0), (6, 0)]
    assert [s.kind for s in steps] == ["call", "reply", "call", "reply"]


def test_cv_038_text_and_call_one_step():
    msgs = [U("a"), AC("c1", "f", "{}", content="Let me check"), T("c1", "o")]
    steps = parse(msgs).steps
    assert len(steps) == 1 and steps[0].kind == "call"


def test_cv_039_text_and_call_talk():
    msgs = [U("a"), AC("c1", "f", "{}", content="Let me check"), T("c1", "o")]
    talk = parse(msgs).talk_before(len(msgs))
    assert any(t.role == "agent" and t.text == "Let me check" for t in talk)


def test_cv_040_call_id():
    s = one_call("{}", "o")
    assert s.call.call_id == "c1"
    msgs = [U("a"), AC("call_dJ..", "f", "{}"), T("call_dJ..", "o")]
    assert parse(msgs).steps[0].call.call_id == "call_dJ.."


def test_cv_041_empty():
    c = parse([])
    assert c.steps == [] and c.messages == []
    assert c.talk_before(0) == [] and c.talk_before(5) == []


def test_cv_042_system_only():
    c = parse([S])
    assert c.steps == [] and c.talk_before(1) == []


def test_cv_043_messages_equal_input():
    msgs = [S, U("a"), A("b"), AC("c1", "f", "{}"), T("c1", "o")]
    assert parse(msgs).messages == msgs


def test_cv_107_no_strip():
    msgs = [U("q"), A("  hi \n")]
    c = parse(msgs)
    assert c.steps[0].args == {"text": "  hi \n"}
    talk = c.talk_before(2)
    assert [t.text for t in talk if t.role == "agent"] == ["  hi \n"]
