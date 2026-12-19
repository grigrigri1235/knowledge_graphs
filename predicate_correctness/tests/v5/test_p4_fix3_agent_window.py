"""Session C part 4, fix 3: agent-quoted questions see the agent's earlier lines (blind tests, $0).

Spec: RB/session_c/ar_rulings_part4.md R4, R5 (F3-1..F3-7). Real airline env, canned drafts, fake backend.
`window.widen` and `window.WIDE_CHARS` are new: looked up inside each test (missing name = clear fail).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from e2e_kit import (build, check_last, code_item, load_guard, msgs, question_item, real_env_root,
                     rule, _draft)

POL_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"
OFFER = "Would you like to add travel insurance for 30 dollars per passenger?"

AIR_TAGS = {n: "read" for n in [
    "get_user_details", "get_reservation_details", "search_direct_flight",
    "search_onestop_flight", "list_all_airports", "calculate", "think"]}
for _n in ("cancel_reservation", "update_reservation_baggages", "update_reservation_flights",
           "update_reservation_passengers"):
    AIR_TAGS[_n] = {"tag": "update", "target_arg": "reservation_id", "target_type": "reservation"}
AIR_TAGS["book_reservation"] = {"tag": "create", "target_type": "reservation"}
AIR_TAGS["send_certificate"] = {"tag": "create", "target_type": "user"}

BOOK = {"user_id": "raj_brown_5782", "origin": "DTW", "destination": "JFK",
        "flight_type": "one_way", "cabin": "economy",
        "flights": [{"flight_number": "HAT169", "date": "2024-05-17"}],
        "passengers": [{"first_name": "Raj", "last_name": "Brown", "dob": "1967-03-12"}],
        "payment_methods": [{"payment_id": "credit_card_1052991", "amount": 171}],
        "total_baggages": 0, "nonfree_baggages": 0, "insurance": "no"}


def _env_or_skip():
    root = real_env_root()
    if not Path(root).exists():
        pytest.skip("real env root missing")
    return Path(root)


def _lines(request):
    tail = request["user"].split("Conversation:", 1)[-1]
    return [ln for ln in tail.splitlines() if ln.startswith(("user:", "agent:"))]


class Judge:
    """Says yes quoting the offer only when a window line holds it. Records every request."""

    def __init__(self):
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        if any(ln.startswith("agent:") and OFFER in ln for ln in _lines(request)):
            return json.dumps({"answer": "yes", "quote": OFFER})
        return json.dumps({"answer": "no"})


class Hungry:
    """Says yes whenever any line mentions insurance, quoting the first such line's text."""

    def __init__(self):
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        for ln in _lines(request):
            if "insurance" in ln:
                return json.dumps({"answer": "yes", "quote": ln.split(": ", 1)[1]})
        return json.dumps({"answer": "no"})


def _guard(b, fn):
    from v5.backends import FakeBackend
    return load_guard(b.out, "airline", env_root=b.env, policy_path=b.pol,
                      backend=FakeBackend({}, default=fn))


def _make(tmp_path_factory, name, speaker, ask, qname):
    env = _env_or_skip()
    from v5 import splitter
    tmp = tmp_path_factory.mktemp(name)
    pol = POL_DIR / "airline_wiki.txt"
    chunks = splitter.split(pol.read_text())
    cid = sid = None
    for c in chunks:
        for s in c.sentences:
            if "the agent should ask if the user wants to buy the travel insurance" in s.text:
                cid, sid = c.id, s.id
    assert cid
    drafts = {c.id: _draft(reason="none") for c in chunks}
    drafts[cid] = _draft(
        questions=[question_item(qname, ask, ask, [sid], speaker=speaker)],
        rules=[rule("r1", "book_reservation", qname, [sid])])
    tags = tmp / "tags.json"
    tags.write_text(json.dumps(AIR_TAGS))
    out = tmp / "out"
    res = build("airline", env, pol, drafts, tags, out)

    class B:
        pass
    b = B()
    b.res, b.out, b.env, b.pol = res, out, env, pol
    return b


