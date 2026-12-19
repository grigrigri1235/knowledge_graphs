"""The six-step window rule."""
from __future__ import annotations

from collections.abc import Collection, Mapping
import os
import re
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from v5.conversation import Conversation, Step
    from v5.ontology import O

SPAN = 8
MIN_KEY_LEN = 4
FALLBACK_USER_TURNS = 2
WIDE_CHARS = 12000


@dataclass(frozen=True)
class Pending:
    action: str
    args: Mapping[str, Any]
    reply_text: str | None


@dataclass(frozen=True)
class Msg:
    speaker: Literal["user", "agent"]
    text: str
    pos: int


@dataclass(frozen=True)
class Window:
    msgs: tuple[Msg, ...]
    start: int | None


@dataclass(frozen=True)
class Windows:
    first: Window
    retry: Window | None
    kind: Literal["mention", "fallback", "empty"]
    floor: int | None
    match_ids: tuple[str, ...]
    pool: tuple[Msg, ...] = ()
    wide: str | None = None


class WindowError(Exception): ...


_WORD_FILES = ("/usr/share/dict/words", "/usr/share/dict/american-english",
               "/usr/share/dict/british-english")
_system_words: frozenset[str] | None = None
_system_loaded = False


def _load_system_words() -> frozenset[str] | None:
    global _system_words, _system_loaded
    if _system_loaded:
        return _system_words
    for path in _WORD_FILES:
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                _system_words = frozenset(w.strip().lower() for w in f if w.strip())
            _system_loaded = True
            break
        except OSError:
            continue
    return _system_words


def key_ok(id_: str, words: Collection[str] | None) -> bool:
    """True when `id_` survives the key filter (length, letters-only, word list)."""
    if len(id_) < MIN_KEY_LEN:
        return False
    special = any(c.isdigit() or c in "_-" for c in id_)
    if not special and not id_.isupper():
        return False
    wl = _load_system_words() if words is None else words
    if wl is not None and id_.lower() in wl:
        return False
    return True


def has_id(text: str, id_: str) -> bool:
    """True when `id_` is a whole token in `text`, case ignored."""
    if not id_ or not isinstance(text, str):
        return False
    for m in re.finditer("(?=" + re.escape(id_) + ")", text, re.IGNORECASE):
        before = text[m.start() - 1] if m.start() > 0 else ""
        end = m.start() + len(id_)
        after = text[end] if end < len(text) else ""
        if not _word_char(before) and not _word_char(after):
            return True
    return False


def _word_char(c: str) -> bool:
    return bool(c) and (c.isalpha() or c.isdigit() or c == "_")


