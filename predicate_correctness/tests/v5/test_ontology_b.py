"""ontology, slice b: ONT-56..110 (names in validate, is_name, safe_name, tool_names)."""
from __future__ import annotations

import copy
import json
import re

import pytest

from v5.ontology import (O, OProblem, OntologyFormatError, from_dict, load, save,  # noqa: F401
                         validate, validate_dict, wording_warnings)
from v5.ontology import names
from v5.ontology.names import (RESERVED, is_name, item_name, safe_name, singular,  # noqa: F401
                               tool_names, type_name)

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


def base():
    return copy.deepcopy(BASE_IN)


def V(d):
    return validate(from_dict(d), content_check=None)


def codes(ps):
    return [p.code for p in ps]


def rename_item(d, old, new):
    for it in d["items"]:
        if it["name"] == old:
            it["name"] = new
            return d
    raise AssertionError(old)


# ---- ONT-56 .. 75: validate names ----

def test_ONT_56_unused_item_kept(tmp_path):
    d = base()
    d["items"].append({"name": "user__user_id", "kind": "db_field", "provenance": "layer0",
                       "sentences": [], "derived_from": [], "type": "user", "path": "user_id"})
    assert V(d) == []
    p = tmp_path / "O.json"
    save(from_dict(d), p)
    saved = json.loads(p.read_text())
    assert "user__user_id" in [i["name"] for i in saved["items"]]


def test_ONT_57_type_upper_case():
    d = base()
    d["types"][0]["name"] = "User"
    ps = V(d)
    assert any(p.code == "name" and p.record == "User" for p in ps)


def test_ONT_58_item_upper_case():
    d = rename_item(base(), "booking__fare", "Booking__fare")
    assert any(p.code == "name" and p.record == "Booking__fare" for p in V(d))


def test_ONT_59_subtype_hyphen():
    d = base()
    d["subtypes"][0]["name"] = "vip-member"
    assert "name" in codes(V(d))


def test_ONT_60_item_leading_underscore():
    d = rename_item(base(), "booking__fare", "_fare")
    assert "name" in codes(V(d))


def test_ONT_61_item_leading_digit():
    d = rename_item(base(), "booking__fare", "1fare")
    assert "name" in codes(V(d))


def test_ONT_62_item_digit_inside_ok():
    d = rename_item(base(), "booking__fare", "fare2")
    assert "name" not in codes(V(d))


def test_ONT_63_reserved_args():
    d = rename_item(base(), "booked_long_ago", "args")
    assert any(p.code == "name" and p.record == "args" for p in V(d))


def test_ONT_64_subtype_reserved_date():
    d = base()
    d["subtypes"][0]["name"] = "date"
    assert "name" in codes(V(d))


def test_ONT_65_keyword_class():
    d = rename_item(base(), "booked_long_ago", "class")
    assert "name" in codes(V(d))


def test_ONT_66_each_reserved_word_item():
    words = "today db db_all shown shown_all events date len sum any all item get self this".split()
    assert len(words) == 15
    for w in words:
        d = rename_item(base(), "booked_long_ago", w)
        assert "name" in codes(V(d)), w


def test_ONT_67_upper_reserved_words():
    for w in ("AND", "OR", "NOT"):
        d = rename_item(base(), "booked_long_ago", w)
        assert "name" in codes(V(d)), w


def test_ONT_68_none_true_lower_case_ok():
    for w in ("none", "true"):
        d = rename_item(base(), "booked_long_ago", w)
        assert "name" not in codes(V(d)), w


def test_ONT_69_type_same_as_code_item():
    d = base()
    d["types"][0]["name"] = "fare_goes_up"
    ps = [p for p in V(d) if p.code == "namespace"]
    assert ps
    assert any("type" in p.text and "code" in p.text for p in ps)


def test_ONT_70_two_items_same_name():
    d = base()
    d["items"].append(copy.deepcopy(next(i for i in d["items"] if i["name"] == "booking__fare")))
    assert "namespace" in codes(V(d))


def test_ONT_71_subtype_same_as_type():
    d = base()
    d["subtypes"][0]["name"] = "user"
    assert "namespace" in codes(V(d))


def test_ONT_72_two_tools_same_name():
    d = base()
    d["tools"].append(copy.deepcopy(d["tools"][0]))
    assert "namespace" in codes(V(d))


def test_ONT_73_tool_upper_case():
    d = base()
    d["tools"][0]["name"] = "GetBooking"
    assert "namespace" in codes(V(d))


def test_ONT_74_tool_name_equals_other_original():
    d = base()
    d["tools"][0]["original"] = "x"
    d["tools"][2]["name"] = "x"
    assert "namespace" in codes(V(d))


def test_ONT_75_tools_not_in_item_namespace():
    d = base()
    d["tools"].append({"name": "booking", "writes": False, "kind": "read", "args": []})
    d["tools"].append({"name": "fare_goes_up", "writes": False, "kind": "read", "args": []})
    assert V(d) == []


# ---- ONT-76 .. 80: names.is_name, RESERVED, paths ----

def test_ONT_76_is_name_true():
    for s in ("fare", "a1_b", "x"):
        assert is_name(s) is True, s


