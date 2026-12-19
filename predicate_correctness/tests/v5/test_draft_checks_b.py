"""draft_checks slice b: FT-13..FT-43 (fates). Contract: draft_checks B12-B23."""
import copy
import json

from v5 import ontology
from v5.draft import Rule
from v5.draft_checks import PartRef, check_and_fix
from v5.splitter import Chunk, Sentence

O_AIR_D = json.loads(r'''{"schema_version":1,"domain":"air","about":null,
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
  {"name":"days_between","kind":"helper","provenance":"added","sentences":["S2"],"derived_from":[],"params":["a","b"],"docstring":"Days from a to b.","python":"def days_between(a, b):\n    return b - a"}]}''')
D0 = json.loads(r'''{"chunk_id":"C2","no_rule_reason":null,
 "rules":[{"id":"r1","action":"cancel_booking","condition":"fare_positive_now","sentences":["S3"],"description":null,"exception_of":null,"exception_subtype":null}],
 "code_items":[{"name":"fare_positive_now","expr":"db('booking', args['booking_id'])['fare'] > 0","value_type":"boolean","derived_from":[],"sentences":["S3"],"about":null}],
 "question_items":[],"subtypes":[],"helper_items":[]}''')

RULES0 = [Rule(id="C1.r1", chunk="C1", action="cancel_booking", condition="agent_confirmed", sentences=["S1"], description=None, exception_of=None, exception_subtype=None)]
RULES_TAKEN = RULES0 + [Rule(id="C2.r1", chunk="C2", action="cancel_booking", condition="agent_confirmed", sentences=["S3"], description=None, exception_of=None, exception_subtype=None)]
C2 = Chunk(index=1, title="Cancellation", sentences=(
    Sentence("S3", "A booking may be cancelled if the fare is positive."),
    Sentence("S4", "Ask if the customer wants a refund."),
    Sentence("S5", "Elite bookings have no limit."),
    Sentence("S6", "Flights are priced by date.")))

Q0 = {"name": "customer_wants_refund", "speaker": "user", "ask": "Does the customer want a refund?", "definitions": [], "yes_forms": ["yes"], "no": ["no"], "default": "Treat as no.", "key_args": [], "skip": None, "skip_value": None, "on_unclear": "block", "second": "Refund wanted?", "sentences": ["S4"], "about": None}
H0 = {"name": "double_it", "params": ["x"], "docstring": "Twice x.", "python": "def double_it(x):\n    return x * 2", "sentences": ["S3"], "about": None}
ST0 = {"name": "elite_booking", "parent": "booking", "test_expr": None, "test_item": "agent_confirmed", "sentences": ["S5"], "about": None}


def R(id, cond, action="cancel_booking", **kw):
    d = {"id": id, "action": action, "condition": cond, "sentences": ["S3"], "description": None, "exception_of": None, "exception_subtype": None}
    d.update(kw)
    return d


def CI(name, expr, vt, **kw):
    d = {"name": name, "expr": expr, "value_type": vt, "derived_from": [], "sentences": ["S3"], "about": None}
    d.update(kw)
    return d


def d0(**kw):
    d = copy.deepcopy(D0)
    d.update(copy.deepcopy(kw))
    return d


def O(extra_items=()):
    d = copy.deepcopy(O_AIR_D)
    d["items"] = d["items"] + list(extra_items)
    return ontology.from_dict(d)


