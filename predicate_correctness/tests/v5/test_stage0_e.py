"""Tests stage0 slice e: ST0-126..151 and ST0-154 (blind, from cases/stage0.md). ST0-152 held."""
from __future__ import annotations

import pytest

from v5.envload import DomainInputs
from v5.stage0 import build_o, Stage0Error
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


def none_tags():
    return TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])


S = lambda: {"type": "string"}

AIR_TABLES = {
 "flights": {"HAT001": {"flight_number": "HAT001", "origin": "SFO",
     "dates": {"2024-05-01": {"status": "available", "price": 100}, "2024-05-02": {"status": "sold", "price": 120}}}},
 "reservations": {
  "R1": {"reservation_id": "R1", "user_id": "u1", "cabin": "economy",
         "passengers": [{"first_name": "Ann", "last_name": "Lee"}],
         "payment_history": [{"payment_id": "pm_1", "amount": 100}],
         "flights": [{"flight_number": "HAT001"}], "total_baggages": 1},
  "R2": {"reservation_id": "R2", "user_id": "u1", "cabin": "business", "passengers": [],
         "payment_history": [{"payment_id": "pm_2", "amount": 50.5}],
         "flights": [{"flight_number": "HAT001"}], "total_baggages": 0}},
 "users": {
  "u1": {"user_id": "u1", "membership": "gold",
         "payment_methods": {"pm_1": {"id": "pm_1", "source": "credit_card", "amount": 50},
                             "pm_2": {"id": "pm_2", "source": "gift_card", "amount": 12.5}},
         "reservations": ["R1", "R2"]},
  "u2": {"user_id": "u2", "membership": "regular", "payment_methods": {}, "reservations": []}}}
AIR_SCHEMAS = [
 sch("getUserDetails", {"user_id": S()}, ["user_id"], "Get user"),
 sch("updateReservationBaggages", {"reservation_id": S(), "total_baggages": {"type": "integer"},
     "nonfree_baggages": {"type": "integer"}, "payment_id": S()},
     ["reservation_id", "total_baggages", "nonfree_baggages", "payment_id"], "Update baggage"),
 sch("bookReservation", {"user_id": S(), "cabin": {"type": "string", "enum": ["economy", "business"]},
     "flights": {"type": "array", "items": {"type": "object", "properties": {"flight_number": S(), "date": S()}}}},
     ["user_id", "cabin", "flights"], "Book"),
 sch("sendCertificate", {"user_id": S(), "amount": {"type": "number"}}, ["user_id", "amount"], ""),
 sch("cancelReservation", {"reservation_id": S(), "reason": {"type": "string", "enum": ["no_longer_needed", "change_of_plan"]}},
     ["reservation_id", "reason"], "Cancel")]
AIR_TAGS = tr(getUserDetails=Tag("read", None, None, "r"),
              updateReservationBaggages=Tag("update", "reservation_id", "reservation", "r"),
              bookReservation=Tag("create", None, "reservation", "r"),
              cancelReservation=Tag("update", "reservation_id", "reservation", "r"))

MT_TABLES = {"orders": {"o1": {"order_id": "o1", "user_id": "u1", "note": "x"}}, "users": {"u1": {"user_id": "u1"}}}
MT_BASE = lambda: sch("touchOrder", {"order_id": S(), "note": S()}, ["order_id"])
UPD = Tag("update", "order_id", "order", "r")


def mt(schema, tag):
    return build_o(inp(MT_TABLES, [schema]), tr(**({} if tag is None else {"touchOrder": tag})))


def unknown(o):
    t = o.tool("touch_order")
    assert t.kind == "write" and t.writes is True
    assert t.effect is None and t.target_type is None and t.target_arg is None and t.target_source is None
    assert o.item("touch_order__target") is None


def assert_unknown(o, log, detail):
    unknown(o)
    assert f"stage0: effect_unknown: touchOrder: {detail}" in log
    assert log[-1] == "stage0: effect unknown: 1 of 1 write tools: touchOrder"


