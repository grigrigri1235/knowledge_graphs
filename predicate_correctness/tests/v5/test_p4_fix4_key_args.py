"""Part 4 fix 4 (bare key_args): blind tests K8-1..K8-8 from RB/session_c/ar_rulings_part4.md R8.

Contract rows (RB/contracts/draft.md unless noted):
- B29 (question field rules): `key_args_kind` = an entry is not a `call_arg` or `target_id` item of O;
  `key_args_count`, `key_args_repeat`, `key_args_multi_tool`. R8: a bare argument name is resolved first, B43b.
- B43b [AR-P4-R8] (R8, runs before B42): for a non-broken question item q and each string a in key_args:
  an O call_arg/target_id item named a stays; else ACTIONS = actions of draft rules whose condition names q;
  HITS = call_arg items of O with tool in ACTIONS and path == a; exactly one hit -> replace, warn
  `key_arg_resolved`, detail `<a> -> <item>`; any other count -> leave as is.
- B35: `normalize_draft(draft, o, rules, chunk_id=None) -> (Draft, list[DraftWarning])` never raises, returns a new Draft.
- validate_draft(obj, o, chunk, rules) -> list[DraftProblem]: field problems of a raw draft; never raises.
- draft_checks B29/B11 (draft_checks.md): bad key_args problem -> stub reason `bad key_args: ...`.
- ontology.validate(o, *, content_check: Callable|None) -> list[OProblem] (ontology.md [S11]).
- check_and_fix(raw, o, rules, chunk) -> Outcome (S29): normalize, rounds, stubs, `applied` (apply_draft result).
"""
from __future__ import annotations

import copy
import subprocess
import sys
from pathlib import Path

from v5 import ontology
from v5.draft import Rule, from_dict, normalize_draft, validate_draft
from v5.draft_checks import PartRef, check_and_fix
from v5.splitter import Chunk, Sentence


def _call(tool, path):
    return {"name": f"{tool}__{path}", "kind": "call_arg", "provenance": "layer0", "sentences": [],
            "derived_from": [], "tool": tool, "path": path}


def _target(tool):
    return {"name": f"{tool}__target", "kind": "target_id", "provenance": "layer0", "sentences": [],
            "derived_from": [], "tool": tool}


def _wtool(name, args, update=False):
    t = {"name": name, "writes": True, "kind": "write",
         "args": [{"path": p, "value_type": vt, "owner": False} for p, vt in args]}
    if update:
        t.update({"effect": "update", "target_type": "reservation", "target_arg": "reservation_id",
                  "target_source": "tagged"})
        t["args"][0]["refers_to"] = "reservation"
        t["args"][0]["owner"] = True
    else:
        t.update({"effect": "create", "target_type": "reservation", "target_arg": None, "target_source": None})
    return t


O_D = {
    "schema_version": 1, "domain": "air", "about": None,
    "types": [{"name": "reservation", "id_field": "reservation_id",
               "fields": [{"path": "reservation_id", "value_type": "string"}], "foreign_keys": {}}],
    "subtypes": [],
    "tools": [
        {"name": "respond", "writes": False, "kind": "respond",
         "args": [{"path": "text", "value_type": "string", "owner": False}]},
        _wtool("transfer_to_human_agents", [("summary", "string")]),
        _wtool("book_reservation", [("insurance", "string"), ("flights[].date", "string")]),
        _wtool("cancel_reservation", [("reservation_id", "string")], update=True),
        _wtool("send_certificate", [("amount", "number")]),
        _wtool("update_reservation_flights", [("reservation_id", "string")], update=True),
        _wtool("update_reservation_baggages", [("reservation_id", "string")], update=True),
    ],
    "items": [
        _call("transfer_to_human_agents", "summary"),
        _call("book_reservation", "insurance"), _call("book_reservation", "flights[].date"),
        _call("cancel_reservation", "reservation_id"), _target("cancel_reservation"),
        _call("send_certificate", "amount"),
        _call("update_reservation_flights", "reservation_id"), _target("update_reservation_flights"),
        _call("update_reservation_baggages", "reservation_id"), _target("update_reservation_baggages"),
    ],
}

CH = Chunk(index=0, title="C", sentences=(Sentence("S1", "Transfer if out of scope."),
                                          Sentence("S2", "Ask about insurance.")))


def O():
    return ontology.from_dict(copy.deepcopy(O_D))


def Q(name, key_args, **kw):
    d = {"name": name, "speaker": "user", "ask": f"Is {name} true?", "definitions": [],
         "yes_forms": ["yes"], "no": ["no"], "default": "Treat as no.", "key_args": key_args,
         "skip": None, "skip_value": None, "on_unclear": "block", "second": f"{name}?",
         "sentences": ["S1"], "about": None}
    d.update(kw)
    return d


def R(rid, action, cond):
    return {"id": rid, "action": action, "condition": cond, "sentences": ["S1"], "description": None,
            "exception_of": None, "exception_subtype": None}


def D(rules, questions):
    return {"chunk_id": "C1", "no_rule_reason": None, "rules": rules, "code_items": [],
            "question_items": questions, "subtypes": [], "helper_items": []}


def norm(d):
    return normalize_draft(from_dict(d), O(), [], "C1")


def ka_of(draft, name):
    return [q for q in draft.question_items if q["name"] == name][0]["key_args"]


def ka_problems(draft):
    return [p for p in validate_draft(draft.to_dict(), O(), None, []) if p.kind.startswith("key_args")]


def resolved(warns):
    return [w for w in warns if w.kind == "key_arg_resolved"]


