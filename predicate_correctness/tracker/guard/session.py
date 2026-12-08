"""The guard session: one way to build and run the v4 tracker (tracker/guard/tracker.py) for every caller.

    s = session.open(domain, answers, mode="live" | "offline" | "capture", **switches)
    conv = s.new_conversation()               # a new conversation (its block memory starts empty)
    rec = s.check(history, msg, past, n_exec=..., judged=...)      # TGR's record of one check
    s.last_message_inputs                     # capture: what the block message of the last check got

Modes (the block memory follows what each caller did before the session existed):
  live      the runner. new_conversation() gives the partner Conversation with v4_blocks = []; `past` of check() is
            that conversation (the copy's episode loop hands it back); stepping is TGR.step (trace, retries) on it.
            Memory: per conversation, on conv.v4_blocks.
  offline   the offline eval. check() runs one saved check on a fresh Conversation(trace=past). Memory: per
            conversation (new_conversation() starts a fresh list; every check of the conversation sees it).
  capture   the message check. As offline, but memory: empty on every check (as offline_base.run_guard), and the
            message inputs are kept.
memory="conversation" | "call" and capture=True | False override a mode's default.

Switches: live takes LIVE_SWITCHES (meaning tiny, messages rule); offline / capture take meaning tiny when an answers
hook is given, else saved_judge (the saved judge values stand in, set per check through `judged`), messages rule,
lazy. Any keyword of tracker.build (messages, lazy, facts_path, ...) overrides.

Our code: never imports a scoring or runner module; no LLM call (the answers hook makes the tiny calls, if any).
"""
from __future__ import annotations

import copy
import threading
from typing import Any, Dict, List, Optional

MODES = ("live", "offline", "capture")
MEMORY = ("conversation", "call")
DEFAULT_MEMORY = {"live": "conversation", "offline": "conversation", "capture": "call"}
TRACKER_MODULE = "tracker.guard.tracker"             # the runner's info["module"]; tests replace its build()
LIVE_SWITCHES = {"facts": "v4", "meaning": "tiny", "messages": "rule"}      # stored in run.json: keep


def _tracker_module():
    from tracker.guard import tracker as T            # looked up at build time (tests spy on T.build)
    return T


def switches_of(mode: str, answers: Any = None, **switches: Any) -> Dict[str, Any]:
    """The keywords of tracker.build for this mode (besides answers)."""
    if mode == "live":
        out = dict(LIVE_SWITCHES)
    elif mode in ("offline", "capture"):
        out = {"meaning": "tiny" if answers is not None else "saved_judge", "messages": "rule", "lazy": True}
    else:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    out.update(switches)
    return out


