"""Question runtime of v5 (P9b): window, call text, speaker quote check, one merged retry, on_unclear log.

Spec: v5_architechture/rule_building/lessons/reask_proposal.md (merged retry) and decisions.md (Build log P8b / P9b).
No LLM here: answers come from the hook given to fact_eval.evaluate(answers=...) (tracker.questions.questions.Questions).

    from tracker.extract import runtime_v5 as R5
    with R5.bind_v5(o, questions_doc, facts_doc) as rt:       # ONE merged scope: O's helpers + v5_window + ask_first_yes
        FE.evaluate(entry, state, args, view=view, answers=hook)   # hook = Questions(backend, doc=questions_doc)
    rt.events                                                  # one dict per question run (see below)

Flow of one question (at most 2 calls):
  call 1  first wording, primary window.  yes: pass.
  "no"    wide window exists: call 2 = first wording, wide window.  Else: no.
  unresolved (unclear / quote failed / bad output): call 2 = `second` wording, wide window if one exists, else the
          same window.
  call 2 wins: yes -> pass, no -> no, unresolved -> the question's on_unclear (block raises UseBlockingValue;
          allow gives the question's stored per-fact `allow` value (set by stage2_facts), and is logged).
A "yes" counts only when its quote is in ONE message of `quote_speaker` inside the window (v4's quote check on the
whole span is kept first). Wrong speaker = quote_failed = unresolved.

Hook calls this module adds to v4: none in questions.py. One in fact_eval.py: HelperScope(override=...) so the scope can
replace `ask_first_yes` (v4's, global) with the v5 one.

Event (rt.events, ctx.note, hook.push_event): {"v5": "ask", qid, fact, part, branch, calls: [{call, wording, window,
status, key, quote_ok}], on_unclear (mode), allowed (bool), result}. branch is one of: yes, no, no_wide_retry,
unresolved_retry, standin, empty_window (no message: answer no, no call). Every on_unclear allow also gets {"v5": "unclear_allowed", ...}.
"""
from __future__ import annotations

import contextlib
import contextvars
import json
import threading
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tracker.extract import stage2_facts as SF
from tracker.extract import window as W
from tracker.facts import fact_eval as F
from tracker.questions import questions as Q

WINDOW_HELPER = SF.WINDOW_HELPER
ASK_HELPER = SF.ASK_HELPER
SPEAKERS = {"user": ("user",), "agent": ("agent",), "either": ("user", "agent")}


# --------------------------------------------------------------------------------------------------- the window

class Win(list):
    """The primary window as texts (each starts with its speaker). Extra: roles (parallel list), wide / wide_roles
    (the wide window or None), fallback, keys."""
    roles: List[str]
    wide: Optional[List[str]]
    wide_roles: List[str]
    fallback: bool
    keys: List[str]


def _texts(entries: Sequence[Any]) -> Tuple[List[str], List[str]]:
    return [f"{e.role}: {e.text}" for e in entries], [e.role for e in entries]


def _pending(ctx: Any, view: Any) -> Dict[str, Any]:
    tool = getattr(view, "pending_tool", None) or Q._pending_tool(ctx)
    args = ctx.args if isinstance(ctx.args, dict) and ctx.args else dict(getattr(view, "pending_args", None) or {})
    return {"tool": tool, "args": args}


def make_window(o: Any):
    """v5_window(ctx, qid): [(Win,)] (one candidate), or [] when there is no message."""
    def v5_window(ctx: Any, qid: str) -> list:
        view = ctx.maybe_view()
        if view is None:
            raise F.MissingInput(f"{ctx.fact}: v5_window needs the message view (view=...)")
        r = W.pick_window(view, None, _pending(ctx, view), o)
        if not r.primary:
            return []
        w = Win(_texts(r.primary)[0])
        w.roles = _texts(r.primary)[1]
        w.wide, w.wide_roles = (None, [])
        if r.retry:
            w.wide, w.wide_roles = _texts(r.retry)
        w.fallback, w.keys = r.fallback_used, list(r.keys)
        return [(w,)]
    return v5_window


# --------------------------------------------------------------------------------------------------- call text

def _fmt(v: Any) -> str:
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)


