"""Stage 1: run the policy chunks in order, one model call each."""
from __future__ import annotations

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
    raise NotImplementedError("stage1.run_stage1: contract B1")


__all__ = ["Stage1Result", "Stage1Interrupted", "Stage1Aborted", "Stage1Pending", "run_stage1"]