class Session:
    """One domain's v4 tracker, its switches and its block memory. See the module text."""

    def __init__(self, domain: str, answers: Any, mode: str, tools: Optional[List[dict]] = None,
                 memory: Optional[str] = None, capture: Optional[bool] = None, **switches: Any):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
        memory = memory or DEFAULT_MEMORY[mode]
        if memory not in MEMORY:
            raise ValueError(f"memory must be one of {MEMORY}, not {memory!r}")
        if mode == "live" and memory != "conversation":
            raise ValueError("a live session keeps its block memory on the conversation")
        self.domain, self.mode, self.memory, self.answers = domain, mode, memory, answers
        self.capture = (mode == "capture") if capture is None else bool(capture)
        if mode == "live" and self.capture:
            raise ValueError("a live session does not capture message inputs")
        self.switches = switches_of(mode, answers, **switches)
        T = _tracker_module()
        if mode == "live":
            self.guard = T.build(domain, tools, answers=answers, **dict(self.switches))
        else:
            kw = dict(self.switches)
            if kw.get("meaning") == "tiny":
                kw["answers"] = answers
            self.guard = T.build(domain, tools, **kw)
        self._blocks: List[dict] = []
        self._tl = threading.local()
        if self.capture:
            self.guard.on_message = self._keep_message

    # ----------------------------------------------------------------------------------------------- the tracker
    @property
    def info(self) -> Dict[str, Any]:
        return getattr(self.guard, "info", None) or {}

    @property
    def config(self) -> Any:
        return getattr(self.guard, "config", None)

    @property
    def rule_table(self) -> dict:
        return self.guard.rule_table

    @property
    def rule_set(self) -> dict:
        return self.guard.rule_set

    @property
    def counters(self) -> Any:
        return self.guard.counters

    @property
    def state_source(self) -> Any:
        return self.guard.state_source

    @state_source.setter
    def state_source(self, fn: Any) -> None:
        """Offline speed only: (history, tool, args) -> State, equal to build_state's; None = build_state."""
        self.guard.state_source = fn

    # ----------------------------------------------------------------------------------------------- conversations
    def new_conversation(self, conv: Any = None) -> Any:
        """live: the conversation of a new episode (conv, else the partner Conversation) with v4_blocks = [];
        offline / capture: a fresh block memory for the checks to come (the list is returned)."""
        if self.mode == "live":
            if conv is None:
                from method_tgr.runtime import Conversation              # runner copy
                conv = Conversation()
            conv.v4_blocks = []
            return conv
        self._blocks = []
        return self._blocks

    def check(self, history: List[dict], msg: dict, past: Any, *, n_exec: int,
              judged: Optional[Dict[str, dict]] = None, messages: Optional[str] = None) -> dict:
        """TGR's record of one check (rec["trace_len_before"] added).
        live: past = the conversation of new_conversation(); TGR.step (the trace grows, the memory too).
        offline / capture: past = the trace entries before this check; judged = the saved judge values (saved_judge);
        messages = this check only with another message switch (frozen | rule | simple)."""
        from repro_online.guards import make_step                        # runner copy
        if self.mode == "live":
            n = len(past.trace)
            rec = self.guard.step(past, make_step(history, msg, n_exec))
            rec["trace_len_before"] = n
            return rec
        from method_tgr.runtime import Conversation                      # runner copy
        g = self.guard
        self._tl.cap = None
        g.set_given(judged)
        step = make_step(list(history), msg, n_exec)
        conv = Conversation(trace=list(past))
        blocks = self._blocks
        if self.memory == "conversation":
            conv.v4_blocks = blocks
        old = g.switches["messages"]
        if messages is not None:
            g.switches["messages"] = messages
        try:
            rec = g._step(conv, step)
        finally:
            g.switches["messages"] = old
        if self.memory == "conversation":
            got = getattr(conv, "v4_blocks", blocks)
            if got is not blocks:                               # the guard replaced the list: keep its content
                blocks[:] = list(got or [])
        rec["trace_len_before"] = len(past)
        return rec

    def commit(self, conv: Any, rec: dict) -> None:
        """live: a step executed through the cap override (TGR's commit, the memory entry marked executed)."""
        self.guard.commit(conv, rec)

    # ----------------------------------------------------------------------------------------------- capture
    def _keep_message(self, step: Any, violated: Any, text: str) -> None:
        g = self.guard
        try:
            d = g.message_inputs(step)
        except Exception:  # noqa: BLE001 - no data: the caller's check says so
            d = None
        self._tl.cap = {"violated": copy.deepcopy(violated), "data": d, "text": text,
                        "message": g.message_record()}

    @property
    def last_message_inputs(self) -> Optional[dict]:
        """capture: {violated, data (tool, args, results, state, view), text, message} of the last check's block
        message on this thread; None when it allowed (or capture is off)."""
        return getattr(self._tl, "cap", None)


def open(domain: str, answers: Any = None, mode: str = "live", **switches: Any) -> Session:   # noqa: A001
    """A guard session of one domain. tools: the live tool list; memory / capture: see the module text; any other
    keyword goes to tracker.build."""
    return Session(domain, answers, mode, **switches)