TICKET_TABLES = {
    "tickets": {"t1": {"ticket_id": "t1", "user_id": "u1", "org_id": "g1"}},
    "users": {"u1": {"user_id": "u1"}},
    "orgs": {"g1": {"org_id": "g1"}},
}


def ticket(schemas, **tags):
    return build_o(inp(TICKET_TABLES, schemas), tr(**tags))


def argmap(o, tool):
    return {a.path: a for a in o.tool(tool).args}


# ---- B30 checks and B31 create ----

def test_ST0_126_check5_path_with_brackets():
    schema = sch("touchOrder", {"rows": {"type": "array", "items": {"type": "object",
                 "properties": {"order_id": S()}}}}, ["rows"])
    o, log = mt(schema, Tag("update", "rows[].order_id", "order", "r"))
    assert_unknown(o, log, "update: target_arg is a list")


def test_ST0_127_check_order_first_failing():
    o, log = mt(sch("touchOrder", {"order_id": S(), "note": S()}), Tag("update", "nope", "user", "r"))
    assert_unknown(o, log, "update: target_arg is not an arg of the tool")


def test_ST0_128_create_accepted():
    o, log = mt(MT_BASE(), Tag("create", None, "order", "r"))
    t = o.tool("touch_order")
    assert t.effect == "create" and t.target_type == "order"
    assert t.target_arg is None and t.target_source is None and t.writes is True
    assert o.item("touch_order__target") is None


def test_ST0_129_create_ignores_target_arg():
    o, log = mt(MT_BASE(), Tag("create", "order_id", "order", "r"))
    t = o.tool("touch_order")
    assert t.effect == "create"
    assert t.target_arg is None and t.target_source is None


def test_ST0_130_create_nested_type():
    o, log = build_o(inp(AIR_TABLES, [MT_BASE()]), tr(touchOrder=Tag("create", None, "payment_method", "r")))
    t = o.tool("touch_order")
    assert t.effect == "create" and t.target_type == "payment_method"


@pytest.mark.parametrize("tt", ["Order", None, "nothing"])
def test_ST0_131_create_bad_type(tt):
    o, log = mt(MT_BASE(), Tag("create", None, tt, "r"))
    assert_unknown(o, log, "create: target_type is not a type in O")


def test_ST0_132_cancel_is_update_and_effects_closed():
    o, log = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), AIR_TAGS)
    assert o.tool("cancel_reservation").effect == "update"
    for t in o.tools:
        assert t.effect in ("create", "update", None)


def test_ST0_133_tag_fields_not_changed():
    o, log = mt(MT_BASE(), UPD)
    t = o.tool("touch_order")
    assert t.target_type == "order" and t.target_arg == "order_id"
    o2, log2 = mt(MT_BASE(), Tag("update", "nope", "order", "r"))
    assert o2.tool("touch_order").target_type is None
    assert_unknown(o2, log2, "update: target_arg is not an arg of the tool")


# ---- log: B45-B48, B47 ----

def test_ST0_134_source_none():
    o, log = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), none_tags())
    names = ["getUserDetails", "updateReservationBaggages", "bookReservation", "sendCertificate", "cancelReservation"]
    domain_tools = [t for t in o.tools if t.kind != "respond"]
    assert len(domain_tools) == 5
    for t in domain_tools:
        assert t.kind == "write" and t.writes is True
        assert t.effect is None and t.target_type is None and t.target_arg is None and t.target_source is None
    assert not [i for i in o.items if i.kind == "target_id"]
    assert log == (none_tags().log
                   + [f"stage0: effect_unknown: {n}: tag missing" for n in names]
                   + ["stage0: effect unknown: 5 of 5 write tools: " + ", ".join(names)])


