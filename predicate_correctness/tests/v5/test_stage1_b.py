"""Stage 1 tests, slice b: S1-46..S1-77 and S1-140..S1-157. Cases: cases/stage1.md."""
import copy
import json
from pathlib import Path

import pytest

from v5 import draft, ontology, splitter
from v5.backends import AnswerPending, BackendError, FakeBackend, StaleAnswer
from v5.splitter import Chunk, Sentence
from v5.stage1 import (Stage1Aborted, Stage1Interrupted, Stage1Pending,
                       run_stage1)
from v5.stage1.prompt import build_request, user_prompt

# ---------------------------------------------------------------- fixtures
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


def J(d):
    return json.dumps(d)


def C(i, sents, title=""):
    return Chunk(index=i - 1, title=title,
                 sentences=tuple(Sentence(s, t) for s, t in sents))


CH1 = C(1, [("S1", "A loan may be renewed at most twice.")], title="Renewals")
CH2 = C(2, [("S2", "Staff may renew any time."), ("S3", "Fees are waived for staff.")], title="Staff")
CH3 = C(3, [("S4", "Overdue loans cannot be renewed.")])
CH_EMPTY = C(4, [])


def RULE(rid, sid, cond):
    return {"id": rid, "action": "renew_loan", "condition": cond, "sentences": [sid],
            "description": "d", "exception_of": None, "exception_subtype": None}


def _draft(**kw):
    d = {"no_rule_reason": None, "rules": [], "code_items": [], "question_items": [],
         "subtypes": [], "helper_items": []}
    d.update(kw)
    return d


def D_RULE(rid, sid):
    return _draft(rules=[RULE(rid, sid, "TRUE")])


D_NORULE = _draft(no_rule_reason="Background only.")


def IS_BIG(sid):
    return {"name": "is_big", "expr": "loan__renewals > 1", "value_type": "boolean",
            "derived_from": ["loan__renewals"], "sentences": [sid], "about": None}


def D_NORULE_ITEM(sid):
    return _draft(no_rule_reason="Background only.", code_items=[IS_BIG(sid)])


def D_BADRULE(sid):
    return _draft(rules=[RULE("r1", sid, "no_such_item")])


STUB_CODE = {"name": "odd_check", "expr": "no_such_fn(1)", "value_type": "boolean",
             "derived_from": [], "sentences": ["S1"], "about": None}
Q_ITEM = {"name": "staff_ok", "speaker": "user", "ask": "Does the member agree to the renewal?",
          "definitions": [], "yes_forms": ["yes", "ok"], "no": ["maybe"],
          "default": "If no message agrees, answer no.", "key_args": [], "skip": None,
          "skip_value": None, "on_unclear": "block", "second": "Did the member say yes?",
          "sentences": ["S1"], "about": None}
Q_STUB = dict(Q_ITEM, second="")
SUBTYPE = {"name": "heavy_loan", "parent": "loan", "test_expr": "loan__renewals > 2",
           "test_item": None, "sentences": ["S1"], "about": None}
HELPER_OK = {"name": "twice", "params": ["x"], "docstring": "Two times x.",
             "python": "def twice(x):\n    return x * 2\n", "sentences": ["S1"], "about": None}
HELPER_BAD = {"name": "bad_helper", "params": ["x"], "docstring": "Opens a file.",
              "python": "def bad_helper(x):\n    return open(x)\n", "sentences": ["S1"], "about": None}
HELPER_REC = {"name": "has_rec", "params": ["r"], "docstring": "True when r is set.",
              "python": "def has_rec(r):\n    return r is not None\n", "sentences": ["S1"], "about": None}

D_STUB = _draft(rules=[RULE("r1", "S1", "odd_check")], code_items=[STUB_CODE])
D_TWO_FAULTS = _draft(rules=[RULE("r1", "S1", "odd_check"), RULE("r2", "S1", "no_such_item")],
                      code_items=[STUB_CODE])
D_ALL_PARTS = _draft(rules=[RULE("r1", "S1", "TRUE")], code_items=[IS_BIG("S1")],
                     question_items=[Q_ITEM], subtypes=[SUBTYPE], helper_items=[HELPER_OK])
