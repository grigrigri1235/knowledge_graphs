"""Stage 0 tests, slice a: ST0-1..ST0-40 (AIR fixture). Contract: stage0.md."""
import builtins
import copy
import json
import pathlib
import re

import pytest

from v5 import ontology
from v5.ontology import names
from v5.envload import DomainInputs
from v5.tagger import Tag, TagResult
from v5.stage0 import build_o, FALLBACK_EVENTS, Stage0Error

def sch(name, props, required=None, desc="d"):
    p = {"type": "object", "properties": props}
    if required is not None: p["required"] = required
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": p}}
def inp(tables, schemas, domain="dom"):
    return DomainInputs(domain=domain, policy_text="", has_package=True, tables=tables, tool_schemas=schemas)
def tr(**tags):   # tags: real name -> Tag(...) ; source "table"
    return TagResult(source="table", tags=tags, log=["stage0: tags_source: -: table"])
def none_tags():
    return TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])
S = lambda: {"type": "string"}      # scalar schema shorthands

AIR_TABLES = {   # key order = flights, reservations, users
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
              cancelReservation=Tag("update", "reservation_id", "reservation", "r"))   # sendCertificate: no entry

AIR_LOG_ITEMS = [   # block (a): tool order, per tool [target_id, plain log_event, per-arg log_events]
 "get_user_details__ok_call", "get_user_details__user_id_ok_call",
 "update_reservation_baggages__target", "update_reservation_baggages__ok_call",
 "update_reservation_baggages__reservation_id_ok_call", "update_reservation_baggages__payment_id_ok_call",
 "book_reservation__ok_call", "book_reservation__user_id_ok_call", "book_reservation__flights__flight_number_ok_call",
 "send_certificate__ok_call", "send_certificate__user_id_ok_call",
 "cancel_reservation__target", "cancel_reservation__ok_call", "cancel_reservation__reservation_id_ok_call"]   # 14
AIR_CALL_ARGS = ["get_user_details__user_id",
 "update_reservation_baggages__reservation_id", "update_reservation_baggages__total_baggages",
 "update_reservation_baggages__nonfree_baggages", "update_reservation_baggages__payment_id",
 "book_reservation__user_id", "book_reservation__cabin", "book_reservation__flights", "book_reservation__flights__flight_number", "book_reservation__flights__date",
 "send_certificate__user_id", "send_certificate__amount",
 "cancel_reservation__reservation_id", "cancel_reservation__reason", "respond__text"]   # 15
AIR_DB_FIELDS = ["flight__flight_number", "flight__origin", "flight__dates__status", "flight__dates__price",
 "reservation__reservation_id", "reservation__user_id", "reservation__cabin", "reservation__passengers__first_name",
 "reservation__passengers__last_name", "reservation__payment_history__payment_id", "reservation__payment_history__amount",
 "reservation__flights__flight_number", "reservation__total_baggages",
 "user__user_id", "user__membership", "user__reservations",
 "payment_method__id", "payment_method__source", "payment_method__amount"]   # 19
# [i.name for i in o.items] == AIR_LOG_ITEMS + AIR_CALL_ARGS + AIR_DB_FIELDS   (14 + 15 + 19 = 48)


def _ids(o):
    return {i["name"]: i for i in o.to_dict()["items"]}


def air():
    return build_o(inp(copy.deepcopy(AIR_TABLES), copy.deepcopy(AIR_SCHEMAS), "airline"), copy.deepcopy(AIR_TAGS))


def fp(t):
    return [(f.path, f.value_type) for f in t.fields]


def argmap(tool):
    return {a.path: a for a in tool.args}


AIR_LOG = ["stage0: tags_source: -: table",
           "stage0: effect_unknown: sendCertificate: tag missing",
           "stage0: effect unknown: 1 of 4 write tools: sendCertificate"]


def test_ST0_1_top_level():
    r = air()
    assert isinstance(r, tuple) and len(r) == 2
    o, log = r
    assert o.schema_version == 1 and o.domain == "airline" and o.about is None and o.subtypes == []
    assert set(o.to_dict()) == {"schema_version", "domain", "about", "types", "subtypes", "tools", "items"}
    assert isinstance(log, list) and all(isinstance(x, str) for x in log)


