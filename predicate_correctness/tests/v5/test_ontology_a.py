"""ontology, slice a: ONT-1..55 (shape, load, save, validate basics)."""
from __future__ import annotations

import copy
import dataclasses
import json

import pytest

from v5.ontology import (O, OProblem, OntologyFormatError, from_dict, load, save,
                         validate, validate_dict)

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


def _canon():
    d = copy.deepcopy(BASE_IN)
    out = {"schema_version": d["schema_version"], "domain": d["domain"], "about": None}
    for k in ("types", "subtypes", "tools", "items"):
        out[k] = d[k]
    for rec in out["subtypes"]:
        rec["broken"] = False
        rec["broken_reason"] = None
    for it in out["items"]:
        if it["name"] in ("fare_goes_up", "booked_long_ago", "user_approved_fare_increase"):
            it["broken"] = False
            it["broken_reason"] = None
    return out


BASE_CANON = _canon()
NOOP_CC = lambda o: []  # noqa: E731
BROKEN_CODE = {"name": "bad_code", "kind": "code", "provenance": "added", "sentences": ["S9"],
               "derived_from": [], "broken": True, "broken_reason": "draft failed"}


def base():
    return copy.deepcopy(BASE_IN)


def V(d):
    return validate(from_dict(d), content_check=None)


def fmt_err(d):
    with pytest.raises(OntologyFormatError) as ei:
        from_dict(d)
    return ei.value


def reverse_keys(x):
    if isinstance(x, dict):
        return {k: reverse_keys(x[k]) for k in reversed(list(x))}
    if isinstance(x, list):
        return [reverse_keys(i) for i in x]
    return x


def saved(o, tmp_path, name="O.json"):
    p = tmp_path / name
    save(o, p)
    return p


# ---------------- Shape ----------------

def test_ONT_1_from_dict_base():
    o = from_dict(base())
    assert isinstance(o, O)
    assert o.domain == "toy"
    assert len(o.types) == 2
    assert len(o.tools) == 4
    assert len(o.items) == 10
    assert o.schema_version == 1
    assert o.about is None


def test_ONT_2_extra_top_key():
    d = base()
    d["extra"] = 1
    e = fmt_err(d)
    assert any("extra" in p for p in e.problems)


def _unknown_key_test(mutator, key="zzz"):
    d = base()
    mutator(d)[key] = 1
    e = fmt_err(d)
    assert any(key in p for p in e.problems)


def test_ONT_3_unknown_key_type():
    _unknown_key_test(lambda d: d["types"][0])


def test_ONT_4_unknown_key_field():
    _unknown_key_test(lambda d: d["types"][0]["fields"][0])


def test_ONT_5_unknown_key_tool():
    _unknown_key_test(lambda d: d["tools"][0])


def test_ONT_6_unknown_key_arg():
    _unknown_key_test(lambda d: d["tools"][0]["args"][0])


def test_ONT_7_unknown_key_subtype():
    _unknown_key_test(lambda d: d["subtypes"][0])


def test_ONT_8_unknown_key_db_field_item():
    _unknown_key_test(lambda d: d["items"][0])


def test_ONT_9_key_of_other_kind_on_db_field():
    _unknown_key_test(lambda d: d["items"][0], key="expr")


def test_ONT_10_two_unknown_keys_two_lines():
    d = base()
    d["types"][0]["a1"] = 1
    d["types"][0]["a2"] = 2
    e = fmt_err(d)
    assert len(e.problems) >= 2
    assert any("a1" in p for p in e.problems)
    assert any("a2" in p for p in e.problems)


def test_ONT_11_missing_types():
    d = base()
    del d["types"]
    e = fmt_err(d)
    assert any("types" in p for p in e.problems)


def test_ONT_12_missing_id_field():
    d = base()
    del d["types"][1]["id_field"]
    e = fmt_err(d)
    assert any("id_field" in p and "types" in p for p in e.problems)


def test_ONT_13_missing_arg_path():
    d = base()
    del d["tools"][1]["args"][0]["path"]
    e = fmt_err(d)
    assert any("path" in p and "args" in p for p in e.problems)


def test_ONT_14_missing_expr_on_code_item():
    d = base()
    del d["items"][6]["expr"]
    e = fmt_err(d)
    assert any("expr" in p for p in e.problems)


def test_ONT_15_missing_domain():
    d = base()
    del d["domain"]
    e = fmt_err(d)
    assert any("domain" in p for p in e.problems)


def test_ONT_16_missing_about_ok():
    d = base()
    assert "about" not in d
    o = from_dict(d)
    assert o.about is None


@pytest.mark.parametrize("n,val", [(17, 2), (18, True), (19, 1.0), (20, "1")])
def test_ONT_17_20_bad_schema_version(n, val):
    d = base()
    d["schema_version"] = val
    fmt_err(d)


