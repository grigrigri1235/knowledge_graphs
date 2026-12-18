"""Window rule of v5: which chat messages a non-code yes/no question reads before a pending write call.

Spec: v5_architechture/rule_building/council_window/agreed2.md (with the USER DECISION at its end) and plan.md.
Pure code. No LLM, no network. Generic: the write-tool facts come from the ontology O (tool.effect, target_arg,
args' refers_to / owner), never from a domain name.

    from tracker.extract import window as W
    r = W.pick_window(history, None, {"tool": "cancel_booking", "args": {"booking_id": "BK7731"}}, o)
    r.primary      messages (Entry objects of the message view: role, text, ref, hist_index) from the start to now
    r.retry        the same from the EARLIEST mention, or None (no earlier mention, or the same window)
    r.fallback_used  True when nothing was mentioned: primary = last agent message + last 2 user turns, retry None
    r.keys         the key values searched for (after the short / common token filter)
    r.floor_index  entry ref (message-view ref) of the floor write, or None

Input. `messages` is the executed chat history in the saved format (chat messages: system / user / assistant with
or without tool_calls / tool), the same list tracker.view.message_view.build_view takes. A MessageView is also
accepted. Tool calls and outputs are removed from the windows; the floor is found among them. `events` is optional:
None = executed calls are read from the tool entries of the view; or a list of dicts {tool, args, ok, ref} (ref =
entry ref of the call's output) for a caller that has its own events. The pending call is {"tool", "args"}.

Every agent step is checked, so the pending call may be any action (`tool.kind`): write (the case below), read, or
respond. Events carry the real tool name; a tool is found by `name` or `original`.
  read     keys = every arg that holds a type id (refers_to), as updates do. Floor = last executed WRITE (kind write)
           whose id args hold one of those ids: reads change nothing, so they never set a floor.
  respond  no id arg. Keys = ids of known types (the id args of executed calls) that occur in the pending reply text
           (args["text"]), whole-token, same shape rule. Floor as for reads. No key -> fallback window. The reply text
           is not part of the window: P9 gives it to the question as the action.

Steps (1-7 as in agreed2.md):
  unknown a write tool with effect None (or any effect but create / update): floor as for create (last executed ok
          call of the same tool, any arguments); keys = every non-list arg with refers_to, owner args included; no
          target item. Over-blocks only (council_effect/agreed.md Q2, FU11).
  floor   update: last executed (ok) call of the SAME TOOL whose own target arg holds the same id; create: last
          executed (ok) call of the same tool. A failed call never sets it. Only kind == write counts.
  span    last SPAN (8) user/agent messages after the floor.
  keys    update: the target id value(s). create: values of the other args with refers_to, owner arg skipped.
          A key counts only if it passes `usable_key`.
  primary start = LATEST mention in the span (a user message naming the id, or an agent one with a user message
          after it), padded one message back.
  retry   start = EARLIEST such mention, padded one back; only when it differs from primary.
  fallback  no mention -> last agent message + last 2 user turns.
  Agent messages after the last user message never set a start; a user message that names the id always does.

Matching = exact whole token, case-insensitive: the key is not glued to a letter, digit or "_" on either side
("#" or "-" or punctuation before / after is fine). No value matching, no fuzzy matching.

Common-token filter (`usable_key`, no network). A key is ignored when
  - it is shorter than MIN_KEY_LEN (4), or
  - it looks like a plain word: letters only (no digit, "_" or "-") and not all upper case (so "refund",
    "Premium" are words, "ABCDEF" is a code, "BK7731" and "mia_li_3468" are ids), or
  - a word list exists on disk (/usr/share/dict/words, .../american-english, ...) and holds it (any case).
The disk list only adds to the shape rule; with no list the shape rule alone decides. Digit or underscore tokens
are never treated as words.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

from tracker.view import message_view as MV

SPAN = 8
MIN_KEY_LEN = 4
FALLBACK_USER_TURNS = 2
WORDLIST_PATHS = ("/usr/share/dict/words", "/usr/share/dict/american-english", "/usr/share/dict/british-english")

_WORDS: Optional[Set[str]] = None


def _wordlist() -> Set[str]:
    global _WORDS
    if _WORDS is None:
        words: Set[str] = set()
        for p in WORDLIST_PATHS:
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8", errors="ignore") as f:
                        words.update(w.strip().lower() for w in f if w.strip())
                except OSError:
                    pass
                break
        _WORDS = words
    return _WORDS


def usable_key(token: str) -> bool:
    """True when the token may set a window start (see the module text)."""
    t = str(token).strip().lstrip("#")
    if len(t) < MIN_KEY_LEN:
        return False
    if t.isalpha() and not t.isupper():          # looks like a word: letters only, not a code in capitals
        return False
    if t.isalpha() and t.lower() in _wordlist():
        return False
    return True


@dataclass
class WindowResult:
    primary: List[Any]                 # message-view entries, oldest first, from the start to now
    retry: Optional[List[Any]]         # window from the earliest mention, or None
    fallback_used: bool
    keys: List[str]
    floor_index: Optional[int]         # message-view ref of the floor write's output entry, or None
    # extra, for logs and tests
    primary_start: Optional[int] = None   # ref of the first message of the primary window
    retry_start: Optional[int] = None

    def texts(self, which: str = "primary") -> List[str]:
        w = self.primary if which == "primary" else (self.retry or [])
        return [m.text for m in w]


# ----------------------------------------------------------------------------------------------- arg helpers

def _values(obj: Any, path: str) -> List[Any]:
    """Values at a dotted path; "[]" = each element of a list or map."""
    cur = [obj]
    for part in path.split("."):
        each = part.endswith("[]")
        name = part[:-2] if each else part
        nxt: List[Any] = []
        for c in cur:
            if name:
                c = c.get(name) if isinstance(c, dict) else None
            if c is None:
                continue
            if each:
                nxt.extend(c.values() if isinstance(c, dict) else (c if isinstance(c, (list, tuple)) else [c]))
            else:
                nxt.append(c)
        cur = nxt
    return cur


def _scalars(vals: Iterable[Any]) -> List[str]:
    out: List[str] = []
    for v in vals:
        if isinstance(v, (list, tuple)):
            out.extend(_scalars(v))
        elif isinstance(v, (str, int)) and not isinstance(v, bool) and str(v).strip():
            out.append(str(v).strip())
    return out


def _tool(o: Any, name: Optional[str]) -> Any:
    """The O tool called `name`: logged events carry the real tool name, so match `original` too."""
    for t in o.tools:
        if t.name == name:
            return t
    for t in o.tools:
        if getattr(t, "original", None) and t.original == name:
            return t
    return None


def _is_write(t: Any) -> bool:
    return t is not None and getattr(t, "kind", None) == "write"


def _ref_values(tool: Any, args: Dict[str, Any]) -> List[str]:
    """Values of every arg that holds the id of a type (refers_to), owner args included."""
    out: List[str] = []
    if tool is not None:
        for a in tool.args:
            if a.refers_to:
                out.extend(_scalars(_values(args or {}, a.path)))
    return out


def _reply_text(args: Dict[str, Any]) -> str:
    v = (args or {}).get("text", (args or {}).get("content"))
    return v if isinstance(v, str) else ""


def _target_values(tool: Any, args: Dict[str, Any]) -> List[str]:
    if tool is None or tool.effect != "update" or not tool.target_arg:
        return []
    return _scalars(_values(args or {}, tool.target_arg))


def _create_keys(tool: Any, args: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for a in tool.args:
        if a.refers_to and not a.owner:
            out.extend(_scalars(_values(args or {}, a.path)))
    return out


def _unknown_keys(tool: Any, args: Dict[str, Any]) -> List[str]:
    """Write tool with unknown effect: every non-list arg that holds an id (refers_to), owner args included."""
    out: List[str] = []
    for a in tool.args:
        if a.refers_to and "[]" not in a.path:
            out.extend(_scalars(_values(args or {}, a.path)))
    return out


def _key_pattern(key: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(key.lstrip("#")) + r"(?![A-Za-z0-9_])", re.I)


def _norm_id(v: Any) -> str:
    """Same id rule as _key_pattern (strip a leading '#', ignore case): used for the floor comparison.
    Case-folding fails closed: a floor found for a case-variant id drops stale approvals."""
    return str(v).strip().lstrip("#").casefold()


# ----------------------------------------------------------------------------------------------- the rule

def pick_window(messages: Any, events: Optional[Sequence[dict]], pending_call: Dict[str, Any], o: Any,
                span: int = SPAN) -> WindowResult:
    view = messages if isinstance(messages, MV.MessageView) else MV.build_view(messages, pending=pending_call)
    entries = view.entries
    tool = _tool(o, pending_call.get("tool"))
    args = pending_call.get("args") or {}
    kind = getattr(tool, "kind", None)
    effect = getattr(tool, "effect", None)

    if events is None:
        events = [{"tool": e.tool, "args": e.args, "ok": e.ok, "ref": e.ref} for e in entries if e.role == "tool"]

    # 3a. keys (before the floor: read and respond floors depend on them)
    #   write update  : the target id.   write create : the new row's other foreign keys (owner skipped).
    #   read          : every arg that holds the id of a type (as updates do). Floor = last executed WRITE on that id.
    #   respond       : no id arg; keys = ids of known types (id args of executed calls) found in the reply text.
    #                   The reply text itself is not part of the window (P9 passes it as the "action").
    if effect == "update" and kind == "write":
        raw = _target_values(tool, args)
    elif effect == "create" and kind == "write":
        raw = _create_keys(tool, args)
    elif kind == "write" and tool is not None:       # effect unknown (None or not create/update): fail closed
        raw = _unknown_keys(tool, args)
    elif kind == "read":
        raw = _ref_values(tool, args)
    elif kind == "respond":
        reply = _reply_text(args)
        known: List[str] = []
        for ev in events:
            for v in _ref_values(_tool(o, ev["tool"]), ev.get("args") or {}):
                if v not in known:
                    known.append(v)
        raw = [v for v in known if usable_key(v) and _key_pattern(v).search(reply)]
    else:
        raw = []
    keys: List[str] = []
    for k in raw:
        if usable_key(k) and k not in keys:
            keys.append(k)
    pats = [_key_pattern(k) for k in keys]

    # 1. floor: only executed WRITES move it (kind == write), reads change nothing
    floor: Optional[int] = None
    if tool is not None and kind == "write" and effect != "update":     # create, or unknown effect (FU11)
        for ev in events:
            t = _tool(o, ev["tool"])
            if t is tool and ev.get("ok"):
                floor = ev["ref"] if floor is None else max(floor, ev["ref"])
    elif tool is not None and (kind == "write" and effect == "update" or kind in ("read", "respond")):
        if kind == "write":
            want = {_norm_id(v) for v in _target_values(tool, args)}
        else:
            want = {_norm_id(v) for v in (keys if kind == "respond" else raw)}
        for ev in events:
            t = _tool(o, ev["tool"])
            if not _is_write(t) or not ev.get("ok"):
                continue
            if kind == "write" and t is not tool:        # write: same tool only (agreed3)
                continue
            have = {_norm_id(v) for v in (_target_values(t, ev.get("args") or {}) if kind == "write"
                                          else _ref_values(t, ev.get("args") or {}))}
            if want & have:
                floor = ev["ref"] if floor is None else max(floor, ev["ref"])

    # 2. span: user/agent messages after the floor, last `span` of them
    chat = [e for e in entries if e.role in ("user", "agent") and (floor is None or e.ref > floor)]
    in_span = chat[-span:]

    # mentions: a user message naming the id counts by itself; an agent message needs a user message after it
    last_user_pos = max((i for i, e in enumerate(in_span) if e.role == "user"), default=-1)
    mentions = [i for i, e in enumerate(in_span)
                if (i < last_user_pos or e.role == "user") and any(p.search(e.text) for p in pats)]

    def window_from(pos: int) -> List[Any]:
        start = in_span[pos].ref
        prev = [e for e in chat if e.ref < start]
        if prev:
            start = prev[-1].ref                       # padded one message back (never before the floor)
        return [e for e in chat if e.ref >= start]

    if not mentions:
        users = [e for e in chat if e.role == "user"][-FALLBACK_USER_TURNS:]
        agents = [e for e in chat if e.role == "agent"][-1:]
        win = sorted(users + agents, key=lambda e: e.ref)
        return WindowResult(win, None, True, keys, floor, win[0].ref if win else None, None)

    primary = window_from(mentions[-1])
    retry = window_from(mentions[0])
    if [e.ref for e in retry] == [e.ref for e in primary]:
        retry = None
    return WindowResult(primary, retry, False, keys, floor, primary[0].ref, retry[0].ref if retry else None)
