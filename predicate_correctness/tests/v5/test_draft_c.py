"""Tests draft slice c: DRF-92..DRF-136 (blind, from cases/draft.md)."""
from __future__ import annotations

import copy

import pytest

from v5 import ontology
from v5.draft import (Applied, Draft, DraftError, DraftProblem, DraftWarning, Rule,  # noqa: F401
                      apply_draft, from_dict, validate_draft)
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

R_BASE_D = [
 {"id": "C1.r1", "chunk": "C1", "action": "renew_loan", "condition": "loan__is_overdue", "sentences": ["S1"],
  "description": None, "exception_of": None, "exception_subtype": None},
 {"id": "C1.r2", "chunk": "C1", "action": "renew_loan", "condition": "TRUE", "sentences": ["S2"],
  "description": None, "exception_of": "C1.r1", "exception_subtype": "premium_member"},
 {"id": "C1.r3", "chunk": "C1", "action": "pay_fine", "condition": "fines_within_limit", "sentences": ["S3"],
  "description": "Fines are capped.", "exception_of": None, "exception_subtype": None}]

CH2 = Chunk(index=1, title="Renewals", sentences=(Sentence("S5", "A."), Sentence("S6", "B."),
                                                    Sentence("S7", "C."), Sentence("S8", "D.")))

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

QM = "question_item:member_agreed"


def O():
    return ontology.from_dict(copy.deepcopy(O_LIB))


def R_BASE():
    return [Rule.from_dict(dict(r)) for r in R_BASE_D]


def dok(**_):
    return copy.deepcopy(D_OK)


def q(d, **kw):
    d["question_items"][0].update(kw)
    return d


def probs(d, chunk=CH2, rules="base"):
    if rules == "base":
        rules = R_BASE()
    return validate_draft(d, O(), chunk, rules)


def pk(d, **kw):
    return {(p.part, p.kind) for p in probs(d, **kw)}


def kinds(d, **kw):
    return {p.kind for p in probs(d, **kw)}


def apply(d):
    return apply_draft(from_dict(d), O(), R_BASE(), "C2")


# ---- B20, B21
def test_DRF_92_condition_verbatim_spaces():
    d = dok()
    d["rules"][0]["condition"] = "under_limit  AND   member_agreed"
    assert apply(d).rules[3].condition == "under_limit  AND   member_agreed"


def test_DRF_93_condition_no_rewrite():
    d = dok()
    c = "(under_limit) AND (NOT (NOT member_agreed))"
    d["rules"][0]["condition"] = c
    assert apply(d).rules[3].condition == c


# ar_rulings_part4 R2: still holds for a record-bound action (renew_loan has a refers_to arg); record-free actions may omit the subtype.
def test_DRF_94_exception_pair_subtype_null():
    d = dok()
    d["rules"][1]["exception_subtype"] = None
    assert ("rule:r2", "exception_pair") in pk(d)


def test_DRF_95_exception_pair_of_null():
    d = dok()
    d["rules"][1]["exception_of"] = None
    assert ("rule:r2", "exception_pair") in pk(d)


def test_DRF_96_exception_both_null():
    d = dok()
    d["rules"][1]["exception_of"] = None
    d["rules"][1]["exception_subtype"] = None
    assert "exception_pair" not in kinds(d)


# ---- B22
def test_DRF_97_parent_earlier_local():
    assert "exception_parent_missing" not in kinds(dok())


def test_DRF_98_parent_later_in_list():
    d = dok()
    d["rules"].reverse()
    assert ("rule:r2", "exception_parent_missing") in pk(d)


def test_DRF_99_parent_unknown():
    d = dok()
    d["rules"][1]["exception_of"] = "zz"
    assert "exception_parent_missing" in kinds(d)


def test_DRF_100_global_parent_in_rules():
    d = dok()
    d["rules"][1]["exception_of"] = "C1.r3"
    d["rules"][1]["action"] = "pay_fine"
    assert "exception_parent_missing" not in kinds(d)


