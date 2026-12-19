"""Tests stage1 slice a: S1-1..S1-45 (blind, from cases/stage1.md)."""
from __future__ import annotations

import copy
import json

import pytest

from v5 import ontology
from v5.backends import FakeBackend, BackendError  # noqa: F401
from v5.splitter import Chunk, Sentence
from v5.stage1 import run_stage1, Stage1Result  # noqa: F401

O_BASE = {"schema_version": 1, "domain": "library", "about": None,
 "types": [{"name": "loan", "id_field": "loan_id",
            "fields": [{"path": "loan_id", "value_type": "string"},
                       {"path": "renewals", "value_type": "number"}],
            "foreign_keys": {}}],
 "subtypes": [],
 "tools": [
   {"name": "respond", "writes": False, "kind": "respond",
    "args": [{"path": "text", "value_type": "string", "owner": False}]},
   {"name": "renew_loan", "writes": True, "kind": "write",
    "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": False}],
    "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"}],
 "items": [{"name": "loan__renewals", "kind": "db_field", "provenance": "layer0",
            "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"}]}


def C(i, sents, title=""):
    return Chunk(index=i - 1, title=title, sentences=tuple(Sentence(s, t) for s, t in sents))


def J(d):
    return json.dumps(d)


CH1 = C(1, [("S1", "A loan may be renewed at most twice.")], title="Renewals")
CH2 = C(2, [("S2", "Staff may renew any time."), ("S3", "Fees are waived for staff.")], title="Staff")
CH3 = C(3, [("S4", "Overdue loans cannot be renewed.")])
CH_EMPTY = C(4, [])


def RULE(rid, sid, cond):
    return {"id": rid, "action": "renew_loan", "condition": cond, "sentences": [sid],
            "description": "d", "exception_of": None, "exception_subtype": None}


def draft(rules=(), code=(), q=(), sub=(), helpers=(), reason=None):
    return {"no_rule_reason": reason, "rules": list(rules), "code_items": list(code),
            "question_items": list(q), "subtypes": list(sub), "helper_items": list(helpers)}


def D_RULE(rid, sid):
    return draft(rules=[RULE(rid, sid, "TRUE")])


D_NORULE = draft(reason="Background only.")


def IS_BIG(sid):
    return {"name": "is_big", "expr": "loan__renewals > 1", "value_type": "boolean",
            "derived_from": ["loan__renewals"], "sentences": [sid], "about": None}


def D_NORULE_ITEM(sid):
    return draft(reason="Background only.", code=[IS_BIG(sid)])


D_LOST_EMPTY = draft(reason=None)


def D_BADRULE(sid):
    return draft(rules=[RULE("r1", sid, "no_such_item")])


D_WITH_CHUNK_ID = dict(D_RULE("r1", "S1"), chunk_id="C99")
D_RUNNER_KEYS = draft(rules=[RULE("r1", "S1", "TRUE")],
                      code=[dict(IS_BIG("S1"), broken=True, broken_reason="model wrote this")])

STUB_CODE = {"name": "odd_check", "expr": "no_such_fn(1)", "value_type": "boolean",
             "derived_from": [], "sentences": ["S1"], "about": None}
D_STUB = draft(rules=[RULE("r1", "S1", "odd_check")], code=[STUB_CODE])
D_TWO_FAULTS = draft(rules=[RULE("r1", "S1", "odd_check"), RULE("r2", "S1", "no_such_item")],
                     code=[STUB_CODE])


@pytest.fixture
def o():
    return ontology.from_dict(copy.deepcopy(O_BASE))


def run(chunks, answers, o, default=None):
    from v5.stage1 import run_stage1
    backend = FakeBackend({k: (v if callable(v) or isinstance(v, list) else (J(v) if isinstance(v, dict) else v))
                           for k, v in answers.items()}, default=default)
    result = run_stage1(chunks, o, backend)
    return result, backend


def keys(backend):
    return [c[0] for c in backend.calls]


def rids(result):
    return [r.id for r in result.rules]


def recorder(answer, store, key):
    def f(request):
        store[key] = request
        return answer if isinstance(answer, str) else J(answer)
    return f


# ---- loop and result ----

def test_S1_1_one_call_per_chunk(o):
    result, b = run([CH1], {"stage1_C1": D_RULE("r1", "S1")}, o)
    assert result.status == "complete"
    assert len(b.calls) == 1
    assert b.calls[0][0] == "stage1_C1"
    assert result.calls == 1


