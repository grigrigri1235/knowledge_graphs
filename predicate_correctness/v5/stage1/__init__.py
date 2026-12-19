"""Stage 1: run the policy chunks in order, one model call each."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.backends import Backend
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk


@dataclass(frozen=True)
class Stage1Result:
    status: str  # "complete" | "incomplete" | "aborted at <chunk>" | "pending at <chunk>"
    o: "O"
    rules: "list[Rule]"
    lost_chunks: list[str]
    lost_sentences: dict[str, list[str]]
    dropped_rules: list[dict]
    dropped_helpers: list[dict]
    stubs: list[dict]
    added_parts: int
    rules_reaching_stub: list[str]
    unchecked_reads: int
    events: list[dict]
    drafts: dict[str, dict]
    calls: int


class Stage1Interrupted(Exception):
    """Base: .status, .chunk_id, .partial (Stage1Result so far)."""

    status: str
    chunk_id: str
    partial: Stage1Result


class Stage1Aborted(Stage1Interrupted):
    """Status "aborted at <chunk>"; __cause__ = the backend error."""


class Stage1Pending(Stage1Interrupted):
    """Status "pending at <chunk>"; __cause__ = AnswerPending."""


def run_stage1(chunks: "list[Chunk]", o: "O", backend: "Backend") -> Stage1Result:
    """Run every chunk in order: one call, parse, check, apply."""
    from v5.backends import AnswerPending, BackendError, StaleAnswer
    from v5.draft_checks import check_and_fix
    from v5.stage1.prompt import build_request

    st: dict = {
        "o": o, "rules": [], "lost_chunks": [], "lost_sentences": {}, "dropped_rules": [],
        "dropped_helpers": [], "stubs": [], "added_parts": 0, "rules_reaching_stub": [],
        "unchecked_reads": 0, "events": [], "drafts": {}, "calls": 0,
    }

    def result(status: str) -> Stage1Result:
        return Stage1Result(
            status=status, o=st["o"], rules=list(st["rules"]),
            lost_chunks=list(st["lost_chunks"]),
            lost_sentences={k: list(v) for k, v in st["lost_sentences"].items()},
            dropped_rules=list(st["dropped_rules"]), dropped_helpers=list(st["dropped_helpers"]),
            stubs=list(st["stubs"]), added_parts=st["added_parts"],
            rules_reaching_stub=list(st["rules_reaching_stub"]),
            unchecked_reads=st["unchecked_reads"], events=list(st["events"]),
            drafts=dict(st["drafts"]), calls=st["calls"])

    def interrupt(cls, chunk_id: str, word: str, cause: Exception):
        exc = cls(f"{word} at {chunk_id}")
        exc.status = f"{word} at {chunk_id}"
        exc.chunk_id = chunk_id
        exc.partial = result(exc.status)
        return exc

    def lose(chunk: "Chunk", detail: str) -> None:
        m = re.fullmatch(r"'([^']*)' must be a list", detail)
        if m:
            detail = f"part list is not a list: {m.group(1)}"
        m = re.fullmatch(r"unknown top key '([^']*)'", detail)
        if m:
            detail = f"unknown top key: {m.group(1)}"
        st["lost_chunks"].append(chunk.id)
        st["lost_sentences"][chunk.id] = list(chunk.sentence_ids)
        st["events"].append({"stage": "stage1", "chunk": chunk.id, "part": None,
                             "kind": "lost_chunk", "detail": detail})

    for chunk in chunks:
        if not chunk.sentences:
            continue
        request = build_request(st["o"], chunk, st["rules"])
        st["calls"] += 1
        try:
            answer = backend.complete(f"stage1_{chunk.id}", request)
        except (AnswerPending, StaleAnswer) as e:
            raise interrupt(Stage1Pending, chunk.id, "pending", e) from e
        except BackendError as e:
            raise interrupt(Stage1Aborted, chunk.id, "aborted", e) from e
        if not isinstance(answer, str) or not answer.strip():
            err = BackendError("blank answer")
            raise interrupt(Stage1Aborted, chunk.id, "aborted", err) from err
        try:
            raw = json.loads(answer)
        except ValueError:
            lose(chunk, "answer is not JSON")
            continue
        if not isinstance(raw, dict):
            lose(chunk, "answer is not an object")
            continue
        raw["chunk_id"] = chunk.id
        out = check_and_fix(raw, st["o"], st["rules"], chunk)
        if out.lost or out.applied is None:
            lose(chunk, out.lost or "draft lost")
            continue
        st["o"] = out.applied.o
        st["rules"] = list(out.applied.rules)
        st["drafts"][chunk.id] = out.draft
        for w in out.warnings:
            st["events"].append(w.to_dict(chunk.id))
        for w in out.applied.warnings:
            st["events"].append(w.to_dict())
        for sr in out.stubs:
            st["stubs"].append({"chunk": chunk.id, "kind": sr.part.kind,
                                "name": sr.part.name, "reason": sr.reason})
        dropped_parts = set()
        for d in out.dropped:
            kind = d.part.kind
            if kind == "rule":
                st["dropped_rules"].append({"id": d.global_id, "action": d.action,
                                            "sentences": list(d.sentences),
                                            "reason": d.reason, "problems": list(d.problems)})
            elif kind == "helper":
                st["dropped_helpers"].append({"chunk": chunk.id, "name": d.part.name,
                                              "reason": d.reason})
            else:
                dropped_parts.add((kind, d.part.name))
        kinds = (("code", "code_items"), ("question", "question_items"), ("subtype", "subtypes"))
        for kind, key in kinds:
            for part in out.draft.get(key, []) or []:
                name = part.get("name") if isinstance(part, dict) else None
                if (kind, name) not in dropped_parts:
                    st["added_parts"] += 1
        st["rules_reaching_stub"].extend(out.rules_reaching_stub)
        st["unchecked_reads"] += out.unchecked_reads

    return result("incomplete" if st["lost_chunks"] else "complete")


__all__ = ["Stage1Result", "Stage1Interrupted", "Stage1Aborted", "Stage1Pending", "run_stage1"]
