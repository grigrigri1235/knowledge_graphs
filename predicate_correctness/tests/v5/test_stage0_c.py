"""Tests stage0 slice c: ST0-71..100 and ST0-153 (blind, from cases/stage0.md)."""
from __future__ import annotations

from v5 import ontology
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
UPD = Tag("update", "order_id", "order", "r")


def mt(schema, tag=None):
    return build_o(inp(MT_TABLES, [schema]), tr(**({} if tag is None else {"touchOrder": tag})))


def mt_none(props, required=None):
    return build_o(inp(MT_TABLES, [sch("touchOrder", props, required)]), none_tags())


def tdict(o, name):
    return next(t for t in o.to_dict()["tools"] if t["name"] == name)


def args_of(o, tool="touch_order"):
    return tdict(o, tool)["args"]


def arg(o, path, tool="touch_order"):
    return next(a for a in args_of(o, tool) if a["path"] == path)


def idict(o, name):
    return next(i for i in o.to_dict()["items"] if i["name"] == name)


def fks(o, tname):
    return next(t for t in o.to_dict()["types"] if t["name"] == tname)["foreign_keys"]


# ---- B21 foreign keys

def test_ST0_71_fk_non_string_and_null():
    tables = {"links": {"1": {"link_id": "1", "ref": 1, "gone": None},
                        "2": {"link_id": "2", "ref": 2, "gone": None},
                        "3": {"link_id": "3", "ref": 3, "gone": None}}}
    o, _ = build_o(inp(tables, []), none_tags())
    assert [t.name for t in o.types] == ["link"]
    assert fks(o, "link") == {}


def test_ST0_72_fk_own_id_field_excluded():
    tables = {"t": {"a": {"tid": "a"}, "b": {"tid": "b"}}}
    o, _ = build_o(inp(tables, []), none_tags())
    assert o.type("t").id_field == "tid"
    assert fks(o, "t") == {}


def test_ST0_73_fk_nested_type_ids_from_id_field():
    o, _ = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), AIR_TAGS)
    assert fks(o, "reservation")["payment_history[].payment_id"] == "payment_method"


# ---- B12/B13 names

def test_ST0_74_camel_path_in_item_name():
    tables = {"bookLoans": {"b1": {"loan_id": "b1", "dueDate": "d"}}}
    o, _ = build_o(inp(tables, []), none_tags())
    t = o.type("book_loan")
    assert t is not None and t.original == "bookLoans"
    it = idict(o, "book_loan__due_date")
    assert it["kind"] == "db_field"
    assert it["path"] == "dueDate"


def test_ST0_75_db_field_name_clash():
    tables = {"x": {"x1": {"xid": "x1", "a": {"b": 1}, "a__b": 2}}}
    o, _ = build_o(inp(tables, []), none_tags())
    assert idict(o, "x__a__b")["path"] == "a.b"
    assert idict(o, "x__a__b_2")["path"] == "a__b"


def test_ST0_76_call_arg_target_after_target_id():
    o, _ = mt(sch("touchOrder", {"order_id": S(), "target": S()}, ["order_id"]), UPD)
    assert idict(o, "touch_order__target")["kind"] == "target_id"
    it = idict(o, "touch_order__target_2")
    assert it["kind"] == "call_arg"
    assert it["path"] == "target"


def test_ST0_77_call_arg_vs_log_event():
    o, _ = mt(sch("touchOrder", {"order_id": S(), "ok_call": S()}), Tag("read", None, None, "r"))
    assert idict(o, "touch_order__ok_call")["kind"] == "log_event"
    it = idict(o, "touch_order__ok_call_2")
    assert it["kind"] == "call_arg"
    assert it["path"] == "ok_call"


# ---- B24 args

def test_ST0_79_object_arg_with_properties():
    o, _ = mt_none({"filter": {"type": "object", "properties": {"order_id": S(), "n": {"type": "integer"}}}})
    got = [(a["path"], a["value_type"]) for a in args_of(o)]
    assert got == [("filter", "object"), ("filter.order_id", "string"), ("filter.n", "integer")]


def test_ST0_80_object_without_properties():
    o, _ = mt_none({"meta": {"type": "object"}})
    assert [(a["path"], a["value_type"]) for a in args_of(o)] == [("meta", "object")]


def test_ST0_81_array_of_scalars():
    o, _ = mt_none({"ids": {"type": "array", "items": S()}})
    assert [(a["path"], a["value_type"]) for a in args_of(o)] == [("ids", "list"), ("ids[]", "string")]


def test_ST0_82_array_of_arrays():
    o, _ = mt_none({"matrix": {"type": "array", "items": {"type": "array", "items": S()}}})
    assert [(a["path"], a["value_type"]) for a in args_of(o)] == [("matrix", "list"), ("matrix[]", "list")]


def test_ST0_83_no_parameters():
    for params in ({"type": "object", "properties": {}}, {"type": "object"}):
        schema = {"type": "function", "function": {"name": "touchOrder", "description": "d", "parameters": params}}
        o, _ = build_o(inp(MT_TABLES, [schema]), none_tags())
        assert args_of(o) == []
        assert idict(o, "touch_order__ok_call")["kind"] == "log_event"
        assert [i for i in o.to_dict()["items"] if i["kind"] == "call_arg" and i.get("tool") == "touch_order"] == []


def test_ST0_84_property_order_kept():
    o, _ = mt_none({"z": S(), "a": S(), "m": S()})
    assert [a["path"] for a in args_of(o)] == ["z", "a", "m"]


# ---- B25 value types and enum

def test_ST0_85_type_list():
    o, _ = mt_none({"p": {"type": ["string", "null"]}, "q": {"type": ["null", "integer"]}})
    assert arg(o, "p")["value_type"] == "string"
    assert arg(o, "q")["value_type"] == "integer"


