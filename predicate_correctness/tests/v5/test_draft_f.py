"""draft, slice f: DRF-226..269 (apply details, broken stubs, merge, library example, misc)."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from v5 import ontology
from v5.draft import (Applied, Draft, DraftError, DraftFormatError, DraftProblem, DraftWarning, Rule,
                      apply_draft, from_dict, merge, normalize_draft, render_question, schema,
                      strip_runner_keys, validate_draft)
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


def CH2():
    return Chunk(index=1, title="Renewals",
                 sentences=(Sentence("S5", "A."), Sentence("S6", "B."), Sentence("S7", "C."), Sentence("S8", "D.")))


def CH1():
    return Chunk(index=0, title="Old", sentences=CH2().sentences)


_PATH = re.compile(r"([A-Za-z_]+)|\[(\d+)\]")


def _walk(path):
    return [(m.group(1) if m.group(1) is not None else int(m.group(2))) for m in _PATH.finditer(path)]


def edit(base, *pairs):
    """edit(D_OK, ('rules[0].action', 'x')) -> deep copy with edits; a value of DEL deletes the key."""
    d = copy.deepcopy(base)
    for path, val in pairs:
        keys = _walk(path)
        cur = d
        for k in keys[:-1]:
            cur = cur[k]
        if val is DEL:
            del cur[keys[-1]]
        else:
            cur[keys[-1]] = val
    return d


class _Del:
    pass


DEL = _Del()


def probs(x, chunk="CH2", rules="R_BASE"):
    c = CH2() if chunk == "CH2" else chunk
    r = R_BASE() if rules == "R_BASE" else rules
    return validate_draft(x, O(), c, r)


def pset(x, **kw):
    return {(p.part, p.kind) for p in probs(x, **kw)}


def rec(applied, kind, name):
    return [r for r in applied.o.to_dict()[kind] if r["name"] == name][0]


def do_apply(d, o=None, rules=None, chunk_id="C2"):
    return apply_draft(from_dict(d), O() if o is None else o, R_BASE() if rules is None else rules, chunk_id)


def do_merge(d, chunk_id="C2"):
    return merge(from_dict(d), O(), R_BASE(), chunk_id)


def r1_expected():
    return Rule(id="C2.r1", chunk="C2", action="renew_loan", condition="under_limit AND member_agreed",
                sentences=["S5"], description=None, exception_of=None, exception_subtype=None)


def _find_root():
    p = Path(__file__).resolve()
    for a in p.parents:
        if (a / "v5_architechture" / "rule_building" / "specs" / "draft_format.md").exists():
            return a
    raise RuntimeError("repo root not found")


def spec_block(tag):
    text = (_find_root() / "v5_architechture" / "rule_building" / "specs" / "draft_format.md").read_text()
    m = re.search(r"```json " + re.escape(tag) + r"\n(.*?)\n```", text, re.S)
    return json.loads(m.group(1))


def CH_LIB():
    return Chunk(index=1, title="Renewals", sentences=tuple(Sentence(s, "x.") for s in ("S5", "S6", "S7", "S8", "S9", "S12")))



# ---------------------------------------------------------------- tests

def test_DRF_226_normalize_warnings_returned():
    a = do_apply(edit(D_OK, ("question_items[0].speaker", "customer")))
    assert len(a.warnings) == 1
    assert a.warnings[0].kind == "bad_speaker"
    assert a.warnings[0].chunk == "C2"


def test_DRF_227_name_in_o_dropped_on_apply():
    d = edit(D_OK)
    d["code_items"].append({"name": "fines_within_limit", "expr": "pay_fine__amount < 50", "value_type": "boolean",
                            "derived_from": ["pay_fine__amount"], "sentences": ["S5"], "about": None})
    a = do_apply(d)
    names = [r["name"] for r in a.o.to_dict()["items"]]
    assert names.count("fines_within_limit") == 1
    assert "name_in_o" in [w.kind for w in a.warnings]


def test_DRF_228_name_duplicate_on_apply():
    d = edit(D_OK)
    for _ in range(2):
        d["code_items"].append({"name": "dup", "expr": "loan__renewals < 3", "value_type": "boolean",
                                "derived_from": ["loan__renewals"], "sentences": ["S5"], "about": None})
    a = do_apply(d)
    assert [r["name"] for r in a.o.to_dict()["items"]].count("dup") == 1
    assert "name_duplicate" in [w.kind for w in a.warnings]


def test_DRF_229_broken_question_stub():
    d = edit(D_OK, ("question_items[0]", {"name": "member_agreed", "sentences": ["S7"], "broken": True,
                                          "broken_reason": "bad second"}))
    a = do_merge(d)
    r = rec(a, "items", "member_agreed")
    assert r["kind"] == "non_code"
    assert r["broken"] is True
    assert r["broken_reason"] == "bad second"
    assert r["provenance"] == "added"
    assert r["sentences"] == ["S7"]


def _broken_code_draft():
    return edit(D_OK, ("code_items[0]", {"name": "under_limit", "expr": None, "value_type": None,
                                         "derived_from": [], "sentences": ["S5"], "broken": True,
                                         "broken_reason": "x"}))


def test_DRF_230_broken_code_stub():
    r = rec(do_merge(_broken_code_draft()), "items", "under_limit")
    assert r["kind"] == "code"
    assert r["broken"] is True
    assert r["broken_reason"] == "x"
    assert r["expr"] is None


def test_DRF_231_broken_subtype_stub():
    d = edit(D_OK, ("subtypes[0]", {"name": "gold_member", "parent": "member", "test_expr": None, "test_item": None,
                                    "sentences": ["S6"], "broken": True, "broken_reason": "x"}))
    r = rec(do_merge(d), "subtypes", "gold_member")
    assert r["broken"] is True
    assert r["broken_reason"] == "x"
    assert r.get("test") is None


def test_DRF_232_wrong_type_content_key_becomes_null():
    d = edit(D_OK, ("question_items[0]", {"name": "member_agreed", "sentences": ["S7"], "broken": True,
                                          "broken_reason": "x", "key_args": "oops", "skip": 7, "second": ["x"]}))
    r = rec(do_merge(d), "items", "member_agreed")
    assert r["key_args"] is None
    assert r["skip"] is None
    assert r["second"] is None


def test_DRF_233_apply_skips_content_checks_for_broken():
    do_apply(_broken_code_draft())


def test_DRF_234_broken_atom_not_checked_as_boolean():
    do_apply(edit(_broken_code_draft(), ("rules[0].condition", "under_limit")))


def test_DRF_235_broken_item_faces_name_checks():
    d = edit(D_OK, ("code_items[0]", {"name": "renew_loan", "expr": None, "value_type": None, "derived_from": [],
                                      "sentences": ["S5"], "broken": True, "broken_reason": "x"}),
              ("rules[0].condition", "member_agreed"))
    with pytest.raises(DraftError) as ei:
        do_apply(d)
    assert "name_tool" in [p.kind for p in ei.value.problems]


def test_DRF_236_broken_with_empty_reason_is_not_broken():
    d = edit(D_OK, ("code_items[0]", {"name": "under_limit", "expr": "nosuchfn(1)", "value_type": "boolean",
                                      "derived_from": [], "sentences": ["S5"], "broken": True,
                                      "broken_reason": ""}))
    with pytest.raises(DraftError):
        do_apply(d)


def test_DRF_237_broken_key_on_helper_ignored():
    d = edit(D_OK, ("helper_items[0].broken", True), ("helper_items[0].broken_reason", "x"))
    a = do_merge(d)
    r = rec(a, "items", "days_over")
    assert r["python"] == D_OK["helper_items"][0]["python"]
    assert r["params"] == ["a", "b"]


def test_DRF_238_broken_key_on_rule_ignored():
    d = edit(D_OK, ("rules[0].broken", True), ("rules[0].broken_reason", "x"))
    a = do_merge(d)
    assert isinstance(a.rules[3], Rule)
    assert a.rules[3] == r1_expected()


def _snapshot(o, rules, draft):
    return (copy.deepcopy(o.to_dict()), [r.to_dict() for r in rules], copy.deepcopy(draft.to_dict()))


def test_DRF_239_inputs_unchanged_on_success():
    o, rules, draft = O(), R_BASE(), from_dict(D_OK)
    before = _snapshot(o, rules, draft)
    apply_draft(draft, o, rules, "C2")
    assert _snapshot(o, rules, draft) == before


def test_DRF_240_inputs_unchanged_on_raise():
    o, rules, draft = O(), R_BASE(), from_dict(edit(D_OK, ("rules[0].action", "nope")))
    before = _snapshot(o, rules, draft)
    with pytest.raises(DraftError):
        apply_draft(draft, o, rules, "C2")
    assert _snapshot(o, rules, draft) == before


def test_DRF_241_result_is_new_objects():
    o, rules = O(), R_BASE()
    a = apply_draft(from_dict(D_OK), o, rules, "C2")
    assert a.o is not o
    assert a.rules is not rules
    a.rules.append(a.rules[0])
    assert len(rules) == 3


def test_DRF_242_library_example():
    o_libx = spec_block("o-library")
    d_lib = spec_block("draft-library")
    base = ontology.from_dict(copy.deepcopy(o_libx))
    a = apply_draft(from_dict(d_lib), base, [], "C2")
    assert [r.id for r in a.rules] == ["C2.r%d" % i for i in range(1, 7)]
    r5 = a.rules[4]
    assert r5.exception_of == "C2.r1"
    assert r5.exception_subtype == "staff_member"
    old, new = o_libx["items"], a.o.to_dict()["items"]

    def count(items, kind):
        return len([x for x in items if x["kind"] == kind])

    assert count(new, "code") - count(old, "code") == 4
    assert count(new, "non_code") - count(old, "non_code") == 1
    assert count(new, "helper") - count(old, "helper") == 1
    assert len(a.o.to_dict()["subtypes"]) - len(o_libx["subtypes"]) == 1


def test_DRF_243_merge_does_no_checks():
    d = edit(D_OK, ("rules[0].action", "nope"), ("rules[0].condition", "a IMPLIES b"))
    a = do_merge(d)
    assert a.rules[3].action == "nope"
    assert a.rules[3].condition == "a IMPLIES b"


def test_DRF_244_merge_rules_in_draft_order():
    a = do_merge(D_OK)
    assert [r.id for r in a.rules] == ["C1.r1", "C1.r2", "C1.r3", "C2.r1", "C2.r2"]
    assert a.warnings == []


def test_DRF_245_merge_grown_o_loads():
    a = do_merge(D_OK)
    ontology.from_dict(a.o.to_dict())


def test_DRF_246_merge_does_not_normalize():
    a = do_merge(edit(D_OK, ("question_items[0].on_unclear", None)))
    assert rec(a, "items", "member_agreed")["on_unclear"] in ("block", None)
    assert a.warnings == []


def test_DRF_248_merge_inputs_unchanged():
    o, rules, draft = O(), R_BASE(), from_dict(D_OK)
    before = _snapshot(o, rules, draft)
    merge(draft, o, rules, "C2")
    assert _snapshot(o, rules, draft) == before


def _cleared_skip_draft():
    return edit(D_OK, ("question_items[0].skip", None), ("question_items[0].skip_value", True))


def test_DRF_249_cleared_skip_written_as_given():
    r = rec(do_merge(_cleared_skip_draft()), "items", "member_agreed")
    assert r["skip"] is None
    assert r["skip_value"] is True


def test_DRF_250_cleared_skip_applies():
    a = do_apply(_cleared_skip_draft())
    r = rec(a, "items", "member_agreed")
    assert r["skip"] is None
    assert r["skip_value"] is True


def test_DRF_251_no_cleared_skip_value_key():
    assert "cleared_skip_value" not in json.dumps(schema())


def _problems_for(cases):
    out = {}
    for kind, x, kw in cases:
        out[kind] = probs(x, **kw)
    return out


def test_DRF_252_structural_true():
    ch1 = {"chunk": CH1(), "rules": "R_BASE"}
    cases = [
        ("name_bad", edit(D_OK, ("code_items[0].name", "Bad-Name")), {}),
        ("name_tool", edit(D_OK, ("code_items[0].name", "renew_loan")), {}),
        ("name_reserved", edit(D_OK, ("code_items[0].name", "today")), {}),
        ("parent_unknown", edit(D_OK, ("subtypes[0].parent", "nobody")), {}),
        ("sentences_empty", edit(D_OK, ("rules[0].sentences", [])), {}),
        ("sentence_format", edit(D_OK, ("rules[0].sentences", ["s5"])), {}),
        ("id_bad", edit(D_OK, ("rules[0].id", "r.1"), ("rules[1].exception_of", "r.1")), {}),
        ("id_duplicate", edit(D_OK, ("rules[1].id", "r1")), {}),
        ("global_id_taken", {**copy.deepcopy(D_OK), "chunk_id": "C1"}, ch1),
    ]
    res = _problems_for(cases)
    for kind, ps in res.items():
        hit = [p for p in ps if p.kind == kind]
        assert hit, kind
        assert all(p.structural is True for p in hit), kind


def test_DRF_253_structural_false():
    d_dup = edit(D_OK)
    d_dup["code_items"].append(copy.deepcopy(d_dup["code_items"][0]))
    d_inO = edit(D_OK, ("code_items[0].name", "fines_within_limit"), ("rules[0].condition", "member_agreed"))
    d_helper = edit(D_OK, ("helper_items[0].python", "x = 1"))
    cases = [
        ("sentence_unknown", edit(D_OK, ("rules[0].sentences", ["S99"])), {}),
        ("name_in_o", d_inO, {}),
        ("name_duplicate", d_dup, {}),
        ("action_unknown", edit(D_OK, ("rules[0].action", "nope")), {}),
        ("condition_parse", edit(D_OK, ("rules[0].condition", "a IMPLIES b")), {}),
        ("atom_unknown", edit(D_OK, ("rules[0].condition", "nosuch")), {}),
        ("atom_not_boolean", edit(D_OK, ("rules[0].condition", "loan__renewals")), {}),
        ("exception_pair", edit(D_OK, ("rules[1].exception_subtype", None)), {}),
        ("exception_parent_missing", edit(D_OK, ("rules[1].exception_of", "zz")), {}),
        ("speaker_bad", edit(D_OK, ("question_items[0].speaker", "customer")), {}),
        ("second_empty", edit(D_OK, ("question_items[0].second", "")), {}),
        ("test_count", edit(D_OK, ("subtypes[0].test_item", "member_agreed")), {}),
        ("docstring_empty", edit(D_OK, ("helper_items[0].docstring", "")), {}),
        ("helper_static", d_helper, {}),
        ("field_missing", edit(D_OK, ("code_items[0].expr", DEL)), {}),
        ("value_type_bad", edit(D_OK, ("code_items[0].value_type", "nope")), {}),
        ("shape", edit(D_OK, ("rules", "oops")), {}),
    ]
    res = _problems_for(cases)
    for kind, ps in res.items():
        hit = [p for p in ps if p.kind == kind]
        assert hit, kind
        assert all(p.structural is False for p in hit), kind


def test_DRF_254_validate_never_raises():
    x = {"no_rule_reason": None, "rules": [{}], "code_items": [{}], "question_items": [{}], "subtypes": [{}],
         "helper_items": [{}]}
    ps = probs(x)
    assert isinstance(ps, list)
    assert all(p.part for p in ps)


def test_DRF_255_part_id_fallback_code_item():
    assert "code_items[0]" in {p.part for p in probs(edit(D_OK, ("code_items[0].name", DEL)))}


def test_DRF_256_part_id_fallback_rule():
    assert "rules[0]" in {p.part for p in probs(edit(D_OK, ("rules[0].id", DEL)))}


def test_DRF_257_problems_are_draftproblem():
    ps = probs(edit(D_OK, ("rules[0].action", "nope"), ("question_items[0].speaker", "x")))
    assert ps
    for p in ps:
        assert isinstance(p, DraftProblem)
        assert p.part and p.kind and p.detail


def test_DRF_258_reuse_of_o_item():
    d = {"no_rule_reason": None,
         "rules": [{"id": "r1", "action": "pay_fine", "condition": "fines_within_limit", "sentences": ["S5"],
                    "description": None, "exception_of": None, "exception_subtype": None}],
         "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}
    assert probs(d) == []


def test_DRF_259_library_drafts_validate_clean():
    o = ontology.from_dict(spec_block("o-library"))
    d_lib = spec_block("draft-library")
    d_none = spec_block("draft-library-none")
    assert validate_draft(d_lib, o, CH_LIB(), []) == []
    assert validate_draft(d_none, o, CH_LIB(), []) == []
    assert validate_draft(d_lib, o, CH_LIB(), None) == []


def test_DRF_260_from_dict_does_not_mutate():
    d = copy.deepcopy(D_OK)
    before = copy.deepcopy(d)
    from_dict(d)
    assert d == before


def test_DRF_261_part_dicts_are_copies():
    d = copy.deepcopy(D_OK)
    before = copy.deepcopy(d)
    dr = from_dict(d)
    dr.rules[0]["action"] = "zzz"
    assert d == before


def test_DRF_262_same_local_id_across_chunks_is_fine():
    x = {**copy.deepcopy(D_OK), "chunk_id": "C2"}
    assert "global_id_taken" not in [p.kind for p in probs(x)]
    do_apply(D_OK)


def test_DRF_263_global_id_taken_by_earlier_apply():
    a = do_apply(D_OK)
    with pytest.raises(DraftError) as ei:
        apply_draft(from_dict(D_OK), a.o, a.rules, "C2")
    assert "global_id_taken" in [p.kind for p in ei.value.problems]


def test_DRF_264_multiple_faults_in_one_item():
    d = edit(D_OK, ("question_items[0].speaker", "x"), ("question_items[0].ask", "no mark"),
             ("question_items[0].yes_forms", []))
    kinds = {p.kind for p in probs(d) if p.part == "question_item:member_agreed"}
    assert {"speaker_bad", "ask_no_question_mark", "list_empty"} <= kinds


def test_DRF_265_sentences_on_every_rule():
    ps = probs(edit(D_OK, ("rules[1].sentences", [])))
    assert {p.part for p in ps if p.kind == "sentences_empty"} == {"rule:r2"}


def test_DRF_266_merge_never_raises_on_accepted_draft():
    d = {"rules": [{"id": 5, "action": ["x"], "condition": None, "sentences": "S5"}]}
    assert isinstance(merge(from_dict(d), O(), R_BASE(), "C2"), Applied)


def test_DRF_267_draftformaterror_is_draft_error():
    with pytest.raises(DraftFormatError) as ei:
        from_dict({**copy.deepcopy(D_OK), "extra": 1})
    assert isinstance(ei.value, DraftError)
    assert ei.value.problems
    assert all(isinstance(p, DraftProblem) for p in ei.value.problems)


def test_DRF_268_subtypes_appended():
    a = do_apply(D_OK)
    assert [t["name"] for t in a.o.to_dict()["subtypes"]] == ["premium_member", "gold_member"]


def test_DRF_269_chunk_id_checked_first():
    with pytest.raises(DraftError):
        apply_draft(from_dict(edit(D_OK, ("rules[0].action", "nope"))), O(), R_BASE(), chunk_id="")
