"""Tests draft_checks slice c: CK-1..CK-18, FK-1..FK-16 (blind, from cases/draft_checks.md)."""
from __future__ import annotations

import copy
import json

from v5 import ontology
from v5.draft import Rule
from v5.draft_checks import PartRef, check_and_fix
from v5.splitter import Chunk, Sentence

O_AIR_D = json.loads(r'''
{"schema_version":1,"domain":"air","about":null,
 "types":[
  {"name":"flight","id_field":"flight_id","fields":[{"path":"flight_id","value_type":"string"},{"path":"status","value_type":"string"},{"path":"dates[].status","value_type":"string"},{"path":"dates[].seats","value_type":"integer"}],"foreign_keys":{}},
  {"name":"booking","id_field":"booking_id","fields":[{"path":"booking_id","value_type":"string"},{"path":"fare","value_type":"number"},{"path":"status","value_type":"string"},{"path":"flight_id","value_type":"string"},{"path":"passengers[].first_name","value_type":"string"},{"path":"passengers[].age","value_type":"integer"},{"path":"meta","value_type":"object"}],"foreign_keys":{"flight_id":"flight"}}],
 "subtypes":[],
 "tools":[
  {"name":"respond","writes":false,"kind":"respond","args":[{"path":"text","value_type":"string","owner":false}]},
  {"name":"lookup_booking","writes":false,"kind":"read","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":false}]},
  {"name":"cancel_booking","writes":true,"kind":"write","effect":"update","target_type":"booking","target_arg":"booking_id","target_source":"tagged","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":true},{"path":"reason","value_type":"string","owner":false}]},
  {"name":"book_flight","writes":true,"kind":"write","effect":"create","target_type":"booking","target_arg":null,"target_source":null,"args":[{"path":"flight_id","value_type":"string","refers_to":"flight","owner":false},{"path":"lines[].qty","value_type":"integer","owner":false},{"path":"travelDate","value_type":"string","owner":false}]}],
 "items":[
  {"name":"booking__fare","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"fare"},
  {"name":"booking__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"status"},
  {"name":"flight__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"flight","path":"status"},
  {"name":"cancel_booking__booking_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"booking_id"},
  {"name":"cancel_booking__reason","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"reason"},
  {"name":"cancel_booking__target","kind":"target_id","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking"},
  {"name":"cancel_booking__ok_call","kind":"log_event","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","arg":null,"ok":null},
  {"name":"book_flight__flight_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"flight_id"},
  {"name":"book_flight__lines__qty","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"lines[].qty"},
  {"name":"book_flight__travel_date","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"travelDate"},
  {"name":"fare_positive","kind":"code","provenance":"added","sentences":["S1"],"derived_from":[],"expr":"db('booking', 'B1')['fare'] > 0","value_type":"boolean","broken":false,"broken_reason":null},
  {"name":"agent_confirmed","kind":"non_code","provenance":"added","sentences":["S1"],"derived_from":[],"question":"Did the agent confirm the cancellation?","second":"Confirmed?","quote_from":"agent","key_args":["cancel_booking__booking_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"flight_confirmed","kind":"non_code","provenance":"added","sentences":["S2"],"derived_from":[],"question":"Did the agent confirm the flight?","second":"Flight ok?","quote_from":"agent","key_args":["book_flight__flight_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"days_between","kind":"helper","provenance":"added","sentences":["S2"],"derived_from":[],"params":["a","b"],"docstring":"Days from a to b.","python":"def days_between(a, b):\n    return b - a"}]}
''')

D0_D = json.loads(r'''
{"chunk_id":"C2","no_rule_reason":null,
 "rules":[{"id":"r1","action":"cancel_booking","condition":"fare_positive_now","sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}],
 "code_items":[{"name":"fare_positive_now","expr":"db('booking', args['booking_id'])['fare'] > 0","value_type":"boolean","derived_from":[],"sentences":["S3"],"about":null}],
 "question_items":[],"subtypes":[],"helper_items":[]}
''')