D_UNCHECKED_C1 = _draft(
    rules=[RULE("r1", "S1", "loan_known")], helper_items=[HELPER_REC],
    code_items=[{"name": "loan_known", "expr": "has_rec(db('loan', 'L1'))",
                 "value_type": "boolean", "derived_from": [], "sentences": ["S1"], "about": None}])
D_UNCHECKED_C2 = _draft(
    rules=[RULE("r1", "S2", "loan_known_two")],
    code_items=[{"name": "loan_known_two", "expr": "has_rec(db('loan', 'L2'))",
                 "value_type": "boolean", "derived_from": [], "sentences": ["S2"], "about": None}])

RULES_C1 = [draft.Rule(id="C1.r1", chunk="C1", action="renew_loan", condition="TRUE",
                       sentences=["S1"], description="d", exception_of=None,
                       exception_subtype=None)]


def mk_o():
    return ontology.from_dict(copy.deepcopy(O_BASE))


def run(chunks, answers, o=None, default=None):
    o = o if o is not None else mk_o()
    be = FakeBackend(answers, default=default) if default is not None else FakeBackend(answers)
    return run_stage1(chunks, o, be), be


def raiser(exc):
    def f(request):
        raise exc
    return f


def ids(rules):
    return [r.id for r in rules]


def keys(be):
    return [c[0] for c in be.calls]


# ------------------------------------------------- result fields: stubs etc.
def test_S1_46_stub_code():
    r, _ = run([CH1], {"stage1_C1": J(D_STUB)})
    assert r.lost_chunks == []
    assert ids(r.rules) == ["C1.r1"]
    assert len(r.stubs) == 1
    s = r.stubs[0]
    assert set(s) == {"chunk", "kind", "name", "reason"}
    assert s["chunk"] == "C1" and s["kind"] == "code" and s["name"] == "odd_check"
    assert isinstance(s["reason"], str) and s["reason"]
    assert r.added_parts == 1
    assert r.o.item("odd_check") is not None


def test_S1_47_two_faults_events():
    r, _ = run([CH1], {"stage1_C1": J(D_TWO_FAULTS)})
    assert r.lost_chunks == []
    assert any(e["kind"] == "part_stubbed" and e["part"] == "odd_check"
               and e["stage"] == "stage1" and e["chunk"] == "C1" for e in r.events)
    assert any(e["kind"] == "part_dropped" and e["part"] == "C1.r2"
               and e["stage"] == "stage1" and e["chunk"] == "C1" for e in r.events)
    assert ids(r.rules) == ["C1.r1"]


def test_S1_48_all_parts_counted():
    r, _ = run([CH1], {"stage1_C1": J(D_ALL_PARTS)})
    assert r.added_parts == 3
    assert r.stubs == []
    assert r.dropped_helpers == []
    assert r.o.item("twice") is not None


def test_S1_49_question_stub_counted():
    d = dict(D_ALL_PARTS, question_items=[Q_STUB])
    r, _ = run([CH1], {"stage1_C1": J(d)})
    assert r.added_parts == 3
    assert len(r.stubs) == 1
    s = r.stubs[0]
    assert {k: s[k] for k in ("chunk", "kind", "name")} == {"chunk": "C1", "kind": "question", "name": "staff_ok"}
    assert set(s) == {"chunk", "kind", "name", "reason"}
    assert isinstance(s["reason"], str) and s["reason"]


def test_S1_50_bad_pattern_dropped_no_stub():
    d = _draft(rules=[RULE("r1", "S1", "TRUE")], code_items=[dict(IS_BIG("S1"), name="Is_Big")])
    r, _ = run([CH1], {"stage1_C1": J(d)})
    assert r.added_parts == 0
    assert r.stubs == []
    assert r.dropped_rules == []
    assert r.dropped_helpers == []
    assert r.o.item("Is_Big") is None
    assert ids(r.rules) == ["C1.r1"]


def test_S1_51_bad_helper_dropped():
    d = _draft(rules=[RULE("r1", "S1", "TRUE")], helper_items=[HELPER_BAD])
    r, _ = run([CH1], {"stage1_C1": J(d)})
    assert r.dropped_helpers == [{"chunk": "C1", "name": "bad_helper", "reason": "broken helper"}]
    assert r.stubs == []
    assert r.added_parts == 0
    assert r.o.item("bad_helper") is None
    assert ids(r.rules) == ["C1.r1"]


