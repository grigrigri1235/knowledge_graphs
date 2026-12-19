"""draft_checks, slice d: AR-1..18 (args/items per rule), SK-1..16 (skips), HO-1..2 (holes)."""
from __future__ import annotations

import copy
import json

import pytest

from v5 import ontology
from v5.draft import Rule
from v5.draft_checks import ClearedSkip, PartRef, check_and_fix
from v5.splitter import Chunk, Sentence

O_AIR_JSON = json.loads(r'''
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

D0_JSON = json.loads(r'''
{"chunk_id":"C2","no_rule_reason":null,
 "rules":[{"id":"r1","action":"cancel_booking","condition":"fare_positive_now","sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}],
 "code_items":[{"name":"fare_positive_now","expr":"db('booking', args['booking_id'])['fare'] > 0","value_type":"boolean","derived_from":[],"sentences":["S3"],"about":null}],
 "question_items":[],"subtypes":[],"helper_items":[]}
''')

Q0_JSON = json.loads(r'''
{"name":"customer_wants_refund","speaker":"user","ask":"Does the customer want a refund?","definitions":[],"yes_forms":["yes"],"no":["no"],"default":"Treat as no.","key_args":[],"skip":null,"skip_value":null,"on_unclear":"block","second":"Refund wanted?","sentences":["S4"],"about":null}
''')

ST0_JSON = json.loads(r'''
{"name":"elite_booking","parent":"booking","test_expr":null,"test_item":"agent_confirmed","sentences":["S5"],"about":null}
''')

C2 = Chunk(index=1, title="Cancellation", sentences=(
    Sentence("S3", "A booking may be cancelled if the fare is positive."),
    Sentence("S4", "Ask if the customer wants a refund."),
    Sentence("S5", "Elite bookings have no limit."),
    Sentence("S6", "Flights are priced by date.")))


def o_air():
    return ontology.from_dict(copy.deepcopy(O_AIR_JSON))


def rules0():
    return [Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed",
                 sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]


def CF(raw):
    return check_and_fix(raw, o_air(), rules0(), C2)


def D0():
    return copy.deepcopy(D0_JSON)


def Q0(**kw):
    q = copy.deepcopy(Q0_JSON)
    q.update(kw)
    return q


def ST0(**kw):
    s = copy.deepcopy(ST0_JSON)
    s.update(kw)
    return s


def R(id, cond, action="cancel_booking", **kw):
    r = {"id": id, "action": action, "condition": cond, "sentences": ["S3"], "description": None,
         "exception_of": None, "exception_subtype": None}
    r.update(kw)
    return r


def CI(name, expr, vt):
    return {"name": name, "expr": expr, "value_type": vt, "derived_from": [], "sentences": ["S3"], "about": None}


def ARGS_R(expr, action):
    d = D0()
    d["code_items"] = [CI("c1", expr, "boolean")]
    d["rules"] = [R("r1", "c1", action)]
    return d


def SK(skip, skip_value, cond):
    d = D0()
    d["code_items"] = []
    d["question_items"] = [Q0(name="q_skip", skip=skip, skip_value=skip_value)]
    d["rules"] = [R("r1", cond)]
    return d


# ---- assertion helpers ----
def assert_clean(out):
    assert out.stubs == []
    assert out.dropped == []
    assert out.cleared_skips == []
    assert out.lost is None
    assert out.applied is not None


def assert_stub(out, kind, name, code):
    got = [s for s in out.stubs if s.part == PartRef(kind, name)]
    assert len(got) == 1, out.stubs
    assert got[0].reason.startswith(code + ": ")


def drops(out, kind, name):
    return [d for d in out.dropped if d.part == PartRef(kind, name)]


def assert_drop(out, kind, name, reason):
    got = drops(out, kind, name)
    assert len(got) == 1, out.dropped
    assert got[0].reason == reason


def names(out, key):
    return [p["name"] for p in out.draft[key]]


# ================= AR: args and items per rule =================
def test_AR_1_args_read_on_action():
    assert_clean(CF(ARGS_R("args['booking_id'] == 'B1'", "cancel_booking")))


def test_AR_2_args_read_not_on_action():
    out = CF(ARGS_R("args['seat'] == 'B1'", "cancel_booking"))
    assert_drop(out, "rule", "r1", "args read not on action")
    assert "c1" in names(out, "code_items")
    assert out.stubs == []


def test_AR_3_args_get_not_on_action():
    out = CF(ARGS_R("args.get('seat') == 1", "cancel_booking"))
    assert_drop(out, "rule", "r1", "args read not on action")


def test_AR_4_top_segment_of_nested_path():
    assert_clean(CF(ARGS_R("args['lines'][0].get('qty') == 1", "book_flight")))


def test_AR_5_path_match():
    assert_clean(CF(ARGS_R("args['travelDate'] == 'x'", "book_flight")))


def test_AR_6_safe_form_match():
    assert_clean(CF(ARGS_R("args['travel_date'] == 'x'", "book_flight")))


def test_AR_7_safe_form_on_other_action():
    out = CF(ARGS_R("args['travel_date'] == 'x'", "cancel_booking"))
    assert_drop(out, "rule", "r1", "args read not on action")


def test_AR_8_non_constant_key_ignored():
    out = CF(ARGS_R("args['a' + 'b'] == 1", "cancel_booking"))
    assert not [d for d in out.dropped if d.reason == "args read not on action"]


def test_AR_9_read_inside_stub_does_not_count():
    d = ARGS_R("args['seat'] == 1 and str(1) == 1", "cancel_booking")
    out = CF(d)
    assert_stub(out, "code", "c1", "expression refused")
    assert out.rules_reaching_stub == ["C2.r1"]
    assert out.dropped == []


def test_AR_10_read_through_exception_subtype_test():
    d = D0()
    d["subtypes"] = [ST0(name="s_seat", test_item=None, test_expr="args['seat'] == 'x'")]
    d["rules"] = [R("r1", "fare_positive_now"),
                  R("r2", "TRUE", exception_of="r1", exception_subtype="s_seat")]
    out = CF(d)
    assert_drop(out, "rule", "r2", "args read not on action")
    assert drops(out, "rule", "r1") == []


def test_AR_11_read_in_skip():
    d = D0()
    d["code_items"] = []
    d["question_items"] = [Q0(name="q_s", skip="args['seat'] == 1", skip_value=True)]
    d["rules"] = [R("r1", "NOT q_s")]
    out = CF(d)
    assert_drop(out, "rule", "r1", "args read not on action")


def test_AR_12_exception_rule_args_read():
    d = D0()
    d["code_items"].append(CI("c1", "args['seat'] == 1", "boolean"))
    d["subtypes"] = [ST0()]
    d["rules"] = [R("r1", "fare_positive_now"),
                  R("r2", "c1", exception_of="r1", exception_subtype="elite_booking")]
    out = CF(d)
    assert_drop(out, "rule", "r2", "args read not on action")
    assert drops(out, "rule", "r1") == []


def test_AR_13_call_arg_of_other_action():
    d = D0()
    d["code_items"] = [CI("c1", "book_flight__flight_id == 'F1'", "boolean")]
    d["rules"] = [R("r1", "c1", "cancel_booking")]
    out = CF(d)
    assert_drop(out, "rule", "r1", "item of another action")
    assert "c1" in [i.name for i in out.applied.o.items]
    assert out.stubs == []


def test_AR_14_target_id_of_other_action():
    d = D0()
    d["code_items"] = [CI("c1", "cancel_booking__target == 'B1'", "boolean")]
    d["rules"] = [R("r1", "c1", "book_flight")]
    out = CF(d)
    assert_drop(out, "rule", "r1", "item of another action")


def test_AR_15_call_arg_of_same_action():
    d = D0()
    d["code_items"] = [CI("c1", "cancel_booking__booking_id == 'B1'", "boolean")]
    d["rules"] = [R("r1", "c1", "cancel_booking")]
    assert_clean(CF(d))


def test_AR_16_key_args_of_other_action():
    d = D0()
    d["question_items"] = [Q0(name="q_k", key_args=["book_flight__flight_id"])]
    d["rules"] = [R("r1", "q_k", "cancel_booking")]
    out = CF(d)
    assert_drop(out, "rule", "r1", "item of another action")
    assert out.stubs == []
    assert "q_k" in names(out, "question_items")
    q = [x for x in out.draft["question_items"] if x["name"] == "q_k"][0]
    assert not q.get("broken")


def test_AR_17_subtype_test_item_key_args_of_other_action():
    d = D0()
    d["subtypes"] = [ST0(name="s_k", test_item="flight_confirmed")]
    d["rules"] = [R("r1", "fare_positive_now"),
                  R("r2", "TRUE", exception_of="r1", exception_subtype="s_k")]
    out = CF(d)
    assert_drop(out, "rule", "r2", "item of another action")
    assert drops(out, "rule", "r1") == []
    before = [i for i in o_air().items if i.name == "flight_confirmed"][0]
    after = [i for i in out.applied.o.items if i.name == "flight_confirmed"][0]
    assert after == before


def test_AR_18_stubs_then_rule_drops_same_round():
    d = D0()
    d["code_items"] = [CI("c1", "args['seat'] == 1", "boolean"), CI("c_bad", "str(1) == 1", "boolean")]
    d["rules"] = [R("r1", "c1 AND c_bad", "cancel_booking")]
    out = CF(d)
    assert_stub(out, "code", "c_bad", "expression refused")
    assert_drop(out, "rule", "r1", "args read not on action")
    assert out.rounds == 2


# ================= SK: skips =================
def test_SK_1_bad_skip_equal_blocking_value_stubs():
    out = CF(SK("ghost_name > 1", False, "q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")
    assert out.cleared_skips == []


def test_SK_2_bad_skip_other_value_cleared():
    out = CF(SK("ghost_name > 1", True, "q_skip"))
    assert out.stubs == []
    assert out.cleared_skips == [ClearedSkip("q_skip", True)]
    q = [x for x in out.draft["question_items"] if x["name"] == "q_skip"][0]
    assert q["skip"] is None
    assert q["skip_value"] is True
    assert [w for w in out.warnings if w.kind == "skip_cleared" and w.part == "q_skip"]
    assert drops(out, "rule", "r1") == []


def test_SK_3_cleared_skip_in_applied_o():
    out = CF(SK("ghost_name > 1", True, "q_skip"))
    it = out.applied.o.item("q_skip")
    assert it.skip is None
    assert it.skip_value is True
    assert it.derived_from == []


def test_SK_4_negated_use_blocking_true_stubs():
    out = CF(SK("ghost_name > 1", True, "NOT q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_5_negated_use_blocking_true_cleared():
    out = CF(SK("ghost_name > 1", False, "NOT q_skip"))
    assert out.cleared_skips == [ClearedSkip("q_skip", False)]


def test_SK_6_mixed_polarity_unknown_stubs():
    out = CF(SK("ghost_name > 1", False, "q_skip OR NOT q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_7_item_unused_unknown_stubs():
    out = CF(SK("ghost_name > 1", True, "TRUE"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_8_use_inside_expression_unknown_stubs():
    d = SK("ghost_name > 1", False, "c1")
    d["code_items"] = [CI("c1", "q_skip", "boolean")]
    out = CF(d)
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_9_skip_field_check_failure_stubs():
    out = CF(SK("db('booking','B1')['fare_x'] > 0", False, "q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_10_skip_function_outside_language_stubs():
    out = CF(SK("str(1) == 1", False, "q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_11_skip_does_not_parse_stubs():
    out = CF(SK("1 +", False, "q_skip"))
    assert_stub(out, "question", "q_skip", "bad skip")


def test_SK_12_good_skip_kept():
    out = CF(SK("fare_positive", True, "q_skip"))
    assert_clean(out)
    it = out.applied.o.item("q_skip")
    assert it.skip == "fare_positive"
    assert it.derived_from == ["fare_positive"]


def test_SK_13_cleared_form_in_raw_draft_kept():
    out = CF(SK(None, True, "q_skip"))
    assert_clean(out)
    it = out.applied.o.item("q_skip")
    assert it.skip is None
    assert it.skip_value is True


def test_SK_14_exception_subtype_test_item_polarity():
    d = SK("ghost_name > 1", True, "fare_positive_now")
    d["code_items"] = D0()["code_items"]
    d["subtypes"] = [ST0(test_item="q_skip")]
    d["rules"] = [R("r1", "fare_positive_now"),
                  R("r2", "TRUE", exception_of="r1", exception_subtype="elite_booking")]
    out = CF(d)
    assert out.cleared_skips == [ClearedSkip("q_skip", True)]


def test_SK_16_two_skips_one_cleared_one_stubbed():
    d = D0()
    d["code_items"] = []
    d["question_items"] = [Q0(name="q_a", skip="ghost_name > 1", skip_value=True),
                           Q0(name="q_b", skip="ghost_name > 1", skip_value=False)]
    d["rules"] = [R("r1", "q_a AND q_b")]
    out = CF(d)
    assert out.cleared_skips == [ClearedSkip("q_a", True)]
    assert_stub(out, "question", "q_b", "bad skip")
    assert out.rounds == 2


# ================= HO: holes that stay =================
def test_HO_1_events_non_action_tool_refused():
    out = CF(ARGS_R("len(events(tool='no_such_tool')) == 0", "cancel_booking"))
    assert_stub(out, "code", "c1", "expression refused")
    assert [d for d in out.dropped if d.part.kind == "rule"] == []
    assert not [s for s in out.stubs if s.reason.startswith("field not in type")]


def test_HO_2_arg_element_keys_not_checked():
    out = CF(ARGS_R("args['lines'][0].get('qty_wrong') == 1", "book_flight"))
    assert_clean(out)
    assert out.warnings == []