Q0_D = {"name": "customer_wants_refund", "speaker": "user", "ask": "Does the customer want a refund?",
        "definitions": [], "yes_forms": ["yes"], "no": ["no"], "default": "Treat as no.", "key_args": [],
        "skip": None, "skip_value": None, "on_unclear": "block", "second": "Refund wanted?",
        "sentences": ["S4"], "about": None}
H0_D = {"name": "double_it", "params": ["x"], "docstring": "Twice x.",
        "python": "def double_it(x):\n    return x * 2", "sentences": ["S3"], "about": None}
ST0_D = {"name": "elite_booking", "parent": "booking", "test_expr": None, "test_item": "agent_confirmed",
         "sentences": ["S5"], "about": None}

C2 = Chunk(index=1, title="Cancellation", sentences=(
    Sentence("S3", "A booking may be cancelled if the fare is positive."),
    Sentence("S4", "Ask if the customer wants a refund."),
    Sentence("S5", "Elite bookings have no limit."),
    Sentence("S6", "Flights are priced by date.")))


def O_AIR():
    return ontology.from_dict(copy.deepcopy(O_AIR_D))


def RULES0():
    return [Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed",
                 sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]


def D0():
    return copy.deepcopy(D0_D)


def Q0(**kw):
    d = copy.deepcopy(Q0_D)
    d.update(kw)
    return d


def H0(**kw):
    d = copy.deepcopy(H0_D)
    d.update(kw)
    return d


def ST0(**kw):
    d = copy.deepcopy(ST0_D)
    d.update(kw)
    return d


def CI(name, expr, vt):
    return {"name": name, "expr": expr, "value_type": vt, "derived_from": [], "sentences": ["S3"], "about": None}


def CF(raw):
    return check_and_fix(raw, O_AIR(), RULES0(), C2)


def ARGS_R(expr, action):
    d = D0()
    d["code_items"] = [CI("c1", expr, "boolean")]
    d["rules"][0]["action"] = action
    d["rules"][0]["condition"] = "c1"
    return d


def stubs_for(out, kind, name):
    return [s for s in out.stubs if s.part == PartRef(kind, name)]


def assert_stub(out, kind, name, code):
    found = stubs_for(out, kind, name)
    assert len(found) == 1, out.stubs
    assert found[0].reason.startswith(code + ": "), found[0].reason


def assert_clean(out):
    assert out.lost is None
    assert out.applied is not None
    assert out.stubs == []
    assert out.dropped == []
    assert out.cleared_skips == []


# ---- C. Check 1 ----

def test_CK_1_draft_item_names_draft_item():
    d = D0()
    d["code_items"] += [CI("fare_count", "1", "integer"), CI("fare_more", "fare_count == 1", "boolean")]
    out = CF(d)
    assert out.stubs == []
    assert_clean(out)


def test_CK_2_unknown_db_type_refused():
    d = D0()
    d["code_items"][0]["expr"] = "db('ghost','x') == 1"
    out = CF(d)
    assert_stub(out, "code", "fare_positive_now", "expression refused")


def test_CK_3_events_action_name_in_scope():
    d = D0()
    d["code_items"][0]["expr"] = "events(tool='cancel_booking') == []"
    assert_clean(CF(d))


def test_CK_4_derived_from_replaced():
    d = D0()
    d["code_items"][0]["expr"] = "fare_positive"
    d["code_items"][0]["derived_from"] = ["wrong_name"]
    out = CF(d)
    assert_clean(out)
    assert out.draft["code_items"][0]["derived_from"] == ["fare_positive"]
    assert any(w.kind == "derived_from_replaced" and w.part == "fare_positive_now" for w in out.warnings)
    assert out.applied.o.item("fare_positive_now").derived_from == ["fare_positive"]


def test_CK_5_derived_from_correct_no_warning():
    d = D0()
    d["code_items"][0]["expr"] = "fare_positive"
    d["code_items"][0]["derived_from"] = ["fare_positive"]
    out = CF(d)
    assert not any(w.kind == "derived_from_replaced" for w in out.warnings)