CASES = [  # (question, bare, action, item)
    ("request_outside_agent_tools", "summary", "transfer_to_human_agents", "transfer_to_human_agents__summary"),
    ("agent_asked_about_insurance", "insurance", "book_reservation", "book_reservation__insurance"),
    ("insurance_condition_met", "reservation_id", "cancel_reservation", "cancel_reservation__reservation_id"),
    ("user_gave_cancel_reason", "reservation_id", "cancel_reservation", "cancel_reservation__reservation_id"),
    ("user_complained_and_asked_compensation", "amount", "send_certificate", "send_certificate__amount"),
]


def test_K8_1_five_bare_names_resolve():
    for name, bare, action, item in CASES[:3] + CASES[4:]:
        if name == "insurance_condition_met":
            continue
        out, w = norm(D([R("r1", action, name)], [Q(name, [bare])]))
        assert ka_of(out, name) == [item], name
        assert [x.detail for x in resolved(w)] == [f"{bare} -> {item}"], name
        assert ka_problems(out) == [], name
    # C5 shape: 3 rules, 2 questions
    rules = [R("r1", "cancel_reservation", "insurance_condition_met"),
             R("r2", "cancel_reservation", "user_gave_cancel_reason"),
             R("r3", "cancel_reservation", "insurance_condition_met and user_gave_cancel_reason")]
    qs = [Q("insurance_condition_met", ["reservation_id"]), Q("user_gave_cancel_reason", ["reservation_id"])]
    out, w = norm(D(rules, qs))
    for n in ("insurance_condition_met", "user_gave_cancel_reason"):
        assert ka_of(out, n) == ["cancel_reservation__reservation_id"]
    assert len(resolved(w)) == 2
    assert ka_problems(out) == []


def test_K8_2_target_arg_resolves_to_call_arg_not_target():
    out, _ = norm(D([R("r1", "cancel_reservation", "q1")], [Q("q1", ["reservation_id"])]))
    assert ka_of(out, "q1") == ["cancel_reservation__reservation_id"]
    assert ka_of(out, "q1") != ["cancel_reservation__target"]


def test_K8_3_item_form_unchanged_no_warning():
    for name, ka in (("q1", ["transfer_to_human_agents__summary"]), ("q2", ["cancel_reservation__target"])):
        action = "transfer_to_human_agents" if name == "q1" else "cancel_reservation"
        out, w = norm(D([R("r1", action, name)], [Q(name, list(ka))]))
        assert ka_of(out, name) == ka
        assert resolved(w) == []


def test_K8_4_two_actions_ambiguous_stays_and_stubs():
    rules = [R("r1", "update_reservation_flights", "q1"), R("r2", "update_reservation_baggages", "q1")]
    d = D(rules, [Q("q1", ["reservation_id"])])
    out, w = norm(d)
    assert ka_of(out, "q1") == ["reservation_id"]
    assert resolved(w) == []
    assert "key_args_kind" in {p.kind for p in ka_problems(out)}
    res = check_and_fix(copy.deepcopy(d), O(), [], CH)
    found = [s for s in res.stubs if s.part == PartRef("question", "q1")]
    assert len(found) == 1 and found[0].reason.startswith("bad key_args")


def test_K8_5_no_hit_cases_stay_and_stub():
    cases = [
        D([R("r1", "book_reservation", "q1")], [Q("q1", ["summary"])]),
        D([R("r1", "book_reservation", "q1")], [Q("q1", ["date"])]),
        D([R("r1", "book_reservation", "other")], [Q("q1", ["insurance"]), Q("other", [])]),
    ]
    for d in cases:
        out, w = norm(d)
        before = [q["key_args"] for q in d["question_items"]]
        assert [q["key_args"] for q in out.question_items] == before
        assert resolved(w) == []
        res = check_and_fix(copy.deepcopy(d), O(), [], CH)
        found = [s for s in res.stubs if s.part == PartRef("question", "q1")]
        assert len(found) == 1 and found[0].reason.startswith("bad key_args"), res.stubs


def test_K8_6_c1_shape_through_check_and_fix():
    name = "request_outside_agent_tools"
    d = D([R("r1", "transfer_to_human_agents", name)], [Q(name, ["summary"])])
    res = check_and_fix(d, O(), [], CH)
    assert res.lost is None
    assert [s for s in res.stubs if s.part == PartRef("question", name)] == []
    item = res.applied.o.item(name)
    assert list(item.key_args) == ["transfer_to_human_agents__summary"]
    assert not item.broken
    assert not [p for p in ontology.validate(res.applied.o, content_check=None)
                if "key_args" in str(p) or name in str(p)]


def test_K8_7_non_string_entries_no_raise_no_mutation():
    d = D([R("r1", "cancel_reservation", "q1")], [Q("q1", [5, None])])
    draft = from_dict(d)
    snap = copy.deepcopy(draft.to_dict())
    out, _ = normalize_draft(draft, O(), [], "C1")
    assert draft.to_dict() == snap
    assert d["question_items"][0]["key_args"] == [5, None]
    assert ka_of(out, "q1") == [5, None]


def test_K8_8_old_pins_stay_green():
    here = Path(__file__).parent
    ids = [f"{here / 'test_draft_c.py'}::test_DRF_127_key_args_kind",
           f"{here / 'test_draft_checks_c.py'}::test_CK_14_key_args_unknown_name"]
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", *ids], capture_output=True, text=True,
                       cwd=here.parents[1])
    assert r.returncode == 0, r.stdout[-800:]