def render_call(tool: Optional[str], args: Dict[str, Any], key_paths: Sequence[dict] = (),
                kind: Optional[str] = None) -> str:
    """The pending action as text for the question's `call` input: the action name and only the key arguments
    (the question names 1-2 of them). Respond: the reply text. The text is not part of the conversation window,
    so it cannot be quoted."""
    args = args or {}
    head = "The change being checked (not part of the conversation, not quotable)"
    if kind == "respond" or tool == "respond":
        return f"{head}: reply to the user\nReply text:\n{args.get('text', args.get('content', ''))}"
    lines = [f"{head}: {tool}"]
    own = [k for k in key_paths if k.get("tool") in (tool, None)]
    if own:
        lines.append("Key arguments:")
        for k in own:
            vals = W._values(args, k["path"])
            lines.append(f"  {k['path']}: " + (", ".join(_fmt(v) for v in vals) if vals else "(not given)"))
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------------- the runtime

class Runtime:
    def __init__(self, o: Any, doc: dict, facts_doc: Optional[dict] = None):
        self.o, self.doc, self.facts_doc = o, doc, facts_doc
        self.events: List[dict] = []
        self._lock = threading.Lock()

    # -- helpers
    def _kind(self, tool: Optional[str]) -> Optional[str]:
        for t in getattr(self.o, "tools", []):
            if tool in (t.name, getattr(t, "original", None)):
                return getattr(t, "kind", None)
        return None

    def _allow_value(self, ctx: Any, q: dict) -> Optional[bool]:
        """The allow value stored per question site by stage2_facts (it knows the polarity under `not`). None when
        there is none: the question blocks."""
        v = (q.get("allow") or {}).get(ctx.fact)
        return v if isinstance(v, bool) else None

    def _log(self, ctx: Any, hook: Any, ev: dict) -> None:
        with self._lock:
            self.events.append(ev)
        Q._event(ctx, hook, ev)

    # -- one call
    def _call(self, ctx: Any, hook: Any, qid: str, q: dict, win: Win, which: str, wording: int,
              call_text: str) -> Tuple[str, dict]:
        texts, roles = (win, win.roles) if which == "primary" else (win.wide, win.wide_roles)
        inputs = {"span": list(texts), "call": call_text}
        if wording == 1 or getattr(hook, "standin", False):
            rec = hook.ask(qid, inputs, fact=ctx.fact, part=ctx.part_id)
        else:
            rec = hook.ask(qid, inputs, fact=ctx.fact, part=ctx.part_id, wording=wording)
        st = rec.get("status")
        quote_ok = None
        if st == "yes" and getattr(hook, "standin", False):
            pass        # stand-in answers carry no quote by design; real answers still need a real quote
        elif st == "yes":
            want = SPEAKERS.get(q.get("quote_speaker") or "either", SPEAKERS["either"])
            mine = [t for t, r in zip(texts, roles) if r in want]
            quote_ok = Q.quote_in(rec.get("quote"), mine)
            if not quote_ok:
                st = "quote_failed"
        return st, {"wording": wording, "window": which, "status": st, "key": (rec.get("key") or "")[:16],
                    "quote": rec.get("quote"), "quote_ok": quote_ok}

    # -- one window candidate
    def run(self, ctx: Any, qid: str, win: Win) -> Tuple[str, dict]:
        """('yes' | 'no' | 'unresolved', event). At most 2 hook calls."""
        hook = ctx.answers()
        q = Q.question(qid, self.doc)
        pend = _pending(ctx, ctx.maybe_view()) if ctx.maybe_view() is not None else \
            {"tool": Q._pending_tool(ctx), "args": ctx.args or {}}
        call_text = render_call(pend["tool"], pend["args"], q.get("key_arg_paths") or [], self._kind(pend["tool"]))
        wide = getattr(win, "wide", None)
        calls: List[dict] = []
        st1, c1 = self._call(ctx, hook, qid, q, win, "primary", 1, call_text)
        calls.append(dict(c1, call=1))
        branch, final = "yes" if st1 == "yes" else "no", st1
        if st1 in ("yes", "no") and not (st1 == "no" and wide):
            pass
        elif getattr(hook, "standin", False):
            branch = "standin"
        else:
            if st1 == "no":
                branch, wording, which = "no_wide_retry", 1, "wide"
            else:
                branch, wording, which = "unresolved_retry", 2, "wide" if wide else "primary"
            final, c2 = self._call(ctx, hook, qid, q, win, which, wording, call_text)
            calls.append(dict(c2, call=2))
            Q._bump(hook, "reasks", qid)
        result = final if final in ("yes", "no") else "unresolved"
        ev = {"v5": "ask", "qid": qid, "fact": ctx.fact, "part": ctx.part_id, "branch": branch, "calls": calls,
              "on_unclear": q.get("on_unclear", "block"), "allowed": False, "result": result}
        return result, ev

    def ask_first_yes(self, ctx: Any, qid: str, candidates: Any, focus: Optional[str] = None,
                      items: Optional[str] = None, also: Optional[str] = None, limit: Optional[int] = None) -> bool:
        """The v5 ask_first_yes(qid, candidates, ...): same shape as v4's; focus / items / also are not used."""
        if also is not None or items is not None or focus is not None:
            raise ValueError("v5 ask_first_yes takes no focus / items / also")
        hook = ctx.answers()
        cands = list(candidates or [])
        if limit is not None:
            cands = cands[:limit]
        found, unresolved, evs = False, None, []
        for c in cands:
            win = c[0] if isinstance(c, (list, tuple)) and len(c) == 1 and isinstance(c[0], list) else c
            if not isinstance(win, Win):
                raise TypeError("v5 ask_first_yes: candidates must come from v5_window")
            res, ev = self.run(ctx, qid, win)
            evs.append(ev)
            if res == "yes":
                found = True
                break
            if res == "unresolved":
                unresolved = unresolved or f"{qid}: unresolved after the retry"
        q = Q.question(qid, self.doc)
        mode = q.get("on_unclear", "block")
        if not cands:
            # no message after the floor: the user said nothing, so the answer is "no" (logged)
            self._log(ctx, hook, {"v5": "ask", "qid": qid, "fact": ctx.fact, "part": ctx.part_id,
                                  "branch": "empty_window", "calls": [], "on_unclear": mode, "allowed": False,
                                  "result": "no"})
            return False
        if found or unresolved is None:
            for ev in evs:
                self._log(ctx, hook, ev)
            return found
        value = self._allow_value(ctx, q) if mode == "allow" else None
        for ev in evs:
            if ev["result"] == "unresolved":
                ev["allowed"] = value is not None
        for ev in evs:
            self._log(ctx, hook, ev)
        if value is None:
            Q._bump(hook, "blocking", qid)
            raise F.UseBlockingValue(unresolved, kind="unclear")
        Q._bump(hook, "unclear_allowed", qid)
        self._log(ctx, hook, {"v5": "unclear_allowed", "qid": qid, "fact": ctx.fact, "part": ctx.part_id,
                              "value": value, "detail": unresolved})
        return value


