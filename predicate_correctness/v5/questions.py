"""Run-time question flow: 2-call table, quote check, on_unclear, empty window, set answers, cache."""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from v5.backends import AnswerPending, StaleAnswer
from v5.paid_gate import PaidCallRefused

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.window import Pending, Window, Windows

Answer = Literal["yes", "no", "unclear"]
QOutcome = Literal["yes", "no", "unclear_allow", "unclear_block", "error"]

SYSTEM_PROMPT: str = (
    "You check one yes/no question about a conversation between a user and an agent.\n"
    "Use only the conversation shown. Do not use outside knowledge.\n"
    'Answer with one JSON object and nothing else: {"answer": "yes"|"no"|"unclear", "quote": "...", "missing": "..."}.\n'
    '"yes" needs a quote: copy words exactly from ONE message, from the speaker the question names. No quote means no yes.\n'
    '"no" means the conversation clearly says the opposite, or clearly lacks it.\n'
    '"unclear" means the conversation does not settle it. Put what is missing in "missing".\n'
    "The action line names the step that is about to happen. It is not part of the conversation. "
    "Do not treat its values as something the user said."
)


class QuestionEntryError(ValueError): ...


@dataclass(frozen=True)
class CallLog:
    wording: Literal[1, 2]
    window: Literal["first", "retry"]
    key: str
    cached: bool
    status: Literal["yes", "no", "unclear", "quote_failed", "invalid"]
    quote: str | None


@dataclass(frozen=True)
class QResult:
    qid: str
    outcome: QOutcome
    answer: Answer | None
    branch: Literal["set_answer", "empty_window", "yes_first", "no_first", "retry", "second", "error"]
    calls: tuple[CallLog, ...]
    quote: str | None
    window_kind: str
    detail: str
    window_type: str = "generic_v5"


_REQUIRED = ("id", "question", "quote_from", "key_args", "facts")
_QUOTE_FROM_TEXT = {"user": "user", "agent": "agent", "either": "user or agent"}
_CURLY = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def _has_reply(pending: Pending) -> bool:
    return pending.action == "respond" and bool(pending.reply_text)


def _check_entry(entry: Mapping) -> None:
    for k in _REQUIRED:
        if k not in entry:
            raise QuestionEntryError(f"entry lacks required key {k!r}")
    for k in ("id", "question", "quote_from"):
        if not isinstance(entry[k], str):
            raise QuestionEntryError(f"{k!r} must be a string")
    for k in ("key_args", "facts"):
        v = entry[k]
        if not isinstance(v, (list, tuple)) or not all(isinstance(x, str) for x in v):
            raise QuestionEntryError(f"{k!r} must be a list of strings")
    if len(entry["key_args"]) > 2:
        raise QuestionEntryError("key_args longer than 2")


def _on_unclear(entry: Mapping) -> tuple[str, str]:
    mode = entry.get("on_unclear")
    if not isinstance(mode, str) or mode not in ("block", "allow"):
        return "unclear_block", "bad on_unclear"
    if mode == "block":
        return "unclear_block", ""
    allow = entry.get("allow")
    if isinstance(allow, Mapping) and all(
            f in allow and isinstance(allow[f], bool) for f in entry["facts"]):
        return "unclear_allow", ""
    return "unclear_block", "no allow entry"


def render_request(entry: Mapping, pending: Pending, window: Window, wording: Literal[1, 2]) -> dict:
    """Build {"system": str, "user": str}; pure."""
    key_args = list(entry["key_args"])
    if len(key_args) > 2:
        raise QuestionEntryError("key_args longer than 2")
    if wording == 2:
        text = entry.get("second")
        if not text:
            raise QuestionEntryError("empty second")
    else:
        text = entry["question"]
    qf = entry["quote_from"]
    action = pending.action
    for name in ([] if action == "respond" else key_args):
        if name in pending.args:
            v = pending.args[name]
            sv = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        else:
            sv = "<missing>"
        action += f" {name}={sv}"
    lines = [f"Question: {text}", f"Quote from: {_QUOTE_FROM_TEXT.get(qf, qf)}", f"Action: {action}"]
    if _has_reply(pending):
        lines += ["pending reply:", pending.reply_text]
    lines.append("Conversation:")
    lines += [f"{m.speaker}: {m.text}" for m in window.msgs]
    return {"system": SYSTEM_PROMPT, "user": "\n".join(lines)}


