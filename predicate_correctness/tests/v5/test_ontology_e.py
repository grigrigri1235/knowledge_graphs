import copy
import pytest
from v5.ontology import (O, OProblem, OntologyFormatError, from_dict, load, save,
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


def NOOP_CC(o):
    return []


class _Spy:
    def __init__(self):
        self.got = []

    def __call__(self, o):
        self.got.append(o)
        return [OProblem(None, None, "derived_from", "cc problem")]


def B():
    return copy.deepcopy(BASE_IN)


def item(d, name):
    return next(i for i in d["items"] if i["name"] == name)


def V(d):
    return validate(from_dict(d), content_check=None)


def codes(ps):
    return {p.code for p in ps}


def only(d, code):
    ps = V(d)
    assert ps
    assert codes(ps) == {code}


def has(d, code):
    assert code in codes(V(d))


def test_ONT_237_derived_from_ghost():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = ["ghost"]
    only(d, "item")


def test_ONT_238_derived_from_self():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = ["fare_goes_up"]
    has(d, "item")


def test_ONT_239_derived_from_repeat():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = ["booking__fare", "booking__fare"]
    has(d, "item")


def test_ONT_240_helper_has_derived_from():
    d = B()
    item(d, "hours_between")["derived_from"] = ["booking__fare"]
    has(d, "item")


def test_ONT_241_derived_from_names_helper():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = ["change_booking__new_fare", "booking__fare", "hours_between"]
    has(d, "item")


def test_ONT_242_layer0_with_sentences():
    d = B()
    item(d, "booking__fare")["sentences"] = ["S1"]
    has(d, "item")


def test_ONT_243_layer0_with_derived_from():
    d = B()
    item(d, "booking__fare")["derived_from"] = ["user__membership"]
    has(d, "item")


def test_ONT_244_derived_from_subtype_name_ok():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = ["vip_member"]
    assert V(d) == []


def test_ONT_245_db_field_added():
    d = B()
    item(d, "booking__fare")["provenance"] = "added"
    has(d, "item")


def test_ONT_246_code_layer0():
    d = B()
    item(d, "fare_goes_up")["provenance"] = "layer0"
    has(d, "item")


def test_ONT_247_helper_layer0():
    d = B()
    item(d, "hours_between")["provenance"] = "layer0"
    has(d, "item")


def test_ONT_248_target_and_log_event_added():
    d = B()
    item(d, "change_booking__target")["provenance"] = "added"
    item(d, "get_booking__booking_id_ok_call")["provenance"] = "added"
    ps = [p for p in V(d) if p.code == "item"]
    assert len(ps) >= 2


def test_ONT_249_db_field_bad_type():
    d = B()
    item(d, "booking__fare")["type"] = "nobody"
    only(d, "reference")


def test_ONT_250_db_field_bad_path():
    d = B()
    item(d, "booking__fare")["path"] = "nope"
    has(d, "reference")


def test_ONT_251_call_arg_bad_tool():
    d = B()
    item(d, "change_booking__new_fare")["tool"] = "ghost"
    has(d, "reference")


def test_ONT_252_call_arg_bad_path():
    d = B()
    item(d, "change_booking__new_fare")["path"] = "nope"
    has(d, "reference")


def test_ONT_253_call_arg_any_action():
    d = B()
    for nm, tool, path in (("get_booking__booking_id", "get_booking", "booking_id"),
                           ("respond__text", "respond", "text")):
        d["items"].append({"name": nm, "kind": "call_arg", "provenance": "layer0", "sentences": [],
                           "derived_from": [], "tool": tool, "path": path})
    assert V(d) == []


def test_ONT_254_target_id_read_tool():
    d = B()
    item(d, "change_booking__target")["tool"] = "get_booking"
    has(d, "reference")


def test_ONT_255_target_id_create_tool():
    d = B()
    item(d, "change_booking__target")["tool"] = "open_booking"
    has(d, "reference")


def test_ONT_256_target_id_all_null_effect():
    d = B()
    t = next(t for t in d["tools"] if t["name"] == "change_booking")
    for k in ("effect", "target_type", "target_arg", "target_source"):
        t[k] = None
    has(d, "reference")


def test_ONT_257_log_event_bad_tool():
    d = B()
    item(d, "get_booking__booking_id_ok_call")["tool"] = "ghost"
    has(d, "reference")


def test_ONT_258_log_event_arg_none():
    d = B()
    item(d, "get_booking__booking_id_ok_call")["arg"] = None
    assert V(d) == []


def test_ONT_259_log_event_bad_arg():
    d = B()
    item(d, "get_booking__booking_id_ok_call")["arg"] = "nope"
    has(d, "reference")


@pytest.mark.parametrize("ok", [False, None])
def test_ONT_260_log_event_ok_values(ok):
    d = B()
    item(d, "get_booking__booking_id_ok_call")["ok"] = ok
    assert V(d) == []


def test_ONT_261_log_event_ok_text():
    d = B()
    item(d, "get_booking__booking_id_ok_call")["ok"] = "yes"
    has(d, "reference")


def test_ONT_262_log_event_respond():
    d = B()
    d["items"].append({"name": "respond__ok_call", "kind": "log_event", "provenance": "layer0",
                       "sentences": [], "derived_from": [], "tool": "respond", "arg": None, "ok": True})
    assert V(d) == []


def test_ONT_263_question_empty():
    d = B()
    item(d, "user_approved_fare_increase")["question"] = ""
    only(d, "item")


def test_ONT_264_second_empty():
    d = B()
    item(d, "user_approved_fare_increase")["second"] = ""
    has(d, "item")


def test_ONT_265_quote_from_bad():
    d = B()
    item(d, "user_approved_fare_increase")["quote_from"] = "me"
    has(d, "item")


@pytest.mark.parametrize("qf", ["user", "agent", "either"])
def test_ONT_266_quote_from_ok(qf):
    d = B()
    item(d, "user_approved_fare_increase")["quote_from"] = qf
    assert V(d) == []


def test_ONT_267_key_args_empty():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = []
    assert V(d) == []


def test_ONT_268_key_args_two_one_action():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = ["change_booking__new_fare", "change_booking__target"]
    assert V(d) == []


def test_ONT_269_key_args_three():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = [
        "change_booking__booking_id", "change_booking__new_fare", "change_booking__target"]
    has(d, "item")


def test_ONT_270_key_args_repeat():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = ["change_booking__new_fare", "change_booking__new_fare"]
    has(d, "item")


def test_ONT_271_key_args_code_item():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = ["fare_goes_up"]
    has(d, "item")


def test_ONT_272_key_args_db_field_item():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = ["booking__fare"]
    has(d, "item")


def test_ONT_273_key_args_ghost():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = ["ghost"]
    has(d, "item")


def test_ONT_274_key_args_log_event():
    d = B()
    item(d, "user_approved_fare_increase")["key_args"] = [
        "change_booking__new_fare", "get_booking__booking_id_ok_call"]
    has(d, "item")


def test_ONT_275_key_args_two_actions():
    d = B()
    d["items"].append({"name": "get_booking__booking_id", "kind": "call_arg", "provenance": "layer0",
                       "sentences": [], "derived_from": [], "tool": "get_booking", "path": "booking_id"})
    item(d, "user_approved_fare_increase")["key_args"] = ["change_booking__new_fare", "get_booking__booking_id"]
    has(d, "item")


def test_ONT_276_on_unclear_bad():
    d = B()
    item(d, "user_approved_fare_increase")["on_unclear"] = "maybe"
    has(d, "item")


def test_ONT_277_on_unclear_allow():
    d = B()
    item(d, "user_approved_fare_increase")["on_unclear"] = "allow"
    assert V(d) == []


def test_ONT_278_on_unclear_missing():
    d = B()
    del item(d, "user_approved_fare_increase")["on_unclear"]
    o = from_dict(d)
    assert validate(o, content_check=None) == []


def test_ONT_279_skip_set_value_null():
    d = B()
    i = item(d, "user_approved_fare_increase")
    i["skip"] = "not fare_goes_up"
    i["skip_value"] = None
    has(d, "item")


def test_ONT_280_skip_value_text():
    d = B()
    i = item(d, "user_approved_fare_increase")
    i["skip"] = "not fare_goes_up"
    i["skip_value"] = "yes"
    has(d, "item")


def test_ONT_281_cleared_skip_survives_save(tmp_path):
    d = B()
    i = item(d, "user_approved_fare_increase")
    i["skip"] = None
    i["skip_value"] = True
    o = from_dict(d)
    assert validate(o, content_check=None) == []
    p = tmp_path / "O.json"
    save(o, p)
    o2 = load(p)
    assert o2.item("user_approved_fare_increase").skip_value is True


def test_ONT_282_skip_both_null():
    d = B()
    i = item(d, "user_approved_fare_increase")
    i["skip"] = None
    i["skip_value"] = None
    assert V(d) == []


def test_ONT_283_cleared_skip_value_text():
    d = B()
    i = item(d, "user_approved_fare_increase")
    i["skip"] = None
    i["skip_value"] = "yes"
    has(d, "item")


def test_ONT_284_code_value_type_bad():
    d = B()
    item(d, "fare_goes_up")["value_type"] = "date"
    only(d, "item")


@pytest.mark.parametrize("vt", ["boolean", "string", "any"])
def test_ONT_285_code_value_type_ok(vt):
    d = B()
    item(d, "fare_goes_up")["value_type"] = vt
    assert V(d) == []


def test_ONT_286_derived_from_not_checked_without_cc():
    d = B()
    item(d, "fare_goes_up")["derived_from"] = []
    assert validate(from_dict(d), content_check=None) == []


def test_ONT_287_helper_python_garbage_not_checked():
    d = B()
    item(d, "hours_between")["python"] = "def ((( garbage"
    assert validate(from_dict(d), content_check=None) == []


def test_ONT_288_spy_cc_gets_o():
    spy = _Spy()
    o = from_dict(B())
    r = validate(o, content_check=spy)
    assert r == [OProblem(None, None, "derived_from", "cc problem")]
    assert len(spy.got) == 1 and spy.got[0] is o


def test_ONT_289_structure_problem_before_cc():
    d = B()
    d["types"][0]["name"] = "User"
    spy = _Spy()
    r = validate(from_dict(d), content_check=spy)
    assert len(r) >= 2
    assert r[0].code != "derived_from" or r[0].text != "cc problem"
    assert r[-1] == OProblem(None, None, "derived_from", "cc problem")
    assert any(p.code == "name" for p in r[:-1])


def test_ONT_290_cc_problem_for_broken_unfiltered():
    d = B()
    d["items"].append(copy.deepcopy(BROKEN_CODE))
    prob = OProblem("bad_code", "expr", "derived_from", "cc problem")
    r = validate(from_dict(d), content_check=lambda o: [prob])
    assert prob in r


def test_ONT_291_noop_cc():
    assert validate(from_dict(B()), content_check=NOOP_CC) == []


def test_ONT_292_no_default_cc():
    with pytest.raises(TypeError):
        validate(from_dict(B()))


def test_ONT_293_validate_dict_spy():
    r = validate_dict(B(), content_check=_Spy())
    assert r == [OProblem(None, None, "derived_from", "cc problem")]


def _sub(name, parent):
    return {"name": name, "parent": parent, "test": {"expr": "True"}, "provenance": "added", "sentences": ["S1"]}


def test_ONT_294_subtype_cycle():
    d = B()
    d["subtypes"] += [_sub("a_sub", "b_sub"), _sub("b_sub", "a_sub")]
    only(d, "cycle")


def test_ONT_295_subtype_self_parent():
    d = B()
    d["subtypes"][0]["parent"] = "vip_member"
    has(d, "cycle")


def test_ONT_296_code_items_cycle():
    d = B()
    for n, o in (("c1", "c2"), ("c2", "c1")):
        d["items"].append({"name": n, "kind": "code", "provenance": "added", "sentences": ["S1"],
                           "derived_from": [o], "expr": "True", "value_type": "boolean"})
    ps = [p for p in V(d) if p.code == "cycle"]
    assert ps
    assert any("c1" in p.text and "c2" in p.text for p in ps)