def test_S1_52_rules_reaching_stub():
    r, _ = run([CH1], {"stage1_C1": J(D_STUB)})
    assert r.rules_reaching_stub == ["C1.r1"]


def test_S1_53_clean_draft_all_empty():
    r, _ = run([CH1], {"stage1_C1": J(D_RULE("r1", "S1"))})
    assert r.stubs == []
    assert r.dropped_rules == []
    assert r.dropped_helpers == []
    assert r.rules_reaching_stub == []
    assert r.unchecked_reads == 0
    assert r.events == []
    assert r.added_parts == 0


def test_S1_54_unchecked_reads_summed():
    r, _ = run([CH1, CH2], {"stage1_C1": J(D_UNCHECKED_C1), "stage1_C2": J(D_UNCHECKED_C2)})
    assert r.unchecked_reads == 2
    assert r.lost_chunks == []


def test_S1_55_drafts_per_chunk():
    r, _ = run([CH1, CH2], {"stage1_C1": J(D_RULE("r1", "S1")), "stage1_C2": J(D_RULE("r1", "S2"))})
    assert list(r.drafts) == ["C1", "C2"]
    top = {"no_rule_reason", "rules", "code_items", "question_items", "subtypes", "helper_items"}
    for v in r.drafts.values():
        assert isinstance(v, dict)
        assert top <= set(v)


def test_S1_56_lost_chunk_not_in_drafts():
    r, _ = run([CH1], {"stage1_C1": "not json"})
    assert "C1" not in r.drafts


def test_S1_57_lost_chunk_adds_no_drop():
    r, _ = run([CH1], {"stage1_C1": J({"rules": "x"})})
    assert r.lost_chunks == ["C1"]
    assert r.dropped_rules == []


# ------------------------------------------------------------ backend errors
def test_S1_60_backend_error_aborts():
    err = BackendError("boom")
    with pytest.raises(Stage1Aborted) as ei:
        run([CH1, CH2], {"stage1_C1": J(D_RULE("r1", "S1")), "stage1_C2": raiser(err)})
    e = ei.value
    assert e.status == "aborted at C2"
    assert e.chunk_id == "C2"
    assert e.__cause__ is err
    assert ids(e.partial.rules) == ["C1.r1"]
    assert e.partial.status == "aborted at C2"


def test_S1_61_abort_first_chunk():
    o = mk_o()
    be = FakeBackend({"stage1_C1": raiser(BackendError("boom"))})
    with pytest.raises(Stage1Aborted) as ei:
        run_stage1([CH1], o, be)
    assert ei.value.partial.rules == []
    assert ei.value.partial.status == "aborted at C1"
    assert len(be.calls) == 1


def test_S1_62_hierarchy():
    assert issubclass(Stage1Interrupted, Exception)
    assert issubclass(Stage1Aborted, Stage1Interrupted)
    assert issubclass(Stage1Pending, Stage1Interrupted)
    with pytest.raises(Stage1Interrupted) as ei:
        run([CH1], {"stage1_C1": raiser(BackendError("boom"))})
    assert isinstance(ei.value, Stage1Aborted)


def test_S1_63_no_answer_key_aborts():
    with pytest.raises(Stage1Aborted) as ei:
        run([CH1], {})
    assert ei.value.status == "aborted at C1"


def test_S1_64_exhausted_sequence_aborts():
    with pytest.raises(Stage1Aborted) as ei:
        run([CH1, CH2], {"stage1_C1": J(D_RULE("r1", "S1")), "stage1_C2": []})
    assert ei.value.status == "aborted at C2"


def test_S1_65_partial_keeps_lost():
    with pytest.raises(Stage1Aborted) as ei:
        run([CH1, CH2], {"stage1_C1": "not json", "stage1_C2": raiser(BackendError("boom"))})
    p = ei.value.partial
    assert p.lost_chunks == ["C1"]
    assert p.lost_sentences == {"C1": ["S1"]}


def test_S1_66_partial_o_grown_input_unchanged():
    o = mk_o()
    before = o.to_dict()
    be = FakeBackend({"stage1_C1": J(D_NORULE_ITEM("S1")), "stage1_C2": raiser(BackendError("boom"))})
    with pytest.raises(Stage1Aborted) as ei:
        run_stage1([CH1, CH2], o, be)
    assert ei.value.partial.o.item("is_big") is not None
    assert o.to_dict() == before