def test_CK_6_cycle_of_three():
    d = D0()
    d["code_items"] += [CI("ca", "cb", "boolean"), CI("cb", "cc", "boolean"),
                        CI("cc", "ca", "boolean"), CI("cd", "ca", "boolean")]
    out = CF(d)
    for n in ("ca", "cb", "cc"):
        assert_stub(out, "code", n, "cycle")
    assert not any(s.reason.startswith("cycle") for s in stubs_for(out, "code", "cd"))


def test_CK_7_subtype_chain_no_false_cycle():
    d = D0()
    d["code_items"].append(CI("cx", "agent_confirmed", "boolean"))
    d["subtypes"] = [ST0(name="s1", test_item=None, test_expr="cx")]
    out = CF(d)
    assert_clean(out)


def test_CK_8_placeholder_in_ask():
    d = D0()
    d["question_items"] = [Q0(ask="Does {flight.id} agree?")]
    assert_stub(CF(d), "question", "customer_wants_refund", "placeholder in question")


def test_CK_9_placeholder_in_second():
    d = D0()
    d["question_items"] = [Q0(second="Is {flight_ids[0]} fine?")]
    assert_stub(CF(d), "question", "customer_wants_refund", "placeholder in question")


def test_CK_10_non_placeholder_braces():
    d = D0()
    d["question_items"] = [Q0(ask="Is the set {} empty?", definitions=["{1} is a count"])]
    assert_clean(CF(d))


def test_CK_11_three_key_args():
    d = D0()
    d["question_items"] = [Q0(key_args=["cancel_booking__booking_id", "cancel_booking__reason",
                                        "cancel_booking__target"])]
    assert_stub(CF(d), "question", "customer_wants_refund", "bad key_args")


def test_CK_12_repeated_key_args():
    d = D0()
    d["question_items"] = [Q0(key_args=["cancel_booking__reason", "cancel_booking__reason"])]
    assert_stub(CF(d), "question", "customer_wants_refund", "bad key_args")


def test_CK_13_key_args_db_field():
    d = D0()
    d["question_items"] = [Q0(key_args=["booking__fare"])]
    assert_stub(CF(d), "question", "customer_wants_refund", "bad key_args")


def test_CK_14_key_args_unknown_name():
    d = D0()
    d["question_items"] = [Q0(key_args=["no_such_name"])]
    assert_stub(CF(d), "question", "customer_wants_refund", "bad key_args")


def test_CK_15_key_args_two_actions():
    d = D0()
    d["question_items"] = [Q0(key_args=["cancel_booking__booking_id", "book_flight__flight_id"])]
    assert_stub(CF(d), "question", "customer_wants_refund", "bad key_args")


def test_CK_16_key_args_call_arg_and_target():
    d = D0()
    d["question_items"] = [Q0(key_args=["cancel_booking__booking_id", "cancel_booking__target"])]
    assert_clean(CF(d))


def test_CK_17_bad_key_args_kept_not_defaulted():
    ka = ["cancel_booking__booking_id", "cancel_booking__reason", "cancel_booking__target"]
    d = D0()
    d["question_items"] = [Q0(key_args=list(ka))]
    out = CF(d)
    assert_stub(out, "question", "customer_wants_refund", "bad key_args")
    assert out.applied.o.item("customer_wants_refund").key_args == ka


def test_CK_18_subtype_test_expr_refused():
    d = D0()
    d["subtypes"] = [ST0(test_item=None, test_expr="str(1) == 1")]
    assert_stub(CF(d), "subtype", "elite_booking", "expression refused")


# ---- D. Check 2 ----

def test_FK_1_valid_field_read():
    d = D0()
    d["code_items"][0]["expr"] = "db('booking','B1')['fare'] > 0"
    assert_clean(CF(d))


def test_FK_2_subtype_test_expr_bad_field():
    d = D0()
    d["subtypes"] = [ST0(test_item=None, test_expr="db('booking','B1')['fare_x'] > 0")]
    assert_stub(CF(d), "subtype", "elite_booking", "field not in type")


