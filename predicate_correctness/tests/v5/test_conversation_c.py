"""Conversation tests, slice C: executed_before, errors, purity (CV-070..CV-111)."""
import copy
import dataclasses

import pytest

from v5.conversation import Call, ConversationError, Step, Talk, parse


def U(t):
    return {"role": "user", "content": t}


def A(t):
    return {"role": "assistant", "content": t, "tool_calls": None}


def AC(cid, name, args="{}", content=None):
    return {"role": "assistant", "content": content,
            "tool_calls": [{"id": cid, "type": "function",
                            "function": {"name": name, "arguments": args}}]}


def AC2(calls, content=None):
    return {"role": "assistant", "content": content,
            "tool_calls": [{"id": c, "type": "function",
                            "function": {"name": n, "arguments": "{}"}} for c, n in calls]}


def T(cid, content):
    return {"role": "tool", "tool_call_id": cid, "name": "x", "content": content}


S = {"role": "system", "content": "policy"}


def step_at(conv, index, pos=0):
    return [s for s in conv.steps if s.index == index and s.pos == pos][0]


def test_cv_070_reply_after_two_calls():
    c = parse([U("a"), AC("c1", "f"), T("c1", "o1"), AC("c2", "g"), T("c2", "o2"), A("done")])
    got = c.executed_before(step_at(c, 5))
    assert [x.call_id for x in got] == ["c1", "c2"]
    assert all(isinstance(x, Call) for x in got)


def test_cv_071_first_step_empty():
    c = parse([AC("c1", "f"), T("c1", "o")])
    assert c.executed_before(c.steps[0]) == []


def test_cv_072_excludes_own_call():
    c = parse([AC("c1", "f"), T("c1", "o"), AC("c2", "g"), T("c2", "o")])
    got = c.executed_before(step_at(c, 2))
    assert [x.call_id for x in got] == ["c1"]


def test_cv_073_same_message_pos():
    c = parse([AC2([("c1", "f"), ("c2", "g")]), T("c1", "o1"), T("c2", "o2")])
    assert [x.call_id for x in c.executed_before(step_at(c, 0, 1))] == ["c1"]
    assert c.executed_before(step_at(c, 0, 0)) == []


def test_cv_074_failed_included():
    c = parse([AC("c1", "f"), T("c1", "Error: x"), A("r")])
    got = c.executed_before(step_at(c, 2))
    assert len(got) == 1 and got[0].done is False and got[0].executed is True


def test_cv_075_unexecuted_absent():
    c = parse([AC("c1", "f"), A("r")])
    assert c.executed_before(step_at(c, 1)) == []


def test_cv_076_output_after_step_index():
    c = parse([U("a"), U("b"), AC("c1", "f"), A("mid"), AC("c2", "g"), A("x"), T("c1", "o")])
    got = c.executed_before(step_at(c, 4))
    assert [x.call_id for x in got] == ["c1"]
    assert got[0].output == "o"


def test_cv_077_later_call_not_returned():
    c = parse([A("r"), AC("c1", "f"), T("c1", "o")])
    assert c.executed_before(step_at(c, 0)) == []


def test_cv_078_mixed_order():
    c = parse([AC("c1", "f"), T("c1", "ok"), AC("c2", "g"), AC("c3", "h"), T("c3", "Error: e"),
               AC("c4", "i"), T("c4", "ok"), A("end")])
    got = c.executed_before(step_at(c, 7))
    assert [x.call_id for x in got] == ["c1", "c3", "c4"]
    assert [x.done for x in got] == [True, False, True]


def test_cv_079_long_chat_reply():
    msgs = [S]
    for k in range(5):
        msgs += [U("q%d" % k), AC("c%d" % k, "f"), T("c%d" % k, "o%d" % k)]
    msgs.append(A("final"))
    c = parse(msgs)
    reply = [s for s in c.steps if s.kind == "reply"][-1]
    assert [x.call_id for x in c.executed_before(reply)] == ["c0", "c1", "c2", "c3", "c4"]


def test_cv_103_none_output_included():
    c = parse([AC("c1", "f"), T("c1", None), A("r")])
    got = c.executed_before(step_at(c, 2))
    assert len(got) == 1 and got[0].output is None and got[0].executed is True


@pytest.mark.parametrize("bad", ["hello", None, 5])
def test_cv_080_non_dict_message(bad):
    with pytest.raises(ConversationError):
        parse([U("a"), bad])


def test_cv_081_no_role():
    with pytest.raises(ConversationError):
        parse([{"content": "x"}])


@pytest.mark.parametrize("role", ["function", "developer", ""])
def test_cv_082_bad_role(role):
    with pytest.raises(ConversationError):
        parse([{"role": role, "content": "x"}])


def test_cv_083_role_case():
    with pytest.raises(ConversationError):
        parse([{"role": "User", "content": "x"}])


@pytest.mark.parametrize("tc", ["abc", {"a": 1}, 5])
def test_cv_084_tool_calls_type(tc):
    with pytest.raises(ConversationError):
        parse([{"role": "assistant", "content": None, "tool_calls": tc}])


