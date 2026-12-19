"""E2E slice A: made-up library domain (E2E-001 .. 017). Cases: RB/cases/e2e.md.

Blind tests. Fakes only at the LLM seam. Public interfaces only.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

import e2e_kit as K

P1, DR1 = K.P1, K.DR1
CONFIRM_QUOTE = "yes, please go ahead"


# ---------------------------------------------------------------- fixtures
@pytest.fixture(scope="module")
def base(tmp_path_factory):
    """P1 + DR1 built once (E2E-001). Returns (res, out, env_root, pol)."""
    return K.build_library(tmp_path_factory.mktemp("e2e_a"))


@pytest.fixture(scope="module")
def guard_and_be(base):
    res, out, env_root, pol = base
    be = K.fake_backend(K.yes_fn)
    g = K.load_guard(out, env_root=env_root, policy_path=pol, backend=be)
    return g, be


def _guard(base, be=None):
    res, out, env_root, pol = base
    be = be if be is not None else K.fake_backend(K.yes_fn)
    return K.load_guard(out, env_root=env_root, policy_path=pol, backend=be), be


def _rs(out):
    return K.read_json(Path(out) / "compiled" / "rule_set.json")


def _file_bytes(root: Path) -> dict:
    root = Path(root)
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# ---------------------------------------------------------------- 001
def test_e2e_001_build_ok(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    assert res.exit_code == 0
    assert res.summary["failed"] is False
    assert K.read_json(out / "compiled" / "build_ok.json") == {"exit_code": 0}
    rs = _rs(out)
    ids = sorted(r["model_id"] for r in rs["rules"])
    assert ids == ["C2.r1", "C2.r2", "C3.r1"]
    r1 = next(r for r in rs["rules"] if r["model_id"] == "C2.r1")
    assert r1["folded"] == ["C2.r3"]
    assert r1["sentences"] == ["S3", "S5"]
    disp = {d["sentence"]: d["disposition"] for d in rs["dispositions"]}
    assert disp["S5"] == "exception"
    for s in ("S3", "S4", "S6"):
        assert disp[s] == "rule"
    expect = sorted(K.rid(out, m) for m in ids)
    assert rs["circuits"]["renew_loan"] == sorted(expect, key=int)
    assert sorted(rs["circuits"]["renew_loan"]) == expect
    assert res.summary["gate_refused"] == 0
    assert (out / "warnings.jsonl").exists()
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 002
def test_e2e_002_ontology(base, paid_gate):
    n0 = paid_gate.count()
    from v5 import ontology as O
    res, out, env_root, pol = base
    o = O.load(out / "O.json")
    assert {t.name for t in o.types} == {"loan", "member"}
    loan = o.type("loan")
    assert loan.id_field == "loan_id"
    assert loan.foreign_keys == {"member_id": "member"}
    names = [t.name for t in o.tools]
    assert {"get_loan", "get_member", "renew_loan"} <= set(names)
    assert names[-1] == "respond"
    assert o.tool("renew_loan").target_arg == "loan_id"
    assert o.item("renew_loan__target").kind == "target_id"
    uc = o.item("under_renewal_limit")
    assert uc.kind == "code" and "S3" in uc.sentences
    assert o.item("member_confirmed_due_date").kind == "non_code"
    assert o.subtype("staff_member") is not None
    assert O.validate(o, content_check=None) == []
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 003
def test_e2e_003_tagger_path(base, tmp_path, paid_gate):
    n0 = paid_gate.count()
    res0, out0, env_root0, pol0 = base
    env_root = K.write_library_env(tmp_path)
    pol = K.write_policy(tmp_path / "policy.txt", P1)
    drafts = tmp_path / "drafts"
    K.write_drafts(drafts, DR1)
    rows = [
        {"tool": "get_loan", "tag": "read", "target_arg": None, "target_type": None, "reason": "reads a loan"},
        {"tool": "get_member", "tag": "read", "target_arg": None, "target_type": None, "reason": "reads a member"},
        {"tool": "renew_loan", "tag": "update", "target_arg": "loan_id", "target_type": "loan",
         "reason": "changes a loan"},
    ]
    (drafts / "tags.json").write_text(json.dumps({"tools": rows}))
    out = tmp_path / "out_tagger"
    res = K.build(K.LIB, env_root, pol, drafts, None, out)
    assert res.exit_code == 0
    assert (out / "O.json").read_bytes() == (out0 / "O.json").read_bytes()
    assert (out / "tagger" / "request.json").exists()
    assert (out / "tagger" / "answer.txt").exists()
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 004
def test_e2e_004_allow(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    rec = K.check_last(g, K.cv("L1", "2024-06-15"))
    assert rec.decision == "allow"
    assert rec.reason is None
    assert sorted(rec.rules) == sorted(K.rid(out, m) for m in ("C2.r1", "C2.r2", "C3.r1"))
    assert rec.failing_rules == []
    assert rec.message is None
    assert rec.db == "rebuilt"
    for f in ("under_renewal_limit", "staff_member", "member_confirmed_due_date", "no_unpaid_fines"):
        assert f in rec.facts
    assert len(rec.questions) == 1
    q = rec.questions[0]
    assert q["outcome"] == "yes"
    assert q["quote"] == CONFIRM_QUOTE
    qs = K.read_json(out / "compiled" / "questions.json")
    assert q["qid"] in qs["questions"]
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 005
def test_e2e_005_block_renewal_limit(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    rec = K.check_last(g, K.cv("L2", "2024-06-15"))
    r1 = K.rid(out, "C2.r1")
    assert rec.decision == "block"
    assert rec.reason == "rule_failed"
    assert rec.failing_rules == [r1]
    assert rec.message == f"BLOCKED by policy guardrail: rule {r1} (S3, S5)."
    assert rec.facts["staff_member"]["value"] is False
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 006
def test_e2e_006_block_fines(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    rec = K.check_last(g, K.cv("L3", "2024-06-15"))
    assert rec.decision == "block"
    assert rec.failing_rules == [K.rid(out, "C3.r1")]
    assert "S6" in rec.message
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 007
def test_e2e_007_two_rules_fail(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    rec = K.check_last(g, K.cv("L5", "2024-06-15"))
    a, b = K.rid(out, "C2.r1"), K.rid(out, "C3.r1")
    exp = sorted([a, b], key=int)
    assert rec.decision == "block"
    assert rec.failing_rules == exp
    assert rec.message == f"BLOCKED by policy guardrail: rule {exp[0]}, {exp[1]} (S3, S5, S6)."
    assert sorted(rec.rules) == sorted(K.rid(out, m) for m in ("C2.r1", "C2.r2", "C3.r1"))
    assert rec.facts["no_unpaid_fines"]["value"] is False
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 008
def test_e2e_008_reads_and_replies_allow(base, paid_gate):
    n0 = paid_gate.count()
    g, be = _guard(base)
    conv_a = K.msgs(("user", "Show me loan L1."), ("call", "get_loan", {"loan_id": "L1"}))
    rec_a = K.check_last(g, conv_a)
    conv_b = K.msgs(("user", "How is it?"), ("assistant", "Your loan is due soon."))
    rec_b = K.check_last(g, conv_b)
    for rec in (rec_a, rec_b):
        assert rec.decision == "allow"
        assert rec.reason == "no_rule"
        assert rec.rules == []
        assert rec.facts == {}
        assert rec.questions == []
        assert rec.db == "rebuilt"
    assert be.calls == []
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 009
def test_e2e_009_unknown_tool(base, paid_gate):
    n0 = paid_gate.count()
    g, be = _guard(base)
    conv = K.msgs(("user", "Delete loan L1."), ("call", "delete_loan", {"loan_id": "L1"}))
    rec = K.check_last(g, conv)
    assert rec.decision == "block"
    assert rec.reason == "unknown_tool"
    assert rec.action is None
    assert rec.rules == []
    assert be.calls == []
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 010
def _renew_history(n_earlier):
    turns = [("user", "Please renew loan L1.")]
    for i in range(n_earlier):
        turns.append(("call", "renew_loan", {"loan_id": "L1", "new_due_date": f"2024-06-1{i}"}, "renewed"))
    turns += [("user", "Please renew loan L1 until 2024-06-20 again."),
              ("assistant", "I will renew loan L1 until 2024-06-20. Please confirm."),
              ("user", CONFIRM_QUOTE),
              ("call", "renew_loan", {"loan_id": "L1", "new_due_date": "2024-06-20"})]
    return K.msgs(*turns)


def test_e2e_010_db_replay(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    rec = K.check_last(g, _renew_history(2))
    assert rec.decision == "block"
    assert K.rid(out, "C2.r1") in rec.failing_rules
    g2, _ = _guard(base)
    twin = K.check_last(g2, _renew_history(1))
    assert twin.decision == "allow"
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 011
def test_e2e_011_failed_call_not_done(base, paid_gate):
    n0 = paid_gate.count()
    g, be = _guard(base)
    turns = [("user", "Please renew loan L9."),
             ("call", "renew_loan", {"loan_id": "L9", "new_due_date": "2024-06-10"}, "Error: loan not found"),
             ("user", "Please renew loan L1 until 2024-06-15."),
             ("assistant", "I will renew loan L1 until 2024-06-15. Please confirm."),
             ("user", CONFIRM_QUOTE),
             ("call", "renew_loan", {"loan_id": "L1", "new_due_date": "2024-06-15"})]
    rec = K.check_last(g, K.msgs(*turns))
    assert rec.decision == "allow"
    assert rec.db == "rebuilt"
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 012
def test_e2e_012_staff_exception(base, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = base
    g, be = _guard(base)
    staff = K.check_last(g, K.cv("L4", "2024-06-15"))
    assert staff.decision == "allow"
    assert staff.facts["under_renewal_limit"]["value"] is False
    assert staff.facts["staff_member"]["value"] is True
    g2, _ = _guard(base)
    reg = K.check_last(g2, K.cv("L2", "2024-06-15"))
    assert reg.decision == "block"
    assert reg.failing_rules == [K.rid(out, "C2.r1")]
    rs = _rs(out)
    r1 = next(r for r in rs["rules"] if r["model_id"] == "C2.r1")
    assert r1["logic"] == "renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))"
    facts = K.read_json(out / "compiled" / "facts.json")
    assert facts.get("facts", facts)["staff_member"]["blocking_value"] is False
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 013
def test_e2e_013_failed_build_not_loadable(tmp_path, paid_gate):
    n0 = paid_gate.count()
    from v5.guard import GuardLoadError
    drafts = copy.deepcopy(DR1)
    drafts["C3"]["rules"][0]["action"] = "delete_loan"
    res, out, env_root, pol = K.build_library(tmp_path, drafts=drafts)
    assert res.exit_code == 6
    assert res.summary["failed"] is True
    assert len(res.summary["dropped_rules"]) >= 1
    assert any(d["action"] == "delete_loan" for d in res.summary["dropped_rules"])
    assert not (out / "compiled" / "build_ok.json").exists()
    with pytest.raises(GuardLoadError) as ei:
        K.load_guard(out, env_root=env_root, policy_path=pol)
    assert "build not passed" in str(ei.value) + " ".join(getattr(ei.value, "problems", []) or [])
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 014
def _draft_key(request_path: Path) -> str:
    m = re.search(r"C\d+", request_path.name)
    assert m, request_path
    return m.group(0)


def test_e2e_014_file_backend_cycle(base, tmp_path, capsys, paid_gate):
    n0 = paid_gate.count()
    res0, out0, env_root0, pol0 = base
    from v5.build import main
    env_root = K.write_library_env(tmp_path)
    pol = K.write_policy(tmp_path / "policy.txt", P1)
    tags = K.write_tags(tmp_path / "tags.json")
    out = tmp_path / "out_file"
    argv = ["--domain", K.LIB, "--out", str(out), "--policy", str(pol), "--env-root", str(env_root),
            "--tags", str(tags), "--backend", "file"]
    first_stdout = None
    codes = []
    for run in range(5):
        capsys.readouterr()
        code = main(argv)
        stdout = capsys.readouterr().out
        codes.append(code)
        if run == 0:
            first_stdout = stdout
            summary = K.read_json(out / "summary.json")
            assert code == 3
            assert summary["stage1_status"] == "pending at C1"
            assert "PENDING at C1" in stdout
        if code != 3:
            break
        for req_path in sorted((out / "stage1").glob("*.request.json")):
            ans_path = req_path.with_name(req_path.name.replace(".request.json", ".answer.json"))
            if ans_path.exists():
                continue
            req = K.read_json(req_path)
            cid = _draft_key(req_path)
            ans_path.write_text(json.dumps({"request_hash": req["request_hash"],
                                            "text": json.dumps(DR1[cid])}))
    assert first_stdout is not None
    assert codes[-1] == 0, codes
    assert len(codes) <= 5
    a, b = _file_bytes(out / "compiled"), _file_bytes(out0 / "compiled")
    assert a == b
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 015
def _write_episodes(root: Path, rows: list[dict]) -> Path:
    d = root / "set" / K.LIB / "none"
    d.mkdir(parents=True, exist_ok=True)
    p = d / "episodes.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return p


def _checks(path: Path):
    return [json.loads(ln) for ln in Path(path).read_text().splitlines() if ln.strip()]


def test_e2e_015_replay(base, tmp_path, paid_gate):
    n0 = paid_gate.count()
    from v5 import replay as R
    res, out, env_root, pol = base
    read_turns = K.msgs(("user", "Show me loan L1."),
                        ("call", "get_loan", {"loan_id": "L1"}, json.dumps(K.LOANS["L1"])))
    m0 = read_turns + K.cv("L1", "2024-06-15", output="renewed")
    m1 = K.cv("L2", "2024-06-15")
    p = _write_episodes(tmp_path, [{"task_index": 0, "executed": m0, "messages": m0},
                                   {"task_index": 1, "executed": m1, "messages": m1}])
    convs = R.load_saved(str(p))
    assert len(convs) == 2
    id0, id1 = convs[0].id, convs[1].id
    assert id0.endswith("/library/none/0#0")
    assert id1.endswith("/library/none/1#1")
    g, be = _guard(base)
    run_dir = tmp_path / "replay_out"
    r1 = R.replay(convs, g, out_dir=str(run_dir))
    first_bytes = (run_dir / "checks.jsonl").read_bytes()
    rows = _checks(run_dir / "checks.jsonl")
    read_row = next(r for r in rows if r["conv"] == id0 and r["tool"] == "get_loan")
    l1_row = next(r for r in rows if r["conv"] == id0 and r["tool"] == "renew_loan")
    l2_row = next(r for r in rows if r["conv"] == id1 and r["tool"] == "renew_loan")
    wk = l1_row["questions"][0]["window_kind"]
    r1c = K.rid(out, "C2.r1")
    qid = l1_row["questions"][0]["qid"]
    qs = K.read_json(out / "compiled" / "questions.json")
    assert qid in qs["questions"]
    expect = {"expectations": [
        {"conv": id0, "step": read_row["step"], "decision": "allow"},
        {"conv": id1, "step": l2_row["step"], "decision": "block", "rule": r1c},
        {"conv": id0, "step": l1_row["step"], "decision": "allow", "question": qid, "window": wk},
    ]}
    g2, _ = _guard(base)
    r2 = R.replay(convs, g2, out_dir=str(run_dir), expect=expect)
    assert r2.mismatches == []
    assert r2.exit_code == 0
    assert r2.decisions["block"] == 1
    assert r2.decisions["pending"] == 0
    assert r2.decisions["allow"] >= 2
    assert (run_dir / "checks.jsonl").read_bytes() == first_bytes
    # wrong expectation
    bad = {"expectations": [{"conv": id1, "step": l2_row["step"], "decision": "allow"}]}
    g3, _ = _guard(base)
    r3 = R.replay(convs, g3, out_dir=str(tmp_path / "replay_bad"), expect=bad)
    assert len(r3.mismatches) == 1
    assert r3.exit_code == 1
    assert r3.checks == r1.checks
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 016
def test_e2e_016_episode_guard(base, paid_gate):
    n0 = paid_gate.count()
    from v5.guard import EpisodeGuard
    g, be = _guard(base)
    eg = EpisodeGuard(g)
    st = eg.new_episode()
    l2 = K.cv("L2", "2024-06-15")
    rec = eg.check(st, l2[:-1], l2[-1], len(l2) - 1)
    assert rec["blocked"] is True
    assert rec["decision"] == "block"
    assert rec["feedback_text"] == rec["record"]["message"]
    assert rec["feedback_text"].startswith("BLOCKED by policy guardrail")
    assert st["records"] == []
    l1 = K.cv("L1", "2024-06-15")
    rec2 = eg.check(st, l1[:-1], l1[-1], len(l1) - 1)
    assert rec2["blocked"] is False
    assert rec2["feedback_text"] == ""
    eg.commit(st, rec2)
    assert st["records"] == [rec2["record"]]
    empty = eg.check(st, l1, {"role": "assistant", "content": None}, len(l1))
    assert empty["blocked"] is False
    assert empty["decision"] == "allow"
    assert empty["feedback_text"] == ""
    assert empty["record"]["reason"] == "no_rule"
    zero = eg.check(st, l1, {"role": "user", "content": "hi"}, len(l1))
    assert zero["blocked"] is True
    assert zero["decision"] == "block"
    st2 = eg.new_episode()
    assert st2["records"] == []
    assert st2 is not st and st2["records"] is not st["records"]
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- 017
def test_e2e_017_real_backend_refused(tmp_path, paid_gate):
    n0 = paid_gate.count()
    from v5.paid_gate import PaidCallRefused
    try:
        env_root = K.write_library_env(tmp_path)
        pol = K.write_policy(tmp_path / "policy.txt", P1)
        tags = K.write_tags(tmp_path / "tags.json")
        out = tmp_path / "out_real"
        res = K.build(K.LIB, env_root, pol, None, tags, out, backend="real")
        assert res.exit_code == 2
        assert "paid call refused" in res.summary["reasons"]
        assert res.summary["gate_refused"] >= 1
        assert not (out / "compiled" / "build_ok.json").exists()
        decoy = tmp_path / "data" / "rules" / "x.json"
        with pytest.raises(PaidCallRefused):
            open(decoy).read()
        assert paid_gate.count() > n0
    finally:
        paid_gate.reset_counter()