def test_ST0_2_type_order():
    o, _ = air()
    assert [t.name for t in o.types] == ["flight", "reservation", "user", "payment_method"]
    assert o.type("payment_method").original == "payment_methods"
    assert o.type("flight").original == "flights"


def test_ST0_3_flight_fields():
    o, _ = air()
    assert fp(o.type("flight")) == [("flight_number", "string"), ("origin", "string"), ("dates", "object"),
                                    ("dates[].status", "string"), ("dates[].price", "integer")]


def test_ST0_4_reservation_fields():
    o, _ = air()
    assert fp(o.type("reservation")) == [
        ("reservation_id", "string"), ("user_id", "string"), ("cabin", "string"), ("passengers", "list"),
        ("passengers[].first_name", "string"), ("passengers[].last_name", "string"),
        ("payment_history", "list"), ("payment_history[].payment_id", "string"),
        ("payment_history[].amount", "number"), ("flights", "list"), ("flights[].flight_number", "string"),
        ("total_baggages", "integer")]


def test_ST0_5_nested_type_container_only():
    o, _ = air()
    u = o.type("user")
    paths = [f.path for f in u.fields]
    d = {f.path: f.value_type for f in u.fields}
    assert d["payment_methods"] == "object"
    assert not any(p.startswith("payment_methods.") or p.startswith("payment_methods[]") for p in paths)
    assert fp(o.type("payment_method")) == [("id", "string"), ("source", "string"), ("amount", "number")]


def test_ST0_6_id_field():
    o, _ = air()
    got = [o.type(n).id_field for n in ["flight", "reservation", "user", "payment_method"]]
    assert got == ["flight_number", "reservation_id", "user_id", "id"]
    for t in o.types:
        assert t.id_field in [f.path for f in t.fields]


def test_ST0_7_foreign_keys():
    o, _ = air()
    assert o.type("reservation").foreign_keys == {"user_id": "user", "payment_history[].payment_id": "payment_method",
                                                  "flights[].flight_number": "flight"}
    assert o.type("user").foreign_keys == {"reservations[]": "reservation"}
    assert o.type("flight").foreign_keys == {}
    assert o.type("payment_method").foreign_keys == {}
    assert o.type("payment_method").nested_in == {"type": "user", "path": "payment_methods"}


def test_ST0_8_read_tool_shape(tmp_path):
    o, _ = air()
    t = o.tool("get_user_details")
    assert t.kind == "read" and t.writes is False
    assert t.effect is None and t.target_type is None and t.target_arg is None and t.target_source is None
    assert t.about == "Get user" and t.original == "getUserDetails"
    p = tmp_path / "o.json"
    ontology.save(o, p)
    d = json.loads(p.read_text())
    tools = {x["name"]: x for x in d["tools"]}
    keys = {"effect", "target_type", "target_arg", "target_source"}
    assert not (keys & set(tools["get_user_details"]))
    assert not (keys & set(tools["respond"]))
    assert keys <= set(tools["send_certificate"])
    assert all(tools["send_certificate"][k] is None for k in keys)


def test_ST0_9_about_empty():
    o, _ = air()
    assert o.tool("send_certificate").about is None


def test_ST0_10_update_tool_shape():
    o, _ = air()
    for n in ["update_reservation_baggages", "cancel_reservation"]:
        t = o.tool(n)
        assert t.kind == "write" and t.writes is True and t.effect == "update"
        assert t.target_type == "reservation" and t.target_arg == "reservation_id" and t.target_source == "tagged"


def test_ST0_11_create_tool_shape():
    o, _ = air()
    t = o.tool("book_reservation")
    assert t.kind == "write" and t.writes is True and t.effect == "create"
    assert t.target_type == "reservation" and t.target_arg is None and t.target_source is None


def test_ST0_12_unknown_effect_tool():
    o, _ = air()
    t = o.tool("send_certificate")
    assert t.kind == "write" and t.writes is True
    assert t.effect is None and t.target_type is None and t.target_arg is None and t.target_source is None
    assert [a.path for a in t.args] == ["user_id", "amount"]
    assert o.unknown_effect_tools() == ["sendCertificate"]