def _text(v: Any) -> str | None:
    """B8: usable raw value as text, else None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str) and v != "":
        return v
    return None


def _get(args: Mapping[str, Any] | None, path: str) -> Any:
    if not isinstance(args, Mapping):
        return None
    if path in args:
        return args[path]
    cur: Any = args
    for part in path.split("."):
        if isinstance(cur, Mapping) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _values(v: Any, expand: bool) -> list[Any]:
    if isinstance(v, (list, tuple)):
        return list(v) if expand else []
    return [v]


def _dedup(ids: list[str]) -> tuple[str, ...]:
    out: list[str] = []
    for i in ids:
        if i not in out:
            out.append(i)
    return tuple(out)


def _call_values(call: Any, tool: Any) -> list[str]:
    """Texts of the type-referring arg values of an executed call (list expanded)."""
    args = call.args if isinstance(call.args, Mapping) else {}
    out: list[str] = []
    if tool is None:
        paths = list(args)
    else:
        paths = [a.path for a in tool.args if a.refers_to]
    for p in paths:
        for v in _values(_get(args, p), True):
            t = _text(v)
            if t is not None:
                out.append(t)
    return out


def _match_ids(kind: str, tool: Any, pending: Pending, prior: list[Any], o: Any,
               words: Collection[str] | None) -> tuple[str, ...]:
    raw: list[Any] = []
    if kind == "update":
        if tool.target_arg:
            raw = [_get(pending.args, tool.target_arg)]
    elif kind in ("create", "unknown"):
        for a in tool.args:
            if not a.refers_to:
                continue
            if kind == "create" and (a.owner or a.path == tool.target_arg):
                continue
            raw.extend(_values(_get(pending.args, a.path), False))
    elif kind == "read":
        for a in tool.args:
            if a.refers_to:
                raw.extend(_values(_get(pending.args, a.path), True))
    elif kind == "reply":
        text = pending.reply_text
        if not isinstance(text, str) or not text:
            return ()
        known: list[str] = []
        for c in prior:
            t = o.tool_by_real(c.name)
            if t is None:
                continue
            known.extend(_call_values(c, t))
        raw = [k for k in known if key_ok(k, words) and has_id(text, k)]
    ids = [t for t in (_text(v) for v in raw) if t is not None and key_ok(t, words)]
    return _dedup(ids)


def _is_write(call: Any, o: Any) -> bool:
    t = o.tool_by_real(call.name)
    return t is None or bool(t.writes)


def _floor(kind: str, tool: Any, pending: Pending, prior: list[Any], o: Any,
           ids: tuple[str, ...]) -> int | None:
    done = [c for c in prior if c.done]
    if kind in ("update", "create", "unknown"):
        same = [c for c in done
                if (t := o.tool_by_real(c.name)) is not None and t.name == tool.name]
        if kind == "update" and tool.target_arg:
            want = _text(_get(pending.args, tool.target_arg))
            if want is not None:
                same = [c for c in same
                        if _text(_get(c.args, tool.target_arg)) in (None, want)]
        return same[-1].index if same else None
    if not ids:
        return None
    for c in reversed(done):
        if not _is_write(c, o):
            continue
        if any(v in ids for v in _call_values(c, o.tool_by_real(c.name))):
            return c.index
    return None


def _window(tl: list[Msg], idx: int, floor: int | None) -> Window:
    lo = idx
    if idx > 0 and (floor is None or tl[idx - 1].pos > floor):
        lo = idx - 1
    return Window(tuple(tl[lo:]), tl[lo].pos)


def _extend(win: Window, pool: tuple[Msg, ...], agent_only: bool) -> Window:
    """Add pool messages (newest first, within WIDE_CHARS) to `win`; base messages are kept and not counted."""
    have = {m.pos for m in win.msgs}
    added: list[Msg] = []
    total = 0
    for m in reversed(pool):
        if m.pos in have or (agent_only and m.speaker != "agent"):
            continue
        if total + len(m.text) > WIDE_CHARS:
            break
        total += len(m.text)
        added.append(m)
    if not added:
        return win
    msgs = sorted([*win.msgs, *added], key=lambda m: m.pos)
    return Window(tuple(msgs), msgs[0].pos)


def widen(ws: Windows, quote_from: str) -> Windows:
    """W1: for agent-quoted questions add earlier agent messages to both windows. Others unchanged."""
    if quote_from != "agent" or not ws.pool or ws.wide is not None:
        return ws
    first = _extend(ws.first, ws.pool, True)
    retry = _extend(ws.retry, ws.pool, True) if ws.retry is not None else None
    return replace(ws, first=first, retry=retry, wide="agent")


def windows(conv: Conversation, step: Step, pending: Pending, o: O, *,
            words: Collection[str] | None = None) -> Windows:
    """Window(s) for the pending `step` (a conversation `Step`). `words` replaces the system word list (tests)."""
    tool = o.tool(pending.action)
    if tool is None:
        raise WindowError(f"pending tool {pending.action!r} is not in O")
    if tool.kind == "respond":
        kind = "reply"
    elif tool.kind == "read":
        kind = "read"
    elif tool.effect == "update":
        kind = "update"
    elif tool.effect == "create":
        kind = "create"
    else:
        kind = "unknown"
    prior = list(conv.executed_before(step))
    ids = _match_ids(kind, tool, pending, prior, o, words)
    floor = _floor(kind, tool, pending, prior, o, ids)
    tl = [Msg(t.role, t.text, t.index) for t in conv.talk_before(step.index)
          if t.role in ("user", "agent")]
    after = [m for m in tl if floor is None or m.pos > floor]
    span = after[-SPAN:]
    counted: list[int] = []  # indexes into tl
    if ids:
        users_after = [any(n.speaker == "user" for n in span[k + 1:]) for k in range(len(span))]
        pos_to_idx = {m.pos: k for k, m in enumerate(tl)}
        for k, m in enumerate(span):
            if not any(has_id(m.text, i) for i in ids):
                continue
            if m.speaker == "user" or users_after[k]:
                counted.append(pos_to_idx[m.pos])
    if counted:
        first = _window(tl, counted[-1], floor)
        retry = _window(tl, counted[0], floor)
        if retry.start == first.start:
            retry = None
        return Windows(first, retry, "mention", floor, ids, tuple(after) if kind != "reply" else ())
    msgs: list[Msg] = []
    last_agent = next((m for m in reversed(after) if m.speaker == "agent"), None)
    users = [m for m in after if m.speaker == "user"][-FALLBACK_USER_TURNS:]
    if last_agent is not None:
        msgs.append(last_agent)
    msgs.extend(users)
    msgs.sort(key=lambda m: m.pos)
    pool = tuple(after) if kind != "reply" else ()
    if not msgs:
        return Windows(Window((), None), None, "empty", floor, ids, pool)
    first = Window(tuple(msgs), msgs[0].pos)
    record_free = (kind in ("unknown", "create", "update") and tool.writes
                   and not any(a.refers_to for a in tool.args))
    if record_free and pool:
        return Windows(_extend(first, pool, False), None, "fallback", floor, ids, pool, "chat")
    return Windows(first, None, "fallback", floor, ids, pool)