def test_ST0_86_anyof_oneof_single_non_null():
    o, _ = mt_none({
        "p": {"anyOf": [{"type": "array", "items": S()}, {"type": "null"}]},
        "q": {"oneOf": [{"type": "string"}, {"type": "null"}]},
        "r": {"anyOf": [{"type": "object"}, {"type": "null"}]}})
    assert arg(o, "p")["value_type"] == "list"
    assert arg(o, "q")["value_type"] == "string"
    assert arg(o, "r")["value_type"] == "object"


def test_ST0_87_anything_else_is_any():
    o, _ = mt_none({"p": {}, "q": {"anyOf": [{"type": "string"}, {"type": "integer"}]}, "r": {"type": "weird"}})
    assert [arg(o, k)["value_type"] for k in ("p", "q", "r")] == ["any", "any", "any"]


def test_ST0_88_scalar_types():
    names = ["string", "integer", "number", "boolean", "object", "array"]
    props = {f"a_{n}": ({"type": n, "items": S()} if n == "array" else {"type": n}) for n in names}
    o, _ = mt_none(props)
    assert [arg(o, f"a_{n}")["value_type"] for n in names] == ["string", "integer", "number", "boolean", "object", "list"]


def test_ST0_89_enum_kept():
    o, _ = mt_none({"p": {"type": "string", "enum": ["a", "b"]}, "q": {"type": "integer", "enum": [1, 2]}})
    assert arg(o, "p")["enum"] == ["a", "b"]
    assert arg(o, "q")["enum"] == [1, 2]


def test_ST0_90_enum_dropped():
    o, _ = mt_none({"p": {"type": "string", "enum": []},
                    "q": {"type": "string", "enum": [{"a": 1}]},
                    "r": {"type": "string"}})
    for k in ("p", "q", "r"):
        assert "enum" not in arg(o, k)


# ---- B26/B27 refers_to

def test_ST0_91_refers_to_only_string_integer():
    expect = {"string": "order", "integer": "order", "boolean": None, "object": None}
    for typ, want in expect.items():
        o, _ = mt_none({"order_id": {"type": typ}})
        assert arg(o, "order_id").get("refers_to") == want, typ
    o, _ = mt_none({"order_id": {"type": "array", "items": S()}})
    assert arg(o, "order_id")["value_type"] == "list"
    assert "refers_to" not in arg(o, "order_id")
    assert arg(o, "order_id[]")["refers_to"] == "order"


def test_ST0_92_list_element_gets_refers_to():
    o, _ = mt_none({"order_ids": {"type": "array", "items": S()}})
    assert "refers_to" not in arg(o, "order_ids")
    assert arg(o, "order_ids[]")["refers_to"] == "order"


def test_ST0_93_trial_shorter_ending():
    o, _ = mt_none({"my_order_id": S()})
    assert arg(o, "my_order_id")["refers_to"] == "order"


def test_ST0_94_longest_ending_first():
    tables = {"xs": {"x1": {"b_c_id": "x1"}}, "ys": {"y1": {"c_id": "y1"}}}
    o, _ = build_o(inp(tables, [sch("t", {"a_b_c_id": S()})]), none_tags())
    assert arg(o, "a_b_c_id", "t")["refers_to"] == "x"


def test_ST0_95_new_item_ids():
    tables = {"items": {"i1": {"item_id": "i1"}}}
    o, _ = build_o(inp(tables, [sch("t", {"new_item_ids": {"type": "array", "items": S()}})]), none_tags())
    assert o.type("t_item") is not None
    assert arg(o, "new_item_ids[]", "t")["refers_to"] == "t_item"
    assert "refers_to" not in arg(o, "new_item_ids", "t")


def test_ST0_96_two_types_one_name_passed_over():
    tables = {"alphas": {"a1": {"ref_id": "a1"}}, "betas": {"b1": {"ref_id": "b1"}}}
    o, _ = build_o(inp(tables, [sch("t", {"x_ref_id": S()})]), none_tags())
    assert "refers_to" not in arg(o, "x_ref_id", "t")


def test_ST0_97_ambiguous_then_unique_trial():
    tables = {"alphas": {"a1": {"big_ref_id": "a1"}}, "betas": {"b1": {"big_ref_id": "b1"}},
              "gammas": {"g1": {"ref_id": "g1"}}}
    o, _ = build_o(inp(tables, [sch("t", {"big_ref_id": S()})]), none_tags())
    assert arg(o, "big_ref_id", "t")["refers_to"] == "gamma"


def test_ST0_98_names_only_values_ignored():
    o, _ = mt_none({"note": S()})
    assert "refers_to" not in arg(o, "note")


def test_ST0_99_fk_field_supplies_name():
    o, _ = mt_none({"user_id": S()})
    assert fks(o, "order") == {"user_id": "user"}
    assert arg(o, "user_id")["refers_to"] == "user"


def test_ST0_100_fk_name_differs_from_id_field():
    o, _ = build_o(inp(AIR_TABLES, AIR_SCHEMAS, "airline"), AIR_TAGS)
    assert arg(o, "payment_id", "update_reservation_baggages")["refers_to"] == "payment_method"


# ---- B13 item name taken by a type

def test_ST0_153_item_name_taken_by_type():
    tables = {"x": {"x1": {"xid": "x1", "y": 1}}, "x__y": {"k1": {"kid": "k1"}}}
    o, _ = build_o(inp(tables, []), none_tags())
    assert [t.name for t in o.types] == ["x", "x__y"]
    it = idict(o, "x__y_2")
    assert it["kind"] == "db_field"
    assert it["type"] == "x"
    assert it["path"] == "y"
    assert ontology.validate(o, content_check=None) == []
