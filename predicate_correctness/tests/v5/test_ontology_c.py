"""Ontology cases ONT-111..173 (singular, type_name, item_name, types, tools). Contract: ontology.md."""
import copy
import json

import pytest

from v5.ontology import from_dict, load, save, validate
from v5.ontology import names
from v5.ontology.names import item_name, singular, type_name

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


def codes(d):
    return {p.code for p in V(d)}


def only(d, code):
    """problem(code): at least one problem with that code, and no other code."""
    probs = V(d)
    assert probs, "expected a problem"
    assert {p.code for p in probs} == {code}
    return probs


def seat_base(**nested):
    d = base()
    d["types"].append({"name": "seat", "id_field": "seat_id",
                       "fields": [{"path": "seat_id", "value_type": "string"}],
                       "foreign_keys": {},
                       "nested_in": {"type": "booking", "path": "seats", **nested}})
    return d


# ---- singular ----
def test_ONT_111_singular_ies():
    assert singular("categories") == "category"


def test_ONT_112_singular_sses():
    assert singular("classes") == "class"


def test_ONT_113_singular_xes_ches_shes():
    assert singular("boxes") == "box"
    assert singular("churches") == "church"
    assert singular("dishes") == "dish"


def test_ONT_114_singular_ss_us_is_unchanged():
    for w in ["status", "analysis", "class", "bus"]:
        assert singular(w) == w


def test_ONT_115_singular_plain_s():
    assert singular("bookings") == "booking"
    assert singular("cards") == "card"
    assert singular("users") == "user"


def test_ONT_116_singular_no_match_unchanged():
    for w in ["user", "data", "staff"]:
        assert singular(w) == w


# ---- type_name ----
def test_ONT_117_type_name_plural_upper():
    assert type_name("Bookings", set()) == "booking"


def test_ONT_118_type_name_camel():
    assert type_name("cardHolders", set()) == "card_holder"


def test_ONT_119_type_name_digit_start():
    assert type_name("2fas", set()) == "n_2fa"


def test_ONT_120_type_name_ies():
    assert type_name("categories", set()) == "category"


def test_ONT_121_type_name_taken_top_level():
    assert type_name("books", {"book"}) == "t_book"


def test_ONT_122_type_name_taken_parent_none():
    assert type_name("books", {"book"}, parent=None) == "t_book"


def test_ONT_123_type_name_nested():
    assert type_name("passengers", {"passenger"}, parent="reservation") == "reservation_passenger"


def test_ONT_124_type_name_reserved():
    assert type_name("Items", set()) == "t_item"


def test_ONT_125_type_name_reserved_nested():
    assert type_name("dates", set(), parent="booking") == "booking_date"


def test_ONT_126_type_name_second_clash():
    assert type_name("books", {"book", "t_book"}) == "t_book_2"


def test_ONT_127_type_name_third_clash():
    assert type_name("books", {"book", "t_book", "t_book_2"}) == "t_book_3"


def test_ONT_128_type_name_nested_clash():
    assert type_name("passengers", {"passenger", "reservation_passenger"},
                     parent="reservation") == "reservation_passenger_2"


def test_ONT_129_type_name_does_not_modify_taken():
    taken = set()
    type_name("books", taken)
    assert taken == set()


# ---- item_name ----
def test_ONT_130_item_name_nested_list():
    assert item_name("reservation", "passengers[].first_name", set()) == "reservation__passengers__first_name"


def test_ONT_131_item_name_camel():
    assert item_name("book_loan", "dueDate", set()) == "book_loan__due_date"


def test_ONT_132_item_name_cards():
    assert item_name("user", "cards[].card_id", set()) == "user__cards__card_id"


def test_ONT_133_item_name_plain():
    assert item_name("booking", "fare", set()) == "booking__fare"


def test_ONT_134_item_name_dotted_camel():
    assert item_name("a", "b.c.dEf", set()) == "a__b__c__d_ef"


def test_ONT_135_item_name_trailing_brackets():
    assert item_name("t", "items[]", set()) == "t__items"


def test_ONT_136_item_name_clash():
    assert item_name("x", "a", {"x__a"}) == "x__a_2"


def test_ONT_137_item_name_second_clash():
    assert item_name("x", "a", {"x__a", "x__a_2"}) == "x__a_3"


def test_ONT_138_item_name_no_clash():
    assert item_name("x", "a", {"other"}) == "x__a"


def test_ONT_139_names_exports():
    for n in ["RESERVED", "is_name", "safe_name", "singular", "tool_names", "type_name", "item_name"]:
        assert hasattr(names, n)
    assert isinstance(names.RESERVED, frozenset)
    for n in ["is_name", "safe_name", "singular", "tool_names", "type_name", "item_name"]:
        assert callable(getattr(names, n))


# ---- types and fields ----
def test_ONT_140_bad_field_value_type():
    d = base()
    d["types"][1]["fields"][2]["value_type"] = "date"
    probs = only(d, "type")
    assert any(p.record == "booking" for p in probs)


@pytest.mark.parametrize("vt", ["string", "integer", "number", "boolean", "object", "list", "any"])
def test_ONT_141_valid_value_types(vt):
    d = base()
    d["types"][1]["fields"][2]["value_type"] = vt
    assert V(d) == []


