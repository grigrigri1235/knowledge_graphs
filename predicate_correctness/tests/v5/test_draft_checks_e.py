"""draft_checks tests, slice e: OU-1..OU-14 (OU-12 removed) and FC-1..FC-18."""
from __future__ import annotations

import copy
import dataclasses
import json

import pytest

from v5 import ontology
from v5.draft import Rule
from v5.draft_checks import (
    CheckWarning,
    DropRecord,
    PartRef,
    StubRecord,
    check_and_fix,
)
from v5.draft_checks.field_check import FieldResult, field_check
from v5.splitter import Chunk, Sentence

O_AIR_DICT = json.loads(r"""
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
""")

D0 = {
    "chunk_id": "C2", "no_rule_reason": None,
    "rules": [{"id": "r1", "action": "cancel_booking", "condition": "fare_positive_now",
               "sentences": ["S3"], "description": None, "exception_of": None, "exception_subtype": None}],
    "code_items": [{"name": "fare_positive_now", "expr": "db('booking', args['booking_id'])['fare'] > 0",
                    "value_type": "boolean", "derived_from": [], "sentences": ["S3"], "about": None}],
    "question_items": [], "subtypes": [], "helper_items": [],
}
Q0 = {"name": "customer_wants_refund", "speaker": "user", "ask": "Does the customer want a refund?",
      "definitions": [], "yes_forms": ["yes"], "no": ["no"], "default": "Treat as no.", "key_args": [],
      "skip": None, "skip_value": None, "on_unclear": "block", "second": "Refund wanted?",
      "sentences": ["S4"], "about": None}
H0 = {"name": "double_it", "params": ["x"], "docstring": "Twice x.",
      "python": "def double_it(x):\n    return x * 2", "sentences": ["S3"], "about": None}
ST0 = {"name": "elite_booking", "parent": "booking", "test_expr": None, "test_item": "agent_confirmed",
       "sentences": ["S5"], "about": None}

RULES0 = [Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed",
               sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]
C2 = Chunk(index=1, title="Cancellation", sentences=(
    Sentence("S3", "A booking may be cancelled if the fare is positive."),
    Sentence("S4", "Ask if the customer wants a refund."),
    Sentence("S5", "Elite bookings have no limit."),
    Sentence("S6", "Flights are priced by date.")))


def O_AIR():
    return ontology.from_dict(copy.deepcopy(O_AIR_DICT))


def d0(**kw):
    d = copy.deepcopy(D0)
    d.update(copy.deepcopy(kw))
    return d


def R(id, cond, **kw):
    r = {"id": id, "action": "cancel_booking", "condition": cond, "sentences": ["S3"],
         "description": None, "exception_of": None, "exception_subtype": None}
    r.update(kw)
    return r


def CI(name, expr, vt):
    return {"name": name, "expr": expr, "value_type": vt, "derived_from": [], "sentences": ["S3"], "about": None}


def Q(**kw):
    q = copy.deepcopy(Q0)
    q.update(kw)
    return q


def CF(raw):
    return check_and_fix(raw, O_AIR(), copy.deepcopy(RULES0), C2)


def FC(e):
    return field_check(e, O_AIR())


def ft1():
    return CF(d0(code_items=[CI("fare_positive_now", "str(1)==1", "boolean")]))


def ft2():
    return CF(d0(code_items=[CI("fare_positive_now", "db('booking','B1')['fare_x'] > 3", "boolean")]))


def ft9():
    d = d0()
    d["code_items"][0]["sentences"] = ["S99"]
    return CF(d)


def ft10():
    d = d0()
    d["code_items"].append(CI("Bad-Name", "1 == 1", "boolean"))
    return CF(d)


def ft22():
    return CF(d0(helper_items=[dict(H0, docstring="")]))


def ft28():
    return CF(d0(rules=[R("r1", "fare_positive_now", action="fly_plane")]))


def ft34():
    rules = [R("r1", "fare_positive_now"),
             R("r2", "no_such_atom", exception_of="r1", exception_subtype="elite_booking")]
    return CF(d0(rules=rules, subtypes=[copy.deepcopy(ST0)])), rules


def sk2():
    q = Q(name="q_skip", skip="ghost_name > 1", skip_value=True)
    return CF(d0(question_items=[q], code_items=[], rules=[R("r1", "q_skip")]))


def warns(out, kind):
    return [w for w in out.warnings if w.kind == kind]


# ---------------- H. Output ----------------

def test_OU_1_warning_to_dict():
    w = CheckWarning("part_stubbed", "c_bad", "expression refused: x")
    assert w.to_dict("C2") == {"stage": "stage1", "chunk": "C2", "part": "c_bad",
                               "kind": "part_stubbed", "detail": "expression refused: x"}


def test_OU_2_stub_warning():
    out = ft1()
    ws = warns(out, "part_stubbed")
    assert len(ws) == 1
    assert ws[0].part == "fare_positive_now"
    assert ws[0].detail.startswith("expression refused")


def test_OU_3_drop_warning_global_id():
    out = ft28()
    assert any(w.kind == "part_dropped" and w.part == "C2.r1" for w in out.warnings)


def test_OU_4_skip_cleared_warning():
    out = sk2()
    assert any(w.kind == "skip_cleared" and w.part == "q_skip" for w in out.warnings)


