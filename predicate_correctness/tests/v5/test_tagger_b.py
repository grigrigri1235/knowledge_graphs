"""Tagger cases TAG-37..59, TAG-127, TAG-112..126 (slice b)."""
import copy
import dataclasses
import json

import pytest

from v5.backends import AnswerPending, BackendError, FakeBackend, FileBackend, StaleAnswer
from v5.tagger import (TAGGER_SYSTEM, Tag, TaggerError, TagResult, get_tags,
                       parse_answer, tagger_request)


def sch(name, desc="d", params=None):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": params if params is not None else {"type": "object", "properties": {}}}}


S3 = [sch("get_res", "Look up a reservation.", {"type": "object", "properties": {"reservation_id": {"type": "string"}}}),
      sch("upd_res", "Change baggage.", {"type": "object", "properties": {"reservation_id": {"type": "string"}}}),
      sch("book_res", "Book a flight.", {"type": "object", "properties": {}})]
NAMES3 = ["get_res", "upd_res", "book_res"]


def row(tool, tag, ta=None, tt=None, reason="r"):
    return {"tool": tool, "tag": tag, "target_arg": ta, "target_type": tt, "reason": reason}


def ans(*rows):
    return json.dumps({"tools": list(rows)})


GOOD = ans(row("get_res", "read", None, None, "only looks up"),
           row("upd_res", "update", "reservation_id", "reservation", "changes baggage"),
           row("book_res", "create", None, "reservation", "adds a booking"))


def UNCL(reason):
    return Tag("unclear", None, None, reason)


def FB():
    return FakeBackend({"tag_air": GOOD})


class StubBackend:
    def __init__(self, ret=None, exc=None):
        self.ret, self.exc, self.calls = ret, exc, []

    def complete(self, key, request):
        self.calls.append((key, request))
        if self.exc is not None:
            raise self.exc
        return self.ret


S_A = "Adding a record under a parent is `create`, even if the parent's id is an argument."
S_B = "Give target_type as the kind of row the call changes."
S_C = "A call that sends, notifies or pays outside the system is a change, not a read."


# ---- Prompt ----
def test_TAG_37_request_shape():
    r = tagger_request(S3)
    assert set(r) == {"system", "user"}
    assert r["system"] == TAGGER_SYSTEM
    assert isinstance(r["user"], str)


def test_TAG_38_user_json_name_description_parameters():
    items = json.loads(tagger_request(S3)["user"])
    assert isinstance(items, list) and len(items) == 3
    for it, s in zip(items, S3):
        assert set(it) == {"name", "description", "parameters"}
        f = s["function"]
        assert it == {"name": f["name"], "description": f["description"], "parameters": f["parameters"]}
    assert [i["name"] for i in items] == ["get_res", "upd_res", "book_res"]


def test_TAG_39_indent_2():
    user = tagger_request(S3)["user"]
    assert user == json.dumps(json.loads(user), indent=2, ensure_ascii=False)


def test_TAG_40_unicode_not_escaped():
    user = tagger_request([sch("t", "Zürich 机票")])["user"]
    assert "Zürich 机票" in user
    assert "\\u" not in user


def test_TAG_41_deterministic():
    assert tagger_request(S3) == tagger_request(S3)


def test_TAG_42_schema_order():
    items = json.loads(tagger_request(list(reversed(S3)))["user"])
    assert [i["name"] for i in items] == ["book_res", "upd_res", "get_res"]


def test_TAG_43_only_three_fields():
    s = sch("t")
    s["function"]["extra"] = "SECRET_X"
    user = tagger_request([s])["user"]
    assert "SECRET_X" not in user
    for it in json.loads(user):
        assert set(it) == {"name", "description", "parameters"}


def test_TAG_44_no_added_keys():
    for it in json.loads(tagger_request(S3)["user"]):
        assert set(it) == {"name", "description", "parameters"}
        assert not ({"policy", "type_names", "database"} & set(it))


def test_TAG_45_sentence_a():
    assert S_A in TAGGER_SYSTEM


def test_TAG_46_sentence_b():
    assert S_B in TAGGER_SYSTEM


def test_TAG_47_sentence_c():
    assert S_C in TAGGER_SYSTEM


def test_TAG_48_sentences_via_request():
    system = tagger_request(S3)["system"]
    assert S_A in system and S_B in system and S_C in system


def test_TAG_49_asks_for_tools():
    assert '"tools"' in TAGGER_SYSTEM


def test_TAG_50_five_keys():
    for k in ("tool", "tag", "target_arg", "target_type", "reason"):
        assert k in TAGGER_SYSTEM


def test_TAG_51_tag_values():
    for v in ("read", "update", "create", "unclear"):
        assert v in TAGGER_SYSTEM