def test_S1_2_two_chunks_global_ids(o):
    result, b = run([CH1, CH2], {"stage1_C1": D_RULE("r1", "S1"), "stage1_C2": D_RULE("r1", "S2")}, o)
    assert rids(result) == ["C1.r1", "C2.r1"]
    assert result.status == "complete"
    assert result.calls == 2


def test_S1_3_later_chunk_sees_earlier_rules(o):
    seen = {}
    answers = {"stage1_C1": recorder(D_RULE("r1", "S1"), seen, "C1"),
               "stage1_C2": recorder(D_RULE("r1", "S2"), seen, "C2")}
    run([CH1, CH2], answers, o)
    assert "C1.r1" in seen["C2"]["user"]
    assert "C1.r1" not in seen["C1"]["user"]


def test_S1_4_o_grows_between_chunks(o):
    seen = {}
    answers = {"stage1_C1": recorder(D_NORULE_ITEM("S1"), seen, "C1"),
               "stage1_C2": recorder(D_RULE("r1", "S2"), seen, "C2")}
    run([CH1, CH2], answers, o)
    assert "is_big" in seen["C2"]["user"]


def test_S1_5_given_order(o):
    result, b = run([CH2, CH1], {"stage1_C2": D_RULE("r1", "S2"), "stage1_C1": D_RULE("r1", "S1")}, o)
    assert keys(b) == ["stage1_C2", "stage1_C1"]


def test_S1_6_empty_chunk_no_call(o):
    result, b = run([CH_EMPTY], {}, o)
    assert b.calls == []
    assert result.status == "complete"
    assert result.lost_chunks == []
    assert result.calls == 0
    assert result.rules == []


def test_S1_7_empty_chunk_skipped_between(o):
    result, b = run([CH1, CH_EMPTY, CH3],
                    {"stage1_C1": D_RULE("r1", "S1"), "stage1_C3": D_RULE("r1", "S4")}, o)
    assert keys(b) == ["stage1_C1", "stage1_C3"]
    assert result.lost_chunks == []


def test_S1_8_no_chunks(o):
    result, b = run([], {}, o)
    assert result.status == "complete"
    assert result.rules == []
    assert result.calls == 0
    assert result.o.to_dict() == o.to_dict()


def test_S1_9_bad_rule_no_retry(o):
    result, b = run([CH1], {"stage1_C1": D_BADRULE("S1")}, o)
    assert len(b.calls) == 1
    assert result.calls == 1


def test_S1_10_not_json_no_retry(o):
    result, b = run([CH1], {"stage1_C1": "hello"}, o)
    assert len(b.calls) == 1


def test_S1_11_sequence_only_first_used(o):
    result, b = run([CH1], {"stage1_C1": ["not json", J(D_RULE("r1", "S1"))]}, o)
    assert len(b.calls) == 1
    assert result.lost_chunks == ["C1"]


def test_S1_12_draft_recorded(o):
    result, b = run([CH1], {"stage1_C1": D_RULE("r1", "S1")}, o)
    assert result.o.tool("renew_loan") is not None
    assert isinstance(result.drafts["C1"], dict)
    assert len(result.drafts["C1"]["rules"]) == 1


def test_S1_13_runner_keys_stripped(o):
    result, b = run([CH1], {"stage1_C1": D_RUNNER_KEYS}, o)
    assert result.lost_chunks == []
    assert result.stubs == []
    rec = [i for i in result.o.to_dict()["items"] if i["name"] == "is_big"][0]
    assert not rec.get("broken", False)
    assert rec.get("broken_reason") is None
    assert result.added_parts == 1


def test_S1_14_no_rule_draft(o):
    result, b = run([CH2], {"stage1_C2": D_NORULE}, o)
    assert result.status == "complete"
    assert result.lost_chunks == []
    assert result.rules == []
    assert result.lost_sentences == {}


def test_S1_15_no_rule_draft_adds_item(o):
    result, b = run([CH2], {"stage1_C2": D_NORULE_ITEM("S2")}, o)
    assert result.o.item("is_big") is not None
    assert result.rules == []
    assert result.lost_chunks == []
    assert result.added_parts == 1


def test_S1_16_chunk_id_ignored(o):
    result, b = run([CH1], {"stage1_C1": D_WITH_CHUNK_ID}, o)
    assert rids(result) == ["C1.r1"]
    assert result.rules[0].chunk == "C1"
    assert result.status == "complete"