def test_ST0_13_respond_tool():
    o, _ = air()
    t = o.tools[-1]
    assert t.name == "respond" and t.kind == "respond" and t.writes is False and t.original is None
    assert t.about == "Generic action, in every domain: the agent's message to the user (text)."
    assert len(t.args) == 1
    a = t.args[0]
    assert a.path == "text" and a.value_type == "string" and a.owner is False
    assert a.refers_to is None and a.enum is None
    assert [x.kind for x in o.tools].count("respond") == 1


def test_ST0_14_array_of_object_args():
    o, _ = air()
    t = o.tool("book_reservation")
    assert [(a.path, a.value_type) for a in t.args] == [
        ("user_id", "string"), ("cabin", "string"), ("flights", "list"),
        ("flights[].flight_number", "string"), ("flights[].date", "string")]
    assert argmap(t)["cabin"].enum == ["economy", "business"]


def test_ST0_15_integer_arg():
    o, _ = air()
    a = argmap(o.tool("update_reservation_baggages"))["total_baggages"]
    assert a.value_type == "integer" and a.refers_to is None and a.enum is None
    assert argmap(o.tool("send_certificate"))["amount"].value_type == "number"


def test_ST0_16_refers_to():
    o, _ = air()
    assert argmap(o.tool("get_user_details"))["user_id"].refers_to == "user"
    u = argmap(o.tool("update_reservation_baggages"))
    assert u["reservation_id"].refers_to == "reservation"
    assert u["payment_id"].refers_to == "payment_method"
    b = argmap(o.tool("book_reservation"))
    assert b["flights[].flight_number"].refers_to == "flight"
    for p in ["cabin", "flights", "flights[].date"]:
        assert b[p].refers_to is None
    assert u["total_baggages"].refers_to is None
    assert argmap(o.tool("cancel_reservation"))["reason"].refers_to is None
    assert argmap(o.tool("send_certificate"))["amount"].refers_to is None


def test_ST0_17_owner():
    o, _ = air()
    assert argmap(o.tool("book_reservation"))["user_id"].owner is True
    for t in o.tools:
        for a in t.args:
            if t.name == "book_reservation" and a.path == "user_id":
                continue
            assert a.owner is False, (t.name, a.path)


def test_ST0_18_arg_dict_keys():
    o, _ = air()
    tools = {t["name"]: t for t in o.to_dict()["tools"]}
    ub = {a["path"]: a for a in tools["update_reservation_baggages"]["args"]}
    assert set(ub["total_baggages"]) == {"path", "value_type", "owner"}
    br = {a["path"]: a for a in tools["book_reservation"]["args"]}
    assert set(br["cabin"]) == {"path", "value_type", "owner", "enum"}
    gu = {a["path"]: a for a in tools["get_user_details"]["args"]}
    assert set(gu["user_id"]) == {"path", "value_type", "owner", "refers_to"}


def test_ST0_19_item_order():
    o, _ = air()
    assert [i.name for i in o.items] == AIR_LOG_ITEMS + AIR_CALL_ARGS + AIR_DB_FIELDS
    assert len(o.items) == 48


def test_ST0_20_target_id():
    o, _ = air()
    d = _ids(o)
    for n in ["update_reservation_baggages", "cancel_reservation"]:
        i = d[n + "__target"]
        assert i["kind"] == "target_id" and i["tool"] == n and i["provenance"] == "layer0"
        assert i["sentences"] == [] and i["derived_from"] == []
    for n in ["book_reservation__target", "send_certificate__target", "get_user_details__target"]:
        assert n not in d


def test_ST0_21_plain_log_event():
    o, _ = air()
    d = _ids(o)
    for n in ["get_user_details", "update_reservation_baggages", "book_reservation", "send_certificate",
              "cancel_reservation"]:
        i = d[n + "__ok_call"]
        assert i["kind"] == "log_event" and i["tool"] == n and i["arg"] is None and i["ok"] is True
    assert "respond__ok_call" not in d
    assert not [i for i in d.values() if i["kind"] == "log_event" and i["tool"] == "respond"]


