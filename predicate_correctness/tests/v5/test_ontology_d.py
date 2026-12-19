"""ontology, slice d: ONT-174..236 (tools, respond, lookups, effects, subtypes, sentences)."""
from __future__ import annotations

import copy

from v5.ontology import from_dict, validate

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


def V(d):
    return validate(from_dict(d), content_check=None)


def codes(ps):
    return {p.code for p in ps}


def has(ps, code):
    return code in codes(ps)


def base():
    return copy.deepcopy(BASE_IN)


def tool(d, name):
    return next(t for t in d["tools"] if t["name"] == name)


def item(d, name):
    return next(i for i in d["items"] if i["name"] == name)


def sub(d, name):
    return next(s for s in d["subtypes"] if s["name"] == name)


def drop_item(d, name):
    d["items"] = [i for i in d["items"] if i["name"] != name]


def all_null(t):
    for k in ("effect", "target_type", "target_arg", "target_source"):
        t[k] = None


# ---- B38 respond ----

def test_ONT_174_respond_arg_type():
    d = base(); tool(d, "respond")["args"][0]["value_type"] = "integer"
    assert has(V(d), "tool")


def test_ONT_175_respond_arg_path():
    d = base(); tool(d, "respond")["args"][0]["path"] = "message"
    assert has(V(d), "tool")


def test_ONT_176_respond_extra_arg():
    d = base(); tool(d, "respond")["args"].append({"path": "x", "value_type": "string", "owner": False})
    assert has(V(d), "tool")


def test_ONT_177_no_respond_tool():
    d = base(); d["tools"] = [t for t in d["tools"] if t["name"] != "respond"]
    assert V(d) == []


# ---- B39 tool_by_real ----

def test_ONT_178_tool_by_real_original():
    d = base(); tool(d, "get_booking")["original"] = "getBooking"
    t = from_dict(d).tool_by_real("getBooking")
    assert t is not None and t.name == "get_booking"


def test_ONT_179_tool_by_real_name():
    t = from_dict(base()).tool_by_real("open_booking")
    assert t is not None and t.name == "open_booking"


def test_ONT_180_tool_by_real_safe_name_when_original_set():
    d = base(); tool(d, "get_booking")["original"] = "getBooking"
    assert from_dict(d).tool_by_real("get_booking") is None


def test_ONT_181_tool_by_real_miss():
    assert from_dict(base()).tool_by_real("nothing") is None


def test_ONT_182_tool_fields():
    t = from_dict(base()).tool_by_real("change_booking")
    assert t.name == "change_booking"
    assert t.kind == "write"
    assert t.effect == "update"
    assert t.target_type == "booking"
    assert t.target_arg == "booking_id"
    assert t.args[0].path == "booking_id"
    assert t.args[0].refers_to == "booking"
    assert t.args[0].owner is False


# ---- B40 tool() ----

def test_ONT_183_tool_ignores_original():
    d = base(); tool(d, "get_booking")["original"] = "getBooking"
    o = from_dict(d)
    assert o.tool("getBooking") is None
    t = o.tool("get_booking")
    assert t is not None and t.name == "get_booking"


def test_ONT_184_tool_respond_and_missing():
    o = from_dict(base())
    t = o.tool("respond")
    assert t is not None and t.kind == "respond"
    assert o.tool("missing") is None


# ---- B67 unknown_effect_tools ----

def test_ONT_185_unknown_effect_none():
    assert from_dict(base()).unknown_effect_tools() == []


def test_ONT_186_unknown_effect_real_names():
    d = base()
    all_null(tool(d, "open_booking"))
    all_null(tool(d, "change_booking"))
    tool(d, "change_booking")["original"] = "changeBooking"
    drop_item(d, "change_booking__target")
    assert from_dict(d).unknown_effect_tools() == ["changeBooking", "open_booking"]


def test_ONT_187_unknown_effect_read_tool_not_listed():
    d = base()
    all_null(tool(d, "open_booking"))
    drop_item(d, "change_booking__target")
    assert from_dict(d).unknown_effect_tools() == ["open_booking"]


# ---- B41 args ----

def test_ONT_188_owner_default_false():
    d = base()
    for t in d["tools"]:
        for a in t["args"]:
            del a["owner"]
    o = from_dict(d)
    assert all(a.owner is False for t in o.tools for a in t.args)
    assert any(t.args for t in o.tools)