def test_S1_17_chunk_id_null(o):
    result, b = run([CH1], {"stage1_C1": dict(D_RULE("r1", "S1"), chunk_id=None)}, o)
    assert rids(result) == ["C1.r1"]


def test_S1_18_reason_with_rules_event(o):
    d = dict(D_RULE("r1", "S1"), no_rule_reason="x")
    result, b = run([CH1], {"stage1_C1": d}, o)
    assert result.status == "complete"
    assert result.lost_chunks == []
    hits = [e for e in result.events if e["kind"] == "reason_with_rules"]
    assert hits
    assert hits[0]["stage"] == "stage1"
    assert hits[0]["chunk"] == "C1"
    for e in result.events:
        assert set(e) == {"stage", "chunk", "part", "kind", "detail"}


def test_S1_19_dropped_rule_event(o):
    result, b = run([CH1], {"stage1_C1": D_BADRULE("S1")}, o)
    hits = [e for e in result.events if e["kind"] == "part_dropped"]
    assert hits
    assert hits[0]["stage"] == "stage1"
    assert hits[0]["chunk"] == "C1"
    assert hits[0]["part"] == "C1.r1"
    assert len(result.dropped_rules) == 1
    dr = result.dropped_rules[0]
    assert {k: dr[k] for k in ("id", "action", "sentences", "reason")} == {
        "id": "C1.r1", "action": "renew_loan", "sentences": ["S1"], "reason": "broken rule"}
    assert set(dr) == {"id", "action", "sentences", "reason", "problems"}
    assert dr["problems"] and all(isinstance(p, str) for p in dr["problems"])


def test_S1_20_input_o_unchanged(o):
    before = o.to_dict()
    result, b = run([CH1, CH2], {"stage1_C1": D_NORULE_ITEM("S1"), "stage1_C2": D_RULE("r1", "S2")}, o)
    assert o.to_dict() == before
    assert result.o is not o
    assert result.o.to_dict() != before


def test_S1_21_no_code_default(o):
    d = D_RULE("r1", "S1")
    d["rules"][0]["description"] = None
    d["code_items"] = [IS_BIG("S1")]
    result, b = run([CH1], {"stage1_C1": d}, o)
    assert result.rules[0].description is None
    base = {i["name"] for i in O_BASE["items"]}
    new = [i.name for i in result.o.items if i.name not in base]
    assert new == ["is_big"]


def test_S1_22_all_rules_dropped_not_lost(o):
    result, b = run([CH1], {"stage1_C1": D_BADRULE("S1")}, o)
    assert result.lost_chunks == []
    assert result.status == "complete"
    assert result.rules == []
    assert result.lost_sentences == {}
    assert len(result.dropped_rules) == 1


def test_S1_23_dropped_rule_global_id(o):
    result, b = run([CH1, CH2], {"stage1_C1": D_BADRULE("S1"), "stage1_C2": D_RULE("r1", "S2")}, o)
    assert result.lost_sentences == {}
    assert rids(result) == ["C2.r1"]
    assert result.dropped_rules[0]["id"] == "C1.r1"


def test_S1_24_deterministic():
    def once():
        oo = ontology.from_dict(copy.deepcopy(O_BASE))
        return run([CH1, CH2], {"stage1_C1": D_RULE("r1", "S1"), "stage1_C2": D_RULE("r1", "S2")}, oo)[0]
    a, b = once(), once()
    assert a.status == b.status
    assert [r.to_dict() for r in a.rules] == [r.to_dict() for r in b.rules]
    assert a.o.to_dict() == b.o.to_dict()
    assert a.events == b.events
    assert a.drafts == b.drafts


# ---- lost chunks and status ----

def test_S1_30_not_json_lost(o):
    result, b = run([CH1], {"stage1_C1": "not json"}, o)
    assert result.status == "incomplete"
    assert result.lost_chunks == ["C1"]
    assert result.lost_sentences == {"C1": ["S1"]}
    assert result.rules == []
    assert result.o.to_dict() == o.to_dict()


def test_S1_31_array_lost(o):
    result, b = run([CH1], {"stage1_C1": "[1, 2]"}, o)
    assert result.lost_chunks == ["C1"]
    assert [e["detail"] for e in result.events if e["kind"] == "lost_chunk"] == ["answer is not an object"]


def test_S1_32_null_lost(o):
    result, b = run([CH1], {"stage1_C1": "null"}, o)
    assert result.lost_chunks == ["C1"]


