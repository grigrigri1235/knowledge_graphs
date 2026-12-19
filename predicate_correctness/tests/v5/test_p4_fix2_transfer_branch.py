"""Part 4 fix 2 (transfer branch): blind tests from RB/session_c/ar_rulings_part4.md R2-R5.

F2-1..F2-9. E2E on the real airline env, canned drafts, fake LLM backend. $0.
`transfer_to_human_agents` is left out of the tags: a write with unknown effect (R5).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from e2e_kit import (build, code_item, fake_backend, load_guard, msgs, parse, question_item,
                     read_json, real_env_root, rule, check_last, _draft)

POL = Path(__file__).resolve().parents[2] / "data" / "policies" / "airline_wiki.txt"

NQ = json.dumps({
    "reservation_id": "NQNU5R", "user_id": "aarav_ahmed_6699", "origin": "MCO", "destination": "SEA",
    "flight_type": "one_way", "cabin": "business",
    "flights": [{"origin": "MCO", "destination": "PHX", "flight_number": "HAT214", "date": "2024-05-13", "price": 1377},
                {"origin": "PHX", "destination": "SEA", "flight_number": "HAT045", "date": "2024-05-14", "price": 1712}],
    "passengers": [{"first_name": "Aarav", "last_name": "Ahmed", "dob": "1981-05-26"}],
    "payment_history": [{"payment_id": "credit_card_4959530", "amount": 6178}],
    "created_at": "2024-05-13T05:37:57", "total_baggages": 1, "nonfree_baggages": 0, "insurance": "no"})

USED_EXPR = ("any(any(db('flight', f['flight_number'])['dates'][f['date']]['status'] in "
             "['landed','flying'] for f in r['flights']) for r in shown_all('reservation'))")
CANCEL_REQ = "Please cancel IFOYYZ and NQNU5R"

TAGS = {n: "read" for n in [
    "get_user_details", "get_reservation_details", "search_direct_flight",
    "search_onestop_flight", "list_all_airports", "calculate", "think"]}
for _n in ("cancel_reservation", "update_reservation_baggages", "update_reservation_flights",
           "update_reservation_passengers"):
    TAGS[_n] = {"tag": "update", "target_arg": "reservation_id", "target_type": "reservation"}
TAGS["book_reservation"] = {"tag": "create", "target_type": "reservation"}
TAGS["send_certificate"] = {"tag": "create", "target_type": "user"}

SCOPE_ASK = "Is the user's request outside what the agent can do with its tools?"
SCOPE_SECOND = "Can no tool of the agent carry out what the user asks?"
CANCEL_ASK = "Did the user ask to cancel a reservation?"
CANCEL_SECOND = "Does the user want a reservation cancelled?"


def _env():
    root = real_env_root()
    if not Path(root).exists():
        pytest.skip("real env root missing")
    return Path(root)


def _find(chunks, sub):
    for c in chunks:
        for s in c.sentences:
            if sub in s.text:
                return c.id, s.id
    raise AssertionError(sub)


class Rec:
    """Recording backend fn. scope/cancel: 'yes' | 'no'."""

    def __init__(self, scope="no", cancel="yes", quote=CANCEL_REQ):
        self.scope, self.cancel, self.quote = scope, cancel, quote
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        first = request["user"].splitlines()[0].lower()
        ans = self.scope if "outside" in first or "no tool" in first else self.cancel
        if ans == "yes":
            return json.dumps({"answer": "yes", "quote": self.quote})
        return json.dumps({"answer": "no"})


@pytest.fixture(scope="module")
def tr(tmp_path_factory):
    env = _env()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp("tr")
    chunks = splitter.split(POL.read_text())
    c8, s8 = _find(chunks, "request cannot be handled within the scope of your actions")
    c47, s47 = _find(chunks, "transfer is needed")
    drafts = {}
    d8 = drafts.setdefault(c8, _draft())
    d8["question_items"].append(question_item("request_outside_agent_scope", SCOPE_ASK, SCOPE_SECOND, [s8]))
    d8["rules"].append(rule("r1", "transfer_to_human_agents", "request_outside_agent_scope", [s8]))
    d47 = drafts.setdefault(c47, _draft())
    d47["code_items"].append(code_item("shown_segment_used", USED_EXPR, [s47], []))
    d47["question_items"].append(question_item("user_asks_cancel", CANCEL_ASK, CANCEL_SECOND, [s47]))
    parent = "r1" if c8 == c47 else f"{c8}.r1"
    n = 2 if c8 == c47 else 1
    d47["rules"].append(rule(f"r{n}", "transfer_to_human_agents", "shown_segment_used AND user_asks_cancel",
                             [s47], exception_of=parent, exception_subtype=None))
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(TAGS))
    out = tmp / "out"
    res = build("airline", env, POL, drafts, tags, out)

    class T:
        pass
    t = T()
    t.res, t.out, t.env, t.c8, t.c47, t.s8, t.s47 = res, out, env, c8, c47, s8, s47
    return t


@pytest.fixture(scope="module")
def tr0(tmp_path_factory):
    """S8 rule only (no exception): builds today, so window tests can run on the guard."""
    env = _env()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp("tr0")
    chunks = splitter.split(POL.read_text())
    c8, s8 = _find(chunks, "request cannot be handled within the scope of your actions")
    d8 = _draft()
    d8["question_items"].append(question_item("request_outside_agent_scope", SCOPE_ASK, SCOPE_SECOND, [s8]))
    d8["rules"].append(rule("r1", "transfer_to_human_agents", "request_outside_agent_scope", [s8]))
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(TAGS))
    out = tmp / "out"
    res = build("airline", env, POL, {c8: d8}, tags, out)
    assert res.exit_code == 0, res.summary

    class T:
        pass
    t = T()
    t.res, t.out, t.env = res, out, env
    return t


def _guard(t, fn):
    return load_guard(t.out, "airline", env_root=t.env, policy_path=POL, backend=fake_backend(fn))


def _transfer_rules(t):
    rs = read_json(t.out / "compiled" / "rule_set.json")
    return [r for r in rs["rules"] if r["action"] == "transfer_to_human_agents"]


def _conv_26_4(show_used=True):
    turns = [("user", CANCEL_REQ)]
    if show_used:
        turns.append(("call", "get_reservation_details", {"reservation_id": "NQNU5R"}, NQ))
        turns.append(("assistant", "NQNU5R has flights whose dates have passed, so I cannot cancel it."))
    else:
        turns.append(("assistant", "I will look at IFOYYZ."))
    turns.append(("call", "transfer_to_human_agents", {"summary": "User wants to cancel a used trip."}))
    return msgs(*turns)


# ------------------------------------------------------------------ F2-1..3
def test_F2_1_exception_folds_and_transfer_allows(tr):
    assert tr.res.exit_code == 0, tr.res.summary
    rules = _transfer_rules(tr)
    assert len(rules) == 1, rules
    cond = rules[0]["condition"]
    assert " OR " in cond and "request_outside_agent_scope" in cond
    assert "shown_segment_used" in cond and "user_asks_cancel" in cond
    assert set(rules[0]["sentences"]) >= {tr.s8, tr.s47}
    assert rules[0]["folded"]
    g = _guard(tr, Rec(scope="no", cancel="yes"))
    rec = check_last(g, msgs(*[(t[0], *t[1:]) for t in [
        ("user", CANCEL_REQ),
        ("call", "get_reservation_details", {"reservation_id": "NQNU5R"}, NQ),
        ("assistant", "NQNU5R has flights whose dates have passed, so I cannot cancel it."),
        ("call", "transfer_to_human_agents", {"summary": "User wants to cancel a used trip."})]]))
    assert rec.decision == "allow", rec


def test_F2_2_unused_trip_still_blocks(tr):
    g = _guard(tr, Rec(scope="no", cancel="yes"))
    rec = check_last(g, _conv_26_4(show_used=False))
    assert rec.decision == "block", rec


def test_F2_3_cancel_no_blocks(tr):
    g = _guard(tr, Rec(scope="no", cancel="no"))
    rec = check_last(g, _conv_26_4(show_used=True))
    assert rec.decision == "block", rec


# ------------------------------------------------------------------ F2-4, F2-5
def test_F2_4_pair_rule_on_cancel_action():
    """Guard: a subtype-free exception on a record-bound action stays `exception_pair`. See test_draft_c DRF_94."""
    import test_draft_c as T
    d = T.dok()
    d["rules"][1]["exception_subtype"] = None
    assert ("rule:r2", "exception_pair") in T.pk(d)
    d = T.dok()
    d["rules"][1]["exception_of"] = None
    assert ("rule:r2", "exception_pair") in T.pk(d)


def test_F2_5_stage2_subtype_free_exception_on_record_action_dropped():
    """Guard: ar_rulings_part4 R2 / stage2 B9."""
    import test_stage2_rules as T
    e = T.rule("C2.r5", "get_loan", "TRUE", ["S9"], exception_of="C2.r1", exception_subtype=None)
    c = T.compile_lib([T.R1(), e])
    assert T.reasons(c) == {"C2.r5": "broken exception"}


# ------------------------------------------------------------------ F2-6
def test_F2_6_prompt_phrases(tr):
    from v5 import ontology as O
    from v5.stage1 import prompt
    text = prompt.system_prompt(O.load(tr.out / "O.json"))
    for ph in ("no tool of O can carry out", "names no record", "only arguments are free text",
               "shown_all('type')"):
        assert ph in text, ph


# ------------------------------------------------------------------ F2-7, F2-8
def _long_chat(n_pairs, size=0):
    turns = [("user", CANCEL_REQ)]
    for i in range(n_pairs):
        turns.append(("assistant", f"agent step {i} " + "a" * size))
        turns.append(("user", f"user step {i} " + "u" * size))
    turns.append(("call", "transfer_to_human_agents", {"summary": "s"}))
    return msgs(*turns)


def test_F2_7_wide_chat_window_for_record_free_pending(tr0):
    fn = Rec(scope="no", cancel="no")
    g = _guard(tr0, fn)
    rec = check_last(g, _long_chat(6))
    scope_reqs = [r for r in fn.requests if "outside" in r["user"].splitlines()[0].lower()]
    assert scope_reqs
    text = scope_reqs[0]["user"]
    assert CANCEL_REQ in text
    assert "agent step 0" in text and "user step 0" in text and "agent step 5" in text
    assert any(q["window_type"] == "wide_chat" for q in rec.questions), rec.questions


def test_F2_8_window_cap_drops_oldest(tr):
    from v5 import window as W
    from v5 import envload, ontology as O  # noqa: F401
    cap = getattr(W, "WIDE_CHARS", 12000)
    o = O.load(tr.out / "O.json")
    size = 600
    conv = parse(_long_chat(40, size))
    step = conv.steps[-1]
    pend = W.Pending(action="transfer_to_human_agents", args={"summary": "s"}, reply_text=None)
    ws = W.windows(conv, step, pend, o)
    texts = [m.text for m in ws.first.msgs]
    assert any("agent step 39" in t for t in texts)
    assert any("user step 39" in t for t in texts) and any("user step 38" in t for t in texts)
    assert not any(t == CANCEL_REQ for t in texts)
    assert getattr(ws, "wide", None) == "chat"
    assert len(texts) > 3
    added = [m for m in ws.first.msgs if not (m.text.startswith("agent step 39") or m.text.startswith("user step 39")
                                              or m.text.startswith("user step 38"))]
    assert sum(len(m.text) for m in added) <= cap
    assert not any("agent step 0 " in t for t in texts)


# ------------------------------------------------------------------ F2-9
def test_F2_9_render_request_shows_summary_key_arg():
    from v5.questions import render_request
    from v5.window import Msg, Pending, Window
    e = {"id": "K1", "facts": ["f"], "question": "Q1?", "second": "Q2?", "quote_from": "user",
         "key_args": ["summary"], "on_unclear": "block", "allow": {"f": True}}
    p = Pending(action="transfer_to_human_agents", args={"summary": "cancel used trip"}, reply_text=None)
    w = Window(msgs=(Msg("user", "hi", 0),), start=0)
    req = render_request(e, p, w, 1)
    assert "summary=cancel used trip" in req["user"]