def test_ST0_22_per_arg_log_event():
    o, _ = air()
    d = _ids(o)
    i = d["update_reservation_baggages__payment_id_ok_call"]
    assert i["kind"] == "log_event" and i["tool"] == "update_reservation_baggages"
    assert i["arg"] == "payment_id" and i["ok"] is True
    assert d["book_reservation__flights__flight_number_ok_call"]["arg"] == "flights[].flight_number"
    assert "update_reservation_baggages__total_baggages_ok_call" not in d
    assert "book_reservation__flights_ok_call" not in d


def test_ST0_23_call_arg():
    o, _ = air()
    d = _ids(o)
    assert d["respond__text"]["kind"] == "call_arg" and d["respond__text"]["tool"] == "respond"
    assert d["respond__text"]["path"] == "text"
    assert d["book_reservation__flights__date"]["path"] == "flights[].date"
    assert [i.name for i in o.items if i.kind == "call_arg"] == AIR_CALL_ARGS


def test_ST0_24_db_field():
    o, _ = air()
    d = _ids(o)
    i = d["reservation__passengers__first_name"]
    assert i["kind"] == "db_field" and i["type"] == "reservation" and i["path"] == "passengers[].first_name"
    for n in ["reservation__passengers", "user__payment_methods", "flight__dates"]:
        assert n not in d
    assert d["user__reservations"]["path"] == "reservations[]"


def test_ST0_25_all_layer0():
    o, _ = air()
    items = o.to_dict()["items"]
    for i in items:
        assert i["provenance"] == "layer0" and i["sentences"] == [] and i["derived_from"] == []
        assert i["kind"] in {"db_field", "call_arg", "target_id", "log_event"}
        assert re.fullmatch(r"[a-z][a-z0-9_]*", i["name"])
        assert i["name"] not in names.RESERVED
    assert len({i["name"] for i in items}) == len(items)


def test_ST0_26_validates():
    o, _ = air()
    assert ontology.validate(o, content_check=None) == []


def test_ST0_27_log():
    _, log = air()
    assert log == AIR_LOG


def test_ST0_28_determinism(tmp_path):
    o1, l1 = air()
    o2, l2 = air()
    ontology.save(o1, tmp_path / "a.json")
    ontology.save(o2, tmp_path / "b.json")
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()
    assert l1 == l2


def test_ST0_29_purity(monkeypatch):
    import v5.stage0  # noqa: F401
    import v5.ontology  # noqa: F401
    i = inp(copy.deepcopy(AIR_TABLES), copy.deepcopy(AIR_SCHEMAS), "airline")
    tags = copy.deepcopy(AIR_TAGS)

    def boom(*a, **k):
        raise AssertionError("file access in build_o")
    monkeypatch.setattr(builtins, "open", boom)
    monkeypatch.setattr(pathlib.Path, "open", boom)
    monkeypatch.setattr(pathlib.Path, "read_text", boom)
    monkeypatch.setattr(pathlib.Path, "write_text", boom)
    o, log = build_o(i, tags)
    monkeypatch.undo()
    assert o.domain == "airline" and isinstance(log, list)


def test_ST0_30_table_key_order():
    t = AIR_TABLES
    reordered = {k: copy.deepcopy(t[k]) for k in ["users", "reservations", "flights"]}
    o, _ = build_o(inp(reordered, copy.deepcopy(AIR_SCHEMAS), "airline"), copy.deepcopy(AIR_TAGS))
    assert [x.name for x in o.types] == ["user", "reservation", "flight", "payment_method"]


def test_ST0_31_tool_names_in_items():
    o, _ = air()
    for i in o.to_dict()["items"]:
        assert i["name"] == i["name"].lower()
        if "tool" in i:
            assert i["tool"] != "bookReservation"
            assert o.tool(i["tool"]) is not None and o.tool(i["tool"]).name == i["tool"]
    assert all("tool" not in i or i["tool"] != "bookReservation" for i in o.to_dict()["items"])


