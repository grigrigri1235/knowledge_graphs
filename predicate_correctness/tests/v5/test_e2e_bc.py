"""E2E slice B+C (cases E2E-018..032): airline and retail, real v1 env, canned drafts.

Fakes only at the LLM seam. See RB/cases/e2e.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from e2e_kit import (build, code_item, fake_backend, load_guard, msgs, parse, question_item,
                     read_json, real_env_root, rid, rule, write_drafts, yes_fn, check_last,
                     _draft)

POL_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"
YES = "yes, please go ahead"


def no_fn(request) -> str:
    return json.dumps({"answer": "no"})


def _env_or_skip():
    root = real_env_root()
    if not Path(root).exists():
        pytest.skip("real env root missing")
    return Path(root)


def _find(chunks, sub):
    """(chunk id, sentence id) of the sentence whose text holds `sub`."""
    for c in chunks:
        for s in c.sentences:
            if sub in s.text:
                return c.id, s.id
    raise AssertionError(f"sentence not found: {sub}")


def _add(drafts, cid, **parts):
    d = drafts.setdefault(cid, _draft())
    for k, v in parts.items():
        d[k] = d[k] + list(v)
    return d


class Built:
    pass


CONFIRM_ASK = "Did the user confirm the action with yes?"
CONFIRM_SECOND = "Did the user agree to go ahead?"

# ---------------------------------------------------------------- airline
AIR_TAGS = {n: "read" for n in [
    "get_user_details", "get_reservation_details", "search_direct_flight",
    "search_onestop_flight", "list_all_airports", "calculate", "think",
    "transfer_to_human_agents"]}
for _n in ("cancel_reservation", "update_reservation_baggages", "update_reservation_flights",
           "update_reservation_passengers"):
    AIR_TAGS[_n] = {"tag": "update", "target_arg": "reservation_id", "target_type": "reservation"}
AIR_TAGS["book_reservation"] = {"tag": "create", "target_type": "reservation"}
AIR_TAGS["send_certificate"] = {"tag": "create", "target_type": "user"}


@pytest.fixture(scope="module")
def air(tmp_path_factory):
    env = _env_or_skip()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp("air")
    pol = POL_DIR / "airline_wiki.txt"
    chunks = splitter.split(pol.read_text())
    ci, si = _find(chunks, "Before taking any actions that update the booking database")
    cc, sc = _find(chunks, "basic economy or economy flights can be cancelled only if travel insurance")
    cm, sm = _find(chunks, "Basic economy flights cannot be modified")
    cb, sb = _find(chunks, "Checked bag allowance")
    drafts = {}
    _add(drafts, cc,
         code_items=[code_item("cancel_allowed",
                               "reservation__cabin == 'business' or reservation__insurance == 'yes'",
                               [sc], ["reservation__cabin", "reservation__insurance"])],
         rules=[rule("r1", "cancel_reservation", "cancel_allowed", [sc])])
    _add(drafts, cm,
         code_items=[code_item("not_basic_economy", "reservation__cabin != 'basic_economy'",
                               [sm], ["reservation__cabin"])],
         rules=[rule("r1", "update_reservation_flights", "not_basic_economy", [sm])])
    _add(drafts, ci,
         question_items=[question_item("user_confirmed", CONFIRM_ASK, CONFIRM_SECOND, [si])],
         rules=[rule("r1", "update_reservation_baggages", "user_confirmed", [si]),
                rule("r2", "update_reservation_flights", "user_confirmed", [si])])
    helper = {"name": "free_bags", "params": ["cabin", "n_passengers"],
              "docstring": "Free checked bags for a regular member.",
              "python": ("def free_bags(cabin, n_passengers):\n"
                         "    return {'basic_economy': 0, 'economy': 1, 'business': 2}"
                         ".get(cabin, 0) * n_passengers\n"),
              "sentences": [sb], "about": None}
    expr = ("update_reservation_baggages__nonfree_baggages == max(0, "
            "update_reservation_baggages__total_baggages - free_bags(reservation__cabin, "
            "len(db('reservation', args['reservation_id'])['passengers'])))")
    _add(drafts, cb, helper_items=[helper],
         code_items=[code_item("nonfree_bags_right", expr, [sb],
                               ["update_reservation_baggages__nonfree_baggages",
                                "update_reservation_baggages__total_baggages",
                                "reservation__cabin"])],
         rules=[rule("r1", "update_reservation_baggages", "nonfree_bags_right", [sb])])
    for d in drafts.values():
        if not d["rules"]:
            d["no_rule_reason"] = "none"
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(AIR_TAGS))
    out = tmp / "out"
    res = build("airline", env, pol, drafts, tags, out)
    b = Built()
    b.res, b.out, b.env, b.pol, b.tmp = res, out, env, pol, tmp
    b.cc, b.cm, b.ci, b.cb = cc, cm, ci, cb
    b.sc, b.sm, b.si, b.sb = sc, sm, si, sb
    return b


def _air_rid(a, cid, n="r1"):
    return rid(a.out, f"{cid}.{n}")


def _air_guard(a, fn=yes_fn, env_root=None):
    return load_guard(a.out, "airline", env_root=env_root or a.env, policy_path=a.pol,
                      backend=fake_backend(fn))


def _confirmed(name, args, extra_pre=()):
    return msgs(*extra_pre,
                ("user", "Please do this for me."),
                ("assistant", "I will do it. Please confirm."),
                ("user", YES),
                ("call", name, args))


def _plain(name, args, user="Please do this for me."):
    return msgs(("user", user), ("call", name, args))


def _flights_args(res, payment="credit_card_1052991"):
    return {"reservation_id": res, "cabin": "economy",
            "flights": [{"flight_number": "HAT001", "date": "2024-05-20"}],
            "payment_id": payment}


def _bag_args(nonfree):
    return {"reservation_id": "VAAOXJ", "total_baggages": 3, "nonfree_baggages": nonfree,
            "payment_id": "credit_card_1052991"}


def test_e2e_018_build_airline(air, paid_gate):
    n0 = paid_gate.count()
    assert air.res.exit_code == 0
    assert air.res.summary["gate_refused"] == 0
    o = read_json(air.out / "O.json")
    types = {t["name"]: t for t in o["types"]}
    assert {"flight", "reservation", "user", "payment_method"} <= set(types)
    assert types["reservation"]["foreign_keys"].get("user_id") == "user"
    names = [t["name"] for t in o["tools"]]
    for n in ("cancel_reservation", "update_reservation_baggages", "get_user_details"):
        assert n in names
    assert "respond" in names
    rs = read_json(air.out / "compiled" / "rule_set.json")
    assert len(rs["rules"]) == 5
    assert "uncited_sentences" in air.res.summary
    assert paid_gate.count() == n0


def test_e2e_019_cancel_business_allows(air, paid_gate):
    n0 = paid_gate.count()
    g = _air_guard(air)
    rec = check_last(g, _plain("cancel_reservation", {"reservation_id": "4WQ150"}))
    assert rec.decision == "allow", rec
    assert paid_gate.count() == n0


def test_e2e_020_cancel_economy_no_insurance_blocks(air, paid_gate):
    n0 = paid_gate.count()
    g = _air_guard(air)
    rec = check_last(g, _plain("cancel_reservation", {"reservation_id": "VAAOXJ"}))
    r = _air_rid(air, air.cc)
    assert rec.decision == "block"
    assert rec.failing_rules == [r]
    assert r in rec.message and air.sc in rec.message
    twin = check_last(g, _plain("cancel_reservation", {"reservation_id": "1OWO6T"}))
    assert twin.decision == "allow", twin
    assert paid_gate.count() == n0


def test_e2e_021_basic_economy_modify_blocks_but_asks(air, paid_gate):
    n0 = paid_gate.count()
    g = _air_guard(air)
    rec = check_last(g, _confirmed("update_reservation_flights",
                                   _flights_args("1OWO6T", "credit_card_2046918")))
    assert rec.decision == "block"
    assert rec.failing_rules == [_air_rid(air, air.cm)]
    qs = read_json(air.out / "compiled" / "questions.json")
    if isinstance(qs, dict) and "questions" in qs:
        qs = qs["questions"]
    entries = qs if isinstance(qs, list) else [dict(v, id=v.get("id", k)) for k, v in qs.items()
                                               if isinstance(v, dict)]
    qid = [e["id"] for e in entries if e.get("item") == "user_confirmed"][0]
    assert any(q["qid"] == qid for q in rec.questions)
    assert paid_gate.count() == n0


def test_e2e_022_confirmation_backend_yes_no(air, paid_gate):
    n0 = paid_gate.count()
    conv = _confirmed("update_reservation_flights", _flights_args("VAAOXJ"))
    be = fake_backend(yes_fn)
    g = load_guard(air.out, "airline", env_root=air.env, policy_path=air.pol, backend=be)
    assert check_last(g, conv).decision == "allow"
    action = [ln for ln in be.calls[0][1]["user"].splitlines() if ln.startswith("Action:")]
    assert action == ["Action: update_reservation_flights"]
    be2 = fake_backend(no_fn)
    g2 = load_guard(air.out, "airline", env_root=air.env, policy_path=air.pol, backend=be2)
    rec = check_last(g2, conv)
    assert rec.decision == "block"
    assert rec.failing_rules == [_air_rid(air, air.ci, "r2")]
    assert paid_gate.count() == n0


def test_e2e_023_baggage_worked_example(air, paid_gate):
    n0 = paid_gate.count()
    g = _air_guard(air)
    rec = check_last(g, _confirmed("update_reservation_baggages", _bag_args(0)))
    assert rec.decision == "block"
    assert rec.failing_rules == [_air_rid(air, air.cb)]
    assert rec.facts["nonfree_bags_right"]["value"] is False
    twin = check_last(g, _confirmed("update_reservation_baggages", _bag_args(2)))
    assert twin.decision == "allow", twin
    assert paid_gate.count() == n0


def _write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_e2e_024_replay_saved_airline(air, paid_gate, tmp_path):
    n0 = paid_gate.count()
    from v5.replay import Select, load_saved, replay
    base = tmp_path / "set"
    read = msgs(("user", "Show reservation VAAOXJ."),
                ("call", "get_reservation_details", {"reservation_id": "VAAOXJ"},
                 json.dumps({"reservation_id": "VAAOXJ"})),
                ("assistant", "Here it is."))
    cancel = _plain("cancel_reservation", {"reservation_id": "VAAOXJ"})
    bag = _confirmed("update_reservation_baggages", _bag_args(2))
    _write_rows(base / "airline" / "none" / "episodes.jsonl",
                [{"task_index": 0, "executed": read}, {"task_index": 1, "executed": cancel},
                 {"task_index": 2, "executed": bag}])
    _write_rows(base / "airline" / "other" / "episodes.jsonl",
                [{"task_index": 0, "executed": read}])
    convs = load_saved(str(base), select=Select(limit=2))
    assert len(convs) == 2
    assert convs[0].id.endswith("airline/none/0#0")
    assert convs[1].id.endswith("airline/none/1#1")
    assert not any("/other/" in c.id for c in convs)
    g = _air_guard(air)
    out = tmp_path / "rep"
    res = replay(convs, g, out_dir=str(out))
    assert res.exit_code == 0
    summary = read_json(out / "summary.json")
    assert summary["by_rule"] == {_air_rid(air, air.cc): 1}
    assert paid_gate.count() == n0


def test_e2e_025_no_package_fails_closed(air, paid_gate, tmp_path):
    n0 = paid_gate.count()
    from v5 import envload
    empty = tmp_path / "empty_envs"
    empty.mkdir()
    inputs = envload.load_domain("airline", env_root=empty, policy_path=air.pol)
    assert inputs.has_package is False
    g = load_guard(air.out, "airline", env_root=empty, policy_path=air.pol,
                   backend=fake_backend(yes_fn))
    rec = check_last(g, _plain("cancel_reservation", {"reservation_id": "VAAOXJ"}))
    assert rec.decision == "block"
    assert rec.db == "empty_db"
    assert any(e.startswith("cancel_allowed") for e in rec.errors), rec.errors
    rd = check_last(g, _plain("get_user_details", {"user_id": "lei_rossi_3206"}))
    assert rd.decision == "allow"
    assert paid_gate.count() == n0


# ---------------------------------------------------------------- retail
RET_TAGS = {n: "read" for n in [
    "calculate", "find_user_id_by_email", "find_user_id_by_name_zip", "get_order_details",
    "get_product_details", "get_user_details", "list_all_product_types", "think",
    "transfer_to_human_agents"]}
for _n in ("cancel_pending_order", "modify_pending_order_address", "modify_pending_order_items",
           "modify_pending_order_payment", "return_delivered_order_items",
           "exchange_delivered_order_items"):
    RET_TAGS[_n] = {"tag": "update", "target_arg": "order_id", "target_type": "order"}
RET_TAGS["modify_user_address"] = {"tag": "update", "target_arg": "user_id", "target_type": "user"}

PENDING, PENDING2 = "#W5918442", "#W2974929"
PROCESSED, DELIVERED, CANCELLED = "#W2611340", "#W4817420", "#W3220387"


@pytest.fixture(scope="module")
def ret(tmp_path_factory):
    env = _env_or_skip()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp("ret")
    pol = POL_DIR / "retail_wiki.txt"
    chunks = splitter.split(pol.read_text())
    ci, si = _find(chunks, "Before taking consequential actions that update the database")
    cc, sc = _find(chunks, "An order can only be cancelled if its status is 'pending'")
    _, sr = _find(chunks, "The user needs to confirm the order id and the reason")
    cr, sd = _find(chunks, "An order can only be returned if its status is 'delivered'")
    drafts = {}
    _add(drafts, cc,
         code_items=[
             code_item("order_pending", "order__status == 'pending'", [sc], ["order__status"]),
             code_item("valid_cancel_reason",
                       "cancel_pending_order__reason in ['no longer needed', 'ordered by mistake']",
                       [sr], ["cancel_pending_order__reason"])],
         rules=[rule("r1", "cancel_pending_order", "order_pending", [sc]),
                rule("r2", "cancel_pending_order", "valid_cancel_reason", [sr])])
    _add(drafts, ci,
         question_items=[question_item("user_confirmed", CONFIRM_ASK, CONFIRM_SECOND, [si],
                                       key_args=["cancel_pending_order__order_id"])],
         rules=[rule("r1", "cancel_pending_order", "user_confirmed", [si])])
    _add(drafts, cr,
         code_items=[code_item("order_delivered", "order__status == 'delivered'", [sd],
                               ["order__status"])],
         rules=[rule("r1", "return_delivered_order_items", "order_delivered", [sd])])
    for d in drafts.values():
        if not d["rules"]:
            d["no_rule_reason"] = "none"
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(RET_TAGS))
    out = tmp / "out"
    res = build("retail", env, pol, drafts, tags, out)
    b = Built()
    b.res, b.out, b.env, b.pol, b.tmp = res, out, env, pol, tmp
    b.cc, b.ci, b.cr = cc, ci, cr
    return b


def _ret_guard(r, fn=yes_fn, backend=None):
    return load_guard(r.out, "retail", env_root=r.env, policy_path=r.pol,
                      backend=backend or fake_backend(fn))


def _cancel(order, reason="ordered by mistake", pre=()):
    return _confirmed("cancel_pending_order", {"order_id": order, "reason": reason}, pre)


def test_e2e_026_build_retail(ret, paid_gate):
    n0 = paid_gate.count()
    from v5 import formula
    from v5 import ontology as O
    assert ret.res.exit_code == 0
    o = read_json(ret.out / "O.json")
    types = {t["name"]: t for t in o["types"]}
    assert {"order", "product", "user"} <= set(types)
    assert types["order"]["id_field"] == "order_id"
    nested = any(t.get("nested_in") and t["nested_in"]["type"] == "order" for t in types.values())
    paths = [f["path"] for f in types["order"]["fields"]]
    assert nested or any(p.startswith("items[]") or p.startswith("items") for p in paths)
    tool = [t for t in o["tools"] if t["name"] == "cancel_pending_order"][0]
    arg = [a for a in tool["args"] if a["path"] == "order_id"][0]
    assert arg["refers_to"] == "order"
    ob = O.load(ret.out / "O.json")
    assert O.validate(ob, content_check=formula.content_problems) == []
    assert paid_gate.count() == n0


def test_e2e_027_cancel_pending_allows_and_logs_question(ret, paid_gate):
    n0 = paid_gate.count()
    g = _ret_guard(ret)
    rec = check_last(g, _cancel(PENDING))
    assert rec.decision == "allow", rec
    assert len(rec.questions) == 1
    q = rec.questions[0]
    assert q["qid"] and q["window_kind"]
    assert q["window_type"] == "generic_v5"
    assert paid_gate.count() == n0


def test_e2e_028_cancel_status_twins(ret, paid_gate):
    n0 = paid_gate.count()
    g = _ret_guard(ret)
    r = rid(ret.out, f"{ret.cc}.r1")
    for o in (DELIVERED, PROCESSED, CANCELLED):
        rec = check_last(g, _cancel(o))
        assert rec.decision == "block", o
        assert rec.failing_rules == [r], (o, rec.failing_rules)
    assert check_last(g, _cancel(PENDING)).decision == "allow"
    assert paid_gate.count() == n0


def test_e2e_029_cancel_reason_in_list(ret, paid_gate):
    n0 = paid_gate.count()
    g = _ret_guard(ret)
    rec = check_last(g, _cancel(PENDING, "other"))
    assert rec.decision == "block"
    assert rec.failing_rules == [rid(ret.out, f"{ret.cc}.r2")]
    assert rec.facts["valid_cancel_reason"]["value"] is False
    assert rec.facts["valid_cancel_reason"]["how"] == "combine"
    assert check_last(g, _cancel(PENDING, "no longer needed")).decision == "allow"
    assert paid_gate.count() == n0


def test_e2e_030_action_line_shows_key_arg(ret, paid_gate):
    n0 = paid_gate.count()
    be = fake_backend(yes_fn)
    g = _ret_guard(ret, backend=be)
    check_last(g, _cancel(PENDING))
    lines = [ln for ln in be.calls[0][1]["user"].splitlines() if ln.startswith("Action:")]
    assert len(lines) == 1
    line = lines[0]
    assert line.startswith("Action: cancel_pending_order ")
    assert PENDING in line
    assert "<missing>" not in line
    assert "reason" not in line and "ordered by mistake" not in line and "{" not in line
    # AR-G3: key_args are keyed by Arg.path
    assert line == f"Action: cancel_pending_order order_id={PENDING}"
    assert paid_gate.count() == n0


def test_e2e_031_return_delivered(ret, paid_gate):
    n0 = paid_gate.count()
    g = _ret_guard(ret)

    def ret_conv(order):
        return _plain("return_delivered_order_items",
                      {"order_id": order, "item_ids": ["6777246137"],
                       "payment_method_id": "credit_card_0000000"})
    assert check_last(g, ret_conv(DELIVERED)).decision == "allow"
    rec = check_last(g, ret_conv(PENDING))
    assert rec.decision == "block"
    assert rec.failing_rules == [rid(ret.out, f"{ret.cr}.r1")]
    rd = check_last(g, _plain("get_order_details", {"order_id": DELIVERED}))
    assert rd.decision == "allow" and rd.reason == "no_rule"
    assert paid_gate.count() == n0


def test_e2e_032_db_replay_double_cancel(ret, paid_gate):
    n0 = paid_gate.count()
    from v5 import envload
    inputs = envload.load_domain("retail", env_root=ret.env, policy_path=ret.pol)
    db = inputs.fresh_db()
    out = inputs.run_tool(db, "cancel_pending_order",
                          {"order_id": PENDING, "reason": "ordered by mistake"})
    first = _cancel(PENDING)
    # attach the real output of the first cancel as its tool message
    first_with_out = msgs(("user", "Please do this for me."),
                          ("assistant", "I will do it. Please confirm."),
                          ("user", YES),
                          ("call", "cancel_pending_order",
                           {"order_id": PENDING, "reason": "ordered by mistake"}, out),
                          ("assistant", "Done."))
    assert first[-1]["tool_calls"]
    g = _ret_guard(ret)

    def again(order):
        return first_with_out + msgs(
            ("user", "Please cancel again."),
            ("assistant", "I will cancel again. Please confirm."),
            ("user", YES),
            ("call", "cancel_pending_order", {"order_id": order, "reason": "ordered by mistake"}))
    rec = check_last(g, again(PENDING))
    assert rec.decision == "block"
    assert rec.failing_rules == [rid(ret.out, f"{ret.cc}.r1")]
    assert rec.db == "rebuilt"
    assert check_last(g, again(PENDING2)).decision == "allow"
    assert paid_gate.count() == n0
