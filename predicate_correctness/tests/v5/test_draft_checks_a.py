"""G1 tests: draft_checks, slice a (DC-1..DC-20, FT-1..FT-12)."""
import copy
import json

import pytest

from v5 import ontology
from v5.draft import Rule
from v5.draft_checks import (
    CheckWarning,
    ClearedSkip,
    DraftCheckError,
    DropRecord,
    Outcome,
    PartRef,
    StubRecord,
    check_and_fix,
)
from v5.splitter import Chunk, Sentence

O_AIR_DICT = json.loads("""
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
  {"name":"days_between","kind":"helper","provenance":"added","sentences":["S2"],"derived_from":[],"params":["a","b"],"docstring":"Days from a to b.","python":"def days_between(a, b):\\n    return b - a"}]}
""")

D0 = json.loads("""
{"chunk_id":"C2","no_rule_reason":null,
 "rules":[{"id":"r1","action":"cancel_booking","condition":"fare_positive_now","sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}],
 "code_items":[{"name":"fare_positive_now","expr":"db('booking', args['booking_id'])['fare'] > 0","value_type":"boolean","derived_from":[],"sentences":["S3"],"about":null}],
 "question_items":[],"subtypes":[],"helper_items":[]}
""")

Q0 = json.loads("""
{"name":"customer_wants_refund","speaker":"user","ask":"Does the customer want a refund?","definitions":[],"yes_forms":["yes"],"no":["no"],"default":"Treat as no.","key_args":[],"skip":null,"skip_value":null,"on_unclear":"block","second":"Refund wanted?","sentences":["S4"],"about":null}
""")

H0 = {"name": "double_it", "params": ["x"], "docstring": "Twice x.",
      "python": "def double_it(x):\n    return x * 2", "sentences": ["S3"], "about": None}


def make_o():
    return ontology.from_dict(copy.deepcopy(O_AIR_DICT))


def make_rules0():
    return [Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed",
                 sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]


def make_c2():
    return Chunk(index=1, title="Cancellation", sentences=(
        Sentence("S3", "A booking may be cancelled if the fare is positive."),
        Sentence("S4", "Ask if the customer wants a refund."),
        Sentence("S5", "Elite bookings have no limit."),
        Sentence("S6", "Flights are priced by date.")))


def CF(raw):
    return check_and_fix(raw, make_o(), make_rules0(), make_c2())


def d0(**kw):
    d = copy.deepcopy(D0)
    d.update(copy.deepcopy(kw))
    return d


def R(id, cond, action="cancel_booking", **kw):
    r = {"id": id, "action": action, "condition": cond, "sentences": ["S3"],
         "description": None, "exception_of": None, "exception_subtype": None}
    r.update(kw)
    return r


def CI(name, expr, vt, **kw):
    c = {"name": name, "expr": expr, "value_type": vt, "derived_from": [],
         "sentences": ["S3"], "about": None}
    c.update(kw)
    return c


def code_d0(**kw):
    c = copy.deepcopy(D0["code_items"][0])
    c.update(kw)
    return c


def stub_of(out, kind, name, code):
    hits = [s for s in out.stubs if s.part == PartRef(kind, name)]
    assert len(hits) == 1, out.stubs
    assert hits[0].reason.startswith(code + ": "), hits[0].reason
    return hits[0]


def drop_of(out, kind, name, reason):
    hits = [d for d in out.dropped if d.part == PartRef(kind, name) and d.reason == reason]
    assert hits, out.dropped
    return hits[0]


def assert_clean(out):
    assert out.stubs == []
    assert out.dropped == []
    assert out.cleared_skips == []
    assert out.lost is None
    assert out.applied is not None


# ---------------- DC ----------------

def test_DC_1_inputs_untouched():
    raw = d0(code_items=[code_d0(expr="str(1)==1")])
    raw_copy = copy.deepcopy(raw)
    o = make_o()
    o_copy = copy.deepcopy(o.to_dict())
    rules = make_rules0()
    rules_copy = copy.deepcopy(rules)
    check_and_fix(raw, o, rules, make_c2())
    assert raw == raw_copy
    assert o.to_dict() == o_copy
    assert rules == rules_copy
    assert [r.__dict__ for r in rules] == [r.__dict__ for r in rules_copy]


def test_DC_3_unknown_top_key_is_lost():
    out = CF(d0(extra=1))
    assert out.lost
    assert out.applied is None


