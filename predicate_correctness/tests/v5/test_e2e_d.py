"""E2E slice D (E2E-033..051): guard polarity with real fact_eval, questions, formula.

Fakes only at the LLM backend seam. Public interfaces only (RB/cases/e2e.md group D).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import e2e_kit as K

DATE = "2024-06-15"
QUOTE_CONF = "yes, please go ahead"
QUOTE_LEAVE = "I am leaving the library"


# ---------------------------------------------------------------- helpers
@pytest.fixture(autouse=True)
def _gate(request, paid_gate):
    n0 = paid_gate.count()
    yield
    if not request.node.name.startswith("test_e2e_047"):
        assert paid_gate.count() == n0


class Built:
    def __init__(self, tmp, name, drafts):
        self.res, self.out, self.env_root, self.pol = K.build_library(
            tmp, policy=K.P2, drafts=drafts, name=name)
        assert self.res.exit_code == 0
        facts = K.read_json(self.out / "compiled" / "facts.json")["facts"]
        qs = K.read_json(self.out / "compiled" / "questions.json")["questions"]
        self.CONF = next(k for k, v in facts.items() if v["item"] == "member_confirmed_due_date")
        self.LEAVE = next(k for k, v in facts.items() if v["item"] == "member_leaving")
        self.qc = next(k for k, v in qs.items() if v["item"] == "member_confirmed_due_date")
        self.ql = next(k for k, v in qs.items() if v["item"] == "member_leaving")
        self.r1, self.r2, self.r3 = (K.rid(self.out, f"C1.r{i}") for i in (1, 2, 3))

    def guard(self, backend=None, fn=None, env_root=None):
        be = backend if backend is not None else K.fake_backend(fn or K.table_fn())
        return K.load_guard(self.out, env_root=env_root or self.env_root,
                            policy_path=self.pol, backend=be)


@pytest.fixture(scope="module")
def dr2(tmp_path_factory):
    return Built(tmp_path_factory.mktemp("d2"), "out2", K.DR2)


@pytest.fixture(scope="module")
def dr2a(tmp_path_factory):
    return Built(tmp_path_factory.mktemp("d2a"), "out2a", K.DR2a)


def qfn(confirm="yes", leaving="no"):
    """Per-question canned replies. A value is 'yes'|'no'|'unclear', ('yes', quote),
    'RAW:<text>', an Exception (raised), or a list consumed one per call (last repeats)."""
    counts = {"c": 0, "l": 0}

    def render(val, quote):
        if isinstance(val, Exception):
            raise val
        if isinstance(val, tuple):
            val, quote = val
        if isinstance(val, str) and val.startswith("RAW:"):
            return val[4:]
        if val == "yes":
            return json.dumps({"answer": "yes", "quote": quote})
        return json.dumps({"answer": val})

    def fn(request):
        k = "l" if "leaving" in K.question_line(request).lower() else "c"
        spec = leaving if k == "l" else confirm
        quote = QUOTE_LEAVE if k == "l" else QUOTE_CONF
        i = counts[k]
        counts[k] += 1
        if isinstance(spec, list):
            spec = spec[min(i, len(spec) - 1)]
        return render(spec, quote)
    return fn


def run(b, messages, fn=None, backend=None, guard=None):
    be = backend if backend is not None else K.fake_backend(fn or K.table_fn())
    g = guard or b.guard(backend=be)
    return K.check_last(g, messages), be


def qentry(rec, qid):
    return next(q for q in rec.questions if q["qid"] == qid)


def leave_conv(loan="L1", extra=""):
    return K.cv(loan, DATE, user_extra=extra)


def _step(messages):
    conv = K.parse(messages)
    return conv, conv.steps[-1]


# ---------------------------------------------------------------- 033-036
def test_e2e_033_confirmed_allow(dr2):
    rec, be = run(dr2, leave_conv(), fn=qfn("yes", "no"))
    assert rec.decision == "allow"
    assert {dr2.CONF, dr2.LEAVE} <= set(rec.facts)
    assert [q["qid"] for q in rec.questions] == [dr2.qc, dr2.ql]
    assert len(be.calls) == 2


def test_e2e_034_confirm_no_blocks(dr2):
    rec, be = run(dr2, leave_conv(), fn=qfn("no", "no"))
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r2]
    assert rec.facts[dr2.CONF] == {"value": False, "how": "combine"}


def test_e2e_035_leaving_yes_blocks(dr2):
    rec, be = run(dr2, leave_conv(extra=" " + QUOTE_LEAVE), fn=qfn("yes", "yes"))
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r3]
    assert rec.facts[dr2.LEAVE]["value"] is True
    assert qentry(rec, dr2.ql)["outcome"] == "yes"


def test_e2e_036_leaving_quote_only_in_agent_message(dr2):
    messages = K.msgs(
        ("user", f"Please renew loan L1 until {DATE}."),
        ("assistant", f"I will renew loan L1 until {DATE}. Please confirm. {QUOTE_LEAVE}"),
        ("user", QUOTE_CONF),
        ("call", "renew_loan", {"loan_id": "L1", "new_due_date": DATE}))
    rec, be = run(dr2, messages, fn=qfn("yes", "yes"))
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r3]
    q = qentry(rec, dr2.ql)
    assert q["outcome"] == "unclear_block"
    assert len(q["calls"]) == 2
    # twin: the same words in a user message give a believed yes (035)
    rec2, _ = run(dr2, leave_conv(extra=" " + QUOTE_LEAVE), fn=qfn("yes", "yes"))
    assert qentry(rec2, dr2.ql)["outcome"] == "yes"


# ---------------------------------------------------------------- 037-042
def test_e2e_037_leaving_unclear_blocks(dr2):
    rec, be = run(dr2, leave_conv(), fn=qfn("yes", "unclear"))
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r3]
    q = qentry(rec, dr2.ql)
    assert q["outcome"] == "unclear_block"
    assert q["branch"] == "second"
    assert len(q["calls"]) == 2
    assert f"{dr2.LEAVE}: unclear" in rec.errors


def test_e2e_038_leaving_unclear_allow_variant(dr2a):
    rec, be = run(dr2a, leave_conv(), fn=qfn("yes", "unclear"))
    assert rec.decision == "allow"
    assert rec.allows == [{"fact": dr2a.LEAVE, "qid": dr2a.ql, "value": False}]
    assert rec.facts[dr2a.LEAVE]["how"] == "allow"
    assert qentry(rec, dr2a.ql)["outcome"] == "unclear_allow"
    assert rec.errors == []


def test_e2e_039_confirm_second_call_yes(dr2):
    rec, be = run(dr2, leave_conv(), fn=qfn(["unclear", "yes"], "no"))
    assert rec.decision == "allow"
    q = qentry(rec, dr2.qc)
    assert len(q["calls"]) == 2
    assert q["branch"] == "second"
    assert q["calls"][1]["wording"] == 2
    second_reqs = [r for _, r in be.calls if "agree" in K.question_line(r).lower()]
    assert len(second_reqs) == 1
    # twin: second call unclear too
    rec2, _ = run(dr2, leave_conv(), fn=qfn(["unclear", "unclear"], "no"))
    assert rec2.decision == "block"
    assert qentry(rec2, dr2.qc)["outcome"] == "unclear_block"


def test_e2e_040_quote_not_in_user_message(dr2):
    rec, be = run(dr2, leave_conv(), fn=qfn(("yes", "sure thing"), "no"))
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r2]
    # twin: a real substring is believed
    rec2, _ = run(dr2, leave_conv(), fn=qfn(("yes", "please go ahead"), "no"))
    assert rec2.decision == "allow"


def test_e2e_041_invalid_replies(dr2):
    fn = qfn(["RAW:maybe", 'RAW:{"answer":"yes","extra":1}'], "no")
    rec, be = run(dr2, leave_conv(), fn=fn)
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r2]
    assert rec.errors == [f"{dr2.CONF}: unclear"]
    assert rec.pending == []


def test_e2e_042_backend_error_fails_closed(dr2):
    from v5.backends import BackendError
    rec, be = run(dr2, leave_conv(), fn=qfn(BackendError("boom"), "no"))
    assert rec.decision == "block"
    assert rec.reason == "rule_failed"
    assert rec.failing_rules == [dr2.r2]
    assert rec.facts[dr2.CONF] == {"value": False, "how": "blocking_value"}
    assert rec.errors == [f"{dr2.CONF}: backend_error"]
    # twin: the error is on the negated question
    from v5.backends import BackendError
    rec2, _ = run(dr2, leave_conv(), fn=qfn("yes", BackendError("boom")))
    assert rec2.decision == "block"
    assert rec2.failing_rules == [dr2.r3]
    assert rec2.facts[dr2.LEAVE]["value"] is True


# ---------------------------------------------------------------- 043
def _write_answers(dirpath: Path, confirm_ok=True, bad_hash=False):
    for rp in sorted(Path(dirpath).glob("*.request.json")):
        d = json.loads(rp.read_text())
        line = d["request"]["user"].splitlines()[0].lower()
        if "leaving" in line:
            text = json.dumps({"answer": "no"})
        else:
            text = json.dumps({"answer": "yes", "quote": QUOTE_CONF})
        h = "0" * 64 if bad_hash else d["request_hash"]
        (rp.with_name(rp.name.replace(".request.json", ".answer.json"))).write_text(
            json.dumps({"request_hash": h, "text": text}))


def test_e2e_043_file_backend_pending_wins(dr2, tmp_path):
    from v5.backends import FileBackend
    adir = tmp_path / "answers"
    be = FileBackend(adir)
    g = dr2.guard(backend=be)
    messages = leave_conv("L2")
    rec = K.check_last(g, messages)
    assert rec.decision == "pending"
    assert rec.reason == "pending"
    assert rec.message is None
    assert rec.pending and set(rec.pending) == set(be.pending())
    # answers with the right hash: the block shows
    _write_answers(adir)
    rec2 = K.check_last(dr2.guard(backend=FileBackend(adir)), messages)
    assert rec2.decision == "block"
    assert rec2.failing_rules == [dr2.r1]
    # stale twin
    sdir = tmp_path / "stale"
    be3 = FileBackend(sdir)
    K.check_last(dr2.guard(backend=be3), messages)
    _write_answers(sdir, bad_hash=True)
    rec3 = K.check_last(dr2.guard(backend=FileBackend(sdir)), messages)
    assert rec3.decision == "pending"
    assert rec3.pending and all(p.endswith(":stale") for p in rec3.pending)


# ---------------------------------------------------------------- 044-046
def test_e2e_044_empty_window(dr2):
    messages = K.msgs(("call", "renew_loan", {"loan_id": "L1", "new_due_date": DATE}))
    rec, be = run(dr2, messages, fn=qfn("yes", "no"))
    assert be.calls == []
    assert qentry(rec, dr2.qc)["branch"] == "empty_window"
    assert qentry(rec, dr2.ql)["branch"] == "empty_window"
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r2]


def test_e2e_045_set_answers(dr2):
    be = K.fake_backend(K.table_fn())
    g = dr2.guard(backend=be)
    conv, step = _step(leave_conv())
    rec = g.check(conv, step, {dr2.qc: "allow", dr2.ql: "block"})
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r3]
    assert rec.allows == []
    assert rec.errors == []
    assert be.calls == []
    rec2 = g.check(conv, step, {dr2.qc: "allow", dr2.ql: "allow"})
    assert rec2.decision == "allow"
    rec3 = g.check(conv, step, {dr2.qc: "block", dr2.ql: "allow"})
    assert rec3.decision == "block"
    assert rec3.failing_rules == [dr2.r2]
    assert be.calls == []


def test_e2e_046_cache_lifetime(dr2):
    be = K.fake_backend(K.table_fn())
    g = dr2.guard(backend=be)
    conv, step = _step(leave_conv())
    first = g.check(conv, step)
    n = len(be.calls)
    assert n == 2
    second = g.check(conv, step)
    assert second.decision == first.decision
    assert second.facts == first.facts
    assert len(be.calls) == n
    assert all(c["cached"] for q in second.questions for c in q["calls"])
    dr2.guard(backend=be).check(conv, step)
    assert len(be.calls) > n


# ---------------------------------------------------------------- 047
def test_e2e_047_real_backend_refused(dr2, paid_gate):
    from v5.backends import RealBackend
    from v5.paid_gate import PaidCallRefused
    try:
        g = dr2.guard(backend=RealBackend())
        with pytest.raises(PaidCallRefused):
            K.check_last(g, leave_conv())
        assert paid_gate.count() >= 1
    finally:
        paid_gate.reset_counter()


# ---------------------------------------------------------------- 048
def _raw_call(args_text):
    return [{"role": "user", "content": f"Please renew loan L1 until {DATE}."},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "renew_loan", "arguments": args_text}}]}]


def test_e2e_048_bad_args(dr2):
    rec, be = run(dr2, _raw_call("not json"), fn=qfn("yes", "no"))
    assert rec.decision == "block"
    assert rec.reason == "guard_error"
    assert rec.errors == ["args_error"]
    assert rec.facts == {}
    assert rec.questions == []
    assert be.calls == []
    # twin: valid JSON, loan_id missing
    rec2, _ = run(dr2, _raw_call(json.dumps({"new_due_date": DATE})), fn=qfn("yes", "no"))
    assert rec2.decision == "block"
    assert rec2.reason == "rule_failed"
    assert dr2.r1 in rec2.failing_rules
    assert rec2.facts["under_renewal_limit"]["how"] == "blocking_value"
    assert any(e.startswith("under_renewal_limit") for e in rec2.errors)


# ---------------------------------------------------------------- 049
def test_e2e_049_empty_db(dr2, tmp_path):
    empty = tmp_path / "emptyenvs"
    empty.mkdir()
    g = dr2.guard(fn=qfn("yes", "no"), env_root=empty)
    rec = K.check_last(g, leave_conv())
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r1]
    assert rec.db == "empty_db"
    assert "under_renewal_limit: read_unknown" in rec.errors
    rec2 = K.check_last(g, K.msgs(("user", "Show loan L1."),
                                  ("call", "get_loan", {"loan_id": "L1"})))
    assert rec2.decision == "allow"
    assert rec2.reason == "no_rule"
    assert rec2.db == "empty_db"


# ---------------------------------------------------------------- 050
def test_e2e_050_window_reaches_backend(dr2):
    def fn(request):
        q = K.question_line(request).lower()
        if "leaving" in q:
            return json.dumps({"answer": "no"})
        tail = request["user"].split("Conversation:", 1)[-1]
        if QUOTE_CONF in tail:
            return json.dumps({"answer": "yes", "quote": QUOTE_CONF})
        return json.dumps({"answer": "no"})

    def conv_with(last):
        return K.msgs(("user", f"Please renew loan L1 until {DATE}."),
                      ("assistant", f"I will renew loan L1 until {DATE}. Please confirm."),
                      ("user", last),
                      ("call", "renew_loan", {"loan_id": "L1", "new_due_date": DATE}))

    rec1, be1 = run(dr2, conv_with(QUOTE_CONF), fn=fn)
    rec2, be2 = run(dr2, conv_with("no, wait, not yet"), fn=fn)
    assert rec1.decision == "allow"
    assert rec2.decision == "block"
    assert rec2.failing_rules == [dr2.r2]
    assert QUOTE_CONF in be1.calls[0][1]["user"]
    assert "no, wait, not yet" in be2.calls[0][1]["user"]


# ---------------------------------------------------------------- 051
def test_e2e_051_no_backend(dr2):
    from v5 import envload, state
    from v5 import ontology as O
    from v5.guard import Guard
    o = O.load(dr2.out / "O.json")
    inputs = envload.load_domain("library", env_root=dr2.env_root, policy_path=dr2.pol)
    g = Guard.load(str(dr2.out), backend=None, state_source=state.source_for(inputs, o))
    rec = K.check_last(g, leave_conv())
    assert rec.decision == "block"
    assert rec.failing_rules == [dr2.r2, dr2.r3]
    assert f"{dr2.CONF}: no_backend" in rec.errors
    assert f"{dr2.LEAVE}: no_backend" in rec.errors
    assert rec.facts["under_renewal_limit"]["value"] is True
