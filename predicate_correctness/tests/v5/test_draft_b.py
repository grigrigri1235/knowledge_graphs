"""Tests for draft, slice b: DRF-46..91 (validate_draft: reason, sentences, names, rule ids, action, condition, atoms)."""
import copy
import re

import pytest

from v5 import draft, formula, ontology
from v5.draft import Rule, apply_draft, from_dict, normalize_draft, validate_draft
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

CH2 = Chunk(index=1, title="Renewals", sentences=(Sentence("S5", "A."), Sentence("S6", "B."), Sentence("S7", "C."), Sentence("S8", "D.")))
CH1 = Chunk(index=0, title="Old", sentences=CH2.sentences)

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

D_NONE = {"no_rule_reason": "The chunk is a preamble.", "rules": [], "code_items": [], "question_items": [],
          "subtypes": [], "helper_items": []}


def O():
    return ontology.from_dict(copy.deepcopy(O_LIB))


def R_BASE():
    return [Rule.from_dict(copy.deepcopy(r)) for r in R_BASE_D]


def _set(d, path, value):
    parts = re.findall(r"[A-Za-z_]+|\[\d+\]", path)
    cur = d
    for p in parts[:-1]:
        cur = cur[int(p[1:-1])] if p.startswith("[") else cur[p]
    last = parts[-1]
    if last.startswith("["):
        cur[int(last[1:-1])] = value
    else:
        cur[last] = value


def _del(d, path):
    parts = re.findall(r"[A-Za-z_]+|\[\d+\]", path)
    cur = d
    for p in parts[:-1]:
        cur = cur[int(p[1:-1])] if p.startswith("[") else cur[p]
    del cur[parts[-1]]


def ok(*sets, dels=(), base=None):
    """Deep copy of D_OK (or base) with edits; sets are (path, value) pairs."""
    d = copy.deepcopy(base if base is not None else D_OK)
    for path, v in sets:
        _set(d, path, v)
    for path in dels:
        _del(d, path)
    return d


def V(d, chunk=CH2, rules="base"):
    r = R_BASE() if rules == "base" else rules
    return validate_draft(d, O(), chunk, r)


def pk(probs):
    return {(p.part, p.kind) for p in probs}


def kinds(probs):
    return {p.kind for p in probs}


def cond(c):
    return ok(("rules[0].condition", c))


# ---- DRF-46..48 top level reason

def test_DRF_46_reason_with_rules_no_problem():
    assert V(ok(("no_rule_reason", "Not needed."))) == []


def test_DRF_47_reason_with_rules_warning():
    d, warns = normalize_draft(from_dict(ok(("no_rule_reason", "Not needed."))), O(), R_BASE(), "C2")
    hits = [w for w in warns if w.kind == "reason_with_rules"]
    assert len(hits) == 1
    assert hits[0].part == "top"
    assert hits[0].chunk == "C2"


def test_DRF_48_items_with_no_rule():
    d = copy.deepcopy(D_NONE)
    d["code_items"] = copy.deepcopy(D_OK["code_items"])
    assert V(d) == []
    o = O()
    base = R_BASE()
    dd = from_dict(d)
    applied = apply_draft(dd, o, base, "C2")
    assert "under_limit" in {i["name"] for i in applied.o.to_dict()["items"]}
    assert applied.rules == base
    assert len(applied.rules) == 3


# ---- DRF-49..54 sentences

def test_DRF_49_rule_sentences_empty():
    probs = V(ok(("rules[0].sentences", [])))
    assert ("rule:r1", "sentences_empty") in pk(probs)
    assert all(p.structural for p in probs if p.kind == "sentences_empty" and p.part == "rule:r1")


@pytest.mark.parametrize("path,part", [
    ("code_items[0].sentences", "code_item:under_limit"),
    ("question_items[0].sentences", "question_item:member_agreed"),
    ("subtypes[0].sentences", "subtype:gold_member"),
    ("helper_items[0].sentences", "helper_item:days_over"),
])
def test_DRF_50_each_part_kind_sentences_empty(path, part):
    assert (part, "sentences_empty") in pk(V(ok((path, []))))


@pytest.mark.parametrize("bad", [["s5"], ["5"], ["S"], ["S5x"], ["S5", ""]])
def test_DRF_51_sentence_format(bad):
    probs = V(ok(("rules[0].sentences", bad)))
    assert ("rule:r1", "sentence_format") in pk(probs)
    assert all(p.structural for p in probs if p.kind == "sentence_format" and p.part == "rule:r1")


def test_DRF_52_sentence_unknown():
    probs = V(ok(("rules[0].sentences", ["S5", "S99"])), chunk=CH2)
    assert ("rule:r1", "sentence_unknown") in pk(probs)
    assert all(not p.structural for p in probs if p.kind == "sentence_unknown")


def test_DRF_53_chunk_none_skips_unknown():
    assert V(ok(("rules[0].sentences", ["S5", "S99"])), chunk=None) == []


def test_DRF_54_sentence_of_other_chunk():
    assert ("rule:r1", "sentence_unknown") in pk(V(ok(("rules[0].sentences", ["S1"])), chunk=CH2))