def _with_call(entry):
    return [{"role": "assistant", "content": None, "tool_calls": [entry]}]


def test_cv_085_no_function_key():
    with pytest.raises(ConversationError):
        parse(_with_call({"id": "c1", "type": "function"}))


def test_cv_086_function_without_name():
    with pytest.raises(ConversationError):
        parse(_with_call({"id": "c1", "type": "function", "function": {"arguments": "{}"}}))


def test_cv_087_name_null():
    with pytest.raises(ConversationError):
        parse(_with_call({"id": "c1", "type": "function", "function": {"name": None, "arguments": "{}"}}))


@pytest.mark.parametrize("entry", ["x", None, {"id": "c1", "type": "function", "function": "f"}])
def test_cv_105_bad_call_entry(entry):
    with pytest.raises(ConversationError):
        parse(_with_call(entry))


def test_cv_088_user_content_list():
    with pytest.raises(ConversationError):
        parse([U([{"type": "text", "text": "hi"}])])


@pytest.mark.parametrize("content", [{"a": 1}, 7])
def test_cv_089_assistant_content_type(content):
    with pytest.raises(ConversationError):
        parse([A(content)])


def test_cv_090_tool_dict_content_ok():
    c = parse([AC("c1", "f"), T("c1", {"a": 1}), A("r")])
    got = c.executed_before(step_at(c, 2))
    assert got[0].output == {"a": 1} and got[0].done is True


def test_cv_091_user_none_content():
    c = parse([U(None)])
    assert c.talk_before(1) == []


@pytest.mark.parametrize("content", [["x"], {"a": 1}, 3])
def test_cv_092_system_content_type(content):
    with pytest.raises(ConversationError):
        parse([{"role": "system", "content": content}])


def test_cv_093_error_is_exception():
    assert issubclass(ConversationError, Exception)


def test_cv_094_raised_by_parse():
    with pytest.raises(ConversationError):
        parse([{"role": "bogus", "content": "x"}])


def test_cv_095_input_unchanged():
    msgs = [S, U("a"), AC("c1", "f", '{"k": 1}'), T("c1", "o"), A("r")]
    before = copy.deepcopy(msgs)
    parse(msgs)
    assert msgs == before and len(msgs) == 5


def test_cv_096_nested_not_mutated():
    msgs = [AC2([("c1", "f"), ("c2", "g")], content="t"), T("c1", "o"), T("c2", "o")]
    before = copy.deepcopy(msgs)
    c = parse(msgs)
    c.talk_before(3)
    c.executed_before(c.steps[-1])
    assert msgs == before


def test_cv_097_parse_twice_equal():
    msgs = [S, U("a"), AC("c1", "f", '{"k": 1}', content="think"), T("c1", "o"), A("r")]
    a, b = parse(msgs), parse(copy.deepcopy(msgs))
    assert a.steps == b.steps
    assert a.talk_before(5) == b.talk_before(5)


def test_cv_098_no_kept_state():
    parse([AC("c1", "f"), T("c1", "o")])
    c2 = parse([U("x"), A("r")])
    assert c2.executed_before(c2.steps[-1]) == []
    assert all(s.kind == "reply" for s in c2.steps)


def test_cv_099_extra_keys_ignored():
    m = U("hi")
    m["foo"] = 1
    m["name"] = "bob"
    c = parse([m, A("r")])
    assert [t.text for t in c.talk_before(2)] == ["hi", "r"]


def test_cv_100_contract_sample():
    msgs = [{"role": "system", "content": "# Airline Agent Policy\n..."},
            U("I need to change my upcoming flight."),
            A("Please give your user ID."),
            AC("call_dJ", "get_user_details", '{"user_id":"aarav_garcia_1177"}'),
            T("call_dJ", '{"name": {}}')]
    c = parse(msgs)
    reply = [s for s in c.steps if s.kind == "reply"]
    calls = [s for s in c.steps if s.kind == "call"]
    assert [s.index for s in reply] == [2] and [s.index for s in calls] == [3]
    cl = calls[0].call
    assert cl.args == {"user_id": "aarav_garcia_1177"} and cl.executed and cl.done
    talk = c.talk_before(5)
    assert [(t.index, t.role) for t in talk] == [(1, "user"), (2, "agent")]


def test_cv_101_frozen():
    c = parse([U("a"), AC("c1", "f"), T("c1", "o")])
    for obj, attr in [(c.steps[0], "name"), (c.steps[0].call, "name"), (c.talk_before(1)[0], "text")]:
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(obj, attr, "z")


def test_cv_110_dict_arguments_used_as_is():
    c = parse([AC("c1", "f", {"a": 1})])
    cl = c.steps[0].call
    assert cl.args == {"a": 1} and cl.args_error is None
    assert len(c.steps) == 1


def test_cv_111_null_or_missing_arguments():
    m = AC("c1", "f", None)
    m2 = AC("c2", "g")
    del m2["tool_calls"][0]["function"]["arguments"]
    c = parse([m, m2])
    assert len(c.steps) == 2
    for s in c.steps:
        assert s.call.args is None
        assert s.call.args_error == "arguments not a JSON string"