def test_TAG_52_no_name():
    fb = FB()
    bad = [{"type": "function", "function": {"description": "x", "parameters": {}}}]
    with pytest.raises(TaggerError):
        get_tags("air", bad, backend=fb)
    assert fb.calls == []


def test_TAG_53_name_not_text():
    fb = FB()
    with pytest.raises(TaggerError):
        get_tags("air", [sch(5)], backend=fb)
    assert fb.calls == []


def test_TAG_55_duplicate_name():
    fb = FB()
    with pytest.raises(TaggerError):
        get_tags("air", [sch("a"), sch("a")], backend=fb)
    assert fb.calls == []


def test_TAG_57_taggererror_is_valueerror():
    assert issubclass(TaggerError, ValueError)


def test_TAG_58_no_function_key():
    with pytest.raises(TaggerError):
        get_tags("air", [{"type": "function"}], backend=FB())


def test_TAG_59_table_path_also_validates():
    with pytest.raises(TaggerError):
        get_tags("air", [sch("a"), sch("a")], table={"a": "read"})


def test_TAG_127_empty_tool_list():
    fb = FakeBackend({"tag_air": '{"tools":[]}'})
    res = get_tags("air", [], backend=fb)
    assert res.source == "tagger"
    assert len(fb.calls) == 1 and fb.calls[0][0] == "tag_air"
    assert res.tags == {}
    assert json.loads(res.request["user"]) == []


# ---- Backend errors ----
def test_TAG_112_backend_error_propagates():
    with pytest.raises(BackendError, match="tag_air"):
        get_tags("air", S3, backend=FakeBackend({}))


def test_TAG_113_answer_pending_unchanged(tmp_path):
    with pytest.raises(BackendError) as ei:
        get_tags("air", S3, backend=FileBackend(tmp_path))
    assert type(ei.value) is AnswerPending


def test_TAG_114_stale_answer_propagates(tmp_path):
    (tmp_path / "tag_air.answer.json").write_text(json.dumps({"request_hash": "0" * 64, "text": GOOD}))
    with pytest.raises(BackendError) as ei:
        get_tags("air", S3, backend=FileBackend(tmp_path))
    assert type(ei.value) is StaleAnswer


def test_TAG_115_same_exception_object():
    class NetError(RuntimeError):  # subclass so the skeleton's NotImplementedError cannot match
        pass

    err = NetError("net")
    with pytest.raises(NetError) as ei:
        get_tags("air", S3, backend=StubBackend(exc=err))
    assert ei.value is err


def test_TAG_116_error_not_a_result():
    result = None
    with pytest.raises(BackendError):
        result = get_tags("air", S3, backend=FakeBackend({}))
    assert result is None


def test_TAG_117_exhausted_sequence():
    fb = FakeBackend({"tag_air": ["x"]})
    get_tags("air", S3, backend=fb)
    with pytest.raises(BackendError):
        get_tags("air", S3, backend=fb)


@pytest.mark.parametrize("ret", [None, b'{"tools":[]}', 5], ids=["none", "bytes", "int"])
def test_TAG_118_120_non_text_answer(ret):
    res = get_tags("air", S3, backend=StubBackend(ret=ret))
    assert res.source == "tagger"
    assert res.tags == {n: UNCL("answer unusable") for n in NAMES3}
    if ret is None:
        assert len([l for l in res.log if l.startswith("stage0: answer_unusable: -: ")]) == 1


def test_TAG_121_spy_sees_key_and_dict():
    spy = StubBackend(ret=GOOD)
    get_tags("air", S3, backend=spy)
    assert len(spy.calls) == 1
    key, req = spy.calls[0]
    assert key == "tag_air"
    assert isinstance(req, dict)


# ---- Result types ----
def test_TAG_122_tag_frozen():
    t = Tag("read", None, None, None)
    with pytest.raises(dataclasses.FrozenInstanceError):
        t.tag = "x"


def test_TAG_123_tag_equality():
    assert Tag("read", 1, 2, 3) == Tag("read", 1, 2, 3)


def test_TAG_124_tagresult_fields():
    res = get_tags("air", S3)
    for a in ("source", "tags", "log", "request", "answer"):
        assert hasattr(res, a)
    assert not hasattr(res, "fallback_count")


def test_TAG_125_table_not_mutated():
    table = {"get_res": "read", "upd_res": {"tag": "update"}, "ghost": "read"}
    before = copy.deepcopy(table)
    get_tags("air", S3, table=table)
    assert table == before


def test_TAG_126_schemas_not_mutated():
    before = copy.deepcopy(S3)
    get_tags("air", S3, backend=FB())
    assert S3 == before