def test_S1_33_string_lost(o):
    result, b = run([CH1], {"stage1_C1": '"text"'}, o)
    assert result.lost_chunks == ["C1"]
    assert [e["detail"] for e in result.events if e["kind"] == "lost_chunk"] == ["answer is not an object"]


def test_S1_34_lost_event_exact(o):
    result, b = run([CH1], {"stage1_C1": "not json"}, o)
    assert {"stage": "stage1", "chunk": "C1", "part": None, "kind": "lost_chunk",
            "detail": "answer is not JSON"} in result.events


def test_S1_35_no_rules_no_reason(o):
    result, b = run([CH1], {"stage1_C1": D_LOST_EMPTY}, o)
    assert result.lost_chunks == ["C1"]
    ev = [e for e in result.events if e["kind"] == "lost_chunk"]
    assert ev and "no rules and no no_rule_reason" in ev[0]["detail"]


def test_S1_36_part_list_not_list(o):
    result, b = run([CH1], {"stage1_C1": {"rules": "x"}}, o)
    assert result.lost_chunks == ["C1"]
    ev = [e for e in result.events if e["kind"] == "lost_chunk"]
    assert ev and "part list is not a list: rules" in ev[0]["detail"]


def test_S1_37_unknown_top_key(o):
    result, b = run([CH1], {"stage1_C1": dict(D_RULE("r1", "S1"), extra=1)}, o)
    assert result.lost_chunks == ["C1"]
    ev = [e for e in result.events if e["kind"] == "lost_chunk"]
    assert ev and "unknown top key: extra" in ev[0]["detail"]


def test_S1_38_empty_reason_lost(o):
    result, b = run([CH1], {"stage1_C1": draft(reason="")}, o)
    assert result.lost_chunks == ["C1"]
    ev = [e for e in result.events if e["kind"] == "lost_chunk"]
    assert ev and "no rules and no no_rule_reason" in ev[0]["detail"]


def test_S1_39_loop_continues_after_lost(o):
    result, b = run([CH1, CH2, CH3],
                    {"stage1_C1": D_RULE("r1", "S1"), "stage1_C2": "not json", "stage1_C3": D_RULE("r1", "S4")}, o)
    assert keys(b) == ["stage1_C1", "stage1_C2", "stage1_C3"]
    assert result.lost_chunks == ["C2"]
    assert result.lost_sentences == {"C2": ["S2", "S3"]}
    assert rids(result) == ["C1.r1", "C3.r1"]
    assert result.status == "incomplete"


def test_S1_40_lost_chunk_adds_nothing(o):
    seen = {}
    answers = {"stage1_C1": "not json", "stage1_C2": recorder(D_RULE("r1", "S2"), seen, "C2")}
    result, b = run([CH1, CH2], answers, o)
    assert "C1.r1" not in seen["C2"]["user"]
    assert rids(result) == ["C2.r1"]


def test_S1_41_two_lost_in_order(o):
    result, b = run([CH1, CH2, CH3],
                    {"stage1_C1": "not json", "stage1_C2": D_RULE("r1", "S2"), "stage1_C3": "not json"}, o)
    assert result.lost_chunks == ["C1", "C3"]
    assert list(result.lost_sentences) == ["C1", "C3"]
    assert result.lost_sentences["C3"] == ["S4"]


def test_S1_42_one_lost_event(o):
    result, b = run([CH1], {"stage1_C1": "not json"}, o)
    ev = [e for e in result.events if e["kind"] == "lost_chunk"]
    assert len(ev) == 1
    assert ev[0]["chunk"] == "C1"


def test_S1_43_complete_status(o):
    result, b = run([CH1, CH2], {"stage1_C1": D_RULE("r1", "S1"), "stage1_C2": D_RULE("r1", "S2")}, o)
    assert result.status == "complete"
    assert result.lost_chunks == []
    assert result.lost_sentences == {}


def test_S1_44_complete_with_empty_chunk(o):
    result, b = run([CH1, CH_EMPTY, CH3],
                    {"stage1_C1": D_RULE("r1", "S1"), "stage1_C3": D_RULE("r1", "S4")}, o)
    assert result.status == "complete"


def test_S1_45_no_rule_reason_not_lost(o):
    result, b = run([CH1], {"stage1_C1": D_NORULE}, o)
    assert result.lost_chunks == []
    assert result.status == "complete"