def test_OU_5_bad_speaker():
    out = CF(d0(question_items=[Q(speaker="customer")]))
    assert warns(out, "bad_speaker")
    item = [q for q in out.draft["question_items"] if q["name"] == "customer_wants_refund"][0]
    assert item["speaker"] == "user"


def test_OU_6_bad_on_unclear():
    out = CF(d0(question_items=[Q(on_unclear="maybe")]))
    assert warns(out, "bad_on_unclear")
    item = [q for q in out.draft["question_items"] if q["name"] == "customer_wants_refund"][0]
    assert item["on_unclear"] == "block"


def test_OU_7_stub_keeps_content():
    out = ft2()
    item = [c for c in out.draft["code_items"] if c["name"] == "fare_positive_now"][0]
    assert item["name"] == "fare_positive_now"
    assert item["sentences"] == ["S3"]
    assert item["about"] is None
    assert item["expr"] == "db('booking','B1')['fare_x'] > 3"
    assert item["broken"] is True
    assert item["broken_reason"]
    assert item["derived_from"] == []


def test_OU_8_unusable_name_removed():
    out = ft10()
    assert all(c["name"] != "Bad-Name" for c in out.draft["code_items"])


def test_OU_9_helper_drop_record_fields():
    out = ft22()
    drops = [d for d in out.dropped if d.part == PartRef("helper", "double_it")]
    assert len(drops) == 1
    d = drops[0]
    assert d.global_id is None
    assert d.action is None
    assert d.sentences == []
    assert d.problems == []


def test_OU_10_records_frozen():
    out = ft9()
    drops = [d for d in out.dropped if d.part == PartRef("code", "fare_positive_now")]
    assert drops
    ref = drops[0].part
    with pytest.raises(dataclasses.FrozenInstanceError):
        ref.name = "other"
    # FT-9 leaves no StubRecord (stubbed then dropped), so take one from FT-1.
    stub = ft1().stubs[0]
    assert isinstance(stub, StubRecord)
    with pytest.raises(dataclasses.FrozenInstanceError):
        stub.part.name = "other"
    with pytest.raises(dataclasses.FrozenInstanceError):
        stub.reason = "x"


def test_OU_11_rule_drop_leaves_other_rule():
    (out, rules) = ft34()
    assert any(d.part == PartRef("rule", "r2") for d in out.dropped)
    kept = out.draft["rules"]
    assert [r["id"] for r in kept] == ["r1"]
    assert kept[0] == rules[0]


def test_OU_13_dropped_warning_unusable_name():
    out = ft10()
    assert any(w.kind == "part_dropped" and w.part == "Bad-Name" for w in out.warnings)


def test_OU_14_helper_list_emptied():
    out = ft22()
    assert out.draft["helper_items"] == []


# ---------------- I. field_check ----------------

def _ok(r):
    assert isinstance(r, FieldResult)
    assert r.problems == [] and r.unchecked == []


def test_FC_1_known_field():
    _ok(FC("db('booking','B1')['fare']"))


def test_FC_2_unknown_field():
    r = FC("db('booking','B1')['fare_x']")
    assert len(r.problems) == 1 and "fare_x" in r.problems[0]
    assert r.unchecked == []


def test_FC_3_get_unknown_field():
    r = FC("db('booking','B1').get('fare_x')")
    assert len(r.problems) == 1 and "fare_x" in r.problems[0]


def test_FC_4_get_known_field():
    _ok(FC("db('booking','B1').get('fare')"))


def test_FC_5_shown_unknown_field():
    assert len(FC("shown('booking','B1')['fare_x']").problems) == 1


def test_FC_6_shown_all_known_field():
    _ok(FC("shown_all('booking')[0]['fare']"))


def test_FC_7_db_all_unknown_field():
    assert len(FC("db_all('booking')[0]['fare_x']").problems) == 1


def test_FC_8_prefix_of_field_path():
    _ok(FC("db('booking','B1')['passengers']"))


def test_FC_9_nested_field():
    _ok(FC("db('booking','B1')['passengers'][0]['first_name']"))


def test_FC_10_nested_unknown_field():
    r = FC("db('booking','B1')['passengers'][0]['nme']")
    assert len(r.problems) == 1 and "nme" in r.problems[0]


def test_FC_11_key_on_leaf():
    r = FC("db('booking','B1')['fare']['x']")
    assert isinstance(r, FieldResult)
    assert r.unchecked == []
    assert len(r.problems) <= 1


def test_FC_12_field_of_other_type():
    assert len(FC("db('flight','F1')['fare']").problems) == 1


def test_FC_13_two_bad_reads():
    r = FC("db('booking','B1')['a_x'] == db('flight','F1')['b_y']")
    assert len(r.problems) == 2
    assert any("a_x" in p for p in r.problems)
    assert any("b_y" in p for p in r.problems)


def test_FC_14_loop_var_known_field():
    _ok(FC("[r['fare'] for r in db_all('booking')]"))


def test_FC_15_loop_var_unknown_field():
    assert len(FC("[r['fare_x'] for r in db_all('booking')]").problems) == 1


def test_FC_16_any_generator_known_field():
    _ok(FC("any(r['status'] == 'x' for r in db_all('flight'))"))


def test_FC_17_loop_over_record_list_field():
    r = FC("[p['nme'] for p in db('booking','B1')['passengers']]")
    assert len(r.problems) == 1 and "nme" in r.problems[0]


def test_FC_18_row_in_list_display():
    assert len(FC("[db('booking','B1')['fare_x']]").problems) == 1