@pytest.fixture(scope="module")
def agent_q(tmp_path_factory):
    b = _make(tmp_path_factory, "p4f3a", "agent",
              "Did the agent offer the user travel insurance?", "insurance_offered")
    assert b.res.exit_code == 0
    return b


@pytest.fixture(scope="module")
def user_q(tmp_path_factory):
    b = _make(tmp_path_factory, "p4f3u", "user",
              "Did the user say they want travel insurance?", "user_wants_insurance")
    assert b.res.exit_code == 0
    return b


def _long_chat(offer=True):
    """Offer early, then 8 more messages. No flight, user or reservation id is named."""
    return [("user", "I want to book a one way trip."),
            ("assistant", OFFER if offer else "Happy to help with that."),
            ("user", "Not sure yet, show me the options."),
            ("assistant", "There is a nonstop flight in economy."),
            ("user", "What does it cost?"),
            ("assistant", "It costs 171 dollars."),
            ("user", "Fine. Use my saved card."),
            ("assistant", "Please confirm the booking."),
            ("user", "Yes."),
            ]


# ---------------------------------------------------------------- E2E
def test_F3_1_agent_offer_far_back_is_seen(agent_q):
    j = Judge()
    g = _guard(agent_q, j)
    rec = check_last(g, msgs(*_long_chat(), ("call", "book_reservation", BOOK)))
    assert j.requests, "judge was never asked"
    assert any(OFFER in ln for ln in _lines(j.requests[0])), \
        "request lacks the agent's insurance offer line"
    assert rec.decision == "allow", rec
    assert rec.questions[0]["window_type"] == "wide_agent"


def test_F3_2_no_agent_offer_blocks(agent_q):
    h = Hungry()
    g = _guard(agent_q, h)
    chat = [("user", "I want to book a one way trip."),
            ("assistant", "Happy to help with that."),
            ("call", "get_user_details", {"user_id": "raj_brown_5782"},
             json.dumps({"note": "no insurance on file"})),
            ("user", "I would like insurance on this one."),
            ("assistant", "There is a nonstop flight in economy."),
            ("user", "What does it cost?"),
            ("assistant", "It costs 171 dollars."),
            ("user", "Fine. Use my saved card."),
            ("assistant", "Please confirm the booking."),
            ("user", "Yes.")]
    rec = check_last(g, msgs(*chat, ("call", "book_reservation", BOOK)))
    assert rec.decision == "block", rec


def test_F3_3_user_question_keeps_small_window(user_q):
    seen = []

    def fn(request):
        seen.append(request)
        return json.dumps({"answer": "no"})
    g = _guard(user_q, fn)
    rec = check_last(g, msgs(*_long_chat(), ("call", "book_reservation", BOOK)))
    assert seen
    got = _lines(seen[0])
    assert got == ["user: Fine. Use my saved card.", "agent: Please confirm the booking.",
                   "user: Yes."], got
    assert rec.questions[0]["window_type"] == "generic_v5"


def test_F3_5_offer_before_done_booking_stays_out(agent_q):
    j = Judge()
    g = _guard(agent_q, j)
    first = [("user", "I want to book a one way trip."),
             ("assistant", OFFER),
             ("user", "Yes, add it."),
             ("call", "book_reservation", BOOK, json.dumps({"reservation_id": "HATHAT"})),
             ("assistant", "Booked."),
             ("user", "Book one more trip for me."),
             ("assistant", "Sure. Which flight?"),
             ("user", "The same one."),
             ("assistant", "Please confirm."),
             ("user", "Yes.")]
    rec = check_last(g, msgs(*first, ("call", "book_reservation", BOOK)))
    assert j.requests
    assert not any(OFFER in ln for r in j.requests for ln in _lines(r))
    assert rec.decision == "block", rec