def test_FK_3_subtype_test_expr_good_field():
    d = D0()
    d["subtypes"] = [ST0(test_item=None, test_expr="db('booking','B1')['fare'] > 0")]
    assert_clean(CF(d))


def test_FK_4_item_typed_record_bad_field():
    d = D0()
    d["code_items"] += [CI("main_booking", "db('booking', args['booking_id'])", "object"),
                        CI("main_fare", "main_booking['fare_x'] > 0", "boolean")]
    out = CF(d)
    assert_stub(out, "code", "main_fare", "field not in type")
    assert stubs_for(out, "code", "main_booking") == []


def test_FK_5_item_typed_record_good_field():
    d = D0()
    d["code_items"] += [CI("main_booking", "db('booking', args['booking_id'])", "object"),
                        CI("main_fare", "main_booking['fare'] > 0", "boolean")]
    assert_clean(CF(d))


def test_FK_6_args_element_keys_unchecked_and_unlogged():
    out = CF(ARGS_R("args['lines'][0].get('qty_wrong') == 1", "book_flight"))
    assert_clean(out)
    assert out.unchecked_reads == 0


def test_FK_7_record_into_helper_logged():
    d = D0()
    d["code_items"][0]["expr"] = "double_it(db('booking','B1')) == 1"
    d["helper_items"] = [H0()]
    out = CF(d)
    assert_clean(out)
    assert out.unchecked_reads == 1


def test_FK_8_same_site_text_distinct_counts_one():
    d = D0()
    d["code_items"][0]["expr"] = "double_it(db('booking','B1')) == double_it(db('booking','B1'))"
    d["helper_items"] = [H0()]
    out = CF(d)
    assert out.unchecked_reads == 1


def test_FK_9_two_parts_count_two():
    d = D0()
    d["code_items"][0]["expr"] = "double_it(db('booking','B1')) == 1"
    d["code_items"].append(CI("c2", "double_it(db('booking','B1')) == 1", "boolean"))
    d["helper_items"] = [H0()]
    out = CF(d)
    assert out.unchecked_reads == 2


def test_FK_10_stub_part_not_counted():
    d = D0()
    d["code_items"][0]["expr"] = "double_it(db('booking','B1')) == 1 and str(1)"
    d["helper_items"] = [H0()]
    out = CF(d)
    assert_stub(out, "code", "fare_positive_now", "expression refused")
    assert out.unchecked_reads == 0


def test_FK_11_args_values_not_logged():
    out = CF(ARGS_R("args['lines'][0]['x'] == 1", "book_flight"))
    assert_clean(out)
    assert out.unchecked_reads == 0


def test_FK_12_free_form_object_not_logged():
    d = D0()
    d["code_items"][0]["expr"] = "db('booking','B1')['meta']['anything'] == 1"
    out = CF(d)
    assert_clean(out)
    assert out.unchecked_reads == 0


def test_FK_13_field_key_on_data_keyed_map():
    d = D0()
    d["code_items"][0]["expr"] = "db('flight','F1')['dates'].get('status') == 'x'"
    assert_stub(CF(d), "code", "fare_positive_now", "field not in type")


def test_FK_14_data_key_on_map_passes():
    d = D0()
    d["code_items"][0]["expr"] = "db('flight','F1')['dates']['2024-05-01']['status'] == 'x'"
    assert_clean(CF(d))


def test_FK_15_unknown_type_is_formula_refusal():
    d = D0()
    d["code_items"][0]["expr"] = "db('ghost_type','x')['y'] == 1"
    out = CF(d)
    assert_stub(out, "code", "fare_positive_now", "expression refused")
    assert not any(s.reason.startswith("field not in type") for s in out.stubs)


def test_FK_16_skip_bad_field_goes_to_skip_handling():
    d = D0()
    d["question_items"] = [Q0(skip="db('booking','B1')['fare_x'] > 0", skip_value=False)]
    d["code_items"] = []
    d["rules"][0]["condition"] = "customer_wants_refund"
    out = CF(d)
    assert_stub(out, "question", "customer_wants_refund", "bad skip")
    assert not any(s.reason.startswith("field not in type") for s in out.stubs)
