"""Block memory of the tracker (tracker/guard/tracker.py): write keys and the transfer escape.

Write key (interface 1): [tool, object id] of a write call (tool_table.json changes_db); object id = the first of
order_id, reservation_id, user_id in the arguments.

Block memory: `conv.v4_blocks`, a list on the episode's Conversation (made when missing). Every write check appends one
entry {write_key, tiny, blocked, executed, cap_override, step_index, hist_len} after its record is complete; commit()
(the cap override) marks the entry executed.

Transfer escape (interface 3): on a transfer_to_human_agents check, if one write key has ESCAPE_MIN_TINY or more tiny
blocks after its last executed attempt (executed = an allowed or cap-overridden check of that key, or the key's call in
the executed history), the domain's transfer fact is set true with source "escape".

Our code. No LLM call, no network call, no gold import.
"""
from __future__ import annotations

import collections
import json
from typing import Any, Dict, FrozenSet, List, Optional

from tracker.state.state import tool_table

TRANSFER_TOOL = "transfer_to_human_agents"
TRANSFER_FACTS = {"retail": "request_cannot_be_handled_within_scope",
                  "airline": "request_cannot_be_handled_with_available_tools"}
ESCAPE_MIN_TINY = 2
OBJECT_ID_KEYS = ("order_id", "reservation_id", "user_id")


def write_tools(domain: str) -> FrozenSet[str]:
    tools = ((tool_table().get("domains") or {}).get(domain) or {}).get("tools") or {}
    return frozenset(t for t, x in tools.items() if x.get("changes_db"))


def write_tools_from(o: Any) -> FrozenSet[str]:
    """v5: the write tools of the ontology O (tool kind "write", or writes true): the tool names and the names the
    agent calls (`original`). No v4 file. Anything not a write tool is not in the set."""
    out = set()
    for t in getattr(o, "tools", None) or []:
        if getattr(t, "kind", None) == "write" or getattr(t, "writes", False):
            out.add(t.name)
            if getattr(t, "original", None):
                out.add(t.original)
    return frozenset(out)


def object_id_paths_from(o: Any) -> Dict[str, Optional[str]]:
    """v5: write tool name -> the argument path of the written object's id (the tool's target_arg in O; None for a
    create or when O names none). Keys: the tool name and its `original` name."""
    out: Dict[str, Optional[str]] = {}
    for t in getattr(o, "tools", None) or []:
        if getattr(t, "kind", None) == "write" or getattr(t, "writes", False):
            for n in (t.name, getattr(t, "original", None)):
                if n:
                    out[n] = getattr(t, "target_arg", None)
    return out


def transfer_fact_from(o: Any) -> Optional[str]:
    """v5: the transfer-escape fact. None unless O names one (an attribute `transfer_fact`; the extractor makes
    none today), so the escape is off."""
    v = getattr(o, "transfer_fact", None)
    return v if isinstance(v, str) and v else None


def _at_path(args: Dict[str, Any], path: str) -> Any:
    """The value at a dotted argument path; None when missing, a list step ("[]") or not a plain path."""
    cur: Any = args
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur if isinstance(cur, (str, int, float)) and not isinstance(cur, bool) else None


def write_key(domain: str, tool: str, args: Any, writes: Optional[FrozenSet[str]] = None,
              id_paths: Optional[Dict[str, Optional[str]]] = None) -> Optional[list]:
    """[tool, object id] of a write call; None for any other call. A missing id gives [tool, None].
    id_paths (v5, from object_id_paths_from(O)): the id is the argument at the tool's path; v4 (None): the first of
    OBJECT_ID_KEYS."""
    writes = write_tools(domain) if writes is None else writes
    if tool not in writes:
        return None
    a = args if isinstance(args, dict) else {}
    if id_paths is not None:
        path = id_paths.get(tool)
        return [tool, _at_path(a, path) if path else None]
    return [tool, next((a[k] for k in OBJECT_ID_KEYS if k in a), None)]


def kstr(key: Any) -> str:
    return json.dumps(key, sort_keys=True, default=str)


def memory_of(conv: Any) -> list:
    """The episode's block memory (conv.v4_blocks), made when missing."""
    m = getattr(conv, "v4_blocks", None)
    if not isinstance(m, list):
        m = []
        conv.v4_blocks = m
    return m


def _call_args(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    try:
        out = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        return {}
    return out if isinstance(out, dict) else {}


def executed_positions(domain: str, history: List[dict], writes: FrozenSet[str],
                       id_paths: Optional[Dict[str, Optional[str]]] = None) -> Dict[str, int]:
    """write key (as text) -> the newest message index of an executed call of that key in the history."""
    out: Dict[str, int] = {}
    for i, m in enumerate(history or []):
        if not isinstance(m, dict) or m.get("role") != "assistant":
            continue
        for tc in m.get("tool_calls") or []:
            fn = (tc or {}).get("function") or {}
            k = write_key(domain, fn.get("name"), _call_args(fn.get("arguments")), writes, id_paths)
            if k is not None:
                out[kstr(k)] = i
    return out


def escape_candidate(domain: str, blocks: List[dict], history: List[dict], writes: FrozenSet[str],
                     minimum: int = ESCAPE_MIN_TINY,
                     id_paths: Optional[Dict[str, Optional[str]]] = None) -> Optional[dict]:
    """The write key with >= minimum tiny blocks after its last executed attempt (the one with the most such blocks;
    the first such key on a tie), or None."""
    last = executed_positions(domain, history, writes, id_paths)
    for e in blocks:
        if e.get("executed") and e.get("write_key") is not None:
            k = kstr(e["write_key"])
            last[k] = max(last.get(k, -1), int(e.get("hist_len", -1)))
    counts: Dict[str, int] = collections.OrderedDict()
    keys: Dict[str, Any] = {}
    for e in blocks:
        if not e.get("tiny") or e.get("write_key") is None:
            continue
        k = kstr(e["write_key"])
        if int(e.get("hist_len", -1)) > last.get(k, -1):
            counts[k] = counts.get(k, 0) + 1
            keys[k] = e["write_key"]
    ready = [(k, n) for k, n in counts.items() if n >= minimum]
    if not ready:
        return None
    best = max(ready, key=lambda x: x[1])
    return {"write_key": list(keys[best[0]]), "tiny_blocks": best[1],
            "keys": [{"write_key": list(keys[k]), "tiny_blocks": n} for k, n in ready]}


def record_block(blocks: List[dict], wk: Optional[list], allowed: bool, tiny: bool, step_index: Any,
                 hist_len: int) -> Optional[dict]:
    """The memory entry of a write check (None for any other call); not appended yet."""
    if wk is None:
        return None
    return {"write_key": wk, "tiny": tiny, "blocked": not allowed, "executed": allowed,
            "cap_override": False, "step_index": step_index, "hist_len": hist_len}


def mark_executed(blocks: List[dict], v4: dict, step_index: Any) -> None:
    """A blocked step executed through the cap override: its memory entry is marked executed (or, if not found,
    an executed attempt is recorded)."""
    idx = v4.get("memory_index")
    if isinstance(idx, int) and 0 <= idx < len(blocks) and kstr(blocks[idx].get("write_key")) == \
            kstr(v4.get("write_key")):
        blocks[idx]["executed"] = blocks[idx]["cap_override"] = True
    elif v4.get("write_key") is not None:
        blocks.append({"write_key": v4["write_key"], "tiny": False, "blocked": True, "executed": True,
                       "cap_override": True, "step_index": step_index,
                       "hist_len": max([int(e.get("hist_len", -1)) for e in blocks] + [0])})
