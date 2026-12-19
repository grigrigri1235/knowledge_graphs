"""draft tests, slice d: DRF-137..DRF-180 (DRF-151 removed)."""
from __future__ import annotations

import copy
import types

import pytest

from v5 import helpers, ontology
from v5.draft import (
    DraftError,
    apply_draft,
    from_dict,
    normalize_draft,
    render_question,
    validate_draft,
)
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

R_BASE_DICTS = [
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


def _o():
    return ontology.from_dict(copy.deepcopy(O_LIB))


def _rules():
    from v5.draft import Rule
    return [Rule.from_dict(copy.deepcopy(r)) for r in R_BASE_DICTS]


def _d():
    return copy.deepcopy(D_OK)


def _q(**kw):
    q = copy.deepcopy(Q_OK)
    q.update(kw)
    return q


def _code(name, expr="loan__renewals < 2", sentences=("S5",)):
    return {"name": name, "expr": expr, "value_type": "boolean", "derived_from": ["loan__renewals"],
            "sentences": list(sentences), "about": None}


def _helper(name):
    return {"name": name, "params": ["a", "b"], "docstring": "Days from a to b.",
            "python": f"def {name}(a, b):\n    return b - a", "sentences": ["S8"], "about": None}


def _sub(name, parent="member"):
    return {"name": name, "parent": parent, "test_expr": "member__role == 'x'", "test_item": None,
            "sentences": ["S6"], "about": None}


def _problems(d):
    return {(p.part, p.kind) for p in validate_draft(d, _o(), CH2, _rules())}


def _norm(d, chunk_id="C2"):
    return normalize_draft(from_dict(d), _o(), _rules(), chunk_id)


def _kinds(ws):
    return [w.kind for w in ws]


# ---------- DRF-137..143 ----------

def test_DRF_137_second_empty_not_top():
    d = _d()
    d["question_items"][0]["second"] = ""
    probs = validate_draft(d, _o(), CH2, _rules())
    assert probs
    assert not any(p.part == "top" for p in probs)


def test_DRF_138_second_wording_not_a_problem():
    d = _d()
    d["question_items"][0]["second"] = "Does the member agree to the new due date?"
    probs = validate_draft(d, _o(), CH2, _rules())
    assert not any(p.kind == "second_wording" for p in probs)
    assert probs == []


def test_DRF_139_second_equals_render():
    d = _d()
    d["question_items"][0]["second"] = render_question(Q_OK)
    out, ws = _norm(d)
    sw = [w for w in ws if w.kind == "second_wording"]
    assert len(sw) == 1
    assert sw[0].part == "question_item:member_agreed"
    assert sw[0].chunk == "C2"
    assert [q["name"] for q in out.question_items] == ["member_agreed"]


def test_DRF_140_equal_after_lower_and_spaces():
    d = _d()
    d["question_items"][0]["second"] = render_question(Q_OK).lower().replace("\n", "   ")
    _, ws = _norm(d)
    assert "second_wording" in _kinds(ws)


def test_DRF_141_second_longer_than_render():
    d = _d()
    d["question_items"][0]["second"] = render_question(Q_OK) + " Please answer."
    _, ws = _norm(d)
    assert "second_wording" in _kinds(ws)


def test_DRF_142_second_same_length():
    d = _d()
    n = len(render_question(Q_OK))
    second = ("x" * n)
    assert len(second) == n
    d["question_items"][0]["second"] = second
    _, ws = _norm(d)
    assert "second_wording" in _kinds(ws)


def test_DRF_143_second_shorter_no_warning():
    _, ws = _norm(_d())
    assert "second_wording" not in _kinds(ws)


# ---------- DRF-144..150 render ----------

RENDER_FULL = ("Does the member agree to the new due date?\nThe arguments that matter: renew_loan__new_due_date.\n"
               "Yes, in any words: yes; ok.\nNo: no; maybe.\nDefault: Treat unclear answers as no.")


def test_DRF_144_render_full():
    assert render_question(Q_OK) == RENDER_FULL


def test_DRF_145_render_no_key_args():
    assert render_question(_q(key_args=[])) == (
        "Does the member agree to the new due date?\nYes, in any words: yes; ok.\n"
        "No: no; maybe.\nDefault: Treat unclear answers as no.")


def test_DRF_146_render_two_key_args():
    t = render_question(_q(key_args=["renew_loan__new_due_date", "renew_loan__loan_id"]))
    assert t.split("\n")[1] == "The arguments that matter: renew_loan__new_due_date, renew_loan__loan_id."


def test_DRF_147_render_definitions():
    d1 = "'Due date' is the date the loan is due."
    d2 = "'Renewal' extends a loan."
    lines = render_question(_q(definitions=[d1, d2])).split("\n")
    assert len(lines) == 7
    assert d1 in lines[2]
    assert d2 in lines[3]
    assert lines[4].startswith("Yes, in any words:")


def test_DRF_148_render_no_trailing_newline():
    for q in (Q_OK, _q(key_args=[]), _q(key_args=["a", "b"]), _q(definitions=["x is y."]),
              _q(yes_forms=["yes"], no=["no"])):
        text = render_question(q)
        assert not text.endswith("\n")
        assert all(line for line in text.split("\n"))


def test_DRF_149_render_one_form_each():
    lines = render_question(_q(yes_forms=["yes"], no=["no"])).split("\n")
    assert "Yes, in any words: yes." in lines
    assert "No: no." in lines


def test_DRF_150_render_accepts_mapping():
    assert render_question(types.MappingProxyType(Q_OK)) == RENDER_FULL


# ---------- DRF-152..157 subtypes ----------

def _with_sub(**kw):
    d = _d()
    d["subtypes"][0].update(kw)
    return d


def test_DRF_152_subtype_ok_forms():
    assert not any(k == "test_count" for _, k in _problems(_with_sub(test_expr='member__role == "gold"', test_item=None)))
    assert not any(k == "test_count" for _, k in _problems(_with_sub(test_expr=None, test_item="member_verified")))


def test_DRF_153_subtype_test_count():
    drafts = [
        _with_sub(test_expr="member__role == 'gold'", test_item="member_verified"),
        _with_sub(test_expr=None, test_item=None),
        _with_sub(test_expr="", test_item=None),
        _with_sub(test_expr=None, test_item=""),
    ]
    for d in drafts:
        assert ("subtype:gold_member", "test_count") in _problems(d)


def test_DRF_154_parent_unknown():
    d = _with_sub(parent="nobody")
    probs = [p for p in validate_draft(d, _o(), CH2, _rules())
             if (p.part, p.kind) == ("subtype:gold_member", "parent_unknown")]
    assert len(probs) == 1
    assert probs[0].structural is True


def test_DRF_155_parent_forms():
    for parent in ("loan", "premium_member"):
        assert not any(k == "parent_unknown" for _, k in _problems(_with_sub(parent=parent)))
    d = _d()
    d["subtypes"].append(_sub("vip", parent="gold_member"))
    assert not any(k == "parent_unknown" for _, k in _problems(d))


def test_DRF_156_parent_is_item():
    assert ("subtype:gold_member", "parent_unknown") in _problems(_with_sub(parent="loan__renewals"))


def test_DRF_157_missing_subtype_keys():
    for key in ("parent", "sentences"):
        d = _d()
        del d["subtypes"][0][key]
        assert ("subtype:gold_member", "field_missing") in _problems(d)
    d = _d()
    del d["subtypes"][0]["name"]
    assert ("subtypes[0]", "field_missing") in _problems(d)


# ---------- DRF-158..163 helpers ----------

def _with_helper(**kw):
    d = _d()
    d["helper_items"][0].update(kw)
    return d


def test_DRF_158_helper_ok():
    assert not any(part.startswith("helper_item") for part, _ in _problems(_d()))


def test_DRF_159_docstring_empty():
    assert ("helper_item:days_over", "docstring_empty") in _problems(_with_helper(docstring=""))


def test_DRF_160_helper_static():
    src = "import os\ndef days_over(a, b):\n    return 1"
    probs = validate_draft(_with_helper(python=src), _o(), CH2, _rules())
    hs = [p for p in probs if p.kind == "helper_static"]
    assert hs
    assert all(p.part == "helper_item:days_over" for p in hs)
    assert len(hs) == len(helpers.check_helper(src, "days_over", ["a", "b"]))


def test_DRF_161_helper_one_per_problem():
    src = "def other(a, b):\n    return 1"
    probs = validate_draft(_with_helper(python=src), _o(), CH2, _rules())
    hs = [p for p in probs if p.kind == "helper_static"]
    assert len(hs) >= 1
    assert len(hs) == len(helpers.check_helper(src, "days_over", ["a", "b"]))


def test_DRF_162_helper_params_used():
    assert any(k == "helper_static" for _, k in _problems(_with_helper(params=["x", "y"])))


def test_DRF_163_missing_helper_keys():
    for key in ("params", "docstring", "python", "sentences"):
        d = _d()
        del d["helper_items"][0][key]
        assert ("helper_item:days_over", "field_missing") in _problems(d), key


# ---------- DRF-164 ----------

def test_DRF_164_not_checked_list():
    d = _d()
    for name, expr in (("cyc_a", "cyc_b"), ("cyc_b", "cyc_a"), ("odd_call", "nosuchfn(1) and args['x'] == 1")):
        d["code_items"].append({"name": name, "expr": expr, "value_type": "boolean", "derived_from": [],
                                "sentences": ["S5"], "about": None})
    d["question_items"][0]["skip"] = "nosuch_name"
    d["question_items"][0]["skip_value"] = False
    assert validate_draft(d, _o(), CH2, _rules()) == []


# ---------- DRF-165..170 normalize ----------

def test_DRF_165_noop_on_fine_draft():
    out, ws = _norm(_d())
    assert out.to_dict() == from_dict(_d()).to_dict()
    assert ws == []


def test_DRF_166_returns_new_draft():
    draft = from_dict(_d())
    before = draft.to_dict()
    out, _ = normalize_draft(draft, _o(), _rules(), "C2")
    assert out is not draft
    assert draft.to_dict() == before


def test_DRF_167_never_raises():
    d = _d()
    d["code_items"][0]["expr"] = None
    d["code_items"][0]["derived_from"] = None
    d["question_items"][0]["speaker"] = 5
    draft = from_dict(d)
    res = normalize_draft(draft, _o(), None, None)
    assert isinstance(res, tuple) and len(res) == 2
    assert isinstance(res[1], list)


def _bad_speaker():
    d = _d()
    d["question_items"][0]["speaker"] = "customer"
    return d


def test_DRF_168_chunk_id_default():
    _, ws = normalize_draft(from_dict(_bad_speaker()), _o(), _rules())
    bs = [w for w in ws if w.kind == "bad_speaker"]
    assert bs
    assert all(w.chunk is None for w in bs)


def test_DRF_169_chunk_id_from_draft():
    d = _bad_speaker()
    d["chunk_id"] = "C2"
    _, ws = normalize_draft(from_dict(d), _o(), _rules())
    bs = [w for w in ws if w.kind == "bad_speaker"]
    assert bs
    assert all(w.chunk in ("C2", None) for w in bs)


def test_DRF_170_warning_is_not_a_problem():
    try:
        applied = apply_draft(from_dict(_bad_speaker()), _o(), _rules(), "C2")
    except DraftError as e:  # pragma: no cover
        pytest.fail(f"DraftError raised: {e.problems}")
    assert "bad_speaker" in _kinds(applied.warnings)


# ---------- DRF-171..178 name fix-ups ----------

def test_DRF_171_name_in_o_dropped():
    d = _d()
    d["code_items"].append(_code("fines_within_limit", "pay_fine__amount < 50"))
    d["code_items"][1]["derived_from"] = ["pay_fine__amount"]
    out, ws = _norm(d)
    assert [c["name"] for c in out.code_items] == ["under_limit"]
    w = [w for w in ws if w.kind == "name_in_o"]
    assert len(w) == 1
    assert w[0].part == "code_item:fines_within_limit"


def test_DRF_172_name_in_o_other_kinds():
    d = _d()
    d["question_items"].append(_q(name="member_verified"))
    out, ws = _norm(d)
    assert [q["name"] for q in out.question_items] == ["member_agreed"]
    assert any(w.kind == "name_in_o" and w.part == "question_item:member_verified" for w in ws)

    d = _d()
    d["helper_items"].append(_helper("days_between"))
    out, ws = _norm(d)
    assert [h["name"] for h in out.helper_items] == ["days_over"]
    assert any(w.kind == "name_in_o" and w.part == "helper_item:days_between" for w in ws)

    d = _d()
    d["subtypes"].append(_sub("premium_member"))
    out, ws = _norm(d)
    assert [s["name"] for s in out.subtypes] == ["gold_member"]
    assert any(w.kind == "name_in_o" and w.part == "subtype:premium_member" for w in ws)


def test_DRF_173_rules_use_o_copy():
    d = {"no_rule_reason": None,
         "rules": [{"id": "r1", "action": "pay_fine", "condition": "fines_within_limit", "sentences": ["S5"],
                    "description": None, "exception_of": None, "exception_subtype": None}],
         "code_items": [{"name": "fines_within_limit", "expr": "pay_fine__amount < 50", "value_type": "boolean",
                         "derived_from": ["pay_fine__amount"], "sentences": ["S5"], "about": None}],
         "question_items": [], "subtypes": [], "helper_items": []}
    try:
        applied = apply_draft(from_dict(d), _o(), _rules(), "C2")
    except DraftError as e:  # pragma: no cover
        pytest.fail(f"DraftError raised: {e.problems}")
    rule = [r for r in applied.rules if r.id == "C2.r1"]
    assert len(rule) == 1
    assert rule[0].condition == "fines_within_limit"
    recs = [i for i in applied.o.to_dict()["items"] if i["name"] == "fines_within_limit"]
    assert len(recs) == 1
    assert recs[0]["expr"] == "pay_fine__amount < 50"


def test_DRF_174_type_name_as_item_name():
    d = _d()
    d["code_items"].append(_code("loan"))
    out, ws = _norm(d)
    assert [c["name"] for c in out.code_items] == ["under_limit"]
    assert any(w.kind == "name_in_o" and w.part == "code_item:loan" for w in ws)


def test_DRF_175_duplicate_first_kept():
    d = _d()
    d["code_items"] += [_code("dup", "loan__renewals < 2"), _code("dup", "loan__renewals < 5")]
    out, ws = _norm(d)
    dups = [c for c in out.code_items if c["name"] == "dup"]
    assert len(dups) == 1
    assert dups[0]["expr"] == "loan__renewals < 2"
    w = [w for w in ws if w.kind == "name_duplicate"]
    assert len(w) == 1
    assert w[0].part == "code_item:dup"


def test_DRF_176_order_code_before_helper():
    d = _d()
    d["code_items"].append(_code("dup"))
    d["helper_items"].append(_helper("dup"))
    out, ws = _norm(d)
    assert any(c["name"] == "dup" for c in out.code_items)
    assert not any(h["name"] == "dup" for h in out.helper_items)
    assert "name_duplicate" in _kinds(ws)


def test_DRF_177_order_question_helper_subtype():
    d = _d()
    d["question_items"].append(_q(name="dup"))
    d["helper_items"].append(_helper("dup"))
    d["subtypes"].append(_sub("dup"))
    out, ws = _norm(d)
    assert any(q["name"] == "dup" for q in out.question_items)
    assert not any(h["name"] == "dup" for h in out.helper_items)
    assert not any(s["name"] == "dup" for s in out.subtypes)
    assert _kinds(ws).count("name_duplicate") == 2


def test_DRF_178_name_in_o_before_duplicate():
    d = _d()
    d["code_items"].append(_code("fines_within_limit", "pay_fine__amount < 50"))
    d["helper_items"].append(_helper("fines_within_limit"))
    out, ws = _norm(d)
    assert not any(c["name"] == "fines_within_limit" for c in out.code_items)
    assert not any(h["name"] == "fines_within_limit" for h in out.helper_items)
    assert _kinds(ws).count("name_in_o") == 2
    assert "name_duplicate" not in _kinds(ws)


# ---------- DRF-179, 180 ----------

def test_DRF_179_bad_speaker():
    out, ws = _norm(_bad_speaker())
    assert out.question_items[0]["speaker"] == "user"
    bs = [w for w in ws if w.kind == "bad_speaker"]
    assert len(bs) == 1
    assert bs[0].part == "question_item:member_agreed"


@pytest.mark.parametrize("speaker", ["agent", "either", "user"])
def test_DRF_180_good_speakers_untouched(speaker):
    d = _d()
    d["question_items"][0]["speaker"] = speaker
    out, ws = _norm(d)
    assert "bad_speaker" not in _kinds(ws)
    assert out.question_items[0]["speaker"] == speaker
