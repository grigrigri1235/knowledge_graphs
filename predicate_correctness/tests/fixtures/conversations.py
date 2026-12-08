"""Shared test fixtures: tiny conversations built with τ-bench's own tool outputs (state.run_tool on a fresh
database copy, so the state replays them exactly), the retail users they use, and the check context the fact helpers
get (fact_eval.CheckContext). register_helpers() registers the built-in fact helpers (importing a helper module
registers nothing). No LLM call, no network."""
from __future__ import annotations

import copy
import json
import re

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


_V3_DOC = {}


def v3_fact_hook(policy="no"):
    """questions.Questions with FakeBackend(policy) over the v3 questions file, for the tests whose fact files are
    still v3 fact files (they ask K2, K5, K9, ... with v3's inputs; the v4 file has not all of them). Each question is
    marked system 1 (v3's system text and schema); the hook renders it the v4 way, which a fake backend ignores.
    Goes when those fixtures move to the v4 facts (P8 step 4)."""
    from tracker.questions import questions as Q
    if "doc" not in _V3_DOC:
        doc = copy.deepcopy(Q.load_questions())
        for q in doc["questions"].values():
            q["system_version"] = 1
        _V3_DOC["doc"] = Q.normalize_doc_v4(doc)
    return Q.Questions(Q.FakeBackend(policy), doc=_V3_DOC["doc"])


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


# P5 dropped "_v4" from these fact-helper names. The build agents' overlays (output/eval_v4/overlays/*.json, stored
# output) still use the old names; load_overlay_json reads one with the new names.
RENAMED_HELPERS = (
    "insurance_stated", "listing_window", "listing_anchors", "listing_ok", "listing_missing_count", "listing_reason_ok",
    "listing_reason_candidates", "go_ahead_anchors", "go_ahead_candidates", "go_ahead_fast", "clash_free",
    "short_go_ahead", "insurance_candidates", "reply_names_other_db_user", "other_person_precondition", "trip_fits",
    "anchor_names_route", "trip_type_stated", "anchor_names_flights", "offer_db_kinds", "user_not_found",
    "cancel_attempted", "user_messages_with_agent_before")
_OLD_NAME_RE = re.compile(r"\b(" + "|".join(RENAMED_HELPERS) + r")_v4\b")


def load_overlay_json(path):
    with open(path, encoding="utf-8") as f:
        return json.loads(_OLD_NAME_RE.sub(r"\1", f.read()))