def test_DRF_101_global_parent_not_in_rules():
    d = dok()
    d["rules"][1]["exception_of"] = "C1.r9"
    assert "exception_parent_missing" in kinds(d)


def test_DRF_102_rules_none_global_not_checked():
    d = dok()
    d["rules"][1]["exception_of"] = "C1.r9"
    assert "exception_parent_missing" not in kinds(d, rules=None)


def test_DRF_103_rules_none_local_checked():
    d = dok()
    d["rules"][1]["exception_of"] = "zz"
    assert "exception_parent_missing" in kinds(d, rules=None)


# ---- B23
def test_DRF_104_local_parent_is_exception():
    d = dok()
    d["rules"].append({"id": "r3", "action": "renew_loan", "condition": "TRUE", "sentences": ["S5"],
                       "description": None, "exception_of": "r2", "exception_subtype": "gold_member"})
    assert ("rule:r3", "exception_parent_is_exception") in pk(d)


def test_DRF_105_global_parent_is_exception():
    d = dok()
    d["rules"][1]["exception_of"] = "C1.r2"
    assert ("rule:r2", "exception_parent_is_exception") in pk(d)


# ---- B24
def test_DRF_106_action_differs():
    d = dok()
    d["rules"][1]["action"] = "pay_fine"
    assert ("rule:r2", "exception_action_differs") in pk(d)


def test_DRF_107_action_differs_global_parent():
    d = dok()
    d["rules"][1]["exception_of"] = "C1.r3"
    assert "exception_action_differs" in kinds(d)


# ---- B25
def test_DRF_108_subtype_missing():
    d = dok()
    d["rules"][1]["exception_subtype"] = "nobody"
    assert ("rule:r2", "exception_subtype_missing") in pk(d)


def test_DRF_109_o_subtype_ok():
    d = dok()
    d["rules"][1]["exception_subtype"] = "premium_member"
    assert "exception_subtype_missing" not in kinds(d)


def test_DRF_110_type_name_not_subtype():
    d = dok()
    d["rules"][1]["exception_subtype"] = "member"
    assert "exception_subtype_missing" in kinds(d)


# ---- B26
def test_DRF_111_exception_condition_true():
    assert not [p for p in probs(dok()) if p.part == "rule:r2"]


# ---- B27
def test_DRF_112_value_type_bad():
    for vt in ("bool", "Boolean", ""):
        d = dok()
        d["code_items"][0]["value_type"] = vt
        assert ("code_item:under_limit", "value_type_bad") in pk(d), vt


def test_DRF_113_value_types_ok():
    for vt in "string integer number boolean object list any".split():
        d = dok()
        d["code_items"][0]["value_type"] = vt
        assert "value_type_bad" not in kinds(d), vt


def test_DRF_114_missing_code_item_keys():
    for key in ("expr", "value_type", "derived_from", "sentences", "name"):
        d = dok()
        del d["code_items"][0][key]
        part = "code_items[0]" if key == "name" else "code_item:under_limit"
        assert (part, "field_missing") in pk(d), key


def test_DRF_115_code_item_about_optional():
    d = dok()
    del d["code_items"][0]["about"]
    assert "field_missing" not in kinds(d)


# ---- B28
def test_DRF_116_missing_question_keys():
    for key in ("speaker", "ask", "yes_forms", "no", "default", "second", "sentences"):
        d = dok()
        del d["question_items"][0][key]
        got = pk(d)
        if key == "second":
            assert (QM, "second_empty") in got
        else:
            assert (QM, "field_missing") in got, key


def test_DRF_117_optional_question_keys():
    d = dok()
    for k in ("definitions", "key_args", "skip", "skip_value", "on_unclear", "about"):
        del d["question_items"][0][k]
    assert "field_missing" not in kinds(d)


