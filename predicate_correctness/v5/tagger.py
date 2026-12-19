"""Tag intake (table, tagger, none), tagger prompt, strict answer parse. Contract: tagger.md."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.backends import Backend

TAGGER_SYSTEM: str = (
    "Tag each tool by what its call does.\n"
    "Answer with one JSON object {\"tools\": [...]}, one row per tool. "
    "Each row has exactly the five keys tool, tag, target_arg, target_type, reason. "
    "tag is one of read, update, create, unclear.\n"
    "Adding a record under a parent is `create`, even if the parent's id is an argument.\n"
    "Give target_type as the kind of row the call changes.\n"
    "A call that sends, notifies or pays outside the system is a change, not a read.\n"
)


@dataclass(frozen=True)
class Tag:
    tag: str | None  # tagger path: "read"|"update"|"create"|"unclear". Table path: text as given, or None
    target_arg: object
    target_type: object
    reason: object


@dataclass
class TagResult:
    source: str  # "table" | "tagger" | "none"
    tags: dict[str, Tag]  # key = REAL tool name
    log: list[str]
    request: dict | None = None  # tagger path only
    answer: str | None = None  # tagger path only


class TaggerError(ValueError):
    """Malformed tool_schemas only."""


_KEYS = frozenset({"tool", "tag", "target_arg", "target_type", "reason"})
_TAGS = ("read", "update", "create", "unclear")


class _Dup(Exception):
    def __init__(self, key: str):
        self.key = key


def _pairs(pairs: list) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise _Dup(k)
        out[k] = v
    return out


def _no_constant(name: str):
    raise ValueError(f"{name} is not JSON")


def _line(event: str, tool: str, detail: str) -> str:
    one = lambda x: str(x).replace("\r", " ").replace("\n", " ")
    return f"stage0: {event}: {one(tool)}: {one(detail)}"


def _names(tool_schemas: list[dict]) -> list[str]:
    if not isinstance(tool_schemas, list):
        raise TaggerError(f"tool_schemas must be a list, got {type(tool_schemas).__name__}")
    names: list[str] = []
    for item in tool_schemas:
        fn = item.get("function") if isinstance(item, dict) else None
        name = fn.get("name") if isinstance(fn, dict) else None
        if not isinstance(name, str) or not name:
            raise TaggerError(f"tool schema without function.name text: {item!r}")
        if name in names:
            raise TaggerError(f"tool name used twice: {name}")
        names.append(name)
    return names


def get_tags(domain: str, tool_schemas: list[dict], *, table: dict | None = None,
             backend: Backend | None = None) -> TagResult:
    """Table if given, else one backend call with key 'tag_<domain>', else no tags."""
    names = _names(tool_schemas)
    if table is not None:
        log = [_line("tags_source", "-", "table")]
        for key in table:
            if key not in names:
                log.append(_line("table_key_ignored", str(key), "not a tool of this domain"))
        tags: dict[str, Tag] = {}
        for n in names:
            if n not in table:
                tags[n] = Tag("unclear", None, None, "not in the table")
                log.append(_line("tool_unclear", n, "not in the table"))
                continue
            e = table[n]
            if isinstance(e, str):
                t = Tag(e, None, None, None)
            elif isinstance(e, dict):
                tg = e.get("tag")
                t = Tag(tg if isinstance(tg, str) else None, e.get("target_arg"),
                        e.get("target_type"), None)
            else:
                t = Tag(None, None, None, None)
            tags[n] = t
            if t.tag is None:
                log.append(_line("tool_unclear", n, "table entry has no tag"))
        return TagResult("table", tags, log)
    if backend is None:
        return TagResult("none", {}, [_line(
            "tags_source", "-",
            "none (no tag table, no tagger): every tool is a write with unknown effect")])
    request = tagger_request(tool_schemas)
    answer = backend.complete(f"tag_{domain}", request)
    tags, plog = parse_answer(answer, names)
    return TagResult("tagger", tags, [_line("tags_source", "-", "tagger")] + plog,
                     request=request, answer=answer if isinstance(answer, str) else None)


def tagger_request(tool_schemas: list[dict]) -> dict:
    """Build the request dict {"system": TAGGER_SYSTEM, "user": <tool list JSON text>}; deterministic."""
    _names(tool_schemas)
    shown = []
    for item in tool_schemas:
        fn = item["function"]
        shown.append({"name": fn.get("name"), "description": fn.get("description"),
                      "parameters": fn.get("parameters")})
    return {"system": TAGGER_SYSTEM, "user": json.dumps(shown, indent=2, ensure_ascii=False)}


def _canon(v: object) -> str:
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def parse_answer(answer: str, tool_names: list[str]) -> tuple[dict[str, Tag], list[str]]:
    """Strict parse of one tagger answer into complete tags and log lines. Never raises on bad content."""
    log: list[str] = []

    def unusable(detail: str):
        log.append(_line("answer_unusable", "-", detail))
        tags = {}
        for n in tool_names:
            tags[n] = Tag("unclear", None, None, "answer unusable")
            log.append(_line("tool_unclear", n, "answer unusable"))
        return tags, log

    if not isinstance(answer, str):
        return unusable("not JSON")
    try:
        data = json.loads(answer, object_pairs_hook=_pairs, parse_constant=_no_constant)
    except _Dup as e:
        return unusable(f"repeated key '{e.key}'")
    except (ValueError, RecursionError):
        return unusable("not JSON")
    rows = data.get("tools") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return unusable("no list 'tools'")

    by_tool: dict[str, list[dict]] = {}
    for row in rows:
        if not isinstance(row, dict):
            log.append(_line("row_ignored", "-", "row is not an object"))
            continue
        t = row.get("tool")
        if not isinstance(t, str):
            log.append(_line("row_ignored", "-", "tool is not text"))
            continue
        if t not in tool_names:
            log.append(_line("row_ignored", "-", f"unknown tool '{t}'"))
            continue
        by_tool.setdefault(t, []).append(row)

    tags: dict[str, Tag] = {}

    def unclear(n: str, detail: str, reason: object = None) -> None:
        tags[n] = Tag("unclear", None, None, detail if reason is None else reason)
        log.append(_line("tool_unclear", n, detail))

    for n in tool_names:
        rs = by_tool.get(n)
        if not rs:
            unclear(n, "no row in answer")
            continue
        if any(set(r) != _KEYS for r in rs):
            unclear(n, "row keys are not exactly tool, tag, target_arg, target_type, reason")
            continue
        first = rs[0]
        sig = lambda r: _canon([r["tag"], r["target_arg"], r["target_type"]])
        if any(sig(r) != sig(first) for r in rs[1:]):
            unclear(n, "conflicting rows")
            continue
        tg = first["tag"]
        if not (isinstance(tg, str) and tg in _TAGS):
            unclear(n, f"tag '{tg}' is not read, update, create or unclear")
            continue
        if tg == "unclear":
            tags[n] = Tag("unclear", first["target_arg"], first["target_type"], first["reason"])
            log.append(_line("tool_unclear", n, f"model said unclear: {first['reason']}"))
            continue
        tags[n] = Tag(tg, first["target_arg"], first["target_type"], first["reason"])
    return tags, log