# ---- DRF-55..65 names

@pytest.mark.parametrize("name,parts", [
    ("Bad-Name", {"code_item:Bad-Name"}),
    ("1abc", {"code_item:1abc"}),
    ("", {"code_item:", "code_items[0]"}),
])
def test_DRF_55_name_bad(name, parts):
    probs = V(ok(("code_items[0].name", name)))
    bad = [p for p in probs if p.kind == "name_bad"]
    assert bad
    assert {p.part for p in bad} & parts
    assert all(p.structural for p in bad)


@pytest.mark.parametrize("path,part", [
    ("question_items[0].name", "question_item:Bad"),
    ("subtypes[0].name", "subtype:Bad"),
    ("helper_items[0].name", "helper_item:Bad"),
])
def test_DRF_56_name_bad_all_kinds(path, part):
    assert (part, "name_bad") in pk(V(ok((path, "Bad"))))


def test_DRF_57_name_tool():
    probs = V(ok(("code_items[0].name", "renew_loan")))
    assert ("code_item:renew_loan", "name_tool") in pk(probs)
    assert all(p.structural for p in probs if p.kind == "name_tool")


def test_DRF_58_name_tool_helper():
    assert ("helper_item:pay_fine", "name_tool") in pk(V(ok(("helper_items[0].name", "pay_fine"))))


@pytest.mark.parametrize("name", ["today", "db", "class"])
def test_DRF_59_name_reserved(name):
    probs = V(ok(("code_items[0].name", name)))
    res = [p for p in probs if p.kind == "name_reserved"]
    assert res
    assert all(p.structural for p in res)


def test_DRF_60_name_in_o():
    probs = V(ok(("code_items[0].name", "loan__renewals")))
    assert ("code_item:loan__renewals", "name_in_o") in pk(probs)
    assert all(not p.structural for p in probs if p.kind == "name_in_o")


def test_DRF_61_name_in_o_subtype_and_type():
    assert ("subtype:premium_member", "name_in_o") in pk(V(ok(("subtypes[0].name", "premium_member"))))
    assert ("question_item:member", "name_in_o") in pk(V(ok(("question_items[0].name", "member"))))


def test_DRF_62_name_duplicate_across_lists():
    probs = V(ok(("helper_items[0].name", "under_limit")))
    dup = [p for p in probs if p.kind == "name_duplicate"]
    assert dup
    assert all(not p.structural for p in dup)
    assert {p.part for p in dup} & {"code_item:under_limit", "helper_item:under_limit"}


def test_DRF_63_name_duplicate_in_one_list():
    d = ok()
    d["question_items"].append(copy.deepcopy(Q_OK))
    assert "name_duplicate" in kinds(V(d))


def test_DRF_64_name_duplicate_subtype_vs_question():
    assert "name_duplicate" in kinds(V(ok(("question_items[0].name", "gold_member"))))


def test_DRF_65_rule_id_is_not_a_name():
    assert V(ok(("rules[0].id", "under_limit"), ("rules[1].exception_of", "under_limit"))) == []


# ---- DRF-66..73 rule ids

@pytest.mark.parametrize("key,part", [("action", "rule:r1"), ("condition", "rule:r1"),
                                      ("sentences", "rule:r1"), ("id", "rules[0]")])
def test_DRF_66_missing_required_rule_key(key, part):
    probs = V(ok(dels=("rules[0]." + key,)))
    fm = [p for p in probs if p.kind == "field_missing"]
    assert part in {p.part for p in fm}


def test_DRF_67_optional_rule_keys_may_be_absent():
    d = ok(dels=("rules[0].description", "rules[0].exception_of", "rules[0].exception_subtype"))
    assert "field_missing" not in kinds(V(d))


@pytest.mark.parametrize("rid", ["r.1", "", "r 1", "r1!"])
def test_DRF_68_id_bad(rid):
    probs = V(ok(("rules[0].id", rid), ("rules[1].exception_of", rid)))
    bad = [p for p in probs if p.kind == "id_bad"]
    assert bad
    assert all(p.structural for p in bad)


def test_DRF_69_id_allowed_chars():
    assert V(ok(("rules[0].id", "R_1-a"), ("rules[1].exception_of", "R_1-a"))) == []


def test_DRF_70_id_duplicate():
    probs = V(ok(("rules[1].id", "r1")))
    assert ("rule:r1", "id_duplicate") in pk(probs)
    assert all(p.structural for p in probs if p.kind == "id_duplicate")


def test_DRF_71_global_id_taken():
    d = {**ok(), "chunk_id": "C1"}
    probs = V(d, chunk=CH1, rules=R_BASE())
    assert ("rule:r1", "global_id_taken") in pk(probs)
    assert ("rule:r2", "global_id_taken") in pk(probs)
    assert all(p.structural for p in probs if p.kind == "global_id_taken")


def test_DRF_72_global_id_free():
    d = {**ok(("rules[0].id", "r9"), ("rules[1].id", "r8"), ("rules[1].exception_of", "r9")), "chunk_id": "C1"}
    assert "global_id_taken" not in kinds(V(d, chunk=CH1, rules=R_BASE()))