def test_ST0_135_n_zero():
    schemas = [s for s in AIR_SCHEMAS if s["function"]["name"] != "sendCertificate"]
    o, log = build_o(inp(AIR_TABLES, schemas, "airline"), AIR_TAGS)
    assert not [l for l in log if l.startswith("stage0: effect_unknown:")]
    assert log[-1].startswith("stage0: effect unknown: 0 of 3 write tools:")
    assert log[-1].rstrip() == "stage0: effect unknown: 0 of 3 write tools:"


def test_ST0_136_n_and_m_several_unknown():
    schemas = [sch(n, {}) for n in "abcd"]
    tags = tr(a=Tag("read", None, None, "r"), c=Tag("unclear", None, None, "r"),
              d=Tag("create", None, "order", "r"))
    o, log = build_o(inp(MT_TABLES, schemas), tags)
    assert "stage0: effect_unknown: b: tag missing" in log
    assert "stage0: effect_unknown: c: tag unclear" in log
    assert log[-1] == "stage0: effect unknown: 2 of 3 write tools: b, c"
    assert len([l for l in log if l.startswith("stage0: effect_unknown:")]) == 2


def test_ST0_137_log_order():
    tags = TagResult(source="table", tags=AIR_TAGS.tags, log=["L1", "L2"])
    o, log = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), tags)
    assert log[:2] == ["L1", "L2"]
    assert log[2] == "stage0: effect_unknown: sendCertificate: tag missing"
    assert log[-1].startswith("stage0: effect unknown: 1 of 4 write tools")
    assert len(log) == 4


def test_ST0_138_real_names_in_log():
    o, log = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), AIR_TAGS)
    stage0_lines = [l for l in log if l.startswith("stage0: effect")]
    assert stage0_lines
    assert any("sendCertificate" in l for l in stage0_lines)
    assert not any("send_certificate" in l for l in stage0_lines)
    assert log[-1] == "stage0: effect unknown: 1 of 4 write tools: sendCertificate"


# ---- B35 owner ----

def test_ST0_139_owner_single_candidate():
    o, _ = ticket([sch("makeTicket", {"user_id": S(), "title": S()})],
                  makeTicket=Tag("create", None, "ticket", "r"))
    a = argmap(o, "make_ticket")
    assert a["user_id"].owner is True
    assert a["title"].owner is False


def test_ST0_140_owner_several_candidates():
    o, _ = ticket([sch("makeTicket2", {"user_id": S(), "org_id": S()})],
                  makeTicket2=Tag("create", None, "ticket", "r"))
    a = argmap(o, "make_ticket2")
    assert a["user_id"].owner is False and a["org_id"].owner is False


def test_ST0_141_owner_no_candidate():
    o, _ = ticket([sch("makeTicket3", {"title": S()})],
                  makeTicket3=Tag("create", None, "ticket", "r"))
    assert all(x.owner is False for x in o.tool("make_ticket3").args)


def test_ST0_142_owner_list_arg_excluded():
    o, _ = ticket([sch("makeTicket4", {"user_ids": {"type": "array", "items": S()}})],
                  makeTicket4=Tag("create", None, "ticket", "r"))
    a = argmap(o, "make_ticket4")
    assert a["user_ids[]"].refers_to == "user"
    assert a["user_ids[]"].owner is False
    assert a["user_ids"].owner is False


def test_ST0_143_owner_only_accepted_creates():
    schemas = [sch("updateTicket", {"ticket_id": S(), "user_id": S()}, ["ticket_id"]),
               sch("readTicket", {"user_id": S()}),
               sch("oddTicket", {"user_id": S()})]
    o, _ = ticket(schemas,
                  updateTicket=Tag("update", "ticket_id", "ticket", "r"),
                  readTicket=Tag("read", None, None, "r"),
                  oddTicket=Tag("create", None, "nothing", "r"))
    assert o.tool("update_ticket").effect == "update"
    assert o.tool("odd_ticket").effect is None
    for n in ("update_ticket", "read_ticket", "odd_ticket"):
        assert all(x.owner is False for x in o.tool(n).args)


