"""LLM tagger for Stage 0: label each tool "read" or "write" from its own name, description and argument schema.

    tags = tag_tools(backend, domain, tool_infos, log)         # {tool name: True if write}
    tagger = make_tagger(backend)                              # callable (domain, tool_infos) -> tags, for stage0.build

Backend: any object with complete(key: str, messages: {"system": str, "user": str}, schema: dict | None = None) -> str.
Key: "tag_<domain>". Fail closed: a missing, unclear or invalid label is write; a whole failed answer makes every
tool write. Every fallback is logged. The prompt shows name, description and argument schema only. Nothing here names a
domain, and no data file is read.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

PROMPT = Path(__file__).resolve().parent / "prompts" / "tagger.md"
READ, WRITE, UNCLEAR = "read", "write", "unclear"

SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tools"],
    "properties": {"tools": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["tool", "tag", "reason"],
        "properties": {"tool": {"type": "string"}, "tag": {"type": "string", "enum": [READ, WRITE, UNCLEAR]},
                       "reason": {"type": "string"}}}}},
}


def tool_view(info: Dict[str, Any]) -> Dict[str, Any]:
    fn = info.get("function") or {}
    return {"name": fn.get("name"), "description": fn.get("description", ""), "arguments": fn.get("parameters") or {}}


def build_messages(infos: List[Dict[str, Any]]) -> Dict[str, str]:
    user = json.dumps([tool_view(i) for i in infos], indent=1, ensure_ascii=False)
    return {"system": PROMPT.read_text(), "user": "Tools:\n" + user}


def as_write(value: Any) -> Optional[bool]:
    """A tag value -> True (write) / False (read); None when it is not a valid read/write value."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in (READ, WRITE):
        return value.strip().lower() == WRITE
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


def tag_tools(backend: Any, domain: str, infos: List[Dict[str, Any]], log: Optional[List[str]] = None) -> Dict[str, bool]:
    """One backend call for all tools of a domain. Returns {tool name: is_write}. Never raises on a bad answer."""
    log = log if log is not None else []
    names = [(i.get("function") or {}).get("name") for i in infos]
    names = [n for n in names if isinstance(n, str)]
    try:
        raw = backend.complete(f"tag_{domain}", build_messages(infos), SCHEMA)
        data = json.loads(raw)
        rows = data["tools"]
        if not isinstance(rows, list):
            raise ValueError("'tools' is not a list")
    except Exception as e:                      # fail closed: the whole answer is unusable
        log.append(f"tag fallback: whole answer failed ({type(e).__name__}: {e}); every tool is write")
        return {n: True for n in names}
    got: Dict[str, str] = {}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("tool"), str):
            log.append(f"tag fallback: ignored an answer row that is not a tool entry: {r!r}")
            continue
        if r["tool"] in got:
            log.append(f"tag fallback: tool {r['tool']!r} answered twice; the first answer is used")
            continue
        got[r["tool"]] = r.get("tag")
    for extra in sorted(set(got) - set(names)):
        log.append(f"tag fallback: answer names unknown tool {extra!r}; ignored")
    out: Dict[str, bool] = {}
    for n in names:
        t = got.get(n)
        if t == UNCLEAR:
            log.append(f"tag fallback: tool {n!r} tagged unclear; write")
        out[n] = resolve_tags([n], {n: t}, log, "the answer")[n] if t != UNCLEAR else True
    reasons = {r["tool"]: r.get("reason") for r in rows if isinstance(r, dict) and isinstance(r.get("tool"), str)}
    for n in names:
        log.append(f"tag {n}: {'write' if out[n] else 'read'} ({reasons.get(n)})")
    return out


def make_tagger(backend: Any) -> Callable[[str, List[Dict[str, Any]]], Dict[str, bool]]:
    """A tagger for stage0.build. Its `.log` holds the fallback lines of the last call; stage0 copies them."""
    def tagger(domain: str, infos: List[Dict[str, Any]]) -> Dict[str, bool]:
        tagger.log = []                         # type: ignore[attr-defined]
        return tag_tools(backend, domain, infos, tagger.log)   # type: ignore[attr-defined]
    tagger.log = []                             # type: ignore[attr-defined]
    return tagger