def test_ONT_77_is_name_false():
    for s in ("", "Fare", "1a", "_a", "a-b", "a b", "é"):
        assert is_name(s) is False, s


def test_ONT_78_is_name_reserved_false():
    for s in list(RESERVED) + ["class", "if", "None", "AND"]:
        assert is_name(s) is False, s


def test_ONT_79_reserved_set():
    assert isinstance(RESERVED, frozenset)
    need = ("args today db db_all shown shown_all events date len sum any all item get self this "
            "AND OR NOT class def import hours_since").split()  # ar_rulings_part4 R1
    for w in need:
        assert w in RESERVED, w


def test_ONT_80_paths_unchanged_on_save(tmp_path):
    d = base()
    d["types"][1]["fields"].append({"path": "dueDate", "value_type": "string"})
    d["types"][0]["fields"].append({"path": "cards[].CardId", "value_type": "string"})
    d["tools"][1]["args"].append({"path": "newFare", "value_type": "number", "owner": False})
    p = tmp_path / "O.json"
    save(from_dict(d), p)
    saved = json.loads(p.read_text())
    assert "dueDate" in [f["path"] for f in saved["types"][1]["fields"]]
    assert "cards[].CardId" in [f["path"] for f in saved["types"][0]["fields"]]
    assert "newFare" in [a["path"] for a in saved["tools"][1]["args"]]


# ---- ONT-81 .. 94: safe_name ----

def test_ONT_81_camel():
    assert safe_name("getUserDetails") == "get_user_details"


def test_ONT_82_punctuation():
    assert safe_name("get-user.details") == "get_user_details"


def test_ONT_83_already_safe():
    assert safe_name("already_safe") == "already_safe"


def test_ONT_84_leading_digit():
    assert safe_name("9lives") == "n_9lives"


def test_ONT_85_leading_underscore():
    assert safe_name("_x") == "n__x"


def test_ONT_86_upper():
    assert safe_name("UPPER") == "upper"


def test_ONT_87_space():
    assert safe_name("User Name") == "user_name"


def test_ONT_88_due_date():
    assert safe_name("dueDate") == "due_date"


def test_ONT_89_non_ascii():
    assert re.fullmatch(r"[a-z0-9_]+", safe_name("café"))


def test_ONT_90_url_inside():
    assert safe_name("getURLNow") == "get_url_now"


def test_ONT_91_html_parser():
    assert safe_name("HTMLParser") == "html_parser"


def test_ONT_92_user_id():
    assert safe_name("userID") == "user_id"


def test_ONT_93_digit_then_upper():
    assert safe_name("item2Name") == "item2_name"


def test_ONT_94_all_upper():
    assert safe_name("URL") == "url"


# ---- ONT-95 .. 110: tool_names ----

def test_ONT_95_basic_order():
    r = tool_names(["getUserDetails", "searchFlights"])
    assert r == {"getUserDetails": "get_user_details", "searchFlights": "search_flights"}
    assert list(r) == ["getUserDetails", "searchFlights"]


def test_ONT_96_empty():
    assert tool_names([]) == {}


def test_ONT_97_schema_order_kept():
    assert list(tool_names(["z_last", "a_first"])) == ["z_last", "a_first"]


def test_ONT_98_single():
    assert tool_names(["a"]) == {"a": "a"}


def test_ONT_99_safe_not_other_real():
    assert tool_names(["get-user", "get_user"]) == {"get-user": "get_user_2", "get_user": "get_user"}


def test_ONT_100_case_clash():
    r = tool_names(["Foo", "foo"])
    assert r["foo"] == "foo"
    assert r["Foo"] != "foo"
    assert r["Foo"] == "foo_2"


def test_ONT_101_real_names_reserved_first():
    reals = ["searchX", "search_x_2", "search-x"]
    r = tool_names(reals)
    assert len(set(r.values())) == 3
    assert r["search_x_2"] == "search_x_2"
    for real, safe in r.items():
        assert safe not in [x for x in reals if x != real]


def test_ONT_102_keyword():
    assert tool_names(["class"]) == {"class": "class_tool"}


def test_ONT_103_reserved_words():
    assert tool_names(["args", "db", "len"]) == {"args": "args_tool", "db": "db_tool", "len": "len_tool"}


def test_ONT_104_respond():
    assert tool_names(["respond"]) == {"respond": "respond_tool"}


def test_ONT_105_respond_upper():
    assert tool_names(["Respond"]) == {"Respond": "respond_tool"}


def test_ONT_106_AND():
    assert tool_names(["AND"]) == {"AND": "and_tool"}


def test_ONT_107_class_and_class_tool():
    r = tool_names(["class", "class_tool"])
    assert r["class"] == "class_tool_2"
    assert r["class_tool"] == "class_tool"


def test_ONT_108_clash_second_gets_2():
    assert tool_names(["get-user", "get.user"]) == {"get-user": "get_user", "get.user": "get_user_2"}


def test_ONT_109_three_way_clash():
    r = tool_names(["a-b", "a.b", "a b"])
    assert list(r.values()) == ["a_b", "a_b_2", "a_b_3"]


def test_ONT_110_keyword_clash():
    assert tool_names(["pass", "Pass"]) == {"pass": "pass_tool", "Pass": "pass_tool_2"}