def test_S1_67_pending():
    err = AnswerPending("stage1_C2", Path("stage1_C2.request.json"))
    with pytest.raises(Stage1Pending) as ei:
        run([CH1, CH2], {"stage1_C1": J(D_RULE("r1", "S1")), "stage1_C2": raiser(err)})
    e = ei.value
    assert e.status == "pending at C2"
    assert e.chunk_id == "C2"
    assert isinstance(e.__cause__, AnswerPending)
    assert e.partial.status == "pending at C2"


def test_S1_68_stale_is_pending():
    with pytest.raises(Stage1Pending) as ei:
        run([CH1], {"stage1_C1": raiser(StaleAnswer("stage1_C1", Path("stage1_C1.answer.json")))})
    assert ei.value.status == "pending at C1"
    assert not isinstance(ei.value, Stage1Aborted)


def test_S1_69_pending_not_aborted():
    assert not issubclass(Stage1Pending, Stage1Aborted)
    assert not issubclass(Stage1Aborted, Stage1Pending)
    with pytest.raises(Stage1Pending):
        run([CH1], {"stage1_C1": raiser(AnswerPending("stage1_C1", Path("stage1_C1.request.json")))})


def test_S1_70_pending_stops_loop():
    o = mk_o()
    be = FakeBackend({"stage1_C1": J(D_RULE("r1", "S1")),
                      "stage1_C2": raiser(AnswerPending("stage1_C2", Path("stage1_C2.request.json"))),
                      "stage1_C3": J(D_RULE("r1", "S4"))})
    with pytest.raises(Stage1Pending) as ei:
        run_stage1([CH1, CH2, CH3], o, be)
    assert ids(ei.value.partial.rules) == ["C1.r1"]
    assert keys(be) == ["stage1_C1", "stage1_C2"]


def test_S1_71_empty_answer_aborts():
    with pytest.raises(Stage1Aborted) as ei:
        run([CH1], {"stage1_C1": ""})
    assert ei.value.status == "aborted at C1"


def test_S1_72_whitespace_answer_aborts():
    with pytest.raises(Stage1Aborted):
        run([CH1], {"stage1_C1": "   \n\t "})


def test_S1_73_empty_object_is_lost_not_abort():
    r, _ = run([CH1], {"stage1_C1": "{}"})
    assert r.lost_chunks == ["C1"]
    assert r.status == "incomplete"


def test_S1_74_runtime_error_propagates():
    # NotImplementedError is a RuntimeError subclass: let a skeleton's raise pass through.
    try:
        run([CH1], {"stage1_C1": raiser(RuntimeError("bug"))})
    except NotImplementedError:
        raise
    except RuntimeError as e:
        assert not isinstance(e, Stage1Interrupted)
        assert type(e) is RuntimeError and str(e) == "bug"
    else:
        pytest.fail("RuntimeError did not propagate")


def test_S1_75_key_error_propagates():
    with pytest.raises(KeyError):
        run([CH1], {"stage1_C1": raiser(KeyError("k"))})