def request_key(entry: Mapping, wording: Literal[1, 2], request: dict) -> str:
    """sha256 hex of JSON [qid, wording, system, user]; the cache key and the Backend key."""
    s = json.dumps([entry["id"], wording, request["system"], request["user"]],
                   ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _no_dupes(pairs: list) -> dict:
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate key")
    return d


def parse_answer(raw: str) -> tuple[Answer, str, str] | None:
    """Strict parse of the model reply to (answer, quote, missing); None = invalid."""
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if len(s) >= 6 and s.startswith("```") and s.endswith("```"):
        s = s[3:-3]
        if s.startswith("json") and s[4:5].isspace():
            s = s[4:]
        s = s.strip()
    try:
        obj = json.loads(s, object_pairs_hook=_no_dupes)
    except (ValueError, RecursionError):
        return None
    if not isinstance(obj, dict) or not set(obj) <= {"answer", "quote", "missing"}:
        return None
    ans = obj.get("answer")
    if not isinstance(ans, str) or ans not in ("yes", "no", "unclear"):
        return None
    quote = obj.get("quote", "")
    missing = obj.get("missing", "")
    if not isinstance(quote, str) or not isinstance(missing, str):
        return None
    return ans, quote, missing


def _norm(t: str) -> str:
    t = t.translate(_CURLY).replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", t.lower()).strip()


def _wordch(c: str) -> bool:
    return c.isalnum() or c == "_"


def _contains(text: str, quote: str) -> bool:
    start = text.find(quote)
    while start != -1:
        end = start + len(quote)
        ok_start = start == 0 or not (_wordch(text[start - 1]) and _wordch(text[start]))
        ok_end = end == len(text) or not (_wordch(text[end - 1]) and _wordch(text[end]))
        if ok_start and ok_end:
            return True
        start = text.find(quote, start + 1)
    return False


def quote_ok(quote: str, speaker: str, window: Window, pending: Pending) -> bool:
    """True when the quote passes the quote check for that speaker in that window."""
    if speaker not in ("user", "agent", "either"):
        return False
    q = _norm(quote)
    if not q:
        return False
    if q.rstrip(":").strip() in ("user", "agent"):
        return False
    texts = [m.text for m in window.msgs if speaker == "either" or m.speaker == speaker]
    if speaker != "user" and _has_reply(pending):
        texts.append(pending.reply_text)
    return any(_contains(_norm(t), q) for t in texts)



def ask(entry: Mapping, pending: Pending, windows: Windows, backend: Backend | None,
        *, set_answer: Answer | None = None, cache: MutableMapping[str, str] | None = None) -> QResult:
    """Answer one question item at one check: at most 2 calls, quote-checked, on_unclear applied."""
    if set_answer is not None and set_answer not in ("block", "allow"):
        raise QuestionEntryError(f"bad set_answer {set_answer!r}")
    _check_entry(entry)
    qid = entry["id"]
    from v5.window import widen
    windows = widen(windows, entry["quote_from"])
    kind = windows.kind
    wtype = {"chat": "wide_chat", "agent": "wide_agent"}.get(windows.wide, "generic_v5")

    def res(outcome, answer, branch, calls=(), quote=None, detail=""):
        return QResult(qid, outcome, answer, branch, tuple(calls), quote, kind, detail, wtype)

    if set_answer is not None:
        # B17 (G3-A1): block -> unclear_block, allow -> unclear_allow; no allow-entry condition
        outcome = "unclear_block" if set_answer == "block" else "unclear_allow"
        return res(outcome, None, "set_answer", detail="set answer")
    if backend is None:
        return res("error", None, "error", detail="no backend")
    if not windows.first.msgs and not _has_reply(pending):
        return res("no", "no", "empty_window")

    calls: list[CallLog] = []

    def call(wording: int, wname: str, window: Window):
        req = render_request(entry, pending, window, wording)
        key = request_key(entry, wording, req)
        if cache is not None and key in cache:
            raw, cached = cache[key], True
        else:
            raw, cached = backend.complete(key, req), False
            if cache is not None and isinstance(raw, str):
                cache[key] = raw
        parsed = parse_answer(raw)
        quote = None
        if parsed is None:
            status = "invalid"
        elif parsed[0] == "yes":
            if quote_ok(parsed[1], entry["quote_from"], window, pending):
                status, quote = "yes", parsed[1]
            else:
                status = "quote_failed"
        else:
            status = parsed[0]
        calls.append(CallLog(wording, wname, key, cached, status, quote))
        return status, quote

    def finish(answer, branch, quote=None):
        if answer == "unclear":
            outcome, detail = _on_unclear(entry)
            return res(outcome, "unclear", branch, calls, None, detail)
        return res(answer, answer, branch, calls, quote)

    try:
        s1, q1 = call(1, "first", windows.first)
        if s1 == "yes":
            return finish("yes", "yes_first", q1)
        retry = windows.retry
        if s1 == "no":
            if retry is None:
                return finish("no", "no_first")
            s2, q2 = call(1, "retry", retry)
            return finish("yes", "retry", q2) if s2 == "yes" else finish("no", "retry")
        if retry is None:
            s2, q2 = call(2, "first", windows.first)
        else:
            s2, q2 = call(2, "retry", retry)
        if s2 == "yes":
            return finish("yes", "second", q2)
        if s2 == "no":
            return finish("no", "second")
        return finish("unclear", "second")
    except (QuestionEntryError, PaidCallRefused, AnswerPending, StaleAnswer):
        raise
    except Exception as e:
        return res("error", None, "error", calls, None, str(e))