OLD_STUB = {"name": "old_stub", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": [], "expr": "db('booking','B1')['fare_x'] > 0", "value_type": "boolean", "broken": True, "broken_reason": "field not in type: booking has no field fare_x"}


def CF(raw, o=None, rules=None):
    return check_and_fix(raw, o if o is not None else O(), copy.deepcopy(rules if rules is not None else RULES0), C2)


def stubs_of(out, kind, name, code=None):
    ps = PartRef(kind, name)
    r = [s for s in out.stubs if s.part == ps]
    if code is not None:
        r = [s for s in r if s.reason.startswith(code + ": ")]
    return r


def assert_stub(out, kind, name, code):
    assert len(stubs_of(out, kind, name, code)) == 1, (out.stubs, code)


def drops_of(out, kind, name, reason=None):
    ps = PartRef(kind, name)
    r = [x for x in out.dropped if x.part == ps]
    if reason is not None:
        r = [x for x in r if x.reason == reason]
    return r


def assert_drop(out, kind, name, reason):
    assert drops_of(out, kind, name, reason), (out.dropped, reason)


def assert_clean(out):
    assert out.lost is None
    assert out.applied is not None
    assert out.stubs == [] and out.dropped == [] and out.cleared_skips == []


def rule_ids(out):
    return [r.id for r in out.applied.rules]


# ---- FT-13..FT-17: names and ids (B12)

def test_FT_13_rule_id_with_dot():
    out = CF(d0(rules=[R("r.1", "fare_positive_now")]))
    assert_drop(out, "rule", "r.1", "broken rule")


def test_FT_14_rule_global_id_taken():
    out = CF(d0(), rules=RULES_TAKEN)
    ds = drops_of(out, "rule", "r1", "broken rule")
    assert ds and ds[0].global_id == "C2.r1"


def test_FT_15_duplicate_rule_id():
    out = CF(d0(rules=[R("r1", "fare_positive_now"), R("r1", "fare_positive_now")]))
    assert drops_of(out, "rule", "r1", "broken rule")
    assert out.lost is None
    assert out.applied is not None
    assert rule_ids(out).count("C2.r1") <= 1


def test_FT_16_name_in_o_warning():
    raw = d0(code_items=[CI("fare_positive_now", "db('booking', args['booking_id'])['fare'] > 0", "boolean"),
                         CI("fare_positive", "1 == 1", "boolean")])
    raw["rules"] = [R("r1", "fare_positive")]
    out = CF(raw)
    assert_clean(out)
    assert any(w.kind == "name_in_o" and w.part == "fare_positive" for w in out.warnings)
    assert out.applied.o.item("fare_positive").expr == "db('booking', 'B1')['fare'] > 0"


def test_FT_17_name_duplicate_warning():
    raw = d0(code_items=[CI("same_n", "1 == 1", "boolean")], question_items=[dict(Q0, name="same_n")])
    raw["rules"] = [R("r1", "same_n")]
    out = CF(raw)
    assert_clean(out)
    assert any(w.kind == "name_duplicate" and w.part == "same_n" for w in out.warnings)
    assert [c["name"] for c in out.draft["code_items"]] == ["same_n"]
    assert out.draft["question_items"] == []


# ---- FT-18..FT-21: stubs across rounds (B13-B15)

def test_FT_18_two_faults_one_stub():
    raw = d0(code_items=[CI("fare_positive_now", "db('booking','B1')['fare_x'] > 3 and str(1) == 1", "boolean")])
    out = CF(raw)
    assert len(stubs_of(out, "code", "fare_positive_now")) == 1
    assert len(out.stubs) == 1
    assert drops_of(out, "code", "fare_positive_now") == []
    assert out.rounds == 2
    assert "C2.r1" in rule_ids(out)
    assert out.dropped == []


def test_FT_19_stub_clears_derived_from():
    raw = d0(code_items=[CI("fare_positive_now", "fare_positive and str(1) == 1", "boolean", derived_from=["fare_positive"])])
    out = CF(raw)
    assert len(stubs_of(out, "code", "fare_positive_now")) == 1
    item = [c for c in out.draft["code_items"] if c["name"] == "fare_positive_now"][0]
    assert item["derived_from"] == []
    assert out.applied.o.item("fare_positive_now").derived_from == []


def test_FT_20_subtype_bad_parent_dropped():
    out = CF(d0(subtypes=[dict(ST0, parent="no_such_type")]))
    assert_drop(out, "subtype", "elite_booking", "stub still broken in structure")
    assert out.stubs == []


def test_FT_21_stub_stays_through_rounds():
    out = CF(d0(code_items=[CI("fare_positive_now", "str(1)==1", "boolean")]))
    assert_stub(out, "code", "fare_positive_now", "expression refused")
    assert out.applied.o.item("fare_positive_now").broken is True
    assert drops_of(out, "rule", "r1") == []
    assert out.rules_reaching_stub == ["C2.r1"]


# ---- FT-22..FT-27: helpers (B16, B17)

def test_FT_22_helper_empty_docstring():
    out = CF(d0(helper_items=[dict(H0, docstring="")]))
    assert_drop(out, "helper", "double_it", "broken helper")
    assert out.stubs == []


def test_FT_23_helper_import():
    out = CF(d0(helper_items=[dict(H0, python="import os\ndef double_it(x):\n    return x")]))
    assert_drop(out, "helper", "double_it", "broken helper")
    assert out.stubs == []


def test_FT_24_helper_param_mismatch():
    out = CF(d0(helper_items=[dict(H0, params=["x", "y"])]))
    assert_drop(out, "helper", "double_it", "broken helper")


def test_FT_25_helper_bad_name():
    out = CF(d0(helper_items=[dict(H0, name="Bad Name")]))
    assert_drop(out, "helper", "Bad Name", "no usable name")


def test_FT_26_helper_used_by_code():
    raw = d0(helper_items=[H0], code_items=[CI("c2", "double_it(2) == 4", "boolean")])
    raw["rules"] = [R("r1", "c2")]
    out = CF(raw)
    assert_clean(out)
    assert out.applied.o.item("double_it") is not None
    assert "double_it" in [h["name"] for h in out.draft["helper_items"]]


def test_FT_27_helper_dropped_code_stubbed():
    raw = d0(helper_items=[dict(H0, docstring="")], code_items=[CI("c2", "double_it(2) == 4", "boolean")])
    raw["rules"] = [R("r1", "c2")]
    out = CF(raw)
    assert_drop(out, "helper", "double_it", "broken helper")
    assert_stub(out, "code", "c2", "expression refused")
    assert "C2.r1" in rule_ids(out)
    assert out.rules_reaching_stub == ["C2.r1"]
    assert [d for d in out.dropped if d.part.kind == "rule"] == []
    assert out.rounds == 3


# ---- FT-28..FT-35: broken rules (B18-B20)

def test_FT_28_rule_unknown_action():
    out = CF(d0(rules=[R("r1", "fare_positive_now", action="fly_plane")]))
    ds = drops_of(out, "rule", "r1", "broken rule")
    assert ds
    d = ds[0]
    assert d.action == "fly_plane"
    assert d.global_id == "C2.r1"
    assert d.sentences == ["S3"]
    assert isinstance(d.problems, list) and d.problems
    assert all(isinstance(p, str) for p in d.problems)


def test_FT_29_rule_bad_condition_syntax():
    out = CF(d0(rules=[R("r1", "fare_positive_now IMPLIES agent_confirmed")]))
    assert_drop(out, "rule", "r1", "broken rule")


def test_FT_30_rule_unknown_atom():
    out = CF(d0(rules=[R("r1", "no_such_atom")]))
    assert_drop(out, "rule", "r1", "broken rule")


def test_FT_31_rule_atom_not_boolean():
    raw = d0(code_items=[CI("c_str", "'a'", "string")])
    raw["rules"] = [R("r1", "c_str")]
    out = CF(raw)
    assert_drop(out, "rule", "r1", "broken rule")


def test_FT_32_stub_atom_is_boolean():
    out = CF(d0(code_items=[CI("fare_positive_now", "str(1)==1", "boolean")]))
    assert_stub(out, "code", "fare_positive_now", "expression refused")
    assert "C2.r1" in rule_ids(out)
    assert out.dropped == []


def test_FT_33_exception_of_dropped_subtype():
    raw = d0(subtypes=[dict(ST0, parent="no_such_type")])
    raw["rules"] = [R("r1", "TRUE"), R("r2", "TRUE", exception_of="r1", exception_subtype="elite_booking")]
    out = CF(raw)
    assert_drop(out, "subtype", "elite_booking", "stub still broken in structure")
    assert_drop(out, "rule", "r2", "broken rule")
    assert drops_of(out, "rule", "r1") == []
    assert "C2.r1" in rule_ids(out)


def test_FT_34_exception_rule_broken_base_stays():
    raw = d0(subtypes=[ST0])
    raw["rules"] = [R("r1", "fare_positive_now"),
                    R("r2", "no_such_atom", exception_of="r1", exception_subtype="elite_booking")]
    out = CF(raw)
    assert_drop(out, "rule", "r2", "broken rule")
    assert drops_of(out, "rule", "r1") == []
    assert rule_ids(out) == ["C1.r1", "C2.r1"]


def test_FT_35_base_broken_takes_exception():
    raw = d0(subtypes=[ST0])
    raw["rules"] = [R("r1", "fare_positive_now IMPLIES x"),
                    R("r2", "TRUE", exception_of="r1", exception_subtype="elite_booking")]
    out = CF(raw)
    assert_drop(out, "rule", "r1", "broken rule")
    assert_drop(out, "rule", "r2", "broken rule")
    assert rule_ids(out) == ["C1.r1"]


# ---- FT-36..FT-42: rules reaching stubs (B21, B22)

def test_FT_36_rules_reaching_stub():
    raw = d0(code_items=[CI("c_bad", "str(1) == 1", "boolean")])
    raw["rules"] = [R("r1", "c_bad")]
    out = CF(raw)
    assert out.rules_reaching_stub == ["C2.r1"]
    assert out.dropped == []


def test_FT_37_no_stub_no_reach():
    out = CF(d0())
    assert out.rules_reaching_stub == []


def test_FT_38_reach_through_derived_from():
    raw = d0(code_items=[CI("c_bad", "str(1) == 1", "boolean"),
                         CI("c_wrap", "c_bad", "boolean", derived_from=["c_bad"])])
    raw["rules"] = [R("r1", "c_wrap")]
    out = CF(raw)
    assert out.rules_reaching_stub == ["C2.r1"]


def test_FT_39_respond_rule_names_stub():
    raw = d0(code_items=[CI("c_bad", "str(1) == 1", "boolean")])
    raw["rules"] = [R("r1", "c_bad", action="respond")]
    out = CF(raw)
    assert_drop(out, "rule", "r1", "respond rule names a stub")
    assert out.rules_reaching_stub == []
    assert_stub(out, "code", "c_bad", "expression refused")


def test_FT_40_respond_rule_names_old_stub():
    raw = d0()
    raw["rules"] = [R("r1", "old_stub", action="respond")]
    out = CF(raw, o=O([OLD_STUB]))
    assert_drop(out, "rule", "r1", "respond rule names a stub")


def test_FT_41_respond_rule_stub_through_derived_from():
    raw = d0(code_items=[CI("c_bad", "str(1) == 1", "boolean"),
                         CI("c_wrap", "c_bad", "boolean", derived_from=["c_bad"])])
    raw["rules"] = [R("r1", "c_wrap", action="respond")]
    out = CF(raw)
    assert_drop(out, "rule", "r1", "respond rule names a stub")


def test_FT_42_respond_rule_no_stub_kept():
    raw = d0(code_items=[CI("fare_positive_now", "1 == 1", "boolean")])
    raw["rules"] = [R("r1", "fare_positive_now", action="respond")]
    out = CF(raw)
    assert out.dropped == []
    assert "C2.r1" in rule_ids(out)


# ---- FT-43: unknown name in an expression (B23)

def test_FT_43_unknown_item_in_expr():
    out = CF(d0(code_items=[CI("fare_positive_now", "ghost_item == 1", "boolean")]))
    assert_stub(out, "code", "fare_positive_now", "expression refused")
