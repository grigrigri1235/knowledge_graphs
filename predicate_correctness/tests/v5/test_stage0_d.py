"""Stage0 slice d: ST0-101..125 (MT fixture, tag checks)."""
import pytest

from v5.envload import DomainInputs
from v5.stage0 import build_o
from v5.tagger import Tag, TagResult


def sch(name, props, required=None, desc="d"):
    p = {"type": "object", "properties": props}
    if required is not None:
        p["required"] = required
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": p}}


def inp(tables, schemas, domain="dom"):
    return DomainInputs(domain=domain, policy_text="", has_package=True, tables=tables, tool_schemas=schemas)


def tr(**tags):
    return TagResult(source="table", tags=tags, log=["stage0: tags_source: -: table"])


S = lambda: {"type": "string"}

MT_TABLES = {"orders": {"o1": {"order_id": "o1", "user_id": "u1", "note": "x"}}, "users": {"u1": {"user_id": "u1"}}}
MT_BASE = lambda: sch("touchOrder", {"order_id": S(), "note": S()}, ["order_id"])
UPD = Tag("update", "order_id", "order", "r")
TAGS_LINE = "stage0: tags_source: -: table"


def mt(schema, tag):
    return build_o(inp(MT_TABLES, [schema]), tr(**({} if tag is None else {"touchOrder": tag})))


def item_names(o):
    return [i.name for i in o.items]


def check_unknown(res, detail):
    o, log = res
    t = o.tool("touch_order")
    assert t.original == "touchOrder"
    assert t.kind == "write"
    assert t.writes is True
    assert t.effect is None
    assert t.target_type is None
    assert t.target_arg is None
    assert t.target_source is None
    assert "touch_order__target" not in item_names(o)
    assert log[0] == TAGS_LINE
    assert log[-2] == "stage0: effect_unknown: touchOrder: " + detail
    assert log[-1] == "stage0: effect unknown: 1 of 1 write tools: touchOrder"


def check_accepted_update(res, target_arg="order_id"):
    o, log = res
    t = o.tool("touch_order")
    assert t.kind == "write"
    assert t.writes is True
    assert t.effect == "update"
    assert t.target_type == "order"
    assert t.target_arg == target_arg
    assert t.target_source == "tagged"
    assert o.item("touch_order__target").kind == "target_id"
    assert not any("effect_unknown" in ln for ln in log)
    return o, log


def test_ST0_101_read():
    o, log = mt(MT_BASE(), Tag("read", None, None, "r"))
    t = o.tool("touch_order")
    assert t.kind == "read"
    assert t.writes is False
    assert t.effect is None and t.target_type is None
    assert t.target_arg is None and t.target_source is None
    assert "touch_order__target" not in item_names(o)
    assert "touch_order__ok_call" in item_names(o)
    assert log[0] == TAGS_LINE
    assert len(log) == 2
    assert log[1].startswith("stage0: effect unknown: 0 of 0 write tools:")
    assert log[1].rstrip() == "stage0: effect unknown: 0 of 0 write tools:"
    assert not any("effect_unknown" in ln for ln in log)


@pytest.mark.parametrize("tag,text", [("Read", "Read"), (" read ", " read "), ("write", "write")])
def test_ST0_102_read_variants_not_read(tag, text):
    res = mt(MT_BASE(), Tag(tag, None, None, "r"))
    check_unknown(res, f"tag '{text}' is not read, update or create")


def test_ST0_103_unclear():
    check_unknown(mt(MT_BASE(), Tag("unclear", None, None, "r")), "tag unclear")


def test_ST0_104_tag_none():
    check_unknown(mt(MT_BASE(), Tag(None, None, None, None)), "tag missing")


def test_ST0_105_no_entry():
    check_unknown(mt(MT_BASE(), None), "tag missing")


@pytest.mark.parametrize("tag", ["delete", ""])
def test_ST0_106_other_text(tag):
    check_unknown(mt(MT_BASE(), Tag(tag, None, None, "r")), f"tag '{tag}' is not read, update or create")


def test_ST0_107_non_text_tag():
    o, log = mt(MT_BASE(), Tag(True, None, None, "r"))
    t = o.tool("touch_order")
    assert t.kind == "write" and t.writes is True
    assert t.effect is None and t.target_type is None
    assert t.target_arg is None and t.target_source is None
    assert log[0] == TAGS_LINE
    assert log[-2].startswith("stage0: effect_unknown: touchOrder: ")
    assert log[-1] == "stage0: effect unknown: 1 of 1 write tools: touchOrder"