def test_ST0_144_owner_fk_must_be_from_created_type():
    o, _ = ticket([sch("makeOrg", {"user_id": S()})], makeOrg=Tag("create", None, "org", "r"))
    assert o.tool("make_org").effect == "create"
    assert argmap(o, "make_org")["user_id"].owner is False


# ---- errors ----

@pytest.mark.parametrize("tables", [
    {"t": [{"id": "a"}]},
    {"t": {"a": 5}},
    {"t": {"a": {"id": "a"}, "b": "x"}},
    {"t": "text"},
], ids=["ST0_145_list", "ST0_146_record_not_obj", "ST0_147_mixed", "ST0_148_not_mapping"])
def test_ST0_145_148_bad_table(tables):
    with pytest.raises(Stage0Error):
        build_o(inp(tables, []), none_tags())


@pytest.mark.parametrize("fn", [
    {"description": "d", "parameters": {}},
    {"name": "", "description": "d", "parameters": {}},
    {"name": 5, "description": "d", "parameters": {}},
], ids=["missing", "empty", "int"])
def test_ST0_149_schema_without_usable_name(fn):
    with pytest.raises(Stage0Error):
        build_o(inp(MT_TABLES, [{"type": "function", "function": fn}]), none_tags())


def test_ST0_150_duplicate_real_name():
    with pytest.raises(Stage0Error):
        build_o(inp(MT_TABLES, [sch("getX", {}), sch("getX", {})]), none_tags())


def test_ST0_151_bad_tags_never_raise():
    variants = [
        Tag("read", None, None, "r"), Tag("Read", None, None, "r"), Tag(" read ", None, None, "r"),
        Tag("write", None, None, "r"), Tag("unclear", None, None, "r"), Tag(None, None, None, None),
        Tag("delete", None, None, "r"), Tag("", None, None, "r"), Tag(True, None, None, "r"),
        UPD, Tag("update", "nope", "order", "r"), Tag("update", None, "order", "r"),
        Tag("update", 5, "order", "r"), Tag("update", "note", "order", "r"),
        Tag("update", "order_id", "user", "r"), Tag("update", "order_id", "Order", "r"),
        Tag("update", "order_id", None, "r"), Tag("update", "rows[]", "order", "r"),
        Tag("create", None, "order", "r"), Tag("create", "order_id", "order", "r"),
        Tag("create", None, "Order", "r"), Tag("create", None, None, "r"),
        Tag("create", None, "nothing", "r"), Tag("create", 5, 7, "r"),
    ]
    schemas = [MT_BASE(),
               sch("touchOrder", {"order_ids": {"type": "array", "items": S()}}, ["order_ids"]),
               sch("touchOrder", {"order_id": S()}),
               sch("touchOrder", {"order_id": {"type": ["string", "null"]}}, ["order_id"]),
               sch("touchOrder", {"filter": {"type": "object", "properties": {"order_id": S()}}}, ["filter"])]
    for schema in schemas:
        for tag in variants:
            o, log = mt(schema, tag)
            assert o.tool("touch_order") is not None
    o, log = mt(MT_BASE(), None)
    assert o.tool("touch_order") is not None


# ---- ST0-154 ticket fixture ----

def test_ST0_154_ticket_fixture():
    o, _ = ticket([sch("makeTicket", {"title": S()})])
    assert [t.name for t in o.types] == ["ticket", "user", "org"]
    assert o.type("ticket").foreign_keys == {"user_id": "user", "org_id": "org"}


# ---- ST0-152 domain tool named respond (ruled by UQ-G1-1) ----

def test_ST0_152_domain_respond_tool():
    o, _ = build_o(inp({}, [sch("respond", {"text": S()})]), none_tags())
    d = o.tool("respond_tool")
    assert d is not None and d.original == "respond"
    assert o.tools[-1].name == "respond"
    assert sum(1 for t in o.tools if t.kind == "respond") == 1