# ---- B29
def test_DRF_118_speaker_bad():
    for sp in ("customer", ""):
        got = [p for p in probs(q(dok(), speaker=sp)) if p.kind == "speaker_bad"]
        assert [(p.part, p.structural) for p in got] == [(QM, False)], sp


def test_DRF_119_speakers_ok():
    for sp in ("user", "agent", "either"):
        assert "speaker_bad" not in kinds(q(dok(), speaker=sp)), sp


def test_DRF_120_ask_no_question_mark():
    for a in ("Agree.", ""):
        assert "ask_no_question_mark" in kinds(q(dok(), ask=a)), a


def test_DRF_121_ask_trimmed():
    for a in ("Agree?  ", "  Agree? "):
        assert "ask_no_question_mark" not in kinds(q(dok(), ask=a)), a


def test_DRF_122_list_empty():
    assert "list_empty" in kinds(q(dok(), yes_forms=[]))
    assert "list_empty" in kinds(q(dok(), no=[]))


def test_DRF_123_default_empty():
    assert "default_empty" in kinds(q(dok(), default=""))


def test_DRF_124_key_args_zero_and_two_ok():
    assert "key_args_count" not in kinds(q(dok(), key_args=[]))
    assert "key_args_count" not in kinds(
        q(dok(), key_args=["renew_loan__new_due_date", "renew_loan__loan_id"]))


def test_DRF_125_key_args_count():
    ka = ["renew_loan__new_due_date", "renew_loan__loan_id", "renew_loan__target"]
    assert "key_args_count" in kinds(q(dok(), key_args=ka))


def test_DRF_126_key_args_repeat():
    ka = ["renew_loan__new_due_date", "renew_loan__new_due_date"]
    assert "key_args_repeat" in kinds(q(dok(), key_args=ka))


def test_DRF_127_key_args_kind():
    assert "key_args_kind" in kinds(q(dok(), key_args=["loan__renewals"]))
    assert "key_args_kind" in kinds(q(dok(), key_args=["fines_within_limit"]))


def test_DRF_128_key_args_target_id_ok():
    assert "key_args_kind" not in kinds(q(dok(), key_args=["renew_loan__target"]))


def test_DRF_129_key_args_multi_tool():
    ka = ["renew_loan__new_due_date", "pay_fine__amount"]
    assert "key_args_multi_tool" in kinds(q(dok(), key_args=ka))


def test_DRF_130_on_unclear_bad():
    assert "on_unclear_bad" in kinds(q(dok(), on_unclear="maybe"))


def test_DRF_131_on_unclear_ok():
    for v in ("block", "allow", None):
        assert "on_unclear_bad" not in kinds(q(dok(), on_unclear=v)), v
    d = dok()
    del d["question_items"][0]["on_unclear"]
    assert "on_unclear_bad" not in kinds(d)


def test_DRF_132_skip_pair_value_not_bool():
    for sv in (None, "yes", 1):
        assert "skip_pair" in kinds(q(dok(), skip="member_verified", skip_value=sv)), sv


def test_DRF_133_skip_pair_ok():
    for sv in (False, True):
        assert "skip_pair" not in kinds(q(dok(), skip="member_verified", skip_value=sv)), sv


def test_DRF_134_cleared_skip_valid():
    assert "skip_pair" not in kinds(q(dok(), skip=None, skip_value=True))
    assert "skip_pair" not in kinds(q(dok(), skip=None, skip_value=None))


def test_DRF_135_skip_value_neither_bool_nor_null():
    for sv in ("yes", 3):
        assert "skip_pair" in kinds(q(dok(), skip=None, skip_value=sv)), sv


def test_DRF_136_second_empty():
    got = [p for p in probs(q(dok(), second="")) if p.kind == "second_empty"]
    assert [(p.part, p.structural) for p in got] == [(QM, False)]
    d = dok()
    del d["question_items"][0]["second"]
    got = [p for p in probs(d) if p.kind == "second_empty"]
    assert [(p.part, p.structural) for p in got] == [(QM, False)]
