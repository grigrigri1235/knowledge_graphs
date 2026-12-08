"""The conversation walk of the offline development check (tracker.scoring.offline.walk). $0: no LLM call.

The live part of tracker v3's p9 run (was v3_p9_run.py), moved verbatim (reorg P4c):
  WalkStates(conv, counts, verify_every)  the guard's offline state_source (one Tracker fed along the conversation)
  same_state(a, b)                        two States equal
  install_judge_counters()                TGR's LLM judge and the runner's structured call: counted in COUNT, refused
"""
from __future__ import annotations

import collections
import sys
from typing import Any, Dict, List

sys.dont_write_bytecode = True

from tracker.guard import offline_base as O                                     # noqa: E402  (sets up the runner path)
from tracker.state import state as S                                 # noqa: E402

COUNT: collections.Counter = collections.Counter()          # judge / LLM calls seen (P9.1: 0)


# ----------------------------------------------------------------------------------------------- safety
def install_judge_counters() -> None:
    """TGR's own LLM judge and the runner's structured LLM call: counted, then refused (P9.1)."""
    from method_tgr import llm as tgr_llm                                 # runner copy
    from method_tgr import runtime as RT

    def judge(self, *a, **k):
        COUNT["TGR._judge (LLM judge) calls"] += 1
        raise AssertionError("TGR's LLM judge was called")

    def structured(*a, **k):
        COUNT["method_tgr.llm.structured calls"] += 1
        raise AssertionError("an LLM call was attempted")

    RT.TGR._judge = judge
    tgr_llm.structured = structured
    RT.llm.structured = structured


# ----------------------------------------------------------------------------------------------- states
def same_state(a: Any, b: Any) -> bool:
    return (a.db == b.db and a.shown == b.shown and a.shown_meta == b.shown_meta and a.events == b.events
            and a.mismatches == b.mismatches and a.parse_problems == b.parse_problems and a.problems == b.problems
            and a.n_steps == b.n_steps and a.today == b.today and a.today_text == b.today_text
            and a.pending == b.pending and a.domain == b.domain)


class WalkStates:
    """The guard's offline state_source for one conversation: one Tracker fed along the executed messages. Falls
    back to build_state when the history is not a prefix of this conversation, goes back, or ends inside a call."""

    def __init__(self, conv: O.SavedConversation, counts: collections.Counter, verify_every: int):
        self.executed = conv.ep["executed"]
        self.domain = conv.domain
        self.tr = S.Tracker(conv.domain)
        self.i = 0
        self.n = 0                                   # states given so far (the verified ones: fixed per conversation)
        self.ordinal = conv.ordinal
        self.counts = counts
        self.verify_every = max(0, int(verify_every))

    def __call__(self, history: List[dict], tool: str, args: Dict[str, Any]) -> Any:
        c = self.counts
        n = len(history)
        prefix = (n >= self.i and n <= len(self.executed)
                  and all(history[k] is self.executed[k] for k in range(n)))
        if not prefix:
            c["walk: fallback to build_state (not a prefix)"] += 1
            return S.build_state(history, {"tool": tool, "args": args}, domain=self.domain)
        while self.i < n:
            self.tr.feed_message(self.executed[self.i])
            self.i += 1
        if self.tr._open:
            c["walk: fallback to build_state (open call)"] += 1
            return S.build_state(history, {"tool": tool, "args": args}, domain=self.domain)
        st = self.tr.state
        st.pending = S.normalize_action({"tool": tool, "args": args})
        c["walk: states"] += 1
        self.n += 1
        if self.verify_every and (self.ordinal + self.n - 1) % self.verify_every == 0:
            ref = S.build_state(history, {"tool": tool, "args": args}, domain=self.domain)
            c["walk: verified with build_state"] += 1
            if not same_state(st, ref):
                c["walk: DIFFERS from build_state"] += 1
                return ref
        return st
