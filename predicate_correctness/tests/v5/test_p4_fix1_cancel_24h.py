"""Session C part 4, fix 1: `hours_since(x)` (blind tests, $0). Spec: RB/session_c/ar_rulings_part4.md R1, R5.

E2E on the real airline env. `transfer_to_human_agents` is left out of the tags on purpose.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from e2e_kit import (build, code_item, load_guard, msgs, check_last, read_json, real_env_root,
                     rid, rule, _draft)
from g2_fakes import E_today_none, make_env
from v5.formula import FUNCTIONS, evaluate, language_section

POL_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"
TODAY = datetime(2024, 5, 15, 15, 0, 0)
HS_EXPR = "hours_since(db('reservation', args['reservation_id'])['created_at']) <= 24"

AIR_TAGS = {n: "read" for n in [
    "get_user_details", "get_reservation_details", "search_direct_flight",
    "search_onestop_flight", "list_all_airports", "calculate", "think"]}
for _n in ("cancel_reservation", "update_reservation_baggages", "update_reservation_flights",
           "update_reservation_passengers"):
    AIR_TAGS[_n] = {"tag": "update", "target_arg": "reservation_id", "target_type": "reservation"}
AIR_TAGS["book_reservation"] = {"tag": "create", "target_type": "reservation"}
AIR_TAGS["send_certificate"] = {"tag": "create", "target_type": "user"}




def _env_or_skip():
    root = real_env_root()
    if not Path(root).exists():
        pytest.skip("real env root missing")
    return Path(root)


def _backend():
    from v5.backends import FakeBackend
    calls = []

    def fn(request):
        calls.append(request)
        return json.dumps({"answer": "no"})
    return FakeBackend({}, default=fn), calls


@pytest.fixture(scope="module")
def cancel24(tmp_path_factory):
    env = _env_or_skip()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp("p4f1")
    pol = POL_DIR / "airline_wiki.txt"
    chunks = splitter.split(pol.read_text())
    cid = sid = None
    for c in chunks:
        for s in c.sentences:
            if "basic economy or economy flights can be cancelled only if travel insurance" in s.text:
                cid, sid = c.id, s.id
    assert cid
    drafts = {c.id: _draft(reason="none") for c in chunks}
    drafts[cid] = _draft(
        code=[code_item("cancel_within_24h", HS_EXPR, [sid], ["reservation__created_at"])],
        rules=[rule("r1", "cancel_reservation", "cancel_within_24h", [sid])])
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(AIR_TAGS))
    out = tmp / "out"
    res = build("airline", env, pol, drafts, tags, out)

    class B:
        pass
    b = B()
    b.res, b.out, b.env, b.pol, b.cid, b.sid = res, out, env, pol, cid, sid
    return b


def _cancel(res_id):
    return msgs(("user", "Please cancel my reservation."),
                ("call", "cancel_reservation", {"reservation_id": res_id}))


def _guard(b):
    be, calls = _backend()
    return load_guard(b.out, "airline", env_root=b.env, policy_path=b.pol, backend=be), calls


def test_F1_1_cancel_within_24h_allows(cancel24):
    b = cancel24
    assert b.res.exit_code == 0
    assert b.res.summary["stubs"] == []
    comp = json.dumps(read_json(Path(b.out) / "O.json")) + json.dumps(
        read_json(Path(b.out) / "compiled" / "rule_set.json"))
    assert "cancel_within_24h" in comp
    g, calls = _guard(b)
    rec = check_last(g, _cancel("K1NW8N"))
    assert rec.decision == "allow", rec
    assert calls == []


def test_F1_2_cancel_old_reservation_blocks(cancel24):
    b = cancel24
    g, calls = _guard(b)
    rec = check_last(g, _cancel("IFOYYZ"))
    assert rec.decision == "block", rec
    assert rec.failing_rules == [rid(b.out, f"{b.cid}.r1")]


def _ev(expr, env=None):
    return evaluate(expr, env if env is not None else make_env(today=TODAY))


def test_F1_3_hours_since_values():
    # evaluate blocks a non-bool result (formula B41b), so values are checked by comparison
    for e in ("hours_since('2024-05-14T16:03:16') > 22.9 and hours_since('2024-05-14T16:03:16') < 23.0",
              "hours_since('2024-05-14 15:00:00') <= 24",
              "hours_since('2024-05-14T14:59:00') > 24",
              "hours_since('2024-05-14') > 38.9 and hours_since('2024-05-14') < 39.1",
              "hours_since('2024-05-16 15:00:00') < -23.9"):
        r = _ev(e)
        assert r.blocked is False and r.value is True, e
    r = _ev("hours_since('2024-05-14T14:59:00') <= 24")
    assert r.blocked is False and r.value is False


@pytest.mark.parametrize("expr,env", [
    ("hours_since('2024-05-14T16:03:16')", E_today_none),
    ("hours_since('yesterday')", None),
    ("hours_since(None)", None),
    ("hours_since(5)", None),
])
def test_F1_4_hours_since_bad_operand(expr, env):
    r = _ev(expr, env)
    assert r.blocked is True
    assert r.kind == "bad_operand"
    assert r.value is None


def test_F1_5_date_and_subtraction_stay_blocked():
    r = _ev("date('2024-05-14T16:03:16') is None")
    assert r.blocked is False and r.value is True
    r = _ev("today - date('2024-05-14') == 1")
    assert r.blocked is True and r.kind == "bad_operand"


def test_F1_6_hours_since_registered():
    from v5.ontology.names import RESERVED
    assert "hours_since" in FUNCTIONS
    assert "hours_since" in RESERVED
    assert any("hours_since" in ln for ln in language_section().splitlines())


def test_F1_7_prompt_names_hours_since_and_version():
    from test_stage1_c import sysp
    from v5.stage1.prompt import PROMPT_VERSION
    assert "hours_since(x) <= N" in sysp()
    assert PROMPT_VERSION == "s1-6"  # ar_rulings_part4 R9b