def test_ST0_108_update_accepted():
    o, log = check_accepted_update(mt(MT_BASE(), UPD))
    it = [i for i in o.to_dict()["items"] if i["name"] == "touch_order__target"][0]
    assert it["kind"] == "target_id"
    assert it["tool"] == "touch_order"
    assert log[-1] == "stage0: effect unknown: 0 of 1 write tools:" or log[-1] == "stage0: effect unknown: 0 of 1 write tools: "


def test_ST0_109_not_an_arg():
    check_unknown(mt(MT_BASE(), Tag("update", "nope", "order", "r")),
                  "update: target_arg is not an arg of the tool")


@pytest.mark.parametrize("ta", [None, 5])
def test_ST0_110_not_text(ta):
    check_unknown(mt(MT_BASE(), Tag("update", ta, "order", "r")),
                  "update: target_arg is not an arg of the tool")


def test_ST0_111_list_arg():
    s = sch("touchOrder", {"order_ids": {"type": "array", "items": S()}}, ["order_ids"])
    check_unknown(mt(s, Tag("update", "order_ids", "order", "r")), "update: target_arg is a list")


def test_ST0_112_list_element_path():
    s = sch("touchOrder", {"order_ids": {"type": "array", "items": S()}}, ["order_ids"])
    check_unknown(mt(s, Tag("update", "order_ids[]", "order", "r")), "update: target_arg is a list")


def test_ST0_113_list_of_lists():
    s = sch("touchOrder", {"matrix": {"type": "array", "items": {"type": "array", "items": S()}}}, ["matrix"])
    check_unknown(mt(s, Tag("update", "matrix[]", "order", "r")), "update: target_arg is a list")


def test_ST0_114_no_refers_to():
    s = sch("touchOrder", {"order_id": S(), "note": S()}, ["order_id", "note"])
    check_unknown(mt(s, Tag("update", "note", "order", "r")), "update: target_arg has no refers_to")


def test_ST0_115_type_differs():
    check_unknown(mt(MT_BASE(), Tag("update", "order_id", "user", "r")),
                  "update: refers_to differs from target_type")


def test_ST0_116_near_miss():
    check_unknown(mt(MT_BASE(), Tag("update", "order_id", "Order", "r")),
                  "update: refers_to differs from target_type")


def test_ST0_117_target_type_none():
    check_unknown(mt(MT_BASE(), Tag("update", "order_id", None, "r")),
                  "update: refers_to differs from target_type")


def test_ST0_118_no_required_key():
    s = sch("touchOrder", {"order_id": S(), "note": S()})
    check_unknown(mt(s, UPD), "update: target_arg is not required")


def test_ST0_119_empty_required():
    s = sch("touchOrder", {"order_id": S(), "note": S()}, [])
    check_unknown(mt(s, UPD), "update: target_arg is not required")


def test_ST0_120_optional_arg():
    s = sch("touchOrder", {"order_id": S(), "note": S()}, ["note"])
    check_unknown(mt(s, UPD), "update: target_arg is not required")


def test_ST0_121_nullable_but_required():
    s = sch("touchOrder", {"order_id": {"type": ["string", "null"]}, "note": S()}, ["order_id"])
    o, _ = check_accepted_update(mt(s, UPD))
    a = [a for a in o.tool("touch_order").args if a.path == "order_id"][0]
    assert a.value_type == "string"
    assert a.refers_to == "order"


def test_ST0_122_anyof_nullable_required():
    s = sch("touchOrder", {"order_id": {"anyOf": [{"type": "string"}, {"type": "null"}]}, "note": S()},
            ["order_id"])
    o, _ = check_accepted_update(mt(s, UPD))
    a = [a for a in o.tool("touch_order").args if a.path == "order_id"][0]
    assert a.value_type == "string"
    assert a.refers_to == "order"


def _nested(inner_required, outer_required):
    inner = {"type": "object", "properties": {"order_id": S()}}
    if inner_required is not None:
        inner["required"] = inner_required
    return sch("touchOrder", {"filter": inner}, outer_required)


NESTED_TAG = Tag("update", "filter.order_id", "order", "r")


def test_ST0_123_nested_path_all_required():
    o, _ = check_accepted_update(mt(_nested(["order_id"], ["filter"]), NESTED_TAG), "filter.order_id")
    assert "touch_order__target" in item_names(o)


def test_ST0_124_inner_not_required():
    check_unknown(mt(_nested(None, ["filter"]), NESTED_TAG), "update: target_arg is not required")


def test_ST0_125_outer_not_required():
    check_unknown(mt(_nested(["order_id"], []), NESTED_TAG), "update: target_arg is not required")