def test_ONT_21_types_dict():
    d = base()
    d["types"] = {}
    fmt_err(d)


def test_ONT_22_items_none():
    d = base()
    d["items"] = None
    fmt_err(d)


def test_ONT_23_domain_int():
    d = base()
    d["domain"] = 5
    fmt_err(d)


def test_ONT_24_about_int():
    d = base()
    d["about"] = 5
    fmt_err(d)


def test_ONT_25_about_text():
    d = base()
    d["about"] = "a note"
    assert from_dict(d).about == "a note"


def test_ONT_26_about_none():
    d = base()
    d["about"] = None
    assert from_dict(d).about is None


# ---------------- load ----------------

def test_ONT_27_load_bad_json(tmp_path):
    p = tmp_path / "O.json"
    p.write_text("{not json")
    with pytest.raises(OntologyFormatError) as ei:
        load(p)
    assert len(ei.value.problems) == 1


def test_ONT_28_load_not_object(tmp_path):
    p = tmp_path / "O.json"
    p.write_text("[]")
    with pytest.raises(OntologyFormatError) as ei:
        load(p)
    assert len(ei.value.problems) == 1


def test_ONT_29_load_base(tmp_path):
    p = tmp_path / "O.json"
    p.write_text(json.dumps(BASE_IN))
    o = load(p)
    assert isinstance(o, O)
    assert o.to_dict() == BASE_CANON


def test_ONT_30_load_missing(tmp_path):
    with pytest.raises(OSError) as ei:
        load(tmp_path / "missing.json")
    assert not isinstance(ei.value, OntologyFormatError)


def test_ONT_31_load_str_and_path(tmp_path):
    p = tmp_path / "O.json"
    p.write_text(json.dumps(BASE_IN))
    assert load(str(p)).to_dict() == load(p).to_dict()


def test_ONT_32_all_problems_listed():
    d = base()
    d["types"][0]["zzz"] = 1
    del d["domain"]
    d["schema_version"] = 2
    e = fmt_err(d)
    assert len(e.problems) >= 3


# ---------------- save ----------------

def test_ONT_33_save_text_shape(tmp_path):
    p = saved(from_dict(base()), tmp_path)
    text = p.read_text()
    assert text.endswith("}\n")
    assert not text.endswith("\n\n")
    assert text.startswith('{\n  "schema_version": 1,\n  "domain": "toy",\n  "about": null,')


def test_ONT_34_save_key_order_and_content(tmp_path):
    p = saved(from_dict(base()), tmp_path)
    d = json.loads(p.read_text())
    assert list(d) == ["schema_version", "domain", "about", "types", "subtypes", "tools", "items"]
    assert d == BASE_CANON


def test_ONT_35_reversed_top_keys_saved_in_fixed_order(tmp_path):
    d = base()
    rev = {k: d[k] for k in reversed(list(d))}
    p = saved(from_dict(rev), tmp_path)
    assert list(json.loads(p.read_text())) == ["schema_version", "domain", "about", "types", "subtypes", "tools", "items"]


def test_ONT_36_type_key_order(tmp_path):
    p = saved(from_dict(base()), tmp_path)
    assert list(json.loads(p.read_text())["types"][0]) == ["name", "id_field", "fields", "foreign_keys"]
    d = base()
    d["types"][0]["about"] = "ab"
    d["types"][0]["original"] = "Users"
    p2 = saved(from_dict(d), tmp_path, "O2.json")
    assert list(json.loads(p2.read_text())["types"][0]) == ["name", "id_field", "fields", "foreign_keys", "about", "original"]
    d = base()
    d["types"][1]["nested_in"] = {"type": "user", "path": "cards[]"}
    d["types"][1]["about"] = "ab"
    p3 = saved(from_dict(d), tmp_path, "O3.json")
    assert list(json.loads(p3.read_text())["types"][1]) == ["name", "id_field", "fields", "foreign_keys", "nested_in", "about"]


def test_ONT_37_save_twice_identical(tmp_path):
    o = from_dict(base())
    a = saved(o, tmp_path, "a.json")
    b = saved(o, tmp_path, "b.json")
    assert a.read_bytes() == b.read_bytes()


def test_ONT_38_tool_key_order(tmp_path):
    p = saved(from_dict(base()), tmp_path)
    assert list(json.loads(p.read_text())["tools"][1]) == [
        "name", "writes", "kind", "args", "effect", "target_type", "target_arg", "target_source"]
    d = base()
    d["tools"][1]["original"] = "changeBooking"
    p2 = saved(from_dict(d), tmp_path, "O2.json")
    assert list(json.loads(p2.read_text())["tools"][1]) == [
        "name", "writes", "kind", "original", "args", "effect", "target_type", "target_arg", "target_source"]
    d = base()
    d["tools"][1]["about"] = "ab"
    p3 = saved(from_dict(d), tmp_path, "O3.json")
    assert list(json.loads(p3.read_text())["tools"][1]) == [
        "name", "writes", "kind", "args", "effect", "target_type", "target_arg", "target_source", "about"]


