"""ontology, slice f: ONT-297..355 (cycles, edges, lookups, broken records, to_dict, OProblem)."""
from __future__ import annotations

import copy
import dataclasses
import json

import pytest

from v5.ontology import (OProblem, OntologyFormatError, from_dict, load, save,
                         validate, validate_dict, wording_warnings)

BASE_IN = {
 "schema_version": 1, "domain": "toy",
 "types": [
  {"name": "user", "id_field": "user_id",
   "fields": [{"path": "user_id", "value_type": "string"},
              {"path": "membership", "value_type": "string", "enum": ["regular", "vip"]},
              {"path": "cards[].card_id", "value_type": "string"}],
   "foreign_keys": {}},
  {"name": "booking", "id_field": "booking_id",
   "fields": [{"path": "booking_id", "value_type": "string"},
              {"path": "user_id", "value_type": "string"},
              {"path": "fare", "value_type": "number"},
              {"path": "seats", "value_type": "list"}],
   "foreign_keys": {"user_id": "user"}}],
 "subtypes": [
  {"name": "vip_member", "parent": "user", "test": {"expr": "user__membership == 'vip'"},
   "provenance": "added", "sentences": ["S2"]}],
 "tools": [
  {"name": "get_booking", "writes": False, "kind": "read",
   "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": False}]},
  {"name": "change_booking", "writes": True, "kind": "write",
   "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking", "owner": False},
            {"path": "new_fare", "value_type": "number", "owner": False}],
   "effect": "update", "target_type": "booking", "target_arg": "booking_id", "target_source": "foreign_key"},
  {"name": "open_booking", "writes": True, "kind": "write",
   "args": [{"path": "user_id", "value_type": "string", "refers_to": "user", "owner": True},
            {"path": "fare", "value_type": "number", "owner": False}],
   "effect": "create", "target_type": "booking", "target_arg": None, "target_source": None},
  {"name": "respond", "writes": False, "kind": "respond",
   "args": [{"path": "text", "value_type": "string", "owner": False}],
   "about": "Generic action: the agent's message to the user."}],
 "items": [
  {"name": "user__membership", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "user", "path": "membership"},
  {"name": "booking__fare", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "booking", "path": "fare"},
  {"name": "change_booking__booking_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking", "path": "booking_id"},
  {"name": "change_booking__new_fare", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking", "path": "new_fare"},
  {"name": "change_booking__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "change_booking"},
  {"name": "get_booking__booking_id_ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "get_booking", "arg": "booking_id", "ok": True},
  {"name": "fare_goes_up", "kind": "code", "provenance": "added", "sentences": ["S3"], "derived_from": ["change_booking__new_fare", "booking__fare"],
   "expr": "change_booking__new_fare > booking__fare", "value_type": "boolean"},
  {"name": "user_approved_fare_increase", "kind": "non_code", "provenance": "added", "sentences": ["S3", "S4"], "derived_from": ["fare_goes_up"],
   "question": "Did the user approve paying the higher fare?", "second": "Did the user OK the higher fare?",
   "quote_from": "user", "key_args": ["change_booking__new_fare"], "skip": "not fare_goes_up", "skip_value": True, "on_unclear": "block"},
  {"name": "hours_between", "kind": "helper", "provenance": "added", "sentences": ["S5"], "derived_from": [],
   "params": ["start", "end"], "docstring": "Hours from start to end (ISO 8601 texts).",
   "python": "from datetime import datetime\n\n\ndef hours_between(start, end):\n    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n    return (b - a).total_seconds() / 3600\n"},
  {"name": "booked_long_ago", "kind": "code", "provenance": "added", "sentences": ["S5"], "derived_from": [],
   "expr": "hours_between(args['booked_at'], today) > 24", "value_type": "boolean"}]}


BROKEN_CODE = {"name": "bad_code", "kind": "code", "provenance": "added", "sentences": ["S9"],
               "derived_from": [], "broken": True, "broken_reason": "draft failed"}


def B():
    return copy.deepcopy(BASE_IN)


def V(d):
    return validate(from_dict(d), content_check=None)


def codes(ps):
    return {p.code for p in ps}


def item_of(d, name):
    return next(i for i in d["items"] if i["name"] == name)


def code_item(name, derived, expr="x", sentences=("S1",)):
    return {"name": name, "kind": "code", "provenance": "added", "sentences": list(sentences),
            "derived_from": list(derived), "expr": expr, "value_type": "boolean"}


# ---- B58 cycles / B59 edges ----

def test_ONT_297_cycle_subtype_item():
    d = B()
    d["subtypes"][0]["test"] = {"item": "user_approved_fare_increase"}
    item_of(d, "user_approved_fare_increase")["derived_from"] = ["vip_member"]
    assert "cycle" in codes(V(d))


def test_ONT_298_diamond_no_cycle():
    d = B()
    d["items"] += [code_item("d1", ["booking__fare"]), code_item("d2", ["booking__fare"]),
                   code_item("d3", ["d1", "d2"])]
    assert V(d) == []


def test_ONT_299_edges_base():
    e = from_dict(B()).edges()
    assert len(e) == 4
    assert set(e) == {("derived_from", "fare_goes_up", "change_booking__new_fare"),
                      ("derived_from", "fare_goes_up", "booking__fare"),
                      ("derived_from", "user_approved_fare_increase", "fare_goes_up"),
                      ("subtype_of", "vip_member", "user")}


def test_ONT_300_edges_test_item():
    d = B()
    d["subtypes"][0]["test"] = {"item": "user_approved_fare_increase"}
    e = from_dict(d).edges()
    assert len(e) == 5
    assert sum(1 for t in e if (t[1], t[2]) == ("vip_member", "user_approved_fare_increase")) == 1


def test_ONT_301_edges_file_order():
    e = from_dict(B()).edges()
    fg = max(i for i, t in enumerate(e) if t[0] == "derived_from" and t[1] == "fare_goes_up")
    ua = min(i for i, t in enumerate(e) if t[0] == "derived_from" and t[1] == "user_approved_fare_increase")
    assert fg < ua


def test_ONT_302_edges_empty():
    d = B()
    d["subtypes"] = []
    for i in d["items"]:
        i["derived_from"] = []
    assert from_dict(d).edges() == []


# ---- B60 value_type ----

def test_ONT_303_value_type_db_field():
    assert from_dict(B()).value_type("booking__fare") == "number"


def test_ONT_304_value_type_call_arg_target():
    o = from_dict(B())
    assert o.value_type("change_booking__new_fare") == "number"
    assert o.value_type("change_booking__target") == "string"


def test_ONT_305_value_type_boolean_kinds():
    o = from_dict(B())
    for n in ("get_booking__booking_id_ok_call", "user_approved_fare_increase", "vip_member"):
        assert o.value_type(n) == "boolean"


def test_ONT_306_value_type_code():
    assert from_dict(B()).value_type("fare_goes_up") == "boolean"
    d = B()
    item_of(d, "fare_goes_up")["value_type"] = "number"
    assert from_dict(d).value_type("fare_goes_up") == "number"


def test_ONT_307_value_type_none():
    o = from_dict(B())
    assert o.value_type("hours_between") is None
    assert o.value_type("ghost") is None


def test_ONT_308_value_type_nested_path():
    d = B()
    d["items"].append({"name": "user__cards__card_id", "kind": "db_field", "provenance": "layer0",
                       "sentences": [], "derived_from": [], "type": "user", "path": "cards[].card_id"})
    assert from_dict(d).value_type("user__cards__card_id") == "string"


# ---- lookups ----

def test_ONT_309_item_lookup():
    o = from_dict(B())
    assert o.item("fare_goes_up").name == "fare_goes_up"
    assert o.item("vip_member") is None
    assert o.item("ghost") is None


def test_ONT_310_type_lookup():
    o = from_dict(B())
    assert o.type("user").name == "user"
    assert o.type("vip_member") is None
    assert o.type("ghost") is None


def test_ONT_311_subtype_lookup():
    o = from_dict(B())
    assert o.subtype("vip_member").name == "vip_member"
    assert o.subtype("user") is None


def test_ONT_312_kind():
    o = from_dict(B())
    exp = [("user", "type"), ("vip_member", "subtype"), ("user__membership", "db_field"),
           ("change_booking__new_fare", "call_arg"), ("change_booking__target", "target_id"),
           ("get_booking__booking_id_ok_call", "log_event"), ("fare_goes_up", "code"),
           ("user_approved_fare_increase", "non_code"), ("hours_between", "helper")]
    for n, k in exp:
        assert o.kind(n) == k


def test_ONT_313_kind_none():
    o = from_dict(B())
    assert o.kind("get_booking") is None
    assert o.kind("respond") is None
    assert o.kind("ghost") is None


# ---- B61 wording_warnings ----

def test_ONT_314_wording_base_empty():
    assert wording_warnings(from_dict(B())) == []


def test_ONT_315_wording_equal():
    d = B()
    i = item_of(d, "user_approved_fare_increase")
    i["second"] = i["question"]
    w = wording_warnings(from_dict(d))
    assert len(w) == 1
    assert w[0].field == "second"
    assert w[0].record == "user_approved_fare_increase"


def test_ONT_316_wording_case_spacing():
    d = B()
    item_of(d, "user_approved_fare_increase")["second"] = "  DID the user   APPROVE paying the higher fare? "
    assert len(wording_warnings(from_dict(d))) == 1


def test_ONT_317_wording_longer():
    d = B()
    i = item_of(d, "user_approved_fare_increase")
    i["second"] = i["question"] + " Please answer carefully."
    assert len(wording_warnings(from_dict(d))) == 1


def test_ONT_318_wording_same_length():
    d = B()
    i = item_of(d, "user_approved_fare_increase")
    i["second"] = "x" * len(i["question"])
    assert i["second"] != i["question"]
    assert len(wording_warnings(from_dict(d))) == 1


def test_ONT_319_wording_not_in_validate():
    d = B()
    i = item_of(d, "user_approved_fare_increase")
    i["second"] = i["question"]
    assert V(d) == []
    assert len(wording_warnings(from_dict(d))) == 1


def test_ONT_320_wording_broken_no_raise():
    d = B()
    d["items"].append({"name": "bad_q", "kind": "non_code", "provenance": "added", "sentences": ["S1"],
                       "derived_from": [], "broken": True, "broken_reason": "x"})
    o = from_dict(d)
    wording_warnings(o)


# ---- B62..B66 broken records ----

def with_item(it):
    d = B()
    d["items"].append(it)
    return d


def test_ONT_321_broken_reason_none():
    it = dict(BROKEN_CODE, broken_reason=None)
    ps = V(with_item(it))
    assert ps and codes(ps) == {"broken"}


def test_ONT_322_broken_reason_empty():
    it = dict(BROKEN_CODE, broken_reason="")
    assert "broken" in codes(V(with_item(it)))


def test_ONT_323_broken_ok():
    assert V(with_item(dict(BROKEN_CODE))) == []


def test_ONT_324_broken_subtype_no_reason():
    d = B()
    d["subtypes"][0]["broken"] = True
    assert "broken" in codes(V(d))


def test_ONT_325_broken_non_code_no_reason():
    it = {"name": "bad_q", "kind": "non_code", "provenance": "added", "sentences": ["S1"],
          "derived_from": [], "broken": True}
    assert "broken" in codes(V(with_item(it)))


def test_ONT_326_broken_reason_int():
    d = with_item(dict(BROKEN_CODE, broken_reason=5))
    try:
        o = from_dict(d)
    except OntologyFormatError:
        return
    assert validate(o, content_check=None) != []


def test_ONT_327_broken_non_code_minimal():
    it = {"name": "bad_q", "kind": "non_code", "provenance": "added", "sentences": ["S1"],
          "derived_from": [], "broken": True, "broken_reason": "x"}
    assert V(with_item(it)) == []


def test_ONT_328_broken_subtype_no_test():
    d = B()
    d["subtypes"].append({"name": "bad_sub", "parent": "user", "provenance": "added",
                          "sentences": ["S1"], "broken": True, "broken_reason": "x"})
    assert V(d) == []


def test_ONT_329_broken_code_null_fields():
    it = dict(BROKEN_CODE, expr=None, value_type=None)
    assert V(with_item(it)) == []


def test_ONT_330_missing_value_type_not_broken():
    d = B()
    del d["items"][6]["value_type"]
    with pytest.raises(OntologyFormatError) as ei:
        from_dict(d)
    assert any("value_type" in p for p in ei.value.problems)


def test_ONT_331_broken_helper():
    d = B()
    item_of(d, "hours_between").update({"broken": True, "broken_reason": "x"})
    ps = validate_dict(d, content_check=None)
    assert ps
    assert codes(ps) <= {"shape", "broken"}


def test_ONT_332_broken_layer0():
    d = B()
    item_of(d, "booking__fare").update({"broken": True, "broken_reason": "x"})
    ps = validate_dict(d, content_check=None)
    assert ps
    assert codes(ps) <= {"shape", "broken"}


def test_ONT_333_broken_skips_value_type():
    it = dict(BROKEN_CODE, value_type="date", expr="(((")
    assert V(with_item(it)) == []


def test_ONT_334_broken_skips_non_code_checks():
    it = {"name": "bad_q", "kind": "non_code", "provenance": "added", "sentences": ["S1"],
          "derived_from": [], "quote_from": "me", "question": "", "broken": True, "broken_reason": "x"}
    assert V(with_item(it)) == []


def test_ONT_335_broken_subtype_test_skipped():
    d = B()
    d["subtypes"].append({"name": "bad_sub", "parent": "user", "test": {"expr": "x", "item": "y"},
                          "provenance": "added", "sentences": ["S1"], "broken": True, "broken_reason": "x"})
    assert V(d) == []


def test_ONT_336_broken_derived_from_ghost():
    assert "item" in codes(V(with_item(dict(BROKEN_CODE, derived_from=["ghost"]))))


def test_ONT_337_broken_no_sentences():
    assert "item" in codes(V(with_item(dict(BROKEN_CODE, sentences=[]))))


def test_ONT_338_broken_layer0_provenance():
    assert "item" in codes(V(with_item(dict(BROKEN_CODE, provenance="layer0"))))


def test_ONT_339_broken_subtype_ghost_parent():
    d = B()
    d["subtypes"].append({"name": "bad_sub", "parent": "ghost", "provenance": "added",
                          "sentences": ["S1"], "broken": True, "broken_reason": "x"})
    assert "reference" in codes(V(d))


def test_ONT_340_broken_cycle():
    d = B()
    d["items"] += [dict(BROKEN_CODE, name="c1", derived_from=["c2"]),
                   dict(BROKEN_CODE, name="c2", derived_from=["c1"])]
    assert "cycle" in codes(V(d))


def test_ONT_341_broken_bad_name():
    assert "name" in codes(V(with_item(dict(BROKEN_CODE, name="Bad Name"))))


# ---- B66 broken keys in to_dict ----

def test_ONT_342_broken_defaults():
    o = from_dict(B())
    assert o.subtype("vip_member").broken is False
    assert o.subtype("vip_member").broken_reason is None
    d = o.to_dict()
    for n in ("fare_goes_up", "user_approved_fare_increase"):
        i = item_of(d, n)
        assert i["broken"] is False and i["broken_reason"] is None
    s = d["subtypes"][0]
    assert s["broken"] is False and s["broken_reason"] is None


def test_ONT_343_no_broken_on_other_items():
    d = from_dict(B()).to_dict()
    for n in ("user__membership", "change_booking__target", "hours_between"):
        i = item_of(d, n)
        assert "broken" not in i and "broken_reason" not in i


def test_ONT_344_no_broken_on_tool_type():
    d = from_dict(B()).to_dict()
    assert all("broken" not in t for t in d["tools"])
    assert all("broken" not in t for t in d["types"])


def test_ONT_345_broken_round_trip(tmp_path):
    o = from_dict(with_item(dict(BROKEN_CODE)))
    p = tmp_path / "O.json"
    save(o, p)
    i = item_of(load(p).to_dict(), "bad_code")
    assert i["broken"] is True
    assert i["broken_reason"] == "draft failed"
    assert i["expr"] is None
    assert i["value_type"] is None


# ---- B68 to_dict ----

def test_ONT_346_to_dict_json():
    d = from_dict(B()).to_dict()
    assert type(d) is dict
    json.dumps(d)


def test_ONT_347_to_dict_round_trip():
    d = from_dict(B()).to_dict()
    assert from_dict(d).to_dict() == d


def test_ONT_348_to_dict_no_shared_refs():
    o = from_dict(B())
    before = copy.deepcopy(o.to_dict())
    d = o.to_dict()
    d["domain"] = "changed"
    d["types"].clear()
    d["items"][0]["name"] = "zz"
    d["items"][0]["sentences"].append("S99")
    d["tools"][0]["args"].clear()
    assert o.to_dict() == before


def test_ONT_349_to_dict_db_field():
    d = from_dict(B()).to_dict()
    i = item_of(d, "user__membership")
    assert i == {"name": "user__membership", "kind": "db_field", "provenance": "layer0",
                 "sentences": [], "derived_from": [], "type": "user", "path": "membership"}
    assert list(i) == list({"name": 0, "kind": 0, "provenance": 0, "sentences": 0,
                            "derived_from": 0, "type": 0, "path": 0})


def test_ONT_350_about_position():
    d = B()
    item_of(d, "user__membership")["about"] = "note"
    i = item_of(from_dict(d).to_dict(), "user__membership")
    assert list(i) == ["name", "kind", "provenance", "sentences", "derived_from", "about", "type", "path"]
    assert i["about"] == "note"


def test_ONT_351_respond_to_dict():
    t = next(t for t in from_dict(B()).to_dict()["tools"] if t["name"] == "respond")
    exp = {"name": "respond", "writes": False, "kind": "respond",
           "args": [{"path": "text", "value_type": "string", "owner": False}],
           "about": "Generic action: the agent's message to the user."}
    assert t == exp
    assert list(t) == list(exp)
    assert list(t["args"][0]) == ["path", "value_type", "owner"]


# ---- OProblem ----

def test_ONT_352_oproblem_str():
    assert str(OProblem("booking", "fare", "type", "bad")) == "booking.fare: bad"


def test_ONT_353_oproblem_frozen():
    p = OProblem("booking", "fare", "type", "bad")
    assert str(p) == "booking.fare: bad"
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.code = "x"


def test_ONT_354_oproblem_none_parts():
    a = str(OProblem("booking", None, "type", "bad"))
    b = str(OProblem(None, None, "shape", "bad"))
    assert a.endswith("bad") and "None" not in a and "booking" in a
    assert b.endswith("bad") and "None" not in b


def test_ONT_355_on_unclear_default():
    d = B()
    del item_of(d, "user_approved_fare_increase")["on_unclear"]
    i = item_of(from_dict(d).to_dict(), "user_approved_fare_increase")
    assert i["on_unclear"] == "block"


def test_ONT_356_generic_respond_exempt():
    d = B()
    t = next(t for t in d["tools"] if t["name"] == "open_booking")
    t["name"] = "respond_tool"
    t["original"] = "respond"
    assert "namespace" not in codes(V(d))