def test_ST0_32_baggage_example():
    sc = [copy.deepcopy(AIR_SCHEMAS[1])]
    tags = tr(updateReservationBaggages=Tag("update", "reservation_id", "reservation", "r"))
    o, _ = build_o(inp(copy.deepcopy(AIR_TABLES), sc, "airline"), tags)
    items = o.to_dict()["items"]
    n = "update_reservation_baggages"
    mine = [i for i in items if i.get("tool") == n]
    assert len([i for i in mine if i["kind"] == "call_arg"]) == 4
    tg = [i for i in mine if i["kind"] == "target_id"]
    assert [i["name"] for i in tg] == [n + "__target"]
    logs = [i for i in mine if i["kind"] == "log_event"]
    assert len(logs) == 3
    assert sorted(("" if i["arg"] is None else i["arg"]) for i in logs) == ["", "payment_id", "reservation_id"]
    assert len([i for i in items if i["kind"] == "call_arg"]) == 5
    assert [i["name"] for i in items if i["kind"] == "call_arg" and i["tool"] == "respond"] == ["respond__text"]
    names_ = {i["name"] for i in items}
    assert "reservation__passengers__first_name" in names_
    assert "reservation__passengers" not in names_
    for n2 in ["reservation__cabin", "reservation__user_id", "user__membership"]:
        assert n2 in names_


def test_ST0_33_no_domain_data_in_code():
    tables = {"zebras": {"z1": {"zid": "z1", "stripes": 3}}}
    sc = [sch("groomZebra", {"zid": S()}, ["zid"])]
    tags = tr(groomZebra=Tag("update", "zid", "zebra", "r"))
    o, _ = build_o(inp(tables, sc), tags)
    z = o.type("zebra")
    assert z.original == "zebras" and z.id_field == "zid"
    t = o.tool("groom_zebra")
    assert argmap(t)["zid"].refers_to == "zebra"
    assert t.effect == "update" and t.target_type == "zebra" and t.target_arg == "zid"


def test_ST0_34_empty_domain():
    tags = TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (x)"])
    o, log = build_o(inp({}, []), tags)
    assert o.types == []
    assert [t.name for t in o.tools] == ["respond"]
    assert [i.name for i in o.items] == ["respond__text"]
    assert log[0] == tags.log[0] and len(log) == 2
    assert log[1].startswith("stage0: effect unknown: 0 of 0 write tools:")


def test_ST0_35_fallback_events():
    assert FALLBACK_EVENTS == frozenset({"row_ignored", "table_key_ignored", "tool_unclear", "answer_unusable"})
    assert isinstance(FALLBACK_EVENTS, frozenset)
    assert "effect_unknown" not in FALLBACK_EVENTS


def test_ST0_36_stage0error_class():
    assert issubclass(Stage0Error, ValueError)
    # a raised instance has .problems: a non-empty list[str] (case ST0-145). Bad input: a table that is not {key: record}.
    with pytest.raises(Stage0Error) as ei:
        build_o(inp({"t": {"k": 5}}, []), none_tags())
    p = ei.value.problems
    assert isinstance(p, list) and p and all(isinstance(x, str) for x in p)


def _tools_only(schemas):
    return build_o(inp({}, schemas), none_tags())


def test_ST0_37_safe_tool_names():
    real = ["getUserDetails", "2fa", "_x", "getURLNow", "list-users"]
    o, _ = _tools_only([sch(n, {}) for n in real])
    assert [t.name for t in o.tools][:5] == ["get_user_details", "n_2fa", "n__x", "get_url_now", "list_users"]
    assert [t.original for t in o.tools][:5] == real


def test_ST0_38_original_only_when_differs():
    o, _ = _tools_only([sch("get_order", {}), sch("getOrder2", {})])
    assert o.tool("get_order").original is None
    assert o.tool("get_order2").original == "getOrder2"


def test_ST0_39_reserved_tool_names():
    o, _ = _tools_only([sch(n, {}) for n in ["date", "class", "Args"]])
    assert [t.name for t in o.tools] == ["date_tool", "class_tool", "args_tool", "respond"]
    assert [t.original for t in o.tools] == ["date", "class", "Args", None]
    assert [t.kind for t in o.tools].count("respond") == 1


def test_ST0_40_tool_name_clash():
    o, _ = _tools_only([sch(n, {}) for n in ["getUser", "get_user", "get_User"]])
    assert [t.name for t in o.tools] == ["get_user_2", "get_user", "get_user_3", "respond"]
    assert [t.original for t in o.tools] == ["getUser", None, "get_User", None]
