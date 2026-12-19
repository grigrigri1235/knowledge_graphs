"""Parse tau-bench chat messages into talk, calls with outputs, and steps. Stdlib only."""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass


class ConversationError(Exception): ...


@dataclass(frozen=True)
class Talk:
    index: int
    role: str  # "user" | "agent"
    text: str


@dataclass(frozen=True)
class Call:
    index: int
    pos: int
    call_id: str | None
    name: str
    args: dict | None
    args_error: str | None
    output: object | None
    executed: bool
    done: bool


@dataclass(frozen=True)
class Step:
    index: int
    pos: int
    kind: str  # "call" | "reply"
    name: str
    args: dict | None
    call: Call | None


class Conversation:
    messages: list[dict]
    steps: list[Step]

    def __init__(self, messages: list[dict], steps: list[Step],
                 talk: list[Talk], calls: list[Call]) -> None:
        self.messages = messages
        self.steps = steps
        self._talk = talk
        self._calls = calls

    def talk_before(self, i: int) -> list[Talk]:
        """User and agent text of messages with index < i, in order."""
        return [t for t in self._talk if t.index < i]

    def executed_before(self, step: Step) -> list[Call]:
        """Calls ordered before `step` by (index, pos) that have an output, in order."""
        key = (step.index, step.pos)
        return [c for c in self._calls if c.executed and (c.index, c.pos) < key]


_ROLES = ("system", "user", "assistant", "tool")


def _parse_args(raw: object) -> tuple[dict | None, str | None]:
    if isinstance(raw, dict):
        return copy.deepcopy(raw), None
    if not isinstance(raw, str):
        return None, "arguments not a JSON string"
    if raw == "":
        return {}, None
    try:
        val = json.loads(raw)
    except RecursionError:
        return None, "invalid JSON: too deeply nested"
    except ValueError as e:
        return None, f"invalid JSON: {e}"
    if not isinstance(val, dict):
        return None, "arguments JSON is not an object"
    return val, None


def parse(messages: list[dict]) -> Conversation:
    """Build the view once; no state kept between calls."""
    if not isinstance(messages, list):
        raise ConversationError("messages is not a list")
    # Pass 1: validate; collect raw calls and tool messages.
    raw_calls: list[dict] = []  # index, pos, id, name, args, args_error
    by_msg: dict[int, list[dict]] = {}
    by_id: dict[str, list[dict]] = {}
    null_pending: list[dict] = []  # null-id calls without output, in order
    talk: list[Talk] = []
    for i, m in enumerate(messages):
        if not isinstance(m, dict):
            raise ConversationError(f"message {i} is not a dict")
        role = m.get("role")
        if not isinstance(role, str) or role not in _ROLES:
            raise ConversationError(f"message {i} has bad role {role!r}")
        content = m.get("content")
        if role != "tool" and content is not None and not isinstance(content, str):
            raise ConversationError(f"message {i} content is not text")
        if role == "user" and content:
            talk.append(Talk(i, "user", content))
        if role == "assistant":
            if content:
                talk.append(Talk(i, "agent", content))
            tcs = m.get("tool_calls")
            if tcs is not None and not isinstance(tcs, list):
                raise ConversationError(f"message {i} tool_calls is not a list")
            for pos, tc in enumerate(tcs or []):
                fn = tc.get("function") if isinstance(tc, dict) else None
                name = fn.get("name") if isinstance(fn, dict) else None
                if not isinstance(name, str):
                    raise ConversationError(f"message {i} call {pos} has no function.name")
                args, err = _parse_args(fn.get("arguments"))
                cid = tc.get("id")
                if cid is not None and not isinstance(cid, str):
                    raise ConversationError(f"message {i} call {pos} id is not a string")
                rc = {"index": i, "pos": pos, "id": cid, "name": name,
                      "args": args, "args_error": err, "output": None, "executed": False}
                raw_calls.append(rc)
                by_msg.setdefault(i, []).append(rc)
                if cid is None:
                    null_pending.append(rc)
                elif isinstance(cid, str):
                    by_id.setdefault(cid, []).append(rc)
        elif role == "tool":
            tid = m.get("tool_call_id")
            if tid is None:
                if not null_pending:
                    raise ConversationError(f"tool message {i} has no call to match")
                target = null_pending.pop(0)
            else:
                if not isinstance(tid, str) or tid not in by_id:
                    raise ConversationError(f"tool message {i} matches no call: {tid!r}")
                target = next((c for c in by_id[tid] if not c["executed"]), None)
                if target is None:
                    continue
            target["output"] = content
            target["executed"] = True
    # Pass 2: build frozen objects.
    calls: list[Call] = []
    steps: list[Step] = []
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        rcs = by_msg.get(i)
        if not rcs:
            steps.append(Step(i, 0, "reply", "respond", {"text": m.get("content") or ""}, None))
            continue
        for rc in rcs:
            c = Call(i, rc["pos"], rc["id"], rc["name"], rc["args"], rc["args_error"],
                     rc["output"], rc["executed"], rc["executed"] and is_done(rc["output"]))
            calls.append(c)
            steps.append(Step(i, rc["pos"], "call", c.name, c.args, c))
    return Conversation(messages, steps, talk, calls)


def is_done(output: object) -> bool:
    """The single "call succeeded" test."""
    if isinstance(output, str):
        return not output.startswith(("Error", "Unknown action"))
    return True
