"""Tests draft slice e: DRF-181..DRF-225 (blind, from cases/draft.md)."""
from __future__ import annotations

import copy

import pytest

from v5 import ontology
from v5.draft import (Applied, DraftError, DraftWarning, Rule, apply_draft,
                      from_dict, normalize_draft, render_question)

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

R_BASE_D = [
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


def rb():
    return [Rule.from_dict(copy.deepcopy(d)) for d in R_BASE_D]


def O():
    return ontology.from_dict(copy.deepcopy(O_LIB))


def D(**top):
    d = copy.deepcopy(D_OK)
    d.update(top)
    return d


def Q(**kw):
    q = copy.deepcopy(Q_OK)
    q.update(kw)
    return q


def norm(d, o=None):
    return normalize_draft(from_dict(d), o if o is not None else O(), rb(), "C2")


def kinds(ws):
    return [w.kind for w in ws]


def apply(d, o=None, rules=None, chunk_id="C2"):
    return apply_draft(from_dict(d), o if o is not None else O(),
                       rb() if rules is None else rules, chunk_id)


def rec(applied, section, name):
    hits = [r for r in applied.o.to_dict()[section] if r["name"] == name]
    assert len(hits) == 1
    return hits[0]


def code_item(name, expr, derived=(), sentences=("S5",), vt="boolean"):
    return {"name": name, "expr": expr, "value_type": vt, "derived_from": list(derived),
            "sentences": list(sentences), "about": None}


# ---- B40..B43 fix-ups --------------------------------------------------

def test_DRF_181_missing_speaker():
    d = D(question_items=[Q(speaker=None)])
    out, ws = norm(d)
    assert out.question_items[0]["speaker"] == "user"
    assert kinds(ws) == ["bad_speaker"]


def test_DRF_182_bad_on_unclear():
    out, ws = norm(D(question_items=[Q(on_unclear="maybe")]))
    assert out.question_items[0]["on_unclear"] == "block"
    assert kinds(ws) == ["bad_on_unclear"]


def test_DRF_183_missing_or_null_on_unclear_silent():
    out, ws = norm(D(question_items=[Q(on_unclear=None)]))
    assert out.question_items[0]["on_unclear"] == "block"
    assert ws == []
    q = Q()
    del q["on_unclear"]
    out, ws = norm(D(question_items=[q]))
    assert out.question_items[0]["on_unclear"] == "block"
    assert ws == []


def test_DRF_184_allow_stays():
    out, ws = norm(D(question_items=[Q(on_unclear="allow")]))
    assert out.question_items[0]["on_unclear"] == "allow"
    assert ws == []


def test_DRF_185_derived_from_replaced():
    d = D(code_items=[code_item("under_limit", "loan__renewals < 2", ["loan__is_overdue"])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == ["loan__renewals"]
    assert kinds(ws) == ["derived_from_replaced"]
    assert ws[0].part == "code_item:under_limit"


def test_DRF_186_same_set_other_order():
    d = D(code_items=[code_item("under_limit", "loan__renewals < 2 and loan__is_overdue",
                                ["loan__renewals", "loan__is_overdue"])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == ["loan__is_overdue", "loan__renewals"]
    assert "derived_from_replaced" not in kinds(ws)


def test_DRF_187_missing_items_added():
    d = D(code_items=[code_item("under_limit", "loan__renewals < 2", [])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == ["loan__renewals"]
    assert kinds(ws) == ["derived_from_replaced"]


def test_DRF_188_helper_call_and_args_not_names():
    d = D(code_items=[code_item("under_limit", "days_between(args['x'], 1) > 2", [])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == []
    assert ws == []


def test_DRF_189_unparseable_expr_kept():
    d = D(code_items=[code_item("under_limit", "loan__renewals <", ["loan__is_overdue"])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == ["loan__is_overdue"]
    assert "derived_from_replaced" not in kinds(ws)


def test_DRF_190_broken_code_item_untouched():
    ci = code_item("under_limit", "loan__renewals < 2", ["loan__is_overdue"])
    ci["broken"] = True
    ci["broken_reason"] = "bad"
    out, ws = norm(D(code_items=[ci]))
    assert out.code_items[0]["derived_from"] == ["loan__is_overdue"]
    assert ws == []


def test_DRF_191_subtype_name_counts():
    d = D(code_items=[code_item("under_limit", "premium_member", [])])
    out, ws = norm(d)
    assert out.code_items[0]["derived_from"] == ["premium_member"]
    assert kinds(ws) == ["derived_from_replaced"]


def test_DRF_192_second_wording_good_items_only():
    q = Q(broken=True, broken_reason="x", second=render_question(Q_OK))
    out, ws = norm(D(question_items=[q]))
    assert "second_wording" not in kinds(ws)


def test_DRF_193_order_of_fixups():
    helpers = [
        {"name": "dup2", "params": ["a", "b"], "docstring": "d.",
         "python": "def dup2(a, b):\n    return a", "sentences": ["S8"], "about": None},
        {"name": "dup2", "params": ["a", "b"], "docstring": "d.",
         "python": "def dup2(a, b):\n    return a", "sentences": ["S8"], "about": None}]
    d = D(no_rule_reason="x",
          code_items=[code_item("under_limit", "loan__renewals < 2", ["loan__is_overdue"]),
                      code_item("fines_within_limit", "pay_fine__amount < 50", ["pay_fine__amount"])],
          question_items=[Q(speaker="customer", on_unclear="maybe",
                            second=render_question(Q_OK) + " More.")],
          helper_items=helpers)
    out, ws = norm(d)
    assert kinds(ws) == ["reason_with_rules", "name_in_o", "name_duplicate", "bad_speaker",
                         "bad_on_unclear", "derived_from_replaced", "second_wording"]


# ---- DraftWarning -------------------------------------------------------

def test_DRF_194_warning_to_dict():
    w = DraftWarning("C2", "question_item:member_agreed", "bad_speaker",
                     "speaker 'customer' replaced by 'user'")
    r = w.to_dict()
    assert r == {"stage": "stage1", "chunk": "C2", "part": "question_item:member_agreed",
                 "kind": "bad_speaker", "detail": "speaker 'customer' replaced by 'user'"}
    assert list(r) == ["stage", "chunk", "part", "kind", "detail"]


def test_DRF_195_warning_chunk_none():
    assert DraftWarning(None, "top", "reason_with_rules", "x").to_dict()["chunk"] is None


# ---- apply_draft --------------------------------------------------------

def test_DRF_196_chunk_id_missing():
    with pytest.raises(DraftError):
        apply_draft(from_dict(D_OK), O(), rb(), chunk_id=None)
    with pytest.raises(DraftError):
        apply_draft(from_dict(D_OK), O(), rb(), chunk_id="")


def test_DRF_197_returns_applied():
    a = apply(D_OK)
    assert isinstance(a, Applied)
    assert a.o is not None and a.rules is not None
    assert a.warnings == []
    assert not hasattr(a, "events")


def test_DRF_198_rule_ids():
    a = apply(D_OK)
    assert [r.id for r in a.rules] == ["C1.r1", "C1.r2", "C1.r3", "C2.r1", "C2.r2"]
    assert all(isinstance(r, Rule) for r in a.rules)
    assert a.rules[3].chunk == "C2"


def test_DRF_199_exception_of_rewrite():
    a = apply(D_OK)
    assert a.rules[4].exception_of == "C2.r1"
    assert a.rules[4].exception_subtype == "gold_member"


def test_DRF_200_global_exception_of_stays():
    d = D()
    d["rules"][1]["exception_of"] = "C1.r1"
    a = apply(d)
    assert a.rules[4].exception_of == "C1.r1"


def test_DRF_201_other_rule_fields():
    a = apply(D_OK)
    assert a.rules[3] == Rule(id="C2.r1", chunk="C2", action="renew_loan",
                              condition="under_limit AND member_agreed", sentences=["S5"],
                              description=None, exception_of=None, exception_subtype=None)
    assert a.rules[4].description == "Gold members have no limit."


def test_DRF_202_existing_rules_kept():
    a = apply(D_OK)
    assert a.rules[:3] == rb()


def test_DRF_203_o_record_counts():
    o = O()
    a = apply(D_OK, o)
    assert len(a.o.items) == len(o.items) + 3
    assert len(a.o.subtypes) == len(o.subtypes) + 1


def test_DRF_204_item_order():
    a = apply(D_OK)
    names = [i["name"] for i in a.o.to_dict()["items"]]
    assert names[-3:] == ["under_limit", "member_agreed", "days_over"]
    kinds_ = [i["kind"] for i in a.o.to_dict()["items"]][-3:]
    assert kinds_ == ["code", "non_code", "helper"]


def test_DRF_205_provenance_and_sentences():
    a = apply(D_OK)
    for name, sents in [("under_limit", ["S5"]), ("member_agreed", ["S7"]), ("days_over", ["S8"])]:
        r = rec(a, "items", name)
        assert r["provenance"] == "added"
        assert r["sentences"] == sents
    g = rec(a, "subtypes", "gold_member")
    assert g["provenance"] == "added"
    assert g["sentences"] == ["S6"]


def test_DRF_206_about_only_when_set():
    d = D()
    d["code_items"][0]["about"] = "Limit text."
    a = apply(d)
    assert rec(a, "items", "under_limit")["about"] == "Limit text."
    assert "about" not in rec(a, "items", "member_agreed")
    assert "about" not in rec(a, "items", "days_over")


def test_DRF_207_code_item_record():
    r = rec(apply(D_OK), "items", "under_limit")
    assert r["kind"] == "code"
    assert r["expr"] == "loan__renewals < 2"
    assert r["value_type"] == "boolean"
    assert r["derived_from"] == ["loan__renewals"]
    assert r["sentences"] == ["S5"]
    assert r["provenance"] == "added"


def test_DRF_208_question_record():
    r = rec(apply(D_OK), "items", "member_agreed")
    assert r["kind"] == "non_code"
    assert r["question"] == render_question(Q_OK)
    assert r["second"] == "Agree to the date?"
    assert r["quote_from"] == "user"
    assert r["key_args"] == ["renew_loan__new_due_date"]
    assert r["skip"] is None
    assert r["skip_value"] is None
    assert r["on_unclear"] == "block"
    assert r["derived_from"] == []
    assert r["sentences"] == ["S7"]


def test_DRF_209_skip_to_derived_from():
    r = rec(apply(D(question_items=[Q(skip="member_verified", skip_value=False)])),
            "items", "member_agreed")
    assert r["skip"] == "member_verified"
    assert r["skip_value"] is False
    assert r["derived_from"] == ["member_verified"]


def test_DRF_210_derived_from_sorted_key_args_not_in():
    q = Q(skip="member_verified and fines_within_limit", skip_value=False,
          key_args=["renew_loan__new_due_date"])
    r = rec(apply(D(question_items=[q])), "items", "member_agreed")
    assert r["derived_from"] == ["fines_within_limit", "member_verified"]
    assert "renew_loan__new_due_date" not in r["derived_from"]


@pytest.mark.parametrize("speaker", ["either", "agent"])
def test_DRF_211_quote_from_from_speaker(speaker):
    r = rec(apply(D(question_items=[Q(speaker=speaker)])), "items", "member_agreed")
    assert r["quote_from"] == speaker


def test_DRF_212_helper_record():
    r = rec(apply(D_OK), "items", "days_over")
    assert r["kind"] == "helper"
    assert r["params"] == ["a", "b"]
    assert r["docstring"] == "Days from a to b."
    assert r["python"] == "def days_over(a, b):\n    return b - a"
    assert r["derived_from"] == []
    assert r["sentences"] == ["S8"]


def test_DRF_213_helper_usable_later():
    a = apply(D_OK)
    d3 = {"no_rule_reason": None, "rules": [],
          "code_items": [code_item("late_days", "days_over(1, 2) > 0", [], ["S9"])],
          "question_items": [], "subtypes": [], "helper_items": []}
    apply_draft(from_dict(d3), a.o, a.rules, "C3")


def test_DRF_214_wrong_arg_count_refused():
    a = apply(D_OK)
    d3 = {"no_rule_reason": None, "rules": [],
          "code_items": [code_item("late_days", "days_over(1) > 0", [], ["S9"])],
          "question_items": [], "subtypes": [], "helper_items": []}
    with pytest.raises(DraftError):
        apply_draft(from_dict(d3), a.o, a.rules, "C3")


def test_DRF_215_subtype_record():
    r = rec(apply(D_OK), "subtypes", "gold_member")
    assert r["parent"] == "member"
    assert r["test"] == {"expr": "member__role == 'gold'"}
    assert r["provenance"] == "added"
    assert r["sentences"] == ["S6"]


def test_DRF_216_subtype_with_test_item():
    d = D()
    d["subtypes"][0]["test_expr"] = None
    d["subtypes"][0]["test_item"] = "member_agreed"
    r = rec(apply(d), "subtypes", "gold_member")
    assert r["test"] == {"item": "member_agreed"}


def test_DRF_217_problem_to_draft_error():
    d = D()
    d["rules"][0]["action"] = "nope"
    with pytest.raises(DraftError) as ei:
        apply(d)
    assert ("rule:r1", "action_unknown") in {(p.part, p.kind) for p in ei.value.problems}


def test_DRF_218_all_problems_carried():
    d = D()
    d["rules"][0]["action"] = "nope"
    d["helper_items"][0]["name"] = "Bad_Name"
    d["helper_items"][0]["python"] = "def Bad_Name(a, b):\n    return b - a"
    with pytest.raises(DraftError) as ei:
        apply(d)
    got = {(p.part, p.kind) for p in ei.value.problems}
    assert ("rule:r1", "action_unknown") in got
    assert ("helper_item:Bad_Name", "name_bad") in got


def test_DRF_219_top_no_rule_reason_ignored():
    d = copy.deepcopy(D_NONE)
    d["no_rule_reason"] = None
    o = O()
    a = apply(d, o)
    assert a.rules == rb()
    assert a.o.to_dict() == o.to_dict()


def test_DRF_220_emptied_draft_applies():
    d = {"no_rule_reason": None, "rules": [],
         "code_items": [code_item("under_limit", "loan__renewals < 2", ["loan__renewals"])],
         "question_items": [], "subtypes": [], "helper_items": []}
    o = O()
    a = apply(d, o)
    assert len(a.o.items) == len(o.items) + 1
    assert a.rules == rb()


def test_DRF_221_sentence_check_skipped():
    d = D()
    d["rules"][0]["sentences"] = ["S99"]
    a = apply(d)
    assert a.rules[3].sentences == ["S99"]


def test_DRF_222_global_id_check_uses_rules():
    with pytest.raises(DraftError) as ei:
        apply(D_OK, chunk_id="C1")
    assert "global_id_taken" in {p.kind for p in ei.value.problems}


def test_DRF_223_content_problem_from_o():
    d = D(code_items=[code_item("under_limit", "nosuchfn(1)", [])])
    with pytest.raises(DraftError) as ei:
        apply(d)
    assert ei.value.problems


def test_DRF_224_bad_derived_from_fixed_first():
    d = D(code_items=[code_item("under_limit", "loan__renewals < 2", ["loan__is_overdue"])])
    a = apply(d)
    assert rec(a, "items", "under_limit")["derived_from"] == ["loan__renewals"]
    assert kinds(a.warnings) == ["derived_from_replaced"]


def test_DRF_225_base_problems_ignored():
    od = copy.deepcopy(O_LIB)
    od["items"].append({"name": "legacy", "kind": "code", "provenance": "added", "sentences": ["S1"],
                        "derived_from": [], "expr": "loan__renewals < 2", "value_type": "boolean",
                        "broken": False, "broken_reason": None})
    o = ontology.from_dict(od)
    a = apply_draft(from_dict(D_OK), o, rb(), "C2")
    assert isinstance(a, Applied)