# --------------------------------------------------------------------------------------------------- the entry point

_RT: contextvars.ContextVar = contextvars.ContextVar("runtime_v5_current", default=None)
_SCOPES: Dict[int, Tuple[Any, F.HelperScope]] = {}     # id(o) -> (o, scope); o is kept so the id stays valid
_SCOPES_LOCK = threading.Lock()
_SCOPES_MAX = 16


def _ask_current(ctx: Any, qid: str, candidates: Any, focus: Optional[str] = None, items: Optional[str] = None,
                 also: Optional[str] = None, limit: Optional[int] = None) -> bool:
    rt = _RT.get()
    if rt is None:
        raise F.UseBlockingValue("v5 ask_first_yes used outside bind_v5", kind="unclear")
    return rt.ask_first_yes(ctx, qid, candidates, focus, items, also, limit)


def _scope_for(o: Any) -> "F.HelperScope":
    """ONE helper scope per O, reused by every bind_v5 call: the scope key is part of the compile cache key, so a
    new scope per call would compile again and grow the cache. The scope reaches the current Runtime through a
    context variable, so threads keep their own runtime."""
    with _SCOPES_LOCK:
        hit = _SCOPES.get(id(o))
        if hit is not None and hit[0] is o:
            return hit[1]
        base = SF.scope_for(o, make_window(o))
        ask = F.Helper(ASK_HELPER, _ask_current, 2, 2, ("focus", "items", "also", "limit"), "question",
                       "v5: first yes among window candidates, one merged retry (runtime_v5)")
        scope = F.HelperScope({**base.helpers, ASK_HELPER: ask}, override=(ASK_HELPER,))
        if len(_SCOPES) >= _SCOPES_MAX:
            _SCOPES.pop(next(iter(_SCOPES)))
        _SCOPES[id(o)] = (o, scope)
        return scope


@contextlib.contextmanager
def bind_v5(o: Any, questions_doc: dict, facts_doc: Optional[dict] = None):
    """with bind_v5(o, questions_doc, facts_doc) as rt: evaluate facts of the v5 files. ONE merged scope (O's helpers,
    v5_window, v5 ask_first_yes). facts_doc is kept for callers but no longer used: the allow value is stored in
    each question entry (`allow`: fact -> value); without a stored value an 'allow' question blocks. Yields the Runtime (rt.events)."""
    F.register_all()
    rt = Runtime(o, Q.normalize_doc(questions_doc), facts_doc)
    scope = _scope_for(o)
    token = _RT.set(rt)
    try:
        with F.scoped(scope):
            yield rt
    finally:
        _RT.reset(token)
