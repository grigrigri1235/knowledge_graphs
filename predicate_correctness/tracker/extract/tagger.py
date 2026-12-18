"""LLM tagger for Stage 0: label each tool read / update / create / unclear from its own name, description and argument schema.

    tags = tag_tools(backend, domain, tool_infos, log)         # {tool name: True if write}
    eff = tag_effects(backend, domain, tool_infos, log)        # {tool name: {"tag", "target_arg", "target_type"}}
    tagger = make_tagger(backend)                              # callable (domain, tool_infos) -> eff, for stage0.build

Backend: any object with complete(key: str, messages: {"system": str, "user": str}, schema: dict | None = None) -> str.
Key: "tag_<domain>". One call gives, per tool: tag read | update | create | unclear; for an update also target_arg (the
argument that holds the changed row's id) and target_type (that row's type). Stage 0 checks those against the schema.
Fail closed: only the exact string "read" is read. A missing, unclear or invalid label is write (and its effect unknown
in Stage 0); a whole unusable answer makes every tool write. A backend error (AnswerPending, StaleAnswer, API) is not
caught: it aborts the build. Every fallback is logged. The prompt shows name, description and argument schema only.
Nothing here names a domain, and no data file is read.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

PROMPT = Path(__file__).resolve().parent / "prompts" / "tagger.md"
READ, WRITE, UNCLEAR, UPDATE, CREATE = "read", "write", "unclear", "update", "create"
WRITE_TAGS = (WRITE, UPDATE, CREATE)        # "write" alone (no effect) is still accepted from a tags dict

SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tools"],
    "properties": {"tools": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["tool", "tag", "target_arg", "target_type", "reason"],
        "properties": {"tool": {"type": "string"},
                       "tag": {"type": "string", "enum": [READ, UPDATE, CREATE, UNCLEAR]},
                       "target_arg": {"type": ["string", "null"]}, "target_type": {"type": ["string", "null"]},
                       "reason": {"type": "string"}}}}},
}


def tool_view(info: Dict[str, Any]) -> Dict[str, Any]:
    fn = info.get("function") or {}
    return {"name": fn.get("name"), "description": fn.get("description", ""), "arguments": fn.get("parameters") or {}}


def build_messages(infos: List[Dict[str, Any]]) -> Dict[str, str]:
    user = json.dumps([tool_view(i) for i in infos], indent=1, ensure_ascii=False)
    return {"system": PROMPT.read_text(), "user": "Tools:\n" + user}


def entry(value: Any) -> Dict[str, Any]:
    """A tag value -> {"tag", "target_arg", "target_type"}. Value: a string, a bool (True write, False read) or such a dict."""
    if isinstance(value, dict):
        return {"tag": value.get("tag"), "target_arg": value.get("target_arg"), "target_type": value.get("target_type")}
    if isinstance(value, bool):
        return {"tag": WRITE if value else READ, "target_arg": None, "target_type": None}
    return {"tag": value, "target_arg": None, "target_type": None}


def as_write(value: Any) -> Optional[bool]:
    """A tag value -> True (write) / False (read); None when it is not a valid read/write/update/create value."""
    t = entry(value)["tag"]
    if isinstance(t, str) and t.strip().lower() in (READ,) + WRITE_TAGS:
        return t.strip().lower() != READ
    return None


def resolve_tags(names: List[str], tags: Optional[Dict[str, Any]], log: List[str],
                 source: str = "tags") -> Dict[str, bool]:
    """Every name gets a bool. A missing or invalid entry is write, and logged."""
    tags = tags or {}
    out: Dict[str, bool] = {}
    for n in names:
        w = as_write(tags.get(n))
        if w is None:
            log.append(f"tag fallback: tool {n!r} has no valid read/write tag in {source} ({tags.get(n)!r}); write")
            w = True
        out[n] = w
    return out


def tag_effects(backend: Any, domain: str, infos: List[Dict[str, Any]],
                log: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
    """One backend call for all tools of a domain. Returns {tool name: {"tag", "target_arg", "target_type"}}.
    tag is one of read / update / create / unclear; a missing or invalid one becomes unclear (write). A bad answer
    (parse or content) makes every tool unclear; a backend error propagates."""
    log = log if log is not None else []
    names = [(i.get("function") or {}).get("name") for i in infos]
    names = [n for n in names if isinstance(n, str)]
    raw = backend.complete(f"tag_{domain}", build_messages(infos), SCHEMA)   # backend errors propagate (pending, stale, API)
    try:
        data = json.loads(raw)
        rows = data["tools"]
        if not isinstance(rows, list):
            raise ValueError("'tools' is not a list")
    except (ValueError, KeyError, TypeError) as e:       # fail closed: the answer itself is unusable
        log.append(f"tag fallback: whole answer failed ({type(e).__name__}: {e}); every tool is write")
        return {n: {"tag": UNCLEAR, "target_arg": None, "target_type": None} for n in names}
    got: Dict[str, Dict[str, Any]] = {}
    reasons: Dict[str, Any] = {}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("tool"), str):
            log.append(f"tag fallback: ignored an answer row that is not a tool entry: {r!r}")
            continue
        name = r["tool"]
        e = entry(r)
        e["tag"] = r.get("tag")
        if name in got:
            if got[name]["tag"] != e["tag"]:
                log.append(f"tag fallback: tool {name!r} answered twice with different tags ({got[name]['tag']!r}, {e['tag']!r}); write")
                got[name] = {"tag": UNCLEAR, "target_arg": None, "target_type": None}
            else:
                log.append(f"tag fallback: tool {name!r} answered twice with the same tag; one is used")
            continue
        got[name] = e
        reasons[name] = r.get("reason")
    for extra in sorted(set(got) - set(names)):
        log.append(f"tag fallback: answer names unknown tool {extra!r}; ignored")
    out: Dict[str, Dict[str, Any]] = {}
    for n in names:
        e = got.get(n) or {"tag": None, "target_arg": None, "target_type": None}
        t = e["tag"]
        if t == UNCLEAR:
            log.append(f"tag fallback: tool {n!r} tagged unclear; write")
        elif t not in (READ,) + WRITE_TAGS:
            log.append(f"tag fallback: tool {n!r} has no valid read/write tag in the answer ({t!r}); write")
            e = {"tag": UNCLEAR, "target_arg": None, "target_type": None}
        out[n] = e
    for n in names:
        e = out[n]
        extra = f" target_arg={e['target_arg']!r} target_type={e['target_type']!r}" if e["tag"] in (UPDATE, CREATE) else ""
        log.append(f"tag {n}: {'read' if e['tag'] == READ else 'write'} [{e['tag']}]{extra} ({reasons.get(n)})")
    return out


def tag_tools(backend: Any, domain: str, infos: List[Dict[str, Any]], log: Optional[List[str]] = None) -> Dict[str, bool]:
    """Same call as tag_effects, reduced to {tool name: is_write}. Only the exact string "read" gives read."""
    return {n: e["tag"] != READ for n, e in tag_effects(backend, domain, infos, log).items()}


def make_tagger(backend: Any) -> Callable[[str, List[Dict[str, Any]]], Dict[str, Dict[str, Any]]]:
    """A tagger for stage0.build: returns {tool: {"tag", "target_arg", "target_type"}}. Its `.log` holds the fallback lines of the last call; stage0 copies them."""
    def tagger(domain: str, infos: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        tagger.log = []                         # type: ignore[attr-defined]
        return tag_effects(backend, domain, infos, tagger.log)   # type: ignore[attr-defined]
    tagger.log = []                             # type: ignore[attr-defined]
    return tagger