def test_DC_4_parts_not_a_list_is_lost():
    out = CF(d0(rules="r1"))
    assert out.lost
    assert out.applied is None


def test_DC_5_no_rules_no_reason_is_lost():
    out = CF(d0(rules=[], code_items=[], no_rule_reason=None))
    assert out.lost
    assert out.applied is None


def test_DC_6_no_rules_empty_reason_is_lost():
    out = CF(d0(rules=[], code_items=[], no_rule_reason=""))
    assert out.lost


def test_DC_7_element_not_object_is_lost():
    out = CF(d0(code_items=["x"]))
    assert out.lost
    assert out.applied is None


def test_DC_8_no_rule_reason_ok():
    raw = {"chunk_id": "C2", "no_rule_reason": "Nothing here is a rule.", "rules": [],
           "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}
    out = CF(raw)
    assert out.lost is None
    assert out.applied is not None
    assert [r.id for r in out.applied.rules] == ["C1.r1"]
    assert_clean(out)


def test_DC_9_only_rule_broken_not_lost():
    out = CF(d0(rules=[R("r1", "TRUE", action="fly_plane")]))
    drop_of(out, "rule", "r1", "broken rule")
    assert out.lost is None
    assert out.applied is not None
    assert [r.id for r in out.applied.rules] == ["C1.r1"]


def test_DC_10_model_set_runner_keys_stripped():
    out = CF(d0(code_items=[code_d0(broken=True, broken_reason="x: y")]))
    assert_clean(out)
    assert out.draft["code_items"][0].get("broken") is not True


def test_DC_11_empty_second_stubs_item():
    q = copy.deepcopy(Q0)
    q["second"] = ""
    out = CF(d0(question_items=[q]))
    stub_of(out, "question", "customer_wants_refund", "draft field rule")
    assert out.lost is None
    assert [c["name"] for c in out.draft["code_items"]] == ["fare_positive_now"]
    assert [r["id"] for r in out.draft["rules"]] == ["r1"]


def test_DC_12_missing_second_stubs_item():
    q = copy.deepcopy(Q0)
    del q["second"]
    out = CF(d0(question_items=[q]))
    stub_of(out, "question", "customer_wants_refund", "draft field rule")
    assert out.lost is None
    assert [c["name"] for c in out.draft["code_items"]] == ["fare_positive_now"]
    assert [r["id"] for r in out.draft["rules"]] == ["r1"]


def test_DC_13_two_faults_found_in_one_round():
    raw = d0(
        code_items=[code_d0(),
                    CI("c_a", "str(1) == 1", "boolean"),
                    CI("c_b", "db('booking','B1')['fare_x'] > 3", "boolean")],
        rules=[R("r1", "c_a AND c_b")])
    out = CF(raw)
    stub_of(out, "code", "c_a", "expression refused")
    stub_of(out, "code", "c_b", "field not in type")
    assert len(out.stubs) == 2
    assert out.rounds == 2
    assert out.dropped == []
    assert [r["id"] for r in out.draft["rules"]] == ["r1"]
    assert out.rules_reaching_stub == ["C2.r1"]


def test_DC_14_clean_draft_one_round():
    out = CF(d0())
    assert out.rounds == 1
    assert_clean(out)
    assert out.rules_reaching_stub == []
    assert out.unchecked_reads == 0


def test_DC_15_applied_has_new_rule_and_item():
    out = CF(d0())
    assert out.applied.rules[-1].id == "C2.r1"
    assert out.applied.rules[-1].chunk == "C2"
    assert out.applied.o.item("fare_positive_now") is not None
    assert out.applied.o.item("fare_positive") is not None


def test_DC_16_stub_in_applied_o():
    out = CF(d0(code_items=[code_d0(expr="str(1)==1")]))
    it = out.applied.o.item("fare_positive_now")
    assert it is not None
    assert it.broken is True
    assert it.broken_reason.startswith("expression refused: ")


def test_DC_17_reuse_earlier_items():
    out = CF(d0(rules=[R("r1", "fare_positive AND agent_confirmed")], code_items=[]))
    assert_clean(out)
    assert out.applied.rules[-1].condition == "fare_positive AND agent_confirmed"


def test_DC_18_question_of_other_action_drops_rule():
    out = CF(d0(rules=[R("r1", "flight_confirmed")], code_items=[]))
    drop_of(out, "rule", "r1", "item of another action")
    assert out.applied.o.item("flight_confirmed") is not None
    assert out.stubs == []


def test_DC_19_missing_chunk_id_is_lost():
    raw = d0()
    del raw["chunk_id"]
    out = CF(raw)
    assert isinstance(out.lost, str) and out.lost
    assert out.applied is None
    assert out.stubs == []
    assert out.dropped == []
    assert out.cleared_skips == []


def test_DC_20_reuse_earlier_helper():
    out = CF(d0(code_items=[CI("gap_ok", "days_between(1, 2) > 0", "boolean")],
                rules=[R("r1", "gap_ok")]))
    assert_clean(out)
    assert out.applied.o.item("gap_ok") is not None


# ---------------- FT ----------------

def test_FT_1_refused_expr_stub_rule_kept():
    out = CF(d0(code_items=[CI("fare_positive_now", "str(1)==1", "boolean")]))
    stub_of(out, "code", "fare_positive_now", "expression refused")
    assert [r["id"] for r in out.draft["rules"]] == ["r1"]
    assert out.dropped == []


def test_FT_2_field_not_in_type():
    out = CF(d0(code_items=[CI("fare_positive_now", "db('booking','B1')['fare_x'] > 3", "boolean")]))
    s = stub_of(out, "code", "fare_positive_now", "field not in type")
    assert "fare_x" in s.reason


def test_FT_3_placeholder_in_question():
    q = copy.deepcopy(Q0)
    q["ask"] = "Does {passenger_name} want a refund?"
    out = CF(d0(question_items=[q]))
    stub_of(out, "question", "customer_wants_refund", "placeholder in question")


def test_FT_4_question_without_mark():
    q = copy.deepcopy(Q0)
    q["ask"] = "Refund wanted"
    out = CF(d0(question_items=[q]))
    stub_of(out, "question", "customer_wants_refund", "draft field rule")


def test_FT_5_subtype_unknown_test_item():
    st = {"name": "elite_booking", "parent": "booking", "test_expr": None,
          "test_item": "no_such_item", "sentences": ["S5"], "about": None}
    out = CF(d0(subtypes=[st]))
    stub_of(out, "subtype", "elite_booking", "merge problem")


def test_FT_6_cycle_stubs_only_cycle_members():
    out = CF(d0(code_items=[CI("ca", "cb", "boolean"), CI("cb", "ca", "boolean"),
                            CI("cc", "ca", "boolean")],
                rules=[R("r1", "cc")]))
    stub_of(out, "code", "ca", "cycle")
    stub_of(out, "code", "cb", "cycle")
    for s in out.stubs:
        if s.part == PartRef("code", "cc"):
            assert not s.reason.startswith("cycle")


def test_FT_7_self_cycle():
    out = CF(d0(code_items=[CI("c_self", "c_self", "boolean")]))
    stub_of(out, "code", "c_self", "cycle")


def test_FT_8_unknown_sentence_id_keeps_item():
    out = CF(d0(code_items=[code_d0(sentences=["S3", "S99"])]))
    stub_of(out, "code", "fare_positive_now", "unknown sentence id")
    items = [c for c in out.draft["code_items"] if c["name"] == "fare_positive_now"]
    assert len(items) == 1
    assert "S3" in items[0]["sentences"]


def test_FT_9_no_in_chunk_sentence_left_drops_item_and_rule():
    out = CF(d0(code_items=[code_d0(sentences=["S99"])]))
    drop_of(out, "code", "fare_positive_now", "stub still broken in structure")
    assert out.stubs == []
    drop_of(out, "rule", "r1", "broken rule")


def test_FT_10_unusable_name_pattern_dropped_no_stub():
    out = CF(d0(code_items=[code_d0(), CI("Bad-Name", "1 == 1", "boolean")]))
    drop_of(out, "code", "Bad-Name", "no usable name")
    assert out.stubs == []
    assert [r["id"] for r in out.draft["rules"]] == ["r1"]
    assert not [w for w in out.warnings if w.kind == "part_stubbed" and w.part == "Bad-Name"]


def test_FT_11_reserved_name_dropped_no_stub():
    out = CF(d0(code_items=[code_d0(), CI("args", "1 == 1", "boolean")]))
    drop_of(out, "code", "args", "no usable name")
    assert out.stubs == []


def test_FT_12_tool_name_dropped_no_stub():
    out = CF(d0(code_items=[code_d0(), CI("cancel_booking", "1 == 1", "boolean")]))
    drop_of(out, "code", "cancel_booking", "no usable name")
    assert out.stubs == []
