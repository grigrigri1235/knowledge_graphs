"""Shared test fixtures: tiny conversations built with τ-bench's own tool outputs (state.run_tool on a fresh
database copy, so the state replays them exactly), the retail users they use, and the check context the fact helpers
get (fact_eval.CheckContext). register_helpers() registers the built-in fact helpers (importing a helper module
registers nothing). No LLM call, no network."""
from __future__ import annotations

import copy
import json

from tracker.facts import fact_eval as F
from tracker.state import state as S
from tracker.view import message_view as MV

OLIVIA = "olivia_ito_3591"            # retail: gift_card_7794233 (balance 56), paypal_8049766, visa 9182
OLIVIA_EMAIL = "olivia.ito5204@example.com"
MIA = "mia_moore_8366"                # retail: another user
ORDER = "#W5442520"                   # Olivia's pending order


def register_helpers() -> None:
    """The built-in fact helpers (fact_eval.register_all(); idempotent)."""
    F.register_all()


def build(domain, steps, pending=None):
    """(history, state, view) of a tiny conversation. steps: ("user", text) | ("agent", text) |
    ("call", tool, args); a call's output comes from τ-bench's own tool code."""
    db = S.load_db(domain)
    hist = [{"role": "system", "content": "policy"}]
    for i, s in enumerate(steps):
        if s[0] == "user":
            hist.append({"role": "user", "content": s[1]})
        elif s[0] == "agent":
            hist.append({"role": "assistant", "content": s[1], "tool_calls": None})
        else:
            tool, args = s[1], s[2]
            out = S.run_tool(domain, db, tool, copy.deepcopy(args))
            cid = f"call_{i}"
            hist.append({"role": "assistant", "content": None, "tool_calls": [
                {"id": cid, "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]})
            hist.append({"role": "tool", "tool_call_id": cid, "name": tool, "content": out})
    st = S.build_state(hist, pending, domain=domain)
    return hist, st, MV.build_view(hist, pending, st, domain)


def Ctx(st, view, args=None, answers=None):
    """The check context of a conversation (args None: the view's pending call arguments)."""
    return F.CheckContext.of(st, view, args=args, answers=answers)


def ctx_of(domain, steps, pending=None):
    hist, st, view = build(domain, steps, pending)
    return Ctx(st, view)