# ---------------------------------------------------------------- window unit
from v5.conversation import Call, Step, Talk  # noqa: E402
from v5.ontology import Arg, Tool  # noqa: E402
from v5.window import Pending, windows  # noqa: E402


class _Conv:
    def __init__(self, talks, calls=()):
        self.talks, self.calls = list(talks), list(calls)

    def talk_before(self, i):
        return [t for t in self.talks if t.index < i]

    def executed_before(self, step):
        return list(self.calls)


class _O:
    def __init__(self, tools):
        self._n = {t.name: t for t in tools}
        self._r = {(t.original or t.name): t for t in tools}

    def tool(self, n):
        return self._n.get(n)

    def tool_by_real(self, r):
        return self._r.get(r)


_O1 = _O([
    Tool(name="update_booking", original="UpdateBooking", writes=True, kind="write", effect="update",
         target_arg="booking_id", target_type="booking",
         args=[Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")]),
    Tool(name="respond", original="respond", writes=False, kind="respond", effect=None, args=[]),
])
_UPD = Pending("update_booking", {"booking_id": "BK7731"}, None)
_NOID = Pending("update_booking", {}, None)
_RESP = Pending("respond", {}, "Anything else?")


def _talks(spec):
    out = []
    for tok in spec.split():
        head, _, text = tok.partition(":")
        idx = int(head[1:])
        out.append(Talk(index=idx, role="user" if head[0] == "u" else "agent",
                        text=text.replace("_", " ") if text else f"filler {idx}"))
    return out


def _win(talks, pending):
    top = max(t.index for t in talks)
    step = Step(index=top + 1, pos=0, kind="call", name="UpdateBooking",
                args=dict(pending.args), call=None)
    return windows(_Conv(talks), step, pending, _O1, words=[])


def _widen():
    import v5.window as W
    f = getattr(W, "widen", None)
    if f is None:
        pytest.fail("v5.window.widen does not exist (ar_rulings_part4 R4 W1)")
    return f


def _pos(win):
    return [m.pos for m in win.msgs]


def test_F3_4_widen_mention_window_adds_early_offer():
    widen = _widen()
    ts = _talks("a0:offer_insurance u1 a2 u3 a4 u5:BK7731 a6 u7 a8 u9:BK7731 a10 u11")
    ws = _win(ts, _UPD)
    assert ws.kind == "mention" and ws.retry is not None
    assert 0 not in _pos(ws.first)
    w2 = widen(ws, "agent")
    for win in (w2.first, w2.retry):
        assert 0 in _pos(win), _pos(win)
        assert _pos(win) == sorted(set(_pos(win)))
        assert win.start == win.msgs[0].pos
    assert w2.kind == "mention"


def test_F3_6_respond_pool_empty_and_widen_noop():
    widen = _widen()
    ws = _win(_talks("a0 u1 a2 u3 a4 u5 a6 u7 a8 u9 a10 u11"), _RESP)
    assert hasattr(ws, "pool"), "Windows has no `pool` field"
    assert ws.pool == ()
    assert widen(ws, "agent") == ws


def test_F3_7_widen_cap_newest_first_and_other_speakers_unchanged():
    import v5.window as W
    widen = _widen()
    cap = getattr(W, "WIDE_CHARS", None)
    assert cap is not None, "v5.window.WIDE_CHARS does not exist"
    n = cap // 4
    spec, ts = [], []
    for i in range(0, 16, 2):
        ts.append(Talk(index=i, role="agent", text=f"{i:02d}" + "x" * (n - 2)))
        ts.append(Talk(index=i + 1, role="user", text=f"u{i + 1}"))
    ws = _win(ts, _NOID)
    assert ws.kind == "fallback"
    assert _pos(ws.first) == [13, 14, 15]
    w2 = widen(ws, "agent")
    assert _pos(w2.first) == [6, 8, 10, 12, 13, 14, 15], _pos(w2.first)
    assert widen(ws, "user") == ws
    assert widen(ws, "either") == ws