def test_DRF_73_rules_none_skips_global_id():
    d = {**ok(), "chunk_id": "C1"}
    assert "global_id_taken" not in kinds(V(d, chunk=CH1, rules=None))


# ---- DRF-74..77 action

def test_DRF_74_action_unknown():
    probs = V(ok(("rules[0].action", "nope")))
    assert ("rule:r1", "action_unknown") in pk(probs)
    assert all(not p.structural for p in probs if p.kind == "action_unknown")


def test_DRF_75_action_upper_case():
    assert ("rule:r1", "action_unknown") in pk(V(ok(("rules[0].action", "Renew_Loan"))))


@pytest.mark.parametrize("action", ["get_loan", "respond"])
def test_DRF_76_read_tool_and_respond_ok(action):
    d = ok(("rules[0].action", action))
    d["rules"] = d["rules"][:1]
    assert "action_unknown" not in kinds(V(d))


def test_DRF_77_action_is_item_name():
    assert ("rule:r1", "action_unknown") in pk(V(ok(("rules[0].action", "loan__renewals"))))


# ---- DRF-78..83 condition grammar

@pytest.mark.parametrize("c", ["under_limit IMPLIES member_agreed", "ALWAYS under_limit",
                               "EVENTUALLY under_limit", "NEXT under_limit",
                               "under_limit UNTIL member_agreed"])
def test_DRF_78_refused_operators(c):
    probs = V(cond(c))
    hit = [p for p in probs if p.part == "rule:r1" and p.kind == "condition_parse"]
    assert hit
    assert all(not p.structural and p.detail for p in hit)


@pytest.mark.parametrize("c", ["loan__renewals < 2", "3", "under_limit == member_agreed"])
def test_DRF_79_comparison_and_number(c):
    assert ("rule:r1", "condition_parse") in pk(V(cond(c)))


@pytest.mark.parametrize("c", ["under_limit and member_agreed", "not under_limit", "under_limit or member_agreed"])
def test_DRF_80_lower_case_operators(c):
    assert ("rule:r1", "condition_parse") in pk(V(cond(c)))


@pytest.mark.parametrize("c", ["(under_limit AND member_agreed", "", "under_limit AND"])
def test_DRF_81_parens_and_empty(c):
    assert ("rule:r1", "condition_parse") in pk(V(cond(c)))


@pytest.mark.parametrize("c", ["TRUE", "FALSE", "NOT (under_limit OR member_agreed) AND under_limit",
                               "under_limit OR member_agreed AND NOT under_limit", "NOT NOT under_limit"])
def test_DRF_82_valid_forms(c):
    probs = V(cond(c))
    assert [p for p in probs if p.part == "rule:r1"] == []


def test_DRF_83_detail_is_formula_message():
    with pytest.raises(formula.FormulaSyntaxError) as ei:
        formula.parse_condition("a IMPLIES b")
    msg = str(ei.value)
    probs = V(cond("a IMPLIES b"))
    hit = [p for p in probs if p.kind == "condition_parse" and p.part == "rule:r1"]
    assert hit
    assert msg in hit[0].detail


# ---- DRF-84..91 atoms

def test_DRF_84_atom_unknown():
    assert ("rule:r1", "atom_unknown") in pk(V(cond("under_limit AND nope_item")))


@pytest.mark.parametrize("c", ["loan__is_overdue", "premium_member", "member_verified",
                               "get_loan__ok_call", "fines_within_limit", "pay_fine__waived"])
def test_DRF_85_o_boolean_items_ok(c):
    probs = V(cond(c))
    assert not ({"atom_unknown", "atom_not_boolean", "atom_case"} & {p.kind for p in probs if p.part == "rule:r1"})


@pytest.mark.parametrize("c", ["gold_member", "member_agreed", "under_limit"])
def test_DRF_86_draft_items_ok(c):
    probs = V(cond(c))
    assert not ({"atom_unknown", "atom_not_boolean", "atom_case"} & {p.kind for p in probs if p.part == "rule:r1"})


@pytest.mark.parametrize("c", ["loan__renewals", "renew_loan__new_due_date", "pay_fine__amount", "loan__due_date"])
def test_DRF_87_not_boolean(c):
    probs = V(cond(c))
    hit = [p for p in probs if p.kind == "atom_not_boolean" and p.part == "rule:r1"]
    assert hit
    assert all(not p.structural for p in hit)


def test_DRF_88_non_boolean_code_item():
    assert ("rule:r1", "atom_not_boolean") in pk(V(ok(("code_items[0].value_type", "integer"))))


def test_DRF_89_broken_o_record_counts_as_boolean():
    probs = V(cond("old_broken"))
    assert not ({"atom_unknown", "atom_not_boolean"} & {p.kind for p in probs if p.part == "rule:r1"})


def test_DRF_90_tool_name_is_not_an_atom():
    assert ("rule:r1", "atom_unknown") in pk(V(cond("renew_loan")))


def test_DRF_91_helper_name_is_not_boolean_atom():
    probs = V(cond("days_between"))
    assert {p.kind for p in probs if p.part == "rule:r1"} & {"atom_unknown", "atom_not_boolean"}