def test_ONT_189_arg_enum_refers_to():
    d = base()
    tool(d, "get_booking")["args"][0].update({"enum": ["a", "b"], "refers_to": "booking"})
    a = from_dict(d).tool("get_booking").args[0]
    assert a.enum == ["a", "b"]
    assert a.refers_to == "booking"


# ---- B42 ----

def test_ONT_190_duplicate_arg_path():
    d = base(); tool(d, "change_booking")["args"].append({"path": "new_fare", "value_type": "number", "owner": False})
    ps = V(d)
    assert ps and codes(ps) == {"tool"}


def test_ONT_191_bad_arg_path():
    d = base(); tool(d, "change_booking")["args"][1]["path"] = "a..b"
    assert has(V(d), "tool")


def test_ONT_192_refers_to_unknown_type():
    d = base(); tool(d, "get_booking")["args"][0]["refers_to"] = "nobody"
    assert has(V(d), "tool")


def test_ONT_193_owner_without_refers_to():
    d = base(); tool(d, "change_booking")["args"][1]["owner"] = True
    assert has(V(d), "tool")


def test_ONT_194_two_owner_args():
    d = base()
    a = tool(d, "open_booking")["args"][1]
    a["refers_to"] = "booking"; a["owner"] = True
    assert has(V(d), "tool")


def test_ONT_195_owner_one_per_tool():
    d = base(); tool(d, "change_booking")["args"][0]["owner"] = True
    assert V(d) == []


# ---- B43 ----

def test_ONT_196_read_tool_with_effect():
    d = base(); tool(d, "get_booking")["effect"] = "update"
    assert has(V(d), "tool")


def test_ONT_197_respond_with_target_type():
    d = base(); tool(d, "respond")["target_type"] = "booking"
    assert has(V(d), "tool")


def test_ONT_198_read_and_respond_omit_effect_keys():
    td = from_dict(base()).to_dict()["tools"]
    for t in (td[0], td[3]):
        for k in ("effect", "target_type", "target_arg", "target_source"):
            assert k not in t
    assert td[0]["args"][0]["refers_to"] == "booking"
    assert td[0]["args"][0]["path"] == "booking_id"


# ---- B44 ----

def test_ONT_200_effect_delete():
    d = base(); tool(d, "change_booking")["effect"] = "delete"
    assert has(V(d), "tool")


def test_ONT_201_target_type_unknown():
    d = base(); tool(d, "change_booking")["target_type"] = "nobody"
    assert has(V(d), "tool")


def test_ONT_202_all_null_change_booking():
    d = base()
    all_null(tool(d, "change_booking"))
    drop_item(d, "change_booking__target")
    o = from_dict(d)
    assert validate(o, content_check=None) == []
    t = o.to_dict()["tools"][1]
    for k in ("effect", "target_type", "target_arg", "target_source"):
        assert k in t and t[k] is None


def test_ONT_203_all_null_open_booking():
    d = base(); all_null(tool(d, "open_booking"))
    assert V(d) == []


def test_ONT_204_effect_null_only():
    d = base(); tool(d, "change_booking")["effect"] = None
    assert has(V(d), "tool")


def test_ONT_205_target_type_null_only():
    d = base(); tool(d, "change_booking")["target_type"] = None
    assert has(V(d), "tool")


def test_ONT_206_create_target_type_null():
    d = base(); tool(d, "open_booking")["target_type"] = None
    assert has(V(d), "tool")


# ---- B45 ----

def test_ONT_207_target_arg_ghost():
    d = base(); tool(d, "change_booking")["target_arg"] = "ghost"
    assert has(V(d), "tool")


def test_ONT_208_target_arg_no_refers_to():
    d = base(); tool(d, "change_booking")["target_arg"] = "new_fare"
    assert has(V(d), "tool")


def test_ONT_209_target_type_mismatch():
    d = base(); tool(d, "change_booking")["target_type"] = "user"
    assert has(V(d), "tool")


def test_ONT_210_update_target_source_null():
    d = base(); tool(d, "change_booking")["target_source"] = None
    assert has(V(d), "tool")


def test_ONT_211_target_source_guess():
    d = base(); tool(d, "change_booking")["target_source"] = "guess"
    assert has(V(d), "tool")


def test_ONT_212_target_source_tagged():
    d = base(); tool(d, "change_booking")["target_source"] = "tagged"
    assert V(d) == []