def test_ONT_39_code_and_non_code_key_order(tmp_path):
    items = {i["name"]: i for i in json.loads(saved(from_dict(base()), tmp_path).read_text())["items"]}
    assert list(items["fare_goes_up"]) == ["name", "kind", "provenance", "sentences", "derived_from",
                                           "expr", "value_type", "broken", "broken_reason"]
    assert list(items["user_approved_fare_increase"]) == [
        "name", "kind", "provenance", "sentences", "derived_from", "question", "second", "quote_from",
        "key_args", "skip", "skip_value", "on_unclear", "broken", "broken_reason"]


def test_ONT_40_other_kinds_key_order(tmp_path):
    items = {i["name"]: i for i in json.loads(saved(from_dict(base()), tmp_path).read_text())["items"]}
    common = ["name", "kind", "provenance", "sentences", "derived_from"]
    assert list(items["booking__fare"]) == common + ["type", "path"]
    assert list(items["change_booking__new_fare"]) == common + ["tool", "path"]
    assert list(items["change_booking__target"]) == common + ["tool"]
    assert list(items["get_booking__booking_id_ok_call"]) == common + ["tool", "arg", "ok"]
    assert list(items["hours_between"]) == common + ["params", "docstring", "python"]


def test_ONT_41_owner_on_every_arg(tmp_path):
    d = json.loads(saved(from_dict(base()), tmp_path).read_text())
    for t in d["tools"]:
        for a in t["args"]:
            assert isinstance(a["owner"], bool)


def test_ONT_42_save_load_equal(tmp_path):
    o = from_dict(base())
    p = saved(o, tmp_path)
    assert load(p).to_dict() == o.to_dict()


def test_ONT_43_load_save_bytes(tmp_path):
    p = saved(from_dict(base()), tmp_path)
    p2 = saved(load(p), tmp_path, "p2.json")
    assert p2.read_bytes() == p.read_bytes()


def test_ONT_44_reversed_keys_everywhere():
    o = from_dict(reverse_keys(base()))
    assert o.to_dict() == BASE_CANON


def test_ONT_45_save_bad_name(tmp_path):
    d = base()
    d["items"][0]["name"] = "BAD NAME"
    p = saved(from_dict(d), tmp_path)
    assert p.exists()


def test_ONT_46_save_broken_code(tmp_path):
    d = base()
    d["items"].append(copy.deepcopy(BROKEN_CODE))
    p = saved(from_dict(d), tmp_path)
    items = {i["name"]: i for i in load(p).to_dict()["items"]}
    assert items["bad_code"]["broken"] is True


def test_ONT_47_save_missing_dir(tmp_path):
    with pytest.raises(OSError) as ei:
        save(from_dict(base()), tmp_path / "nodir" / "O.json")
    assert not isinstance(ei.value, OntologyFormatError)


# ---------------- validate ----------------

def test_ONT_48_validate_base_clean():
    assert V(base()) == []


def test_ONT_49_validate_never_raises_on_hand_built():
    o = from_dict(base())
    t = dataclasses.replace(o.types[0], fields=None, name=5)
    o2 = dataclasses.replace(o, types=[t] + o.types[1:])
    r = validate(o2, content_check=None)
    assert isinstance(r, list)
    assert all(isinstance(p, OProblem) for p in r)


def test_ONT_50_problems_are_oproblems():
    d = base()
    d["types"][0]["name"] = "User"
    r = V(d)
    assert r
    for p in r:
        assert isinstance(p, OProblem)
        assert isinstance(p.code, str)
        assert isinstance(p.text, str) and p.text


def test_ONT_51_validate_dict_base():
    assert validate_dict(base(), content_check=None) == []


def test_ONT_52_validate_dict_shape_problems():
    d = base()
    d["zzz"] = 1
    e = fmt_err(copy.deepcopy(d))
    r = validate_dict(d, content_check=None)
    assert r
    for p in r:
        assert p.record is None
        assert p.field is None
        assert p.code == "shape"
    assert [p.text for p in r] == list(e.problems)


def test_ONT_53_validate_dict_meaning_problem():
    d = base()
    d["types"][0]["name"] = "User"
    r = validate_dict(d, content_check=None)
    assert any(p.code == "name" for p in r)
    assert all(p.code != "shape" for p in r)


def test_ONT_54_validate_dict_empty():
    r = validate_dict({}, content_check=None)
    assert r
    assert all(p.code == "shape" for p in r)


def test_ONT_55_unused_items_not_a_problem():
    assert V(base()) == []
    assert len(from_dict(base()).items) == 10