def test_S1_76_no_file_written(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(Stage1Aborted):
        run([CH1], {"stage1_C1": raiser(BackendError("boom"))})
    with pytest.raises(Stage1Pending):
        run([CH1], {"stage1_C1": raiser(AnswerPending("stage1_C1", Path("stage1_C1.request.json")))})
    assert list(tmp_path.iterdir()) == []


# ------------------------------------------------------------- request: user
def _u(chunk, rules=None, o=None):
    return build_request(o if o is not None else mk_o(), chunk, rules or [])["user"]


def _between(text, start, end):
    i = text.index(start) + len(start)
    j = text.index(end, i)
    return text[i:j]


def test_S1_140_user_starts_with_numbered():
    u = _u(CH2)
    assert u.startswith(splitter.numbered([CH2]))
    assert "[S2] Staff may renew any time." in u


def test_S1_141_global_ids_in_order():
    u = _u(CH2)
    assert u.index("[S2]") < u.index("[S3]")
    assert "[S1]" not in u


def test_S1_142_untitled_chunk():
    assert _u(CH3).startswith(splitter.numbered([CH3]))


def test_S1_143_o_so_far_json():
    o = mk_o()
    u = _u(CH1, o=o)
    assert "## O so far" in u and '"items"' in u
    body = _between(u, "## O so far\n", "\n\n## ")
    assert json.loads(body) == o.to_dict()


def test_S1_144_o_so_far_exact_text():
    o = mk_o()
    u = _u(CH1, o=o)
    body = _between(u, "## O so far\n", "\n\n## ")
    assert body == json.dumps(o.to_dict(), indent=1, ensure_ascii=False)


def test_S1_145_unicode_as_is():
    d = copy.deepcopy(O_BASE)
    d["about"] = "Bücher — 本"
    u = _u(CH1, o=ontology.from_dict(d))
    assert "Bücher — 本" in u
    assert "\\u00fc" not in u


def test_S1_146_no_earlier_rules():
    assert "## Rules from earlier chunks\n[]" in _u(CH1)


def test_S1_147_earlier_rule_keys():
    u = _u(CH2, RULES_C1)
    assert '"C1.r1"' in u
    for k in ("id", "action", "condition", "sentences", "description",
              "exception_of", "exception_subtype", "chunk"):
        assert f'"{k}"' in u


def test_S1_148_rules_json_exact_with_exception():
    exc = draft.Rule(id="C1.r2", chunk="C1", action="renew_loan", condition="TRUE",
                     sentences=["S1"], description="d", exception_of="C1.r1",
                     exception_subtype="staff")
    rules = RULES_C1 + [exc]
    u = _u(CH2, rules)
    body = _between(u, "## Rules from earlier chunks\n", "\n\nWrite the draft")
    assert body == json.dumps([r.to_dict() for r in rules], indent=1, ensure_ascii=False)
    got = json.loads(body)
    assert got[1]["exception_of"] == "C1.r1"


def test_S1_149_null_fields():
    r = draft.Rule(id="C1.r1", chunk="C1", action="renew_loan", condition="TRUE",
                   sentences=["S1"], description=None, exception_of=None,
                   exception_subtype=None)
    u = _u(CH2, [r])
    got = json.loads(_between(u, "## Rules from earlier chunks\n", "\n\nWrite the draft"))
    assert got[0]["description"] is None
    assert got[0]["exception_of"] is None


def test_S1_150_closing_line():
    assert _u(CH2).endswith("Write the draft for chunk C2 now. Reply with the JSON object only.")


def test_S1_151_block_order():
    u = _u(CH2)
    a = u.index("[S2] Staff may renew any time.")
    b = u.index("## O so far")
    c = u.index("## Rules from earlier chunks")
    d = u.index("Write the draft for chunk")
    assert a < b < c < d


def test_S1_152_blocks_joined_by_blank_line():
    assert _u(CH1).count("\n\n## O so far") == 1


def test_S1_153_user_prompt_direct():
    o = mk_o()
    assert user_prompt(o, CH1, []) == build_request(o, CH1, [])["user"]


# ------------------------------------------------------- run_stage1 + request
def test_S1_155_request_passed_to_backend():
    o = mk_o()
    seen = []

    def ans(request):
        seen.append(request)
        return J(D_RULE("r1", "S2"))

    run_stage1([CH2], o, FakeBackend({"stage1_C2": ans}))
    assert len(seen) == 1
    assert seen[0] == build_request(o, CH2, [])


def test_S1_156_second_request_uses_grown_o_and_rules():
    o = mk_o()
    seen = []

    def ans(request):
        seen.append(request)
        return J(D_RULE("r1", "S2"))

    run_stage1([CH1, CH2], o, FakeBackend({"stage1_C1": J(D_NORULE_ITEM("S1")), "stage1_C2": ans}))
    r1 = run_stage1([CH1], mk_o(), FakeBackend({"stage1_C1": J(D_NORULE_ITEM("S1"))}))
    assert len(seen) == 1
    assert seen[0] == build_request(r1.o, CH2, r1.rules)


def test_S1_157_derived_from_replaced_event():
    d = _draft(rules=[RULE("r1", "S1", "TRUE")], code_items=[dict(IS_BIG("S1"), derived_from=[])])
    r, _ = run([CH1], {"stage1_C1": J(d)})
    hits = [e for e in r.events if e["kind"] == "derived_from_replaced"]
    assert hits
    assert any(e["stage"] == "stage1" and e["chunk"] == "C1"
               and isinstance(e["part"], str) and "is_big" in e["part"] for e in hits)