def test_ONT_142_bad_arg_value_type():
    d = base()
    d["tools"][1]["args"][1]["value_type"] = "float"
    assert codes(d) & {"type", "tool"}


def test_ONT_143_empty_field_enum():
    d = base()
    d["types"][0]["fields"][1]["enum"] = []
    only(d, "type")


def test_ONT_144_nested_list_enum():
    d = base()
    d["types"][0]["fields"][1]["enum"] = [["a"]]
    assert "type" in codes(d)


def test_ONT_145_dict_enum():
    d = base()
    d["types"][0]["fields"][1]["enum"] = [{"a": 1}]
    assert "type" in codes(d)


def test_ONT_146_scalar_enum_ok():
    d = base()
    d["types"][0]["fields"][1]["enum"] = ["a", 1, 2.5, True]
    assert V(d) == []


def test_ONT_147_empty_arg_enum():
    d = base()
    d["tools"][1]["args"][1]["enum"] = []
    assert "type" in codes(d)


def test_ONT_148_duplicate_field_path():
    d = base()
    d["types"][1]["fields"].append({"path": "fare", "value_type": "number"})
    assert "type" in codes(d)


@pytest.mark.parametrize("path", ["", "a..b", "a.", "[]"])
def test_ONT_149_152_bad_field_path(path):
    d = base()
    d["types"][1]["fields"].append({"path": path, "value_type": "string"})
    assert "type" in codes(d)


def test_ONT_153_good_paths():
    d = base()
    d["types"][1]["fields"] += [{"path": "a.b[].c", "value_type": "string"},
                                {"path": "x[]", "value_type": "string"}]
    assert V(d) == []


def test_ONT_154_bad_id_field():
    d = base()
    d["types"][0]["id_field"] = "nope"
    probs = only(d, "reference")
    assert any(p.record == "user" for p in probs)


def test_ONT_155_fk_unknown_field():
    d = base()
    d["types"][1]["foreign_keys"] = {"ghost": "user"}
    only(d, "reference")


def test_ONT_156_fk_unknown_type():
    d = base()
    d["types"][1]["foreign_keys"] = {"user_id": "nobody"}
    only(d, "reference")


def test_ONT_157_fk_to_self_ok():
    d = base()
    d["types"][1]["foreign_keys"] = {"user_id": "booking"}
    assert V(d) == []


def test_ONT_158_id_field_nested_path_ok():
    d = base()
    d["types"][0]["id_field"] = "cards[].card_id"
    assert V(d) == []


def test_ONT_159_nested_in_ok():
    assert V(seat_base()) == []


def test_ONT_160_nested_in_unknown_type():
    d = seat_base()
    d["types"][2]["nested_in"]["type"] = "nobody"
    only(d, "reference")


def test_ONT_161_nested_in_self():
    d = seat_base()
    d["types"][2]["nested_in"]["type"] = "seat"
    only(d, "reference")


def test_ONT_162_nested_in_bad_path():
    d = seat_base()
    d["types"][2]["nested_in"]["path"] = "nope"
    only(d, "reference")


def test_ONT_163_type_original_roundtrip(tmp_path):
    d = base()
    d["types"][0]["original"] = "Users"
    o = from_dict(d)
    assert validate(o, content_check=None) == []
    p = tmp_path / "O.json"
    save(o, p)
    assert load(p).to_dict()["types"][0]["original"] == "Users"


def test_ONT_164_type_original_empty():
    d = base()
    d["types"][0]["original"] = ""
    assert V(d) == []


def test_ONT_165_nested_in_roundtrip(tmp_path):
    p = tmp_path / "O.json"
    save(from_dict(seat_base()), p)
    seat = [t for t in load(p).to_dict()["types"] if t["name"] == "seat"][0]
    assert seat["nested_in"] == {"type": "booking", "path": "seats"}


# ---- tools ----
def test_ONT_166_bad_kind():
    d = base()
    d["tools"][0]["kind"] = "delete"
    only(d, "tool")


def test_ONT_167_read_writes_true():
    d = base()
    d["tools"][0]["writes"] = True
    assert "tool" in codes(d)


def test_ONT_168_write_writes_false():
    d = base()
    d["tools"][1]["writes"] = False
    assert "tool" in codes(d)


def test_ONT_169_respond_writes_true():
    d = base()
    d["tools"][3]["writes"] = True
    assert "tool" in codes(d)


def _nokind():
    d = base()
    del d["tools"][0]["kind"]
    del d["tools"][1]["kind"]
    return d


def test_ONT_170_missing_kind_defaults():
    o = from_dict(_nokind())
    assert o.tools[0].kind == "read"
    assert o.tools[1].kind == "write"


def test_ONT_171_save_writes_kind(tmp_path):
    p = tmp_path / "O.json"
    save(from_dict(_nokind()), p)
    data = json.loads(p.read_text())
    assert all("kind" in t for t in data["tools"])


def test_ONT_172_second_respond():
    d = base()
    d["tools"].append({"name": "respond2", "writes": False, "kind": "respond",
                       "args": [{"path": "text", "value_type": "string", "owner": False}]})
    assert "tool" in codes(d)


def test_ONT_173_respond_no_args():
    d = base()
    d["tools"][3]["args"] = []
    assert "tool" in codes(d)
