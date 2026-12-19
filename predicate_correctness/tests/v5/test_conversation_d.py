"""Slice D of conversation cases (CV-112..CV-116)."""
import copy

import pytest

from v5.conversation import ConversationError, parse

S = {"role": "system", "content": "policy"}


def U(t):
    return {"role": "user", "content": t}


def AC(cid, name, args, content=None):
    return {"role": "assistant", "content": content, "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": args}}]}


def T(cid, content, name="x"):
    return {"role": "tool", "tool_call_id": cid, "name": name, "content": content}


def test_cv_112_same_id_fifo():
    conv = parse([S, U("hi"), AC("c1", "f", "{}"), T("c1", "o1"),
                  AC("c1", "f", "{}"), T("c1", "o2")])
    c1, c2 = conv.steps[0].call, conv.steps[1].call
    assert (c1.output, c2.output) == ("o1", "o2")
    assert c1.executed and c2.executed


def test_cv_113_int_call_id():
    with pytest.raises(ConversationError):
        parse([S, U("hi"), AC(7, "f", "{}"), T(7, "o")])


def test_cv_114_huge_bad_arguments():
    conv = parse([S, U("hi"), AC("c1", "f", "[" * 100000), T("c1", "o")])
    assert len(conv.steps) == 1
    c = conv.steps[0].call
    assert c.args is None
    assert c.args_error


def test_cv_115_tool_without_id_unmatched():
    tool = {"role": "tool", "name": "x", "content": "o"}
    with pytest.raises(ConversationError):
        parse([S, U("hi"), AC("c1", "f", "{}"), tool])


def test_cv_116_dict_arguments_deep_copied():
    msgs = [S, U("hi"), AC("c1", "f", {"a": {"b": [1]}}), T("c1", "o")]
    before = copy.deepcopy(msgs)
    conv = parse(msgs)
    args = conv.steps[0].call.args
    assert args == {"a": {"b": [1]}}
    args["a"]["b"].append(2)
    args["z"] = 1
    assert msgs == before
