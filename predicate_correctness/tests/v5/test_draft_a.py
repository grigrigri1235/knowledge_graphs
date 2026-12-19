"""Tests draft slice a: DRF-1..45 (blind, from cases/draft.md)."""
from __future__ import annotations

import copy
import json

import pytest

from v5 import formula, ontology
from v5.draft import (Applied, Draft, DraftError, DraftFormatError, DraftProblem, DraftWarning,  # noqa: F401
                      Rule, apply_draft, from_dict, merge, normalize_draft, render_question,  # noqa: F401
                      schema, strip_runner_keys, validate_draft)
from v5.splitter import Chunk, Sentence

O_LIB = {
 "schema_version": 1, "domain": "library", "about": None,
 "types": [
  {"name": "member", "id_field": "member_id",
   "fields": [{"path": "member_id", "value_type": "string"}, {"path": "role", "value_type": "string"}],
   "foreign_keys": {}},
  {"name": "loan", "id_field": "loan_id",
   "fields": [{"path": "loan_id", "value_type": "string"}, {"path": "renewals", "value_type": "integer"},
              {"path": "is_overdue", "value_type": "boolean"}, {"path": "due_date", "value_type": "string"}],
   "foreign_keys": {}}],
 "subtypes": [
  {"name": "premium_member", "parent": "member", "test": {"expr": "member__role == 'premium'"},
   "provenance": "layer0", "sentences": [], "broken": False, "broken_reason": None}],
 "tools": [
  {"name": "respond", "writes": False, "kind": "respond",
   "args": [{"path": "text", "value_type": "string", "owner": False}]},
  {"name": "get_loan", "writes": False, "kind": "read",
   "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": False}]},
  {"name": "renew_loan", "writes": True, "kind": "write",
   "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": True},
            {"path": "new_due_date", "value_type": "string", "owner": False}],
   "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"},
  {"name": "pay_fine", "writes": True, "kind": "write",
   "args": [{"path": "amount", "value_type": "number", "owner": False},
            {"path": "waived", "value_type": "boolean", "owner": False}],
   "effect": "create", "target_type": "member", "target_arg": None, "target_source": None}],
 "items": [
  {"name": "member__role", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "member", "path": "role"},
  {"name": "loan__renewals", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"},
  {"name": "loan__is_overdue", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "is_overdue"},
  {"name": "loan__due_date", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "due_date"},
  {"name": "renew_loan__loan_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "loan_id"},
  {"name": "renew_loan__new_due_date", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "new_due_date"},
  {"name": "renew_loan__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan"},
  {"name": "pay_fine__amount", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "pay_fine", "path": "amount"},
  {"name": "pay_fine__waived", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "pay_fine", "path": "waived"},
  {"name": "get_loan__ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "get_loan", "arg": None, "ok": None},
  {"name": "fines_within_limit", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": ["pay_fine__amount"],
   "expr": "pay_fine__amount < 50", "value_type": "boolean", "broken": False, "broken_reason": None},
  {"name": "old_broken", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": [],
   "expr": None, "value_type": None, "broken": True, "broken_reason": "unreadable"},
  {"name": "member_verified", "kind": "non_code", "provenance": "added", "sentences": ["S2"], "derived_from": [],
   "question": "Is the member verified?", "second": "Verified?", "quote_from": "user", "key_args": [],
   "skip": None, "skip_value": None, "on_unclear": "block", "broken": False, "broken_reason": None},
  {"name": "days_between", "kind": "helper", "provenance": "added", "sentences": ["S1"], "derived_from": [],
   "params": ["a", "b"], "docstring": "Days from a to b.", "python": "def days_between(a, b):\n    return b - a"}]}

R_BASE = [
 {"id": "C1.r1", "chunk": "C1", "action": "renew_loan", "condition": "loan__is_overdue", "sentences": ["S1"],
  "description": None, "exception_of": None, "exception_subtype": None},
 {"id": "C1.r2", "chunk": "C1", "action": "renew_loan", "condition": "TRUE", "sentences": ["S2"],
  "description": None, "exception_of": "C1.r1", "exception_subtype": "premium_member"},
 {"id": "C1.r3", "chunk": "C1", "action": "pay_fine", "condition": "fines_within_limit", "sentences": ["S3"],
  "description": "Fines are capped.", "exception_of": None, "exception_subtype": None}]

Q_OK = {"name": "member_agreed", "speaker": "user", "ask": "Does the member agree to the new due date?",
        "definitions": [], "yes_forms": ["yes", "ok"], "no": ["no", "maybe"],
        "default": "Treat unclear answers as no.", "key_args": ["renew_loan__new_due_date"],
        "skip": None, "skip_value": None, "on_unclear": "block", "second": "Agree to the date?",
        "sentences": ["S7"], "about": None}

D_OK = {
 "no_rule_reason": None,
 "rules": [
  {"id": "r1", "action": "renew_loan", "condition": "under_limit AND member_agreed", "sentences": ["S5"],
   "description": None, "exception_of": None, "exception_subtype": None},
  {"id": "r2", "action": "renew_loan", "condition": "TRUE", "sentences": ["S6"],
   "description": "Gold members have no limit.", "exception_of": "r1", "exception_subtype": "gold_member"}],
 "code_items": [
  {"name": "under_limit", "expr": "loan__renewals < 2", "value_type": "boolean",
   "derived_from": ["loan__renewals"], "sentences": ["S5"], "about": None}],
 "question_items": [Q_OK],
 "subtypes": [
  {"name": "gold_member", "parent": "member", "test_expr": "member__role == 'gold'", "test_item": None,
   "sentences": ["S6"], "about": None}],
 "helper_items": [
  {"name": "days_over", "params": ["a", "b"], "docstring": "Days from a to b.",
   "python": "def days_over(a, b):\n    return b - a", "sentences": ["S8"], "about": None}]}


D_NONE = {"no_rule_reason": "The chunk is a preamble.", "rules": [], "code_items": [],
          "question_items": [], "subtypes": [], "helper_items": []}
CH2 = Chunk(index=1, title="Renewals",
            sentences=(Sentence("S5", "A."), Sentence("S6", "B."), Sentence("S7", "C."), Sentence("S8", "D.")))
TOP = ["no_rule_reason", "rules", "code_items", "question_items", "subtypes", "helper_items"]
DEL = object()
BASE = object()


def O():
    return ontology.from_dict(copy.deepcopy(O_LIB))


def RB():
    return [Rule.from_dict(copy.deepcopy(d)) for d in R_BASE]


def ed(base, *pairs):
    """deep copy of base with edits: (path tuple, value); value DEL deletes the key."""
    d = copy.deepcopy(base)
    for path, v in pairs:
        cur = d
        for k in path[:-1]:
            cur = cur[k]
        if v is DEL:
            del cur[path[-1]]
        else:
            cur[path[-1]] = v
    return d


def V(x, chunk=CH2, rules=BASE):
    return validate_draft(x, O(), chunk, RB() if rules is BASE else rules)


def kp(probs):
    return {(p.part, p.kind) for p in probs}


def kinds(probs):
    return {p.kind for p in probs}


def find(probs, part, kind):
    r = [p for p in probs if p.part == part and p.kind == kind]
    assert r, (part, kind, [(p.part, p.kind) for p in probs])
    return r[0]


def cond(c, **extra):
    return ed(D_OK, (("rules", 0, "condition"), c))


def test_DRF_1_to_dict_order():
    d = from_dict(copy.deepcopy(D_OK)).to_dict()
    assert list(d) == TOP
    assert "chunk_id" not in d


def test_DRF_2_chunk_id_last():
    d = from_dict({**copy.deepcopy(D_OK), "chunk_id": "C2"}).to_dict()
    assert list(d) == TOP + ["chunk_id"]
    assert d["chunk_id"] == "C2"


def test_DRF_3_rule_to_dict_order():
    d = Rule.from_dict(copy.deepcopy(R_BASE[1])).to_dict()
    assert d == R_BASE[1]
    assert list(d) == ["id", "chunk", "action", "condition", "sentences", "description",
                       "exception_of", "exception_subtype"]


def test_DRF_4_rule_round_trip():
    for d in R_BASE:
        assert Rule.from_dict(copy.deepcopy(d)).to_dict() == d


def test_DRF_5_draft_round_trip():
    assert from_dict(copy.deepcopy(D_OK)).to_dict() == D_OK


def test_DRF_6_missing_lists():
    d = from_dict({"no_rule_reason": "x"})
    assert d.rules == [] and d.code_items == [] and d.question_items == []
    assert d.subtypes == [] and d.helper_items == []


def test_DRF_7_null_lists():
    d = from_dict({"rules": None, "code_items": None, "question_items": None,
                   "subtypes": None, "helper_items": None})
    assert d.rules == [] and d.code_items == [] and d.question_items == []
    assert d.subtypes == [] and d.helper_items == []
    assert d.no_rule_reason is None


def test_DRF_8_missing_reason():
    assert from_dict({"rules": []}).no_rule_reason is None


def test_DRF_9_empty_object():
    d = from_dict({})
    assert isinstance(d, Draft)
    assert d.no_rule_reason is None and d.chunk_id is None
    assert d.rules == [] and d.code_items == [] and d.question_items == []
    assert d.subtypes == [] and d.helper_items == []


def test_DRF_10_rule_part_keys():
    r = from_dict({"rules": [{"id": "r1", "action": "pay_fine", "condition": "TRUE",
                              "sentences": ["S5"]}]}).rules[0]
    assert set(r) == {"id", "action", "condition", "sentences", "description",
                      "exception_of", "exception_subtype"}
    assert r["description"] is None and r["exception_of"] is None and r["exception_subtype"] is None


def test_DRF_11_code_item_part_keys():
    c = from_dict({"code_items": [{"name": "x"}]}).code_items[0]
    assert set(c) == {"name", "expr", "value_type", "derived_from", "sentences", "about"}
    assert c["derived_from"] == [] and c["sentences"] == []
    assert c["expr"] is None and c["value_type"] is None and c["about"] is None


def test_DRF_12_question_item_part_keys():
    q = from_dict({"question_items": [{"name": "x"}]}).question_items[0]
    keys = {"name", "speaker", "ask", "definitions", "yes_forms", "no", "default", "key_args",
            "skip", "skip_value", "on_unclear", "second", "sentences", "about"}
    assert set(q) == keys
    lists = {"definitions", "yes_forms", "no", "key_args", "sentences"}
    for k in keys - {"name"}:
        assert q[k] == [] if k in lists else q[k] is None, k


def test_DRF_13_subtype_helper_part_keys():
    d = from_dict({"subtypes": [{"name": "x"}], "helper_items": [{"name": "h"}]})
    s, h = d.subtypes[0], d.helper_items[0]
    assert set(s) == {"name", "parent", "test_expr", "test_item", "sentences", "about"}
    assert s["sentences"] == []
    assert set(h) == {"name", "params", "docstring", "python", "sentences", "about"}
    assert h["params"] == [] and h["sentences"] == []


def test_DRF_14_no_type_check():
    d = from_dict({"rules": [{"id": 5, "action": ["x"], "condition": None, "sentences": "S5"}]})
    assert isinstance(d, Draft)


def test_DRF_15_not_an_object():
    for x in ([], "text", 5, None, True):
        with pytest.raises(DraftFormatError) as e:
            from_dict(x)
        assert e.value.problems
        assert all(p.part == "top" for p in e.value.problems)


def test_DRF_16_unknown_top_key():
    with pytest.raises(DraftFormatError) as e:
        from_dict({**copy.deepcopy(D_OK), "extra": 1})
    assert e.value.problems[0].part == "top"


def test_DRF_17_chunk_id_allowed():
    assert from_dict({**copy.deepcopy(D_OK), "chunk_id": "C2"}).chunk_id == "C2"


def test_DRF_18_list_key_not_list():
    for k, v in (("rules", {"r1": {}}), ("code_items", "x"), ("helper_items", 5)):
        with pytest.raises(DraftFormatError):
            from_dict({**copy.deepcopy(D_OK), k: v})


def test_DRF_19_element_not_object():
    for k, v in (("rules", ["r1"]), ("question_items", [None]), ("subtypes", [[]])):
        with pytest.raises(DraftFormatError) as e:
            from_dict({**copy.deepcopy(D_OK), k: v})
        assert e.value.problems
        assert all(p.part == "top" for p in e.value.problems)


def test_DRF_20_chunk_id_absent():
    assert from_dict(copy.deepcopy(D_OK)).chunk_id is None


def test_DRF_21_schema_no_chunk_id():
    assert "chunk_id" not in schema()["properties"]


def test_DRF_22_schema_top():
    s = schema()
    assert set(s["properties"]) == set(TOP)
    assert set(s["required"]) == set(s["properties"])


def test_DRF_23_schema_parts():
    s = schema()
    rule = {"id", "action", "condition", "sentences", "description", "exception_of", "exception_subtype"}
    code = {"name", "expr", "value_type", "derived_from", "sentences", "about"}
    ques = {"name", "speaker", "ask", "definitions", "yes_forms", "no", "default", "key_args",
            "skip", "skip_value", "on_unclear", "second", "sentences", "about"}
    sub = {"name", "parent", "test_expr", "test_item", "sentences", "about"}
    helper = {"name", "params", "docstring", "python", "sentences", "about"}
    for k, want in (("rules", rule), ("code_items", code), ("question_items", ques),
                    ("subtypes", sub), ("helper_items", helper)):
        it = s["properties"][k]["items"]
        assert set(it["properties"]) == want, k
        assert set(it["required"]) == set(it["properties"]), k


def test_DRF_24_schema_json():
    json.dumps(schema())


def _broken_raw():
    raw = copy.deepcopy(D_OK)
    for k in ("code_items", "question_items", "subtypes"):
        raw[k][0]["broken"] = True
        raw[k][0]["broken_reason"] = "x"
    return raw


def test_DRF_25_strip_removes_both():
    out = strip_runner_keys(_broken_raw())
    for k in ("rules", "code_items", "question_items", "subtypes", "helper_items"):
        for part in out[k]:
            assert "broken" not in part and "broken_reason" not in part
    assert out == D_OK


def test_DRF_26_strip_every_list():
    raw = copy.deepcopy(D_OK)
    for k in ("rules", "code_items", "question_items", "subtypes", "helper_items"):
        raw[k][0]["broken"] = True
        raw[k][0]["broken_reason"] = "x"
    out = strip_runner_keys(raw)
    assert out == D_OK


def test_DRF_27_strip_input_untouched():
    raw = _broken_raw()
    before = copy.deepcopy(raw)
    out = strip_runner_keys(raw)
    assert raw == before
    assert out is not raw


def test_DRF_28_strip_non_list_passthrough():
    out = strip_runner_keys({**copy.deepcopy(D_OK), "rules": "oops", "code_items": None})
    assert out["rules"] == "oops"
    assert out["code_items"] is None


def _broken_code():
    return ed(D_OK, (("code_items", 0, "broken"), True), (("code_items", 0, "broken_reason"), "r"))


def test_DRF_29_from_dict_keeps_broken():
    c = from_dict(_broken_code()).code_items[0]
    assert c["broken"] is True and c["broken_reason"] == "r"


def test_DRF_30_to_dict_keeps_broken():
    c = from_dict(_broken_code()).to_dict()["code_items"][0]
    assert c["broken"] is True and c["broken_reason"] == "r"


def test_DRF_31_non_list_part_shape_only():
    ps = V({**copy.deepcopy(D_OK), "rules": "oops", "code_items": [{"name": "Bad-Name"}]})
    assert ps and kinds(ps) == {"shape"}
    assert "name_bad" not in kinds(ps)


def test_DRF_32_non_object_draft():
    for x in (None, [], "s", 5):
        ps = V(x)
        assert ps
        assert all(p.kind == "shape" and p.part == "top" for p in ps)


def test_DRF_33_unknown_top_key():
    ps = V({**copy.deepcopy(D_OK), "extra": 1})
    assert ps and kinds(ps) == {"shape"}


def test_DRF_34_wrong_typed_only_shape():
    ps = V(ed(D_OK, (("rules", 0, "action"), 5), (("question_items", 0, "speaker"), "robot")))
    assert ps and kinds(ps) == {"shape"}


def test_DRF_35_list_field_is_text():
    ps = V(ed(D_OK, (("code_items", 0, "sentences"), "S5")))
    assert ps and kinds(ps) == {"shape"}


def test_DRF_36_name_not_text():
    ps = V(ed(D_OK, (("subtypes", 0, "name"), 7)))
    assert ps and kinds(ps) == {"shape"}


def test_DRF_37_element_not_object():
    ps = V(ed(D_OK, (("rules",), ["r1"])))
    assert ps and kinds(ps) == {"shape"}


def test_DRF_38_clean_draft():
    assert V(copy.deepcopy(D_OK)) == []


def test_DRF_39_clean_no_rule_draft():
    assert V(copy.deepcopy(D_NONE)) == []


def test_DRF_40_structural_bool():
    ps = V(ed(D_OK, (("code_items", 0, "name"), "Bad"), (("rules", 0, "action"), "nope")))
    assert ps and all(type(p.structural) is bool for p in ps)
    assert all(p.structural is True for p in ps if p.kind == "name_bad")
    assert any(p.kind == "name_bad" for p in ps)
    ua = [p for p in ps if p.kind == "action_unknown"]
    assert ua and all(p.structural is False for p in ua)


def test_DRF_41_no_rule7_rule9():
    d = copy.deepcopy(D_OK)
    d["rules"].append({"id": "r3", "action": "pay_fine", "condition": "member_agreed",
                       "sentences": ["S5"], "description": None, "exception_of": None,
                       "exception_subtype": None})
    r4 = copy.deepcopy(d["rules"][0])
    r4["id"] = "r4"
    d["rules"].append(r4)
    assert V(d) == []


def test_DRF_42_no_rules_no_reason():
    ps = V(ed(D_NONE, (("no_rule_reason",), None)))
    assert [(p.part, p.kind) for p in ps] == [("top", "no_rule_reason")]


def test_DRF_43_empty_reason():
    ps = V(ed(D_NONE, (("no_rule_reason",), "")))
    assert [(p.part, p.kind) for p in ps] == [("top", "no_rule_reason")]


def test_DRF_44_reason_given():
    assert V(copy.deepcopy(D_NONE)) == []


def test_DRF_45_rules_present_reason_null():
    assert "no_rule_reason" not in kinds(V(copy.deepcopy(D_OK)))