def test_ONT_213_update_target_arg_null():
    d = base(); tool(d, "change_booking")["target_arg"] = None
    assert has(V(d), "tool")


# ---- B46 ----

def test_ONT_214_create_with_target_arg():
    d = base(); tool(d, "open_booking")["target_arg"] = "user_id"
    assert has(V(d), "tool")


def test_ONT_215_create_with_target_source():
    d = base(); tool(d, "open_booking")["target_source"] = "tagged"
    assert has(V(d), "tool")


# ---- B47 actions ----

def test_ONT_217_actions_order():
    assert [t.name for t in from_dict(base()).actions()] == ["get_booking", "change_booking", "open_booking", "respond"]


def test_ONT_218_actions_respond_first():
    d = base()
    r = tool(d, "respond")
    d["tools"] = [r] + [t for t in d["tools"] if t is not r]
    assert [t.name for t in from_dict(d).actions()] == ["respond", "get_booking", "change_booking", "open_booking"]


def test_ONT_219_actions_empty():
    d = base(); d["tools"] = []
    assert from_dict(d).actions() == []


# ---- B48 ----

def test_ONT_220_subtype_parent_unknown():
    d = base(); sub(d, "vip_member")["parent"] = "nobody"
    ps = V(d)
    assert ps and codes(ps) == {"reference"}


def test_ONT_221_subtype_of_subtype():
    d = base()
    d["subtypes"].append({"name": "gold_member", "parent": "vip_member",
                          "test": {"expr": "user__membership == 'vip'"},
                          "provenance": "added", "sentences": ["S6"]})
    assert V(d) == []


def test_ONT_222_subtype_parent_is_item():
    d = base(); sub(d, "vip_member")["parent"] = "user__membership"
    assert has(V(d), "reference")


# ---- B49 ----

def test_ONT_223_test_expr_and_item():
    d = base(); sub(d, "vip_member")["test"] = {"expr": "x", "item": "user_approved_fare_increase"}
    ps = V(d)
    assert ps and codes(ps) == {"item"}


def test_ONT_224_test_empty():
    d = base(); sub(d, "vip_member")["test"] = {}
    assert has(V(d), "item")


def test_ONT_225_test_item_non_code():
    d = base(); sub(d, "vip_member")["test"] = {"item": "user_approved_fare_increase"}
    o = from_dict(d)
    assert validate(o, content_check=None) == []
    assert o.to_dict()["subtypes"][0]["test"] == {"item": "user_approved_fare_increase"}


def test_ONT_226_test_item_is_code_item():
    d = base(); sub(d, "vip_member")["test"] = {"item": "fare_goes_up"}
    assert has(V(d), "item")


def test_ONT_227_test_item_ghost():
    d = base(); sub(d, "vip_member")["test"] = {"item": "ghost"}
    assert has(V(d), "item")


def test_ONT_228_test_expr_unchecked_without_content_check():
    d = base(); sub(d, "vip_member")["test"] = {"expr": "len(x) > 0"}
    assert V(d) == []


# ---- B50 ----

def test_ONT_229_code_item_no_sentences():
    d = base(); item(d, "fare_goes_up")["sentences"] = []
    ps = V(d)
    assert ps and codes(ps) == {"item"}


def test_ONT_230_added_subtype_no_sentences():
    d = base(); sub(d, "vip_member")["sentences"] = []
    assert has(V(d), "item")


def test_ONT_231_helper_no_sentences():
    d = base(); item(d, "hours_between")["sentences"] = []
    assert has(V(d), "item")


def test_ONT_232_sentence_lower_case():
    d = base(); item(d, "fare_goes_up")["sentences"] = ["s3"]
    assert has(V(d), "item")


def test_ONT_233_sentence_bad_ids():
    for bad in ("S", "3", "S3x"):
        d = base(); item(d, "fare_goes_up")["sentences"] = [bad]
        assert has(V(d), "item"), bad


def test_ONT_234_sentences_two_ids():
    d = base(); item(d, "fare_goes_up")["sentences"] = ["S3", "S12"]
    assert V(d) == []


def test_ONT_235_layer0_subtype_no_sentences():
    d = base(); s = sub(d, "vip_member"); s["provenance"] = "layer0"; s["sentences"] = []
    assert V(d) == []


def test_ONT_236_layer0_subtype_with_sentences():
    d = base(); s = sub(d, "vip_member"); s["provenance"] = "layer0"; s["sentences"] = ["S2"]
    assert has(V(d), "item")
